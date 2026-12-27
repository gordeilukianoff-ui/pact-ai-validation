"""Verify a proposed extraction against the original three-line settlement."""

import json
import re
from dataclasses import dataclass

FIELDS = ("gross", "fee", "net")
LABELS = {
    "Gross": "gross",
    "Sales": "gross",
    "Fee": "fee",
    "Commission": "fee",
    "Net": "net",
    "Paid": "net",
}
ROW = re.compile(
    r"(?P<label>[A-Za-z]+)[ \t]+(?P<currency>USD|EUR)[ \t]+"
    r"(?P<whole>0|[1-9][0-9]{0,8}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,2})"
    r"\.(?P<fraction>[0-9]{2})"
)


@dataclass(frozen=True)
class Evidence:
    cents: int
    line: int


@dataclass(frozen=True)
class Settlement:
    currency: str
    gross: Evidence
    fee: Evidence
    net: Evidence


@dataclass(frozen=True)
class Review:
    reason: str
    field: str | None = None


def read_source(text: str) -> Settlement | Review:
    rows = text.splitlines()
    if len(rows) != 3:
        return Review("row_count")
    fields = {}
    currency = None
    for number, row in enumerate(rows, 1):
        match = ROW.fullmatch(row)
        if not match or match["label"] not in LABELS:
            return Review("unsupported_row")
        field = LABELS[match["label"]]
        if field in fields:
            return Review("duplicate_label", field)
        if currency is not None and match["currency"] != currency:
            return Review("mixed_currency")
        currency = match["currency"]
        whole = int(match["whole"].replace(",", ""))
        fields[field] = Evidence(100 * whole + int(match["fraction"]), number)
    if fields["gross"].cents - fields["fee"].cents != fields["net"].cents:
        return Review("unbalanced_source")
    return Settlement(currency, **fields)


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def read_reply(raw: str) -> Settlement | Review:
    if len(raw) > 4096:
        return Review("oversize_reply")
    try:
        obj = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError):
        return Review("invalid_json")
    if not isinstance(obj, dict) or set(obj) != {"currency", *FIELDS}:
        return Review("reply_shape")
    if obj["currency"] not in ("USD", "EUR"):
        return Review("unsupported_currency")
    fields = {}
    for field in FIELDS:
        pair = obj[field]
        if not isinstance(pair, dict) or set(pair) != {"cents", "line"}:
            return Review("field_shape", field)
        # JSON true compares equal to 1 in Python.
        if type(pair["cents"]) is not int or type(pair["line"]) is not int:
            return Review("integer_required", field)
        fields[field] = Evidence(**pair)
    return Settlement(obj["currency"], **fields)


def verify(document: str, reply: str) -> Settlement | Review:
    source = read_source(document)
    if isinstance(source, Review):
        return source
    proposal = read_reply(reply)
    if isinstance(proposal, Review):
        return proposal
    if source.currency != proposal.currency:
        return Review("currency_mismatch")
    for field in FIELDS:
        expected, supplied = getattr(source, field), getattr(proposal, field)
        if supplied.line != expected.line:
            return Review("wrong_line", field)
        if supplied.cents != expected.cents:
            return Review("wrong_amount", field)
    return source
