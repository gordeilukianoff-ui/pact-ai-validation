from analyze import *


def failures(m):
    r = {(x["id"], x["view"], x["key"]): x["reply"] for x in load("calls%d.jsonl" % m)}
    for d in load("documents.jsonl"):
        i = d["id"]
        if i < 200 or not jobs(MODELS[m], i):
            continue
        for v in ("text", "ocr"):
            s = [d["variants"][k][v] for k in KEYS]
            a = [r[i, v, k] for k in KEYS]
            g = decide(s, a)
            if g["Cycle"] != None and g["Cycle"] != d["amounts"][0][3]:
                yield dict(
                    model=MODELS[m],
                    id=i,
                    view=v,
                    target=d["amounts"][0][3],
                    previous=d["amounts"][1][3],
                    cycle=g["Cycle"],
                    anchored=g["Anchored"],
                    replies=a,
                )


if __name__ == "__main__":
    with open("cycle_failures.jsonl", "w") as out:
        for m in range(3):
            for x in failures(m):
                print(json.dumps(x), file=out)
