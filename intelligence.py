"""Fit a small intent classifier, create a SQL analytical layer and export browser assets."""

from pathlib import Path
import json, sqlite3, re, math

ROOT = Path(__file__).parent


def read(f):
    return json.loads((ROOT / f).read_text())


def data():
    d = read("snapshot.json")
    for k, v in read("analysis.json").items():
        d[k].update(players=v, source="StatsBomb Open Data")
    for k, v in read("clubs.json")["clubs"].items():
        d[k].update(players=v, club=True)
    return d


def database(d):
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute(
        "CREATE TABLE player(edition TEXT, id INT, name TEXT, team TEXT, goals INT, pens INT, assists INT, minutes INT, shots INT, xg REAL, chances INT, cutoff INT, PRIMARY KEY(edition,id))"
    )
    for k, v in d.items():
        cutoff = 900 if (v.get("club") or k.startswith("La Liga")) else 180
        for idx, p in enumerate(v["players"]):
            t = p + [None] * 16
            con.execute(
                "INSERT INTO player VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    k,
                    idx,
                    t[0],
                    t[1],
                    t[2],
                    t[3],
                    t[5],
                    t[11],
                    t[7],
                    t[6],
                    t[14],
                    cutoff,
                ),
            )
    con.executescript((ROOT / "analytics.sql").read_text())
    con.execute("PRAGMA query_only=ON")
    return con


def fit():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.svm import LinearSVC

    bank = read("intents.json")
    X = []
    y = []
    for label, phrases in bank.items():
        for s in phrases:
            X.append(s)
            y.append(label)
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), sublinear_tf=False)
    m = LinearSVC(C=2, class_weight="balanced", random_state=10).fit(
        vec.fit_transform(X), y
    )
    return dict(
        names=m.classes_.tolist(),
        bias=m.intercept_.round(6).tolist(),
        weights={
            k: [round(float(vec.idf_[j]), 6), *m.coef_[:, j].round(6).tolist()]
            for k, j in vec.vocabulary_.items()
        },
    )


if __name__ == "__main__":
    d = data()
    db = database(d)
    ratings = {}
    for k, v in d.items():
        a = [None] * len(v["players"])
        for t in db.execute("SELECT * FROM ratings WHERE edition=?", (k,)):
            a[t["id"]] = [
                t["score"],
                t["place"],
                t["population"],
                round(t["scoring"] * 100, 1),
                round(t["supply"] * 100, 1),
            ]
        ratings[k] = a
    (ROOT / "intelligence.json").write_text(
        json.dumps(dict(classifier=fit(), ratings=ratings), separators=(",", ":"))
    )
    print(db.execute("select count(*) from ratings").fetchone()[0])
