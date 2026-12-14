"""Build a scorer-only snapshot. Input folder holds games.gz, game_events.gz,
appearances.gz, results.csv, goalscorers.csv from the README sources."""

import csv, sqlite3, sys, json, gzip, collections as C
from pathlib import Path

base = Path(sys.argv[1])


def read(n):
    with (gzip.open if n.endswith(".gz") else open)(
        base / n, "rt", encoding="utf-8-sig"
    ) as f:
        yield from csv.DictReader(f)


db = sqlite3.connect(":memory:")
db.execute("create table goals(scope,player,name,team,pen int,match_id)")
data = {}


def save(title, n, source, rows):
    db.executemany("insert into goals values(?,?,?,?,?,?)", [(title, *r) for r in rows])
    a = db.execute(
        "select name,group_concat(distinct team),count(*),sum(pen),count(distinct match_id) from goals where scope=? group by player order by count(*) desc,name",
        (title,),
    ).fetchall()
    data[title] = dict(matches=n, source=source, players=a)
    print(title, len(a), a[:2], flush=True)


key = lambda m: (m["date"], m["home_team"], m["away_team"])
results = list(read("results.csv"))
scorers = list(read("goalscorers.csv"))
for y, t, n in [
    ("2022", "FIFA World Cup", 64),
    ("2024", "UEFA Euro", 51),
    ("2026", "FIFA World Cup", 104),
    ("2018", "FIFA World Cup", 64),
]:
    games = {
        key(m): m for m in results if m["date"].startswith(y) and m["tournament"] == t
    }
    assert len(games) == n
    goals = [r for r in scorers if key(r) in games]
    for k, m in games.items():
        for side in ("home", "away"):
            assert sum(
                key(g) == k and g["team"] == m[side + "_team"] for g in goals
            ) == int(m[side + "_score"])
    assert all(
        g["penalty"] in ("TRUE", "FALSE")
        and g["own_goal"] in ("TRUE", "FALSE")
        and g["scorer"] not in ("", "NA")
        for g in goals
    )
    save(
        t + " " + y,
        n,
        "International Results",
        [
            (
                g["scorer"] + g["team"],
                g["scorer"],
                g["team"],
                int(g["penalty"] == "TRUE"),
                str(key(g)),
            )
            for g in goals
            if g["own_goal"] == "FALSE"
        ],
    )
leagues = {
    "ES1": "La Liga",
    "GB1": "Premier League",
    "L1": "Bundesliga",
    "IT1": "Serie A",
    "FR1": "Ligue 1",
}
games = {}
names = {}
events = C.defaultdict(list)
totals = C.Counter()
for m in read("games.gz"):
    l, y = m["competition_id"], m["season"]
    if (
        l in leagues
        and (y in ("2023", "2024", "2025") or (l == "ES1" and y == "2015"))
        and (l, y) != ("FR1", "2025")
    ):
        games[m["game_id"]] = m
for r in read("appearances.gz"):
    names.setdefault(r["player_id"], r["player_name"])
    if r["game_id"] in games:
        names[r["player_id"]] = r["player_name"]
for e in read("game_events.gz"):
    i = e["game_id"]
    if i not in games or e["type"] != "Goals":
        continue
    m = games[i]
    totals[i] += 1
    if "own-goal" in e["description"].lower():
        continue
    p = e["player_id"]
    d = e["description"].split(",")
    events[m["competition_id"], m["season"]].append(
        (
            p,
            names.get(p, "?"),
            e["club_name"],
            int(len(d) > 1 and d[1].strip() == "Penalty"),
            i,
        )
    )
for (l, y), a in sorted(events.items()):
    ids = [i for i, m in games.items() if (m["competition_id"], m["season"]) == (l, y)]
    assert len(ids) == (306 if l in ("FR1", "L1") else 380)
    assert all(
        totals[i] == int(games[i]["home_club_goals"]) + int(games[i]["away_club_goals"])
        for i in ids
    )
    print([r for r in a if r[1] == "?"])
    if any(r[1] == "?" for r in a):
        continue
    save(
        leagues[l] + " " + y + "/" + str(int(y) + 1)[2:],
        len(ids),
        "Transfermarkt Datasets",
        a,
    )
Path("snapshot.json").write_text(json.dumps(data, ensure_ascii=False))
