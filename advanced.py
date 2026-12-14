"""Compile competition summaries from StatsBomb Open Data for personal research."""

import json, collections, time
from fetch import get
from pathlib import Path

aliases = {
    "Lionel Andrés Messi Cuccittini": "Lionel Messi",
    "Cristiano Ronaldo dos Santos Aveiro": "Cristiano Ronaldo",
    "Luis Alberto Suárez Díaz": "Luis Suárez",
    "Kylian Mbappé Lottin": "Kylian Mbappé",
    "Neymar da Silva Santos Junior": "Neymar",
    "Daniel Olmo Carvajal": "Dani Olmo",
    "Karim Benzema": "Karim Benzema",
    "Cody Mathès Gakpo": "Cody Gakpo",
    "Rodrigo Hernández Cascante": "Rodri",
    "Lamine Yamal Nasraoui Ebana": "Lamine Yamal",
    "Gareth Frank Bale": "Gareth Bale",
    "Luka Modrić": "Luka Modrić",
    "Vinícius José Paixão de Oliveira Júnior": "Vinícius Júnior",
    "Raphael Dias Belloli": "Raphinha",
}


def compile_scope(code, expected):
    matches = json.load(get("matches/" + code).open())
    assert len({m["match_id"] for m in matches}) == expected == len(matches)
    table = {}
    for match in matches:
        path = Path("/tmp/events_" + str(match["match_id"]))
        if not path.exists():
            for _ in range(120):
                if path.exists():
                    break
                time.sleep(1)
        events = json.load(path.open())
        assert len({e["id"] for e in events}) == len(events)
        sides = [match[t + "_team"][t + "_team_name"] for t in ("home", "away")]
        goals = collections.Counter()
        on = {}
        scored = set()
        length = 120 if any(e["period"] == 4 for e in events) else 90

        def row(p):
            name = p["name"]
            return table.setdefault(
                (p["id"], team), [aliases.get(name, name), team] + [0] * 13
            )

        def enter(p, t):
            row(p)[10] += 1
            on[p["id"]] = t

        def leave(p, t):
            if p["id"] in on:
                row(p)[11] += max(0, t - on.pop(p["id"]))

        for e in events:
            if e["period"] > 4:
                continue
            typ = e["type"]["name"]
            team = e["team"]["name"]
            t = min(e["minute"], [0, 45, 90, 105, 120][e["period"]])
            if typ == "Starting XI":
                for s in e["tactics"]["lineup"]:
                    enter(s["player"], 0)
            if typ == "Own Goal Against":
                goals[sides[1 - sides.index(team)]] += 1
            if "player" not in e:
                continue
            p = e["player"]
            r = row(p)
            if typ == "Substitution":
                leave(p, t)
                enter(e["substitution"]["replacement"], t)
            if any(
                e.get(k, {}).get("card", {}).get("name")
                in ("Red Card", "Second Yellow")
                for k in ("bad_behaviour", "foul_committed")
            ):
                leave(p, t)
            if typ == "Shot":
                s = e["shot"]
                r[6] += s["statsbomb_xg"]
                r[7] += 1
                if s["outcome"]["name"] == "Goal":
                    goals[team] += 1
                    r[2] += 1
                    r[3] += s["type"]["name"] == "Penalty"
                    r[4] += p["id"] not in scored
                    scored.add(p["id"])
                    r[12] += t >= 80
                    r[13] += s.get("body_part", {}).get("name") == "Head"
            if typ == "Pass":
                s = e["pass"]
                r[5] += bool(s.get("goal_assist"))
                r[8] += "outcome" not in s
                r[9] += 1
                r[14] += bool(s.get("shot_assist") or s.get("goal_assist"))
        assert [goals[s] for s in sides] == [
            match["home_score"],
            match["away_score"],
        ], match["match_id"]
        for (pid, _), r in table.items():
            if pid in on and r[1] in sides:
                r[11] += length - on.pop(pid)
    rows = [r for r in table.values() if r[10]]
    for r in rows:
        r[6] = round(r[6], 3)
    return sorted(rows, key=lambda r: (-r[2], r[0]))


if __name__ == "__main__":
    d = {}
    for code, title, n in [
        ("43/106", "FIFA World Cup 2022", 64),
        ("55/282", "UEFA Euro 2024", 51),
        ("11/27", "La Liga 2015/16", 380),
    ]:
        d[title] = compile_scope(code, n)
        print(title, len(d[title]), d[title][:3], flush=True)
        Path("analysis.json").write_text(json.dumps(d, ensure_ascii=False))
