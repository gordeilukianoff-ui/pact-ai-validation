"""Paired header intervention. Each model sees 16 two-column tables twice."""

import json
from collections import Counter

from run import MODELS
from score import FILES, balances, parse, present, read, records


def flip(name, docs, answers):
    remaining = {doc["id"]: doc for doc in docs if doc["id"].startswith("C")}
    counts = Counter()
    for row in records(name + "_flip.jsonl"):
        if row["model"] != MODELS[FILES.index(name)] or row["view"] != "flip":
            raise ValueError("unexpected capture")
        doc = remaining.pop(row["id"])
        before = answers[doc["id"], "text"]
        after = parse(row["reply"])
        a = before == doc["gold"]
        b = after == doc["previous"]
        counts["pairs"] += 1
        counts["current_right"] += a
        counts["current_left"] += b
        counts["both_exact"] += a and b
        counts["same_complete"] += before == after and len(before) == 4
        counts["same_left"] += before == after == doc["previous"]
        counts["same_right"] += before == after == doc["gold"]
        counts["wrong_balanced"] += (
            not b and balances(after) and present(after, doc["text"])
        )
    if remaining:
        raise ValueError("missing flipped reply")
    return dict(counts)


if __name__ == "__main__":
    docs = records("inputs.jsonl")
    print(json.dumps({k: flip(k, docs, read(k, docs)) for k in FILES}, indent=2))
