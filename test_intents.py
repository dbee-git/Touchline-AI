import os
from playwright.sync_api import sync_playwright
from pathlib import Path

with sync_playwright() as w:
    b = w.chromium.launch(
        executable_path=os.getenv("CHROME"), args=["--no-sandbox", "--disable-gpu"]
    )
    p = b.new_page(viewport={"width": 1260, "height": 850})
    p.set_default_timeout(3000)
    p.on("pageerror", lambda e: print(e))
    p.goto(Path("Touchline.html").resolve().as_uri())
    import json, os
    from sklearn.metrics import classification_report

    tests = {
        "creation": [
            "compare creative influence",
            "who supplied the forwards",
            "best at setting up teammates",
            "whose playmaking stood out",
        ],
        "finishing": [
            "which one buried chances",
            "more clinical striker",
            "who converts their shots best",
            "how lethal in the box",
        ],
        "open": [
            "take away penalties",
            "exclude all spot kicks",
            "count goals without pens",
            "ignore penalty goals please",
        ],
        "workload": [
            "adjust for minutes on pitch",
            "if both played the same time",
            "equalize their minutes",
            "compare output per ninety",
        ],
        "overall": [
            "combined goal involvement",
            "who delivered more end product",
            "overall attacking production",
            "compare contributions in attack",
        ],
        "rating": [
            "show attack rating",
            "which one rates higher",
            "attacking percentile rank",
            "how highly rated is he",
        ],
        "other": [
            "who made more fouls",
            "show tackles won",
            "which keeper saved more",
            "who is the club captain",
        ],
    }
    train = json.load(open("intents.json"))
    rows = [
        dict(label=k, q=q, **p.evaluate("s=>classify(s)", q))
        for k, qs in tests.items()
        for q in qs
    ]
    print([r["q"] for r in rows if any(r["q"] in x for x in train.values())])
    stats = classification_report(
        [r["label"] for r in rows],
        [r["intent"] for r in rows],
        output_dict=True,
        zero_division=0,
    )
    print(stats["accuracy"], stats["macro avg"])
    json.dump(dict(stats=stats, rows=rows), open("intent-results.json", "w"), indent=2)
