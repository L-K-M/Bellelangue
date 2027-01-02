"""Local Tesseract reader. The screenshot only travels through stdin."""

import re
import subprocess

from .errors import SettingsError


def _run(args, image=None, timeout=15):
    try:
        result = subprocess.run(
            ["tesseract", *args],
            input=image,
            stdin=subprocess.DEVNULL if image is None else None,
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except OSError:
        raise ValueError(
            "Tesseract is not installed or couldn’t start. Check your installation."
        ) from None
    except subprocess.TimeoutExpired:
        raise ValueError("Text recognition did not finish. Try capturing a smaller area.") from None
    if result.returncode:
        # Never include Tesseract diagnostics from the user's image in a response.
        raise ValueError("Tesseract couldn’t read the image or language data. Check your OCR languages.")
    data = result.stdout
    return data.decode("utf-8", "replace") if isinstance(data, bytes) else data


def languages():
    output = _run(["--list-langs"])
    codes = {
        s.strip() for s in output.splitlines() if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", s.strip())
    }
    usable = sorted(codes - {"equ", "osd"})
    if not usable:
        raise ValueError("Tesseract has no installed recognition languages. Install a language pack.")
    return usable


def recognize(png, language):
    if not isinstance(png, (bytes, bytearray, memoryview)) or not bytes(png).startswith(
        b"\x89PNG\r\n\x1a\n"
    ):
        raise ValueError("Capture a screen area and try again.")
    codes = (
        list(dict.fromkeys(s.strip() for s in language.split("+"))) if isinstance(language, str) else []
    )
    if not codes or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", code) for code in codes):
        raise SettingsError("Choose at least one valid text recognition language.")
    installed = languages()
    for code in codes:
        if code not in installed:
            raise SettingsError(
                f"Tesseract language '{code}' is not installed. Deselect it in Bellelangue settings "
                f"or install it. Installed languages include {installed[0]}."
            )
    # Page segmentation mode 6 handles a single line or a uniform block of text.
    output = _run(["stdin", "stdout", "-l", "+".join(codes), "--psm", "6"], bytes(png), timeout=30)
    text = "\n".join(s.rstrip() for s in output.splitlines()).strip()
    if not text:
        raise ValueError("No text found. Capture a clearer area or choose another recognition language.")
    return text
