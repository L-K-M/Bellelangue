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

    def test_pack_versions_distinguish_missing_current_and_outdated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            python = root / "runtime/bin/python"
            python.parent.mkdir(parents=True)
            python.touch()
            target = root / "packs/fr_en/model"
            target.mkdir(parents=True)
            (target / "model.bin").write_bytes(b"weights")
            with patch.object(offline, "ROOT", root), patch.object(offline, "PYTHON", python):
                self.assertEqual(offline.pack_version("fr_en"), offline.UNSTAMPED_VERSIONS["fr_en"])
                self.assertEqual(
                    offline.up_to_date("fr_en"),
                    offline.UNSTAMPED_VERSIONS["fr_en"] == offline.PAIRS["fr_en"][0],
                )
                marker = root / "packs/fr_en" / offline.VERSION_FILE
                marker.write_text(offline.PAIRS["fr_en"][0] + "\n", encoding="utf-8")
                self.assertTrue(offline.up_to_date("fr_en"))
                marker.write_text("0_1\n", encoding="utf-8")
                self.assertFalse(offline.up_to_date("fr_en"))
                (target / "model.bin").unlink()
                self.assertEqual(offline.pack_version("fr_en"), "")
                self.assertFalse(offline.up_to_date("fr_en"))

    @staticmethod
    def archive_bytes():
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as pack:
            pack.writestr("pack/model/model.bin", b"new weights")
            pack.writestr("pack/sentencepiece.model", b"tokens")
        return archive.getvalue()

    def install_context(self, root, archive):
        python = root / "runtime/bin/python"
        python.parent.mkdir(parents=True)
        python.touch()
        digest = hashlib.sha256(archive).hexdigest()
        return (
            patch.object(offline, "ROOT", root),
            patch.object(offline, "PYTHON", python),
            patch.object(offline, "runtime_ready", return_value=True),
            patch.dict(offline.PAIRS, {"fr_en": ("1_9", 67, digest)}),
            patch("urllib.request.urlopen", return_value=io.BytesIO(archive)),
        )

    def test_update_replaces_outdated_pack_and_writes_marker(self):
        archive = self.archive_bytes()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "packs/fr_en"
            (target / "model").mkdir(parents=True)
            (target / "model/model.bin").write_bytes(b"old weights")
            (target / "obsolete").write_text("old", encoding="utf-8")
            (target / offline.VERSION_FILE).write_text("0_1\n", encoding="utf-8")
            patches = self.install_context(root, archive)
            with patches[0], patches[1], patches[2], patches[3], patches[4] as urlopen:
                offline.install("fr_en")
            self.assertTrue(urlopen.called)
            self.assertEqual((target / "model/model.bin").read_bytes(), b"new weights")
            self.assertEqual((target / offline.VERSION_FILE).read_text(encoding="utf-8"), "1_9\n")
            self.assertFalse((target / "obsolete").exists())
            self.assertFalse((root / "packs/fr_en.previous").exists())
            python = root / "runtime/bin/python"
            with patch.object(offline, "ROOT", root), patch.object(offline, "PYTHON", python):
                self.assertTrue(offline.up_to_date("fr_en"))

    def test_current_pack_is_not_downloaded_again(self):
        archive = self.archive_bytes()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "packs/fr_en"
            (target / "model").mkdir(parents=True)
            (target / "model/model.bin").write_bytes(b"weights")
            (target / offline.VERSION_FILE).write_text("1_9\n", encoding="utf-8")
            patches = self.install_context(root, archive)
            with patches[0], patches[1], patches[2], patches[3], patches[4] as urlopen:
                offline.install("fr_en")
            urlopen.assert_not_called()

    def test_cancelled_update_preserves_existing_pack(self):
        archive = self.archive_bytes()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "packs/fr_en"
            (target / "model").mkdir(parents=True)
            (target / "model/model.bin").write_bytes(b"old weights")
            (target / offline.VERSION_FILE).write_text("0_1\n", encoding="utf-8")
            unpacked = []
            patches = self.install_context(root, archive)
            with patches[0], patches[1], patches[2], patches[3], patches[4], patch.object(
                offline, "unpack", lambda *args: unpacked.append(True)
            ):
                offline.install("fr_en", cancelled=lambda: bool(unpacked))
            self.assertEqual((target / "model/model.bin").read_bytes(), b"old weights")
            self.assertEqual((target / offline.VERSION_FILE).read_text(encoding="utf-8"), "0_1\n")

    def test_interrupted_replacement_restores_previous_pack_before_update(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            packs = root / "packs"
            backup = packs / "fr_en.previous"
            staging = packs / "staging"
            (backup / "model").mkdir(parents=True)
            (backup / "model/model.bin").write_bytes(b"old weights")
            staging.mkdir()
            (staging / "new").write_text("new", encoding="utf-8")
            with patch.object(offline, "ROOT", root):
                offline.replace_pack(staging, "fr_en")
            self.assertEqual((packs / "fr_en/new").read_text(encoding="utf-8"), "new")
            self.assertFalse(backup.exists())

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
