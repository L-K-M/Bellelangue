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


class RecognizeBestTests(unittest.TestCase):
    HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"

    @staticmethod
    def tsv(*words):
        """Build TSV from (block, paragraph, line, word, confidence) tuples."""
        rows = [RecognizeBestTests.HEADER, "1\t1\t0\t0\t0\t0\t0\t0\t100\t100\t-1\t"]
        for number, (block, paragraph, line, word, confidence) in enumerate(words, start=1):
            rows.append(f"5\t1\t{block}\t{paragraph}\t{line}\t{number}\t0\t0\t10\t10\t{confidence}\t{word}")
        return "\n".join(rows) + "\n"

    @staticmethod
    def runner(outputs):
        calls = []

        def run(arguments, **kwargs):
            calls.append((arguments, kwargs))
            if "--list-langs" in arguments:
                return completed(stdout=b"eng\ndeu\n")
            value = outputs[kwargs["input"]]
            if isinstance(value, Exception):
                raise value
            return completed(stdout=value)

        run.calls = calls
        return run

    def test_keeps_the_more_confident_reading(self):
        good = self.tsv((1, 1, 1, "Hello", 72.0), (1, 1, 1, "world", 70.0))
        poor = self.tsv((1, 1, 1, "Hello", 41.0), (1, 1, 1, "vv0r1d", 12.0))
        run = self.runner({PNG + b"a": good, PNG + b"b": poor})
        with mock.patch.object(ocr.subprocess, "run", run):
            text, confidence = ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng")
        self.assertEqual((text, confidence), ("Hello world", 71.0))
        readings = [call for call in run.calls if "--list-langs" not in call[0]]
        self.assertEqual(
            [arguments[arguments.index("--psm") + 1] for arguments, _ in readings], ["6", "6", "11", "11"]
        )
        self.assertEqual(
            [kwargs["input"] for _, kwargs in readings], [PNG + b"a", PNG + b"b", PNG + b"a", PNG + b"b"]
        )
        for arguments, kwargs in readings:
            self.assertEqual(arguments[:2], ["tesseract", "stdin"])
            self.assertIn("tsv", arguments)
            self.assertFalse(kwargs["shell"])

    def test_a_confident_reading_costs_one_run(self):
        good = self.tsv((1, 1, 1, "Hello", 93.0), (1, 1, 1, "world", 91.0))
        poor = self.tsv((1, 1, 1, "Hello", 41.0), (1, 1, 1, "vv0r1d", 12.0))
        run = self.runner({PNG + b"a": good, PNG + b"b": poor})
        with mock.patch.object(ocr.subprocess, "run", run):
            self.assertEqual(ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng"), ("Hello world", 92.0))
        self.assertEqual([call for call in run.calls if "--list-langs" not in call[0]], run.calls[-1:])

    def test_joins_lines_and_separates_paragraphs(self):
        text = self.tsv(
            (1, 1, 1, "first", 90.0), (1, 1, 1, "line", 90.0),
            (1, 1, 2, "second", 90.0), (1, 1, 2, "line", 90.0),
            (2, 1, 1, "next", 80.0), (2, 1, 1, "paragraph", 80.0),
        )
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": text})):
            result = ocr.recognize_best([PNG + b"a"], "eng")
        self.assertEqual(result[0], "first line\nsecond line\n\nnext paragraph")
        self.assertAlmostEqual(result[1], 520 / 6)

    def test_ignores_empty_and_low_confidence_rows(self):
        text = self.tsv((1, 1, 1, "clear", 88.0), (1, 1, 1, "", 0.0), (1, 1, 2, "kept", 20.0))
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": text})):
            self.assertEqual(ocr.recognize_best([PNG + b"a"], "eng"), ("clear\nkept", 54.0))

    def test_tries_sparse_mode_when_block_mode_finds_nothing(self):
        empty = self.HEADER + "\n"
        sparse = self.tsv((1, 1, 1, "Word", 77.0))
        outputs = {PNG + b"a": [empty, sparse], PNG + b"b": [empty, empty]}
        calls = []

        def run(arguments, **kwargs):
            if "--list-langs" in arguments:
                return completed(stdout=b"eng\n")
            calls.append(arguments[arguments.index("--psm") + 1])
            return completed(stdout=outputs[kwargs["input"]].pop(0))

        with mock.patch.object(ocr.subprocess, "run", run):
            self.assertEqual(ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng"), ("Word", 77.0))
        self.assertEqual(calls, ["6", "6", "11", "11"])

    def test_no_text_and_failures(self):
        empty = self.HEADER + "\n"
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": empty, PNG + b"b": empty})):
            with self.assertRaises(ValueError) as caught:
                ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng")
        self.assertIn("No text", str(caught.exception))
        broken = ValueError("Tesseract couldn’t read the image or language data. Check your OCR languages.")
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": broken, PNG + b"b": broken})):
            with self.assertRaises(ValueError) as caught:
                ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng")
        self.assertIn("Tesseract", str(caught.exception))
        # One unreadable image does not hide a readable one.
        fine = self.tsv((1, 1, 1, "fine", 90.0))
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": broken, PNG + b"b": fine})):
            self.assertEqual(ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng"), ("fine", 90.0))
        # Output without TSV columns counts as unreadable.
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": "plain text\n"})):
            with self.assertRaises(ValueError):
                ocr.recognize_best([PNG + b"a"], "eng")

    def test_doubtful_text_is_returned_with_its_confidence(self):
        doubtful = self.tsv((1, 1, 1, "ti", 30.0))
        empty = self.HEADER + "\n"
        with mock.patch.object(ocr.subprocess, "run", self.runner({PNG + b"a": doubtful, PNG + b"b": empty})):
            self.assertEqual(ocr.recognize_best([PNG + b"a", PNG + b"b"], "eng"), ("ti", 30.0))

    def test_rejects_bad_input_before_running_tesseract(self):
        run = self.runner({})
        with mock.patch.object(ocr.subprocess, "run", run):
            for images, language in (
                ([b"not a png"], "eng"),
                ([], "eng"),
                ([PNG + b"a"], "eng;rm -rf /"),
                ([PNG + b"a"], ""),
                ([PNG + b"a"], None),
                ([PNG + b"a"], "fra"),
            ):
                with self.subTest(images=images, language=language), self.assertRaises(ValueError):
                    ocr.recognize_best(images, language)
        self.assertEqual([call for call in run.calls if call[0][1] != "--list-langs"], [])


if __name__ == "__main__":
    unittest.main()
