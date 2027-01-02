import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from bellelangue import inference, offline


class Process:
    def __init__(self, polls=(0,), returncode=0):
        self.polls = iter(polls)
        self.returncode = returncode
        self.terminated = False
        self.killed = False

    def poll(self):
        return next(self.polls, self.returncode)

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.killed = True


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

    def test_cancelled_runtime_never_starts_pack_download(self):
        changes = []
        cancelled = lambda: False
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "runtime_ready", return_value=False),
            patch.object(offline, "prepare_runtime", return_value=False) as prepare,
            patch("urllib.request.urlopen") as urlopen,
        ):
            offline.install("fr_en", lambda *args: changes.append(args), cancelled)
            prepare.assert_called_once()
            progress, passed_cancel = prepare.call_args.args
            progress("Preparing the offline engine…")
            self.assertEqual(changes[-1], ("Preparing the offline engine…", True))
            self.assertIs(passed_cancel, cancelled)
            urlopen.assert_not_called()

    def test_runtime_stamp_matches_python_and_requirements(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
            patch(
                "bellelangue.offline.subprocess.Popen",
                side_effect=[Process(), Process(), Process()],
            ) as popen,
        ):
            offline.PYTHON.parent.mkdir(parents=True)
            offline.PYTHON.touch()
            self.assertFalse(offline.runtime_ready())
            messages = []
            self.assertTrue(offline.prepare_runtime(messages.append))
            self.assertTrue(offline.runtime_ready())
            self.assertEqual(
                messages,
                [
                    "Creating the offline engine…",
                    "Installing translation libraries…",
                    "Checking the offline engine…",
                ],
            )
            self.assertEqual(popen.call_count, 3)
            with patch.object(offline, "ENGINE", ("different",)):
                self.assertFalse(offline.runtime_ready())

    def test_runtime_setup_can_be_cancelled(self):
        checks = iter((False, True))
        process = Process(polls=(None, None, None, None))
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
            patch("bellelangue.offline.subprocess.Popen", return_value=process) as popen,
        ):
            offline.PYTHON.parent.mkdir(parents=True)
            offline.PYTHON.touch()
            self.assertFalse(offline.prepare_runtime(cancelled=lambda: next(checks)))
            popen.assert_called_once()
            self.assertTrue(process.terminated)
            self.assertFalse(offline.runtime_ready())

    def test_runtime_failure_is_reported_without_stamp(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
            patch(
                "bellelangue.offline.subprocess.Popen",
                return_value=Process(polls=(1,), returncode=1),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "offline engine"):
                offline.prepare_runtime()
            self.assertFalse(offline.runtime_ready())

    def test_runtime_timeout_stops_process(self):
        process = Process(polls=(None, None, None, None))
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offline, "ROOT", Path(folder)),
            patch.object(offline, "PYTHON", Path(folder) / "runtime/bin/python"),
            patch("bellelangue.offline.subprocess.Popen", return_value=process),
            patch("bellelangue.offline.time.monotonic", side_effect=[0, 181]),
        ):
            with self.assertRaisesRegex(ValueError, "offline engine"):
                offline.prepare_runtime()
            self.assertTrue(process.terminated)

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
