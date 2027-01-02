"""Hard line breaks are joined for translation; deliberate ones stay."""

import json
import unittest
from unittest.mock import patch

from bellelangue import config, wrap, worker

WRAPPED = [
    "Le gouvernement a annoncé hier que la réforme serait",
    "reportée. Il a expliqué que le projet nécessitait encore",
    "des discussions avec les partenaires sociaux avant d'être",
    "présenté au parlement.",
]


class WrapTests(unittest.TestCase):
    def test_wrapped_paragraph_is_one_paragraph(self):
        self.assertEqual(wrap.join("\n".join(WRAPPED)), " ".join(WRAPPED))

    def test_mail_body_and_signature(self):
        text = "\n".join(
            WRAPPED
            + [
                "",
                "Merci beaucoup pour votre aide. J'ai bien",
                "reçu votre message et j'y répondrai très",
                "bientôt. Bien cordialement,",
                "",
                "Best regards,",
                "John Smith",
            ]
        )
        self.assertEqual(
            wrap.join(text),
            " ".join(WRAPPED) + "\n\nMerci beaucoup pour votre aide. J'ai bien reçu votre message et j'y répondrai très bientôt. Bien cordialement,\n\nBest regards,\nJohn Smith",
        )

    def test_a_short_line_starts_something_new(self):
        # The last line of a paragraph is short. When more follows without a blank line,
        # it is kept apart, and so is the signature after it.
        text = "\n".join(WRAPPED[:3] + ["Best regards,", "John Smith"])
        self.assertEqual(wrap.join(text), " ".join(WRAPPED[:3]) + "\nBest regards,\nJohn Smith")

    def test_a_word_that_would_have_fitted_shows_a_deliberate_break(self):
        text = "\n".join(
            [
                "Le gouvernement a annoncé hier que la réforme serait reportée",
                "et",
                "une suite beaucoup plus longue qui continue sur cette ligne",
            ]
        )
        self.assertEqual(
            wrap.join(text),
            "Le gouvernement a annoncé hier que la réforme serait reportée\net\nune suite beaucoup plus longue qui continue sur cette ligne",
        )

    def test_list_heading_quote_table_and_code_keep_their_lines(self):
        text = "\n".join(
            [
                "- first item that is long enough to wrap",
                "  onto another line maybe even a third",
                "* second item here that is long and",
                "  wraps onto the next line as well",
                "",
                "1. first numbered item that is long",
                "   enough to wrap onto another line",
                "2. second numbered item that is long",
                "",
                "## A heading here that is quite long",
                "",
                "Some text that follows a heading can be long enough",
                "to look like wrapped text, but starts a new block.",
                "",
                "> quoted reply text that goes on and on",
                "> and on for a while longer than that",
                "",
                "| Name of the fruit  | Price in euros |",
                "| Apples are cheap   | 1.20            |",
                "|--------------------|-----------------|",
                "",
                "def recognise(image, languages):",
                "    return the text of the image;",
                "    # a comment that is long enough to",
                "    # look like a wrapped line of text",
                "",
                "https://example.example/a/very/long/address",
                "that continues on the next line here",
            ]
        )
        self.assertEqual(wrap.join(text), text)

    def test_poem_and_subtitles_keep_their_lines(self):
        poem = "Tyger Tyger, burning bright,\nIn the forests of the night;\nWhat immortal hand or eye,\nCould frame thy fearful symmetry?"
        self.assertEqual(wrap.join(poem), poem)
        subtitles = "- Where is the railway station?\n- Next to the post office.\n- Thank you very much indeed, sir."
        self.assertEqual(wrap.join(subtitles), subtitles)

    def test_short_blocks_are_left_alone(self):
        for text in ("Best regards,\nJohn Smith", "a\nb\nc", "", "one line", "a\n\nb", "Short line\nAnother short line\nThird short line here"):
            with self.subTest(text=text):
                self.assertEqual(wrap.join(text), text)

    def test_word_divided_at_a_hyphen(self):
        self.assertEqual(
            wrap.join("Le projet nécessitait encore des discus-\nsions avec les partenaires sociaux avant\nd'être présenté au parlement."),
            "Le projet nécessitait encore des discus-sions avec les partenaires sociaux avant d'être présenté au parlement.",
        )
        # A hyphen inside a line is kept and the lines are joined with a space.
        self.assertEqual(
            wrap.join("Le gouver-nement a annoncé hier que la réforme\nserait reportée. Il a expliqué que le projet\nné-cessitait encore des discussions avant."),
            "Le gouver-nement a annoncé hier que la réforme serait reportée. Il a expliqué que le projet né-cessitait encore des discussions avant.",
        )

    def test_lines_without_spaces_between_words_are_left_alone(self):
        text = "机器翻译是计算语言学的一个分支，\n它研究把一种语言翻译成另一种语言\n的软件，是一门年轻的学科。"
        self.assertEqual(wrap.join(text), text)


class WorkerTests(unittest.TestCase):
    @patch("bellelangue.worker.config.load", return_value=config.Settings())
    @patch("bellelangue.worker.model.translate", return_value={"translation": "x", "detected": "fr", "note": ""})
    def test_original_is_kept_and_engine_gets_paragraphs(self, translate, _):
        original = "\n".join(WRAPPED)
        result = worker.process(json.dumps({"text": original}).encode())
        self.assertEqual(result["text"], original)
        self.assertEqual(translate.call_args.args[1], " ".join(WRAPPED))


if __name__ == "__main__":
    unittest.main()
