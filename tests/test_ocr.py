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
            ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"]
            + ["-c", "tessedit_create_txt=1", "-c", "tessedit_create_tsv=1"],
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


def positions(*lines, pitch=24):
    """What Tesseract prints for lines of 10 pixels per character. None leaves a gap."""
    rows = ["level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"]
    for number, line in enumerate(lines):
        left = 0
        for word in (line or "").split():
            width = 10 * len(word)
            rows.append(f"5\t1\t1\t1\t{number}\t1\t{left}\t{number * pitch}\t{width}\t15\t96.5\t{word}")
            left += width + 10
    return "\n".join([*rows, *(line or "" for line in lines)]).encode()


class ParagraphTests(unittest.TestCase):
    def read(self, *lines):
        with mock.patch.object(ocr.subprocess, "run", fake_run(b"eng\n", positions(*lines))):
            return ocr.recognize(PNG, "eng")

    def test_wrapped_lines_are_joined(self):
        self.assertEqual(
            self.read("Der Zug nach Berlin hat wegen einer", "Störung im Stellwerk leider große", "Verspätung."),
            "Der Zug nach Berlin hat wegen einer Störung im Stellwerk leider große Verspätung.",
        )

    def test_a_gap_separates_paragraphs(self):
        self.assertEqual(
            self.read("The library is closed on", "Monday.", None, "Please return books at the", "town hall."),
            "The library is closed on Monday.\n\nPlease return books at the town hall.",
        )

    def test_short_lines_and_lists_stay_apart(self):
        for lines in (
            ("File", "Open recent", "Close all windows without saving", "Quit"),
            ("- bread and butter and milk", "- two bottles of red wine"),
            ("Dear Anna,", "the train was late again today and", "I missed you."),
        ):
            with self.subTest(lines=lines):
                self.assertTrue(self.read(*lines).startswith(lines[0] + "\n" + lines[1][:5]))

    def test_hyphenated_words(self):
        for end, start, joined in (
            ("Bahn-", "hof wird heute umgebaut", "der neue Bahnhof wird"),
            ("Ein-", "und Ausgang sind gesperrt", "der neue Ein- und Ausgang"),
            ("Nord-", "Süd-Tunnel ist gesperrt", "der neue Nord-Süd-Tunnel"),
        ):
            with self.subTest(end=end):
                self.assertIn(joined, self.read("heute ist der neue " + end, start))

    def test_chinese_is_joined_without_a_space(self):
        self.assertEqual(ocr.join("图书馆今天", "关闭"), "图书馆今天关闭")

    def test_right_to_left_text_is_unchanged(self):
        self.assertEqual(self.read("א ב ג ד ה", "ו ז"), "א ב ג ד ה\nו ז")


if __name__ == "__main__":
    unittest.main()
