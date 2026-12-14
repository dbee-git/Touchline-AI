"""Player-level seasonal features. Targets are next-season G+A per 90."""

import sys, json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

base = Path(sys.argv[1])
leagues = {
    "ES1": "La Liga",
    "GB1": "Premier League",
    "L1": "Bundesliga",
    "IT1": "Serie A",
    "FR1": "Ligue 1",
}
g = pd.read_csv(base / "games.gz", usecols=["game_id", "season", "competition_id"])
g = g[
    g.competition_id.isin(leagues)
    & (g.season >= 2017)
    & ~((g.competition_id == "FR1") & (g.season == 2025))
]
a = (
    pd.read_csv(base / "appearances.gz")
    .drop(columns="competition_id")
    .merge(g, on="game_id", validate="many_to_one")
)
assert not a.duplicated(["game_id", "player_id"]).any()
assert not a[["goals", "assists", "minutes_played"]].isna().any().any()
a["full"] = a.minutes_played >= 75
a["contributor"] = (a.goals + a.assists) > 0


def group(keys):
    x = (
        a.groupby(keys)
        .agg(
            goals=("goals", "sum"),
            assists=("assists", "sum"),
            minutes=("minutes_played", "sum"),
            apps=("game_id", "size"),
            full=("full", "sum"),
            active=("contributor", "sum"),
            name=("player_name", "last"),
        )
        .reset_index()
    )
    x["rate"] = (x.goals + x.assists) * 90 / x.minutes.clip(lower=1)
    x["mpg"] = x.minutes / x.apps
    return x


x = group(["season", "player_id"])
x = x[x.minutes >= 900].copy()
x["previous"] = (
    x.set_index(["player_id", "season"])
    .rate.reindex(pd.MultiIndex.from_arrays([x.player_id, x.season - 1]))
    .values
)
y = x[["season", "player_id", "rate"]].copy()
y.season -= 1
z = x.merge(y.rename(columns={"rate": "target"}), on=["season", "player_id"])
features = [
    "goals",
    "assists",
    "minutes",
    "apps",
    "full",
    "active",
    "rate",
    "mpg",
    "previous",
]


def fit(train):
    return HistGradientBoostingRegressor(
        max_iter=90,
        max_leaf_nodes=10,
        learning_rate=0.065,
        l2_regularization=3,
        random_state=42,
        early_stopping=False,
    ).fit(train[features], train.target)


train = z[z.season < 2024]
test = z[z.season == 2024]
pred = fit(train).predict(test[features]).clip(0)
score = dict(
    train=len(train),
    test=len(test),
    mae=round(mean_absolute_error(test.target, pred), 4),
    baseline=round(mean_absolute_error(test.target, test.rate), 4),
)
print(score, flush=True)
final = x[x.season == 2025].copy()
final["pred"] = fit(z).predict(final[features]).clip(0)
preds = {r.player_id: round(r.pred, 3) for r in final.itertuples()}
events = pd.read_csv(
    base / "events.gz",
    usecols=["game_id", "club_id", "club_name", "type", "description", "player_id"],
)
events = events[
    events.type.eq("Goals")
    & ~events.description.str.contains("Own-goal", case=False, na=False)
].merge(g, on="game_id")
teams = (
    events.drop_duplicates(["club_id", "season"])
    .set_index(["club_id", "season"])
    .club_name.to_dict()
)
a["team"] = [teams.get(k, "") for k in zip(a.player_club_id, a.season)]
clubs = group(["season", "competition_id", "player_id"])
d = json.load(open("snapshot.json"))
extra = {}
for (year, code), frame in clubs[clubs.season >= 2023].groupby(
    ["season", "competition_id"]
):
    title = f"{leagues[code]} {year}/{str(year+1)[2:]}"
    if title not in d:
        continue
    ev = events[(events.season == year) & (events.competition_id == code)]
    goals = ev.groupby("player_id").size()
    pens = (
        ev[ev.description.str.split(",").str[1].str.strip() == "Penalty"]
        .groupby("player_id")
        .size()
    )
    games = ev.groupby("player_id").game_id.nunique()
    names = (
        a[(a.season == year) & (a.competition_id == code)]
        .groupby("player_id")
        .team.agg(lambda xs: ", ".join(sorted(set(xs) - {""})))
    )
    rows = []
    for r in frame.itertuples():
        pid = r.player_id
        if goals.get(pid, 0) != r.goals or not names.get(pid):
            print("mismatch", title, r.name, r.goals, goals.get(pid, 0), names.get(pid))
            break
        rows.append(
            [
                r.name,
                names[pid],
                int(r.goals),
                int(pens.get(pid, 0)),
                int(games.get(pid, 0)),
                int(r.assists),
                None,
                None,
                None,
                None,
                int(r.apps),
                int(r.minutes),
                None,
                None,
                None,
                preds.get(pid) if year == 2025 and r.minutes >= 900 else None,
            ]
        )
    else:
        assert sum(r[2] for r in rows) == len(ev)
        extra[title] = sorted(rows, key=lambda p: (-p[2], p[0]))
print(len(extra), [p for p in extra.get("La Liga 2025/26", []) if "Yamal" in p[0]])
# Serialize split rules for equivalent local browser inference (scikit-learn 1.8).
model = fit(z)
forest = []
for iteration in model._predictors:
    tree = []
    for n in iteration[0].nodes:
        tree.append(
            [float(n["value"])]
            if n["is_leaf"]
            else [
                int(n["feature_idx"]),
                float(np.clip(n["num_threshold"], -1e30, 1e30)),
                int(n["left"]),
                int(n["right"]),
                bool(n["missing_go_to_left"]),
            ]
        )
    forest.append(tree)
vectors = {
    int(pid): [None if pd.isna(v) else float(v) for v in row]
    for pid, row in zip(final.player_id, final[features].values)
}
for title, rows in extra.items():
    if not title.endswith("2025/26"):
        continue
    code = next(k for k, v in leagues.items() if title.startswith(v + " "))
    frame = clubs[(clubs.season == 2025) & (clubs.competition_id == code)]
    for r in rows:
        if r[15] is None:
            continue
        matches = frame[
            (frame.name == r[0]) & (frame.goals == r[2]) & (frame.minutes == r[11])
        ]
        if len(matches) != 1:
            continue
        r.append(vectors[int(matches.iloc[0].player_id)])
Path("clubs.json").write_text(
    json.dumps(
        dict(
            score=score,
            clubs=extra,
            model={
                "trees": forest,
                "bias": float(model._baseline_prediction[0, 0]),
                "features": features,
            },
        ),
        ensure_ascii=False,
        allow_nan=False,
    )
)
