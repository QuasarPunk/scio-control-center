import json
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.main import ORIGIN, create_app
from app.services import launcher, platform_detection as host, settings, system


class HermesTests(unittest.TestCase):
    def test_platforms(self):
        with patch.object(host.sys, "platform", "win32"):
            self.assertEqual(host.detect({}), "Windows")
        with patch.object(host.sys, "platform", "darwin"):
            self.assertEqual(host.detect({}), "Otro")

    @patch.object(host.sys, "platform", "linux")
    @patch.object(host, "read", return_value="Raspberry Pi 5")
    def test_pi_needs_integration(self, read):
        with patch.object(host.shutil, "which", return_value=None):
            self.assertEqual(host.detect({}), "Linux")
            self.assertEqual(host.detect({"dorsett": True}), "Dorsett")
        with patch.object(host.shutil, "which", return_value="/usr/bin/dorsett-network"):
            self.assertEqual(host.detect({}), "Dorsett")
            self.assertEqual(host.detect({"dorsett": False}), "Linux")
            read.return_value = None
            self.assertEqual(host.detect({}), "Linux")

    @patch.object(host.sys, "platform", "linux")
    @patch.object(host.platform, "machine", return_value="aarch64")
    @patch.object(host, "read", return_value="Raspberry Pi 5")
    @patch.object(host, "get_storage_info", return_value={})
    @patch.object(system, "query", return_value=None)
    @patch.object(system, "dorsett_mode", return_value="MOBILE")
    def test_arm_profile(self, mode, *_):
        self.assertEqual(system.get_system_info({"dorsett": True})["Conectividad"], "MOBILE")
        generic = system.get_system_info({"dorsett": False})
        self.assertEqual(generic["Arquitectura"], "aarch64")
        self.assertEqual(generic["Plataforma"], "Linux")
        mode.assert_called_once()

    def test_real_metrics(self):
        data = system.get_system_info()
        self.assertEqual(data["Hostname"], socket.gethostname())
        self.assertIn("GiB", data["RAM"])
        self.assertTrue(0 <= float(data["CPU"].split()[0]) <= 100)
        self.assertTrue(data["Procesadores lógicos"])
        if data["Plataforma"] != "Dorsett":
            self.assertNotIn(data["Conectividad"], ("HOME", "MOBILE", "NOMAD"))

    def test_local_without_internet(self):
        address = SimpleNamespace(address="192.0.2.1", family=socket.AF_INET)
        with patch.object(host.psutil, "net_if_stats", return_value={"test": SimpleNamespace(isup=True)}), \
             patch.object(host.psutil, "net_if_addrs", return_value={"test": [address]}):
            interfaces, local, internet, ip = host.get_network_status({}, lambda *a: "")
            self.assertTrue(interfaces)
            self.assertEqual(ip, address.address)
            self.assertEqual(local, "Red local")
            self.assertIsNone(internet)

    def test_storage_and_shares(self):
        with patch.object(host, "_pending", {}), \
             patch.object(host, "drives", return_value=[("C:", False), ("Z:", True), ("X:", True)]), \
             patch.object(host.psutil, "disk_usage", side_effect=[SimpleNamespace(total=9),
                                                                  SimpleNamespace(total=8), OSError()]):
            storage = host.get_storage_info()
            self.assertEqual(set(storage), {"C:", "Z:"})
            shares = host.get_shared_resources(storage, {"shares": ["Public"]}, lambda *a: "[Public]")
            self.assertEqual(shares["Unidades remotas"], "Z:")
            self.assertEqual(shares["Compartidos locales"], "Public")

    def test_slow_drive(self):
        release = threading.Event()
        try:
            self.assertIsNone(host.bounded("slow", release.wait, 0.02))
            self.assertIsNone(host.bounded("slow", lambda: True, 0.02))
        finally:
            release.set()

    @patch.object(launcher.sys, "platform", "linux")
    def test_catalog(self):
        with patch.object(launcher.shutil, "which", side_effect=lambda name: name if name in ("konsole", "foot") else None):
            self.assertEqual(launcher.command_for("terminal", None, {"terminal": "konsole"}), ["konsole"])
            self.assertEqual(launcher.command_for("terminal", None, {"terminal": "bad"}), ["foot"])
            self.assertIsNone(launcher.command_for("vscode", None))

    @unittest.skipUnless(os.name == "nt", "Windows")
    def test_windows_terminal(self):
        with patch.object(launcher.shutil, "which", return_value="wt.exe"):
            self.assertEqual(launcher.command_for("terminal", None)[0], "wt.exe")
            self.assertEqual(len(launcher.command_for("terminal", None, {"terminal": "powershell"})), 1)
        with patch.object(launcher.shutil, "which", return_value=None):
            self.assertTrue(launcher.command_for("terminal", None)[0].endswith("powershell.exe"))

    def test_configured_roots(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("old", "new"):
                (root / name).mkdir()
            (root / "new/example").write_bytes(b"ok")
            cfg = root / "settings.json"
            cfg.write_text(json.dumps({"shared_directory": str(root / "old"),
                                       "shares": {"Remote": str(root / "new"), "Missing": str(root / "missing")}}))
            client = create_app(cfg).test_client()
            self.assertFalse(launcher.accessible(root / "missing"))
            client.get("/?ubicacion=Remote", base_url=ORIGIN)
            with client.session_transaction(base_url=ORIGIN) as session:
                token = session["csrf"]
            with patch.object(launcher, "launch", return_value=None) as launch:
                for label, status in (("Unknown", 404), ("Remote", 303)):
                    response = client.post("/lanzar/samba", query_string={"ubicacion": label},
                                           headers={"Origin": ORIGIN}, base_url=ORIGIN,
                                           data={"csrf": token, "return_to": "files"})
                    self.assertEqual(response.status_code, status)
                launch.assert_called_once_with("samba", root / "new")
            self.assertEqual(client.get("/descarga?ruta=example", base_url=ORIGIN).status_code, 404)
            with client.get("/descarga?ubicacion=Remote&ruta=example", base_url=ORIGIN) as response:
                self.assertEqual(response.data, b"ok")
            for key in ("../", "Missing", "Unknown"):
                response = client.get("/descarga", query_string={"ubicacion": key, "ruta": "example"}, base_url=ORIGIN)
                self.assertEqual(response.status_code, 404)
            self.assertEqual(client.get("/?ubicacion=Unknown", base_url=ORIGIN).status_code, 404)

    @unittest.skipUnless(os.name == "nt", "Windows")
    def test_explorer_arguments(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(launcher.subprocess, "Popen") as start:
            self.assertIsNone(launcher.open_application("samba", Path(temp)))
            args = start.call_args.args[0]
            self.assertEqual(Path(args[0]).name, "explorer.exe")
            self.assertEqual(args[1:], [temp])
            self.assertNotIn("shell", start.call_args.kwargs)

    def test_no_automatic_access(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(settings, "settings_directory", return_value=Path(temp)):
            self.assertEqual(settings.load(Path(temp)), ({}, {}))
