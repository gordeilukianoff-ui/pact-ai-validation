"""Offline scoring for the fixed three-row currency experiment."""

import json
from collections import Counter
from pathlib import Path

from currency_run import CONTRACTS, documents
from validation import FIELDS, LABELS, Review, read_reply, unique_keys

CAPTURE = Path(__file__).with_name("currency_pairs.jsonl")


def expected(doc):
    """Read only the clean, synthetic fixture grammar. Never repair the source."""
    result = {}
    for n, row in enumerate(doc.splitlines(), 1):
        label, code, amount = row.split()
        result[LABELS[label]] = dict(currency=code, cents=int(amount.replace(".", "")), line=n)
    return result


def normalize(contract, raw):
    if contract == "single":
        record = read_reply(raw)
        if isinstance(record, Review):
            raise ValueError(record.reason)
        return {key: dict(currency=record.currency, **vars(getattr(record, key))) for key in FIELDS}
    if contract != "per_row":
        raise ValueError(contract)
    obj = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(obj, dict) or set(obj) != set(FIELDS):
        raise ValueError("fields")
    for pair in obj.values():
        if (not isinstance(pair, dict) or set(pair) != {"currency", "cents", "line"}
                or not isinstance(pair["currency"], str)
                or type(pair["cents"]) is not int or type(pair["line"]) is not int):
            raise ValueError("shape")
    return obj


def decision(doc, draft):
    """Policy for this fixture: reconcile only a single currency and matching evidence."""
    source = expected(doc)
    if len({item["currency"] for item in source.values()}) != 1:
        return "mixed_currency"
    if draft != source:
        return "source_mismatch"
    if source["gross"]["cents"] - source["fee"]["cents"] != source["net"]["cents"]:
        return "unbalanced"
    return "accept"


def score(path):
    remaining = {(d, c) for d in documents() for c in CONTRACTS}
    scores = {c: Counter() for c in CONTRACTS}
    for raw in path.read_text(encoding="utf-8").splitlines():
        item = json.loads(raw)
        doc, contract = item["document"], item["contract"]
        if (doc, contract) not in remaining:
            raise ValueError("unexpected or duplicate capture")
        remaining.remove((doc, contract))
        source = expected(doc)
        mixed = len({p["currency"] for p in source.values()}) > 1
        counts = scores[contract]
        counts["documents"] += 1
        try:
            draft = normalize(contract, item["reply"])
        except ValueError:
            counts["invalid"] += 1
            continue
        counts["parsed"] += 1
        counts["exact"] += draft == source
        layout = "/".join(line.split()[0] for line in doc.splitlines())
        counts[layout] += draft == source
        if mixed:
            counts["mixed_exact"] += draft == source
        counts["correct_codes"] += sum(draft[k]["currency"] == source[k]["currency"] for k in FIELDS)
        counts["amounts_and_lines"] += all(
            draft[k][f] == source[k][f] for k in FIELDS for f in ("cents", "line")
        )
        counts[decision(doc, draft)] += 1
    if remaining:
        raise ValueError(f"missing {len(remaining)} captures")
    return scores


if __name__ == "__main__":
    import sys
    for contract, counts in score(Path(sys.argv[1]) if len(sys.argv) > 1 else CAPTURE).items():
        print(contract, dict(counts))
