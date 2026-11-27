import ipaddress
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

UNITS = {
    "NetworkManager": ("NetworkManager.service",),
    "SSH": ("ssh.service", "sshd.service"),
    "Samba": ("smbd.service", "samba.service"),
    "WayVNC": ("wayvnc.service",),
}
_cpu_lock = threading.Lock()
_previous_cpu = None


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip("\0\n ")
    except (OSError, UnicodeError):
        return None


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
    if not values and not sys.platform.startswith("linux"):
        try:
            values = socket.gethostbyname_ex(socket.gethostname())[2]
        except OSError:
            return None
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


def cpu_usage():
    global _previous_cpu
    with _cpu_lock:
        text = read("/proc/stat")
        if not text:
            return None
        fields = [int(field) for field in text.splitlines()[0].split()[1:9]]
        total, idle = sum(fields), sum(fields[3:5])
        previous = _previous_cpu
        _previous_cpu = total, idle
        if previous and total > previous[0]:
            return f"{100 * (1 - (idle - previous[1]) / (total - previous[0])):.1f} %"


def format_space(used, total):
    gib = 1024 ** 3
    return f"{used / gib:.2f} de {total / gib:.2f} GiB en uso"


def ram_usage():
    info = dict(re.findall(r"^(MemTotal|MemAvailable):\s+(\d+)", read("/proc/meminfo") or "", re.MULTILINE))
    if len(info) == 2:
        total, available = int(info["MemTotal"]), int(info["MemAvailable"])
        return format_space((total - available) * 1024, total * 1024)


def snapshot(detail=False):
    linux = sys.platform.startswith("linux")
    mode, device = network() if linux else (None, None)
    try:
        os_name = platform.freedesktop_os_release().get("PRETTY_NAME") if linux else None
    except OSError:
        os_name = None
    data = {
        "Fecha y hora": datetime.now().astimezone().strftime("%d/%m/%Y %H:%M:%S %Z"),
        "Hostname": socket.gethostname(),
        "Sistema operativo": os_name or platform.system() + " " + platform.release(),
        "IPv4": ipv4(device),
        "Conectividad": (dorsett_mode() if linux else None) or mode,
        **services(),
    }
    cpu = cpu_usage() if linux else None
    if detail:
        uptime = read("/proc/uptime") if linux else None
        temperature = read("/sys/class/thermal/thermal_zone0/temp") if linux else None
        try:
            disk = shutil.disk_usage(Path.home())
        except OSError:
            disk = None
        data.update({
            "Modelo": (read("/proc/device-tree/model") or read("/sys/devices/virtual/dmi/id/product_name")) if linux else None,
            "Arquitectura": platform.machine() or None,
            "Tiempo de actividad": str(timedelta(seconds=int(float(uptime.split()[0])))) if uptime else None,
            "RAM": ram_usage() if linux else None,
            "CPU": cpu,
            "Temperatura": f"{int(temperature) / 1000:.1f} °C" if temperature and temperature.lstrip("-").isdigit() else None,
            "Disco del usuario": format_space(disk.used, disk.total) if disk else None,
        })
    return data


