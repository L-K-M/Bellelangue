"""Local Tesseract reader. The screenshot only travels through stdin."""

import re
import subprocess
from dataclasses import dataclass
from statistics import median

# One row per word with its position, printed before the plain text.
ROW = re.compile(r"[1-5](?:\t-?\d+){9}\t")
RIGHT_TO_LEFT = re.compile("[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")
NO_SPACES = re.compile("[\u0e00-\u0e7f\u3000-\u30ff\u3400-\u9fff\uff00-\uffef]")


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


@dataclass
class Line:
    text: str
    first: int  # Width of the first word.
    right: int
    top: int
    height: int


def read_lines(output):
    """Separate the plain text from the word positions. Return no positions if they don't match."""
    text, words = [], {}
    for row in output.splitlines():
        if ROW.match(row):
            cells = row.split("\t", 11)
            if cells[0] == "5" and cells[11].strip():
                words.setdefault(tuple(cells[1:5]), []).append([int(cell) for cell in cells[6:10]])
        elif not row.startswith("level\tpage_num\t"):
            text.append(row.rstrip())
    filled = [row.strip() for row in text if row.strip()]
    if len(filled) != len(words):
        return "\n".join(text).strip(), []
    lines = []
    for row, boxes in zip(filled, words.values(), strict=True):
        top = min(y for _, y, _, _ in boxes)
        lines.append(
            Line(
                row,
                boxes[0][2],
                max(x + width for x, _, width, _ in boxes),
                top,
                max(y + height for _, y, _, height in boxes) - top,
            )
        )
    return "\n".join(text).strip(), lines


def join(before, after):
    if re.search(r"[^\W\d_]-$", before):
        if re.match(r"(?:und|oder|bis|and|or|et|ou|e|o|y)\b", after):
            return f"{before} {after}"
        return (before[:-1] if after[0].islower() else before) + after
    if NO_SPACES.match(before[-1]) and NO_SPACES.match(after[0]):
        return before + after
    return f"{before} {after}"


def paragraphs(lines):
    """Undo line wrapping. A line was wrapped if the next word had no room left on it."""
    height = median(line.height for line in lines)
    steps = [after.top - before.top for before, after in zip(lines, lines[1:], strict=False)]
    gap = max(1.5 * median(steps), 1.2 * height) if len(steps) > 1 else 2.5 * height
    groups = [[lines[0]]]
    for step, line in zip(steps, lines[1:], strict=True):
        if step > gap:
            groups.append([])
        groups[-1].append(line)

    edge = max(line.right for line in lines)
    result = []
    for group in groups:
        pairs = list(zip(group, group[1:], strict=False))
        # Ragged text leaves a little more room. A small letter says that the sentence goes on.
        full = [
            before.right + after.first + height * (2 if after.text[0].islower() else 0.5) > edge
            for before, after in pairs
        ]
        # In a list or a menu only the longest entry reaches the edge.
        prose = sum(full) >= 0.6 * len(full) and len(group[0].text.split()) > 3
        text = group[0].text
        for (before, after), wrapped in zip(pairs, full, strict=True):
            item = re.match(r"[-–•·*▪◦]\s", after.text) or (
                re.match(r"\d+[.)]\s", after.text) and before.text[-1] in ".:;!?"
            )
            if wrapped and not item and (prose or after.text[0].islower()):
                text = join(text, after.text)
            else:
                text += "\n" + after.text
        result.append(text)
    return "\n\n".join(result)


def recognize(png, language):
    if not isinstance(png, (bytes, bytearray, memoryview)) or not bytes(png).startswith(
        b"\x89PNG\r\n\x1a\n"
    ):
        raise ValueError("Capture a screen area and try again.")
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
    # Page segmentation mode 6 handles a single line or a uniform block of text.
    arguments = ["stdin", "stdout", "-l", "+".join(codes), "--psm", "6"]
    for kind in ("txt", "tsv"):
        arguments += ["-c", f"tessedit_create_{kind}=1"]
    text, lines = read_lines(_run(arguments, bytes(png), timeout=30))
    if lines and not RIGHT_TO_LEFT.search(text):
        text = paragraphs(lines)
    if not text:
        raise ValueError("No text found. Capture a clearer area or choose another recognition language.")
    return text
