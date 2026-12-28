"""Three checks for scientific claims that their source abstract doesn't support.

Supported means the abstract says so. A claim can be true and still be unsupported.
"""
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

MODEL_NAME = "cross-encoder/nli-deberta-v3-small"
LABELS = ["contradiction", "entailment", "neutral"]  # the order the model gives its scores in

# Flag a claim if a smaller share of its words than this is in the abstract. Chosen on the 8 practice
# claims, where it gets 5 right. A cutoff of 0.845 also gets 5, but with one more false alarm.
WORDS_CUTOFF = 0.775

# Common words that say nothing about whether a claim is supported.
# "not", "no", "all", "more" and "less" are missing on purpose: they change what a claim says.
COMMON_WORDS = set("""
    a an the this that these those it its they them their we our
    of in on at to from by for with within between during after before over under into
    and or but as than then so if when while which who what where how
    is are was were be been being has have had do does did
    can could may might will would should made make makes also
""".split())


def load_claims(path):
    """Read a claims file and add each claim's abstract, from abstracts.csv in the same folder."""
    path = Path(path)
    claims = pd.read_csv(path, encoding="utf-8-sig")
    abstracts = pd.read_csv(path.parent / "abstracts.csv", encoding="utf-8-sig")
    joined = claims.merge(abstracts, on="paper", how="left", validate="many_to_one")
    missing = joined.loc[joined["abstract"].isna(), "paper"].unique()
    if len(missing):
        raise ValueError(f"No abstract for paper: {', '.join(map(str, missing))}")
    return joined


def find_numbers(text):
    """List the numbers written in digits, leaving out names such as NMC811 or LiFePO4."""
    text = re.sub(r"\b[A-Za-z]+-?\d[\w.]*", " ", text)
    return re.findall(r"\d{1,3}(?:,\d{3})+(?!\d)(?:\.\d+)?|\d+(?:\.\d+)?", text)


def numbers_check(claim, abstract):
    """Return the claim's numbers that are missing from the abstract. Any at all is a flag."""
    def value(number):
        return float(number.replace(",", ""))  # so 1,000 equals 1000, and 2.0 equals 2

    in_abstract = {value(n) for n in find_numbers(abstract)}
    return [n for n in find_numbers(claim) if value(n) not in in_abstract]


def main_words(text):
    """The different words in a text, without common words, numbers or single letters."""
    return set(re.findall(r"[a-z]{2,}", text.lower())) - COMMON_WORDS


def words_check(claim, abstract):
    """Return the share of the claim's main words that appear in the abstract, from 0 to 1."""
    words = main_words(claim)
    if not words:
        return 0.0
    return len(words & main_words(abstract)) / len(words)


def split_sentences(text):
    """Split at a full stop followed by a space, so that 3.6 V stays together.

    A small letter after the space means an abbreviation such as "vs.", so don't split there.
    """
    return re.split(r"(?<=\.) (?![a-z])", " ".join(text.split()))


@lru_cache(maxsize=1)
def load_model():
    """Load the language model once. The first time ever, this downloads it."""
    from sentence_transformers import CrossEncoder  # slow to import, so only when needed
    return CrossEncoder(MODEL_NAME)


def model_check(claim, abstract):
    """Ask the model whether each abstract sentence leads to the claim.

    Returns flagged (True if "entailment" is no sentence's top label), the closest
    sentence (the one with the highest entailment score) and that score, from 0 to 1.
    """
    sentences = split_sentences(abstract)
    pairs = [(sentence, claim) for sentence in sentences]  # abstract first, claim second
    scores = load_model().predict(pairs, apply_softmax=True, show_progress_bar=False)

    entailment = LABELS.index("entailment")
    flagged = not (scores.argmax(axis=1) == entailment).any()
    closest = scores[:, entailment].argmax()
    return {
        "flagged": bool(flagged),
        "sentence": sentences[closest],
        "score": float(scores[closest, entailment]),
    }


def run_checks(claims):
    """Run all three checks on every claim. Returns a table with one row per claim and check.

    "detail" is the reason: the missing numbers, the share of words, or the closest sentence's score.
    """
    rows = []
    for c in claims.itertuples():
        missing = numbers_check(c.claim, c.abstract)
        share = words_check(c.claim, c.abstract)
        model = model_check(c.claim, c.abstract)
        for check, flagged, detail, sentence in [
            ("numbers", bool(missing), " ".join(missing), ""),
            ("words", share < WORDS_CUTOFF, round(share, 3), ""),
            ("model", model["flagged"], round(model["score"], 3), model["sentence"]),
        ]:
            rows.append({"id": c.id, "paper": c.paper, "supported": c.supported, "kind": c.kind,
                         "check": check, "flagged": flagged, "detail": detail, "sentence": sentence})
    return pd.DataFrame(rows)
