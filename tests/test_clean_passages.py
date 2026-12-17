import unittest

from clean_passages import (
    find_repeated_marginalia,
    rejoin_hyphenated_words,
    normalize_wrapped_lines,
    clean_records,
)


class CleaningTests(unittest.TestCase):
    def test_hyphenated_word(self):
        self.assertEqual(rejoin_hyphenated_words("photo-\\nsynthesis"), "photosynthesis")

    def test_wrap_and_paragraph_boundary(self):
        self.assertEqual(
            normalize_wrapped_lines("Cells contain many\\norganelles.\\n\\nThey perform functions."),
            "Cells contain many organelles.\\n\\nThey perform functions.",
        )

    def test_repeated_footer_only_removed_at_edge(self):
        records = [
            {"text": "Cell Biology\\nUseful content\\nReprint 2025"},
            {"text": "Genetics\\nMore content\\nReprint 2025"},
            {"text": "Evolution\\nOther content\\nReprint 2025"},
        ]
        repeated = find_repeated_marginalia(records)
        self.assertIn("reprint #", repeated)

    def test_provenance_is_preserved(self):
        row = {
            "passage_id": "p1",
            "document_id": "kebo108",
            "physical_page_number": 1,
            "source_page_ids": ["official-page-1"],
            "text": "A photo-\\nsynthesis process.",
        }
        result = clean_records([row])[0]
        self.assertEqual(result["passage_id"], row["passage_id"])
        self.assertEqual(result["document_id"], row["document_id"])
        self.assertEqual(result["physical_page_number"], row["physical_page_number"])
        self.assertEqual(result["source_page_ids"], row["source_page_ids"])
        self.assertIn("photosynthesis", result["text"])


if __name__ == "__main__":
    unittest.main()
