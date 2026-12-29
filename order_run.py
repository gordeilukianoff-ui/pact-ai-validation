"""Capture each distinct ordering once, with the existing per-row contract."""

import json
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

from currency_run import MODEL, PER_ROW, ROW_TASK

CASES = (
    (("USD", "USD", "USD"), ("37.42", "2.17", "35.25")),
    (("EUR", "EUR", "EUR"), ("18.00", "0.00", "18.00")),
    (("USD", "USD", "EUR"), ("125.60", "4.75", "120.85")),
)
LABEL_SETS = (("Gross", "Fee", "Net"), ("Sales", "Commission", "Paid"))


def fixtures():
    for codes, amounts in CASES:
        for labels in LABEL_SETS:
            rows = [f"{label} {code} {amount}" for label, code, amount in zip(labels, codes, amounts)]
            for order in permutations(rows):
                yield "\n".join(order)


def capture(path):
    client = build_opener(ProxyHandler({}))
    with path.open("x", encoding="utf-8") as output:
        for i, doc in enumerate(fixtures(), 1):
            payload = dict(model=MODEL, prompt=ROW_TASK + "\n" + doc, stream=False,
                           think=False, format=PER_ROW,
                           options=dict(temperature=0, seed=17, num_predict=256))
            req = Request("http://127.0.0.1:11434/api/generate", json.dumps(payload).encode(),
                          {"Content-Type": "application/json"})
            with client.open(req, timeout=90) as response:
                raw = json.load(response)
            print(json.dumps(dict(document=doc, reply=raw["response"],
                                  done_reason=raw.get("done_reason"))), file=output, flush=True)
            print(i, flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output)
