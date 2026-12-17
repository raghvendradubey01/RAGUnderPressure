import unittest

from scripts.clean_passages import (
    clean_records,
    collapse_consecutive_duplicate_lines,
    find_repeated_marginalia,
    normalize_wrapped_lines,
    rejoin_hyphenated_words,
)


class CleaningTests(unittest.TestCase):
    def test_hyphenated_word(self):
        self.assertEqual(rejoin_hyphenated_words("photo-\nsynthesis"), "photosynthesis")

    def test_consecutive_duplicate_lines_are_collapsed(self):
        self.assertEqual(
            collapse_consecutive_duplicate_lines(
                "Five Kingdom Classification.\nFive Kingdom Classification.\n\nAnimalia."
            ),
            "Five Kingdom Classification.\n\nAnimalia.",
        )

    def test_nonconsecutive_repetition_is_preserved(self):
        self.assertEqual(
            collapse_consecutive_duplicate_lines(
                "Animalia.\nOther content.\nAnimalia."
            ),
            "Animalia.\nOther content.\nAnimalia.",
        )

    def test_wrap_and_paragraph_boundary(self):
        self.assertEqual(
            normalize_wrapped_lines("Cells contain many\norganelles.\n\nThey perform functions."),
            "Cells contain many organelles.\n\nThey perform functions.",
        )

    def test_sentence_boundary_is_not_joined(self):
        self.assertEqual(
            normalize_wrapped_lines("Cells are living units.\nThey contain organelles."),
            "Cells are living units.\n\nThey contain organelles.",
        )

    def test_heading_inside_paragraph_is_preserved(self):
        self.assertEqual(
            normalize_wrapped_lines("CHAPTER 8\nCells are the basic\nunits of life."),
            "CHAPTER 8\n\nCells are the basic units of life.",
        )

    def test_list_items_are_not_joined(self):
        self.assertEqual(
            normalize_wrapped_lines("Functions include\n1. Growth\n2. Repair"),
            "Functions include\n\n1. Growth\n\n2. Repair",
        )

    def test_repeated_footer_detection(self):
        records = [
            {"text": "Cell Biology\nUseful content\nReprint 2025"},
            {"text": "Genetics\nMore content\nReprint 2025"},
            {"text": "Evolution\nOther content\nReprint 2025"},
        ]
        repeated = find_repeated_marginalia(records)
        self.assertIn("reprint #", repeated)

    def test_repeated_footer_removed_at_edge(self):
        records = [
            {"text": "Cell Biology\nUseful content\nReprint 2025"},
            {"text": "Genetics\nMore content\nReprint 2025"},
            {"text": "Evolution\nOther content\nReprint 2025"},
        ]
        result = clean_records(records)
        self.assertTrue(all("Reprint 2025" not in row["text"] for row in result))

    def test_provenance_is_preserved(self):
        row = {
            "passage_id": "p1",
            "document_id": "kebo108",
            "physical_page_number": 1,
            "source_page_ids": ["official-page-1"],
            "text": "A photo-\nsynthesis process.",
        }
        result = clean_records([row])[0]
        self.assertEqual(result["passage_id"], row["passage_id"])
        self.assertEqual(result["document_id"], row["document_id"])
        self.assertEqual(result["physical_page_number"], row["physical_page_number"])
        self.assertEqual(result["source_page_ids"], row["source_page_ids"])
        self.assertIn("photosynthesis", result["text"])


if __name__ == "__main__":
    unittest.main()
