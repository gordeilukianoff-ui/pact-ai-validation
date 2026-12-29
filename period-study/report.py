from pathlib import Path
import json
from collect import MODELS
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

data = json.loads(Path("metrics.json").read_text())


def row(i, v, g, group="all"):
    return next(
        x
        for x in data
        if x["model"] == MODELS[i]
        and x["view"] == v
        and x["gate"] == g
        and x["group"] == group
    )


def val(x):
    return "--" if x is None else f"{x:.2f}"


names = ["Llama", "Gemma", "Qwen"]


def counts(g, key):
    return ", ".join(str(row(i, "ocr", g)[key]) for i in range(3))


def rates(g, key):
    return ", ".join(val(row(i, "ocr", g)[key]) for i in range(3))


ab = "We collected 20,000 local generations from three models on 1,000 synthetic statements. On 400 held-out OCR inputs for Qwen3.5 4B, requiring the predicted amount to appear in the source accepted 291 answers, 65 wrong. The four-query test accepted 184, one wrong. On those same inputs it accepted only 25 Llama and 24 Gemma answers. The remaining Qwen error arose when OCR replaced a leading digit with a dollar sign. An exploratory deterministic reconciliation check accepted 172 answers on that subset with no observed errors."
Path("summary.tex").write_text(
    r"\newcommand{\statusline}{Preprint, December 2026}"
    + "\n"
    + r"\newcommand{\abstractresults}{"
    + ab
    + "}\n"
)
R = [
    r"\section{Results}",
    r"We verified the model tags, input hashes and completeness of all 20,000 calls. The token limit stopped 77 Llama and three Gemma responses. None parsed as a single amount. We retained them as abstentions. The 4,000 development calls do not enter these results. The remaining 16,000 calls form 4,000 four-query decisions. Each model contributes the same number of decisions to the digital and OCR views. The model-specific denominators are 800, 800 and 400 per view.",
]


def table(header, align, rows, caption):
    R.extend(
        [
            r"\begin{table}[htbp]\centering\small",
            r"\begin{tabular}{" + align + r"}\toprule",
            header + r"\\\midrule",
        ]
    )
    for r in rows:
        R.append(" & ".join(map(str, r)) + r"\\")
    R.extend([r"\bottomrule\end{tabular}", r"\caption{" + caption + r"}\end{table}"])


R.append(
    r"\paragraph{What passes the source check?} In OCR, Present accepts "
    + counts("Present", "accepted")
    + " cases for Llama, Gemma and Qwen, in that order. Of its "
    + counts("Present", "wrong")
    + " errors, "
    + counts("Present", "prior_errors")
    + " exactly match the previous payout. Other errors can include corrupted numbers or distractors. The comparison uses clean reference amounts even if OCR lost a digit. In the 400 common OCR cases, Llama and Gemma accepted 25 and 24 cases under Cycle. Qwen accepted 184, of which 183 were correct."
)
gates = ["Single", "Present", "Pair", "Cycle", "Anchored", "Parser", "Agreement"]


def details():
    for i, n in enumerate(names):
        for g in gates:
            a, b = [row(i, v, g) for v in ("text", "ocr")]
            yield [
                n if g == "Single" else "",
                g,
                a["accepted"],
                a["wrong"],
                b["accepted"],
                b["wrong"],
                val(b["risk"]),
                val(b["correct100"]),
            ]


table(
    r"Model & Rule & $A_t$ & $W_t$ & $A_o$ & $W_o$ & Risk & Yield",
    "llrrrrrr",
    details(),
    r"Accepted and wrong counts for digital text ($t$) and OCR ($o$). The last two columns show OCR errors per 100 accepted and OCR correct answers per 100 eligible. A dash denotes an undefined rate. Parser uses no model calls.",
)
R.append(
    r"\paragraph{The rejection cost.} Relative to Present, Cycle gives up "
    + ", ".join(
        str(row(i, "ocr", "Present")["correct"] - row(i, "ocr", "Cycle")["correct"])
        for i in range(3)
    )
    + " correct OCR decisions respectively. Randomly retaining the same number of Present cases would produce "
    + rates("Cycle", "thinned_wrong100")
    + " expected wrong decisions per 100 eligible. The corresponding observed rates are 0, 0.375 and 0.25. The difference measures the value of selecting which cases to decline. In particular, random thinning would retain about 41 wrong Qwen decisions on average, against one observed."
)


def diffs():
    for i, n in enumerate(names):
        for g in ["Pair", "Cycle", "Anchored", "Agreement"]:
            x = row(i, "ocr", g)
            yield [
                n if g == "Pair" else "",
                g,
                val(x["coverage"]),
                val(x["wrong100"]),
                val(x["thinned_wrong100"]),
                val(x["delta"]),
                "[" + val(x["lo"]) + ", " + val(x["hi"]) + "]",
            ]


table(
    r"Model & Rule & Cov. & Wrong & Random & $\Delta$ & Paired 95\% interval",
    "llrrrrr",
    diffs(),
    r"OCR rates per 100 eligible. Random thins Present to matched coverage. Negative $\Delta$ means fewer wrong acceptances than Present. Intervals resample ledgers.",
)
R.append(
    r"\paragraph{Does the independent check help?} Of the wrong OCR answers surviving Cycle, the row anchor removes "
    + ", ".join(
        str(row(i, "ocr", "Cycle")["wrong"] - row(i, "ocr", "Anchored")["wrong"])
        for i in range(3)
    )
    + ". It also removes "
    + ", ".join(
        str(row(i, "ocr", "Cycle")["correct"] - row(i, "ocr", "Anchored")["correct"])
        for i in range(3)
    )
    + " correct answers. On the original digital text, the parser alone recovers every test target. The templates make this possible. The clean task supplies no empirical reason to pay for four calls when the row structure is known."
)
R.append(
    r"\begin{figure}[htbp]\centering\includegraphics[width=\linewidth]{outcomes.pdf}\caption{Disposition of every OCR test case. Horizontal bars use the original denominator, including rejected cases.}\end{figure}"
)
fig, axs = plt.subplots(1, 3, figsize=(10, 3.15), sharey=True)
for i, ax in enumerate(axs):
    left = [0] * 7
    for key, label, color in [
        ("correct", "Correct", "#136b72"),
        ("wrong", "Wrong", "#d55e34"),
        ("rejected", "Abstain", "#e0e5ea"),
    ]:
        width = [100 * row(i, "ocr", g)[key] / row(i, "ocr", g)["n"] for g in gates]
        ax.barh(range(7), width, left=left, label=label, color=color, height=0.7)
        left = [a + b for a, b in zip(left, width)]
    ax.set(
        yticks=range(7),
        yticklabels=gates,
        xlim=(0, 100),
        xticks=[0, 25, 50, 75, 100],
        title=names[i],
    )
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=4)
axs[0].invert_yaxis()
fig.legend(
    *axs[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False
)
fig.tight_layout(rect=(0, 0.1, 1, 1))
fig.savefig("outcomes.pdf")
plt.close(fig)
R.append(
    r"\paragraph{Shared cases and stress tests.} We use the same 400 ledgers for all three models in the common comparison. The other columns stratify each model’s own evaluation set. The fifth layout was withheld from development. These strata overlap and should not be summed."
)


def strata():
    for i, n in enumerate(names):
        for g in ["Present", "Cycle", "Anchored", "Parser"]:
            a = [n if g == "Present" else "", g]
            for group in [
                "common",
                "known",
                "unseen",
                "mild",
                "severe",
                "left",
                "right",
            ]:
                x = row(i, "ocr", g, group)
                a.append(str(x["wrong"]) + "/" + str(x["accepted"]))
            yield a


table(
    r"Model & Rule & Shared & Seen & New & Mild & Severe & Left & Right",
    "llrrrrrrr",
    strata(),
    r"Wrong / accepted counts for OCR. Seen and new have 80 and 20 percent of each test set. Each severity and position has half. Left and right refer to CURRENT in the original.",
)
R.append(
    r"\paragraph{Exploratory analysis of transcription loss.} After inspecting transcripts we separated cases by whether the target can be found as a whole amount token. This uses reference data only for diagnosis. Across the 800 test ledgers and four orientations, the target was absent under the token rule in 25 of 1600 mildly degraded transcripts and 1220 of 1600 severely degraded transcripts. A missing token may reflect punctuation or segmentation. The model may still guess the intended amount. Conversely, finding a token does not establish that the label survived."
)


def visible_rows():
    for i, n in enumerate(names):
        for group in ["visible", "lost"]:
            r = row(i, "ocr", "Single", group)
            yield [
                n,
                group,
                r["n"],
                r["correct"],
                *[
                    str(x["wrong"]) + "/" + str(x["accepted"])
                    for x in [
                        row(i, "ocr", g, group) for g in ["Present", "Cycle", "Parser"]
                    ]
                ],
            ]


table(
    "Model & Token & Cases & Single correct & Present & Cycle & Parser",
    "llrrrrr",
    visible_rows(),
    r"Exploratory OCR breakdown for the original view. Final three columns show wrong / accepted counts (0/0 means no acceptance). Present cannot accept a correct amount in the lost stratum by definition.",
)
R.append(r"\section{Discussion}")
for i, n in enumerate(names):
    c = row(i, "ocr", "Cycle")
    p = row(i, "ocr", "Present")
    a = row(i, "ocr", "Anchored")
    s = row(i, "ocr", "Agreement")
    text = r"\paragraph{" + n + ".} "
    if c["accepted"] and p["accepted"]:
        text += (
            "Cycle "
            + ("lowers" if c["risk"] < p["risk"] else "does not lower")
            + " observed selective risk relative to Present ("
            + val(c["risk"])
            + " versus "
            + val(p["risk"])
            + " percent). "
        )
    else:
        text += "There is no defined conditional risk comparison. "
    if a["correct"] <= s["correct"] and a["wrong"] >= s["wrong"]:
        text += "The one-call agreement rule retains at least as many correct answers with no additional wrong acceptances compared with the anchored cycle."
    else:
        text += (
            "Relative to one-call agreement, the anchored cycle prevents "
            + str(s["wrong"] - a["wrong"])
            + " wrong acceptances at a cost of "
            + str(s["correct"] - a["correct"])
            + " lost correct answers."
        )
    R.append(text)
R.append(
    r"\paragraph{A column-following trace.} On clean ledger 0229 the previous net is 5061.54 and the current net is 7323.52. In the order $I,H,V,HV$, Llama returned 5061.54, 5061.54, 7323.52 and 7323.52 after normalization. The amounts track the left column exactly. The first two replies alone suffice to reject the original. This example was selected after scoring to illustrate a failure, not to estimate its prevalence."
)
R.append(
    r"\paragraph{Early stopping (exploratory).} Replaying the saved responses in the fixed order $I,H,V,HV$, we stop on the first missing or unsupported amount, equality after $H$, disagreement between $V$ and $H$, or disagreement between $HV$ and $I$. The anchored version rejects before inference if the original row cannot be parsed and after one call if the amount disagrees. We checked that every replay yields exactly the corresponding full decision. The mean OCR query counts are "
    + rates("Cycle", "cycle_calls")
    + " for Cycle and "
    + rates("Anchored", "anchored_calls")
    + " for Anchored, in model order. These are simulated request counts. All four requests were actually made in shuffled order, and no latency savings were measured."
)
import csv

with open("arithmetic.csv") as f:
    arithmetic = list(csv.DictReader(f))
R.append(r"\subsection{A shared OCR error and an exploratory arithmetic veto}")
R.append(
    r"In ledger 0726, OCR turned 5491.82 into \texttt{\$491.82}. Gemma returned 491.82, 552.74, 552.74 and 491.82. Qwen returned the same four values on this document. Both sequences pass the cycle and the anchor. This was the only incorrect Qwen cycle acceptance in OCR. The observed current sales, fees and refunds survived OCR, however, so $5537.13-6.97-38.34=5491.82$ contradicts the parsed payout. In ledger 0761 a different failure realizes the reversal in our proof: the answers alternate between 982.90 and 3447.35 in the wrong phase. The header anchor rejects that case."
)
R.append(
    r"After inspecting Gemma errors, before inspecting Qwen test replies, we added a veto requiring unique gross sales, total fees, refunds and net rows with two readable amounts each, and exact reconciliation in the current column. It only rejects. This is a post hoc analysis. Qwen shares source documents, so it provides a new model check rather than a fresh document sample. A coherent reversal still balances. A damaged auxiliary row can now force review even when the payout is correct."
)


def arithrows():
    for i, n in enumerate(names):
        for x in arithmetic:
            if x["view"] == "ocr" and x["model"] == MODELS[i]:
                yield [
                    n,
                    x["gate"],
                    x["initial"],
                    x["wrong_before"],
                    x["accepted"],
                    x["wrong"],
                    int(x["initial"])
                    - int(x["wrong_before"])
                    - int(x["accepted"])
                    + int(x["wrong"]),
                ]


table(
    r"Model & Rule & $A$ & $W$ & $A^{\prime}$ & $W^{\prime}$ & Correct lost",
    "llrrrrr",
    arithrows(),
    r"OCR acceptance and errors before and after (prime) the arithmetic veto. The last column counts additional correct cases sent to review.",
)
R.append(
    r"\paragraph{Decision boundary.} An organization that manually resolves all abstentions can compare rules using $L=c_e W+c_r(N-A)+c_q Nq$, where $q$ is the number of queries per case and the three costs price errors, review and inference. The counts support this calculation without assuming a universal cost ratio. They do not measure human review accuracy."
)
Path("results.tex").write_text(
    "\n\n".join(R)
    .replace("’", "'")
    .replace("\\toprule\n\n", "\\toprule\n")
    .replace("\\\\\n\n", "\\\\\n")
    .replace("\\midrule\n\n", "\\midrule\n")
)
