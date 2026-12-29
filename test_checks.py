"""Run with: pytest

The tests of your own data are skipped until the files in data/ are filled in.
"""
from pathlib import Path

import pandas as pd
import pytest

from checks import (LABELS, find_numbers, load_claims, load_model, model_check,
                    numbers_check, run_checks, split_sentences, words_check)

DATA = Path(__file__).parent / "data"
UNSUPPORTED_KINDS = ["wrong number", "wrong direction", "exaggeration", "not mentioned"]

# The invented example from the README.
ABSTRACT = ("Cells stored at 45 °C lost 12% of their capacity in one year, compared with 4% at 25 °C. "
            "The cells were not charged or discharged during the test.")
SUPPORTED = "Storing the cells at the higher temperature made them lose capacity faster."
WRONG_NUMBER = "The cells stored at 45 °C lost 21% of their capacity."
WRONG_DIRECTION = "The cells kept at 25 °C lost more capacity than those at 45 °C."
EXAGGERATION = "Heat ruins every type of battery within a year."
NOT_MENTIONED = "Fast charging also reduced the capacity of the cells."


# Step 1: loading the claims

def write_example(folder, papers):
    pd.DataFrame({"paper": papers, "abstract": ABSTRACT}).to_csv(folder / "abstracts.csv", index=False)
    pd.DataFrame({"id": [1, 2], "paper": ["B", "A"], "claim": [SUPPORTED, WRONG_NUMBER]}).to_csv(
        folder / "claims.csv", index=False)
    return folder / "claims.csv"


def test_each_claim_gets_its_abstract(tmp_path):
    claims = load_claims(write_example(tmp_path, ["A", "B"]))
    assert list(claims["id"]) == [1, 2]
    assert (claims["abstract"] == ABSTRACT).all()


def test_missing_abstract_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="B"):
        load_claims(write_example(tmp_path, ["A"]))


def load_or_skip(name):
    if pd.read_csv(DATA / name).empty:
        pytest.skip(f"data/{name} has no claims yet")
    return load_claims(DATA / name)


@pytest.mark.parametrize("name, papers, each_kind", [("claims.csv", 10, 5), ("practice.csv", 2, 1)])
def test_claims_are_balanced(name, papers, each_kind):
    claims = load_or_skip(name)
    assert len(claims) == papers * 4
    assert claims["paper"].nunique() == papers
    assert (claims.groupby("paper")["supported"].value_counts() == 2).all()
    assert ((claims["supported"] == "yes") == (claims["kind"] == "supported")).all()
    kinds = claims.loc[claims["supported"] == "no", "kind"].value_counts().to_dict()
    assert kinds == {kind: each_kind for kind in UNSUPPORTED_KINDS}


def test_enough_supported_claims_have_numbers():
    claims = load_or_skip("claims.csv")
    supported = claims.loc[claims["supported"] == "yes", "claim"]
    assert sum(bool(find_numbers(claim)) for claim in supported) >= 8


def test_practice_papers_are_not_in_the_test():
    assert not set(load_or_skip("claims.csv")["paper"]) & set(load_or_skip("practice.csv")["paper"])


def test_abstracts_are_plain_text():
    """LaTeX code confuses the checks: LiC$_6$ would be read as the number 6. Write LiC6 instead."""
    abstracts = pd.read_csv(DATA / "abstracts.csv", encoding="utf-8-sig")
    if abstracts.empty:
        pytest.skip("data/abstracts.csv has no abstracts yet")
    has_latex = abstracts["abstract"].str.contains(r"[$\\]")
    assert list(abstracts.loc[has_latex, "paper"]) == []


# Step 2: numbers

@pytest.mark.parametrize("claim, missing", [
    (SUPPORTED, []), (WRONG_NUMBER, ["21"]), (WRONG_DIRECTION, []), (EXAGGERATION, []), (NOT_MENTIONED, []),
])
def test_numbers_check_flags_only_the_wrong_number(claim, missing):
    assert numbers_check(claim, ABSTRACT) == missing


@pytest.mark.parametrize("text, numbers", [
    ("after 1,000 cycles", ["1,000"]),
    ("between 3.6 V and 4.2 V.", ["3.6", "4.2"]),
    ("at 25-50 °C", ["25", "50"]),
    ("charged at C/3 and 1C", ["3", "1"]),
    ("NMC811, NMC-811, LiFePO4 and LiNi0.8Mn0.1Co0.1O2 cells", []),
])
def test_find_numbers(text, numbers):
    assert find_numbers(text) == numbers


def test_same_number_written_differently():
    assert numbers_check("It lasted 1,000 cycles at 2.0 A.", "It lasted 1000 cycles at 2 A.") == []


# Step 3: words

def test_copied_sentence_shares_every_word():
    assert words_check(split_sentences(ABSTRACT)[0], ABSTRACT) == 1


def test_words_check_is_fooled_by_the_example():
    assert words_check(WRONG_NUMBER, ABSTRACT) == 1
    assert words_check(SUPPORTED, ABSTRACT) == pytest.approx(2 / 7)


# Step 4: language model

def test_split_keeps_decimals_together():
    assert split_sentences("Cells sat at 3.6 V.\nThey aged.") == ["Cells sat at 3.6 V.", "They aged."]


def test_split_ignores_abbreviations():
    assert split_sentences("We compare 25 °C vs. room temperature.") == ["We compare 25 °C vs. room temperature."]


def test_label_order_matches_the_model():
    names = load_model().model.config.id2label
    assert [names[i].lower() for i in range(3)] == LABELS


def test_sentence_supports_itself():
    sentence = split_sentences(ABSTRACT)[0]
    result = model_check(sentence, ABSTRACT)
    assert not result["flagged"]
    assert result["sentence"] == sentence


# Step 5: all three on the practice claims

def test_every_check_answers_every_practice_claim():
    answers = run_checks(load_or_skip("practice.csv"))
    assert len(answers) == 8 * 3
    assert (answers.groupby("id")["check"].nunique() == 3).all()
    assert answers["flagged"].isin([True, False]).all()


# The page

def test_page_gives_reasons_and_never_says_false():
    from streamlit.testing.v1 import AppTest
    page = AppTest.from_file("app.py", default_timeout=60).run()
    page.button[0].click().run()
    assert not page.exception
    text = " ".join(part.value for part in [*page.markdown, *page.warning, *page.success, *page.caption])
    assert "21 isn’t in the source." in text
    assert "No support found in this text" in text
    assert "false" not in text.lower()
