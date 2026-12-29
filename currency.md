# Qwen got 26 statements right instead of 8. Why did one more need review?

A three-line statement came back from Qwen3.5 4B with a reference to line four.

```text
Paid USD 9.00
Sales USD 10.00
Commission USD 1.00
```

The reply got every amount and currency right. Here’s the part that stopped the record from clearing the PACT test.

```json
"net": {"currency": "USD", "cents": 900, "line": 4}
```

The old version of the extractor put that same payout on line one, exactly where it belonged. The new version scored more than three times as many exact matches across the test set. Which one would you ship?

For this particular feed, I’d ship the parser. It can read all three lines on its own. The reason to run a model here is that a small, predictable input lets you see precisely where an extraction contract loses information and what a better score buys you.

## How nine euros became nine dollars

The first version of the contract had one currency for the whole statement. Try filling it with this input.

```text
Gross USD 10.00
Fee USD 1.00
Net EUR 9.00
```

The [original prompt](local_run.py#L23) explicitly said to use the first currency if the rows disagreed. The model complied. Both [JSON mode](json_mode.jsonl#L8) and [schema mode](schema_mode.jsonl#L8) returned the equivalent of this object.

```json
{
  "currency": "USD",
  "gross": {"cents": 1000, "line": 1},
  "fee":   {"cents": 100,  "line": 2},
  "net":   {"cents": 900,  "line": 3}
}
```

Change just `EUR` to `USD` in the source. The same reply is now correct. A validator that sees only the reply has identical evidence in both cases.

You can [replay the original example](https://huggingface.co/spaces/gordeilukianoff-ui/pact-ai-validation) with **Show statement 8**. The [regression test](test_currency.py) holds the reply fixed and changes only the source currencies.

## Two contracts, 32 statements, 64 local calls

The second contract puts a currency beside each amount and asks the model to preserve it. For the euro payout above, the [new reply](currency_pairs.jsonl#L4) contains exactly what’s printed.

```json
"net": {"currency": "EUR", "cents": 900, "line": 3}
```

The experiment compared both contracts on every combination of USD and EUR across three rows. That gives eight currency patterns. The first run used two layouts. Errors clustered in the one that changed both the labels and the row order, so a follow-up run crossed those two factors.

An exact match requires the correct amount in cents, currency and one-based source line for **each** named field. The scorer applies a document-wide currency to all three fields before comparing them.

| Printed rows, in order | One currency | Currency per row |
| --- | ---: | ---: |
| Gross, Fee, Net | 2/8 | 8/8 |
| Paid, Sales, Commission | 2/8 | 2/8 |
| Net, Gross, Fee | 2/8 | 8/8 |
| Sales, Commission, Paid | 2/8 | 8/8 |

All 64 replies parsed. All six misses under the new contract occurred when the first word was `Paid`. Moving `Paid` to the end worked on all eight examples. So did keeping the payout first and calling it `Net`, with the other two labels changed back as well. That gives me a specific layout to test on the next model revision.

One [particularly instructive reply](currency_pairs.jsonl#L20) reported a gross of 900 cents, a fee of 100 and a net of 800. The arithmetic works. There’s no 800 anywhere on the page.

## The denominator that changed the decision

Only eight statements in the set have one currency throughout. A single currency field can represent at most those eight faithfully. The original contract hit its ceiling. Much of the apparent improvement was built into the choice of test cases.

| What was measured | One currency | Currency per row |
| --- | ---: | ---: |
| All amounts and line references correct, ignoring currency | 26/32 | 26/32 |
| All fields correct on mixed-currency inputs | 0/24 | 19/24 |
| All fields correct on single-currency inputs | 8/8 | 7/8 |
| All fields correct overall | 8/32 | 26/32 |
| Cleared by the single-currency policy | 8/32 | 7/32 |

The policy sends every mixed-currency statement to review before doing arithmetic. There’s no exchange rate in these documents. All 19 newly faithful mixed-currency records still need review. The extra review on a clean statement came from that nonexistent fourth line in the [opening example](currency_pairs.jsonl#L18).

For a reconciliation queue, I’d track how many eligible statements clear and how many ineligible ones slip through. Here, zero mixed-currency statements cleared under either contract because the code checks the source directly. That result belongs to the guard in the parser.

For a reviewer who needs to see the original units, the per-row representation has real value. It keeps the currency conflict visible. Whether that saves anyone time would take a separate measurement.

## A test to take back to your own extractor

Pick a field that your schema stores once per document. Currency, tax jurisdiction and units of measure are good candidates. Change that field on just one source row and replay the previously valid reply. If the new source needs a different decision, check where the system can still see the difference.

Then make a second copy with the rows reordered. In this experiment that second check exposed a failure the aggregate score concealed.

## Reproduce the result

The [runner](currency_run.py) uses Qwen3.5 4B via Ollama 0.40.21, model digest prefix `7f3251fa6878`, temperature 0, seed 17 and thinking disabled. Both the prompt and the schema changed together. This compares two complete extraction contracts. The sample uses fixed amounts, synthetic text, one model and one run per pair. These counts can’t estimate a production error rate. No payments were processed.

The [project repository](https://github.com/gordeilukianoff-ui/pact-ai-validation) includes the [64 saved replies](currency_pairs.jsonl) and [offline scorer](currency_eval.py). From its root, use Python 3.11 or later with the standard library.

```sh
python3 currency_eval.py
python3 -m unittest -q
```

To repeat inference with Ollama already running locally and the model installed, choose a fresh filename. The runner refuses to overwrite a capture.

```sh
python3 currency_run.py fresh.jsonl
python3 currency_eval.py fresh.jsonl
```
