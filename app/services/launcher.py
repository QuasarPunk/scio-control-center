import os
import shutil
import subprocess
import sys
from pathlib import Path

FILE_MANAGERS = (("pcmanfm",), ("thunar",), ("nautilus",), ("dolphin",))
BROWSERS = (("brave-browser",), ("brave-browser-stable",), ("brave",),
            ("chromium",), ("firefox-esr",), ("firefox",))

ACTIONS = {
    "samba": ("Samba", FILE_MANAGERS),
    "vscode": ("VS Code", (("code",), ("code-oss",))),
    "terminal": ("Terminal", (("x-terminal-emulator",), ("foot",), ("lxterminal",))),
    "files": ("Explorador de archivos", FILE_MANAGERS),
    "browser": ("Navegador web", BROWSERS),
}
LINKS = {
    "GitHub": "https://github.com/",
    "WhatsApp": "https://web.whatsapp.com/",
    "ChatGPT": "https://chatgpt.com/",
}


def graphical_session():
    if not sys.platform.startswith("linux") or os.geteuid() == 0:
        return False
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    display = os.environ.get("WAYLAND_DISPLAY")
    if display and (Path(display).is_absolute() or runtime):
        if (Path(runtime or "/") / display).is_socket():
            return True
    display = os.environ.get("DISPLAY", "")
    number = display.removeprefix(":").split(".")[0]
    return display.startswith(":") and number.isdecimal() and Path(f"/tmp/.X11-unix/X{number}").is_socket()


def command_for(action, shared):
    _, candidates = ACTIONS[action]
    for program, *args in candidates:
        executable = shutil.which(program)
        if executable:
            target = {"samba": str(shared), "files": str(Path.home()),
                      "browser": "http://127.0.0.1:8080/"}.get(action)
            return [executable, *args, *([target] if target else [])]
    return None


def unavailable(action, shared):
    if not sys.platform.startswith("linux"):
        return "Disponible en el escritorio Linux de Dorsett."
    if not command_for(action, shared):
        return "El programa requerido no está instalado."
    if action == "samba" and (shared.is_symlink() or not shared.is_dir()):
        return "El directorio compartido no está disponible."
    if not graphical_session():
        return "La sesión gráfica local no está disponible."


def launch(action, shared):
    reason = unavailable(action, shared)
    if reason:
        return reason
    command = command_for(action, shared)
    if not command:
        return "El programa requerido no está instalado."
    try:
        subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return "No se pudo iniciar el programa."
