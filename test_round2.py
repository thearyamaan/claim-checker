import pandas as pd
import pytest

from checks import LABELS, load_model, model_check, split_sentences
from round2 import ROUND2, add_pair, both_agree, load_facts, table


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


def test_the_readme_matches_the_saved_answers():
    readme = (ROUND2.parent.parent / "README.md").read_text(encoding="utf-8").replace("**", "")
    answers = pd.read_csv("results_round2.csv")
    new, real = [answers[answers["set"] == name] for name in ("new claims", "chatbots' facts")]
    for name, a, b in zip(table(new).index, table(new).itertuples(), table(real).itertuples()):
        assert f"| {name} | {a.Caught} | {a[3]} | {b.Caught} | {b[3]} |" in readme
    pair = real[(real["check"] == "pair") & (real["supported"] == "no")]
    four = ["exaggeration", "not mentioned", "wrong direction", "wrong number"]
    for kind, rows in pair.groupby(pair["kind"].where(pair["kind"].isin(four), "something else")):
        assert f"| {kind.capitalize()} | {len(rows)} | {rows['flagged'].sum()} |" in readme
    both = table(both_agree(new, "claims_second.csv")).loc["The pair"]
    assert f"caught all {both['Caught'].split()[0]} unsupported claims and flagged {both['False alarms'].replace('of', 'of the')} supported ones" in readme


def test_what_the_limits_say_about_the_facts():
    readme = (ROUND2.parent.parent / "README.md").read_text(encoding="utf-8")
    facts, second = load_facts().set_index("id"), pd.read_csv(ROUND2 / "facts_second.csv")["id"]
    assert len(second) == 50 and facts.loc[second, "model"].str.startswith("Qwen").all()
    gemini = facts[facts["model"].str.startswith("gemini")]
    assert f"{len(facts) - 50} of the {len(facts)} facts have only my label. That includes all {len(gemini)} of Gemini's" in readme
    assert f"{(gemini['supported'] == 'no').sum()} of the {(facts['supported'] == 'no').sum()} real mistakes are Gemini's" in readme
    assert facts.kind[25] == "wrong number" and "320 mAh/g" in facts.claim[25] and "320 mAh/g" in facts.abstract[25]
    answers = pd.read_csv("results_round2.csv").query("set == \"chatbots' facts\"")
    pair = table(answers.assign(supported=answers["supported"].where(answers["id"] != 25, "yes"))).loc["The pair"]
    assert f"caught {pair['Caught']} real mistakes and flagged {pair['False alarms']} good facts" in readme


ABSTRACTS = pd.read_csv(ROUND2 / "abstracts.csv").set_index("paper")["abstract"]


@pytest.mark.parametrize("paper, claim, flagged", [
    ("S26", "Larger particles may generate wide tensile zones that potentially shatter the structure.", False),
    ("S26", "Smaller particles generate wide tensile zones that completely shatter the structure.", True),
    ("S18", "The study demonstrates that ultrasonic speed decreases with the capacity degradation of an LFP prismatic cell.", False),
    ("S18", "Ultrasonic speed decreases with battery capacity degradation.", False),
    ("S22", "The strategy was validated using one year of historical data from 14 standalone systems in Nigeria.", False),
    ("S22", "The strategy was validated using one year of historical data from 14 standalone solar installations in Nigeria.", True),
    ("S22", "The strategy was validated using one year of field data from 14 standalone systems in Nigeria.", True),
])
def test_what_the_readme_says_about_changed_sentences(paper, claim, flagged):
    assert model_check(claim, ABSTRACTS[paper])["flagged"] == flagged


def test_fact_26_matches_an_early_sentence_and_contradicts_the_last():
    sentences = split_sentences(ABSTRACTS["S08"])
    claim = "The addition of a redox-active conductive polymer improves cell performance."
    scores = load_model().predict([(sentence, claim) for sentence in sentences], apply_softmax=True, show_progress_bar=False)
    assert [LABELS[i] for i in scores.argmax(axis=1)].index("entailment") == 1
    assert LABELS[scores[-1].argmax()] == "contradiction"


def test_the_readme_quotes_the_facts_word_for_word():
    readme, facts = (ROUND2.parent.parent / "README.md").read_text(encoding="utf-8"), load_facts().set_index("id")
    answers = pd.read_csv("results_round2.csv").query("set == \"chatbots' facts\" and check == 'pair'").set_index("id")
    for number, kind in ((178, "Missed"), (26, "Missed"), (46, "False alarm"), (162, "False alarm")):
        assert f'**{kind}, fact {number}:** "{facts.claim[number]}"' in readme
        assert answers.flagged[number] == (kind == "False alarm") == (facts.supported[number] == "yes")
