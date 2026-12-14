"""A small allowlisted football tool graph. The model never writes SQL."""

from intelligence import database, data
import json
from pydantic import BaseModel, Field
from fastapi import HTTPException

db = database(data())


class Request(BaseModel):
    edition: str = Field(max_length=72)
    ids: list[int] = Field(min_length=1, max_length=2)
    text: str = Field(min_length=1, max_length=450)
    intent: str = Field(max_length=32)


tools = {
    "finishing": ["shots", "conversion", "xg", "difference", "goals"],
    "creation": ["assists", "a90", "chances", "minutes"],
    "open": ["npg", "npg90", "pens", "goals"],
    "workload": ["ga90", "minutes", "contributions"],
    "rating": ["score", "place", "npg90", "a90"],
    "overall": ["contributions", "ga90", "npg", "assists", "minutes"],
}
columns = {
    "shots": "Shots",
    "conversion": "Shot conversion (%)",
    "xg": "Expected goals",
    "difference": "Goals minus xG",
    "goals": "Goals",
    "assists": "Assists",
    "a90": "Assists per 90",
    "chances": "Chances created",
    "minutes": "Minutes",
    "npg": "Non-penalty goals",
    "npg90": "Non-penalty goals per 90",
    "pens": "Penalties scored",
    "ga90": "G+A per 90",
    "contributions": "Goals plus assists",
    "score": "Attack rating",
    "place": "Rating rank (lower is better)",
}


def call(generate, prompt, payload, options):
    schema = {
        "type": "object",
        "properties": {"choice": {"type": "string", "enum": options}},
        "required": ["choice"],
        "additionalProperties": False,
    }
    choice = json.loads(generate(prompt, payload, schema))["choice"]
    if choice not in options:
        raise ValueError("Invalid selection")
    return choice


def run(r, generate=None):
    if r.intent not in tools or len(set(r.ids)) != len(r.ids):
        raise HTTPException(422, "Choose a supported question and distinct players.")
    players = []
    for idx in r.ids:
        t = db.execute(
            "SELECT name,minutes,assists,shots,cutoff FROM player WHERE edition=? AND id=?",
            (r.edition, idx),
        ).fetchone()
        if not t:
            raise HTTPException(422, "Player absent from selected edition.")
        players.append(dict(t))
    candidates = tools[r.intent].copy()
    trace = ["Resolve player IDs", "Check minutes and available metrics"]
    extra = None
    options = ["goals", "pens", "npg"]
    if all(p["assists"] is not None and p["minutes"] for p in players):
        options += ["minutes", "assists", "ga90", "npg90"]
    if all(p["shots"] is not None for p in players):
        options += ["shots", "xg", "chances"]
    options = [k for k in options if k not in candidates]
    if generate and options:
        try:
            extra = call(
                generate,
                "Choose one additional soccer statistic that helps answer the question. Use only the choices.",
                dict(
                    question=r.text,
                    already_included=candidates,
                    choices={k: columns[k] for k in options},
                ),
                options,
            )
            candidates.append(extra)
        except Exception:
            trace.append("Default metrics only")
    facts = {}
    for key in candidates:
        if key in ["score", "place"]:
            sql = "SELECT " + key + " FROM ratings WHERE edition=? AND id=?"
        else:
            expression = {
                "contributions": "goals+assists",
                "difference": "goals-xg",
            }.get(key, key)
            sql = "SELECT " + expression + " FROM rates WHERE edition=? AND id=?"
        results = [db.execute(sql, (r.edition, i)).fetchone() for i in r.ids]
        if all(z and z[0] is not None for z in results):
            facts[key] = [round(z[0], 3) for z in results]
    if r.intent == "rating" and "score" not in facts:
        raise HTTPException(422, "Rating unavailable for this sample.")
    if r.intent == "finishing" and "conversion" not in facts:
        raise HTTPException(
            422, "No shot data for one or both players. Try an event edition."
        )
    if r.intent in ("overall", "workload", "creation") and any(
        p["assists"] is None for p in players
    ):
        raise HTTPException(422, "This edition has no assist data.")
    if not facts:
        raise HTTPException(422, "Insufficient records.")
    trace.append("Calculate " + str(len(facts)) + " measures in SQL")
    ordered = list(facts)
    used = extra in facts
    if used:
        trace.append("Local model requested " + columns[extra])
    trace.append("Match every value to the selected player and season")
    return dict(
        names=[t["name"] for t in players],
        facts=[dict(key=k, label=columns[k], values=facts[k]) for k in ordered],
        trace=trace,
        model_used=used,
        tool=extra if used else None,
    )
