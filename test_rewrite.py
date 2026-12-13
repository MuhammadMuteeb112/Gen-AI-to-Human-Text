import unittest
from unittest.mock import patch

from checks import risk
from draft import segments
from rewrite import rewrite
from local_model import MODELS


class RewritingTests(unittest.TestCase):
    def test_equivalent_conditions(self):
        self.assertIsNone(risk("In the event that we need documents, we will email you.", "If we need documents, we'll email you."))
        self.assertIsNone(risk("You cannot submit it.", "You can't submit it."))
        self.assertIsNone(risk("We were unable to upload.", "We couldn't upload."))
        self.assertIsNone(risk("If needed, we may pay up to 20%.", "We may pay up to 20% if needed."))

    def test_changed_claims(self):
        for source, output in [
            ("If needed, we will email you.", "We will email you."),
            ("It may save 20%.", "It will save 20%."),
            ("Up to 20%.", "20%."),
            ("It costs 20.", "It costs 30."),
            ('She said "yes".', 'She said "no".'),
        ]:
            with self.subTest(source=source):
                self.assertIsNotNone(risk(source, output))

    def test_wrapping_and_formatting(self):
        text = "# Heading\r\n\r\nA wrapped\r\nparagraph.\r\n\r\n- One item\r\n- Two items\r\n\n~~~python\nprint(1)\n~~~\n"
        parts = list(segments(text))
        self.assertEqual("".join(piece for piece, _ in parts), text)
        self.assertEqual([piece for piece, editable in parts if editable],
                         ["A wrapped\r\nparagraph.", "One item", "Two items"])

    def test_retry_and_exact_fallback(self):
        text = "If needed,\nwe may email you."
        with patch("rewrite.generate", return_value="We will email you.") as model:
            result = rewrite(text, MODELS[0])
        self.assertEqual(result["text"], text)
        self.assertTrue(result["notes"])
        self.assertEqual(model.call_count, 2)

    def test_valid_rewrite_and_context(self):
        text = "First wrapped\nparagraph.\n\nSecond paragraph."
        with patch("rewrite.generate", side_effect=["First paragraph.", "Second paragraph."]) as model:
            result = rewrite(text, MODELS[0])
        self.assertEqual(result["text"], "First paragraph.\n\nSecond paragraph.")
        self.assertIn("Second paragraph.", model.call_args_list[0].args[1][-1]["content"])


if __name__ == "__main__":
    unittest.main()
