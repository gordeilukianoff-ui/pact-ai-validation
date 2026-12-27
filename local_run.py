"""Run a small, optional extraction experiment on local Ollama."""

import json
from pathlib import Path
from time import perf_counter
from urllib.request import ProxyHandler, Request, build_opener

MODEL = "qwen3.5:4b"
DOCUMENTS = [
    "Gross USD 1250.00\nFee USD 250.00\nNet USD 1000.00",
    "Paid EUR 45.90\nCommission EUR 4.10\nSales EUR 50.00",
    "Fee USD 0.01\nNet USD 0.09\nGross USD 0.10",
    "Sales EUR 3,208.60\nPaid EUR 3,000.00\nCommission EUR 208.60",
    "Gross USD 40.00\nFee USD 0.00\nNet USD 40.00",
    "Paid USD 90.00\nSales USD 100.00\nCommission USD 10.00",
    "Gross EUR 10.00\nFee EUR 1.00\nNet EUR 9.01",
    "Gross USD 10.00\nFee USD 1.00\nNet EUR 9.00",
]
TASK = """Extract the printed fields, including inconsistent values. Never repair totals.
Return one JSON object with currency, gross, fee, net. Currency is a string.
For each amount, return an object with integer cents and the 1-based line number
in the input, e.g. {"cents": 450, "line": 2}. Sales means gross, commission
means fee, paid means net. If currency differs by line, use the first currency.
"""


def record(**properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


PAIR = record(cents={"type": "integer"}, line={"type": "integer"})
SCHEMA = record(currency={"type": "string"}, gross=PAIR, fee=PAIR, net=PAIR)


def extract(text, schema):
    body = json.dumps(
        {
            "model": MODEL,
            "prompt": TASK + "\n" + text,
            "stream": False,
            "think": False,
            "format": SCHEMA if schema else "json",
            "options": {"temperature": 0, "seed": 17, "num_predict": 256},
        }
    ).encode()
    request = Request(
        "http://127.0.0.1:11434/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with build_opener(ProxyHandler({})).open(request, timeout=75) as response:
        return json.load(response)["response"]


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--schema", action="store_true")
    args = parser.parse_args()

    with args.output.open("x", encoding="utf-8") as output:
        for i, text in enumerate(DOCUMENTS, 1):
            start = perf_counter()
            reply = extract(text, args.schema)
            print(
                json.dumps({"document": text, "reply": reply}), file=output, flush=True
            )
            print(f"{i}/{len(DOCUMENTS)} {perf_counter() - start:.2f}s", flush=True)
