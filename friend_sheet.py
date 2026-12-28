"""Make friend_sheet.html, a page where a friend labels the 40 test claims.

Run with: python friend_sheet.py
The page shows only the abstracts and claims, in a shuffled order, never the labels or notes.
"""
from html import escape
from pathlib import Path

from checks import load_claims

ROOT = Path(__file__).parent

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Label the claims</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 body{font:16px/1.55 system-ui,sans-serif;color:#1c1c1a;background:#faf9f6;margin:0}
 main{max-width:760px;margin:0 auto;padding:16px 20px 100px}
 section{border-top:1px solid #cfccc4;padding:20px 0}
 h1{font-size:24px} h2{font-size:17px;margin:0 0 6px}
 blockquote{margin:0 0 12px;padding:10px 14px;background:#fff;border:1px solid #cfccc4;border-radius:8px}
 fieldset{border:0;margin:0 0 16px;padding:0} legend{font-weight:600;padding:0;margin-bottom:4px}
 label{margin-right:18px} input[type=text]{font:inherit;width:100%;box-sizing:border-box;margin-top:4px;padding:4px 8px;border:1px solid #cfccc4;border-radius:6px}
 footer{position:fixed;bottom:0;left:0;right:0;background:#fff;border-top:1px solid #cfccc4;padding:10px 20px;text-align:center}
 button{font:inherit;padding:6px 14px;margin-left:12px}
</style></head><body><main>
<h1>Does the abstract support the claim?</h1>
<p>Read each abstract, then answer for each claim under it. Use only the abstract, not what you know about batteries.</p>
<ul><li><b>Yes:</b> the abstract says it, even in different words.</li>
<li><b>No:</b> the abstract says something else, says less than the claim does, or never mentions it.</li></ul>
<p>Please don't look anything up or ask anyone. When you finish, press Download and send back the file.</p>
SECTIONS
</main><footer><span id="count"></span><button id="save">Download answers</button></footer>
<script>
 const boxes = [...document.querySelectorAll("fieldset")];
 const answer = b => b.querySelector("input:checked")?.value ?? "";
 const count = () => document.getElementById("count").textContent = boxes.filter(answer).length + " of " + boxes.length + " answered";
 document.addEventListener("change", count); count();
 window.addEventListener("beforeunload", e => { if (boxes.some(answer)) e.preventDefault(); });
 document.getElementById("save").onclick = () => {
  const left = boxes.find(b => !answer(b));
  if (left) { left.scrollIntoView({block: "center"}); alert("This claim still needs an answer."); return; }
  const rows = boxes.map(b => [b.dataset.id, answer(b), '"' + b.querySelector("[type=text]").value.replaceAll('"', '""') + '"']);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["id,friend_supported,comment\\n" + rows.map(r => r.join(",")).join("\\n") + "\\n"], {type: "text/csv"}));
  a.download = "friend_labels.csv"; a.click();
 };
</script></body></html>
"""


def make_page(claims):
    claims = claims.sample(frac=1, random_state=1)  # shuffled, but the same way every time
    sections, number = [], 0
    for heading, (_, group) in enumerate(claims.groupby("paper", sort=False), start=1):
        section = f"<section><h2>Abstract {heading}</h2><blockquote>{escape(group['abstract'].iloc[0])}</blockquote>"
        for row in group.itertuples():
            number += 1
            section += (f'<fieldset data-id="{row.id}"><legend>{number}. {escape(row.claim)}</legend>'
                        f'<label><input type="radio" name="c{row.id}" value="yes"> Yes, supported</label>'
                        f'<label><input type="radio" name="c{row.id}" value="no"> No, not supported</label>'
                        f'<input type="text" aria-label="Comment on claim {number}" placeholder="Comment, if unsure"></fieldset>')
        sections.append(section + "</section>")
    return PAGE.replace("SECTIONS", "\n".join(sections))


if __name__ == "__main__":
    (ROOT / "friend_sheet.html").write_text(make_page(load_claims(ROOT / "data" / "claims.csv")), encoding="utf-8")
    print("Wrote friend_sheet.html")
