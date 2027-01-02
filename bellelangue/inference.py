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


# Abbreviations of the five supported languages that usually come before a name or a number.
ABBREVIATIONS = set(
    "abb abs av bd bsp bzw ca dott dr dra evtl fig figg gen ggf hr inkl jr mme mlle mr mrs "
    "ms nr núm nro pag pág prof rev sig sr sra srta st str tel vgl vol vs zzgl".split()
)


def sentences(line):
    """Split at the end of sentences, not after "z. B.", "Dr." or "am 3. Mai"."""
    start = 0
    for end in re.finditer(r"[.!?…](?:\s?»|[\"'”’)\]])*\s+", line):
        following = line[end.end() : end.end() + 1]
        if following.islower():
            continue
        if line[end.start()] == ".":
            word = re.search(r"[^\W_]*$", line[start : end.start()]).group()
            initial = len(word) == 1 and word != "I"
            ordinal = word.isdecimal() and len(word) < 3
            if initial or ordinal or word.lower() in ABBREVIATIONS:
                continue
        yield line[start : end.end()].strip()
        start = end.end()
    if line[start:].strip():
        yield line[start:].strip()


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
    output = []
    for line in text.splitlines():
        inputs = [s for sentence in sentences(line) for s in segments(sentence, tokenizer)]
        results = (
            translator.translate_batch(
                inputs, beam_size=3, max_batch_size=8, max_input_length=0, max_decoding_length=512
            )
            if inputs
            else []
        )
        output.append(" ".join("".join(r.hypotheses[0]).replace("▁", " ").strip() for r in results))
    return "\n".join(output)


if __name__ == "__main__":
    text = sys.stdin.read()
    if sys.argv[1] == "--detect":
        from wordfreq import zipf_frequency

        sys.stdout.write(short_language(text, sys.argv[2:], zipf_frequency))
    else:
        for directory in sys.argv[1:]:
            text = run(text, Path(directory))
        sys.stdout.write(text)
