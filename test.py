from pathlib import Path
import os, json, fitz
from unittest.mock import patch
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
import server

api = TestClient(server.app)
assert api.get("/").status_code == 200
doc = fitz.open()
doc.new_page().insert_text(
    (30, 60), "Scouting report. Messi makes runs behind defenders."
)
pages = api.post(
    "/api/extract", files={"file": ("a.pdf", doc.tobytes(), "application/pdf")}
).json()["pages"]
assert "Messi" in pages[0]
assert (
    api.post("/api/research", json={"pages": pages, "query": "Messi runs"}).json()[
        "hits"
    ][0]["page"]
    == 1
)
assert (
    api.post("/api/research", json={"pages": pages, "query": "irrelevant"}).json()[
        "hits"
    ]
    == []
)
with patch.object(
    server,
    "generate",
    return_value=json.dumps(
        dict(
            action="player",
            players=["Messi"],
            metric="Goals",
            limit=1,
            relation="=",
            value=None,
        )
    ),
):
    assert (
        api.post(
            "/api/plan",
            json=dict(text="Messi goals", metrics=["Goals"], edition="La Liga 2015/16"),
        ).status_code
        == 200
    )
    assert (
        api.post(
            "/api/plan",
            json=dict(
                text="Neymar goals", metrics=["Goals"], edition="La Liga 2015/16"
            ),
        ).status_code
        == 422
    )
with sync_playwright() as w:
    b = w.chromium.launch(
        executable_path=os.getenv("CHROME"), args=["--no-sandbox", "--disable-gpu"]
    )
    p = b.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(Path("Touchline.html").resolve().as_uri())
    p.set_default_timeout(3000)
    assert p.evaluate("edition")=="La Liga 2025/26"
    p.click("#tips");p.keyboard.press("Escape")
    p.click("#theme");p.click("#theme")
    p.click("text=View 2026/27 forecast")
    assert "≈ 12" in p.inner_text("#forecast")
    p.click("#regular")
    assert "≈ 24" in p.inner_text("#forecast")
    p.click("#restore")
    assert p.input_value("#minutes")=="1389"
    vectors=p.evaluate("()=>Object.values(DB).flatMap(d=>d.players).filter(p=>p[16]).map(p=>Math.abs(infer(p[16])-p[15]))")
    assert len(vectors)==1309 and max(vectors)<0.000501
    p.evaluate("go(3)")
    p.fill("#filter","Yamal");p.click("#table .selected, #table button.tableRow")
    assert 'Yamal' in p.inner_text('#side')
    p.click("nav >> text=Compare")
    p.locator(".pair button").last.click()
    p.fill("#lookup","Raphinha");p.press("#lookup","Enter")
    assert 'Raphinha' in p.inner_text('.pair')
    p.click('nav >> text=Debate');p.select_option("#focus","finishing")
    assert 'Goals alone' in p.inner_text('#case')
    p.click('nav >> text=Ask')
    def ask(q,expect):
        p.fill('#query',q);p.press('#query','Enter')
        answer=p.locator(".result").first.inner_text()
        assert expect in answer,(q,answer)
    for q,expected in [
        ("How many goals did Fermin Lopez score?", "Fermín López"),
        ("What about assists?", "Assists"),
        ("Who bagged the most goals?", "Mbappé"),
        ("Who scored the most goals for Barca?", "FC Barcelona"),
        ("Top 5 by assists for Barcelona", "Lamine Yamal"),
        ("How many games did Raphinha play?", "22"),
        ("How many goals did Yamal set up?", "12"),
        ("Lamine vs Mbappe", "vs"),
        ("Yamall stats", "Lamine Yamal"),
        ("Who had the most hat tricks?", "unsupported"),
        ("Who won the golden boot in the 2022 World Cup?", "Mbappé"),
        ("How many goals did Messi score in the final?", "unsupported"),
        ("Who had the most goals in Euro 2024?", "Dani Olmo"),
    ]:ask(q,expected)
    p.select_option('#league','La Liga')
    p.click("nav >> text=Verify")
    for q,expected in [('lamine scored 9 gols','Goals = 16'),('lamine had 14 assists','Assists = 12'),('Yamal had 28 G/A','TRUE'),('Yamal hit double digits in assists','TRUE'),('Raphinha scored 10+ goals','TRUE'),('Raphinha outscored Yamal','FALSE'),('Yamal netted 16 goals','TRUE'),('Yamal scored 16 goals in the final','unsupported')]:ask(q,expected)
    p.click('#test');assert 'TRUE' in p.inner_text('#decision')
    p.click('nav >> text=Reports');p.click('#sample');p.click('#search')
    assert 'scouting note' in p.inner_text('#record')
    p.set_viewport_size({'width':360,'height':800})
    for k in json.load(open('snapshot.json')):
        p.evaluate("k=>{scope.value=k;reset()}",k)
        for i in range(7):
            p.evaluate("i=>go(i)",i)
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),(i,k)
    assert not errors,errors
    print("PASS • 19 editions × 7 views, 1,309 forecasts, navigation, language, reports and API")
