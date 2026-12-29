"""Compare acceptance rules using the original 576 replies and a separate control."""

import json
import re
from collections import Counter

from score import FILES, VIEWS, anchored, balances, present, read, records


def punctuation(text):
    # Exploratory only: assumes no thousands separators. Not a locale parser.
    return re.sub(r"(?<![\w.,])([0-9]+),([0-9]{2})(?![\w.,])", r"\1.\2", text)


def audit(docs, answers):
    stats = {
        k: Counter(right=0, wrong=0)
        for k in ("balance", "tokens", "decimal_comma", "labels")
    }
    for d in docs:
        for v in VIEWS:
            reply = answers[d["id"], v]
            if not balances(reply):
                continue
            text = d[v]
            outcome = "right" if reply == d["gold"] else "wrong"
            stats["balance"][outcome] += 1
            stats["tokens"][outcome] += present(reply, text)
            stats["decimal_comma"][outcome] += present(reply, punctuation(text))
            stats["labels"][outcome] += anchored(text) == reply
    return stats


def controls(docs):
    old = [d["previous"] for d in docs]
    return {
        "size": len(old),
        "balance": sum(map(balances, old)),
        "tokens": sum(present(v, d["text"]) for v, d in zip(old, docs)),
        "labels": sum(anchored(d["text"]) == v for v, d in zip(old, docs)),
    }


if __name__ == "__main__":
    docs = records("inputs.jsonl")
    print(json.dumps({n: audit(docs, read(n, docs)) for n in FILES}, indent=2))
    print(controls(docs))
