from collections import Counter

from label_sheet import SMALL, copied, make_page, mixed, read, second_labeller, sentences

ABSTRACT = "Cells stored at 45 °C lost 12 percent of their capacity in one year. The cells were not charged."


def test_summaries_are_split_into_sentences_without_their_numbers():
    assert sentences("1. The cells lost 1.5% at 45 °C. None were charged.\n2. Heat matters.") == [
        "The cells lost 1.5% at 45 °C.", "None were charged.", "Heat matters."]


def test_only_word_for_word_sentences_count_as_copied():
    assert copied("Cells stored at 45 °C lost 12% of their capacity in one year.", ABSTRACT)
    assert not copied("Cells stored at 45 °C lost 21% of their capacity in one year.", ABSTRACT)
    assert not copied("Cells stored at 5 °C lost 12% of their capacity in one year.", ABSTRACT)


def test_every_sentence_that_was_not_copied_has_a_fact():
    texts = {row["paper"]: row["abstract"] for row in read("abstracts.csv")}
    wanted = {(row["paper"], number) for row in read("summaries_small.csv") + read("summaries_strong.csv")
              for number, sentence in enumerate(sentences(row["summary"]), start=1) if not copied(sentence, texts[row["paper"]])}
    assert {(row["paper"], int(row["sentence"])) for row in read("facts.csv")} == wanted


def test_the_second_labeller_gets_whole_summaries():
    facts = [fact for fact in read("facts.csv") if fact["model"] == SMALL]
    chosen = second_labeller(facts)
    papers = {fact["paper"] for fact in chosen}
    assert len(chosen) >= 50
    assert len(chosen) == sum(fact["paper"] in papers for fact in facts)
    assert chosen == second_labeller(facts)


def test_the_page_shows_everything_and_gives_nothing_away():
    rows = [{"id": 7, "paper": "S01", "text": "Heat <b> ages cells."}]
    page = make_page(rows, {"S01": ABSTRACT}, "statement", "answers")
    assert ABSTRACT in page and "Heat &lt;b&gt; ages cells." in page and 'data-id="7"' in page
    assert "S01" not in page and "NOUN" not in page and "checked>" not in page


def test_the_claims_have_the_planned_mix():
    claims = read("claims.csv")
    kinds = Counter(claim["kind"] for claim in claims)
    assert kinds == {"supported": 20, "wrong number": 5, "wrong direction": 5, "exaggeration": 5, "not mentioned": 5}
    assert all((claim["supported"] == "yes") == (claim["kind"] == "supported") for claim in claims)
    for paper in {claim["paper"] for claim in claims}:
        assert Counter(claim["supported"] for claim in claims if claim["paper"] == paper) == {"yes": 2, "no": 2}


def test_the_claims_page_shows_no_labels_or_notes():
    texts = {row["paper"]: row["abstract"] for row in read("abstracts.csv")}
    claims = [dict(row, text=row["claim"]) for row in read("claims.csv")]
    page = make_page(claims, texts, "claim", "claims_second")
    assert page.count("<fieldset") == 40 and page.count("<blockquote>") == 10
    assert not any(claim["note"] in page or claim["paper"] in page for claim in claims)
    assert not any(kind in page for kind in ("wrong number", "wrong direction", "exaggeration", "not mentioned"))


def test_every_fact_is_on_the_first_page_once_with_the_models_mixed():
    facts = read("facts.csv")
    shown = mixed(facts)
    assert sorted(fact["id"] for fact in shown) == sorted(fact["id"] for fact in facts)
    models = [fact["model"] for fact in shown]
    assert len(set(models)) == 2 and sum(a != b for a, b in zip(models, models[1:])) > 5
    texts = {row["paper"]: row["abstract"] for row in read("abstracts.csv")}
    page = make_page([dict(fact, text=fact["fact"]) for fact in shown], texts, "statement", "facts_first")
    assert not any(name in page.lower() for name in ("qwen", "gemini"))
