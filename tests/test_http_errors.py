"""Sanitized provider HTTP error classification and Retry-After handling."""

import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

from bellelangue import model


class ErrorMessageTests(unittest.TestCase):
    def test_translation_status_classification(self):
        self.assertIn("API key", model.http_error_message(401))
        self.assertIn("permissions", model.http_error_message(403))
        self.assertIn("billing", model.http_error_message(402))
        self.assertIn("rate limit", model.http_error_message(429))
        self.assertIn("server error", model.http_error_message(500))
        self.assertIn("server error", model.http_error_message(503))
        for status in (400, 404, 422, 307, 418):
            self.assertIn(f"HTTP {status}", model.http_error_message(status))

    def test_discovery_uses_catalog_wording(self):
        self.assertIn("load models", model.http_error_message(401, discovery=True))
        self.assertIn("HTTP 401", model.http_error_message(401, discovery=True))
        self.assertIn("rate limit", model.http_error_message(429, discovery=True))
        self.assertIn("temporarily unavailable", model.http_error_message(503, discovery=True))
        self.assertIn("HTTP 307", model.http_error_message(307, discovery=True))

    def test_retry_after_is_only_a_short_integer(self):
        self.assertIn("about 5 seconds", model.http_error_message(429, "5"))
        self.assertIn("about 120 seconds", model.http_error_message(429, "120"))
        for value in ("0", "121", "99999", "120.5", None, "",
                      "Wed, 21 Oct 2099 07:28:00 GMT", "5, 6"):
            self.assertNotIn("seconds", model.http_error_message(429, value), value)

    def test_untrusted_header_text_is_never_echoed(self):
        for evil in ("10\nX-Evil: pwned", "<script>x</script>", "5\r\nBad: yes"):
            message = model.http_error_message(429, evil)
            self.assertNotIn("pwned", message)
            self.assertNotIn("script", message.lower())
            self.assertNotIn("Bad", message)

    def test_messages_keep_no_body_or_endpoint(self):
        message = model.http_error_message(401, "7")
        self.assertNotIn("example.org", message)
        self.assertNotIn("secret-body", message)
        self.assertNotIn("seconds", message)

    def test_retry_hint_only_for_throttle_or_outage(self):
        self.assertIn("seconds", model.http_error_message(503, "9"))
        self.assertNotIn("seconds", model.http_error_message(401, "9"))
        self.assertNotIn("seconds", model.http_error_message(400, "9"))


class SendErrorIntegrationTests(unittest.TestCase):
    def test_429_retry_after_read_from_real_response(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                if length:
                    self.rfile.read(length)
                self.send_response(429)
                self.send_header("Retry-After", "7")
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        try:
            url = urlsplit(f"http://127.0.0.1:{server.server_port}/v1/chat/completions")
            with self.assertRaisesRegex(ValueError, "about 7 seconds"):
                model.send(url, url.path, {"Accept": "application/json"}, body={"q": 1})
        finally:
            server.server_close()
            thread.join(timeout=2)

    def test_401_from_real_response_names_key_not_body(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.send_response(401)
                self.send_header("Content-Length", "12")
                self.end_headers()
                self.wfile.write(b"secret-body!")

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        try:
            url = urlsplit(f"http://127.0.0.1:{server.server_port}/v1/models")
            with self.assertRaisesRegex(ValueError, "API key"):
                model.send(url, url.path, {"Accept": "application/json"})
        finally:
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
