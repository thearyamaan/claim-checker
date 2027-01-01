"""Round two, step 6: a small open model and a stronger chatbot each summarise 15 abstracts, for their own mistakes.

Run with: python summarise.py small
          python summarise.py strong     (needs a free Gemini key in GEMINI_API_KEY)
Both get the same instructions word for word. Every summary is a first answer: none is asked for twice.
"""
import csv
import os
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent / "data" / "round2"
MODEL_NAME = "Qwen/Qwen2.5-1.5B-Instruct"
STRONG_NAME = "gemini-3.8-flash"
# A first version didn't ask for the model's own words, and the small model mostly copied the abstract.
INSTRUCTIONS = """Summarise this abstract in exactly 5 short sentences for someone planning a battery experiment. Use your own words and don't copy its sentences. Include the main numbers and conditions. Write one sentence per line, with nothing before or after.

Abstract: {abstract}"""


def share_out():
    """Return the abstracts for the small model and for the strong chatbot, 15 each, drawn at random."""
    with open(ROOT / "abstracts.csv", newline="", encoding="utf-8") as file:
        abstracts = [row for row in csv.DictReader(file) if row["use"] == "summaries"]
    small = {row["paper"] for row in random.Random(42).sample(abstracts, 15)}
    return [row for row in abstracts if row["paper"] in small], [row for row in abstracts if row["paper"] not in small]


def save(rows, name):
    with open(ROOT / name, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, ["paper", "model", "summary"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ask_strong(prompt):
    """Return the strong chatbot's answer, with its usual settings. Waits when it is busy."""
    import requests
    address = f"https://generativelanguage.googleapis.com/v1beta/models/{STRONG_NAME}:generateContent"
    while True:
        try:
            reply = requests.post(address, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                                  json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=180)
        except requests.RequestException:
            continue
        if reply.ok:
            parts = reply.json()["candidates"][0]["content"]["parts"]
            return "".join(part["text"] for part in parts if not part.get("thought")).strip()
        if reply.status_code not in (429, 500, 503) or "PerDay" in reply.text:
            raise SystemExit(f"Google said {reply.status_code}: {reply.json()['error']['message']}")
        time.sleep(30)


def strong():
    """Ask for the summaries that aren't saved yet, so it can stop and carry on."""
    path = ROOT / "summaries_strong.csv"
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8"))) if path.exists() else []
    for row in share_out()[1]:
        if row["paper"] not in {done["paper"] for done in rows}:
            rows.append({"paper": row["paper"], "model": STRONG_NAME, "summary": ask_strong(INSTRUCTIONS.format(abstract=row["abstract"]))})
            save(rows, path.name)
            print(row["paper"], len(rows[-1]["summary"].splitlines()), "lines", flush=True)


def small():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=torch.float16).to(device).eval()
    rows = []
    for row in share_out()[0]:
        prompt = tokenizer.apply_chat_template([{"role": "user", "content": INSTRUCTIONS.format(abstract=row["abstract"])}],
                                               tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt").to(device)
        # No sampling and no repetition penalty, so that running it again gives the same summaries.
        output = model.generate(**inputs, max_new_tokens=400, do_sample=False, repetition_penalty=1.0,
                                temperature=None, top_p=None, top_k=None)
        text = tokenizer.decode(output[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        rows.append({"paper": row["paper"], "model": MODEL_NAME, "summary": text})
        print(row["paper"], len(text.splitlines()), "lines", flush=True)
    save(rows, "summaries_small.csv")


if __name__ == "__main__":
    {"small": small, "strong": strong}[sys.argv[1]]()
