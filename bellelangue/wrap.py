"""Hard line breaks of terminal, mail and PDF text are joined for translation.

The selection is shown as it was selected. Only the text that goes to the
engine gets its paragraphs back, because the engine reads every line alone:
one French sentence over three lines became three unrelated fragments, and
"d'un traducteur humain d'outils / informatiques" turned the tools into "IT".
"""

import re

FULL = 0.8  # a line this close to the longest one reaches the margin
LINES = 3  # shorter paragraphs keep their breaks, as in "Best regards,\nJohn Smith"
WIDTH = 30  # wrapped lines are this long; a poem or a subtitle is not
MARK = re.compile(  # the start of a list item, heading, quote, link or rule
    r"^(?:\s|[-*+•·–—>]\s|#{1,6}\s|\d{1,3}[.)]\s|\[[ xX]\]|[a-z]+://|www\.|[-=|+~:_ ]+$)"
)
END = (";", "{", "}", "|", "\\")


def join(text):
    """The text with the line breaks of its hard-wrapped paragraphs replaced by spaces."""
    out, paragraph = [], []
    for line in [*text.split("\n"), ""]:
        if line.strip():
            paragraph.append(line)
            continue
        out += _unwrap(paragraph)
        out.append(line)
        paragraph = []
    return "\n".join(out[:-1])


def _unwrap(lines):
    if len(lines) < LINES:
        return lines
    width = max(len(line) for line in lines)
    if width < WIDTH:
        return lines
    # At least half of the lines before the last reach the margin, as wrapped text does.
    if sum(len(line) >= FULL * width for line in lines[:-1]) * 2 < len(lines) - 1:
        return lines
    out = [lines[0]]
    for number, line in enumerate(lines[1:], 1):
        previous = out[-1]
        first = line.lstrip()[:1]
        last = previous[-1:]
        spaced = _unspaced(first) or _unspaced(last)
        # A short line before the last one starts something new, like a signature.
        deliberate = len(line) < FULL * width and number < len(lines) - 1
        # A word that would have fitted shows that the break was meant.
        deliberate |= len(previous) + 1 + len(line.lstrip().split(" ", 1)[0]) <= width
        if spaced or deliberate or MARK.match(line) or previous.endswith(END) or MARK.match(previous):
            out.append(line)
        elif last == "-" and first.islower():
            out[-1] += line  # a word divided at the end of the line
        else:
            out[-1] += " " + line
    return out


def _unspaced(character):
    code = ord(character) if character else 0
    return 0x2E80 <= code <= 0x9FFF or 0xF900 <= code <= 0xFAFF or 0xFF00 <= code <= 0xFFEF
