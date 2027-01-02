"""Reading order of recognised words: prose column by column, table rows whole."""

import unittest

from bellelangue import layout

LEFT = ["The quick brown fox", "jumps over the lazy", "dog near the river."]
RIGHT = ["Ein schneller brauner", "Fuchs springt uber den", "Hund nahe dem Fluss."]


def page(*rows, paragraph=True):
    """A Tesseract tsv page.

    A row is a list of pieces and a piece is a string of words. Pieces sit 400 px apart,
    words 9 px per letter plus a 5 px space. With `paragraph`, every row is its own
    paragraph, as Tesseract reports rows that lie far apart.
    """
    out = ["\t".join(layout.COLUMNS)]
    for number, row in enumerate(rows, 1):
        count = 0
        for index, piece in enumerate(row):
            left = 400 * index
            for word in piece.split():
                count += 1
                out.append(
                    f"5\t1\t1\t{number if paragraph else 1}\t{number}\t{count}\t{left}\t{30 * number}\t"
                    f"{9 * len(word)}\t20\t95\t{word}"
                )
                left += 9 * len(word) + 5
    return "\n".join(out)


def read(*rows, **options):
    return layout.text(layout.words(page(*rows, **options)))


class LayoutTests(unittest.TestCase):
    def test_one_column_keeps_tesseract_order(self):
        rows = [["Machine translation is a"], ["branch of computational"], ["linguistics."]]
        self.assertEqual(read(*rows, paragraph=False), "Machine translation is a\nbranch of computational\nlinguistics.")

    def test_lines_with_descenders_stay_in_one_block(self):
        # The box of a line with descenders ends lower, so the gap to the next line grows.
        rows = [["jumps over the lazy dog near"], ["the river and continues on"], ["into the dark forest."]]
        self.assertEqual(read(*rows, paragraph=False), "jumps over the lazy dog near\nthe river and continues on\ninto the dark forest.")

    def test_two_aligned_columns_are_read_column_by_column(self):
        self.assertEqual(read(*zip(LEFT, RIGHT), paragraph=False), "\n".join(LEFT) + "\n\n" + "\n".join(RIGHT))

    def test_columns_of_different_lengths(self):
        rows = [list(parts) for parts in zip(LEFT + ["It was a sunny morning."], RIGHT + [""])]
        self.assertEqual(
            read(*rows, paragraph=False),
            "\n".join(LEFT + ["It was a sunny morning."]) + "\n\n" + "\n".join(RIGHT),
        )

    def test_staggered_columns_too(self):
        # Tesseract gives the staggered lines their own numbers, but one paragraph.
        rows = [[LEFT[0], ""], ["", RIGHT[0]], [LEFT[1], ""], ["", RIGHT[1]], [LEFT[2], ""], ["", RIGHT[2]]]
        self.assertEqual(read(*rows, paragraph=False), "\n".join(LEFT) + "\n\n" + "\n".join(RIGHT))

    def test_three_columns(self):
        third = ["La rapida volpe marrone", "salta sopra il cane lento", "vicino al fiume gelato."]
        self.assertEqual(
            read(*zip(LEFT, RIGHT, third), paragraph=False),
            "\n".join(LEFT) + "\n\n" + "\n".join(RIGHT) + "\n\n" + "\n".join(third),
        )

    def test_heading_across_both_columns_comes_first(self):
        heading = ["A heading that spans the whole width of the capture"]
        self.assertEqual(
            read(heading, *zip(LEFT, RIGHT), paragraph=False),
            "A heading that spans the whole width of the capture\n\n" + "\n".join(LEFT) + "\n\n" + "\n".join(RIGHT),
        )

    def test_table_rows_stay_whole(self):
        self.assertEqual(
            read(["Apples", "1.20"], ["Pears", "0.80"], ["Bananas", "2.10"], paragraph=False),
            "Apples 1.20\nPears 0.80\nBananas 2.10",
        )

    def test_short_labels_belong_to_their_row(self):
        rows = [
            ["Alice:", "Hello, how are you today my friend?"],
            ["Bob:", "I am fine, thanks a lot. And you?"],
            ["Alice:", "Very well. Shall we start the meeting?"],
        ]
        self.assertEqual(
            read(*rows, paragraph=False),
            "Alice: Hello, how are you today my friend?\nBob: I am fine, thanks a lot. And you?\n"
            "Alice: Very well. Shall we start the meeting?",
        )

    def test_prose_beside_numbers_keeps_its_rows(self):
        rows = [
            ["Apples are red or green", "12", "1.20"],
            ["Pears are yellow and juicy", "8", "0.80"],
        ]
        self.assertEqual(
            read(*rows, paragraph=False),
            "Apples are red or green 12 1.20\nPears are yellow and juicy 8 0.80",
        )

    def test_one_line_is_never_split(self):
        self.assertEqual(
            read(["Where is the railway station", "and when does it leave"]),
            "Where is the railway station and when does it leave",
        )

    def test_bullets_far_left_stay_with_their_text(self):
        rows = [["•", "First item of a list"], ["•", "Second item of a list"], ["•", "Third item of a list"]]
        self.assertEqual(
            read(*rows, paragraph=False),
            "• First item of a list\n• Second item of a list\n• Third item of a list",
        )

    def test_a_page_number_beside_the_last_line_is_left_alone(self):
        rows = [["This is the end of a paragraph that fills"], ["the line", "12"]]
        self.assertEqual(read(*rows, paragraph=False), "This is the end of a paragraph that fills\nthe line 12")

    def test_paragraphs_from_tesseract(self):
        rows = [["This is the first paragraph"], ["of a longer text."], ["This is the second paragraph"], ["of the same text."]]
        regrouped = [
            word if word.line[2] <= 2 else layout.Word(word.left, word.top, word.right, word.bottom, (1, 2, word.line[2]), (1, 2), word.text)
            for word in layout.words(page(*rows, paragraph=False))
        ]
        self.assertEqual(
            layout.text(regrouped),
            "This is the first paragraph\nof a longer text.\n\nThis is the second paragraph\nof the same text.",
        )

    def test_chinese_and_japanese_characters_are_not_separated(self):
        self.assertEqual(read(["机器", "翻译"]), "机器翻译")
        self.assertEqual(read(["これは日本の", "text"]), "これは日本の text")

    def test_output_that_is_not_a_table_is_refused(self):
        self.assertIsNone(layout.words("Where is the station?\n"))
        self.assertIsNone(layout.words(""))
        self.assertEqual(layout.text([]), "")


if __name__ == "__main__":
    unittest.main()
