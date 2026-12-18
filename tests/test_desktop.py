import socket
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import Mock, patch

from desktop import check_health, create_app, scio_server, single_instance, window_size


class DesktopTests(unittest.TestCase):
    def assert_closed(self, port):
        with self.assertRaises(OSError):
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                pass
        self.assertFalse(any(t.name == "Scio Waitress" for t in threading.enumerate()))

    def test_window_lifetime(self):
        with scio_server(create_app, 0) as port:
            client = HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                client.request("GET", "/", headers={"Host": "127.0.0.1:8080"})
                response = client.getresponse()
                self.assertEqual(response.status, 200)
                self.assertIn(b"QuasarPunk", response.read())
            finally:
                client.close()
        self.assert_closed(port)
        with scio_server(create_app, port) as reopened:
            self.assertEqual(reopened, port)

    def test_window_error(self):
        with self.assertRaisesRegex(RuntimeError, "window"):
            with scio_server(create_app, 0) as port:
                raise RuntimeError("window")
        self.assert_closed(port)

    def test_health_error_before_window(self):
        with patch("desktop.check_health", side_effect=RuntimeError("health")) as health:
            with self.assertRaisesRegex(RuntimeError, "health"):
                with scio_server(create_app, 0):
                    self.fail("No debe abrirse la ventana")
        self.assert_closed(health.call_args.args[0])

    def test_existing_scio_survives_close_and_error(self):
        factory = Mock()
        with scio_server(create_app, 0) as port:
            with scio_server(factory, port):
                check_health(port)
            check_health(port)
            with self.assertRaisesRegex(RuntimeError, "window"):
                with scio_server(factory, port):
                    raise RuntimeError("window")
            check_health(port)
        factory.assert_not_called()

    def test_busy(self):
        factory = Mock()
        with socket.socket() as other:
            other.bind(("127.0.0.1", 0))
            other.listen()
            other.settimeout(4)
            address = other.getsockname()

            def reply():
                conn, _ = other.accept()
                with conn:
                    conn.recv(4096)
                    conn.sendall(b"HTTP/1.0 200 OK\r\nContent-Type: application/json\r\n"
                                 b"X-Content-Type-Options: nosniff\r\n\r\n"
                                 b'{"service":"other"}')

            worker = threading.Thread(target=reply)
            worker.start()
            try:
                with self.assertRaisesRegex(RuntimeError, "compatible"):
                    with scio_server(factory, address[1]):
                        self.fail("Puerto ocupado por otro programa")
                factory.assert_not_called()
                with socket.create_connection(address, timeout=1):
                    pass
            finally:
                worker.join()

    def test_duplicate_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with single_instance(path):
                with self.assertRaisesRegex(RuntimeError, "Ya hay"):
                    with single_instance(path):
                        self.fail("Instancia duplicada")
            with single_instance(path):
                pass

    def test_window_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "window.json"
            for data in ("", "null", "[-1, 10]", "[true, false]"):
                path.write_text(data, encoding="utf-8")
                self.assertEqual(window_size(path), (1280, 800))
            path.write_text("[960, 650]", encoding="utf-8")
            self.assertEqual(window_size(path), (960, 650))
