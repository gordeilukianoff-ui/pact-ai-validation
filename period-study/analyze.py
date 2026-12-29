"""Recompute all tables from complete captured replies. Does not invoke any model."""

import json, hashlib, csv, itertools
from pathlib import Path
import numpy as np
from collect import MODELS, jobs, TASK
from gates import short_circuit, decide, cents, answer, amounts

KEYS = ["00", "10", "01", "11"]


def load(p):
    with open(p) as f:
        for s in f:
            yield json.loads(s)


def audit():
    docs = list(load("documents.jsonl"))
    assert len(docs) == 1000
    assert [d["id"] for d in docs] == list(range(1000))
    for d in docs:
        for a in d["amounts"]:
            assert a[0] - a[1] - a[2] == a[3] and a[4] + a[5] == a[1]
        for k in KEYS:
            part = d["variants"][k]
            assert cents(part["target"]) == d["amounts"][int(k[0]) ^ int(k[1])][3]
            s = part["text"]
            j = s.splitlines()[1].replace("|", " ").split()[1:].index("CURRENT")
            assert amounts(
                next(r for r in s.splitlines() if r.startswith("Net payable"))
            )[j] == cents(part["target"])
    results = []
    calls = 0
    for n, m in enumerate(MODELS):
        rows = {}
        for r in load(f"calls{n}.jsonl"):
            i, v, k = r["id"], r["view"], r["key"]
            assert r["model"] == m and (i, v, k) not in rows and (v, k) in jobs(m, i)
            assert (
                r["prompt_hash"]
                == hashlib.sha256(
                    (TASK + docs[i]["variants"][k][v]).encode()
                ).hexdigest()
            )
            rows[i, v, k] = r["reply"]
            calls += 1
        for i, d in enumerate(docs):
            if not jobs(m, i):
                continue
            for view in ("text", "ocr"):
                ss = [d["variants"][k][view] for k in KEYS]
                rr = [rows[i, view, k] for k in KEYS]
                gates = decide(ss, rr)
                gold, prev = [a[3] for a in d["amounts"]]
                assert gold != prev and (view != "text" or gates["Parser"] == gold)
                c, q = short_circuit(ss, rr)
                a, qa = short_circuit(ss, rr, True)
                assert c == gates["Cycle"] and a == gates["Anchored"]
                results.append(
                    dict(
                        id=i,
                        cycle_calls=q,
                        anchored_calls=qa,
                        split="dev" if i < 200 else "test",
                        model=m,
                        view=view,
                        layout=d["layout"],
                        hard=d["hard"],
                        base=d["base"],
                        gold=gold,
                        visible=gold in amounts(ss[0]),
                        prior=prev,
                        **gates,
                    )
                )
    assert calls == 20000 and len(results) == 5000
    return results


def write(name, rows):
    with open(name, "w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def frac(n, d):
    return round(100 * n / d, 3) if d else None


def calc(rows):
    ans = []
    rng = np.random.default_rng(1729)
    for m, v in itertools.product(MODELS, ["text", "ocr"]):
        r = [
            x
            for x in rows
            if x["model"] == m and x["view"] == v and x["split"] == "test"
        ]
        for label, sub in [
            ("all", r),
            ("common", [x for x in r if x["id"] % 40 < 20]),
            ("unseen", [x for x in r if x["layout"] == 4]),
            ("visible", [x for x in r if x["visible"]]),
            ("lost", [x for x in r if not x["visible"]]),
            ("known", [x for x in r if x["layout"] != 4]),
            ("mild", [x for x in r if not x["hard"]]),
            ("severe", [x for x in r if x["hard"]]),
            ("left", [x for x in r if not x["base"]]),
            ("right", [x for x in r if x["base"]]),
        ]:
            n = len(sub)
            if not n:
                continue

            def err(key):
                return np.array(
                    [int(x[key] != None and x[key] != x["gold"]) for x in sub]
                )

            ref = err("Present")
            den = sum(x["Present"] != None for x in sub)
            boot = rng.integers(n, size=(5000, n)) if label == "all" else None
            for k in [
                "Single",
                "Present",
                "Pair",
                "Cycle",
                "Anchored",
                "Parser",
                "Agreement",
            ]:
                a = sum(x[k] != None for x in sub)
                b = int(err(k).sum())
                diff = err(k) - ref
                ci = (
                    np.percentile(100 * diff[boot].mean(axis=1), [2.5, 97.5])
                    if label == "all"
                    else [None, None]
                )
                ans.append(
                    dict(
                        model=m,
                        view=v,
                        group=label,
                        gate=k,
                        cycle_calls=sum(x["cycle_calls"] for x in sub) / n,
                        anchored_calls=sum(x["anchored_calls"] for x in sub) / n,
                        n=n,
                        accepted=a,
                        wrong=b,
                        prior_errors=sum(x[k] == x["prior"] for x in sub),
                        correct=a - b,
                        rejected=n - a,
                        coverage=frac(a, n),
                        wrong100=frac(b, n),
                        risk=frac(b, a),
                        correct100=frac(a - b, n),
                        delta=frac(b - int(ref.sum()), n),
                        lo=ci[0],
                        hi=ci[1],
                        thinned_wrong100=(
                            frac(int(ref.sum()) * a, n * den) if a <= den else None
                        ),
                    )
                )
    return ans


if __name__ == "__main__":
    data = audit()
    write("decisions.csv", data)
    metrics = calc(data)
    write("metrics.csv", metrics)
    Path("metrics.json").write_text(json.dumps(metrics, indent=1))
    print("Validated 20,000 calls. Test only in metrics.csv.")
