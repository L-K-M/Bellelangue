import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from bellelangue import inference, offline


class OfflineTests(unittest.TestCase):
    def test_short_selection_uses_frequency_margin(self):
        words = {
            "danke": {"de": 5.6},
            "merci": {"fr": 5.6, "it": 4.3},
            "ciao": {"it": 5.3, "fr": 3.4},
            "hola": {"es": 5.2, "fr": 3.0},
            "hello": {"en": 4.7, "it": 3.6},
            "casa": {"it": 5.8, "es": 5.7},
        }

        def frequency(word, language, wordlist):
            self.assertEqual(wordlist, "small")
            return words.get(word, {}).get(language, 0)

        for selection, code in (
            ("Danke!", "de"), ("Merci", "fr"), ("CIAO", "it"),
            ("¡Hola!", "es"), ("Hello, Max", "en"),
            ("casa", ""), ("unknown", ""), ("123", ""), ("Olá " * 10, ""),
        ):
            with self.subTest(selection=selection):
                self.assertEqual(
                    inference.short_language(selection, offline.OFFLINE, frequency), code
                )

    def test_short_detection_keeps_selection_off_command_line(self):
        with (
            patch.object(offline, "PYTHON", Path(__file__)),
            patch("bellelangue.offline.subprocess.run") as run,
        ):
            run.return_value.stdout = "fr"
            self.assertEqual(offline.detect("Merci"), "fr")
            self.assertNotIn("Merci", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["input"], "Merci")

    def test_cancelled_pack_is_never_unpacked(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "runtime_ready", return_value=True),
            patch.object(offline, "prepare_runtime") as prepare,
            patch.object(offline, "unpack") as unpack,
            patch("urllib.request.urlopen", return_value=io.BytesIO(b"x" * 2_000_000)),
        ):
            changes = []
            offline.install(
                "fr_en", lambda message, *_: changes.append(message), lambda: len(changes) > 1
            )
            self.assertIn("1 of 67 MB", changes[-1])
            self.assertFalse(list((Path(folder) / "packs").iterdir()))
            unpack.assert_not_called()
            prepare.assert_not_called()

    def test_runtime_stamp_matches_python_and_requirements(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
            patch("bellelangue.offline.subprocess.run"),
        ):
            offline.PYTHON.parent.mkdir(parents=True)
            offline.PYTHON.touch()
            self.assertFalse(offline.runtime_ready())
            offline.prepare_runtime()
            self.assertTrue(offline.runtime_ready())
            with patch.object(offline, "ENGINE", ("different",)):
                self.assertFalse(offline.runtime_ready())

    def test_routes(self):
        self.assertEqual(offline.route("de", "fr"), ["de_en", "en_fr"])
        self.assertEqual(offline.route("en", "fr"), ["en_fr"])
        for direction in (("en", "en"), ("ja", "fr")):
            with self.assertRaises(ValueError):
                offline.route(*direction)

    @patch("bellelangue.offline.prepare_runtime")
    @patch("bellelangue.offline.installed", return_value=False)
    def test_no_implicit_download(self, _, runtime):
        with self.assertRaisesRegex(ValueError, "German → English and English → French"):
            offline.translate_offline("Hallo", "de", "fr")
        runtime.assert_not_called()

    def test_untrusted_pack_files_and_checksum(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as pack:
            pack.writestr("pack/model/model.bin", b"weights")
            pack.writestr("pack/sentencepiece.model", b"tokens")
            pack.writestr("pack/../danger", b"untrusted")
            pack.writestr("pack/stanza/model.pt", b"unused")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive.seek(0)
            with self.assertRaisesRegex(ValueError, "checksum"):
                offline.unpack(archive, root / "pack", "incorrect")
            self.assertEqual(list(root.iterdir()), [])
            archive.seek(0)
            offline.unpack(archive, root / "pack", hashlib.sha256(archive.getvalue()).hexdigest())
            self.assertEqual((root / "pack/model/model.bin").read_bytes(), b"weights")
            self.assertFalse((root / "danger").exists())
            self.assertFalse((root / "pack/stanza").exists())

    def test_long_line_does_not_truncate(self):
        tokenizer = Mock()
        tokens = ["▁one", "two"] * 401
        tokenizer.encode.return_value = tokens
        segments = list(inference.segments("example", tokenizer))
        self.assertTrue(all(len(s) <= 200 for s in segments))
        self.assertEqual([item for segment in segments for item in segment], tokens)


class InferenceBatchingTests(unittest.TestCase):
    class Result:
        def __init__(self, tokens):
            self.hypotheses = [[t for t in tokens]]

    class Translator:
        def __init__(self, calls):
            self.calls = calls

        def translate_batch(self, inputs, **kwargs):
            self.calls.append(len(inputs))
            return [InferenceBatchingTests.Result(inp) for inp in inputs]

    def run_with_mocks(self, text):
        calls = []
        fake_ct = type("CT", (), {"Translator": lambda *a, **k: InferenceBatchingTests.Translator(calls)})()
        fake_sp = type("SP", (), {
            "SentencePieceProcessor": lambda *a, **k: type("SPP", (), {
                "encode": lambda self, s, out_type=str: [] if s == "" else ["▁tok"],
            })(),
        })()
        with patch.dict("sys.modules", {"ctranslate2": fake_ct, "sentencepiece": fake_sp}):
            return inference.run(text, Path("/pack")), calls

    def test_single_line_one_batch(self):
        result, calls = self.run_with_mocks("Hello world")
        self.assertEqual(result, "tok")
        self.assertEqual(calls, [1])

    def test_multiple_lines_batch_across_lines(self):
        result, calls = self.run_with_mocks("a b c\nd e f g h i")
        # 2 segments (one per line) fit in one batch
        self.assertEqual(calls, [2])
        self.assertEqual(result, "tok\ntok")

    def test_many_lines_exceed_batch_of_eight(self):
        lines = ["line %d" % i for i in range(10)]
        result, calls = self.run_with_mocks("\n".join(lines))
        # 10 segments: batches of 8, then 2
        self.assertEqual(calls, [8, 2])
        self.assertEqual(result, "tok\n" * 9 + "tok")

    def test_blank_lines_are_preserved(self):
        result, calls = self.run_with_mocks("x\n\ny")
        # line 1 is blank: no segments; lines 0 and 2 have one each
        self.assertEqual(calls, [2])
        self.assertEqual(result, "tok\n\ntok")

    def test_empty_text_returns_empty(self):
        result, calls = self.run_with_mocks("")
        self.assertEqual(result, "")
        self.assertEqual(calls, [])

    def test_line_order_preserved_with_many_segments(self):
        lines = ["line %d" % i for i in range(12)]
        result, calls = self.run_with_mocks("\n".join(lines))
        # 12 segments: batches of 8, then 4
        self.assertEqual(calls, [8, 4])
        self.assertEqual(result, "tok\n" * 11 + "tok")
