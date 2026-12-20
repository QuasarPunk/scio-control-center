import json
import os
from pathlib import Path


def settings_directory():
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "Scio"
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return (base if base.is_absolute() else Path.home() / ".config") / "scio"


def elevated():
    if os.name == "nt":
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    return hasattr(os, "geteuid") and os.geteuid() == 0


def load(root, explicit=None):
    legacy = root / "config/scio.json"
    path = Path(explicit) if explicit else legacy if legacy.exists() else settings_directory() / "scio.json"
    config = json.loads(path.read_text(encoding="utf-8-sig")) if explicit or path.exists() else {}
    if not isinstance(config, dict) or any(not isinstance(config.get(key, {}), dict)
                                           for key in ("directories", "shares", "panel", "preferred_apps")):
        raise ValueError("Configuración inválida")
    if "dorsett" in config and not isinstance(config["dorsett"], bool):
        raise ValueError("dorsett debe ser booleano")
    locations = {}
    if "shared_directory" in config:
        locations["Samba"] = config["shared_directory"]
    for group in ("directories", "shares"):
        for label, value in config.get(group, {}).items():
            if label in locations:
                raise ValueError("Nombre de ubicación repetido")
            locations[label] = value
    roots = {}
    for label, value in locations.items():
        folder = Path(value).expanduser()
        whole_drive = not folder.name and not folder.drive.startswith(os.sep * 2)
        if not label or whole_drive or not folder.is_absolute() or ".." in folder.parts:
            raise ValueError("Se requiere nombre y ruta absoluta")
        roots[label] = folder
    return config, roots
