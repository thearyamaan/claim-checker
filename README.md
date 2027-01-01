# Claim checker

Which kinds of unsupported scientific claim can a computer catch by itself, and which still need a person? On 40 claims about battery ageing, a small language model caught 19 of the 20 unsupported ones, but it also flagged 6 of the 20 supported ones, so a person still has to check what it flags.

**Try it:** [battery-claim-checker.streamlit.app](https://battery-claim-checker.streamlit.app) (it may take a minute to wake up)

![Grid of unsupported claims caught by each check, with false alarms underneath](figures/caught.png)

The numbers check catches only wrong numbers. The words check catches a lot because it flags nearly everything. The language model is the only one that catches all four kinds without doing that.

This is a small pilot. Checking claims automatically is an established research topic, and [SciFact](https://arxiv.org/abs/2004.14974) is the closest work.

## The idea

Supported means the source says so. Each claim is paired with one abstract, and that abstract is the only evidence. A claim can be true and still be unsupported. Take this invented abstract:

> Cells stored at 45 °C lost 12% of their capacity in one year, compared with 4% at 25 °C. The cells were not charged or discharged during the test.

| Claim | Kind |
|---|---|
| Storing the cells at the higher temperature made them lose capacity faster. | Supported |
| The cells stored at 45 °C lost 21% of their capacity. | Wrong number |
| The cells kept at 25 °C lost more capacity than those at 45 °C. | Wrong direction |
| Heat ruins every type of battery within a year. | Exaggeration |
| Fast charging also reduced the capacity of the cells. | Not mentioned |

Three checks look for these:

- **Numbers** flags a claim with a number that the abstract doesn't have.
- **Words** flags a claim if less than 77.5% of its main words are in the abstract.
- **Language model** flags a claim if no single sentence in the abstract leads to it, according to [nli-deberta-v3-small](https://huggingface.co/cross-encoder/nli-deberta-v3-small). It reads one sentence at a time because [SummaC](https://aclanthology.org/2022.tacl-1.10) found that works better.

## The claims

- **Test:** 40 claims from 10 arXiv abstracts, 20 supported and 20 not, with 5 of each unsupported kind. Supported claims are reworded, not copied. Each unsupported claim changes one thing.
- **Practice:** 8 claims from 2 other abstracts, used to find bugs and choose the words cutoff.
- **Second opinion:** before the test, Ishana Sahoo labelled all 40 test claims, seeing only the abstracts and claims. [Her labels](data/friend_labels.csv) match on 36 of 40 (Cohen's kappa 0.80). No claim or label was changed afterwards.

The four differences are three wrong direction claims (15, 28 and 35) and one exaggeration (4), whose wording is open to two readings. The language model flagged all four.

## Results

| Check | Caught, of 20 | False alarms, of 20 | Right overall, of 40 |
|---|---|---|---|
| Numbers | 5 | 0 | 25 |
| Words | 17 | 18 | 19 |
| Language model | 19 | 6 | 33 |
| Flagging nothing | 0 | 0 | 20 |

With so few claims, the language model's true catch rate could be anywhere from about 76% to 99%, and its false alarm rate from about 15% to 52%.

**The guess.** The [guess](GUESS.md) was right that the language model would catch the most (it said 18). It was wrong that wrong direction would be hardest: the language model caught all five. It was furthest out on the words check, expecting 6 false alarms.

**Three mistakes** (the [notebook](experiment.ipynb) lists them all)

- **Language model, claim 22, false alarm.** The abstract sentence says "Gr", which another sentence defines as graphite. Reading one sentence at a time, the model couldn't connect them. With "graphite" written out, it accepts the claim.
- **Language model, claim 11, missed.** The abstract says a loss of "over 22%" and the claim says "above 32%". The model accepts 32% but rejects 62%, so it lets a nearby number through. The numbers check caught this one.
- **Words, claim 38, false alarm.** "The older a group of cells gets, the more its members differ from one another" is a fair rewording, but shares only 1 main word in 9 with the abstract.

Flagging a claim when either the numbers check or the language model does would have caught all 20, with the same 6 false alarms. That was noticed after the test, so it needs new claims to confirm it.

## Limits

- 40 claims, one topic, and abstracts only. With 5 claims of each kind, the grid is a hint.
- The claims were all written for this test, so they may not be like the mistakes people make in real papers.
- One person, who knows me, gave the second opinion.
- The numbers check reads digits only, not words such as "three".

## How to run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
jupyter notebook experiment.ipynb
```

To run the [website](https://battery-claim-checker.streamlit.app) on your own computer, use `streamlit run app.py`:

![The page, showing the three checks' answers and the closest sentence highlighted](figures/page.png)

The first run downloads the language model (568 MB). [results.csv](results.csv) has all 120 answers, and [abstracts.csv](data/abstracts.csv) links to every paper. The abstracts are arXiv metadata, which is [CC0](https://info.arxiv.org/help/api/tou.html); only broken symbols were cleaned up.
