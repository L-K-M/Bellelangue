import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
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

    def test_detect_prefers_supported_offline_language_at_ten_percent(self):
        candidates = [
            SimpleNamespace(lang="nl", prob=0.86),
            SimpleNamespace(lang="fr", prob=0.14),
        ]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=candidates),
        ):
            self.assertEqual(offline.detect("Interdit de fumer"), "fr")

    def test_detect_keeps_dominant_offline_language(self):
        candidates = [
            SimpleNamespace(lang="de", prob=0.72),
            SimpleNamespace(lang="en", prob=0.28),
        ]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=candidates),
        ):
            self.assertEqual(offline.detect("ein normales Hotel"), "de")

    def test_detect_returns_non_offline_language_when_no_offline_candidate_is_plausible(self):
        candidates = [
            SimpleNamespace(lang="nl", prob=0.98),
            SimpleNamespace(lang="fr", prob=0.02),
        ]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=candidates),
        ):
            self.assertEqual(offline.detect("Interdit de fumer"), "nl")

    def test_detect_normalizes_regional_tags_and_filters_unknown_codes(self):
        candidates = [
            SimpleNamespace(lang="zh-cn", prob=0.92),
            SimpleNamespace(lang="en", prob=0.08),
            SimpleNamespace(lang="tlh", prob=0.99),
            SimpleNamespace(lang="ja", prob=float("nan")),
            SimpleNamespace(lang="ko", prob=True),
        ]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=candidates),
        ):
            self.assertEqual(offline.detect("你好"), "zh")
        regional_offline = [
            SimpleNamespace(lang="fr-fr", prob=0.15),
            SimpleNamespace(lang="nl", prob=0.85),
        ]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=regional_offline),
        ):
            self.assertEqual(offline.detect("Interdit de fumer"), "fr")
        norwegian = [SimpleNamespace(lang="no", prob=0.99)]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=norwegian),
        ):
            self.assertEqual(offline.detect("God morgen"), "nb")
        candidates = [SimpleNamespace(lang="tlh", prob=0.99)]
        with (
            patch.object(offline, "PYTHON", Path("/nonexistent/python")),
            patch.object(offline, "_langdetect_probabilities", return_value=candidates),
        ):
            self.assertEqual(offline.detect("unknown"), "")

    def test_detect_langs_uses_deterministic_seed_and_handles_empty_or_error(self):
        fake = SimpleNamespace(DetectorFactory=SimpleNamespace(seed=None), LangDetectException=ValueError)
        seen = []

        def detect_langs(text):
            seen.append(fake.DetectorFactory.seed)
            return [SimpleNamespace(lang="fr", prob=0.99)]

        fake.detect_langs = detect_langs
        with patch.dict("sys.modules", {"langdetect": fake}):
            self.assertEqual(
                offline._langdetect_probabilities("Bonjour tout le monde"),
                [SimpleNamespace(lang="fr", prob=0.99)],
            )
        self.assertEqual(seen, [0])

        def failing(text):
            raise ValueError("no features")

        fake.detect_langs = failing
        with patch.dict("sys.modules", {"langdetect": fake}):
            self.assertEqual(offline._langdetect_probabilities("123"), [])

    def test_translate_offline_names_unsupported_detected_language(self):
        with (
            patch.object(offline, "detect", return_value="nl"),
            self.assertRaisesRegex(ValueError, "This looks like Dutch.*offline packs"),
        ):
            offline.translate_offline("Interdit de fumer", "auto", "en")

    def test_translate_offline_keeps_generic_message_when_language_unidentified(self):
        with (
            patch.object(offline, "detect", return_value=""),
            self.assertRaisesRegex(ValueError, "Couldn’t identify a supported language"),
        ):
            offline.translate_offline("12345", "auto", "en")

    def test_translate_offline_reports_detected_offline_target_language(self):
        with (
            patch.object(offline, "detect", return_value="en"),
            self.assertRaisesRegex(ValueError, "Detected English"),
        ):
            offline.translate_offline("hello world", "auto", "en")
