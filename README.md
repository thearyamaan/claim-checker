# Claim checker

Which kinds of unsupported scientific claim can a computer catch by itself, and which still need a person?

This is a small pilot on battery ageing. Checking claims automatically is an established research topic; [SciFact](https://arxiv.org/abs/2004.14974) is the closest work.

**Status:** the claims and the [guess](GUESS.md) are written. The test has not been run, so there are no results yet.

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
- A second person has not labelled the claims yet.
