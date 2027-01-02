import io
import json
import tempfile
import threading
import types
import unittest
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from bellelangue import __version__, config, model, worker
from bellelangue.keys import keyring


def prefs(name, **options):
    settings = config.Settings(provider=name, url=config.PROVIDERS[name][1])
    settings = replace(settings, **options)
    return replace(settings, consent=settings.destination) if settings.remote else settings


class PreferencesTests(unittest.TestCase):
    def test_save_load_and_damage(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(config, "PATH", Path(folder) / "prefs"),
        ):
            self.assertEqual(config.load(), config.Settings())
            settings = prefs("deepl-free", use_key=True, ocr="fra+deu")
            config.save(settings)
            self.assertEqual(config.load(), settings)
            self.assertEqual(config.PATH.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("api_key", json.loads(config.PATH.read_text()))
            for content in (
                "[]",
                "broken",
                '{"use_key":1}',
                '{"ocr":"--help"}',
                '{"source":[]}',
                '{"target":"zz"}',
            ):
                config.PATH.write_text(content)
                with self.assertRaises(ValueError):
                    config.load()

    def test_endpoints_and_consent(self):
        current = prefs(
            "custom", url="https://example.org/v1/chat/completions", model="local"
        ).validate()
        for changes in (
            {"model": "another"},
            {"url": "https://other.example.org/v1/chat/completions"},
            {"provider": "venice"},
            {"consent": ""},
            {"target": "bogus"},
            {"source": None},
        ):
            with self.assertRaises(ValueError):
                replace(current, **changes).validate()
        for url in (
            "https://x",
            "https://user:password@example.org/chat",
            "http://example.org/chat",
            "http://localhost/chat",
            "https://x/chat?key=a",
            "http://127.0.0.1:0/translate",
            "https://x/chat#foo",
            "https://x/\r\nchat",
        ):
            with self.assertRaises(ValueError):
                prefs("custom", url=url, model="test").validate()
        prefs("custom", url="http://[::1]:8888/path", model="test").validate()

    def test_providers_and_local_scope(self):
        with self.assertRaises(ValueError):
            prefs("ollama", model="x:cloud").validate()
        with self.assertRaises(ValueError):
            prefs("llama", model="x", url="https://other.example.org/chat").validate()
        with self.assertRaises(ValueError):
            prefs("openai", model="x").validate()
        with self.assertRaises(ValueError):
            config.Settings(url="https://example.org/chat").validate()

    @patch("bellelangue.keys.subprocess.run")
    def test_key_scoped_by_provider_and_endpoint(self, run):
        settings = prefs("openai", model="test", use_key=True)
        run.return_value.returncode = 0
        keyring(settings, "store", "dummy")
        args = run.call_args.args[0]
        self.assertNotIn("dummy", args)
        self.assertEqual(run.call_args.kwargs["input"], "dummy")
        self.assertEqual(
            args[-6:], ["application", "bellelangue", "provider", "openai", "endpoint", settings.url]
        )


class ProviderTests(unittest.TestCase):
    @patch("bellelangue.model.send")
    def test_deepl(self, send):
        send.return_value = {"translations": [{"text": "Train", "detected_source_language": "DE"}]}
        for provider in ("deepl-free", "deepl"):
            response = model.translate(prefs(provider, use_key=True), "Zug", "dummy")
            self.assertEqual(response["detected"], "de")
            self.assertEqual(response["translation"], "Train")
            _, path, headers, body = send.call_args.args
            self.assertEqual(path, "/v2/translate")
            self.assertEqual(headers["Authorization"], "DeepL-Auth-Key dummy")
            self.assertEqual(body, {"text": ["Zug"], "target_lang": "EN"})

    @patch("bellelangue.model.send")
    def test_chat_envelopes(self, send):
        item = {"translation": "train", "source": "de", "note": "noun"}
        content = json.dumps(item)
        for provider in ("openai", "openrouter", "anthropic", "venice", "ollama", "llama", "custom"):
            extra = {"url": "https://example.org/chat/completions"} if provider == "custom" else {}
            settings = prefs(provider, model="test", use_key=True, **extra)
            send.return_value = {
                "ollama": {"message": {"content": content}},
                "anthropic": {"content": [{"type": "text", "text": content}]},
            }.get(provider, {"choices": [{"message": {"content": content}}]})
            result = model.translate(settings, "Zug", "dummy")
            self.assertEqual(result, {"translation": "train", "detected": "de", "note": "noun"})
            _, _, headers, body = send.call_args.args
            self.assertNotIn("dummy", json.dumps(body))
            self.assertEqual(json.loads(body["messages"][-1]["content"]), {"text": "Zug"})
            self.assertNotIn("Zug", body.get("system") or body["messages"][0]["content"])
            self.assertIn("x-api-key" if provider == "anthropic" else "Authorization", headers)

    @patch("bellelangue.model.send")
    def test_private_or_invalid_input_never_sent(self, send):
        settings = prefs("deepl", use_key=True)
        for text in (
            "",
            " \n",
            "\x00",
            "x" * 4001,
            "Authorization: confidential",
            "hello sk-abcdefghijklmn",
            "Password=abc",
        ):
            with self.assertRaises(ValueError):
                model.translate(settings, text, "dummy")
        send.assert_not_called()

    @patch("bellelangue.model.send")
    def test_no_malformed_or_truncated_results(self, send):
        settings = prefs("llama", model="test")
        for value in (None, ["hi"], "", "x\x00y", "x" * 16001):
            message = {"content": json.dumps({"translation": value})}
            send.return_value = {"choices": [{"message": message}]}
            with self.assertRaises(ValueError):
                model.translate(settings, "Hallo")
        for value in ({}, {"choices": []}, {"choices": [{"finish_reason": "length"}]}):
            send.return_value = value
            with self.assertRaises(ValueError):
                model.translate(settings, "Hallo")

    def test_real_loopback_request(self):
        received = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                received.append((self.path, json.loads(body)))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"translatedText":"good day","detectedLanguage":{"language":"fr"}}')

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            url = f"http://127.0.0.1:{server.server_port}/translate"
            thread = threading.Thread(target=server.handle_request, daemon=True)
            thread.start()
            result = model.translate(prefs("libre", url=url), "bonjour")
            thread.join(timeout=2)
            self.assertEqual(result["translation"], "good day")
            self.assertEqual(
                received,
                [("/translate", {"q": "bonjour", "source": "auto", "target": "en", "format": "text"})],
            )

    @patch("http.client.HTTPConnection")
    def test_socket_timeout_names_timeout_for_translation_and_discovery(self, client):
        client.return_value.getresponse.side_effect = TimeoutError("timed out")
        with self.assertRaisesRegex(ValueError, "timed out waiting for the provider.*smaller model"):
            model.translate(prefs("llama", model="test"), "Hallo")
        client.return_value.close.assert_called_once()

        client.reset_mock()
        client.return_value.getresponse.side_effect = TimeoutError("timed out")
        with self.assertRaisesRegex(ValueError, "Loading the model list timed out"):
            model.list_models(prefs("llama", model="test"))
        client.return_value.close.assert_called_once()

        client.reset_mock()
        client.return_value.getresponse.side_effect = ConnectionRefusedError("refused")
        with self.assertRaisesRegex(ValueError, "Couldn’t reach the provider"):
            model.translate(prefs("llama", model="test"), "Hallo")
        client.return_value.close.assert_called_once()


class WorkerTests(unittest.TestCase):
    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate", return_value={})
    def test_normalize_selection_line_endings(self, translate, _):
        result = worker.process(json.dumps({"text": "Bonjour\r\nLe monde\r!"}).encode())
        self.assertEqual(result["text"], "Bonjour\nLe monde\n!")
        self.assertEqual(translate.call_args.args[1], result["text"])

    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate")
    def test_in_memory_image(self, translate, _):
        with patch("bellelangue.worker.read_image", return_value="selected") as read:
            translate.return_value = {"translation": "choisi"}
            result = worker.process(b"pixels", image=True)
            read.assert_called_once_with(b"pixels", "eng")
            self.assertEqual(result["text"], "selected")
            self.assertEqual(translate.call_args.args[1], "selected")
            self.assertNotIn(b"pixels", json.dumps(result).encode())
        for data in (b"", b"garbage", b"\x89PNG\r\n\x1a\n" + b"x" * 32):
            self.assertIn("error", worker.process(data, image=True))
        translate.assert_called_once()

    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate")
    def test_switch_languages_and_retain_text_on_failure(self, translate, _):
        translate.side_effect = ValueError("No language pack")
        result = worker.process(b'{"text":"Bonjour","source":"fr","target":"de"}')
        self.assertEqual(result["target"], "de")
        self.assertEqual(result["text"], "Bonjour")
        self.assertEqual(result["error"], "No language pack")
        self.assertEqual(translate.call_args.args[0].source, "fr")
        for data in (b"{}", b"\xff", b'{"text":3}', b'{"text":"hey","target":"bad"}'):
            self.assertIn("error", worker.process(data))
        translate.assert_called_once()

    def test_image_limits(self):
        with self.assertRaises(ValueError):
            worker.read_image(b"\x89PNG\r\n\x1a\n" + b"\xff" * 16, "fra")

    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate")
    def test_oversized_capture_names_area_limit(self, translate, _):
        with patch("bellelangue.worker.read_image", return_value="a" * 4001):
            result = worker.process(b"png", image=True)
        self.assertIn("area", result["error"].lower())
        self.assertIn("4,000", result["error"])
        self.assertNotIn("Select up to", result["error"])
        translate.assert_not_called()

    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate")
    def test_oversized_selection_keeps_selection_message(self, translate, _):
        result = worker.process(json.dumps({"text": "a" * 4001}).encode())
        self.assertEqual(result["error"], "Select up to 4,000 characters.")
        translate.assert_not_called()

    def test_main_validates_cli_arguments(self):
        stderr = io.StringIO()
        stdin = io.BytesIO(json.dumps({"text": "bonjour"}).encode())
        stdout = io.StringIO()
        with (
            patch.object(worker.sys, "stderr", stderr),
            patch.object(worker.sys, "stdin", types.SimpleNamespace(buffer=stdin)),
            patch.object(worker.sys, "stdout", stdout),
            patch.object(worker, "process", return_value={"translation": "hello"}) as proc,
        ):
            for bad in ([], ["--help"], ["--selection", "--area"], ["--unknown"]):
                with self.subTest(argv=bad):
                    stderr.seek(0)
                    stderr.truncate(0)
                    code = worker.main(bad)
                    self.assertEqual(code, 2)
                    self.assertIn("Usage:", stderr.getvalue())
            proc.assert_not_called()

            code = worker.main(["--selection"])
            self.assertEqual(code, 0)
            proc.assert_called_once()
            self.assertFalse(proc.call_args.args[1])
            self.assertEqual(json.loads(stdout.getvalue()), {"translation": "hello"})

            stdin = io.BytesIO(b"png")
            with patch.object(worker.sys, "stdin", types.SimpleNamespace(buffer=stdin)):
                stdout.seek(0)
                stdout.truncate(0)
                code = worker.main(["--area"])
            self.assertEqual(code, 0)
            self.assertTrue(proc.call_args.args[1])
