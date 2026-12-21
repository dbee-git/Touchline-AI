import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
import server

client=TestClient(server.app)
assert client.get("/api/status").is_success
payload=dict(edition="Demo League 2025/26",ids=[0,1],intent="rating",text="Rate Leo Vale and Mika Reed")
response=client.post("/api/analyst",json=payload).json()
assert response["names"]==["Leo Vale","Mika Reed"]
assert client.post("/api/analyst",json=dict(payload,ids=[0,999])).status_code==422
assert client.post("/api/research",json=dict(query="penalties",pages=["Two penalties"])).json()["hits"]
with sync_playwright() as w:
    b=w.chromium.launch(executable_path=os.getenv("CHROME"),args=["--no-sandbox"])
    page=b.new_page(viewport={"width":1280,"height":840})
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(Path("Touchline.html").resolve().as_uri())
    for i in (3,1,2,4,5,0):
        page.evaluate("i=>go(i)",i)
        assert not errors,errors
        if i==5:
            page.click("#sample")
            page.click("#search")
            assert "scored" in page.inner_text("#record")
            page.fill("#rq", "What was the attendance?")
            page.click("#search")
            assert "No matching evidence" in page.inner_text("#record")
        if i==3:page.screenshot(path="league.png")
    page.fill("#query","Compare the attacking ratings of Leo Vale and Mika Reed")
    page.press("#query","Enter")
    result=page.locator(".result").first.inner_text(timeout=4000)
    print(result[:180])
    assert "Attack rating" in result and not errors,errors
    page.screenshot(path="ask.png")
    b.close()
