import hashlib, zipfile, json, csv, collections
from pathlib import Path
from collect import MODELS

meta = json.load(open("run.json"))
assert meta["plan"] == hashlib.sha256(Path("protocol.md").read_bytes()).hexdigest()
docs = list(map(json.loads, open("documents.jsonl")))
assert len(docs) == 1000
for m, model in enumerate(MODELS):
    rows = list(map(json.loads, open(f"calls{m}.jsonl")))
    print(model, len(rows), collections.Counter(x["stop"] for x in rows))
    assert len(rows) == len(set(x["utc"] for x in rows)) == [8000, 8000, 4000][m]
    assert len(set(x["prompt_hash"] for x in rows)) == len(rows)
    assert all(x["ns"] > 0 for x in rows)
xs = list(csv.DictReader(open("decisions.csv")))
for r in csv.DictReader(open("metrics.csv")):
    if r["group"] != "all":
        continue
    rows = [
        x
        for x in xs
        if x["model"] == r["model"] and x["view"] == r["view"] and x["split"] == "test"
    ]
    g = r["gate"]
    assert sum(bool(x[g]) for x in rows) == int(r["accepted"])
    assert sum(x[g] != "" and x[g] != x["gold"] for x in rows) == int(r["wrong"])
    assert int(r["wrong"]) + int(r["correct"]) + int(r["rejected"]) == len(rows)
for s in open("SHA256SUMS"):
    sha, f = s.strip().split("  ")
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == sha
print("All checks passed")
