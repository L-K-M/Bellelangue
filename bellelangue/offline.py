"""On-demand, checksum-pinned Argos packs. Inference never downloads anything."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from .languages import LANGUAGES, OFFLINE

ROOT = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "bellelangue"
PYTHON = ROOT / "runtime/bin/python"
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


def prepare_runtime():
    options = {"timeout": 180, "stdin": subprocess.DEVNULL, "capture_output": True}
    try:
        if os.environ.get("FLATPAK_ID") == "ch.lkmc.Bellelangue":
            from .sandbox import prepare_python

            prepare_python(PYTHON)
        elif not PYTHON.exists():
            subprocess.run(
                [sys.executable, "-I", "-m", "venv", PYTHON.parents[1]], check=True, **options
            )
        subprocess.run(
            [
                PYTHON,
                "-I",
                "-m",
                "pip",
                "--isolated",
                "install",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "ctranslate2==4.9.4",
                "sentencepiece==0.2.3",
            ],
            check=True,
            **options,
        )
        subprocess.run([PYTHON, "-I", "-c", "import ctranslate2, sentencepiece"], check=True, **options)
    except (OSError, subprocess.SubprocessError):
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


def install(pair):
    version, size, digest = PAIRS[pair]
    url = f"https://argos-net.com/v1/translate-{pair}-{version}.argosmodel"
    packs = ROOT / "packs"
    packs.mkdir(mode=0o700, parents=True, exist_ok=True)
    if installed(pair):
        return
    prepare_runtime()
    with tempfile.TemporaryDirectory(dir=packs) as staging, tempfile.TemporaryFile(dir=packs) as archive:
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Bellelangue/0.1 (+https://github.com/L-K-M/Bellelangue)"}
            )
            with urllib.request.urlopen(request, timeout=45) as response:
                while block := response.read(256 * 1024):
                    if archive.tell() + len(block) > size * 1_000_000:
                        raise ValueError("The pack is larger than expected. Download stopped.")
                    archive.write(block)
            archive.seek(0)
            unpack(archive, Path(staging), digest)
            if not installed(pair):
                Path(staging).rename(packs / pair)
        except (OSError, zipfile.BadZipFile):
            raise ValueError(
                "Couldn’t download the pack. Check your connection and free space."
            ) from None


def detect(text):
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
                Path(__file__).with_name("inference.py"),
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
