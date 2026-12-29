# Claim checker

Which kinds of unsupported scientific claim can a computer catch by itself, and which still need a person?

This is a small pilot on battery ageing. Checking claims automatically is an established research topic; [SciFact](https://arxiv.org/abs/2004.14974) is the closest work.

**Status:** the claims, the [guess](GUESS.md) and the three checks are ready. The test on the 40 claims has not been run, so there are no results yet.

## The idea

Supported means the source says so. Each claim is paired with one abstract, and that abstract is the only evidence. A claim can be true and still be unsupported.

Take this invented abstract:

> Cells stored at 45 °C lost 12% of their capacity in one year, compared with 4% at 25 °C. The cells were not charged or discharged during the test.

| Claim | Kind |
|---|---|
| Storing the cells at the higher temperature made them lose capacity faster. | Supported |
| The cells stored at 45 °C lost 21% of their capacity. | Wrong number |
| The cells kept at 25 °C lost more capacity than those at 45 °C. | Wrong direction |
| Heat ruins every type of battery within a year. | Exaggeration |
| Fast charging also reduced the capacity of the cells. | Not mentioned |

## The claims

- **Test:** 40 claims from 10 arXiv abstracts, 20 supported and 20 not, with 5 of each unsupported kind.
- **Practice:** 8 claims from 2 other abstracts, used to fix bugs and choose settings.
- Supported claims are reworded, not copied. Each unsupported claim changes one thing, and its note says what.
- The abstracts are arXiv metadata, which is [CC0](https://info.arxiv.org/help/api/tou.html). Only broken symbols were cleaned up.
- **Second opinion:** before the test, a friend labelled all 40 test claims, seeing only the abstracts and claims. [Those labels](data/friend_labels.csv) match on 36 of 40 (Cohen's kappa 0.80). Of the four misses, three are wrong direction (claims 15, 28 and 35) and one is an exaggeration (claim 4).

## The checks

- **Numbers** flags a claim with a number that the abstract doesn't have.
- **Words** flags a claim if less than 77.5% of its main words are in the abstract.
- **Language model** flags a claim if no sentence in the abstract leads to it, according to [nli-deberta-v3-small](https://huggingface.co/cross-encoder/nli-deberta-v3-small).

On the 8 practice claims they got 5, 5 and 8 right. Flagging nothing gets 4. The words cutoff was chosen on these same claims, so its 5 is flattering.

## How to run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

The first run downloads the language model (568 MB). `python friend_sheet.py` makes the page a second person uses to label the test claims.
