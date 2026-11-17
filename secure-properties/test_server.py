import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

import server


class RoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def post(self, payload):
        req = urllib.request.Request(
            "http://127.0.0.1:%d/api/run" % self.port,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_documented_vector(self):
        status, body = self.post({"operation": "encrypt", "algorithm": "Blowfish", "mode": "CBC",
                                  "key": "mulesoft", "value": "some value to encrypt"})
        self.assertEqual(status, 200)
        self.assertEqual(body["result"], "![8q5e1+jy0cND2iV2WPThahmz6XsDwB6Z]")

    def test_aes_round_trip(self):
        key = "0123456789abcdef"
        _, enc = self.post({"operation": "encrypt", "algorithm": "AES", "mode": "CBC", "key": key, "value": "teste123"})
        _, dec = self.post({"operation": "decrypt", "algorithm": "AES", "mode": "CBC", "key": key, "value": enc["result"]})
        self.assertEqual(dec["result"], "teste123")

    def test_rejects_hash_character(self):
        status, body = self.post({"operation": "encrypt", "algorithm": "AES", "mode": "CBC", "key": "a#b", "value": "x"})
        self.assertEqual(status, 400)

    def test_static_assets_served(self):
        import urllib.request as u
        with u.urlopen("http://127.0.0.1:%d/static/tokens.css" % self.port) as r:
            self.assertIn(b"--ds-brand-light-accent", r.read())

    def test_path_traversal_blocked(self):
        import urllib.error, urllib.request as u
        with self.assertRaises(urllib.error.HTTPError) as cm:
            u.urlopen("http://127.0.0.1:%d/static/../server.py" % self.port)
        self.assertEqual(cm.exception.code, 404)

    def test_rejects_unknown_algorithm(self):
        status, _ = self.post({"operation": "encrypt", "algorithm": "ROT13", "mode": "CBC", "key": "k", "value": "x"})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()


class JarDownload(unittest.TestCase):
    def test_checksum_mismatch_keeps_nothing(self):
        import io, os, tempfile
        from unittest import mock
        import server as s
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "tool.jar")
            fake = io.BytesIO(b"not the real jar")
            with mock.patch.object(s.urllib.request, "urlopen", return_value=fake):
                with self.assertRaises(RuntimeError):
                    s.download_jar(dest)
            self.assertFalse(os.path.exists(dest))
            self.assertFalse(os.path.exists(dest + ".part"))

    def test_non_interactive_refuses_to_download(self):
        import os, tempfile
        from unittest import mock
        import server as s
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(s, "JAR", os.path.join(d, "missing.jar")), \
                 mock.patch.object(s.sys.stdin, "isatty", return_value=False), \
                 mock.patch("builtins.print"):
                with self.assertRaises(SystemExit):
                    s.ensure_jar()
