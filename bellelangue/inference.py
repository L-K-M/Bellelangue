"""Executed only inside the optional offline runtime."""

import re
import sys
from pathlib import Path


def short_language(text, languages, frequency):
    """Require a clear lead over the next language, even for a single word."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    if not 1 <= len(words) <= 8:
        return ""
    # The small lists cover words with a Zipf score of at least 3. Treat
    # missing words as just below that floor, so one name can't dominate.
    scores = []
    for code in languages:
        values = [frequency(word, code, wordlist="small") for word in words]
        coverage = sum(value > 0 for value in values)
        scores.append((sum(max(2.9, value) for value in values), code, coverage))
    scores.sort(reverse=True)
    best, code, known = scores[0]
    if known * 2 < len(words) or best - scores[1][0] < 0.55:
        return ""
    return code


def segments(line, tokenizer):
    # Never silently lose text at the model's input limit.
    pieces = tokenizer.encode(line, out_type=str)
    while len(pieces) > 200:
        end = next((n for n in range(200, 140, -1) if pieces[n].startswith("▁")), 200)
        yield pieces[:end]
        pieces = pieces[end:]
    if pieces:
        yield pieces


def run(text, pack):
    import ctranslate2
    import sentencepiece

    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(pack / "sentencepiece.model"))
    translator = ctranslate2.Translator(str(pack / "model"), device="cpu", intra_threads=4)
    lines = text.splitlines()
    # Collect every segment across all lines, tagged with its line index, so one
    # translate_batch call can batch consecutive segments instead of one call per
    # line. Blank lines, line order and segment order are preserved.
    line_segments = []
    for line_index, line in enumerate(lines):
        sentences = re.split(r"(?<=[.!?])\s+", line.strip())
        for sentence in sentences:
            for piece in segments(sentence, tokenizer):
                line_segments.append((line_index, piece))
    results_by_line = [[] for _ in lines]
    batch = []
    batch_lines = []

    def flush():
        if not batch:
            return
        results = translator.translate_batch(
            batch, beam_size=3, max_batch_size=8, max_input_length=0, max_decoding_length=512
        )
        for line_index, result in zip(batch_lines, results):
            results_by_line[line_index].append(
                "".join(result.hypotheses[0]).replace("▁", " ").strip()
            )
        batch.clear()
        batch_lines.clear()

    for line_index, piece in line_segments:
        batch.append(piece)
        batch_lines.append(line_index)
        if len(batch) >= 8:
            flush()
    flush()
    return "\n".join(" ".join(results_by_line[line_index]) for line_index in range(len(lines)))


if __name__ == "__main__":
    text = sys.stdin.read()
    if sys.argv[1] == "--detect":
        from wordfreq import zipf_frequency

        sys.stdout.write(short_language(text, sys.argv[2:], zipf_frequency))
    else:
        for directory in sys.argv[1:]:
            text = run(text, Path(directory))
        sys.stdout.write(text)
