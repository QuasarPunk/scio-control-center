import ipaddress
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta

import psutil

from app.services import platform_detection as host


UNITS = {
    "NetworkManager": ("NetworkManager.service",),
    "SSH": ("ssh.service", "sshd.service"),
    "Samba": ("smbd.service", "samba.service"),
    "WayVNC": ("wayvnc.service",),
}


def query(*args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=0.6,
                                env={**os.environ, "LC_ALL": "C"}, check=False)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def network():
    active = query("nmcli", "-t", "--escape", "no", "-f", "TYPE,DEVICE,UUID", "connection", "show", "--active")
    if active is None:
        return None, None
    wireless = None
    for line in active.splitlines():
        fields = line.split(":", 2)
        if len(fields) != 3:
            continue
        kind, device, uuid = fields
        if kind not in ("802-11-wireless", "wifi") or not device:
            continue
        mode = query("nmcli", "-g", "802-11-wireless.mode", "connection", "show", "uuid", uuid)
        ssid = query("nmcli", "-g", "802-11-wireless.ssid", "connection", "show", "uuid", uuid)
        if mode == "ap" and ssid == "Dorsett-AP":
            return "NOMAD", device
        wireless = wireless or device
    return "UNKNOWN", wireless


def dorsett_mode():
    output = query("dorsett-network", "status")
    if output:
        match = re.search(r"^(?:(?:modo|mode|current mode|modo actual)\s*[:=]\s*)?(HOME|NOMAD|MOBILE|UNKNOWN)$",
                          output, re.IGNORECASE | re.MULTILINE)
        if match:
            return match[1].upper()


def ipv4(device):
    args = ["ip", "-o", "-4", "addr", "show"]
    if device:
        args.extend(("dev", device))
    result = query(*args, "scope", "global") if sys.platform.startswith("linux") else None
    values = re.findall(r"\binet (\d+\.\d+\.\d+\.\d+)/", result or "")
    addresses = [str(address) for value in values
                 if not (address := ipaddress.IPv4Address(value)).is_loopback and not address.is_unspecified]
    return ", ".join(dict.fromkeys(addresses)) or None


def services():
    if not sys.platform.startswith("linux"):
        return dict.fromkeys(UNITS)
    names = [name for units in UNITS.values() for name in units]
    output = query("systemctl", "show", "--property=Id,LoadState,ActiveState", *names) or ""
    user = query("systemctl", "--user", "show", "--property=Id,LoadState,ActiveState", "wayvnc.service")
    unit_states = {}
    for block in (output + "\n\n" + (user or "")).split("\n\n"):
        fields = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
        if fields.get("LoadState") == "loaded" and "Id" in fields:
            unit_states.setdefault(fields["Id"], set()).add(fields.get("ActiveState"))
    results = {}
    for label, units in UNITS.items():
        states = set().union(*(unit_states.get(unit, set()) for unit in units))
        results[label] = ("Activo" if "active" in states else "Inactivo"
                          if states and states <= {"inactive", "failed"} else None)
    if results["WayVNC"] != "Activo" and query("pgrep", "-x", "wayvnc"):
        results["WayVNC"] = "Activo"
    return results


def format_space(used, total):
    gib = 1024 ** 3
    return f"{used / gib:.2f} de {total / gib:.2f} GiB en uso"


def measure(operation):
    try:
        return operation()
    except (OSError, ValueError, psutil.Error, NotImplementedError):
        return None


def temperature():
    if hasattr(psutil, "sensors_temperatures"):
        for name, readings in psutil.sensors_temperatures().items():
            if name in ("coretemp", "k10temp", "cpu_thermal", "cpu-thermal", "zenpower"):
                return next((f"{r.current:.1f} °C" for r in readings if r.current is not None), None)
    raw = host.read("/sys/class/thermal/thermal_zone0/temp") if sys.platform.startswith("linux") else None
    return f"{int(raw) / 1000:.1f} °C" if raw else None


def get_system_info(config=None):
    kind = host.detect(config or {})
    model, processor = host.hardware()
    linux = sys.platform.startswith("linux")
    release = measure(lambda: platform.freedesktop_os_release().get("PRETTY_NAME")) if linux else None
    native = host.inventory()
    interfaces, local, internet, addresses = host.get_network_status(native, query)
    if kind == "Dorsett":
        mode, device = network()
        local = dorsett_mode() or mode
        addresses = ipv4(device) or addresses
    memory = measure(psutil.virtual_memory)
    cpu = measure(lambda: psutil.cpu_percent(interval=0.12))
    storage = host.get_storage_info()
    disks = {path: format_space(u.used, u.total) + f" · {u.free / 2**30:.2f} GiB libres"
             for path, (u, remote) in storage.items()}
    primary = os.path.splitdrive(os.path.expanduser("~"))[0] + os.sep
    return {
        "Fecha y hora": datetime.now().astimezone().strftime("%d/%m/%Y %H:%M:%S %Z"),
        "Hostname": measure(socket.gethostname),
        "Plataforma": kind,
        "Sistema operativo": release or f"{platform.system()} {platform.release()} ({platform.version()})",
        "IPv4": addresses, "Conectividad": local, "Internet IPv4": internet,
        "Interfaces": interfaces, "Unidades": disks,
        **host.get_shared_resources(storage, native, query),
        **services(),
        "Modelo": model, "Procesador": processor, "Arquitectura": platform.machine() or None,
        "Núcleos físicos": measure(lambda: psutil.cpu_count(logical=False)),
        "Procesadores lógicos": measure(psutil.cpu_count),
        "Tiempo de actividad": measure(lambda: str(timedelta(seconds=int(time.time() - psutil.boot_time())))),
        "RAM": format_space(memory.used, memory.total) if memory else None,
        "RAM disponible": f"{memory.available / 2**30:.2f} GiB · {memory.percent} % en uso" if memory else None,
        "CPU": f"{cpu:.1f} %" if cpu is not None else None,
        "Temperatura": measure(temperature),
        "Disco del usuario": disks.get(primary),
    }


def snapshot(detail=False, config=None):
    return get_system_info(config)
