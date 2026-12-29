import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from currency_eval import CAPTURE, decision, expected, normalize, score
from currency_run import documents


class CurrencyReplay(unittest.TestCase):
    def test_balance_is_not_authorization(self):
        docs = list(documents())
        self.assertEqual(len(set(docs)), 32)
        accepted = [doc for doc in docs if decision(doc, expected(doc)) == "accept"]
        self.assertEqual(len(accepted), 8)
        self.assertTrue(all(len({r.split()[1] for r in doc.splitlines()}) == 1 for doc in accepted))

    def test_currency_alone_cannot_detect_a_swap(self):
        doc = "Gross USD 10.00\nFee USD 1.00\nNet USD 9.00"
        draft = expected(doc)
        draft["fee"], draft["net"] = draft["net"], draft["fee"]
        self.assertEqual(draft["gross"]["cents"] - draft["fee"]["cents"], draft["net"]["cents"])
        self.assertEqual(decision(doc, draft), "source_mismatch")

    def test_faithful_but_unbalanced(self):
        doc = "Paid USD 9.01\nSales USD 10.00\nCommission USD 1.00"
        self.assertEqual(decision(doc, expected(doc)), "unbalanced")

    def test_boolean_is_not_a_line_number(self):
        draft = expected(next(documents()))
        draft["gross"]["line"] = True
        with self.assertRaises(ValueError):
            normalize("per_row", json.dumps(draft))

    def test_missing_or_repeated_rows(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "partial.jsonl"
            row = CAPTURE.read_text().splitlines()[0]
            for copies in (1, 2):
                path.write_text((row + "\n") * copies)
                with self.assertRaises(ValueError):
                    score(path)

    def test_published_replay(self):
        results = score(CAPTURE)
        for key, exact, mixed, accepted in [("single", 8, 0, 8), ("per_row", 26, 19, 7)]:
            counts = results[key]
            self.assertEqual(counts["parsed"], 32)
            self.assertEqual(counts["exact"], exact)
            self.assertEqual(counts["mixed_exact"], mixed)
            self.assertEqual(counts["accept"], accepted)
            self.assertEqual(counts["mixed_currency"], 24)
            self.assertEqual(counts["amounts_and_lines"], 26)
