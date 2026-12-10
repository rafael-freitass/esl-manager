from concurrent.futures import Future
from copy import deepcopy
from queue import Empty, Queue
from threading import Lock, current_thread, main_thread
from .model import LabelModel, ConflictError, normalize_code


class Controller:
    def __init__(self, root, model, view):
        self._assert_main_thread()
        self.root, self.model, self.view = root, model, view
        self._queue = Queue()
        self._status_queue = Queue()
        self._stop_registration = None
        self._change_registration = None
        self._generation = 0
        self._lock = Lock()
        self._closed = False
        self._render()
        view.set_code_callback(self.change_code)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._timer = root.after(50, self._drain)

    @staticmethod
    def _assert_main_thread():
        if current_thread() is not main_thread():
            raise RuntimeError("Interface deve ser acessada somente na thread principal.")

    def _render(self):
        self.view.render(waiting=self.model is None or self.model.aguardando_atualizacao,
                         product=self.model.produto if self.model else None)

    def change_code(self, codigo):
        self._assert_main_thread()
        if self._closed:
            return
        try:
            codigo = normalize_code(codigo)
        except ValueError as error:
            self.view.show_error(str(error))
            return
        # Mesmo código permite repetir o registro sem apagar o produto/versão.
        if self.model is None or codigo != self.model.codigo:
            self._generation += 1
            self.model = LabelModel(codigo)
            self._render()
        self.view.set_code(codigo)
        self.view.show_error('')
        if self._change_registration is not None:
            self._change_registration(codigo)

    def set_code_registration(self, callback):
        self._change_registration = callback

    def connect_registration(self, client):
        self._assert_main_thread()
        self._stop_registration = client.stop

    def report_registration_status(self, text, generation=None):
        """Callback do worker: não acessa widgets nem agenda chamadas Tk."""
        with self._lock:
            if not self._closed:
                self._status_queue.put((self._generation if generation is None else generation, text))

    def submit(self, payload: object) -> Future:
        """Entrada segura para threads: apenas copia e enfileira, sem acessar Tk.

        O resultado indica alteração (True) ou repetição (False), após renderizar.
        O chamador pode cancelar um pedido que ainda não começou a ser aplicado.
        """
        result = Future()
        with self._lock:
            if self._closed:
                result.set_exception(RuntimeError("Janela fechada."))
            else:
                self._queue.put(((self._generation, deepcopy(payload)), result))
        return result

    def apply(self, payload: object) -> bool:
        self._assert_main_thread()
        if self._closed:
            raise RuntimeError("Janela fechada.")
        if self.model is None:
            raise ConflictError("Defina o código da etiqueta na janela.")
        previous = self.model.produto, self.model.versao
        changed = self.model.apply(payload)
        try:
            self._render()
        except Exception:
            self.model.produto, self.model.versao = previous
            # Melhor esforço para restaurar widgets parcialmente atualizados.
            try:
                self._render()
            except Exception:
                pass
            raise
        return changed

    def _drain(self):
        self._assert_main_thread()
        if self._closed:
            return
        for _ in range(50):
            try:
                generation, status = self._status_queue.get_nowait()
            except Empty:
                break
            if generation == self._generation:
                self.view.show_error('' if status in ('Tentando registrar', 'Registrada') else status)
        # Limita o lote para devolver tempo ao loop gráfico.
        for _ in range(50):
            try:
                payload, result = self._queue.get_nowait()
            except Empty:
                break
            if not result.set_running_or_notify_cancel():
                continue
            try:
                generation, payload = payload
                if generation != self._generation:
                    raise ConflictError("Código da etiqueta foi alterado.")
                changed = self.apply(payload)
            except Exception as error:
                result.set_exception(error)
            else:
                result.set_result(changed)
        self._timer = self.root.after(50, self._drain)

    def close(self):
        self._assert_main_thread()
        with self._lock:
            if self._closed:
                return
            self._closed = True
        if self._stop_registration is not None:
            self._stop_registration()
        self.root.after_cancel(self._timer)
        while True:
            try:
                _, result = self._queue.get_nowait()
            except Empty:
                break
            if result.set_running_or_notify_cancel():
                result.set_exception(RuntimeError("Janela fechada."))
        self.root.destroy()
