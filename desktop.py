"""Ventana de Scio. El servicio de systemd sigue usando app.main."""
import errno
import json
import os
import socket
import sys
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from threading import Event, Thread
from urllib.parse import urlsplit

from waitress import create_server, wasyncore

from app.main import ROOT, ORIGIN, create_app

TITLE = "Scio — QuasarPunk Control Center"
ADDRESS = urlsplit(ORIGIN)


def settings_directory():
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "Scio"
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return (base if base.is_absolute() else Path.home() / ".config") / "scio"


@contextmanager
def single_instance(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    # El sistema libera el bloqueo al cerrar el descriptor, incluso tras un fallo.
    with (directory / "desktop.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError("Ya hay una ventana de Scio en ejecución.") from error
        yield


def check_health(port):
    # Conexión directa, sin proxy ni redirecciones. El Host de Scio es fijo.
    client = HTTPConnection(ADDRESS.hostname, port, timeout=3)
    try:
        client.request("GET", "/salud", headers={"Host": ADDRESS.netloc})
        response = client.getresponse()
        if (response.status == 200
                and response.headers.get_content_type() == "application/json"
                and response.getheader("X-Content-Type-Options") == "nosniff"
                and json.loads(response.read(1024)) == {"service": "scio"}):
            return
    except (OSError, HTTPException, ValueError):
        pass
    finally:
        client.close()
    raise RuntimeError(f"El puerto {port} no responde como un servicio compatible de Scio.")


@contextmanager
def scio_server(app_factory, port=ADDRESS.port):
    channels = {}
    done = Event()
    with socket.socket() as listener:
        if os.name == "nt":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind((ADDRESS.hostname, port))
        except OSError as error:
            if error.errno != errno.EADDRINUSE and getattr(error, "winerror", None) != 10013:
                raise
            check_health(port)
            yield port
            return

        server = create_server(app_factory(), sockets=[listener], map=channels,
                               clear_untrusted_proxy_headers=True)

        def run():
            while not done.is_set():
                wasyncore.loop(timeout=0.1, count=1, map=channels)

        worker = Thread(target=run, name="Scio Waitress")
        try:
            worker.start()
            port = int(server.effective_port)
            check_health(port)
            yield port
        finally:
            done.set()
            if worker.is_alive():
                worker.join()
            try:
                # Desbloquea también a los trabajadores que enviaban descargas.
                for channel in list(server.active_channels.values()):
                    channel.handle_close()
                server.task_dispatcher.shutdown()
            finally:
                wasyncore.close_all(channels)


def window_size(path):
    try:
        width, height = json.loads(path.read_text(encoding="utf-8"))
        if (type(width) is int and type(height) is int
                and 480 <= width <= 7680 and 320 <= height <= 4320):
            return width, height
    except (OSError, ValueError, TypeError):
        pass
    return 1280, 800


def show_window(directory):
    import webview

    webview.settings["ALLOW_DOWNLOADS"] = True
    icon = ROOT / "app/static/icons/quasar.svg"
    gui = "gtk"
    if os.name == "nt":
        from webview.platforms import winforms
        if winforms.renderer != "edgechromium":
            raise RuntimeError("Instala Microsoft Edge WebView2 Runtime para abrir Scio.")
        gui = "edgechromium"
        icon = ROOT / "quasar.ico" if getattr(sys, "frozen", False) else ROOT / "build/quasar.ico"

    path = directory / "window.json"
    width, height = window_size(path)
    window = webview.create_window(TITLE, ORIGIN, width=width, height=height, resizable=True)

    def resized(w, h):
        nonlocal width, height
        if w >= 480 and h >= 320:
            width, height = w, h

    window.events.resized += resized
    webview.start(gui=gui, icon=str(icon) if icon.exists() else None)
    try:
        path.write_text(json.dumps([width, height]), encoding="utf-8")
    except OSError:
        pass


def main():
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise RuntimeError("Ejecuta Scio con tu usuario gráfico, sin root.")
    if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
        # Los programas del sistema deben cargar sus bibliotecas originales.
        if "LD_LIBRARY_PATH_ORIG" in os.environ:
            os.environ["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH_ORIG"]
        else:
            os.environ.pop("LD_LIBRARY_PATH", None)
    directory = settings_directory()
    with single_instance(directory):
        config = directory / "scio.json"

        def configured_app():
            try:
                return create_app(config if config.exists() else None)
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise RuntimeError(f"Revisa la configuración de Scio en {config}.\n{error}") from error

        with scio_server(configured_app):
            show_window(directory)


def report_error(error):
    message = f"No se pudo iniciar Scio.\n{error}"
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, "Error de Scio", 16)
    else:
        print(message, file=sys.stderr)
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk
        dialog = Gtk.MessageDialog(text=message, buttons=Gtk.ButtonsType.CLOSE)
        dialog.run()
        dialog.destroy()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        report_error(error)
        sys.exit(1)
