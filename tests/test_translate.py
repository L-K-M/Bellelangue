import json
import tempfile
import threading
import unittest
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from bellelangue import config, model, worker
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

    def test_secret_filter_blocks_keys(self):
        # The pieces are joined at run time so that the fixtures do not look
        # like whole credentials to secret scanners on the way to the remote.
        for text in (
            "sk-abcdefghijklmn",
            "ghp_a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8",
            "AKIAIOSFODNN7EXAMPLE",
            "".join(("xox", "b-123456789012-123456789012-aBcDeFgHiJkLmNoPqRsTuVwX")),
            "".join(("AI", "zaSyD-1234567890abcdefghijklmnopqrstuv")),
            "".join(("sk_", "live_abcdefghij1234567890ABCD")),
            "".join(("gs", "k_aB3dEfGhIjKlMnOpQrStUvWxYz0123456789aBcDeFgHiJkLmN")),
            "".join(("ey", "JhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0")),
            "-----BEGIN RSA PRIVATE KEY-----",
            "Authorization: Bearer abc.def.ghi",
            "api_key = hunter2",
            "4111 1111 1111 1111",
            "5500-0000-0000-0004",
            "6eWGP4xkGXY4nttSt2JxkSSVDMf2h5M9",
            "8e5bfd36c693030942b9dba03eeb9caf",
            "https://example.org/download?key=6eWGP4xkGXY4nttSt2JxkSSVDMf2h5M9",
        ):
            with self.subTest(text=text):
                self.assertTrue(model.contains_secret(text))

    def test_secret_filter_allows_ordinary_text(self):
        for text in (
            "Donaudampfschifffahrtsgesellschaftskapitän",
            "Supercalifragilisticexpialidocious",
            "https://example.com/2024/03/a-very-long-article-title-about-something",
            "https://example.com/search?q=hello+world&page=2",
            "https://example.org/6eWGP4xkGXY4nttSt2JxkSSVDMf2h5M9/notes",
            "commit 7293bdd1a2c3d4e5f60718293a4b5c6d7e8f9012",
            "sha256:9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
            "550e8400-e29b-41d4-a716-446655440000",
            "1704182400000",
            "+49 30 123456789",
            "DE89 3704 0044 0532 0130 00",
            "how-to-translate-a-very-long-sentence-in-gnome-shell-49",
            "2024-01-01-2025-12-31-2026-03-04",
            "The quick brown fox jumps over the lazy dog. 1234567890",
        ):
            with self.subTest(text=text):
                self.assertFalse(model.contains_secret(text))

    @patch("bellelangue.model.send")
    def test_ordinary_text_reaches_a_remote_provider(self, send):
        send.return_value = {"translations": [{"text": "Train", "detected_source_language": "DE"}]}
        text = "https://example.com/2024/03/a-very-long-article-title-about-something"
        self.assertEqual(model.translate(prefs("deepl", use_key=True), text, "dummy")["translation"], "Train")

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
