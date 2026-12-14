import json
from fastapi.testclient import TestClient
import server

c = TestClient(server.app)
assert server.llm and server.retrieval.enabled
body = dict(
    edition="Demo League 2025/26",
    ids=[0],
    text="Rate Leo Vale and give context on playing time",
    intent="rating",
)
a = c.post("/api/analyst", json=body).json()
print(a)
assert a["model_used"] and len(a["facts"]) == 5
assert c.post("/api/analyst", json=dict(body, ids=[99999])).status_code == 422
assert c.post("/api/analyst", json=dict(body, intent="finishing")).status_code == 422
pages = [
    "The visiting goalkeeper saved two penalties in the shootout.",
    "The winger delivered three crosses from the left.",
]
q = "How many spot kicks did the keeper stop?"
r = c.post("/api/research", json=dict(query=q, pages=pages)).json()
print(r)
json.dump(
    dict(request=body, analysis=a, question=q, report=r),
    open("ai-evaluation.json", "w"),
    indent=2,
)
assert r["hits"][0]["page"] == 1 and "[S1]" in r["answer"]
from unittest.mock import patch

with patch.object(
    server, "generate", return_value='{"source":"S1","answer":"He saved 99 penalties."}'
):
    assert (
        "withheld"
        in c.post("/api/research", json=dict(query=q, pages=pages)).json()["answer"]
    )
