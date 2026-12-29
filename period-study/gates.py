"""Gates never receive a reference label. All values are integer cents."""

import re

NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)\.[0-9]{2}"


def cents(s):
    return int(s.replace(",", "").replace(".", ""))


def answer(s):
    m = re.fullmatch(r"\s*\$?\s*(" + NUMBER + r")\s*", s)
    return cents(m[1]) if m else None


def amounts(s):
    return [
        cents(x) for x in re.findall(r"(?<![\d.,+-])(" + NUMBER + r")(?![\d.,])", s)
    ]


def anchor(s):
    rows = s.upper().splitlines()
    heads = [
        re.findall(r"\b(?:PREVIOUS|CURRENT)\b", r)
        for r in rows
        if "CURRENT" in r or "PREVIOUS" in r
    ]
    net = [amounts(r) for r in rows if re.match(r"^\s*NET\s+PAYABLE\b", r)]
    if (
        len(heads) == 1
        and sorted(heads[0]) == ["CURRENT", "PREVIOUS"]
        and len(net) == 1
        and len(net[0]) == 2
    ):
        return net[0][heads[0].index("CURRENT")]


def decide(sources, replies):
    a, b, c, d = [answer(s) for s in replies]
    aa, bb, cc, dd = [
        x is not None and x in amounts(s) for x, s in zip((a, b, c, d), sources)
    ]
    p = anchor(sources[0])
    pair = aa and bb and a != b
    cycle = pair and cc and dd and a == d and b == c
    return {
        "Single": a,
        "Present": a if aa else None,
        "Pair": a if pair else None,
        "Cycle": a if cycle else None,
        "Anchored": a if cycle and a == p else None,
        "Parser": p,
        "Agreement": a if a == p else None,
    }


def short_circuit(sources, replies, anchored=False):
    """Replay a fixed I,H,V,HV order and return prediction, requests consumed."""
    p = anchor(sources[0]) if anchored else None
    if anchored and p is None:
        return None, 0
    parsed = []
    for i, (s, r) in enumerate(zip(sources, replies)):
        x = answer(r)
        if x is None or x not in amounts(s):
            return None, i + 1
        if i == 0 and anchored and x != p:
            return None, 1
        if i == 1 and x == parsed[0]:
            return None, 2
        if i == 2 and x != parsed[1]:
            return None, 3
        if i == 3 and x != parsed[0]:
            return None, 4
        parsed.append(x)
    assert len(parsed) == 4
    return parsed[0], 4
