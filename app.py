"""A page to try the checks on your own text, and to see how often they are wrong.

Run with: streamlit run app.py
"""
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from checks import WORDS_CUTOFF, find_numbers, model_check, numbers_check, split_sentences, words_check
from round2 import add_pair, table

ROOT = Path(__file__).parent
EXAMPLE_SOURCE = ("Cells stored at 45 °C lost 12% of their capacity in one year, compared with 4% at 25 °C. "
                  "The cells were not charged or discharged during the test.")
EXAMPLE_CLAIM = "The cells stored at 45 °C lost 21% of their capacity."
MISTAKES = {  # the button, where the claim is saved, its number there, and what went wrong
    "A wrong number it accepted": ("", 11, "The source says over 22%, and the claim says above 32%. The language model accepts that. "
                                           "The numbers check catches it, so the claim is still flagged."),
    "A good claim it rejected": ("", 22, "The source calls graphite “Gr”. It explains that in another sentence, but the language model reads "
                                         "one sentence at a time, so it doesn't know."),
    "Fair words it didn't recognise": ("", 38, "This is a fair way to say it, but only 1 of its 9 main words is in the source. "
                                               "The language model doesn't accept it either."),
    "A mistake a chatbot made": ("round2", 26, "Every check missed this one. The source says such polymers are “generally seen as” helpful, "
                                               "but ends by saying they can sometimes harm the cell."),
}


@st.cache_data
def load_mistakes():
    """Return the four examples with their sources, word for word from the files the tests used."""
    found = {}
    for button, (folder, number, reason) in MISTAKES.items():
        claims = pd.read_csv(ROOT / "data" / folder / ("facts.csv" if folder else "claims.csv")).rename(columns={"fact": "claim"})
        claim = claims.set_index("id").loc[number]
        paper = pd.read_csv(ROOT / "data" / folder / "abstracts.csv").set_index("paper").loc[claim["paper"]]
        found[button] = {"source": paper["abstract"], "claim": claim["claim"], "reason": reason, "title": paper["title"], "link": paper["link"]}
    return found


@st.cache_data
def records():
    """Return how each method did in the three tests, counted from the saved answers."""
    first, second = add_pair(pd.read_csv(ROOT / "results.csv")), pd.read_csv(ROOT / "results_round2.csv")
    tests = {"40 claims I wrote": first, "40 more, as a fresh test": second[second["set"] == "new claims"],
             "191 facts from two chatbots": second[second["set"] == "chatbots' facts"]}
    return {name: table(answers)[["Caught", "False alarms"]] for name, answers in tests.items()}


def fill(example):
    st.session_state.update(source=example["source"], claim=example["claim"], run=True)


def show_check(place, name, flagged, reason):
    place.markdown(f"**{name}**")
    if flagged:
        place.warning("Flagged")
    else:
        place.success("Nothing flagged")
    place.write(reason)


def check(source, claim):
    """Show the answer, then what each check says and the sentence the language model matched."""
    with st.spinner("Checking. The first time takes longer, because the language model has to load."):
        missing = list(dict.fromkeys(numbers_check(claim, source)))  # each number once
        share = words_check(claim, source)
        model = model_check(claim, source)

    st.subheader("Answer")
    if missing or model["flagged"]:
        st.warning("**Flagged.** No support found in this text. Read the source yourself before you trust the claim.")
    else:
        st.success("**Nothing flagged.** That doesn't prove the source supports it.")
    st.write("A claim is flagged if the numbers check or the language model finds a problem.")
    for example in load_mistakes().values():
        if (source, claim) == (example["source"], example["claim"]):
            st.info(f"{example['reason']}\n\nSource: [{example['title']}]({example['link']})")

    numbers, language, words = st.columns(3)
    if missing:
        reason = f"{', '.join(missing)} {'isn’t' if len(missing) == 1 else 'aren’t'} in the source."
    elif find_numbers(claim):
        reason = "Every number in the claim is in the source."
    else:
        reason = "The claim has no numbers to check."
    show_check(numbers, "Numbers", bool(missing), reason)
    show_check(language, "Language model", model["flagged"],
               "The model found no sentence that supports the claim." if model["flagged"]
               else "The model thinks the highlighted sentence supports the claim.")
    show_check(words, "Words (not counted)", share < WORDS_CUTOFF,
               f"{share:.0%} of the claim's main words are in the source. Below {WORDS_CUTOFF:.1%} is flagged, "
               "which happens to most good claims, so it isn't part of the answer.")

    st.markdown("**Closest sentence**")
    st.write("The language model's best match is highlighted, so you can judge for yourself.")
    st.html("<p>" + " ".join(
        f'<mark style="background:#ffe08a;color:#191919">{escape(sentence)}</mark>'
        if sentence == model["sentence"] else escape(sentence)
        for sentence in split_sentences(source)) + "</p>")


def show_record():
    st.subheader("How often is this page wrong?")
    st.write("I tested it three times, always on battery ageing.")
    tests = records()
    st.table(pd.DataFrame({name: record.loc["The pair"] for name, record in tests.items()}).T.rename(
        columns={"Caught": "Unsupported, and flagged", "False alarms": "Supported, but flagged anyway"}))
    st.write("It catches the mistakes I planted. It misses a quarter of the mistakes chatbots really made, and it flags more than "
             "a third of their good sentences.")
    with st.expander("The record of each check"):
        for name, record in tests.items():
            st.markdown(f"**{name}**")
            st.table(record.rename(index={"The pair": "Answer on this page"}))
        st.write("In the first test I worked out the page's answer afterwards, by putting two checks together. The second test was there to "
                 "see if that holds up on new claims.")


st.set_page_config(page_title="Claim checker", page_icon="🔎")
st.title("Claim checker")
st.write("Does a source support a claim? Paste both, and automatic checks look for problems. "
         "They only read the text you paste, so a claim can be true and still have no support here.")

st.session_state.setdefault("source", EXAMPLE_SOURCE)
st.session_state.setdefault("claim", EXAMPLE_CLAIM)
with st.form("claim_form"):
    source = st.text_area("Source, such as a paper's abstract", key="source", height=180, max_chars=5000)
    claim = st.text_area("Claim, in one sentence", key="claim", height=80, max_chars=500)
    pressed = st.form_submit_button("Check the claim", type="primary")

st.caption("Or try one that it got wrong:")
with st.container(horizontal=True):
    for button, example in load_mistakes().items():
        st.button(button, on_click=fill, args=(example,))
pressed = st.session_state.pop("run", False) or pressed

if pressed and not (source.strip() and claim.strip()):
    st.info("Fill in both boxes first.")
elif pressed:
    check(source, claim)

show_record()

st.divider()
st.write("Thank you to Ishana Sahoo, who gave the second opinion in both rounds. She labelled all 80 claims and 50 of the chatbots' facts "
         "without seeing my answers. Without her, there would be no way to know whether anyone else reads these claims the way I do.")
st.write("[Code and full results](https://github.com/thearyamaan/claim-checker) · "
         "[Battery co-pilot](https://battery-copilot.streamlit.app) · "
         "[Balls in boxes](https://thearyamaan.github.io/box-ball-solitons/) · "
         "[Aryamaan Upadhyay](https://aryamaanupadhyay.vercel.app)")
