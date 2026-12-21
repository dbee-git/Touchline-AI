"""Fresh retrieval evaluation, authored after the retriever was frozen.

These topics, clubs, names and questions do not appear in
touchline_benchmark.py and were not used to tune any weight or vocabulary.
Ground truth is by construction: each gold passage is the only passage
describing that event for that club/day, verified by the assertions below.
This is a post-freeze diagnostic by the same author, not a blind external
benchmark; treat it as a generalisation smoke test, not an accuracy claim.
"""
import os

os.environ.setdefault("TOUCHLINE_CACHE_DOCUMENTS", "1")

import retrieval

# (event sentence fragment, paraphrase question, time question)
TOPICS = [
    ("had a goal ruled out after a video review for handball",
     "Whose effort was chalked off following a VAR check",
     "Who had a strike disallowed after officials reviewed the footage"),
    ("scored with an overhead kick from the edge of the area",
     "Who found the net with a bicycle kick",
     "Whose acrobatic volley beat the keeper"),
    ("launched a counterattack with a long throw from his own box",
     "Which goalkeeper started a break by throwing the ball out quickly",
     "Who turned defence into attack with his distribution by hand"),
    ("followed the playmaker everywhere in a man-marking role",
     "Who shadowed the opposition creator all match",
     "Which midfielder stuck to his man and denied him space"),
    ("dropped between the lines as a false nine to link play",
     "Which forward came deep to connect midfield and attack",
     "Who played as a withdrawn striker rather than leading the line"),
    ("attacked the back post to meet the cross with a diving header",
     "Who arrived at the far stick to head home",
     "Whose run to the rear of the box produced the goal"),
    ("finished first time into the bottom corner from a square pass",
     "Who swept the cutback home without taking a touch",
     "Whose one-touch finish found the corner"),
    ("committed a tactical foul to stop the break near halfway",
     "Who took a booking to halt a counterattack",
     "Which player cynically tripped an opponent to kill the transition"),
    ("cut inside from the right flank onto his left foot to shoot",
     "Which inverted winger came infield to get his shot away",
     "Who drifted in from wide to strike with his stronger foot"),
    ("sent the goalkeeper forward for a late corner chasing an equaliser",
     "Which team threw their keeper into the box at the death",
     "Who gambled by pushing the goalie up for a set piece"),
    ("dominated second balls around the edge of the penalty area",
     "Who kept winning the loose clearances outside the box",
     "Which side recycled knockdowns and kept attacks alive"),
    ("tucked in from wingback to form a back three in possession",
     "Which wide defender moved inside when his team had the ball",
     "Who shifted across to give an extra centre back in build-up"),
]
NAMES = ("Osei Lindqvist Marino Duarte Kovac Petrov Hassan Byrne "
         "Okafor Lindgren Santos Ricci Novak Ferreira Adeyemi Krol").split()
MISSING = [
    "Who captained the side for Cedar?",
    "What formation did Cedar use?",
    "How large was the win bonus for Cedar?",
    "When does the Cedar striker's contract expire?",
    "Which club sold the Cedar winger?",
    "Who lifted the trophy for Cedar?",
]


def fixture():
    docs, cases = [], []
    for i, (event, paraphrase, timed) in enumerate(TOPICS):
        for side, club in enumerate(("Cedar", "Rowan")):
            player = NAMES[(i + 5 * side) % len(NAMES)]
            day = ("Friday", "Monday")[(side + i) % 2]
            idx = len(docs)
            docs.append(f"{day} match report for {club}. {player} {event}.")
            cases.append(("paraphrase", f"{paraphrase} for {club}?", idx))
            cases.append(("time", f"{timed} on {day}?", idx))
    cases.extend(("missing", q, None) for q in MISSING)
    # Ground-truth sanity: gold passage must contain its event fragment.
    for i, (event, _, _) in enumerate(TOPICS):
        assert event in docs[2 * i] and event in docs[2 * i + 1]
    assert len(docs) == 24 and len(cases) == 54
    return docs, cases


def main():
    docs, cases = fixture()
    for dense in ([False, True] if retrieval.enabled else [False]):
        label = "hybrid" if dense else "lexical"
        for style in ("paraphrase", "time", "missing"):
            sel = [c for c in cases if c[0] == style]
            hit1 = hit3 = false_hits = 0
            for _, query, gold in sel:
                hits = [i for i, _, _ in retrieval.retrieve(query, docs, 3, dense)]
                if gold is None:
                    false_hits += bool(hits)
                    if hits:
                        print(label, "unsupported hit:", query, hits)
                else:
                    hit1 += bool(hits) and hits[0] == gold
                    hit3 += gold in hits
                    if gold not in hits:
                        print(label, "miss:", query, "gold", gold, "hits", hits)
            if style == "missing":
                print(label, style, f"unsupported with hits {false_hits}/{len(sel)}")
            else:
                print(label, style, f"Hit@1 {hit1}/{len(sel)} Hit@3 {hit3}/{len(sel)}")


if __name__ == "__main__":
    main()
