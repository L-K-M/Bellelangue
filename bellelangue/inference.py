"""Executed only inside the optional offline runtime."""

import re
import sys
from pathlib import Path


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
        sentences = re.split(r"(?<=[.!?])\s+", line.strip())
        inputs = [s for sentence in sentences for s in segments(sentence, tokenizer)]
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
    for directory in sys.argv[1:]:
        text = run(text, Path(directory))
    sys.stdout.write(text)
