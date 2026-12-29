"""Offline analysis. No model or OCR dependencies. Run from scans/."""

import json
import re
from collections import Counter
from pathlib import Path
from random import Random

from run import FIELDS, MODELS, VIEWS

FILES = ("llama", "gemma", "qwen")
AMOUNT = r"(?:0|[1-9][0-9]{0,6})\.[0-9]{2}"
LABELS = dict(zip(FIELDS, ("Gross sales", "Total fees", "Refunds", "Net payable")))


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def parse(raw):
    try:
        obj = json.loads(raw, object_pairs_hook=unique)
    except ValueError:
        return {}
    if not isinstance(obj, dict) or set(obj) != set(FIELDS):
        return {}
    return {
        k: v.strip()
        for k, v in obj.items()
        if isinstance(v, str) and re.fullmatch(AMOUNT, v.strip())
    }


def balances(d):
    if set(d) != set(FIELDS):
        return False
    g, f, r, n = (int(d[k].replace(".", "")) for k in FIELDS)
    return g - f - r == n


def present(d, text):
    tokens = re.findall(r"(?<![\w.])" + AMOUNT + r"(?![\w.])", text)
    return set(d) == set(FIELDS) and not (Counter(d.values()) - Counter(tokens))


def anchored(text):
    """A deliberately narrow baseline. Reads only the given input, never the key."""
    rows = [" ".join(s.split()) for s in text.splitlines() if s.strip()]
    if rows.count("PREVIOUS CURRENT") == 1:
        if "CURRENT PERIOD" in rows or "PREVIOUS PERIOD" in rows:
            return {}
        body = rows[rows.index("PREVIOUS CURRENT") + 1 :]
        pattern = f" {AMOUNT} ({AMOUNT})"
    elif rows.count("CURRENT PERIOD") == rows.count("PREVIOUS PERIOD") == 1:
        body = rows[rows.index("CURRENT PERIOD") + 1 :]
        if "PREVIOUS PERIOD" in body:
            body = body[: body.index("PREVIOUS PERIOD")]
        pattern = f" ({AMOUNT})"
    else:
        return {}
    result = {}
    for k, label in LABELS.items():
        hits = [m[1] for line in body if (m := re.fullmatch(label + pattern, line))]
        if len(hits) != 1:
            return {}
        result[k] = hits[0]
    return result if balances(result) else {}


def records(file):
    return list(map(json.loads, Path(file).read_text(encoding="utf-8").splitlines()))


def read(name, inputs):
    expected = {(d["id"], v) for d in inputs for v in VIEWS}
    found = {}
    for r in records(name + ".jsonl"):
        key = r["id"], r["view"]
        if key not in expected or r["model"] != MODELS[FILES.index(name)]:
            raise ValueError("wrong model, duplicate or unknown input")
        expected.remove(key)
        found[key] = parse(r["reply"])
    if expected:
        raise ValueError(f"{len(expected)} missing replies for {name}")
    return found


def metrics(doc, view, d):
    text, gold = doc[view], doc["gold"]
    return {
        "exact": d == gold,
        "previous": d == doc["previous"],
        "fields": sum(d.get(k) == gold[k] for k in FIELDS),
        "complete": len(d) == 4,
        "balanced": balances(d),
        "anywhere": balances(d) and present(d, text),
        "anchored": balances(d) and d == anchored(text),
    }


def summarize(inputs, answers):
    out = {}
    for view in VIEWS:
        rows = [metrics(doc, view, answers[doc["id"], view]) for doc in inputs]
        counts = Counter()
        for doc, row in zip(inputs, rows):
            counts.update(row)
            counts["exact_" + doc["id"][0]] += row["exact"]
            counts["prev_" + doc["id"][0]] += row["previous"]
            for gate in ("balanced", "anywhere", "anchored"):
                counts[gate + "_wrong"] += row[gate] and not row["exact"]
        out[view] = dict(counts)
    return out


def paired(inputs, answers, before, after):
    """Resample underlying ledgers; keep all three templates together."""
    changes = Counter(both=0, lost=0, gained=0, neither=0)
    delta = Counter()
    for doc in inputs:
        a, b = [answers[doc["id"], v] == doc["gold"] for v in (before, after)]
        changes[
            "both" if a and b else "lost" if a else "gained" if b else "neither"
        ] += 1
        delta[doc["id"][1:]] += int(b) - int(a)
    rng = Random(17)
    values = list(delta.values())
    boot = sorted(
        100 * sum(rng.choices(values, k=len(values))) / len(inputs)
        for _ in range(10000)
    )
    return dict(
        changes,
        pp=round(100 * sum(values) / len(inputs), 1),
        range95=[round(boot[249], 1), round(boot[9749], 1)],
    )


def report():
    inputs = records("inputs.jsonl")
    if {d["id"] for d in inputs} != {
        f"{x}{k:02}" for x in "ABC" for k in range(1, 17)
    } or len(inputs) != 48:
        raise ValueError("fixture set changed")
    results = {}
    for name in FILES:
        answers = read(name, inputs)
        results[name] = {
            "scores": summarize(inputs, answers),
            "print_to_hard": paired(inputs, answers, "print", "hard"),
            "print_to_fax": paired(inputs, answers, "print", "fax"),
        }
    for view in VIEWS:
        results[view] = {
            "gold_visible": sum(present(d["gold"], d[view]) for d in inputs),
            "parser_exact": sum(anchored(d[view]) == d["gold"] for d in inputs),
            "parser_wrong": sum(
                bool(v := anchored(d[view])) and v != d["gold"] for d in inputs
            ),
        }
    return results


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
