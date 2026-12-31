# The wrong payout balances. A 624-call test of three models and OCR

**Latest study** · [When Four Models Agree and All Four Are Wrong](https://doi.org/10.5281/zenodo.25819889) (100,000 responses, 5,000 synthetic statements).

**Follow-up study** · [When Both Columns Balance](https://doi.org/10.5281/zenodo.25765332) tests paired header and value swaps on 1,000 synthetic statements. [Browse the 20,000 responses](https://huggingface.co/datasets/gordeilukianoff-ui/pact-period-selection-20k).

[Archived dataset and code on Zenodo](https://doi.org/10.5281/zenodo.25754710) · [BibTeX](citation.bib)

The extractor returned **$873.95**. The statement said **$1,034.67**. Both figures were on the page, and both reconciled to the cent.

Here’s the part of [statement C11](scans/images/C11-print.png) that matters. The amounts are synthetic.

| USD | Previous | Current |
| --- | ---: | ---: |
| Net payable | 873.95 | 1,034.67 |
| Gross sales | 895.32 | 1,072.33 |
| Refunds | 5.50 | 23.83 |
| Network fee | 5.29 | 4.61 |
| Service fee | 10.58 | 9.22 |
| Total fees | 15.87 | 13.83 |

The prompt asked for the current period. [Llama 3.2 1B](scans/llama.jsonl#L129) copied the entire previous column.

```json
{"gross":"895.32","fees":"15.87","refunds":"5.50","net":"873.95"}
```

A check that every amount appears in the document passes. So does the arithmetic. Even the two fee components add up. The error is $160.72, and it happened on the original text, before OCR was involved.

Then I swapped just the two headings. Every number stayed exactly where it was. The model returned [the same four figures](scans/llama_flip.jsonl#L11). This time they were right.

[Try C11 in the replay](https://huggingface.co/spaces/gordeilukianoff-ui/pact-ai-validation). Start with Llama and **Source text**, then select **Swap headings**. Watch the answer key change while the reply stays put.

## A reversal test for period selection

An [earlier PACT experiment](contracts.md) moved the rows of a settlement and traced each extracted amount back to its source line. In that test, a correct extractor should preserve the amounts when rows move. Swapping period headings does the opposite. A correct extractor **must change its answer**, even though every number is still in the same position.

The follow-up used 16 two-column statements with two different, internally consistent periods. Each model saw both versions. To pass a pair, all four amounts had to match on **both** versions.

| Local model | Current on right | Current on left | Both correct |
| --- | ---: | ---: | ---: |
| Llama 3.2 1B | 0/16 | 11/16 | 0/16 |
| Gemma 3 1B | 2/16 | 5/16 | 0/16 |
| Qwen3.5 4B | 16/16 | 16/16 | 16/16 |

The Gemma result is easy to miss. It got seven individual answers right, spread across seven different pairs. There was no table for which it got both directions right. That finding is specific to this prompt, these checkpoints and these templates. The test can expose sensitivity to position. It can’t tell us why a model chose a particular column.

## How much did OCR change?

Each underlying ledger appeared three ways. The previous period came first in layout A, the current period came first in B, and the periods were side by side in C. Each document contained two individual fees, their subtotal, refunds, a payout and a reserve excluded from settlement.

The models received text only. I rendered each of the 48 documents as a clean image and two degraded images, then ran Tesseract on all 144. Each model received the original text and the three OCR transcripts. That gives 576 calls. The previous section reuses the 48 original two-column calls and adds 48 heading swaps, for **624 calls total**.

The scorer requires four decimal strings matching the generated ledger exactly. An unreadable field, an unexpected sign, a missing fractional zero or one wrong cent fails the document. The layout parser is a small deterministic baseline with the three known layouts built in.

| Exact documents out of 48 | Source text | Clean OCR | Moderate | Severe |
| --- | ---: | ---: | ---: | ---: |
| Llama 3.2 1B | 15 | 18 | 16 | 1 |
| Gemma 3 1B | 21 | 11 | 8 | 1 |
| Qwen3.5 4B | 48 | 48 | 40 | 4 |
| Layout parser | 48 | 48 | 33 | 0 |
| All four target tokens present anywhere | 48 | 48 | 40 | 2 |

The last row measures a property of the input. It ignores labels and treats a decimal point as significant. The same amount occurring twice needs two appearances. This is a diagnostic, not an upper bound.

**Clean OCR changed the result even when every target amount survived.** Gemma dropped from 21 to 11 exact documents. Llama rose from 15 to 18. Tesseract changed spacing and line breaks as well as characters. The experiment doesn’t isolate those effects. Testing a pipeline on pristine text alone would have reversed the ordering of those two checkpoints.

For Qwen, all 40 moderate transcripts with four intact tokens yielded exact results. On the other eight, none did. Under severe degradation, it got two documents right even though the strict token check failed. Those two deserve a closer look.

## When the checker gets it wrong

In [C03](scans/images/C03-hard.png), Tesseract printed `438,81` for `438.81`. [Qwen returned the right amount](scans/qwen.jsonl#L36). A rule requiring an exact decimal token rejected it.

In [B14](scans/images/B14-hard.png), the OCR included both `30,64` and `22.26.` with a trailing period. [The model again returned the correct values](scans/qwen.jsonl#L164). Allowing a decimal comma rescued C03 but left B14 in review.

That comma rule was added after inspecting these failures. A separate validation set would be needed before deploying it. A comma has a different meaning in `1,000.00`, and a real feed may mix conventions.

## Which check would have stopped the wrong payout?

The following counts pool the 576 main responses. Each row is a separate admission rule applied to the same replies. Of those replies, 231 matched the answer key.

| Rule | Correct replies accepted | Wrong replies accepted | Correct replies held |
| --- | ---: | ---: | ---: |
| Gross minus fees and refunds equals net | 231 | 1 | 0 |
| Balance plus all four tokens anywhere | 229 | 1 | 2 |
| Same rule with decimal comma handling | 230 | 1 | 1 |
| Balance plus matching labeled rows in the current period | 217 | 0 | 14 |

One naturally occurring wrong acceptance is thin evidence. To see exactly what each rule protects against, the [audit script](scans/audit.py) also substitutes the previous period as the proposed answer on all 48 original texts. Those are deliberately wrong controls, separate from the model calls.

**All 48 wrong proposals passed arithmetic and token membership. The period-aware parser rejected all 48.** The controls establish a blind spot by construction. They don’t estimate how often that mistake occurs.

There’s a cost to using the strict parser as a gate. It also held 14 correct model replies. In fact, it can extract the known layouts on its own. On this feed I’d run the parser first, use model output to assist a reviewer when parsing fails, and keep the source rows visible beside the proposed figures. A model agreement score alone would give me no audit trail for the period choice.

## How much uncertainty is there?

The 48 layouts share 16 sets of amounts. Treating them as 48 independent ledgers would overstate the evidence. The [scorer](scans/score.py) resamples 16 ledger IDs with replacement, keeps the three layouts together and calculates the paired change in exact matches from clean to severe OCR. These are descriptive percentile intervals across 10,000 bootstrap resamples, in percentage points.

| Model | Change | Middle 95% of resamples |
| --- | ---: | ---: |
| Llama 3.2 1B | −35.4 | −47.9 to −20.8 |
| Gemma 3 1B | −20.8 | −29.2 to −12.5 |
| Qwen3.5 4B | −91.7 | −97.9 to −83.3 |

The largest drop belongs to the model with the highest starting score. Qwen still had the most exact results on the severe inputs. The intervals capture variation across these synthetic ledgers only. They say nothing about new vendors, different fonts, random seeds or a production error rate.

The degradation levels were selected during development after inspecting OCR output. Both use a 0.65° rotation, downsampling, blur, pixel noise and upsampling. Moderate uses a 360-pixel intermediate width, severe uses 320. Several parameters change together. These labels describe stress tests, not scanner specifications.

## Reproduce the experiment

[TableFormer](https://arxiv.org/abs/2203.00274) studies robustness under table rearrangements. [From Pixels to Pairs](https://arxiv.org/abs/2609.17538) evaluates extraction from clean and noisy OCR inputs. The smaller question here is operational. If two columns both reconcile, can the extractor change its answer when the meaning of the columns changes, and can the checker catch it when it doesn’t?

The [repository](https://github.com/gordeilukianoff-ui/pact-ai-validation) contains the [prompt and schema](scans/run.py), [all 144 images](scans/images), [transcripts and answer keys](scans/inputs.jsonl), raw replies, [scores](scans/scores.json) and [heading-swap results](scans/header_scores.json). The [run notes](scans/README.md) include exact model identifiers and image settings. All inputs were synthetic. No payments were made.

From the repository root, replay the results with Python 3.11 or later. The saved run needs no model download.

```sh
cd scans
python3 score.py
python3 flip.py
python3 audit.py
python3 -m unittest -q
```

The local run used Ollama 0.40.21, temperature 0, seed 17 and one response per condition. The models differ in size and training. This is a comparison of three deployed configurations, not a controlled comparison of model families.

If you only try one test on your own system, find a report with two valid periods. Swap their headings without moving a single figure. Check the payout twice.
