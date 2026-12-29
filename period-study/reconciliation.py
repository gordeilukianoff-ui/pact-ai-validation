from gates import amounts, anchor
import re


def reconcile(source):
    net = anchor(source)
    if net is None:
        return None
    lines = source.upper().splitlines()
    head = next(r for r in lines if "CURRENT" in r)
    j = re.findall(r"\b(?:PREVIOUS|CURRENT)\b", head).index("CURRENT")

    def get(label):
        rows = [amounts(r) for r in lines if re.match(r"^\s*" + label + r"\b", r)]
        if len(rows) == 1 and len(rows[0]) == 2:
            return rows[0][j]

    gross, fees, refunds = [
        get(s) for s in [r"GROSS\s+SALES", r"TOTAL\s+FEES", "REFUNDS"]
    ]
    if None not in [gross, fees, refunds] and gross - fees - refunds == net:
        return net


if __name__ == "__main__":
    import json, csv

    docs = list(map(json.loads, open("documents.jsonl")))
    assert reconcile(docs[726]["variants"]["00"]["ocr"]) is None
    assert all(
        reconcile(s["text"]) == int(s["target"].replace(".", ""))
        for d in docs
        for s in d["variants"].values()
    )
    with open("decisions.csv") as f:
        rows = list(csv.DictReader(f))
    result = []
    for m in sorted(set(x["model"] for x in rows)):
        for view in ["text", "ocr"]:
            group = [
                x
                for x in rows
                if x["model"] == m and x["split"] == "test" and x["view"] == view
            ]
            for gate in ["Parser", "Anchored"]:
                kept = [x for x in group if x[gate]]
                subset = [
                    x
                    for x in kept
                    if int(x[gate])
                    == reconcile(docs[int(x["id"])]["variants"]["00"][view])
                ]
                err = lambda a: sum(x[gate] != x["gold"] for x in a)
                result.append(
                    dict(
                        model=m,
                        view=view,
                        gate=gate,
                        n=len(group),
                        initial=len(kept),
                        wrong_before=err(kept),
                        accepted=len(subset),
                        wrong=err(subset),
                    )
                )
    with open("arithmetic.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=result[0])
        w.writeheader()
        w.writerows(result)
