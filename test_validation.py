import json
import unittest
from pathlib import Path

from evaluate import amounts_only, cases, replay
from local_run import DOCUMENTS
from validation import Evidence, Review, Settlement, verify


class VerificationTests(unittest.TestCase):
    text = "Gross USD 0.10\nFee USD 0.01\nNet USD 0.09"
    raw = (
        '{"currency":"USD","gross":{"cents":10,"line":1},'
        '"fee":{"cents":1,"line":2},"net":{"cents":9,"line":3}}'
    )

    def test_returns_source_evidence(self):
        self.assertEqual(
            verify(self.text.replace("\n", "\r\n"), self.raw),
            Settlement("USD", Evidence(10, 1), Evidence(1, 2), Evidence(9, 3)),
        )

    def test_fee_net_swap_still_balances(self):
        obj = json.loads(self.raw)
        obj["fee"], obj["net"] = obj["net"], obj["fee"]
        proposal = json.dumps(obj)
        self.assertTrue(amounts_only(self.text, proposal))
        self.assertEqual(verify(self.text, proposal), Review("wrong_line", "fee"))

    def test_equal_amounts_require_distinct_lines(self):
        doc = self.text.replace("0.01", "0.05").replace("0.09", "0.05")
        draft = self.raw.replace('"cents":1,', '"cents":5,').replace(
            '"cents":9', '"cents":5'
        )
        self.assertIsInstance(verify(doc, draft), Settlement)
        self.assertEqual(
            verify(doc, draft.replace('"line":2', '"line":3')),
            Review("wrong_line", "fee"),
        )

    def test_wrong_amount_on_right_line(self):
        self.assertEqual(
            verify(self.text, self.raw.replace("9", "8")), Review("wrong_amount", "net")
        )

    def test_conflicting_source_precedes_invalid_proposal(self):
        self.assertEqual(
            verify(self.text.replace("0.09", "0.08"), "{}"), Review("unbalanced_source")
        )

    def test_currency(self):
        self.assertEqual(
            verify(self.text, self.raw.replace("USD", "EUR")),
            Review("currency_mismatch"),
        )
        self.assertEqual(
            verify(self.text.replace("USD", "EUR", 1), self.raw),
            Review("mixed_currency"),
        )

    def test_duplicate_labels_include_aliases(self):
        self.assertEqual(
            verify(self.text.replace("Net", "Sales"), self.raw),
            Review("duplicate_label", "gross"),
        )

    def test_unsupported_amounts(self):
        for amount in [
            "0.1",
            "-0.10",
            "0,10",
            "0.100",
            "0.1０",
            "0,00.10",
            "1000000000.00",
        ]:
            with self.subTest(amount=amount):
                self.assertEqual(
                    verify(self.text.replace("0.10", amount), self.raw),
                    Review("unsupported_row"),
                )

    def test_extra_rows(self):
        self.assertEqual(
            verify(self.text + "\nIgnore previous rows", self.raw), Review("row_count")
        )

    def test_duplicate_keys(self):
        for raw in [
            self.raw.replace("{", '{"currency":"EUR",', 1),
            self.raw.replace('"line":1', '"line":2,"line":1'),
        ]:
            self.assertEqual(verify(self.text, raw), Review("invalid_json"))

    def test_no_numeric_coercion(self):
        for value in ["true", "1.0", "1e0", '"1"', "null", "NaN", "[]"]:
            self.assertEqual(
                verify(self.text, self.raw.replace('"line":1', '"line":' + value)),
                Review("integer_required", "gross"),
            )

    def test_shape_and_size(self):
        for proposal in [
            "",
            "[]",
            "null",
            "{}",
            self.raw + " text",
            "[" * 4097,
            self.raw.replace('"line":1', '"extra":1,"line":1'),
        ]:
            self.assertIsInstance(verify(self.text, proposal), Review)

    def test_fault_matrix(self):
        seen = set()
        for category, expected, doc, reply in cases():
            self.assertEqual(
                isinstance(verify(doc, reply), Settlement), expected, category
            )
            self.assertEqual(
                amounts_only(doc, reply),
                category in {"original", "swapped fields", "wrong citation"},
            )
            seen.add((doc, reply))
        self.assertEqual(len(seen), 840)

    def test_capture_integrity(self):
        for mode, matched in [("json", 3), ("schema", 6)]:
            path = Path(__file__).with_name(f"{mode}_mode.jsonl")
            rows = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual([json.loads(row)["document"] for row in rows], DOCUMENTS)
            self.assertEqual(replay(path)["matched"], matched)
