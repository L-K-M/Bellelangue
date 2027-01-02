"""Reading order of recognised words: down each column, across each table row.

Tesseract's block mode reads a capture line by line across its whole width, so
two columns of text come out interleaved. Its word boxes say where every word
sits, and that is enough to put prose back in the order a person reads it.
"""

from dataclasses import dataclass
from statistics import median

COLUMNS = (
    "level", "page_num", "block_num", "par_num", "line_num", "word_num",
    "left", "top", "width", "height", "conf", "text",
)
GUTTER = 1.0  # columns are a line height apart; word spaces are a third of that
BLOCK = 1.2  # lines further apart than this many line heights form a new block
PROSE = (4, 20)  # a piece with this many words, or this many letters, is prose


@dataclass(frozen=True)
class Word:
    left: int
    top: int
    right: int
    bottom: int
    line: tuple  # Tesseract's block, paragraph and line numbers
    paragraph: tuple  # Tesseract's block and paragraph numbers
    text: str


def words(output):
    """The words of Tesseract's tsv output, or None when that is not what came back."""
    rows = [line.split("\t", 11) for line in output.splitlines() if line.strip()]
    if not rows or tuple(column.strip() for column in rows[0][:11]) != COLUMNS[:11]:
        return None
    found = []
    for row in rows[1:]:
        if len(row) != 12 or row[0] != "5" or not row[11].strip():
            continue
        try:
            left, top, width, height = (int(row[n]) for n in range(6, 10))
            place = tuple(int(row[n]) for n in range(2, 5))
        except ValueError:
            continue
        if width > 0 and height > 0:
            found.append(Word(left, top, left + width, top + height, place, place[:2], row[11].strip()))
    return found


def text(found):
    """The words as text, with an empty line between paragraphs and between columns."""
    written = []
    for line in _lines(found):
        if line and written and written[-1] and line[0].paragraph != written[-1][0].paragraph:
            written.append([])
        written.append(line)
    return "\n".join(_write(line) for line in written).strip()


def _lines(found):
    """Rows of words in reading order; an empty row marks a gap between columns."""
    if not found:
        return []
    height = median(word.bottom - word.top for word in found)
    rows, key = [], None
    for word in found:
        if word.line != key:
            rows.append([])
            key = word.line
        rows[-1].append(word)
    for row in rows:
        row.sort(key=lambda word: word.left)
    # Lines that follow each other closely belong to one block. A heading above two
    # columns is its own block as soon as there is a little more space below it.
    tops = {id(row): min(word.top for word in row) for row in rows}
    blocks, bottom = [], None
    for row in sorted(rows, key=lambda row: tops[id(row)]):
        if blocks and tops[id(row)] - bottom < BLOCK * height:
            blocks[-1].append(row)
        else:
            blocks.append([row])
        bottom = max(word.bottom for word in row)
    return [line for block in blocks for line in _band(block, height)]


def _band(band, height):
    """The rows of one block of text in reading order."""
    start, end, gutters = _columns(band, height)
    if start is None:
        return band
    if start > 0 or end < len(band):
        # Rows that cross the gutter, such as a heading, are blocks of their own.
        return _band(band[:start], height) + _band(band[start:end], height) + _band(band[end:], height)
    columns = [
        [piece for row in band if (piece := [word for word in row if _region(word, gutters) == column])]
        for column in range(len(gutters) + 1)
    ]
    if all(_prose(column) for column in columns) and any(len(column) > 1 for column in columns):
        # Two text columns side by side: read the left one to its end, then the right one.
        lines = []
        for column in columns:
            if column:
                lines += [[]] + _lines([word for row in column for word in row])
        return lines
    return band


def _region(word, gutters):
    """The column a word lies in: the number of gutters to its left."""
    return sum(word.left > gutter for gutter in gutters)


def _columns(band, height):
    """Where the longest run of consecutive rows is split by gutters: (first, last, gutters)."""
    best = (None, None, ())
    for start in range(len(band)):
        for end in range(len(band), start, -1):
            gutters = _gutters(band[start:end], height)
            if gutters:
                if end - start > (best[1] or 0) - (best[0] or 0):
                    best = (start, end, gutters)
                break
    return best


def _gutters(rows, height):
    """The x positions of the whitespace bands, at least a line height wide, between words."""
    gutters, end = [], None
    for left, right in sorted((word.left, word.right) for row in rows for word in row):
        if end is not None and left - end >= GUTTER * height:
            gutters.append(end)
        end = right if end is None else max(end, right)
    return gutters


def _prose(column):
    """Whether the pieces of a column are mostly sentences rather than table cells."""
    words, letters = PROSE
    pieces = sum(len(row) >= words or sum(len(word.text) for word in row) >= letters for row in column)
    return pieces * 2 >= len(column)


def _write(line):
    if not line:
        return ""
    written = line[0].text
    for word, following in zip(line, line[1:]):
        # Chinese and Japanese are written without spaces between their characters.
        written += ("" if _unspaced(word.text[-1]) and _unspaced(following.text[0]) else " ") + following.text
    return written


def _unspaced(character):
    code = ord(character)
    return (
        0x2E80 <= code <= 0x9FFF  # radicals, kana, CJK punctuation and ideographs
        or 0xF900 <= code <= 0xFAFF
        or 0xFF00 <= code <= 0xFFEF  # full-width forms
        or 0x20000 <= code <= 0x3FFFF
    )
