# pact-ai-validation

## [When Four Models Agree and All Four Are Wrong](https://doi.org/10.5281/zenodo.25819889)

Four models agreed on a supported payout for 270 of 5,000 synthetic OCR transcripts. They were wrong in 49 cases.

[Preprint](https://doi.org/10.5281/zenodo.25819889) · [100,000 responses](https://huggingface.co/datasets/gordeilukianoff-ui/pact-consensus-100k) · [Interactive replay](https://huggingface.co/spaces/gordeilukianoff-ui/PACT-Consensus)

## [When Both Columns Balance](https://zenodo.org/records/25765332)

[![DOI for 20,000 responses](https://zenodo.org/badge/DOI/10.5281/zenodo.25765332.svg)](https://doi.org/10.5281/zenodo.25765332)

OCR turned `$5,491.82` into `$491.82`. Two models agreed on the wrong payout across four versions of the same table. On 1,000 synthetic statements, I tested when swapping headers and values can expose a mistake and when the other rows are needed to catch it.

[Paper](https://github.com/gordeilukianoff-ui/pact-ai-validation/blob/main/period-study/paper.pdf) · [20,000 responses](https://huggingface.co/datasets/gordeilukianoff-ui/pact-period-selection-20k) · [Code and methods](https://github.com/gordeilukianoff-ui/pact-ai-validation/tree/main/period-study) · [BibTeX](https://github.com/gordeilukianoff-ui/pact-ai-validation/blob/main/period-study/citation.bib)

<details>
<summary>Earlier pilot · 624 responses and citation</summary>


[The wrong payout balances. A 624-call test of three models and OCR](currency.md) · [Browse 624 responses](https://huggingface.co/datasets/gordeilukianoff-ui/pact-period-selection) · [Interactive replay](https://huggingface.co/spaces/gordeilukianoff-ui/pact-ai-validation) · [Reproduce the scores](scans/README.md)

Three local models, 16 pairs of financial periods, 48 statements in three layouts, 144 OCR images and 624 replies. Swap only the headings on C11 and see why the same payment can be right or wrong.

### Cite the 624-response pilot

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25754710.svg)](https://doi.org/10.5281/zenodo.25754710)

[Download the archived study](https://zenodo.org/records/25754710) · [BibTeX](citation.bib) · [Citation metadata](scans/CITATION.cff)

The archive fixes the inputs, recorded responses and scoring code at commit `fefebb8d0be6`. Cite this version when reporting results from the 624 calls. The 16 ledgers recur across layouts and OCR conditions.

</details>

## Earlier experiments

A settlement lists $100 in sales, a $10 fee and a $90 payout. A model swaps the fee and the payout. All three amounts appear on the page. Both `100 − 10 = 90` and `100 − 90 = 10` balance.

This Python example checks each proposed field against its **label, source line, currency and integer amount**. It includes a controlled fault experiment and two sets of recorded replies from a local language model.

**Engineering note** · [Qwen got 26 statements right instead of 8. Why did one more need review?](contracts.md) · [Try the demo](https://huggingface.co/spaces/gordeilukianoff-ui/pact-ai-validation)

The [row-order experiment](order_eval.py) replays 36 more Qwen responses. Five eligible inputs moved out of review after sorting and remapping citations. Only six distinct ordered replies underlie the 36 replay decisions.

## Run offline

Python 3.11+ with the standard library. Run from the repository root.

```sh
python3 -m unittest -v
python3 evaluate.py
python3 order_eval.py
```

## The failure in three lines

```python
from validation import verify

source = "Gross USD 100.00\nFee USD 10.00\nNet USD 90.00"
reply = """{
  "currency": "USD",
  "gross": {"cents": 10000, "line": 1},
  "fee":   {"cents": 9000,  "line": 3},
  "net":   {"cents": 1000,  "line": 2}
}"""
print(verify(source, reply))  # Review(reason='wrong_line', field='fee')
```

[The verifier](validation.py) parses the source first. A duplicate label, mixed currency or inconsistent total goes to review even if the model returns a perfectly shaped object. It then checks the reply and reports the first discrepancy. On success it returns the settlement reconstructed from the source. The code never posts a payment.

The format is deliberately small. Each of three lines has an English label, USD or EUR, and a nonnegative amount with two decimal places. Sales, Commission and Paid are accepted aliases for Gross, Fee and Net. The parser accepts correctly grouped thousands and at most nine digits before the decimal point. All other layouts require review.

For this exact input format the parser alone can extract the settlement. The model experiment measures how well proposed values and references survive validation. Real OCR errors in the source itself can still pass if the misread figures balance.

## Controlled faults

[The fixture generator](evaluate.py) constructs 120 settlements from six row orders, two label sets, two currencies and five amount pairs. Each original has six mutations. The baseline checks the reply structure, currency, arithmetic and multiset of amounts. Both paths enforce the same source rules.

| Input | Cases | Accepted by baseline | Accepted by verifier |
|---|---:|---:|---:|
| Original | 120 | 120 | 120 |
| Fee and net swapped with their references | 120 | 120 | 0 |
| Correct amount, wrong source line | 120 | 120 | 0 |
| Net one cent high | 120 | 0 | 0 |
| Wrong reply currency | 120 | 0 | 0 |
| Mixed source currencies | 120 | 0 | 0 |
| Duplicate source label | 120 | 0 | 0 |

The 840 cases test specific invariants. Their proportions were chosen by construction and do not estimate the rate of real extraction errors.

## Local inference

The same eight synthetic documents went through Qwen3.5 4B twice. Only the output constraint changed. The files below preserve the model's replies, including failures.

| Ollama output format | Matched among 6 consistent sources | Unexpected reply structure | Inconsistent sources sent to review |
|---|---:|---:|---:|
| [JSON mode](json_mode.jsonl) | 3/6 | 3 | 2/2 |
| [JSON Schema](schema_mode.jsonl) | 6/6 | 0 | 2/2 |

On all three consistent documents using alternate labels, JSON mode returned an array under `data`. The consumer expects named fields. Schema mode produced those fields and matched the source on all six consistent inputs. One remaining document was off by one cent and the other mixed USD with EUR. Both went to review in each run.

This small paired run illustrates a failure mode. It cannot establish model accuracy across document types. [The runner](local_run.py) contains the prompt, schema and documents. The recorded run used Ollama 0.40.21, `qwen3.5:4b` (digest prefix `7f3251fa6878`), temperature 0, seed 17 and thinking disabled. Outputs can vary across installations.

To repeat with a local Ollama instance and the model already installed, choose two unused filenames. The runner only contacts the local loopback address.

```sh
python3 local_run.py run-a.jsonl
python3 local_run.py --schema run-b.jsonl
python3 evaluate.py run-a.jsonl run-b.jsonl
```
