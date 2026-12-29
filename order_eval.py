"""Compare raw and sorted-row replay on fixed synthetic inputs, without inference."""

import json
from collections import Counter
from pathlib import Path

from currency_eval import CAPTURE, decision, expected, normalize
from currency_run import documents
from order_run import fixtures
from validation import FIELDS, LABELS

ORDERS = Path(__file__).with_name("order_pairs.jsonl")


def ordered(doc):
    """Keep the source position of each row, including rows with equal amounts."""
    rows = doc.splitlines()
    positions = {}
    for line, row in enumerate(rows, 1):
        field = LABELS.get(row.split(" ", 1)[0])
        if field is None or field in positions:
            raise ValueError("unknown or duplicate label")
        positions[field] = line
    if set(positions) != set(FIELDS):
        raise ValueError("missing label")
    mapping = [positions[key] for key in FIELDS]
    return "\n".join(rows[i - 1] for i in mapping), mapping


def decode(raw, mapping):
    draft = normalize("per_row", raw)
    for item in draft.values():
        line = item["line"]
        if not 1 <= line <= len(mapping):
            raise ValueError("line outside document")
        item["line"] = mapping[line - 1]
    return draft


def load(path, inputs):
    captures = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("contract", "per_row") != "per_row":
            continue
        doc = row["document"]
        if doc in captures:
            raise ValueError("duplicate capture")
        captures[doc] = row["reply"]
    if set(captures) != set(inputs):
        raise ValueError("incomplete or unexpected capture set")
    return captures


def compare(captures):
    for doc, raw in captures.items():
        sorted_doc, mapping = ordered(doc)
        source = expected(doc)
        row = {"document": doc, "ordered": sorted_doc, "mapping": mapping}
        for mode, reply, refs in [("raw", raw, [1, 2, 3]),
                                  ("sorted", captures[sorted_doc], mapping)]:
            amounts = False
            try:
                values = normalize("per_row", reply)
                amounts = all(values[k]["cents"] == source[k]["cents"] for k in FIELDS)
                draft = decode(reply, refs)
            except ValueError:
                draft = None
            row[mode] = dict(exact=draft == source, status=decision(doc, draft),
                             amounts=amounts)
        yield row


def summary(rows):
    counts = Counter()
    for row in rows:
        counts["total"] += 1
        for mode in ("raw", "sorted"):
            item = row[mode]
            counts[mode + "_exact"] += item["exact"]
            counts[mode + "_amounts"] += item["amounts"]
            counts[mode + "_accepted"] += item["status"] == "accept"
        a, b = row["raw"]["exact"], row["sorted"]["exact"]
        counts["fixed"] += b and not a
        counts["regressed"] += a and not b
    return dict(counts)


if __name__ == "__main__":
    import sys
    first = load(CAPTURE, documents())
    print("original", summary(compare(first)))
    second = load(Path(sys.argv[1]) if len(sys.argv) > 1 else ORDERS, fixtures())
    rows = list(compare(second))
    print("new", summary(rows))
    for doc in sorted({r["ordered"] for r in rows}):
        print(doc.replace("\n", " | "), summary(r for r in rows if r["ordered"] == doc))
