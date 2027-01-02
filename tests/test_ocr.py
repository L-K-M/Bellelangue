"""Deterministic unit tests for :mod:`bellelangue.ocr`.

Every test mocks :func:`subprocess.run`, so no Tesseract install and no real
image is needed.  A fake PNG is just the PNG signature followed by bytes.
"""

from __future__ import annotations

import subprocess
import unittest
from unittest import mock

from bellelangue import ocr

PNG = b"\x89PNG\r\n\x1a\n" + b"fake image data"

LIST_HEADER = 'List of available languages in "/usr/share/tessdata" (4):'


def completed(stdout=b"", stderr=b"", returncode=0):
    """Build a stand-in for :class:`subprocess.CompletedProcess`."""
    return subprocess.CompletedProcess(
        args=["tesseract"], returncode=returncode, stdout=stdout, stderr=stderr
    )


def fake_run(list_stdout=b"", recognize_stdout=b"", recognize_returncode=0, recognize_stderr=b""):
    """Return a ``subprocess.run`` replacement serving both calls."""
    calls = []

    def run(arguments, **kwargs):
        calls.append((arguments, kwargs))
        if "--list-langs" in arguments:
            return completed(stdout=list_stdout)
        return completed(
            stdout=recognize_stdout,
            stderr=recognize_stderr,
            returncode=recognize_returncode,
        )

    run.calls = calls
    return run


class NameTests(unittest.TestCase):
    def test_tesseract_packs_have_names(self):
        from bellelangue.languages import CODES, OCR, OCR_NAMES

        for code, expected in {
            "eng": "English",
            "chi_sim": "Chinese (Simplified)",
            "chi_tra": "Chinese (Traditional)",
            "jpn_vert": "Japanese (vertical)",
            "srp_latn": "Serbian (Latin)",
            "aze_cyrl": "Azerbaijani (Cyrillic)",
            "deu_frak": "German (Fraktur)",
            "tib": "Tibetan",
            "kmr": "Kurmanji",
        }.items():
            with self.subTest(code=code):
                self.assertEqual(OCR[code], expected)
        self.assertEqual(len(OCR), len({ocr for _, ocr, _ in CODES} | set(OCR_NAMES)))
        for code, name in OCR.items():
            with self.subTest(code=code):
                self.assertRegex(code, r"[a-z]{3}(?:_[a-z]+)*")
                self.assertTrue(name.strip() and name.isprintable())
        # Only the Simplified Chinese pack is shared with the translation list,
        # where it gets the more precise name.
        self.assertEqual({ocr for _, ocr, _ in CODES} & set(OCR_NAMES), {"chi_sim"})


class LanguagesTests(unittest.TestCase):
    def test_returns_sorted_codes_without_osd_and_equ(self):
        output = f"{LIST_HEADER}\ndeu\neng\nosd\nequ\nchi_sim\n".encode()
        with mock.patch.object(ocr.subprocess, "run", fake_run(output)) as run:
            self.assertEqual(ocr.languages(), ["chi_sim", "deu", "eng"])
        arguments, kwargs = run.calls[0]
        self.assertEqual(arguments, ["tesseract", "--list-langs"])
        self.assertFalse(kwargs["shell"])
        self.assertEqual(kwargs["input"], None)

    def test_ignores_header_and_blank_lines(self):
        output = b"List of available languages (2):\n\neng\n   \ndeu\n"
        with mock.patch.object(ocr.subprocess, "run", fake_run(output)):
            self.assertEqual(ocr.languages(), ["deu", "eng"])

    def test_no_usable_language_raises(self):
        with (
            mock.patch.object(ocr.subprocess, "run", fake_run(b"osd\nequ\n")),
            self.assertRaises(ValueError) as caught,
        ):
            ocr.languages()
        self.assertIn("no installed recognition languages", str(caught.exception))

    def test_failure_does_not_leak_diagnostics(self):
        def run(arguments, **kwargs):
            return completed(stderr=b"boom happened\n", returncode=1)

        with mock.patch.object(ocr.subprocess, "run", run), self.assertRaises(ValueError) as caught:
            ocr.languages()
        self.assertNotIn("boom happened", str(caught.exception))

    def test_missing_binary_raises(self):
        with (
            mock.patch.object(ocr.subprocess, "run", side_effect=FileNotFoundError),
            self.assertRaises(ValueError) as caught,
        ):
            ocr.languages()
        self.assertIn("not installed", str(caught.exception))

    def test_timeout_raises(self):
        with (
            mock.patch.object(
                ocr.subprocess,
                "run",
                side_effect=subprocess.TimeoutExpired("tesseract", 1.0),
            ),
            self.assertRaises(ValueError) as caught,
        ):
            ocr.languages()
        self.assertIn("did not finish", str(caught.exception))


class RecognizeTests(unittest.TestCase):
    def test_single_line(self):
        run = fake_run(b"eng\n", b"  Hello world  \n")
        with mock.patch.object(ocr.subprocess, "run", run):
            self.assertEqual(ocr.recognize(PNG, "eng"), "Hello world")

    def test_multi_line_snippet_keeps_line_breaks(self):
        run = fake_run(b"eng\n", b"first line  \n\nsecond line\n\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            self.assertEqual(ocr.recognize(PNG, "eng"), "first line\n\nsecond line")

    def test_uses_stdin_and_stdout_without_shell_or_files(self):
        run = fake_run(b"eng\n", b"text\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            ocr.recognize(PNG, "eng")
        arguments, kwargs = run.calls[-1]
        self.assertEqual(
            arguments,
            ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"],
        )
        self.assertEqual(kwargs["input"], PNG)
        self.assertTrue(kwargs["capture_output"])
        self.assertFalse(kwargs["shell"])
        self.assertEqual(kwargs["check"], False)
        self.assertGreater(kwargs["timeout"], 0)

    def test_accepts_several_languages_and_normalises_them(self):
        run = fake_run(b"deu\neng\n", b"text\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            ocr.recognize(PNG, " eng + deu + eng ")
        arguments, _ = run.calls[-1]
        self.assertEqual(arguments[arguments.index("-l") + 1], "eng+deu")

    def test_uninstalled_language_raises_and_names_installed_ones(self):
        run = fake_run(b"eng\n", b"text\n")
        with mock.patch.object(ocr.subprocess, "run", run), self.assertRaises(ValueError) as caught:
            ocr.recognize(PNG, "fra")
        message = str(caught.exception)
        self.assertIn("'fra'", message)
        self.assertIn("eng", message)

    def test_invalid_language_raises_without_running_tesseract(self):
        run = fake_run(b"eng\n", b"text\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            for bad in ("", "  ", "eng;rm -rf /", "--help", "eng+", None, 3):
                with self.subTest(language=bad), self.assertRaises(ValueError):
                    ocr.recognize(PNG, bad)
        self.assertEqual(run.calls, [])

    def test_rejects_non_png_input(self):
        run = fake_run(b"eng\n", b"text\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            for bad in (b"", b"not a png", "text", None, 7):
                with self.subTest(png=bad), self.assertRaises(ValueError):
                    ocr.recognize(bad, "eng")
        self.assertEqual(run.calls, [])

    def test_accepts_bytearray_and_memoryview(self):
        run = fake_run(b"eng\n", b"text\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            self.assertEqual(ocr.recognize(bytearray(PNG), "eng"), "text")
            self.assertEqual(ocr.recognize(memoryview(PNG), "eng"), "text")

    def test_empty_output_raises(self):
        run = fake_run(b"eng\n", b"  \n\n \n")
        with mock.patch.object(ocr.subprocess, "run", run), self.assertRaises(ValueError) as caught:
            ocr.recognize(PNG, "eng")
        self.assertIn("No text", str(caught.exception))

    def test_tesseract_failure_raises_with_reason(self):
        run = fake_run(
            b"eng\n", b"", recognize_returncode=1, recognize_stderr=b"Error in pixReadStream\n"
        )
        with mock.patch.object(ocr.subprocess, "run", run), self.assertRaises(ValueError) as caught:
            ocr.recognize(PNG, "eng")
        self.assertNotIn("Error in pixReadStream", str(caught.exception))

    def test_failure_without_stderr_reports_error(self):
        run = fake_run(b"eng\n", b"", recognize_returncode=3)
        with mock.patch.object(ocr.subprocess, "run", run), self.assertRaises(ValueError) as caught:
            ocr.recognize(PNG, "eng")
        self.assertIn("Tesseract", str(caught.exception))

    def test_timeout_raises(self):
        def run(arguments, **kwargs):
            if "--list-langs" in arguments:
                return completed(stdout=b"eng\n")
            raise subprocess.TimeoutExpired("tesseract", 1.0)

        with mock.patch.object(ocr.subprocess, "run", run), self.assertRaises(ValueError) as caught:
            ocr.recognize(PNG, "eng")
        self.assertIn("did not finish", str(caught.exception))

    def test_missing_binary_raises(self):
        with (
            mock.patch.object(ocr.subprocess, "run", side_effect=FileNotFoundError),
            self.assertRaises(ValueError) as caught,
        ):
            ocr.recognize(PNG, "eng")
        self.assertIn("not installed", str(caught.exception))

    def test_text_output_from_str_stdout(self):
        run = fake_run(b"eng\n", "already text\n")
        with mock.patch.object(ocr.subprocess, "run", run):
            self.assertEqual(ocr.recognize(PNG, "eng"), "already text")


if __name__ == "__main__":
    unittest.main()
