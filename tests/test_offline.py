import hashlib
import io
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from bellelangue import config, errors, inference, model, offline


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
            self.make_engine()
            self.assertFalse(offline.runtime_ready())
            offline.prepare_runtime()
            self.assertTrue(offline.runtime_ready())
            with patch.object(offline, "ENGINE", ("different",)):
                self.assertFalse(offline.runtime_ready())

    def make_engine(self, *_):
        """Stand in for a venv command: create the interpreter and its configuration."""
        offline.PYTHON.parent.mkdir(parents=True, exist_ok=True)
        offline.PYTHON.touch()
        major, minor = sys.version_info[:2]
        (offline.PYTHON.parents[1] / "pyvenv.cfg").write_text(
            f"home = /usr/bin\nversion = {major}.{minor}.0\n", encoding="utf-8"
        )

    def test_engine_of_the_same_python_is_kept_and_completed(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
            patch("bellelangue.offline.subprocess.run") as run,
        ):
            self.make_engine()
            (offline.PYTHON.parents[1] / "lib").mkdir()
            offline.prepare_runtime()
            self.assertTrue((offline.PYTHON.parents[1] / "lib").exists())
            self.assertEqual(
                run.call_args_list[0].args[0],
                [sys.executable, "-I", "-m", "venv", offline.PYTHON.parents[1]],
            )

    def test_engine_is_rebuilt_after_a_python_upgrade(self):
        for kept in (False, True):
            with (
                tempfile.TemporaryDirectory() as folder,
                patch.object(offline, "ROOT", Path(folder)),
                patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
                patch("bellelangue.offline.subprocess.run") as run,
                patch("shutil.rmtree", wraps=shutil.rmtree) as rmtree,
                self.subTest(old_interpreter_kept=kept),
            ):
                # The fake venv creates the engine the way a real one would.
                run.side_effect = lambda *_, **__: self.make_engine()
                runtime = offline.PYTHON.parents[1]
                (runtime / "bin").mkdir(parents=True)
                (runtime / "lib").mkdir()
                if kept:
                    # Debian keeps the old interpreter: the folder only holds another version.
                    offline.PYTHON.touch()
                else:
                    # Fedora removes it and leaves the interpreter link dangling.
                    offline.PYTHON.symlink_to(Path(folder) / "removed/bin/python9.9")
                (runtime / "pyvenv.cfg").write_text("version = 9.9.0", encoding="utf-8")
                pack = Path(folder) / "packs/fr_en/model"
                pack.mkdir(parents=True)
                (pack / "model.bin").touch()
                self.assertTrue(offline.installed("fr_en"))
                self.assertFalse(offline.runtime_ready())
                offline.prepare_runtime()
                self.assertEqual(rmtree.call_args.args[0], runtime)
                self.assertEqual(
                    run.call_args_list[0].args[0],
                    [sys.executable, "-I", "-m", "venv", runtime],
                )
                self.assertFalse((runtime / "lib").exists())
                self.assertTrue(offline.runtime_ready())
                self.assertTrue((pack / "model.bin").exists())

    def test_errors_say_which_button_helps(self):
        with patch.object(offline, "installed", return_value=False):
            for source, target in (("de", "fr"), ("fr", "en")):
                with self.assertRaises(errors.SettingsError):
                    offline.translate_offline("Hallo", source, target)
        for source, target in (("en", "en"), ("ja", "fr")):
            with self.assertRaises(errors.ChoiceError):
                offline.route(source, target)
        self.assertEqual(errors.action_of(errors.SettingsError("x")), "settings")
        self.assertIsNone(errors.action_of(errors.ChoiceError("x")))

    @patch("bellelangue.offline.installed", return_value=True)
    @patch("bellelangue.offline.PYTHON", Path(__file__))
    @patch("bellelangue.offline.subprocess.run")
    def test_the_route_names_the_language_a_pivot_went_through(self, run, _):
        run.return_value.stdout = "Zug\n"
        for source, target, route in (("fr", "en", ["fr_en"]), ("de", "fr", ["de_en", "en_fr"])):
            with self.subTest(source=source, target=target):
                value, detected, pairs = offline.translate_offline("train", source, target)
                self.assertEqual((value, detected, pairs), ("Zug\n", source, route))

    @patch("bellelangue.offline.installed", return_value=True)
    @patch("bellelangue.offline.PYTHON", Path(__file__))
    @patch("bellelangue.offline.detect", return_value="fr")
    def test_a_pivot_is_shown_as_such(self, detect, _):
        run = patch("bellelangue.offline.subprocess.run", return_value=Mock(stdout="train\n"))
        for source, target, via in (("fr", "en", None), ("de", "fr", "English"), ("fr", "de", "English"), ("auto", "de", "English")):
            with self.subTest(source=source, target=target), run as engine:
                result = model.translate(config.Settings(source=source, target=target), "Zug")
                self.assertEqual(result.get("via"), via)
                self.assertEqual(result["translation"], "train")
                # Both packs are read by one engine process.
                self.assertEqual(len(engine.call_args.args[0]) - 3, 2 if via else 1)

    @patch("bellelangue.offline.installed", return_value=True)
    @patch("bellelangue.offline.subprocess.run")
    def test_detected_same_language_keeps_its_wording(self, run, _):
        # After detection the message says what was found; a chosen pair says "both".
        with (
            patch.object(offline, "detect", return_value="fr"),
            self.assertRaisesRegex(errors.ChoiceError, "Detected French"),
        ):
            offline.translate_offline("Bonjour", "auto", "fr")
        run.assert_not_called()

    def test_broken_engine_asks_for_an_update_not_a_download(self):
        with (
            patch.object(offline, "installed", return_value=True),
            patch.object(offline, "PYTHON", Path("/nonexistent/bellelangue/runtime/bin/python")),
            patch("bellelangue.offline.subprocess.run") as run,
        ):
            with self.assertRaisesRegex(ValueError, "needs a repair"):
                offline.translate_offline("Hallo", "de", "en")
        run.assert_not_called()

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
