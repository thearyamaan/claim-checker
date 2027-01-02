"""The page itself: run with pytest. It uses the real checks."""
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def page():
    page = AppTest.from_file("app.py", default_timeout=120).run()
    assert not page.exception
    return page


def flagged(page, word):
    return any(word in box.value for box in page.warning)


def press(page, name):
    next(button for button in page.button if button.label == name).click()
    page.run()
    assert not page.exception
    return page


def test_the_first_example_is_flagged_for_its_number(page):
    press(page, "Check the claim")
    assert flagged(page, "Read the source yourself")
    assert any(text.value == "21 isn’t in the source." for text in page.markdown)


@pytest.mark.parametrize("button, test, number, answer, numbers, model, words", [
    ("A wrong number it accepted", "first", 11, True, True, False, True),
    ("A good claim it rejected", "first", 22, True, False, True, True),
    ("Fair words it didn't recognise", "first", 38, True, False, True, True),
    ("A mistake a chatbot made", "chatbots", 26, False, False, False, False),
])
def test_each_button_gives_the_answer_from_the_test(page, button, test, number, answer, numbers, model, words):
    press(page, button)
    assert flagged(page, "Read the source yourself") == answer
    assert len([box for box in page.warning if box.value == "Flagged"]) == numbers + model + words
    assert any(text.value == "The model thinks the highlighted sentence supports the claim." for text in page.markdown) == (not model)
    assert ["Source: [" in box.value for box in page.info] == [True]
    saved = pd.read_csv("results_round2.csv").query("set == \"chatbots' facts\"") if test == "chatbots" else pd.read_csv("results.csv")
    saved = saved[saved["id"] == number].set_index("check")["flagged"]
    assert (saved["numbers"], saved["model"], saved["words"]) == (numbers, model, words)


def test_the_record_is_the_one_in_the_readme(page):
    record = page.table[0].value
    assert record.values.tolist() == [["20 of 20", "6 of 20"], ["20 of 20", "5 of 20"], ["15 of 20", "63 of 171"]]


def test_empty_boxes_get_a_plain_message(page):
    page.text_area[1].set_value(" ")
    press(page, "Check the claim")
    assert [box.value for box in page.info] == ["Fill in both boxes first."]
