import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from bellelangue import inference, offline


class OfflineTests(unittest.TestCase):
    @staticmethod
    def complete_archive():
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as pack:
            for name in offline.PACK_FILES + offline.VOCABULARY_FILES[:1]:
                pack.writestr("pack/" + name, "new " + name)
        return archive.getvalue()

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
            pack.writestr("pack/model/config.json", b"{}")
            pack.writestr("pack/model/shared_vocabulary.json", b"{}")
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

    def test_installed_requires_every_inference_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            python = root / "runtime/bin/python"
            python.parent.mkdir(parents=True)
            python.touch()
            pack = root / "packs/fr_en"
            for name in offline.PACK_FILES + offline.VOCABULARY_FILES[:1]:
                path = pack / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"present")
            with (
                patch.object(offline, "ROOT", root),
                patch.object(offline, "PYTHON", python),
            ):
                self.assertTrue(offline.installed("fr_en"))
                for name in offline.PACK_FILES + offline.VOCABULARY_FILES[:1]:
                    path = pack / name
                    path.unlink()
                    with self.subTest(missing=name):
                        self.assertFalse(offline.installed("fr_en"))
                    path.write_bytes(b"present")
                current = pack / offline.VOCABULARY_FILES[0]
                legacy = pack / offline.VOCABULARY_FILES[1]
                current.unlink()
                legacy.write_bytes(b"legacy")
                self.assertTrue(offline.installed("fr_en"))
                legacy.unlink()
                self.assertFalse(offline.installed("fr_en"))

    def test_download_repairs_an_incomplete_pack(self):
        raw = self.complete_archive()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            python = root / "runtime/bin/python"
            python.parent.mkdir(parents=True)
            python.touch()
            target = root / "packs/fr_en"
            (target / "model").mkdir(parents=True)
            (target / "model/model.bin").write_bytes(b"old partial")
            version = ("1", 1, hashlib.sha256(raw).hexdigest())
            with (
                patch.object(offline, "ROOT", root),
                patch.object(offline, "PYTHON", python),
                patch.object(offline, "PAIRS", {"fr_en": version}),
                patch.object(offline, "runtime_ready", return_value=True),
                patch("urllib.request.urlopen", return_value=io.BytesIO(raw)),
            ):
                offline.install("fr_en")
            for name in offline.PACK_FILES + offline.VOCABULARY_FILES[:1]:
                self.assertEqual((target / name).read_text(), "new " + name)
            self.assertEqual(list((root / "packs").iterdir()), [target])

    def test_failed_activation_restores_the_incomplete_pack(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "packs/fr_en"
            target.mkdir(parents=True)
            (target / "model.bin").write_bytes(b"old partial")
            staging = root / "staging"
            staging.mkdir()
            (staging / "new").write_bytes(b"new")
            original_rename = Path.rename

            def fail_staging(source, destination):
                if source == staging:
                    raise OSError("simulated activation failure")
                return original_rename(source, destination)

            with (
                patch.object(offline, "ROOT", root),
                patch.object(Path, "rename", new=fail_staging),
                self.assertRaisesRegex(OSError, "simulated"),
            ):
                offline._activate(staging, "fr_en")
            self.assertEqual((target / "model.bin").read_bytes(), b"old partial")
            self.assertEqual(list((root / "packs").iterdir()), [target])

    def test_activation_does_not_replace_a_complete_pack(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "packs/fr_en"
            for name in offline.PACK_FILES + offline.VOCABULARY_FILES[:1]:
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"old complete")
            staging = root / "staging"
            staging.mkdir()
            with patch.object(offline, "ROOT", root):
                offline._activate(staging, "fr_en")
            for name in offline.PACK_FILES + offline.VOCABULARY_FILES[:1]:
                self.assertEqual((target / name).read_bytes(), b"old complete")
            self.assertTrue(staging.exists())

    def test_long_line_does_not_truncate(self):
        tokenizer = Mock()
        tokens = ["▁one", "two"] * 401
        tokenizer.encode.return_value = tokens
        segments = list(inference.segments("example", tokenizer))
        self.assertTrue(all(len(s) <= 200 for s in segments))
        self.assertEqual([item for segment in segments for item in segment], tokens)
