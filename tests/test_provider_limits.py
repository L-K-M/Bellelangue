import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from bellelangue import config, model


def prefs(name, **options):
    settings = config.Settings(provider=name, url=config.PROVIDERS[name][1])
    settings = replace(settings, **options)
    return replace(settings, consent=settings.destination) if settings.remote else settings


def payload(translation="train", note=""):
    return json.dumps({"translation": translation, "source": "de", "note": note})


class ProviderLimitTests(unittest.TestCase):
    def settings(self, provider):
        options = {"model": "test"}
        if provider == "anthropic":
            options["use_key"] = True
        return prefs(provider, **options)

    def envelope(self, provider, content, **metadata):
        if provider == "ollama":
            return {"message": {"content": content}, **metadata}
        if provider == "anthropic":
            return {"content": [{"type": "text", "text": content}], **metadata}
        return {"choices": [{"message": {"content": content}, **metadata}]}

    def assert_invalid(self, provider, envelope):
        with patch("bellelangue.model.send", return_value=envelope), self.assertRaises(ValueError):
            model.translate(self.settings(provider), "Zug", "dummy")

    def assert_valid(self, provider, envelope, translation="train"):
        with patch("bellelangue.model.send", return_value=envelope):
            result = model.translate(self.settings(provider), "Zug", "dummy")
        self.assertEqual(result["translation"], translation)
        self.assertEqual(result["detected"], "de")

    def test_fences_preserve_literal_backticks_and_internal_spaces(self):
        text = "a```" + " " * 15000 + "b"
        for fence in ("", "```", "```json"):
            with self.subTest(fence=fence):
                end = "```" if fence else ""
                content = f"  {fence}\n{payload(text)}\n{end}  "
                self.assert_valid("llama", self.envelope("llama", content), text)

    def test_non_string_and_trailing_prose_are_invalid(self):
        for content in (None, {}, payload() + " explanation"):
            self.assert_invalid("llama", self.envelope("llama", content))

    def test_chat_rejects_length_and_content_filter(self):
        for reason in ("length", "content_filter"):
            with self.subTest(reason=reason):
                self.assert_invalid(
                    "llama",
                    self.envelope("llama", payload(), finish_reason=reason),
                )

    def test_ollama_rejects_length_and_unfinished_response(self):
        for metadata in (
            {"done": True, "done_reason": "length"},
            {"done": False, "done_reason": "stop"},
            {"done": False},
        ):
            with self.subTest(metadata=metadata):
                self.assert_invalid("ollama", self.envelope("ollama", payload(), **metadata))

    def test_anthropic_rejects_max_tokens_and_refusal(self):
        for reason in ("max_tokens", "refusal"):
            with self.subTest(reason=reason):
                self.assert_invalid(
                    "anthropic",
                    self.envelope("anthropic", payload(), stop_reason=reason),
                )

    def test_successful_complete_answers_are_accepted(self):
        cases = (
            ("llama", {"finish_reason": "stop"}),
            ("ollama", {"done": True, "done_reason": "stop"}),
            ("anthropic", {"stop_reason": "end_turn"}),
        )
        for provider, metadata in cases:
            with self.subTest(provider=provider):
                self.assert_valid(provider, self.envelope(provider, payload(), **metadata))

    def test_provider_line_endings_normalize_to_lf(self):
        translation = "first line\r\nsecond line\rthird line"
        expected = "first line\nsecond line\nthird line"
        cases = (
            ("llama", {"finish_reason": "stop"}),
            ("ollama", {"done": True, "done_reason": "stop"}),
            ("anthropic", {"stop_reason": "end_turn"}),
        )
        for provider, metadata in cases:
            with self.subTest(provider=provider):
                self.assert_valid(
                    provider,
                    self.envelope(provider, payload(translation), **metadata),
                    expected,
                )

    def test_tab_and_newline_are_allowed_in_translations(self):
        translation = "first column\tsecond column\nnext line"
        self.assert_valid(
            "llama",
            self.envelope("llama", payload(translation), finish_reason="stop"),
            translation,
        )

    def test_other_c0_controls_remain_blocked(self):
        blocked = [chr(value) for value in range(32) if chr(value) not in "\t\n\r"]
        for control in blocked:
            with self.subTest(control=repr(control)):
                self.assert_invalid(
                    "llama",
                    self.envelope(
                        "llama",
                        payload("safe" + control + "text"),
                        finish_reason="stop",
                    ),
                )


if __name__ == "__main__":
    unittest.main()
