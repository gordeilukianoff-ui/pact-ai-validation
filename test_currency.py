"""Replay the same captured reply against four versions of the source."""

import json
import unittest
from itertools import product
from pathlib import Path

from validation import Review, Settlement, read_reply, verify


class CurrencyTest(unittest.TestCase):
    def test_first_currency_projection(self):
        source = "Gross USD 10.00\nFee USD 1.00\nNet EUR 9.00"
        replies = []
        for mode in ("json", "schema"):
            path = Path(__file__).with_name(f"{mode}_mode.jsonl")
            records = map(json.loads, path.read_text(encoding="utf-8").splitlines())
            [raw] = [row["reply"] for row in records if row["document"] == source]
            replies.append(raw)

        self.assertEqual(json.loads(replies[0]), json.loads(replies[1]))
        expected = read_reply(replies[0])
        self.assertIsInstance(expected, Settlement)
        self.assertEqual(expected.currency, "USD")

        # Hold the response fixed. Only USD/EUR was sent to the model here.
        for fee, net in product(("USD", "EUR"), repeat=2):
            with self.subTest(fee=fee, net=net):
                doc = f"Gross USD 10.00\nFee {fee} 1.00\nNet {net} 9.00"
                verdict = expected if fee == net == "USD" else Review("mixed_currency")
                for raw in replies:
                    self.assertEqual(verify(doc, raw), verdict)


if __name__ == "__main__":
    unittest.main()
