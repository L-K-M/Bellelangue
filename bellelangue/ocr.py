"""Local Tesseract reader. The screenshot only travels through stdin."""

import re
import subprocess

PNG = b"\x89PNG\r\n\x1a\n"
# Page segmentation mode 6 handles a single line or a uniform block of text;
# mode 11 handles sparse text, such as a word on a busy background.
MODES = (6, 11)
# Mean word confidence above which a reading is accepted without another try.
SURE = 80
UNREADABLE = "Tesseract couldn’t read the image or language data. Check your OCR languages."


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
        raise ValueError(UNREADABLE)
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


def _codes(language):
    codes = (
        list(dict.fromkeys(s.strip() for s in language.split("+"))) if isinstance(language, str) else []
    )
    if not codes or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", code) for code in codes):
        raise ValueError("Choose at least one valid text recognition language.")
    installed = languages()
    for code in codes:
        if code not in installed:
            raise ValueError(
                f"Tesseract language '{code}' is missing. Installed languages include {installed[0]}."
            )
    return "+".join(codes)


def _check(png):
    if not isinstance(png, (bytes, bytearray, memoryview)) or not bytes(png).startswith(PNG):
        raise ValueError("Capture a screen area and try again.")


def recognize(png, language):
    _check(png)
    output = _run(["stdin", "stdout", "-l", _codes(language), "--psm", "6"], bytes(png), timeout=30)
    text = "\n".join(s.rstrip() for s in output.splitlines()).strip()
    if not text:
        raise ValueError("No text found. Capture a clearer area or choose another recognition language.")
    return text


def _read(png, language, mode):
    """Return (text, score, confidence) from one Tesseract run with TSV output."""
    output = _run(["stdin", "stdout", "-l", language, "--psm", str(mode), "tsv"], png, timeout=30)
    rows = [row.split("\t") for row in output.splitlines()]
    names = ("level", "block_num", "par_num", "line_num", "conf", "text")
    if not rows or any(name not in rows[0] for name in names):
        raise ValueError(UNREADABLE)
    column = {name: rows[0].index(name) for name in names}
    width = max(column.values())
    paragraphs = []
    score = 0
    total = 0
    count = 0
    for fields in rows[1:]:
        if len(fields) <= width or fields[column["level"]] != "5":
            continue
        word = fields[column["text"]].strip()
        try:
            confidence = float(fields[column["conf"]])
            block, paragraph, line = (int(fields[column[name]]) for name in names[1:4])
        except ValueError:
            continue
        if not word or confidence < 0:
            continue
        if not paragraphs or paragraphs[-1][0] != (block, paragraph):
            paragraphs.append(((block, paragraph), []))
        lines = paragraphs[-1][1]
        if not lines or lines[-1][0] != line:
            lines.append((line, []))
        lines[-1][1].append(word)
        score += confidence if confidence >= 50 else 0
        total += confidence
        count += 1
    if not count:
        return "", 0, 0
    # Sparse mode reports every line as its own block; keep single newlines there.
    text = ("\n" if mode == 11 else "\n\n").join(
        "\n".join(" ".join(words) for _, words in lines) for _, lines in paragraphs
    )
    return text, score, total / count


def recognize_best(images, language):
    """Read every image in ``images`` and keep the most confident text.

    The images are tried in order, for example the capture as it is and then its
    inversion, so that light text on a dark background and dark text on a light
    background are both read. A reading with a mean word confidence of at least
    ``SURE`` is returned at once, so a clean capture costs a single run. Returns
    (text, mean word confidence 0-100).
    """
    if not images:
        raise ValueError("Capture a screen area and try again.")
    for image in images:
        _check(image)
    code = _codes(language)
    failure = None
    readings = []
    for mode in MODES:
        for image in images:
            try:
                reading = _read(image, code, mode)
            except ValueError as exc:
                failure = failure or exc
                continue
            readings.append(reading)
            if reading[1] and reading[2] >= SURE:
                return reading[0], reading[2]
    best = max(readings, default=("", 0, 0), key=lambda reading: reading[1])
    if best[0]:
        return best[0], best[2]
    if failure:
        raise failure
    raise ValueError("No text found. Capture a clearer area or choose another recognition language.")
