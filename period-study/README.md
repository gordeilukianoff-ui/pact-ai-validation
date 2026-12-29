# When Both Columns Balance

[Read the paper](paper.pdf) · [Zenodo dataset](https://doi.org/10.5281/zenodo.25765332) · [Explore 20,000 responses](https://huggingface.co/datasets/gordeilukianoff-ui/pact-period-selection-20k) · [Cite](citation.bib)

On ledger 0726, OCR converted 5491.82 into $491.82. Gemma and Qwen agreed on the wrong amount across all four transformations. The other rows still reconciled to 5491.82.

Across 400 Qwen OCR test cases the four-query check accepted 184 responses with one error, compared with 291 and 65 errors for source presence. The stricter rule sent 107 additional cases to review. A deterministic parser with an exploratory arithmetic check accepted 172 without observed errors. These results are specific to synthetic layouts.

## Replication notes

Read protocol.md, amendment.md and extension.md together. This is the second experiment. Do not merge these responses with the earlier 624-call dataset. One decision uses four distinct model calls. Model replies are untrusted data and are never executed.

## Offline analysis
Run in this directory with Python 3.11.9, numpy 2.2.6 and matplotlib 3.10.3.
1. python3 test_gates.py
2. python3 analyze.py
3. python3 reconciliation.py && python3 failures.py && python3 report.py
4. tectonic paper.tex

The analysis stops on missing rows or prompt mismatches. decisions.csv contains integer cents and blank abstentions. metrics.csv includes the full test split and overlapping subsets. The 95 percent paired difference intervals are for the full test split only. The denominator for risk is accepted cases. All other rates are per 100 eligible. For a case, compare rows by (model, id, view). Column base=0 means CURRENT left. Hard=1 is the stronger OCR degradation. Layout=4 is the held-out template. Calls 0,1,2 correspond to the ordered models in collect.py. Each raw reply has a prompt SHA-256, UTC timestamp and duration in nanoseconds. The documents file includes OCR, image hashes and clean text. The amounts arrays list sales, fees, refunds, net, network fee, service fee and reserve in cents, current first.

## Optional regeneration
Use a separate directory. Copy generate.py, collect.py, protocol.md and amendment.md. Install Pillow 11.3.0 and numpy. Set STUDY_FONT to the local Courier New regular TTF. Run python3 generate.py with Tesseract 5.5.1 and English trained data. Compare the SHA-256 of rendered PNG bytes and the OCR text before rerunning models. A changed rendering stack can give different text. Alternatively copy documents.jsonl directly. With the three model tags in run.json present in a local Ollama 0.40.21 instance run python3 collect.py. Compare model digests, runtime and options to run.json. Exact model outputs are not guaranteed across platforms. Do not distribute the font or weights.

## Provenance
The data are synthetic. No customer documents or personal financial records were used. Codex developed and ran the experiment and prepared the draft. This package contains no grant of rights to third-party weights. The study has not been peer reviewed. The data and companion materials are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
