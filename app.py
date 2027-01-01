"""A page to try the three checks on your own text.

Run with: streamlit run app.py
"""
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from checks import (WORDS_CUTOFF, find_numbers, model_check, numbers_check, split_sentences,
                    words_check)

EXAMPLE_SOURCE = ("Cells stored at 45 °C lost 12% of their capacity in one year, compared with 4% at 25 °C. "
                  "The cells were not charged or discharged during the test.")
EXAMPLE_CLAIM = "The cells stored at 45 °C lost 21% of their capacity."


def show_answer(place, name, flagged, reason):
    place.subheader(name)
    if flagged:
        place.warning("No support found in this text")
    else:
        place.success("Nothing flagged")
    place.write(reason)


def test_results():
    """One line on how the checks did in the real test, counted from results.csv."""
    results = pd.read_csv(Path(__file__).parent / "results.csv")
    flagged = results[results["flagged"]].groupby(["check", "supported"]).size()
    counts = [f"{name} {flagged.get((check, 'no'), 0)} and {flagged.get((check, 'yes'), 0)}"
              for check, name in [("numbers", "numbers"), ("words", "words"), ("model", "language model")]]
    return ("**These checks make mistakes.** In a test on 20 unsupported and 20 supported claims, they flagged: "
            + ", ".join(counts) + ".")


st.set_page_config(page_title="Claim checker", page_icon="🔎")
st.title("Claim checker")
st.write("Does a source support a claim? Paste both, and three automatic checks look for problems. "
         "They only read the text you paste, so a claim can be true and still have no support here.")

with st.form("claim"):
    source = st.text_area("Source, such as a paper's abstract", EXAMPLE_SOURCE, height=180, max_chars=5000)
    claim = st.text_area("Claim, in one sentence", EXAMPLE_CLAIM, height=80, max_chars=500)
    pressed = st.form_submit_button("Check the claim", type="primary")

if pressed and not (source.strip() and claim.strip()):
    st.info("Fill in both boxes first.")
elif pressed:
    with st.spinner("Checking. The first time takes longer, because the language model has to load."):
        missing = list(dict.fromkeys(numbers_check(claim, source)))  # each number once
        share = words_check(claim, source)
        model = model_check(claim, source)

    numbers, words, language = st.columns(3)
    if missing:
        reason = f"{', '.join(missing)} {'isn’t' if len(missing) == 1 else 'aren’t'} in the source."
    elif find_numbers(claim):
        reason = "Every number in the claim is in the source."
    else:
        reason = "The claim has no numbers to check."
    show_answer(numbers, "Numbers", bool(missing), reason)
    show_answer(words, "Words", share < WORDS_CUTOFF,
                f"{share:.0%} of the claim's main words are in the source. Below {WORDS_CUTOFF:.1%} is flagged.")
    show_answer(language, "Language model", model["flagged"],
                "The model found no sentence that supports the claim." if model["flagged"]
                else "The model thinks the highlighted sentence supports the claim.")

    st.subheader("Closest sentence")
    st.write("The language model's best match is highlighted, so you can judge for yourself.")
    st.html("<p>" + " ".join(
        f'<mark style="background:#ffe08a;color:#191919">{escape(sentence)}</mark>'
        if sentence == model["sentence"] else escape(sentence)
        for sentence in split_sentences(source)) + "</p>")

st.caption(test_results())
