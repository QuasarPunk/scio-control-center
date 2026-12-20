import ctypes
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import Future
from pathlib import Path

import psutil

_pending = {}
_lock = threading.Lock()


def bounded(key, operation, timeout=0.45, ttl=0):
    """Una sola consulta pendiente por recurso, incluso tras vencer el plazo."""
    with _lock:
        future, expiry = _pending.get(key, (None, 0))
        if future is None or (future.done() and time.monotonic() >= expiry):
            if sum(not task.done() for task, _ in _pending.values()) >= 32:
                return None
            future = Future()
            _pending[key] = future, time.monotonic() + ttl

            def run():
                try:
                    future.set_result(operation())
                except (OSError, ValueError, psutil.Error, subprocess.SubprocessError):
                    future.set_result(None)
                except Exception as error:
                    future.set_exception(error)
                finally:
                    if not ttl:
                        with _lock:
                            if _pending.get(key, (None,))[0] is future:
                                del _pending[key]

            threading.Thread(target=run, daemon=True).start()
    try:
        return future.result(timeout)
    except TimeoutError:
        return None


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip("\0\n ")
    except (OSError, UnicodeError):
        return None


def detect(config=None):
    config = config or {}
    linux = sys.platform.startswith("linux")
    model = read("/proc/device-tree/model") if linux else None
    pi = (model or "").startswith("Raspberry Pi")
    if pi and config.get("dorsett", bool(shutil.which("dorsett-network"))):
        return "Dorsett"
    return "Linux" if linux else "Windows" if sys.platform == "win32" else "Otro"


def powershell():
    return Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"


def windows_inventory():
    script = """
    [Console]::OutputEncoding=[Text.Encoding]::UTF8
    $shares = @(Get-CimInstance Win32_Share | Where-Object Type -eq 0 | Select-Object -ExpandProperty Name)
    $profiles = @(Get-NetConnectionProfile | Select-Object InterfaceAlias,Name,IPv4Connectivity)
    $adapters = @(Get-NetAdapter | Select-Object Name,InterfaceType)
    @{shares=$shares; profiles=$profiles; adapters=$adapters} | ConvertTo-Json -Compress
    """
    output = subprocess.run([str(powershell()), "-NoProfile", "-NonInteractive", "-Command", script],
                            capture_output=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
    return json.loads(output.stdout) if output.stdout else {}


def inventory():
    if sys.platform != "win32":
        return {}
    return bounded("inventory", windows_inventory, 5.5, 30) or {}


def hardware():
    if sys.platform == "win32":
        import winreg

        def registry(key, name):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
                    return winreg.QueryValueEx(handle, name)[0].strip()
            except OSError:
                return None

        return (registry(r"HARDWARE\DESCRIPTION\System\BIOS", "SystemProductName"),
                registry(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"))
    if sys.platform.startswith("linux"):
        model = read("/proc/device-tree/model") or read("/sys/devices/virtual/dmi/id/product_name")
        cpu = next((line.partition(":")[2].strip() for line in (read("/proc/cpuinfo") or "").splitlines()
                    if line.partition(":")[0].strip() in ("model name", "Hardware")), None)
        return model, cpu
    return None, platform.processor() or None


def drives():
    if sys.platform == "win32":
        kernel = ctypes.windll.kernel32
        mask = kernel.GetLogicalDrives()
        for i in range(26):
            if mask & (1 << i):
                path = chr(65 + i) + ":\\"
                kind = kernel.GetDriveTypeW(path)
                if kind in (2, 3, 4, 5, 6):
                    yield path, kind == 4
    else:
        for disk in psutil.disk_partitions(all=True):
            remote = disk.fstype in ("cifs", "smb3", "smbfs", "nfs", "nfs4")
            if remote or disk.device.startswith("/dev/") or disk.mountpoint == "/":
                yield disk.mountpoint, remote


def get_storage_info():
    def collect():
        result = {}
        for path, remote in drives():
            usage = bounded(("disk", path), lambda p=path: psutil.disk_usage(p), ttl=15)
            if usage and usage.total:
                result[path] = usage, remote
        return result
    return bounded("storage", collect, 1.2, 15) or {}


def get_shared_resources(storage, native, query):
    local = native.get("shares", [])
    if sys.platform.startswith("linux") and shutil.which("testparm"):
        output = query("testparm", "-s") or ""
        local = [s[1:-1] for s in output.splitlines() if s.startswith("[") and s.endswith("]")
                 and s.lower() not in ("[global]", "[printers]", "[print$]", "[homes]")]
    return {"Compartidos locales": ", ".join(local) or None,
            "Unidades remotas": ", ".join(path for path, (_, remote) in storage.items() if remote) or None}


def get_network_status(native, query):
    profiles = {p["InterfaceAlias"]: p for p in native.get("profiles", [])}
    types = {a["Name"]: a.get("InterfaceType") for a in native.get("adapters", [])}
    if sys.platform.startswith("linux") and shutil.which("nmcli"):
        lines = query("nmcli", "-t", "--escape", "no", "-f", "DEVICE,TYPE,CONNECTION", "device", "status")
        for line in (lines or "").splitlines():
            if line.count(":") >= 2:
                name, kind, profile = line.split(":", 2)
                types[name] = {"wifi": 71, "ethernet": 6}.get(kind)
                profiles[name] = {"Name": profile}
    result = {}
    addresses_v4 = []
    internet = None
    try:
        stats = psutil.net_if_stats()
        for name, addresses in psutil.net_if_addrs().items():
            if name.lower().startswith(("loopback", "lo ")) or name == "lo":
                continue
            ips = [a.address for a in addresses if a.family == socket.AF_INET
                   and not a.address.startswith("127.") and a.address != "0.0.0.0"]
            up = stats[name].isup if name in stats else None
            if up:
                addresses_v4.extend(ips)
            profile = profiles.get(name, {})
            if up and profile.get("IPv4Connectivity") in (4, "Internet"):
                internet = "Según Windows"
            if sys.platform.startswith("linux") and not types.get(name):
                if Path("/sys/class/net", name, "wireless").is_dir():
                    types[name] = 71
                elif name.startswith(("eth", "en")):
                    types[name] = 6
            kind = {71: "Wi-Fi", 6: "Ethernet"}.get(types.get(name), "Interfaz")
            state = "Activa" if up else "Inactiva" if up is False else "No disponible"
            result[f"{kind} · {name}"] = " · ".join(filter(None, (state, ", ".join(ips) or "IPv4 no disponible",
                                                                    profile.get("Name"))))
    except (psutil.Error, OSError):
        pass
    local = "Red local" if addresses_v4 else "Sin IPv4 local" if result else None
    return result, local, internet, ", ".join(addresses_v4) or None
