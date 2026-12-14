"""Run with TOUCHLINE_GGUF set, separately from the mocked test suite."""

import json
from fastapi.testclient import TestClient
from server import app, model

assert model
c = TestClient(app)
results = []
choices = [
    "Goals",
    "Assists",
    "Pass accuracy",
    "Expected goals",
    "Shot conversion",
    "Appearances",
]
for q, gold in [
    ("Who supplied the final ball for goals?", "Assists"),
    ("Who was the most clinical finisher?", "Shot conversion"),
    ("Whose distribution was most accurate?", "Pass accuracy"),
    ("Who appeared the most?", "Appearances"),
    ("Who set up the most goals for others?", "Assists"),
    ("Who finished the most chances as a percentage?", "Shot conversion"),
]:
    r = c.post("/api/lens", json=dict(question=q, choices=choices))
    out = r.json().get("metric")
    results.append(
        dict(question=q, expected=gold, model_output=out, correct=gold == out)
    )
    print(q, out, flush=True)
r = c.post(
    "/api/research",
    json={
        "pages": [
            "Yamal provided 12 assists and scored 16 league goals.",
            "The keeper saved three penalties.",
        ],
        "query": "How many assists did Yamal provide?",
    },
)
print(r.json(), flush=True)
assert r.json()["hits"][0]["page"] == 1 and r.json()["answer"]
brief = c.post(
    "/api/brief",
    json={
        "query": "Who is the better finisher?",
        "evidence": [
            "Ronaldo leads in goals",
            "Messi leads in shot conversion",
            "Messi leads on assists",
        ],
    },
).json()
assert len(brief["chosen"]) > 0
json.dump(
    dict(model=model, probes=results, report=r.json(), evidence_selection=brief),
    open("model-check.json", "w"),
    indent=2,
)
