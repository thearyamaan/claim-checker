# Claim checker

Which kinds of unsupported scientific claim can a computer catch by itself, and which still need a person? Two checks together caught all 20 mistakes I planted in new claims about battery ageing. On sentences that two chatbots wrote, they caught 15 of 20, and flagged 63 of the 171 good ones by mistake. A person still has to check what they flag.

**Try it:** [battery-claim-checker.streamlit.app](https://battery-claim-checker.streamlit.app) (it may take a minute to wake up)

| Method | Planted mistakes caught | False alarms | Real mistakes caught | False alarms |
|---|---|---|---|---|
| Numbers | 4 of 20 | 0 of 20 | 0 of 20 | 0 of 171 |
| Words | 17 of 20 | 18 of 20 | 15 of 20 | 97 of 171 |
| Language model | 19 of 20 | 5 of 20 | 15 of 20 | 63 of 171 |
| The pair | **20 of 20** | 5 of 20 | **15 of 20** | 63 of 171 |

The pair flags a claim when either the numbers check or the language model does. Planted mistakes are in 40 claims I wrote. Real mistakes are in 191 facts from two chatbots' summaries.

This is a small pilot. Checking claims automatically is an established research topic, and [SciFact](https://arxiv.org/abs/2004.14974) is the closest work.

## The idea

Supported means the source says so. Each claim is paired with one abstract, and that abstract is the only evidence. A claim can be true and still be unsupported. Take this invented abstract:

> Cells stored at 45 °C lost 12% of their capacity in one year, compared with 4% at 25 °C. The cells were not charged or discharged during the test.

| Claim | Kind |
|---|---|
| Storing the cells at the higher temperature made them lose capacity faster. | Supported |
| The cells stored at 45 °C lost 21% of their capacity. | Wrong number |
| The cells kept at 25 °C lost more capacity than those at 45 °C. | Wrong direction |
| Heat ruins every type of battery within a year. | Exaggeration |
| Fast charging also reduced the capacity of the cells. | Not mentioned |

Three checks look for these:

- **Numbers** flags a claim with a number that the abstract doesn't have.
- **Words** flags a claim if less than 77.5% of its main words are in the abstract.
- **Language model** flags a claim if no single sentence in the abstract leads to it, according to [nli-deberta-v3-small](https://huggingface.co/cross-encoder/nli-deberta-v3-small). It reads one sentence at a time because [SummaC](https://aclanthology.org/2022.tacl-1.10) found that works better.

## Round one: 40 claims

- **Test:** 40 claims from 10 arXiv abstracts, 20 supported and 20 not, with 5 of each unsupported kind. Supported claims are reworded, not copied. Each unsupported claim changes one thing.
- **Practice:** 8 claims from 2 other abstracts, used to find bugs and choose the words cutoff.
- **Second opinion:** before the test, Ishana Sahoo labelled all 40 test claims, seeing only the abstracts and claims. [Her labels](data/friend_labels.csv) match on 36 of 40 (Cohen's kappa 0.80). No claim or label was changed afterwards.

The four differences are three wrong direction claims (15, 28 and 35) and one exaggeration (4), whose wording is open to two readings. The language model flagged all four.

### Results

![Grid of unsupported claims caught by each check, with false alarms underneath](figures/caught.png)

The numbers check catches only wrong numbers. The words check catches a lot because it flags nearly everything. The language model is the only one that catches all four kinds without doing that.

| Check | Caught, of 20 | False alarms, of 20 | Right overall, of 40 |
|---|---|---|---|
| Numbers | 5 | 0 | 25 |
| Words | 17 | 18 | 19 |
| Language model | 19 | 6 | 33 |
| Flagging nothing | 0 | 0 | 20 |

With so few claims, the language model's true catch rate could be anywhere from about 76% to 99%, and its false alarm rate from about 15% to 52%.

**The guess.** The [guess](GUESS.md) was right that the language model would catch the most (it said 18). It was wrong that wrong direction would be hardest: the language model caught all five. It was furthest out on the words check, expecting 6 false alarms.

**Three mistakes** (the [notebook](experiment.ipynb) lists them all)

- **Language model, claim 22, false alarm.** The abstract sentence says "Gr", which another sentence defines as graphite. Reading one sentence at a time, the model couldn't connect them. With "graphite" written out, it accepts the claim.
- **Language model, claim 11, missed.** The abstract says a loss of "over 22%" and the claim says "above 32%". The model accepts 32% but rejects 62%, so it lets a nearby number through. The numbers check caught this one.
- **Words, claim 38, false alarm.** "The older a group of cells gets, the more its members differ from one another" is a fair rewording, but shares only 1 main word in 9 with the abstract.

Flagging a claim when either the numbers check or the language model does would have caught all 20, with the same 6 false alarms. That was noticed after the test, so it needed new claims to confirm it.

## Round two: new claims, and real mistakes

Would that pair hold up on new claims? And would the checks still work on mistakes that a chatbot makes by itself? The checks were [frozen](https://github.com/thearyamaan/claim-checker/releases/tag/v1) first, and the [guess](GUESS_ROUND_2.md) was on GitHub before the test, which ran once.

- **New claims:** 40 more, written by hand from 10 new abstracts, with the same mix of kinds.
- **Real sentences:** Qwen2.5-1.5B, a small open model, and Gemini 3.8 Flash, a stronger chatbot, each summarised 15 other abstracts in 5 sentences, with the [same instructions](summarise.py). The sentences were split into 191 single facts. Sentences copied word for word from the abstract were left out (27 of Qwen's, none of Gemini's).
- **Labels:** I labelled every claim and fact. Ishana Sahoo labelled the 40 claims and 50 of the facts, seeing only the abstracts and the sentences.

**Did the pair hold up?** On planted mistakes, yes: it caught all 20 again, with 5 false alarms. On real sentences it added nothing. The numbers check never flagged one, so the pair did exactly as well as the language model alone. Of the 78 facts it flagged, 15 were real mistakes.

**Are real mistakes harder?** It looks that way: 15 of 20 caught, against 20 of 20. With 20 in each set, part of that gap could be luck. The true catch rate could be anywhere from about 53% to 89% on real mistakes, and from 84% to 100% on planted ones.

**What kinds are they?**

| Kind | Real mistakes | Caught by the pair |
|---|---|---|
| Exaggeration | 8 | 6 |
| Not mentioned | 7 | 7 |
| Wrong direction | 2 | 1 |
| Wrong number | 1 | 1 |
| Something else | 2 | 0 |

Two didn't fit the four kinds: one merged two terms, and one gave a number to the wrong thing.

**The stronger chatbot set off more false alarms.** The pair flagged 50 of Gemini's 90 good facts, and 13 of Qwen's 81. Gemini rewords more: its good facts share 57% of their main words with the abstract on average, and Qwen's share 85%. This was noticed after the test.

**Two misses and two false alarms**, all from the chatbots' sentences. After each reason is what happened when one thing in the sentence was changed, after the test.

- **Missed, fact 178:** "Larger particles generate wide tensile zones that completely shatter the structure." The abstract says larger particles "may" crack and "potentially" fragment, but the chatbot says they "completely shatter", and the model probably let it through because the topic words match and only the certainty changed. *Tested:* it accepts the sentence with "may" and "potentially" put back too, but flags it with "Smaller particles".
- **Missed, fact 26:** "The addition of a redox-active conductive polymer improves cell performance." The chatbot says the polymer improves performance, but the abstract only says it is "generally seen as" helpful and later says it can sometimes hurt, so the model probably matched the early sentence and missed the one at the end. *Tested:* the early sentence is the one it matched. It does score the last one as contradicting the claim, but the check only asks whether any sentence supports it.
- **False alarm, fact 46:** "The study demonstrates that ultrasonic speed decreases with battery capacity degradation." The chatbot makes the same claim as the abstract, that ultrasonic speed drops as capacity degrades, and the model may have been thrown off because the chatbot left out that the test was on an LFP prismatic cell. *Tested:* with the LFP prismatic cell named, it accepts the sentence. It also does without "The study demonstrates that", so small changes in wording can flip it.
- **False alarm, fact 162:** "The strategy was validated using one year of field data from 14 standalone solar installations in Nigeria." The one year of data, the 14 standalone systems and Nigeria all match, and the model was probably confused by the different wording, such as "solar installations" for "PV battery systems" and "field data" for "historical data". *Tested:* with "systems" and "historical data", it accepts the sentence. Changing only one of them isn't enough.

Fact 26 suggests another rule: also flag a claim when a sentence contradicts it. That was noticed after the test, so it would need new claims.

**The guess.** I was right that real mistakes would be harder to catch, and that chatbots rarely get a number plainly wrong. I expected the pair to catch 18 planted mistakes with 7 false alarms, and it did better. I was wrong that exaggeration would be the hardest kind for the language model: it caught all five.

**The labels.** Ishana and I agree on 33 of the 40 claims (Cohen's kappa 0.65). She said yes to six that I call unsupported, four exaggerations (5, 22, 28 and 36) and two wrong directions (1 and 14), and no to one that I call supported (21). On the 33 where we agree, the pair caught all 14 unsupported claims and flagged 5 of the 19 supported ones. On the 50 facts we agree on 45 (kappa 0.40, which is low partly because nearly every answer was yes). No label was changed.

## Limits

- One topic, and abstracts only. With 5 claims of each kind in each round, the counts by kind are a hint.
- There are only 20 real mistakes, from two chatbots and one set of instructions.
- Ishana's 50 facts all came from Qwen, so 141 of the 191 facts have only my label. That includes all 103 of Gemini's, and 13 of the 20 real mistakes are Gemini's.
- Fact 25 is arguable. I marked it "wrong number", but its 320 mAh/g matches the abstract. If it counted as supported, the pair would have caught 14 of 19 real mistakes and flagged 64 of 172 good facts.
- One person, who knows me, gave the second opinion.
- The numbers check reads digits only, not words such as "three".

## Thanks

**Ishana Sahoo** was the second opinion in both rounds. She labelled all 80 claims and 50 of the chatbots' facts, 130 in total, seeing only the abstracts and the sentences, never my answers. Without her, there would be no way to know whether anyone else reads these claims the way I do. Her labels did three things:

- **They tested mine.** She agreed with me on 36 of 40 claims in round one, 33 of 40 in round two, and 45 of 50 facts.
- **They showed which claims can be read two ways.** In round two, most of our differences were exaggerations, where it is hard to say how strong is too strong.
- **They made the main result safer.** On the 33 new claims where we agree, the pair still caught all 14 unsupported ones.

Any mistakes that are left are mine.

## How to run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
jupyter notebook experiment.ipynb   # round one
python round2.py                     # round two
```

To run the [website](https://battery-claim-checker.streamlit.app) on your own computer, use `streamlit run app.py`:

![The page, flagging a claim with a wrong number, with each check's answer underneath](figures/page.png)

The first run downloads the language model (568 MB). [results.csv](results.csv) has round one's 120 answers and [results_round2.csv](results_round2.csv) has round two's 924. [Round one's abstracts](data/abstracts.csv) and [round two's](data/round2/abstracts.csv) link to every paper. The abstracts are arXiv metadata, which is [CC0](https://info.arxiv.org/help/api/tou.html); only broken symbols were cleaned up.
