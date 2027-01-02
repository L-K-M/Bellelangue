import hashlib
import io
import os
import tempfile
import time
import unittest
import zipfile
from collections import namedtuple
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

    def test_download_stops_before_it_fills_the_disk(self):
        disk = namedtuple("usage", "total used free")(10**12, 1, 1_000 * 1_000_000 - 1)
        with patch("shutil.disk_usage", return_value=disk) as usage:
            self.assertIsNone(offline.enough_space("/packs", 999))  # exactly enough
            with self.assertRaisesRegex(ValueError, "about 1000 MB is needed and 999 MB"):
                offline.enough_space("/packs", 1000)
            self.assertEqual(usage.call_args.args[0], "/packs")
            usage.side_effect = OSError
            self.assertIsNone(offline.enough_space("/packs", 5000))

    @patch("bellelangue.offline.runtime_ready", return_value=True)
    @patch("urllib.request.urlopen")
    def test_pack_space_is_checked_before_the_download(self, open_url, _):
        with tempfile.TemporaryDirectory() as folder, patch.object(offline, "ROOT", Path(folder)):
            with patch.object(offline, "enough_space", side_effect=ValueError("full")) as space:
                with self.assertRaisesRegex(ValueError, "full"):
                    offline.install("de_en")
            self.assertEqual(space.call_args.args[1], round(151 * offline.PACK))
            open_url.assert_not_called()

    @patch("bellelangue.offline.runtime_ready", return_value=False)
    @patch("bellelangue.offline.prepare_runtime")
    def test_engine_space_is_checked_before_the_engine(self, prepare, _):
        with tempfile.TemporaryDirectory() as folder, patch.object(offline, "ROOT", Path(folder)):
            with patch.object(offline, "enough_space", side_effect=ValueError("full")) as space:
                with self.assertRaisesRegex(ValueError, "full"):
                    offline.install("fr_en")
            self.assertEqual(space.call_args.args[1], offline.ENGINE_MB)
        prepare.assert_not_called()

    def test_cut_off_downloads_are_cleaned_up_a_day_later(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as folder:
            packs = Path(folder)
            old, new = packs / "tmpold", packs / "tmpnew"
            old.mkdir()
            new.mkdir()
            (old / "download.part").write_text("x")
            (new / "download.part").write_text("x")
            (packs / "tmpfile").write_text("x")
            (packs / "fr_en").mkdir()
            link = packs / "tmplink"
            link.symlink_to(packs / "fr_en")
            for path in (old, old / "download.part", packs / "tmpfile", link):
                os.utime(path, (now - 2 * offline.DAY, now - 2 * offline.DAY), follow_symlinks=False)
            offline.remove_leftovers(packs)
            self.assertEqual(sorted(p.name for p in packs.iterdir()), ["fr_en", "tmpnew"])
            self.assertTrue((new / "download.part").exists())
            self.assertTrue((packs / "fr_en").is_dir())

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
