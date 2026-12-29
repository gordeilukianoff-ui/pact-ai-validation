import unittest
from gates import answer, anchor, decide
from collect import jobs, MODELS


class Tests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(answer(" $ 1,239.40 "), 123940)
        for s in ["123", "9.1", "1,23.45", "2.03 or 4.55", "?", "-1.20", "USD 3.11"]:
            self.assertIsNone(answer(s))

    def test_cycle(self):
        t = "Item CURRENT PREVIOUS\nNet payable 10.00 12.00"
        s = [
            t,
            t.replace("CURRENT PREVIOUS", "PREVIOUS CURRENT"),
            t.replace("10.00 12.00", "12.00 10.00"),
            t.replace("CURRENT PREVIOUS", "PREVIOUS CURRENT").replace(
                "10.00 12.00", "12.00 10.00"
            ),
        ]
        a, b = "10.00", "12.00"
        self.assertEqual(decide(s, [a, b, b, a])["Anchored"], 1000)
        self.assertEqual(decide(s, [b, a, a, b])["Cycle"], 1200)
        self.assertIsNone(decide(s, [b, a, a, b])["Anchored"])
        for r in [[a, a, b, b], [a, b, a, b], [a, b, b, "?"], [a, b, b, "9.99"]]:
            self.assertIsNone(decide(s, r)["Cycle"])
        self.assertIsNone(anchor(t + "\nNet payable 11.11 12.12"))
        self.assertIsNone(anchor(t.replace("CURRENT", "CURREN7")))

    def test_size(self):
        self.assertEqual(
            [sum(len(jobs(m, i)) for i in range(1000)) for m in MODELS],
            [8000, 8000, 4000],
        )


if __name__ == "__main__":
    unittest.main()
