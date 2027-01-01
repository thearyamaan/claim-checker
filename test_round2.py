import pandas as pd

from round2 import ROUND2, add_pair, load_facts, table


def round_one():
    return pd.read_csv("results.csv")


def test_the_pair_flags_when_either_check_does():
    answers = add_pair(round_one()).pivot(index="id", columns="check", values="flagged")
    assert len(answers) == 40 and (answers["pair"] == (answers["numbers"] | answers["model"])).all()


def test_the_table_gives_round_ones_known_results():
    found = table(add_pair(round_one()))
    assert list(found["Caught"]) == ["5 of 20", "17 of 20", "19 of 20", "20 of 20"]
    assert list(found["False alarms"]) == ["0 of 20", "18 of 20", "6 of 20", "6 of 20"]


def test_every_fact_has_a_label_and_every_no_has_a_kind():
    facts = load_facts()
    assert len(facts) == 191 and facts["id"].is_unique and facts["abstract"].notna().all()
    assert set(facts["supported"]) == {"yes", "no"} and facts["kind"].notna().all()
    assert (facts["kind"] == facts["kind"].str.lower()).all()


def test_the_second_labeller_answered_everything():
    for name, rows, ids in (("claims_second.csv", 40, "claims.csv"), ("facts_second.csv", 50, "facts.csv")):
        second = pd.read_csv(ROUND2 / name)
        assert len(second) == rows and set(second["supported"]) == {"yes", "no"}
        assert set(second["id"]) <= set(pd.read_csv(ROUND2 / ids)["id"])
