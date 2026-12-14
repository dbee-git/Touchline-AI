"""Create a small fictional season only in a fresh checkout."""
import json
from pathlib import Path
import subprocess
import sys

season = "Demo League 2025/26"
names = "Leo Vale,Mika Reed,Alex Moss,Noah Lane,Theo Flint,Omar Snow,Sam Hart,Ari Cole,Dan Park,Max Bell,Eli Gale,Hugo Dale,Luc Holt,Ian Swift,Adi Shore,Rio Brook".split(",")
players = []
for i, name in enumerate(names):
    goals = 18-i
    players.append([name, ["Harbour FC","Hill United","River City","East Athletic"][i%4],
        goals, (i+1)%4 if goals>4 else 0, max(1,goals-3), (i*7+4)%12,
        None,None,None,None,28-i,2400-i*105,None,None,None,None,None])
files = {"snapshot.json":{season:{"matches":60,"source":"Fictional examples"}},
         "clubs.json":{"clubs":{season:players},"score":{},"model":{"trees":[],"bias":0}},
         "analysis.json":{}}
if not any(Path(f).exists() for f in files):
    for name, data in files.items():
        Path(name).write_text(json.dumps(data))
elif not all(Path(f).exists() for f in files):
    raise SystemExit("Incomplete snapshot. Restore all three inputs or run in a fresh checkout.")
for task in ["intelligence.py","pack.py"]:
    subprocess.run([sys.executable,task],check=True)
