import os
import shutil
import subprocess
import sys
from pathlib import Path

from app.services.files import reparse
from app.services.platform_detection import bounded, powershell

FILE_MANAGERS = (("xdg-open",), ("gio", "open"), ("pcmanfm",), ("thunar",), ("nautilus",), ("dolphin",))
BROWSERS = (("xdg-open",), ("gio", "open"), ("brave-browser",), ("brave-browser-stable",), ("brave",),
            ("chromium",), ("firefox-esr",), ("firefox",))

ACTIONS = {
    "samba": ("Samba", FILE_MANAGERS),
    "vscode": ("VS Code", (("code",), ("code-oss",))),
    "terminal": ("Terminal", (("x-terminal-emulator",), ("foot",), ("lxterminal",), ("gnome-terminal",), ("konsole",), ("xfce4-terminal",), ("xterm",))),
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


def windows_command(action, shared, preferred):
    if action in ("files", "samba"):
        explorer = Path(os.environ["SystemRoot"]) / "explorer.exe"
        target = str(shared) if shared else "shell:NetworkPlacesFolder"
        return [str(explorer), target] if explorer.is_file() else None
    if action == "terminal":
        shell = powershell()
        if not shell.is_file():
            return None
        terminal = shutil.which("wt.exe")
        return [terminal, str(shell)] if terminal and preferred != "powershell" else [str(shell)]
    if action == "vscode":
        exe = shutil.which("Code.exe")
        for base, folder in (("LOCALAPPDATA", "Programs/Microsoft VS Code"), ("ProgramFiles", "Microsoft VS Code"),
                             ("ProgramFiles(x86)", "Microsoft VS Code")):
            if exe:
                break
            if base in os.environ:
                candidate = Path(os.environ[base]) / folder / "Code.exe"
                if candidate.is_file():
                    exe = str(candidate)
        return [exe] if exe else None
    if action == "browser":
        import ctypes
        buffer = ctypes.create_unicode_buffer(4096)
        length = ctypes.c_ulong(len(buffer))
        # ASSOCF_IS_PROTOCOL, ASSOCSTR_EXECUTABLE
        status = ctypes.windll.shlwapi.AssocQueryStringW(
            0x1000, 2, "http", None, buffer, ctypes.byref(length))
        if status == 0 and buffer.value:
            return ["http://127.0.0.1:8080/"]


def command_for(action, shared, preferences=None):
    _, candidates = ACTIONS[action]
    preferred = (preferences or {}).get(action)
    if sys.platform == "win32":
        return windows_command(action, shared if action == "samba" else Path.home(), preferred)
    for program, *args in sorted(candidates, key=lambda item: item[0] != preferred):
        executable = shutil.which(program)
        if executable:
            target = {"samba": str(shared) if shared else "network:///", "files": str(Path.home()),
                      "browser": "http://127.0.0.1:8080/"}.get(action)
            return [executable, *args, *([target] if target else [])]


def accessible(folder):
    def check():
        if folder.is_symlink() or (os.name == "nt" and reparse(folder)):
            return False
        with os.scandir(folder):
            return True
    return bounded(("folder", folder), check)


def unavailable(action, shared, preferences=None):
    if not command_for(action, shared, preferences):
        return "El programa requerido no está instalado."
    if action == "samba" and shared and not accessible(shared):
        return "El directorio compartido no está disponible."
    if sys.platform.startswith("linux") and not graphical_session():
        return "La sesión gráfica local no está disponible."


def get_available_apps(shared=None, preferences=None):
    return {key: unavailable(key, shared, preferences) for key in ACTIONS}


def open_application(action, shared=None, preferences=None):
    reason = unavailable(action, shared, preferences)
    if reason:
        return reason
    command = command_for(action, shared, preferences)
    if not command:
        return "El programa requerido no está instalado."
    try:
        if sys.platform == "win32" and action == "browser":
            os.startfile(command[0])
        else:
            if sys.platform == "win32" and action == "terminal" and len(command) == 1:
                subprocess.Popen(command, creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:
                subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return "No se pudo iniciar el programa."


launch = open_application


def open_terminal(preferences=None):
    return launch("terminal", None, preferences)


def open_file_manager(preferences=None):
    return launch("files", None, preferences)
