import sys
from dataclasses import replace
from .config import parse_args
from .model import LabelModel


def main() -> int:
    config = parse_args()
    try:
        import tkinter as tk
    except ImportError:
        print("Tkinter indisponível. Instale o suporte Tkinter para este Python "
              "(em Linux, normalmente python3-tk).", file=sys.stderr)
        return 1
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"Não foi possível iniciar a interface Tkinter. Verifique o ambiente gráfico: {error}",
              file=sys.stderr)
        return 1
    from .controller import Controller
    from .view import LabelView
    from .http_server import DisplayServer
    from .manager_client import ManagerClient

    model = LabelModel(config.codigo) if config.codigo else None
    controller = Controller(root, model, LabelView(root, config.codigo))
    server = None
    clients = []

    def register_code(codigo):
        if clients and clients[-1].config.codigo == codigo:
            clients[-1].request_registration()
            return
        if clients:
            clients[-1].stop()
        generation = controller._generation
        client = ManagerClient(
            replace(config, codigo=codigo),
            lambda text: controller.report_registration_status(text, generation))
        clients.append(client)
        controller.connect_registration(client)
        client.start()

    controller.set_code_registration(register_code)
    try:
        try:
            server = DisplayServer(config.listen_host, config.porta, controller.submit)
            server.start()
        except OSError as error:
            print(f"Não foi possível iniciar HTTP em {config.listen_host}:{config.porta}. "
                  f"Verifique porta ocupada, interface e permissões: {error}", file=sys.stderr)
            return 1
        if config.codigo:
            register_code(config.codigo)
        root.mainloop()
    finally:
        controller.close()
        if server is not None:
            server.close()
        for client in clients:
            client.stop()
            client.join()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
