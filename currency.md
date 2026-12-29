# How a nine-euro payout became nine dollars in valid JSON

The last statement in a small PACT extraction test has three lines.

```text
Gross USD 10.00
Fee USD 1.00
Net EUR 9.00
```

Qwen3.5 4B returned the right numbers. It even pointed to the right lines. Here’s the response, with whitespace adjusted.

```json
{
  "currency": "USD",
  "gross": {"cents": 1000, "line": 1},
  "fee":   {"cents": 100,  "line": 2},
  "net":   {"cents": 900,  "line": 3}
}
```

Apply the top-level currency to the net amount and you get USD 9.00. The statement says EUR 9.00. No exchange rate was supplied, and no conversion took place.

The explanation is in the last sentence of the [extraction prompt](local_run.py#L23).

> If currency differs by line, use the first currency.

The model followed that instruction. The output format had room for exactly one currency, and the prompt told the model which two to discard.

## What the schema fixed

The experiment used eight synthetic statements. Each went through the same local model twice, once in JSON mode and once with a JSON Schema that required named fields for gross, fee and net.

Of the six internally consistent statements, three used alternate labels like `Commission` and `Paid`. In JSON mode, the model put the amounts for all three in arrays under a `data` key. The reader expected named fields. With the schema, all six matched the source.

That’s a useful improvement. On the mixed-currency statement, though, the [plain JSON reply](json_mode.jsonl#L8) and the [schema-constrained reply](schema_mode.jsonl#L8) were identical after parsing. Both had a single `USD` at the top.

## Change one word on line three

Replace `EUR` with `USD` in the statement. Leave the reply alone.

The same JSON is now correct. Any check that sees only that JSON has to give the same answer in both cases. Even a rule that rejects every such reply would reject the clean statement too.

The [regression test](test_currency.py) takes this one step further. It fixes the first line in USD, varies the other two currencies and replays both recorded replies against each version.

| Gross | Fee | Net | Source check |
| --- | --- | --- | --- |
| USD | USD | USD | Accept |
| USD | USD | EUR | Review |
| USD | EUR | USD | Review |
| USD | EUR | EUR | Review |

Only the second row was in the model run for this example. The other three are edits to the input for testing the verifier. No additional model calls are involved.

## Where to put the check

In this parser, the cheapest place is the loop that reads the source rows. At that point each amount still has its currency attached.

```python
if currency is not None and match["currency"] != currency:
    return Review("mixed_currency")
currency = match["currency"]
```

The [verifier](validation.py#L98) reads the source before opening the reply. A currency conflict ends the check there. For a consistent document, it compares each proposed amount and line number with the labeled source row and returns the record built from the source.

For this narrow three-line format, the parser can do the entire extraction on its own. The model’s role here is to exercise the interface. The experiment says nothing about how often a model encounters mixed currencies in real statements. It also can’t catch a scanning error that has already turned `EUR` into `USD` in the input text.

For a feed that legitimately settles in multiple currencies, I’d keep currency on each amount and require a documented conversion before reconciling the totals. For a single-currency feed, I’d keep this test in code review. Change one currency in the source, freeze the reply, and see whether the decision changes.

## Reproduce it

From the repository root, run these commands with Python 3.11 or later. Both use the standard library and the saved replies.

```sh
python3 -m unittest -v test_currency
python3 evaluate.py
```

The first command checks the four rows above. The second replays the original experiment, including a separate set of 840 controlled cases.

[Open the PACT demo](https://huggingface.co/spaces/gordeilukianoff-ui/pact-ai-validation), expand **Replay eight recorded Qwen3.5 4B examples** and choose **Statement 8**. Compare line three with the currency at the top of each reply.
