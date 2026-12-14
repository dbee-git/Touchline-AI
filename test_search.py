"""Small fixed diagnostic set, separate from production report input."""

import json
from retrieval import retrieve, enabled

assert enabled
docs = [
    "The keeper prevented two spot kicks from crossing the line.",
    "The fullbacks stayed wide, delivering crosses toward the far post.",
    "The centre forward won aerial duels and held up possession.",
    "The midfielder broke defensive lines with vertical through balls.",
    "After losing possession the side swarmed the opponent immediately.",
    "The winger accelerated past defenders in one on one situations.",
    "Three goals came from corners and one from a free kick.",
    "The coach introduced a fresh attacker off the bench after half time.",
    "The back line retreated deep and protected a narrow advantage.",
    "The striker wasted several clear opportunities in front of goal.",
    "The captain was dismissed following a second booking.",
    "The visitors controlled the game through patient short passes.",
]
queries = [
    "Which goalie saved penalties?",
    "How did the team supply width from defence?",
    "Who competed for headers up front?",
    "Who created chances through the middle?",
    "How did they counterpress after turnovers?",
    "Which player was good at dribbling?",
    "How effective were set pieces?",
    "Did the manager make an attacking substitution?",
    "How did they defend their lead?",
    "Did the finisher miss easy chances?",
    "Who was shown a red card?",
    "How did the away side keep the ball?",
]
queries += [
    "keeper spot kicks",
    "fullbacks and crosses",
    "aerial duels",
    "vertical through balls",
    "losing possession",
    "winger past defenders",
    "goals from corners",
    "attacker off the bench",
    "deep back line",
    "wasted opportunities",
    "captain second booking",
    "patient short passes",
]
results = {}
for dense in (False, True):
    rows = []
    for i, q in enumerate(queries):
        i %= len(docs)
        ids = [j for j, _, _ in retrieve(q, docs, 3, dense)]
        rows.append(
            dict(
                q=q, expected=i, hits=ids, rr=1 / (ids.index(i) + 1) if i in ids else 0
            )
        )
    name = "hybrid" if dense else "lexical"
    stats = dict(
        top1=sum(r["rr"] == 1 for r in rows),
        top3=sum(r["rr"] > 0 for r in rows),
        mrr3=round(sum(r["rr"] for r in rows) / len(rows), 3),
    )
    print(name, stats)
    results[name] = dict(stats=stats, queries=rows)
json.dump(results, open("retrieval-results.json", "w"), indent=2)
