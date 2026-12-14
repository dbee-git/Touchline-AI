from pathlib import Path
import json, base64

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
        "\n".join(Path(x + ".js").read_text() for x in ["engine","studio","analyst","ui"]),
    )
)
if "Demo League 2025/26" in d:
    html=html.replace("<body>",'<body><div style="padding:8px;text-align:center;background:#9aeaf3;color:#101720;font:600 13px system-ui">DEMO LEAGUE &nbsp; · &nbsp; Fictional players &amp; statistics &nbsp; · &nbsp; Forecasts disabled</div>')
Path("Touchline.html").write_text(html.replace("__INTELLIGENCE__",Path("intelligence.json").read_text()))
