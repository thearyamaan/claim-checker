"""Round two's labelling pages: one HTML file each, which keeps the answers in the browser as you go.

Run with: python label_sheet.py
It writes one page with every fact, one with the second labeller's facts (whole summaries by the small
model, drawn at random, until there are at least 50) and one with the 40 claims. None of them has labels
in it, or says which model wrote what. On the page with every fact, the two models' summaries are mixed.
"""
import csv
import random
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
ROUND2 = ROOT / "data" / "round2"
SMALL = "Qwen/Qwen2.5-1.5B-Instruct"

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>TITLE</title><meta name="viewport" content="width=device-width, initial-scale=1"><style>
 body{font:16px/1.6 system-ui,sans-serif;color:#1c1c1a;background:#faf9f6;margin:0}
 main{max-width:760px;margin:0 auto;padding:8px 20px 100px}
 h1{font-size:24px} h2{font-size:18px;margin:0 0 8px}
 section{border-top:1px solid #cfccc4;padding:22px 0 10px;margin-top:18px}
 blockquote{margin:0 0 18px;padding:12px 16px;background:#fff;border:1px solid #cfccc4;border-radius:8px}
 fieldset{border:0;margin:0 0 20px;padding:0} legend{font-weight:600;padding:0;margin-bottom:6px}
 label{margin-right:20px;white-space:nowrap}
 input[type=text]{font:inherit;width:100%;box-sizing:border-box;margin-top:6px;padding:5px 9px;border:1px solid #cfccc4;border-radius:6px;background:#fff}
 footer{position:fixed;bottom:0;left:0;right:0;background:#fff;border-top:1px solid #cfccc4;padding:10px 20px;text-align:center}
 button{font:inherit;padding:6px 14px;margin-left:12px;cursor:pointer}
</style></head><body><main>
<h1>Does the abstract support the NOUN?</h1>
<p>Each abstract below has a few NOUNs under it. Read the abstract, then answer for each NOUN. Use only the abstract, not what you know about batteries.</p>
<ul><li><b>Yes:</b> the abstract says it, even in different words.</li>
<li><b>No:</b> the abstract says something else, says less than the NOUN does, or never mentions it.</li></ul>
<p>If only part of a NOUN is supported, choose No. The abstracts are technical, so you don't need to understand every word. You only need to see whether the abstract says the same thing.</p>
<p>Please don't look anything up, use an AI or ask anyone. Your answers are kept in this browser, so you can close the page and carry on later on the same computer. When you finish, press Download and send back the file.</p>
SECTIONS
</main><footer><span id="count"></span><button id="save">Download answers</button></footer>
<script>
 const NAME = "FILENAME", boxes = [...document.querySelectorAll("fieldset")];
 const answer = b => b.querySelector("input:checked")?.value ?? "", note = b => b.querySelector("[type=text]").value;
 let kept = {}; try { kept = JSON.parse(localStorage.getItem(NAME)) || {}; } catch (e) {}
 for (const b of boxes) { const [a, n] = kept[b.dataset.id] ?? ["", ""]; if (a) b.querySelector(`[value=${a}]`).checked = true; b.querySelector("[type=text]").value = n; }
 const count = () => document.getElementById("count").textContent = boxes.filter(answer).length + " of " + boxes.length + " answered";
 document.addEventListener("input", () => { count(); try { localStorage.setItem(NAME, JSON.stringify(Object.fromEntries(boxes.map(b => [b.dataset.id, [answer(b), note(b)]])))); } catch (e) {} });
 count();
 document.getElementById("save").onclick = () => {
  const left = boxes.find(b => !answer(b));
  if (left) { left.scrollIntoView({block: "center"}); if (!confirm("This one still needs an answer. Download what you have so far?")) return; }
  const rows = boxes.map(b => [b.dataset.id, answer(b), '"' + note(b).replaceAll('"', '""') + '"']);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["id,supported,comment\\n" + rows.map(r => r.join(",")).join("\\n") + "\\n"], {type: "text/csv"}));
  a.download = NAME + ".csv"; a.click();
 };
</script></body></html>
"""


def read(name):
    with open(ROUND2 / name, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def sentences(summary):
    """Split a summary into sentences, without the numbers some of its lines start with."""
    lines = [re.sub(r"^\d+\.\s+", "", line.strip()) for line in summary.splitlines()]
    return [part for line in lines for part in re.split(r"(?<=\.)\s+(?=[A-Z])", line) if part]


def copied(sentence, abstract):
    """Say whether a sentence is in the abstract word for word. Those are supported, so nobody labels them."""
    def words(text):
        return re.findall(r"\d+(?:\.\d+)?|\w+|%", text.lower().replace("percent", "%"))
    return " " + " ".join(words(sentence)) + " " in " " + " ".join(words(abstract)) + " "


def second_labeller(facts, at_least=50, seed=42):
    """Return the facts of whole summaries, drawn at random until there are enough."""
    papers = sorted({fact["paper"] for fact in facts})
    random.Random(seed).shuffle(papers)
    chosen = []
    while len(chosen) < at_least and papers:
        paper = papers.pop()
        chosen += [fact for fact in facts if fact["paper"] == paper]
    return chosen


def mixed(facts, seed=42):
    """Return the facts with their summaries in random order, so that the order doesn't show which model wrote what."""
    papers = sorted({fact["paper"] for fact in facts})
    random.Random(seed).shuffle(papers)
    return [fact for paper in papers for fact in facts if fact["paper"] == paper]


def make_page(rows, abstracts, noun, name):
    """Return the page. `rows` have an id, a paper and the text to judge; `name` is the downloaded file's."""
    papers = list(dict.fromkeys(row["paper"] for row in rows))
    sections, number = [], 0
    for heading, paper in enumerate(papers, start=1):
        section = f"<section><h2>Abstract {heading}</h2><blockquote>{escape(abstracts[paper])}</blockquote>"
        for row in (row for row in rows if row["paper"] == paper):
            number += 1
            section += (f'<fieldset data-id="{row["id"]}"><legend>{number}. {escape(row["text"])}</legend>'
                        f'<label><input type="radio" name="c{row["id"]}" value="yes"> Yes, supported</label> '
                        f'<label><input type="radio" name="c{row["id"]}" value="no"> No, not supported</label>'
                        f'<input type="text" aria-label="Comment on {noun} {number}" placeholder="Comment, if unsure"></fieldset>')
        sections.append(section + "</section>")
    title = f"Does the abstract support the {noun}?"
    page = PAGE.replace("TITLE", title).replace("FILENAME", name).replace("NOUN", noun)
    return page.replace("SECTIONS", "\n".join(sections))


if __name__ == "__main__":
    texts = {row["paper"]: row["abstract"] for row in read("abstracts.csv")}
    all_facts = [dict(row, text=row["fact"]) for row in read("facts.csv")]
    by_small_model = [fact for fact in all_facts if fact["model"] == SMALL]
    for rows, name in ((mixed(all_facts), "facts_first"), (second_labeller(by_small_model), "facts_second")):
        (ROOT / f"{name}.html").write_text(make_page(rows, texts, "statement", name), encoding="utf-8")
        print(f"{name}.html: {len(rows)} facts, {len({row['paper'] for row in rows})} abstracts")
    claims = [dict(row, text=row["claim"]) for row in read("claims.csv")]
    (ROOT / "claims_second.html").write_text(make_page(claims, texts, "claim", "claims_second"), encoding="utf-8")
    print(f"claims_second.html: {len(claims)} claims, {len({row['paper'] for row in claims})} abstracts")
