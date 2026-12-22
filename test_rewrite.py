import unittest
from unittest.mock import patch

import json

from checks import change_ratio, list_terms, qualifiers, risk
from draft import segments, sentences
from rewrite import rewrite
from local_model import MODELS


class RewritingTests(unittest.TestCase):
    def test_equivalent_conditions(self):
        self.assertIsNone(risk("In the event that we need documents, we will email you.", "If we need documents, we'll email you."))
        self.assertIsNone(risk("You cannot submit it.", "You can't send it in."))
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
        with patch("rewrite.generate", return_value={"s1": "We will email you."}) as model:
            result = rewrite(text, MODELS[0])
        self.assertEqual(result["text"], text)
        self.assertTrue(result["notes"])
        self.assertEqual(model.call_count, 2)

    def test_valid_rewrite_and_context(self):
        text = "First wrapped\nparagraph.\n\nSecond paragraph."
        with patch("rewrite.generate", side_effect=[{"s1": "First paragraph."}, {"s1": "Next paragraph."}]) as model:
            result = rewrite(text, MODELS[0])
        self.assertEqual(result["text"], "First paragraph.\n\nNext paragraph.")
        self.assertIn("Second paragraph.", model.call_args_list[0].args[1][-1]["content"])

    def test_punctuation_alone_is_not_a_rewrite(self):
        self.assertIsNotNone(risk("We will call you.", "We'll call you!"))
        self.assertIsNotNone(risk("Ali paid Sara.", "Sara paid Ali."))
        with patch("rewrite.generate", return_value={"s1": "A clear plan!"}) as model:
            result = rewrite("A clear plan.", MODELS[0])
        self.assertEqual(model.call_count, 2)
        self.assertEqual(result["changed"], 0)
        self.assertEqual(result["text"], "A clear plan.")
        self.assertTrue(result["notes"])

    def test_second_attempt_can_replace_surface_edit(self):
        with patch("rewrite.generate", side_effect=[{"s1": "The meeting ended!"}, {"s1": "The meeting finished."}]):
            result = rewrite("The meeting ended.", MODELS[0])
        self.assertEqual(result["text"], "The meeting finished.")
        self.assertEqual("".join(text for text, _ in result["highlights"]), result["text"])
        self.assertTrue(any(new for _, new in result["highlights"]))

    def test_unknown_sender_and_frequency(self):
        original = "The report was reviewed by Sara before it was sent to Ali."
        with patch("rewrite.generate", return_value={"s1": "Sara reviewed the report before sending it to Ali."}):
            result = rewrite(original, MODELS[0])
        self.assertEqual(result["text"], "Sara reviewed the report before it was sent to Ali.")
        self.assertIsNotNone(risk("They often reply.", "They reply."))
        self.assertIsNotNone(risk("We can help.", "We help."))
        self.assertIsNotNone(risk("It hurts everyone, especially workers.", "Workers suffer."))
        self.assertIsNone(risk("It hurts everyone, especially workers.", "Everyone suffers, particularly workers."))

    def test_fallback_keeps_ability_and_grammar(self):
        source = "The policy has provided employees with the opportunity to work remotely. It can help."
        with patch("rewrite.generate", return_value={"s1": "Employees work remotely.", "s2": "It helps."}):
            result = rewrite(source, MODELS[0])
        self.assertEqual(result["text"], "The policy has allowed employees to work remotely. It can help.")

    def test_structural_alternative_preserves_qualifiers(self):
        source = "A lack of training may make it difficult for employees to use new software."
        with patch("rewrite.generate", return_value={"s1": source}):
            result = rewrite(source, MODELS[0])
        self.assertEqual(result["text"], "Without training, employees may struggle to use new software.")

    def test_long_paragraph_splits_without_loss(self):
        text = "This is a sentence. " * 175
        parts = list(segments(text))
        self.assertEqual("".join(piece for piece, _ in parts), text)
        self.assertTrue(all(len(piece) <= 1400 for piece, editable in parts if editable))

    def test_paragraph_keeps_good_sentences_and_retries_only_failed_claim(self):
        source = (
            "Inflation is the continuous increase in the prices of goods and services over time. "
            "It reduces the purchasing power of money, meaning people can buy fewer things with the same amount of money. "
            "Inflation can be caused by rising production costs, increased demand, or changes in the economy. "
            "It makes daily life difficult, especially for low-income families, because food, fuel, electricity, "
            "and other basic necessities become more expensive."
        )
        first = {
            "s1": "Inflation means prices for goods and services keep rising over time.",
            "s2": "As money loses purchasing power, people can buy less with the same amount.",
            "s3": "Causes include higher production costs, greater demand, or economic shifts.",
            "s4": "As food, fuel, electricity and other essentials cost more, daily life gets harder, especially for families on low incomes.",
        }
        fix = "Higher production costs, stronger demand or changes in the economy can lead to inflation."
        with patch("rewrite.generate", side_effect=[first, {"s3": fix}]) as model:
            result = rewrite(source, MODELS[1])
        self.assertEqual(model.call_args.kwargs["keys"], ["s3"])
        retry = json.loads(model.call_args.args[1][-1]["content"])
        self.assertEqual(retry["targets"]["s3"]["required_qualifiers"], ["can"])
        self.assertIn("qualifier", retry["targets"]["s3"]["fix"])
        self.assertEqual(result["text"], " ".join([first["s1"], first["s2"], fix, first["s4"]]))
        self.assertEqual(qualifiers(result["text"]), qualifiers(source))
        self.assertGreater(change_ratio(source, result["text"]), .25)
        self.assertFalse(result["notes"])

    def test_partial_rewrite_survives_failed_retry(self):
        source = "The train arrived late. Tickets may cost $10."
        with patch("rewrite.generate", side_effect=[
            {"s1": "The train was behind schedule.", "s2": "Tickets cost $20."}, {}
        ]):
            result = rewrite(source, MODELS[0])
        self.assertEqual(result["text"], "The train was behind schedule. Tickets may cost $10.")
        self.assertIn("1 of 2 unchanged", result["notes"][0])

    def test_one_word_swap_in_long_sentence_is_not_enough(self):
        source = "The store sells many different types of food to people in the area."
        with patch("rewrite.generate", return_value={"s1": source.replace("store", "shop")}):
            self.assertEqual(rewrite(source, MODELS[0])["changed"], 0)

    def test_sentence_boundaries(self):
        first = 'Dr. Lee wrote "Wait. Think first." at 3.30 p.m. today.'
        self.assertEqual(list(sentences(first + " We left.")), [first, "We left."])

    def test_concrete_list_items_are_not_narrowed(self):
        source = "Prices rose for food, fuel, electricity, and other necessities."
        self.assertEqual(list_terms(source), ["food", "fuel", "electricity"])
        self.assertIn("fuel", risk(source, "Food, gas and electricity now cost more."))
        self.assertIsNone(risk(source, "Food, fuel, electricity and other essentials now cost more."))
        self.assertEqual(list_terms("Higher costs, stronger demand, or changes in the economy."), [])


if __name__ == "__main__":
    unittest.main()
