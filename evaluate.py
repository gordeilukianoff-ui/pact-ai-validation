"""Replay controlled mutations and captured model replies without inference."""

import json
from collections import Counter
from itertools import permutations, product
from pathlib import Path

from validation import FIELDS, Review, Settlement, read_reply, read_source, verify


def amounts_only(document, reply):
    """Keep the source checks and arithmetic, ignore field names and citations."""
    source, draft = read_source(document), read_reply(reply)
    if isinstance(source, Review) or isinstance(draft, Review):
        return False

    def amounts(record):
        return sorted(getattr(record, key).cents for key in FIELDS)

    return (
        draft.currency == source.currency
        and draft.gross.cents - draft.fee.cents == draft.net.cents
        and amounts(draft) == amounts(source)
    )


def cases():
    # Construct witnesses from the fixture, independently of the parser.
    aliases = [("Gross", "Fee", "Net"), ("Sales", "Commission", "Paid")]
    inputs = [(10, 1), (110, 5), (10000, 125), (134567, 1234), (99999999999, 1)]
    for labels, order, currency, (gross, fee) in product(
        aliases, permutations(range(3)), ("USD", "EUR"), inputs
    ):
        cents = gross, fee, gross - fee
        lines, fields = [], {}
        for line, index in enumerate(order, 1):
            units, fraction = divmod(cents[index], 100)
            lines.append(f"{labels[index]} {currency} {units:,}.{fraction:02}")
            fields[FIELDS[index]] = {"line": line, "cents": cents[index]}
        text = "\n".join(lines)

        draft = {"currency": currency, **fields}
        good = json.dumps(draft)
        yield "original", True, text, good
        yield (
            "swapped fields",
            False,
            text,
            json.dumps({**draft, "net": fields["fee"], "fee": fields["net"]}),
        )
        yield (
            "wrong citation",
            False,
            text,
            json.dumps(
                {**draft, "net": {**fields["net"], "line": fields["fee"]["line"]}}
            ),
        )
        yield (
            "one cent high",
            False,
            text,
            json.dumps({**draft, "net": {**fields["net"], "cents": gross - fee + 1}}),
        )
        other = "EUR" if currency == "USD" else "USD"
        yield "wrong currency", False, text, json.dumps({**draft, "currency": other})
        yield "mixed source", False, text.replace(currency, other, 1), good
        yield "duplicate label", False, text.replace(labels[1], labels[2]), good


def replay(path):
    counts = Counter()
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        result = verify(row["document"], row["reply"])
        counts[result.reason if isinstance(result, Review) else "matched"] += 1
    return counts


def report():
    total, baseline, checked = Counter(), Counter(), Counter()
    for category, _, doc, draft in cases():
        total[category] += 1
        baseline[category] += amounts_only(doc, draft)
        checked[category] += isinstance(verify(doc, draft), Settlement)
    print(f"{'accepted':20} {'cases':>7} {'amounts':>8} {'verified':>9}")
    for name in total:
        print(f"{name:20} {total[name]:7} {baseline[name]:8} {checked[name]:9}")


if __name__ == "__main__":
    import sys

    report()
    paths = list(map(Path, sys.argv[1:])) or [
        Path(__file__).with_name(f"{mode}_mode.jsonl") for mode in ("json", "schema")
    ]
    for path in paths:
        print(path.name, dict(replay(path)))
