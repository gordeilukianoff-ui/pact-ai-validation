import json, time, hashlib, random
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone

MODELS = ["llama3.2:1b", "gemma3:1b", "qwen3.5:4b"]
TASK = "Copy the CURRENT period's Net payable amount. Ignore PREVIOUS. Return just the printed decimal with two places, or ? if illegible. Do not calculate.\n"
OPTIONS = dict(temperature=0, seed=17, num_ctx=1024, num_predict=16)
client = build_opener(ProxyHandler({}))


def api(route, data=None):
    req = Request(
        "http://127.0.0.1:11434/api/" + route,
        None if data is None else json.dumps(data).encode(),
        {"Content-Type": "application/json"},
    )
    with client.open(req, timeout=120) as f:
        return json.load(f)


def jobs(model, i):
    j = [(v, t) for v in ["text", "ocr"] for t in ["00", "10", "01", "11"]]
    random.Random(1729 + i).shuffle(j)
    return (
        j
        if model != MODELS[2] or (i % 20 < 10 if i < 200 else (i - 200) % 40 < 20)
        else []
    )


def run():
    tags = {x["name"]: x["digest"] for x in api("tags")["models"]}
    meta = dict(
        models={m: tags[m] for m in MODELS},
        version=api("version"),
        prompt=TASK,
        options=OPTIONS,
        plan=hashlib.sha256(Path("protocol.md").read_bytes()).hexdigest(),
    )
    p = Path("run.json")
    if p.exists():
        assert json.loads(p.read_text()) == meta
    else:
        p.write_text(json.dumps(meta, indent=2))
    for ix, model in enumerate(MODELS):
        dest = Path(f"calls{ix}.jsonl")
        done = set()
        if dest.exists():
            for line in dest.read_text().splitlines():
                x = json.loads(line)
                assert x["model"] == model
                done.add((x["id"], x["view"], x["key"]))
        with dest.open("a") as out, open("documents.jsonl") as src:
            for i in range(1000):
                pos = src.tell()
                s = src.readline()
                while not s.endswith("\n"):
                    time.sleep(2)
                    src.seek(pos)
                    s = src.readline()
                doc = json.loads(s)
                assert doc["id"] == i
                for view, key in jobs(model, i):
                    if (i, view, key) in done:
                        continue
                    prompt = TASK + doc["variants"][key][view]
                    for trial in range(10):
                        try:
                            a = api(
                                "generate",
                                dict(
                                    model=model,
                                    prompt=prompt,
                                    stream=False,
                                    think=False,
                                    options=OPTIONS,
                                ),
                            )
                            assert a["done"] and a["model"] == model and "response" in a
                            break
                        except Exception as e:
                            print(type(e).__name__, i, flush=True)
                            if trial == 9:
                                raise
                            time.sleep(min(60, 2**trial))
                    print(
                        json.dumps(
                            dict(
                                id=i,
                                view=view,
                                key=key,
                                model=model,
                                reply=a["response"],
                                stop=a.get("done_reason"),
                                tokens=a.get("eval_count"),
                                ns=a["total_duration"],
                                utc=a["created_at"],
                                prompt_hash=hashlib.sha256(prompt.encode()).hexdigest(),
                            )
                        ),
                        file=out,
                        flush=True,
                    )
                if i % 50 == 49:
                    print(datetime.now(timezone.utc), model, i + 1, flush=True)


if __name__ == "__main__":
    run()
