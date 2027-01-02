"""Single-request helper. Input and output use anonymous pipes only."""

import io
import json
import struct
import sys
from dataclasses import replace

from . import config, model, ocr, offline
from .keys import keyring
from .languages import LANGUAGES

MAX_BYTES = 32 * 1024 * 1024
UNSURE = 60


def read_image(png, languages):
    if len(png) < 24 or not png.startswith(b"\x89PNG\r\n\x1a\n") or len(png) > MAX_BYTES:
        raise ValueError("Try capturing a smaller area.")
    w, h = struct.unpack(">II", png[16:24])
    if min(w, h) < 4 or max(w, h) > 16384 or w * h > 16_000_000:
        raise ValueError("Draw a rectangle around a few lines of text.")
    from PIL import Image, ImageOps, ImageStat

    def render(image):
        output = io.BytesIO()
        ImageOps.expand(image, border=12, fill=255).save(output, "PNG")
        return output.getvalue()

    try:
        with Image.open(io.BytesIO(png), formats=["PNG"]) as original:
            grey = original.convert("L")
            if w * h < 2_000_000 and max(w, h) < 4096:
                grey = grey.resize((w * 2, h * 2), Image.Resampling.LANCZOS)
            # A capture can hold dark text on a light page, light text on a dark
            # window, or both. Read both polarities, the likely one first, and
            # keep the more confident reading.
            inverted = render(ImageOps.invert(grey))
            normal = render(grey)
            images = [inverted, normal] if ImageStat.Stat(grey).mean[0] < 128 else [normal, inverted]
    except Exception:  # noqa: BLE001 - Pillow reports broken images in many ways.
        raise ValueError("Couldn’t read this image. Try capturing a smaller area.") from None
    return ocr.recognize_best(images, languages)


def process(data, image=False):
    result = {}
    try:
        prefs = config.load()
        choices = offline.OFFLINE if prefs.provider == "offline" else LANGUAGES
        confidence = 100
        if image:
            text, confidence = read_image(data, prefs.ocr)
        else:
            try:
                request = json.loads(data)
                text = request["text"]
                if not isinstance(text, str):
                    raise TypeError
            except (ValueError, TypeError, KeyError, RecursionError):
                raise ValueError("Select some text and try again.") from None
            prefs = replace(
                prefs,
                target=request.get("target", prefs.target),
                source=request.get("source", prefs.source),
            ).validate()
        text = model.normalize_lines(text).strip()
        if not text:
            raise ValueError("Select text or press Super + Alt + Shift + T to capture an area.")
        if len(text) > model.LIMIT:
            raise ValueError("Select up to 4,000 characters.")
        if model.BAD.search(text):
            raise ValueError("Select plain text without control characters.")
        result.update(text=text, source=prefs.source, target=prefs.target, languages=choices)
        token = keyring(prefs) if prefs.use_key else ""
        translation = model.translate(prefs, text, token)
        if confidence < UNSURE:
            caution = "Text recognition was unsure. Check the original."
            translation["note"] = "\n".join(filter(None, (caution, translation.get("note", ""))))
        result.update(translation)
    except ValueError as exc:
        result["error"] = str(exc)
    except Exception:  # noqa: BLE001 - Keep private input and credentials out of diagnostics.
        result["error"] = "Couldn’t translate this text. Check Bellelangue settings."
    return result


def main(image):
    limit = MAX_BYTES if image else 65536
    data = sys.stdin.buffer.read(limit + 1)
    result = (
        process(data, image) if len(data) <= limit else {"error": "Select a smaller area or less text."}
    )
    print(json.dumps(result))
