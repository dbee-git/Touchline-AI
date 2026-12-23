from pathlib import Path
import json, base64

# Export a small linear topic model for offline report search.
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression

topics = [
    "scored goal goals|netted strike|scorer scores|finishing finish",
    "saved saves|keeper goalkeeper|denied stopped|parried save",
    "assists assist|created chances|setup provider|supplied cross",
    "booked booking|caution cautions|yellow card|dismissed red",
    "header headers|aerial duel|headed heading|air duels",
    "penalties penalty|spot kick|shootout|penalty taker",
    "press pressing|counterpress|pressure high|pressed turnovers",
    "possession retention|recycled play|tempo control|kept ball",
    "substitution substitute|bench replacement|replaced substitutes|introduced sub",
]
examples = [s for group in topics for s in group.split("|")]
vectorizer = CountVectorizer(binary=True)
matrix = vectorizer.fit_transform(examples)
classifier = LogisticRegression(C=8).fit(matrix, [
    i for i, group in enumerate(topics) for _ in group.split("|")
])
weights = {w: classifier.coef_[:, i].round(5).tolist()
           for w, i in vectorizer.vocabulary_.items()}
report_model = json.dumps([classifier.intercept_.round(5).tolist(), weights])

d = json.loads(Path("snapshot.json").read_text())
for k, rows in json.loads(Path("analysis.json").read_text()).items():
    d[k].update(players=rows, source="StatsBomb Open Data")
bundle = json.loads(Path("clubs.json").read_text())
for k, rows in bundle["clubs"].items():
    d[k].update(players=rows, club=True)
html = (
    Path("template.html")
    .read_text()
    .replace("__FOREST__", json.dumps(bundle["model"]))
    .replace("__BENCH__", json.dumps(bundle["score"]))
    .replace("__LOGO__", base64.b64encode(Path("sb.png").read_bytes()).decode() if Path("sb.png").exists() else "")
    .replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("<", r"\u003c"))
    .replace(
        "__JS__",
        "const REPORT_MODEL="+report_model+";"+
        "\n".join(Path(x + ".js").read_text() for x in ["engine","studio","analyst","ui","tour"]),
    )
)
if "Demo League 2025/26" in d:
    html=html.replace("<body>",'<body><div style="padding:8px;text-align:center;background:#9aeaf3;color:#101720;font:600 13px system-ui">DEMO LEAGUE &nbsp; · &nbsp; Fictional players &amp; statistics &nbsp; · &nbsp; Forecasts disabled &nbsp; <button onclick="go(5)">Try AI report search →</button></div>')
Path("Touchline.html").write_text(html.replace("__INTELLIGENCE__",Path("intelligence.json").read_text()))
