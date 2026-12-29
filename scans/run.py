"""Capture local Ollama replies. Run from scans/. Resume only complete JSONL rows."""

import json
from argparse import ArgumentParser
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

FIELDS = ("gross", "fees", "refunds", "net")
VIEWS = ("text", "print", "fax", "hard")
MODELS = ("llama3.2:1b", "gemma3:1b", "qwen3.5:4b")
SCHEMA = {
    "type": "object",
    "properties": {k: {"type": "string"} for k in FIELDS},
    "required": list(FIELDS),
    "additionalProperties": False,
}
TASK = """Copy only the CURRENT period from the settlement below. Ignore PREVIOUS.
gross = Gross sales, fees = Total fees (not individual fees), refunds = Refunds,
net = Net payable. Return the four printed decimal amounts as strings, without
currency symbols. If unreadable use "?". Do not compute or correct amounts.

"""


def capture(model, path, flip=False):
    client = build_opener(ProxyHandler({}))
    done = set()
    if path.exists():
        for row in map(json.loads, path.read_text().splitlines()):
            if row["model"] != model:
                raise ValueError("different model in capture")
            done.add((row["id"], row["view"]))
    with path.open("a", encoding="utf-8") as output:
        for doc in map(json.loads, Path("inputs.jsonl").read_text().splitlines()):
            if flip:
                if not doc["id"].startswith("C"):
                    continue
                # Swap only column headings; keep every amount in the same position.
                doc["flip"] = doc["text"].replace(
                    "PREVIOUS    CURRENT", "CURRENT     PREVIOUS"
                )
            for view in ("flip",) if flip else VIEWS:
                if (doc["id"], view) in done:
                    continue
                payload = {
                    "model": model,
                    "prompt": TASK + doc[view],
                    "format": SCHEMA,
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0,
                        "seed": 17,
                        "num_predict": 128,
                        "num_ctx": 2048,
                    },
                }
                req = Request(
                    "http://127.0.0.1:11434/api/generate",
                    json.dumps(payload).encode(),
                    {"Content-Type": "application/json"},
                )
                with client.open(req, timeout=120) as response:
                    obj = json.load(response)
                print(
                    json.dumps(
                        {
                            "model": model,
                            "id": doc["id"],
                            "view": view,
                            "reply": obj["response"],
                            "stop": obj.get("done_reason"),
                        }
                    ),
                    file=output,
                    flush=True,
                )


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("model", choices=MODELS)
    p.add_argument("output", type=Path)
    p.add_argument("--flip", action="store_true")
    args = p.parse_args()
    capture(args.model, args.output, args.flip)
