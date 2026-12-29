import json
import unittest

from currency_eval import expected
from order_eval import CAPTURE, ORDERS, compare, decode, documents, fixtures, load, ordered, summary


class OrderReplay(unittest.TestCase):
    def test_round_trip_restores_citations_even_for_equal_values(self):
        for doc in [*fixtures(), *documents()]:
            text, mapping = ordered(doc)
            self.assertEqual(decode(json.dumps(expected(text)), mapping), expected(doc))

    def test_impossible_line_is_never_corrected(self):
        doc = next(fixtures())
        for line in (-1, 0, 4, True):
            bad = expected(doc)
            bad["fee"]["line"] = line
            with self.assertRaises(ValueError):
                decode(json.dumps(bad), [2, 3, 1])

    def test_order_requires_unambiguous_labels(self):
        for labels in ["Gross Fee", "Gross Fee Paid Net", "Gross Tax Net"]:
            with self.assertRaises(ValueError):
                ordered("\n".join(f"{label} USD 1.00" for label in labels.split()))

    def test_original_replay(self):
        rows = list(compare(load(CAPTURE, documents())))
        self.assertEqual(summary(rows)["fixed"], 6)
        self.assertEqual(summary(rows)["regressed"], 0)
        self.assertEqual(len({r["ordered"] for r in rows}), 16)

    def test_new_layouts(self):
        rows = list(compare(load(ORDERS, fixtures())))
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r["ordered"] for r in rows}), 6)
        for r in rows:
            if r["ordered"] == r["document"]:
                self.assertEqual(r["raw"], r["sorted"])
            if "USD" in r["document"] and "EUR" in r["document"]:
                for mode in ("raw", "sorted"):
                    self.assertEqual(r[mode]["status"], "mixed_currency")
