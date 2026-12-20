import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.main import ORIGIN, create_app
from app.services import launcher, system


class WebTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.shared = root / "shared"
        self.shared.mkdir()
        (self.shared / "sub").mkdir()
        (self.shared / "sub" / "note.txt").write_bytes(b"Scio")
        (root / "private.txt").write_bytes(b"private")
        config = root / "settings.json"
        config.write_text(json.dumps({"shared_directory": str(self.shared)}), encoding="utf-8")
        self.client = create_app(config).test_client()

    def get(self, path, **kwargs):
        return self.client.get(path, base_url=ORIGIN, **kwargs)

    def test_navigation_and_offline_assets(self):
        for path in ("/", "/static/css/scio.css", "/static/icons/quasar.svg",
                     "/static/icons/actions.svg", "/static/js/clock.js"):
            with self.subTest(path=path), self.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        for path, section in (("/sistema", "sistema"), ("/asistente", "asistente"),
                              ("/lanzador", "acciones")):
            with self.subTest(path=path):
                self.assertEqual(self.get(path).location, f"/#{section}")
        with self.get("/") as response:
            for section in ("sistema", "asistente", "acciones", "archivos"):
                self.assertIn(f'id="{section}"', response.text)
            for link in ("https://github.com/", "https://web.whatsapp.com/", "https://chatgpt.com/"):
                self.assertIn(f'href="{link}"', response.text)
            for action in launcher.ACTIONS:
                self.assertIn(f'action="/lanzar/{action}"', response.text)
                self.assertIn(f'href="/static/icons/actions.svg#{action}"', response.text)
            self.assertIn('href="/?ruta=sub#archivos"', response.text)

    def test_dashboard_uses_system_snapshot(self):
        with patch.object(system, "snapshot", wraps=system.snapshot) as snapshot:
            response = self.get("/")
        snapshot.assert_called_once_with(detail=True)
        for value in (system.socket.gethostname(), system.platform.machine(),
                      "CPU", "RAM", "Temperatura", "Procesador"):
            self.assertIn(value, response.text)


    def test_download_and_directory(self):
        with self.get("/?ruta=sub") as response:
            self.assertIn("note.txt", response.text)
        with self.get("/descarga?ruta=sub/note.txt") as response:
            self.assertEqual(response.data, b"Scio")
            self.assertIn("attachment", response.headers["Content-Disposition"])

    def test_traversal(self):
        for path in ("../private.txt", "/private.txt", "sub/../note.txt", r"..\private.txt",
                     "C:/private.txt", "sub//note.txt", "sub", "sub/note.txt::$DATA"):
            with self.subTest(path=path):
                self.assertEqual(self.get("/descarga", query_string={"ruta": path}).status_code, 404)
        for route in ("/", "/archivos"):
            self.assertEqual(self.get(route, query_string={"ruta": ".."}).status_code, 404)

    def test_symlink_escape(self):
        try:
            (self.shared / "escape").symlink_to(self.shared.parent, target_is_directory=True)
            (self.shared / "secret").symlink_to(self.shared.parent / "private.txt")
        except OSError:
            if os.name != "nt":
                raise
            self.skipTest("Windows no permite crear enlaces simbólicos en esta sesión")
        self.assertEqual(self.get("/descarga?ruta=escape/private.txt").status_code, 404)
        self.assertEqual(self.get("/descarga?ruta=secret").status_code, 404)
        self.assertEqual(self.get("/archivos?ruta=escape").status_code, 404)

    @unittest.skipUnless(os.name == "nt", "Junctions disponibles solo en Windows")
    def test_junction_escape(self):
        from _winapi import CreateJunction

        escape = self.shared / "escape"
        CreateJunction(str(self.shared.parent), str(escape))
        self.addCleanup(escape.rmdir)
        self.assertNotIn("escape/", self.get("/archivos").text)
        self.assertEqual(self.get("/archivos?ruta=escape").status_code, 404)
        self.assertEqual(self.get("/descarga?ruta=escape/private.txt").status_code, 404)

    def test_host_origin_csrf_and_allowlist(self):
        self.assertEqual(self.client.get("/").status_code, 400)
        self.assertEqual(self.get("/", headers={"Origin": "https://example.org"}).status_code, 403)
        token = re.search(r'name="csrf" value="([a-f0-9]+)"', self.get("/").text)[1]

        def post(action, origin, **form):
            headers = {"Origin": origin} if origin else {}
            return self.client.post(f"/lanzar/{action}", base_url=ORIGIN, headers=headers, data=form)

        with patch("app.services.launcher.launch") as launch:
            self.assertEqual(self.get("/lanzar/terminal").status_code, 405)
            self.assertEqual(post("terminal", None, csrf=token).status_code, 403)
            self.assertEqual(post("terminal", "https://example.org", csrf=token).status_code, 403)
            self.assertEqual(post("terminal", ORIGIN, csrf="ñ").status_code, 403)
            self.assertEqual(post("python", ORIGIN, csrf=token).status_code, 404)
            self.assertEqual(post("samba", ORIGIN, csrf=token, path="/").status_code, 400)
            launch.assert_not_called()
            launch.return_value = None
            response = post("terminal", ORIGIN, csrf=token)
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.location, "/#acciones")
            self.assertIn('role="status"', self.get("/").text)
            launch.assert_called_once_with("terminal", self.shared)
            response = post("samba", ORIGIN, csrf=token, return_to="files")
            self.assertEqual(response.location, "/#archivos")
            self.assertIn('role="status"', self.get("/").text)


class LinuxTests(unittest.TestCase):
    def test_launcher_argv(self):
        shared = Path("/home/ali/compartido")
        with patch.object(launcher.sys, "platform", "linux"), patch.object(launcher, "unavailable", return_value=None), \
             patch.object(launcher.shutil, "which", return_value="/usr/bin/pcmanfm"), \
             patch.object(launcher.subprocess, "Popen") as popen:
            launcher.launch("samba", shared)
            self.assertEqual(popen.call_args.args[0], ["/usr/bin/pcmanfm", str(shared)])
            self.assertNotIn("shell", popen.call_args.kwargs)

    def test_modes(self):
        with patch.object(system, "query", return_value="Modo actual: HOME") as query:
            self.assertEqual(system.dorsett_mode(), "HOME")
            query.assert_called_once_with("dorsett-network", "status")
        with patch.object(system, "query", side_effect=["802-11-wireless:wlan0:example-uuid", "ap", "Dorsett-AP"]):
            self.assertEqual(system.network(), ("NOMAD", "wlan0"))
        with patch.object(system, "query", side_effect=["802-11-wireless:wlan0:example-uuid", "infrastructure", "Red"]):
            self.assertEqual(system.network(), ("UNKNOWN", "wlan0"))

    def test_services(self):
        units = ("Id=NetworkManager.service\nLoadState=loaded\nActiveState=active\n\n"
                 "Id=ssh.service\nLoadState=loaded\nActiveState=inactive")
        with patch.object(system.sys, "platform", "linux"), \
             patch.object(system, "query", side_effect=[units, None, "423"]):
            self.assertEqual(system.services(), {"NetworkManager": "Activo", "SSH": "Inactivo",
                                                "Samba": None, "WayVNC": "Activo"})

