"""Small, authored regression set. Sources linked in README, in page order."""
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import server

PAGES = [
    "2024 Champions League final — Dani Carvajal and Vinícius Júnior scored the goals as Real Madrid overcame a spirited Borussia Dortmund 2-0",
    "2024 EURO final — Mikel Oyarzabal's goal four minutes from time earned Spain a 2-1 win against England",
    "2023 Champions League final — Man City are UEFA Champions League winners for the first time after a 1-0 win against Inter thanks to Rodri's second-half strike.",
]
# Independent published questions, kept separate from development queries.
EXTERNAL = [
    ("Who scored the only goal in the 2023 Champions League final?", 3),
    ("Who did Manchester City defeat in the 2023 Champions League final?", 3),
    ("Who scored Spain's winner against England in the 2024 final?", 2),
]
CASES = [
    ("Who scored for Real Madrid?", 1), ("Who netted against Dortmund?", 1),
    ("Who hit the winner for Spain?", 2), ("Which goal earned Spain a win?", 2),
    ("Who scored against Inter?", 3), ("Rodri strike", 3),
    ("What was the attendance for Spain?", None), ("Inter xG", None),
    ("Rodri salary", None), ("Real Madrid stadium", None),
    ("Who assisted Oyarzabal?", None), ("Dortmund referee", None),
]


def evaluate():
    cases = CASES + EXTERNAL
    client = TestClient(server.app)
    with patch.object(server, "model", ""):
        local = [client.post("/api/research", json=dict(query=q, pages=PAGES))
                 .json()["hits"] for q, _ in cases]
    html = Path("Touchline.html").read_text()
    model = html.split("const REPORT_MODEL=")[1].split(";")[0]
    code = html[html.index("function reportSearch("):html.index("function reports()")]
    js = ("const REPORT_MODEL=" + model + ";\n" + code +
          "console.log(JSON.stringify(" + json.dumps(cases) +
          ".map(([q])=>reportSearch(q," + json.dumps(PAGES) + "))));")
    browser = json.loads(subprocess.check_output(["node", "-e", js]))
    for name, rows in [("browser", browser), ("local", local)]:
        correct = rejected = 0
        for (q, gold), hits in zip(CASES, rows):
            assert all(h["text"] in PAGES[h["page"]-1] for h in hits)
            if gold is None:
                rejected += not hits
            elif hits and hits[0]["page"] == gold:
                correct += 1
            else:
                print(name, "miss", q)
        print(name, "top1", correct, "/6 rejected", rejected, "/6")
        assert rejected == 6 and correct >= 5
        external = rows[len(CASES):]
        print("External top1", sum(bool(h) and h[0]["page"] == g
              for (_, g), h in zip(EXTERNAL, external)), "/3")



def test_citation():
    client = TestClient(server.app)
    for source in ["S1", "S9", "NONE"]:
        with patch.object(server, "model", "mock"), patch.object(
            server, "generate", return_value=json.dumps(
                dict(source=source, answer="Fabricated player scored twice."))):
            result = client.post("/api/research", json=dict(
                query="Rodri", pages=PAGES)).json()
            assert "Fabricated" not in result["answer"]
            assert (PAGES[2] in result["answer"]) == (source == "S1")


if __name__ == "__main__":
    evaluate()
    test_citation()
