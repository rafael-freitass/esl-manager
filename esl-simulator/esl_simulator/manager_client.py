import json
from http.client import HTTPException
from threading import Event, Thread
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def register(config, *, timeout=3):
    request = Request(
        config.manager_url + '/api/dispositivos/registro',
        data=json.dumps({'codigoDispositivo': config.codigo,
                         'host': config.advertise_host, 'porta': config.porta}).encode('utf-8'),
        headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status
    except HTTPError as error:
        status = error.code
        error.close()
        return status


class ManagerClient:
    def __init__(self, config, report_status, *, timeout=3, retry_interval=4):
        self.config = config
        self.report_status = report_status
        self.timeout = timeout
        self.retry_interval = retry_interval
        self._stop = Event()
        self._requested = Event()
        self._registered_once = False
        self._thread = Thread(target=self._run, name='esl-register')

    def start(self):
        """Chamar somente depois que /display estiver ouvindo."""
        self._requested.set()
        self._thread.start()

    def request_registration(self):
        # Cliques durante uma requisição agendam uma tentativa adicional, sem
        # criar workers concorrentes. A espera entre retentativas é interrompida.
        if not self._stop.is_set():
            self._requested.set()

    def stop(self):
        self._stop.set()
        self._requested.set()

    def join(self):
        if self._thread.ident is not None:
            self._thread.join()

    def _report(self, text):
        if not self._stop.is_set():
            self.report_status(text)

    def _run(self):
        retry = False
        while not self._stop.is_set():
            self._requested.wait(self.retry_interval if retry else None)
            if self._stop.is_set():
                break
            self._requested.clear()
            self._report('Tentando registrar')
            try:
                status = register(self.config, timeout=self.timeout)
            except (OSError, URLError, HTTPException) as error:
                status = None
                detail = f'Falha de rede: {error}'
            else:
                detail = f'Falha no registro: HTTP {status}'
            if status is not None and 200 <= status < 300:
                self._registered_once = True
                retry = False
                self._report('Registrada')
            elif status == 404:
                retry = False
                self._report('Não cadastrada no ESL Manager')
            else:
                temporary = status is None or status in (408, 429) or 500 <= status < 600
                retry = temporary and not self._registered_once
                suffix = ' — nova tentativa em alguns segundos' if retry else ' — tente registrar novamente'
                self._report(detail + suffix)
