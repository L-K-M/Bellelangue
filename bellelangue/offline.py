"""On-demand, checksum-pinned Argos packs. Inference never downloads anything."""

import hashlib
import http.client
import os
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

from .languages import LANGUAGES, OFFLINE

ROOT = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "bellelangue"
PYTHON = ROOT / "runtime/bin/python"
INFERENCE = Path(__file__).with_name("inference.py")
ENGINE = ("ctranslate2==4.9.4", "sentencepiece==0.2.3", "wordfreq==3.1.1")
PAIRS = {
    # Argos package version, download size (MB), SHA-256.
    "fr_en": ("1_9", 67, "3b3052fee6bb1e8e8e632a26a723eb2a2c7710dfe73ba61ffd9b83e85d4f14c1"),
    "de_en": ("1_3", 151, "becc2b0011f8249fcb89be9ecb75ba0d876b1fab93c28ee6ff0420936897d637"),
    "it_en": ("1_0", 88, "d2dd23b8b702f612b8127f07c7a0391f5f2a8b93344e6ddc9dd93c81824e85cb"),
    "es_en": ("1_0", 88, "1b963aa0e0cb6e5ce874f0aa1a1949a19bc4d762e833532239a8834340f6b378"),
    "en_fr": ("1_9", 66, "3a65ed83364f4e7b06e30f9dd823db1934899ed3ce839e63f46dc7b09dc797b4"),
    "en_de": ("1_3", 151, "6cd847f0c06c9c66013e6b0932e07fd54a6d90894659c02bf6c5247b72fb25b1"),
    "en_it": ("1_0", 88, "dde2180001a47904ecbbd688a41e35db8a040e4fd5b52e4f29b4bb499516ab32"),
    "en_es": ("1_0", 88, "d698d0ef87ad70d5d184b7fa6965905bf4368f09a2bb9ffb165a79bac96af0c4"),
}


def installed(pair):
    return PYTHON.exists() and (ROOT / "packs" / pair / "model/model.bin").exists()


def label(pair):
    return " → ".join(LANGUAGES[c] for c in pair.split("_"))


def runtime_ready():
    try:
        stamp = (ROOT / "runtime/requirements").read_text(encoding="utf-8")
        return PYTHON.exists() and stamp.splitlines() == [sys.implementation.cache_tag, *ENGINE]
    except (OSError, UnicodeError):
        return False


def _stop_process(process):
    for sig, wait in ((signal.SIGTERM, 3), (signal.SIGKILL, 1)):
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid, sig)
        except (PermissionError, ProcessLookupError):
            try:
                process.kill()
            except ProcessLookupError:
                return
        try:
            process.wait(timeout=wait)
            return
        except subprocess.TimeoutExpired:
            continue


def _run_command(args, cancelled=lambda: False, timeout=180):
    process = subprocess.Popen(
        args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    deadline = time.monotonic() + timeout
    try:
        while process.poll() is None:
            if cancelled():
                _stop_process(process)
                return False
            if time.monotonic() >= deadline:
                _stop_process(process)
                raise subprocess.TimeoutExpired(args, timeout)
            time.sleep(0.1)
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, args)
        return True
    finally:
        if process.poll() is None:
            _stop_process(process)
            process.wait()


def _write_runtime_stamp():
    path = ROOT / "runtime/requirements"
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent,
        mode="w",
        encoding="utf-8",
        delete=False,
    ) as file:
        try:
            file.write("\n".join([sys.implementation.cache_tag, *ENGINE]))
            file.flush()
            os.replace(file.name, path)
        finally:
            Path(file.name).unlink(missing_ok=True)


def prepare_runtime(progress=lambda _: None, cancelled=lambda: False):
    try:
        progress("Preparing the offline engine…")
        # Re-running venv also repairs a partially installed interpreter.
        if not _run_command(
            [sys.executable, "-I", "-m", "venv", PYTHON.parents[1]], cancelled
        ):
            return False
        progress("Installing translation libraries…")
        if not _run_command(
            [
                PYTHON,
                "-I",
                "-m",
                "pip",
                "--isolated",
                "install",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                *ENGINE,
            ],
            cancelled,
        ):
            return False
        progress("Checking the offline engine…")
        if not _run_command(
            [PYTHON, "-I", "-c", "import ctranslate2, sentencepiece, wordfreq"], cancelled
        ):
            return False
        if cancelled():
            return False
        _write_runtime_stamp()
        return True
    except (OSError, subprocess.SubprocessError):
        if cancelled():
            return False
        raise ValueError(
            "Couldn’t install the offline engine. Check Python, pip and access to PyPI."
        ) from None


def unpack(archive, folder, checksum):
    if hashlib.file_digest(archive, "sha256").hexdigest() != checksum:
        raise ValueError("The pack failed its checksum. Try downloading it again.")
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            name = item.filename.partition("/")[2]
            if name in {
                "sentencepiece.model",
                "model/model.bin",
                "model/config.json",
                "model/shared_vocabulary.json",
                "model/shared_vocabulary.txt",
                "README.md",
            }:
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(item) as source, path.open("xb") as output:
                    shutil.copyfileobj(source, output)
    if not all((folder / name).exists() for name in ("sentencepiece.model", "model/model.bin")):
        raise ValueError("This pack is incomplete.")


def install(pair, progress=lambda *args: None, cancelled=lambda: False):
    version, size, digest = PAIRS[pair]
    url = f"https://argos-net.com/v1/translate-{pair}-{version}.argosmodel"
    packs = ROOT / "packs"
    packs.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not runtime_ready():
        progress("Installing the offline engine…", True)
        if not prepare_runtime(progress, cancelled):
            return
    if cancelled() or installed(pair):
        return
    with tempfile.TemporaryDirectory(dir=packs) as staging, tempfile.TemporaryFile(dir=packs) as archive:
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Bellelangue/0.1 (+https://github.com/L-K-M/Bellelangue)"}
            )
            progress("Connecting to Argos…", True)
            with urllib.request.urlopen(request, timeout=45) as response:
                previous = 0
                while block := response.read(256 * 1024):
                    if cancelled():
                        return
                    if archive.tell() + len(block) > size * 1_000_000:
                        raise ValueError("The pack is larger than expected. Download stopped.")
                    archive.write(block)
                    downloaded = archive.tell() // 1_000_000
                    if downloaded > previous:
                        previous = downloaded
                        progress(f"{label(pair)} · {downloaded} of {size} MB", True)
            if cancelled():
                return
            progress("Checking the download…")
            archive.seek(0)
            unpack(archive, Path(staging), digest)
            if not cancelled() and not installed(pair):
                Path(staging).rename(packs / pair)
        except (OSError, http.client.HTTPException, zipfile.BadZipFile):
            raise ValueError(
                "Couldn’t download the pack. Check your connection and free space."
            ) from None


def detect(text):
    # A statistical detector trained on prose struggles with isolated words.
    # The frequency lists live alongside the packs, never in system Python.
    if len(text) <= 128 and PYTHON.exists():
        try:
            code = subprocess.run(
                [PYTHON, "-I", INFERENCE, "--detect", *OFFLINE],
                input=text,
                capture_output=True,
                encoding="utf-8",
                check=True,
                timeout=5,
            ).stdout.strip()
            if code in OFFLINE:
                return code
        except (OSError, UnicodeError, subprocess.SubprocessError):
            # Older installations may have the translation engine alone.
            pass
    from langdetect import DetectorFactory, LangDetectException, detect

    DetectorFactory.seed = 0
    try:
        return detect(text)
    except LangDetectException:
        return ""


def route(source, target):
    if source == target:
        raise ValueError(f"Detected {LANGUAGES[target]}. Choose a different source or target language.")
    if source not in OFFLINE or target not in OFFLINE:
        raise ValueError("Choose a language supported by your offline packs or change providers.")
    if "en" in (source, target):
        return [f"{source}_{target}"]
    return [f"{source}_en", f"en_{target}"]


def translate_offline(text, source, target):
    if source == "auto":
        source = detect(text)
        if source not in OFFLINE:
            raise ValueError("Couldn’t identify a supported language. Choose the source language.")
    pairs = route(source, target)
    missing = [label(p) for p in pairs if not installed(p)]
    if missing:
        raise ValueError("Download " + " and ".join(missing) + " in Bellelangue settings.")
    try:
        value = subprocess.run(
            [
                PYTHON,
                "-I",
                INFERENCE,
                *(ROOT / "packs" / p for p in pairs),
            ],
            input=text,
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=75,
        ).stdout
    except (OSError, UnicodeError, subprocess.SubprocessError):
        raise ValueError(
            "Offline translation failed. Check the installed packs or try less text."
        ) from None
    return value, source
