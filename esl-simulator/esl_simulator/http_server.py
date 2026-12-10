from concurrent.futures import TimeoutError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import socket
from threading import Thread

from .model import ConflictError, PayloadError

MAX_BODY = 64 * 1024


def _reject_constant(value):
    raise ValueError(f"Número JSON inválido: {value}")


class DisplayHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    timeout = 5

    def log_message(self, format, *args):
        pass

    def _reply(self, status, body):
        data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.close_connection = True
        try:
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass  # Cliente desconectado; não interrompe os outros handlers.

    def do_POST(self):
        if self.path != '/display':
            self._reply(404, {'erro': 'Rota inexistente.'})
            return
        if (len(self.headers.get_all('Content-Type', [])) != 1
                or self.headers.get_content_type() != 'application/json'):
            self._reply(415, {'erro': 'Content-Type deve ser application/json.'})
            return
        lengths = self.headers.get_all('Content-Length', [])
        if self.headers.get('Transfer-Encoding') or len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            self._reply(400, {'erro': 'Informe um único Content-Length válido, sem Transfer-Encoding.'})
            return
        if len(lengths[0]) > 10 or int(lengths[0]) > MAX_BODY:
            self._reply(413, {'erro': 'Corpo excede 64 KiB.'})
            return
        length = int(lengths[0])
        try:
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError('Corpo incompleto.')
            payload = json.loads(raw.decode('utf-8'), parse_constant=_reject_constant)
            if not isinstance(payload, dict):
                raise ValueError('Payload deve ser objeto JSON.')
        except TimeoutError:
            self._reply(408, {'erro': 'Tempo de leitura esgotado.'})
            return
        except (ValueError, RecursionError):
            self._reply(400, {'erro': 'Corpo JSON inválido ou incompleto.'})
            return
        try:
            result = self.server.dispatch(payload)
            try:
                result.result(timeout=self.server.apply_timeout)
            except TimeoutError:
                result.cancel()
                raise
        except PayloadError as error:
            self._reply(400, {'erro': str(error)})
        except ConflictError as error:
            self._reply(409, {'erro': str(error)})
        except Exception:
            self._reply(503, {'erro': 'Atualização não confirmada pela interface.'})
        else:
            self._reply(200, {'codigoDispositivo': payload['codigoDispositivo'],
                              'versao': payload['versao'], 'aplicada': True})


class DisplayServer:
    """Um servidor por processo. close() é chamado após fechar o Controller."""

    def __init__(self, host, port, dispatch, *, apply_timeout=5):
        server_class = ThreadingHTTPServer
        if ':' in host:
            class IPv6Server(ThreadingHTTPServer):
                address_family = socket.AF_INET6
            server_class = IPv6Server
        self.server = server_class((host, port), DisplayHandler)
        # Aguarda handlers limitados por timeout, em vez de abandoná-los.
        self.server.daemon_threads = False
        self.server.dispatch = dispatch
        self.server.apply_timeout = apply_timeout
        self.thread = Thread(target=self.server.serve_forever,
                             kwargs={'poll_interval': 0.05}, name='esl-http')
        self._started = False
        self._closed = False

    def start(self):
        self.thread.start()
        self._started = True

    def close(self):
        if self._closed:
            return
        self._closed = True
        if self._started:
            self.server.shutdown()
            self.thread.join()
        self.server.server_close()
