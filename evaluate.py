"""Deterministic engine regression checks. Does not measure LLM accuracy."""

import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright

cases = []
with sync_playwright() as w:
    b = w.chromium.launch(
        executable_path=os.getenv("CHROME"), args=["--no-sandbox", "--disable-gpu"]
    )
    p = b.new_page()
    p.goto(Path("Touchline.html").resolve().as_uri())
    for scope, data in json.load(open("snapshot.json")).items():
        p.evaluate("k=>{window.document.getElementById('scope').value=k;reset()}",scope)
        names = p.evaluate("rows.slice(0,2).map(p=>p[0])")
        first, second = names
        goals = data["players"][0][2]
        for query, check, expected in [
            ("Who scored the most goals?", False, first),
            (first + " vs " + second, False, " vs "),
            (first + " scored " + str(goals) + " goals", True, "TRUE ·"),
            (first + " scored " + str(goals + 1) + " goals", True, "FALSE ·"),
            (first + " scored 5 goals in the final", True, "REFUSED"),
            ("ZzzUnknown scored 10 goals", True, "REFUSED"),
            (
                "Top 5 by assists",
                False,
                "Assists" if p.evaluate("available(4)") else "REFUSED",
            ),
        ]:
            result = p.evaluate(
                """([q,c])=>{try{let d=document.createElement('div');d.innerHTML=interpret(q,c);return d.textContent}catch(e){if(e instanceof TypeError || e instanceof ReferenceError) throw e;return 'REFUSED'}}""",
                [query, check],
            )
            cases.append(
                dict(
                    edition=scope,
                    query=query,
                    expected=expected,
                    passed=expected in result,
                )
            )
    b.close()
Path("evaluation.json").write_text(json.dumps(cases, indent=2, ensure_ascii=False))
print(sum(c["passed"] for c in cases), "of", len(cases))
for c in cases:
    if not c["passed"]:
        print(c)
