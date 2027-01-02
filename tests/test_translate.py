import json
import tempfile
import threading
import unittest
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from bellelangue import config, errors, model, worker
from bellelangue.errors import SettingsError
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

    @patch("http.client.HTTPSConnection")
    def test_rejected_key_opens_settings_other_failures_retry(self, client):
        settings = prefs("deepl", use_key=True)
        for status, problem in ((401, SettingsError), (403, SettingsError), (429, ValueError), (500, ValueError)):
            with self.subTest(status=status):
                response = client.return_value.getresponse.return_value
                response.status = status
                response.read.return_value = b"{}"
                with self.assertRaises(problem) as caught:
                    model.translate(settings, "Zug", "dummy")
                self.assertEqual(errors.action_of(caught.exception), "settings" if status in (401, 403) else "retry")

    @patch("bellelangue.model.send")
    def test_same_language_is_refused_before_any_request(self, send):
        settings = prefs("deepl", use_key=True)
        for source in ("fr", "en"):
            for provider in ("deepl", "libre", "llama"):
                with self.subTest(source=source, provider=provider):
                    options = {"model": "test"} if provider == "llama" else {}
                    current = prefs(provider, use_key=True, source=source, target=source, **options)
                    with self.assertRaises(errors.ChoiceError) as caught:
                        model.translate(current, "Zug", "dummy")
                    self.assertIn(f"Source and target are both {config.LANGUAGES[source]}", str(caught.exception))
                    self.assertIsNone(errors.action_of(caught.exception))
        send.assert_not_called()

    def test_settings_problems_open_settings(self):
        self.assertEqual(errors.action_of(errors.SettingsError("x")), "settings")
        self.assertIsNone(errors.action_of(errors.ChoiceError("x")))
        self.assertEqual(errors.action_of(ValueError("x")), "retry")
        with self.assertRaises(SettingsError):
            config.Settings(provider="openai", url=config.PROVIDERS["openai"][1], model="x").validate()
        settings = prefs("deepl", use_key=True)
        with patch("bellelangue.model.send") as send, self.assertRaises(SettingsError):
            model.translate(settings, "hello sk-abcdefghijklmn")
        send.assert_not_called()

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

    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate")
    def test_errors_name_the_action_that_helps(self, translate, _):
        for problem, action in (
            (SettingsError("Download French → English in Bellelangue settings."), "settings"),
            (errors.ChoiceError("Detected English. Choose a different source or target language."), None),
            (ValueError("Couldn’t reach the provider. Check the server and API address."), "retry"),
        ):
            with self.subTest(problem=type(problem).__name__):
                translate.side_effect = problem
                result = worker.process(b'{"text":"Bonjour"}')
                self.assertEqual(result.get("action"), action)
                self.assertEqual(result["error"], str(problem))
                self.assertEqual(result["text"], "Bonjour")
        translate.side_effect = RuntimeError("private detail")
        result = worker.process(b'{"text":"Bonjour"}')
        self.assertNotIn("action", result)
        self.assertNotIn("private detail", result["error"])
        for data in (b"", b'{"text":"x" * 5000}', b'{"text":"x\x00y"}'):
            result = worker.process(data)
            self.assertIn("error", result)
            self.assertNotIn("action", result)

    def test_image_limits(self):
        with self.assertRaises(ValueError):
            worker.read_image(b"\x89PNG\r\n\x1a\n" + b"\xff" * 16, "fra")
