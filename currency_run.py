"""Run both extraction contracts locally. Refuse to overwrite a capture."""

import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

from local_run import MODEL, SCHEMA, TASK, record

ROW = record(currency={"type": "string"}, cents={"type": "integer"}, line={"type": "integer"})
PER_ROW = record(gross=ROW, fee=ROW, net=ROW)
ROW_TASK = """Extract the printed fields, including inconsistent values. Never repair totals.
Return one JSON object with gross, fee, net. For each amount, return an object
with its printed currency, integer cents and the 1-based line number in the input,
e.g. {"currency": "EUR", "cents": 450, "line": 2}. Sales means gross,
commission means fee, paid means net. Keep each line's own currency.
"""
CONTRACTS = {"single": (TASK, SCHEMA), "per_row": (ROW_TASK, PER_ROW)}


def documents():
    layouts = (
        ("Gross {} 10.00", "Fee {} 1.00", "Net {} 9.00"),
        ("Paid {} 9.00", "Sales {} 10.00", "Commission {} 1.00"),
        ("Net {} 9.00", "Gross {} 10.00", "Fee {} 1.00"),
        ("Sales {} 10.00", "Commission {} 1.00", "Paid {} 9.00"),
    )
    for layout in layouts:
        for codes in product(("USD", "EUR"), repeat=3):
            yield "\n".join(row.format(code) for row, code in zip(layout, codes))


def capture(path, inputs):
    client = build_opener(ProxyHandler({}))
    with path.open("x", encoding="utf-8") as output:
        for number, doc in enumerate(inputs, 1):
            for name, (task, schema) in CONTRACTS.items():
                payload = dict(model=MODEL, prompt=task + "\n" + doc, stream=False,
                               think=False, format=schema,
                               options=dict(temperature=0, seed=17, num_predict=256))
                req = Request("http://127.0.0.1:11434/api/generate", json.dumps(payload).encode(),
                              {"Content-Type": "application/json"})
                with client.open(req, timeout=90) as response:
                    reply = json.load(response)["response"]
                print(json.dumps(dict(document=doc, contract=name, reply=reply)),
                      file=output, flush=True)
            print(f"{number}/{len(inputs)}", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--crossed-only", action="store_true", help="Only the last two layouts")
    args = parser.parse_args()
    capture(args.output, list(documents())[16 if args.crossed_only else 0:])
