# Can the extractor follow the reporting period?

**Latest study** · [When Four Models Agree and All Four Are Wrong](https://doi.org/10.5281/zenodo.25819889) (100,000 responses, 5,000 synthetic statements).

**Follow-up study** · [When Both Columns Balance](https://doi.org/10.5281/zenodo.25765332) tests paired header and value swaps on 1,000 synthetic statements. [Browse the 20,000 responses](https://huggingface.co/datasets/gordeilukianoff-ui/pact-period-selection-20k).

[Read the analysis](../currency.md) · [Input text and answer keys](inputs.jsonl) · [All 144 images](images) · [Scores](scores.json) · [Heading swaps](header_scores.json)

## Replay from this directory

Python 3.11+, standard library only. These commands make no external requests.

```sh
python3 score.py
python3 flip.py
python3 audit.py
python3 -m unittest -v
```

The 48 inputs use 16 sets of amounts. A prints previous then current, B reverses the sections, C uses two columns. The four input views are text, print (clean OCR), fax (moderate degradation) and hard (severe degradation). Each output row contains a model tag, fixture ID, input view, raw reply and stop reason. All calls here ended with stop. The flip files change only the headings in C, making the left column current. For that view the answer key is the original previous field.

One response per condition. Format enforcement uses a four-string JSON schema. A missing or non-decimal field fails exact match. Malformed shape and duplicate keys fail parsing. The prompt allows an explicit question mark. Amounts are copied as strings and checked using integer cents. Exactly two fractional digits are required. No real receipts, account identifiers, payments or external model endpoints are involved.

## Regenerate images and OCR

The recorded run used Python 3.11.9, Pillow 11.3.0, NumPy 2.2.6, Tesseract 5.5.1, Leptonica 1.86.0 and English with page segmentation mode 6. Supply your own Courier New Regular font. The font is excluded. Use a new output folder.

```sh
python3 build.py /path/to/CourierNew.ttf regenerated
cmp inputs.jsonl regenerated/inputs.jsonl
```

The font SHA256 was `c886ca3172d8ce9189976992d145ec090500a4ff516ecb9d4df56b1a78336247`. English traineddata SHA256 was `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. Rasterization and OCR can vary by environment. Use the committed images and text for an exact replay. Each OCR image is named by ID and view, e.g. [C11-print](images/C11-print.png), [C11-fax](images/C11-fax.png), [C11-hard](images/C11-hard.png).

## Repeat inference

Ollama 0.40.21, local loopback only. Models and digest prefixes were llama3.2:1b (baf6a787fdff), gemma3:1b (97558784bdc9) and qwen3.5:4b (7f3251fa6878). Install the models separately. Temperature 0, seed 17, thinking disabled, 2,048 context and 128 output tokens. The tags use their respective native chat templates. Results can change across builds or backends.

Use a fresh directory to keep the original captures intact. The runner resumes a partial JSONL by skipping recorded keys. Do not mix settings across runs.

```sh
mkdir rerun
cp *.py inputs.jsonl rerun/
cd rerun
for pair in llama3.2:1b,llama gemma3:1b,gemma qwen3.5:4b,qwen
do
  model=${pair%,*}
  name=${pair#*,}
  python3 run.py "$model" "$name.jsonl"
  python3 run.py "$model" "${name}_flip.jsonl" --flip
done
python3 score.py
python3 flip.py
python3 audit.py
```

The unit tests refer to the published reference outputs, so run them in the original directory. The grammar-based baseline is specific to these templates and uses the same text as the model. It knows the section structure and labels. It does not receive the answer key. The comma rule is a post hoc sensitivity check, unsuitable for arbitrary locales.
