import unittest

from flip import flip
from score import FILES, anchored, balances, parse, present, read, records, report


class Checks(unittest.TestCase):
    def test_previous_is_dangerous(self):
        for d in records("inputs.jsonl"):
            self.assertTrue(balances(d["previous"]))
            self.assertTrue(present(d["previous"], d["text"]))
            self.assertNotEqual(d["gold"], d["previous"])
            self.assertEqual(anchored(d["text"]), d["gold"])

    def test_incomplete(self):
        self.assertFalse(balances(parse('{"gross":"0.00"}')))
        self.assertFalse(anchored("CURRENT PERIOD\nNet payable 10.00"))
        self.assertFalse(
            parse('{"gross":true,"fees":null,"refunds":"?","net":"1,003.50"}')
        )

    def test_duplicate_key(self):
        raw = (
            '{"gross":"4.00","fees":"1.00","refunds":"0.00","net":"3.00","net":"4.00"}'
        )
        self.assertFalse(parse(raw))

    def test_exact_tokens(self):
        d = {"gross": "10.00", "fees": "0.00", "refunds": "0.00", "net": "10.00"}
        self.assertTrue(present(d, "10.00 0.00 0.00 10.00"))
        self.assertFalse(present(d, "10.00 0.00 0.00 110.00"))
        self.assertFalse(present(d, "10.00 0.00 10.00"))

    def test_pair_counts(self):
        # Count inputs explicitly so a truncated capture cannot improve the score.
        docs = records("inputs.jsonl")
        results = report()
        for name in FILES:
            pairs = flip(name, docs, read(name, docs))
            self.assertEqual(pairs["pairs"], 16)
            self.assertEqual(
                sum(
                    results[name]["print_to_hard"][k]
                    for k in ("both", "lost", "gained", "neither")
                ),
                48,
            )
            for v in results[name]["scores"].values():
                self.assertLessEqual(v["anchored"], v["balanced"])
                self.assertLessEqual(v["anywhere"], v["balanced"])
                self.assertLessEqual(v["balanced_wrong"], v["balanced"])

    def test_heading_swap(self):
        docs = records("inputs.jsonl")
        for n, total in zip(FILES, [0, 0, 16]):
            a = read(n, docs)
            self.assertEqual(flip(n, docs, a)["both_exact"], total)
            for row in records(n + ".jsonl") + records(n + "_flip.jsonl"):
                self.assertEqual(row["stop"], "stop")

    def test_currency_punctuation(self):
        from audit import punctuation

        self.assertEqual(punctuation("438,81 1,000.00"), "438.81 1,000.00")
        self.assertEqual(punctuation("22.26."), "22.26.")

    def test_c11(self):
        docs = records("inputs.jsonl")
        c = next(d for d in docs if d["id"] == "C11")
        self.assertEqual(read("llama", docs)["C11", "text"], c["previous"])
        self.assertEqual(parse(records("llama_flip.jsonl")[10]["reply"]), c["previous"])

    def test_control(self):
        from audit import controls

        self.assertEqual(
            controls(records("inputs.jsonl")),
            {"size": 48, "balance": 48, "tokens": 48, "labels": 0},
        )

    def test_independent_totals(self):
        # Compare exact string dictionaries without going through the scorer.
        import json

        docs = {d["id"]: d for d in records("inputs.jsonl")}
        for n, expected in zip(
            FILES, [[15, 18, 16, 1], [21, 11, 8, 1], [48, 48, 40, 4]]
        ):
            rows = records(n + ".jsonl")
            exact = [
                sum(
                    json.loads(r["reply"]) == docs[r["id"]]["gold"]
                    for r in rows
                    if r["view"] == v
                )
                for v in ("text", "print", "fax", "hard")
            ]
            self.assertEqual(exact, expected)
