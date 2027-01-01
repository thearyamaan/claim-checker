"""Round two's test: the three checks from version 1, and the pair, on the new claims and on the chatbots' facts.

Run with: python round2.py
It saves every answer in results_round2.csv and prints the tables. checks.py is not changed.
The pair flags a claim when either the numbers check or the language model does.
"""
from pathlib import Path

import pandas as pd

from checks import load_claims, run_checks

ROUND2 = Path(__file__).parent / "data" / "round2"
CHECKS = {"numbers": "Numbers", "words": "Words", "model": "Language model", "pair": "The pair"}


def load_facts():
    """Return the chatbots' facts as claims, with the first labeller's answers. The comment on a "no" is its kind."""
    facts = pd.read_csv(ROUND2 / "facts.csv").rename(columns={"fact": "claim"})
    labels = pd.read_csv(ROUND2 / "facts_first.csv").rename(columns={"comment": "kind"})
    abstracts = pd.read_csv(ROUND2 / "abstracts.csv")[["paper", "abstract"]]
    facts = facts.merge(labels, on="id", validate="one_to_one").merge(abstracts, on="paper", validate="many_to_one")
    return facts.assign(kind=facts["kind"].str.lower().where(facts["supported"] == "no", "supported"))


def add_pair(results):
    """Add a fourth row for each claim: the pair, flagged when the numbers check or the language model is."""
    either = results[results["check"].isin(["numbers", "model"])]
    flagged = either.groupby("id", sort=False)["flagged"].any()
    pair = results[results["check"] == "numbers"].assign(check="pair", detail="", sentence="")
    pair["flagged"] = pair["id"].map(flagged)
    return pd.concat([results, pair]).sort_values("id", kind="stable", ignore_index=True)


def likely_range(hits, total, z=1.96):
    """Return the 95% Wilson interval of a share, as in round one."""
    share = hits / total
    middle = share + z**2 / (2 * total)
    spread = z * (share * (1 - share) / total + z**2 / (4 * total**2)) ** 0.5
    low, high = [(middle + side * spread) / (1 + z**2 / total) for side in (-1, 1)]
    return f"{max(low, 0):.0%} to {high:.0%}"


def table(results):
    """Count the unsupported claims each method caught, and the supported ones it flagged by mistake."""
    bad, rows = results["supported"] == "no", {}
    for check, name in CHECKS.items():
        mine = results["check"] == check
        caught, alarms = results.loc[mine & bad, "flagged"], results.loc[mine & ~bad, "flagged"]
        rows[name] = {"Caught": f"{caught.sum()} of {len(caught)}", "Catch rate, likely range": likely_range(caught.sum(), len(caught)),
                      "False alarms": f"{alarms.sum()} of {len(alarms)}", "False alarm rate, likely range": likely_range(alarms.sum(), len(alarms))}
    return pd.DataFrame(rows).T


def both_agree(results, second):
    """Keep only the claims where the second labeller gave the same answer."""
    answers = pd.read_csv(ROUND2 / second).set_index("id")["supported"]
    return results[results["id"].map(answers) == results["supported"]]


if __name__ == "__main__":
    sets = {"new claims": load_claims(ROUND2 / "claims.csv"), "chatbots' facts": load_facts()}
    results = {name: add_pair(run_checks(claims)) for name, claims in sets.items()}
    pd.concat([answers.assign(set=name) for name, answers in results.items()]).to_csv("results_round2.csv", index=False)
    for name, answers in results.items():
        print(f"\n{name}: {len(answers)} answers\n{table(answers).to_string()}")
    print(f"\nnew claims, only where both labellers agree\n{table(both_agree(results['new claims'], 'claims_second.csv')).to_string()}")
    for name, answers in results.items():
        caught = answers[(answers["supported"] == "no")].pivot_table(index="kind", columns="check", values="flagged", aggfunc="sum")
        print(f"\n{name}: caught, by kind\n{caught[list(CHECKS)].assign(total=answers[answers['check'] == 'pair'].groupby('kind').size()).to_string()}")
