const AI = __INTELLIGENCE__;
let online = false,
  semantic = false;
const tasks = {
  rating: "Attacking output",
  open: "Removing penalties",
  creation: "Chance creation",
  workload: "Equal playing time",
  finishing: "Finishing efficiency",
  overall: "Direct contributions",
};
const fields = {
  npg: "Non-penalty goals",
  npg90: "Non-penalty goals per 90",
  pens: "Penalties scored",
  goals: "Goals",
  a90: "Assists per 90",
  assists: "Assists",
  minutes: "Minutes",
  chances: "Chances created",
  score: "Attack rating",
  place: "Rating rank (lower is better)",
  conversion: "Shot conversion (%)",
  difference: "Goals minus xG",
  xg: "Expected goals",
  shots: "Shots",
  ga90: "G+A per 90",
  contributions: "Goals plus assists",
};
const plans = {
  rating: ["score", "place", "npg90", "a90"],
  open: ["npg", "npg90", "pens", "goals"],
  creation: ["assists", "a90", "chances", "minutes"],
  workload: ["ga90", "minutes", "contributions"],
  finishing: ["shots", "conversion", "xg", "difference", "goals"],
  overall: ["contributions", "ga90", "npg", "assists", "minutes"],
};
const cutoff = () => (deep && !edition.startsWith("La") ? 180 : 900);
function rating(p) {
  return AI.ratings[edition][rows.indexOf(p)];
}
function ratingPanel(p) {
  if (!available(4)) return "";
  let r = rating(p);
  if (!r)
    return (
      '<p class="sub sep">Attack rating requires ' +
      cutoff() +
      " minutes in this edition.</p>"
    );
  return (
    '<div class="sep"><div class="line"><span>Attack rating <small>· #' +
    r[1] +
    " of " +
    r[2] +
    '</small></span><b class="pink">' +
    r[0].toFixed(1) +
    ' / 100</b></div><div class="track space"><i style="width:' +
    r[0] +
    '%"></i></div><details class="space"><summary>Why this score?</summary><p>Per 90 minutes, ' +
    esc(p[0]) +
    " beats " +
    r[3] +
    "% of eligible peers for non-penalty goals and " +
    r[4] +
    "% for assists. We weight those percentiles 60% and 40%. Ties do not count as wins.</p><p>All positions · " +
    cutoff() +
    "+ minutes · " +
    esc(edition) +
    '. This is a hand-designed attacking index. It doesn’t measure defending, overall ability or match form.</p></details><button class="link space" onclick="openAnalyst()">Compare attacking output →</button></div>'
  );
}
function openAnalyst() {
  go(0);
  $("query").value =
    "Compare the attacking ratings of " + rows[A][0] + " and " + rows[B][0];
  runAsk();
}
function topRatings() {
  const group = rows.filter(rating).sort((p, q) => rating(p)[1] - rating(q)[1]);
  if (!group.length) return "";
  return (
    '<div class="card"><h3>Top attacking ratings</h3><small>Non-penalty scoring and assists per 90 · ' +
    cutoff() +
    "+ minutes</small>" +
    group
      .slice(0, 5)
      .map(
        (p) =>
          '<button class="rowBtn" onclick="selectRow(' +
          rows.indexOf(p) +
          ')">' +
          kit(p) +
          who(p) +
          '<b class="pink" style="margin-left:auto">' +
          rating(p)[0].toFixed(1) +
          "</b></button>",
      )
      .join("") +
    "</div>"
  );
}
// Mirror sklearn TfidfVectorizer(char_wb) followed by a one-vs-rest linear SVM.
function classify(text) {
  const { names, bias, weights } = AI.classifier,
    counts = new Map();
  for (let word of norm(text).split(" ")) {
    let s = " " + word + " ";
    for (let n = 3; n <= 4; n++) {
      for (let i = 0; i <= s.length - n; i++) {
        let g = s.slice(i, i + n);
        if (weights[g]) counts.set(g, (counts.get(g) || 0) + 1);
      }
      if (s.length <= n) break;
    }
  }
  let v = bias.slice(),
    scale =
      Math.sqrt(
        [...counts].reduce((a, [g, n]) => a + (weights[g][0] * n) ** 2, 0),
      ) || 1;
  for (let [g, n] of counts) {
    let [idf, ...coef] = weights[g];
    coef.forEach((w, j) => (v[j] += (w * n * idf) / scale));
  }
  let best = names.map((n, j) => [n, v[j]]).sort((a, b) => b[1] - a[1]);
  return {
    intent: best[0][0],
    margin: best[0][1] - best[1][1],
    strength: best[0][1],
  };
}
function readIntent(raw, s) {
  let original = norm(raw),
    q = norm(s)
      .replace(norm(edition), "")
      .replace(norm(edition).replace("fifa ", "").replace("uefa ", ""), "");
  if (
    /\b(against|career|last year|home|away|tackles?|offside|fouls?|missed|penalties missed|defensive|injuries|final|all time|live|unsupportedfilter|20\d\d|this season|not|never|first half|wins|cup|defender|xA|transfer|dribbles?)\b/i.test(
      q,
    )
  )
    return null;
  if (
    /\b(assists?|goals?|xg|minutes|shots?|pens)\b/.test(q) &&
    !/rating|without|excluding|remove|take away|ignore|strip|finishing|better|efficien|creative|equal|same time|adjust|reliant|per minute|penalt.*away/.test(
      original,
    )
  )
    return null;
  let forced =
    /\b(ratings?|rate him|rate her|rate them|attack index|rated|rate the|rate [a-z]+)\b/.test(
      q,
    ) && !q.includes("goal rate")
      ? "rating"
      : /\b(without|excluding|ignore|strip|remove|take away|reliant|depends?|relies|discount)\b/.test(
            original,
          ) && /pens|penalt|spot kick/.test(original)
        ? "open"
        : null;
  if (!forced && /\d/.test(q.replace("per 90", ""))) return null;
  let ids = names(q);
  if (
    !ids.length &&
    last.length &&
    /\b(they|their|them|he|his|she|her|him|what about|how about|and if|same two|now|instead)\b/.test(
      q,
    )
  )
    ids = last;
  if (!ids.length && forced === "rating" && /top|highest|rank|leader/.test(q))
    return { top: true };
  if (!ids.length || ids.length > 2) return null;
  if (ids.length === 1 && /\b(vs|versus|between|than|compare|either)\b/.test(q))
    return null;
  let clean = " " + q + " ";
  for (let id of ids) {
    let full = norm(rows[id][0]);
    clean = clean
      .replace(" " + full + " ", " ")
      .replace(" " + full.split(" ").at(-1) + " ", " ");
  }
  let c = classify(clean);
  if (
    !forced &&
    (c.intent === "other" ||
      c.margin < 0.22 ||
      c.strength < -0.55 ||
      !/(attack|clinical|creative|creat|set up|finis|chance|contribut|involve|produc|per minute|per ninety|efficien|same|equal|adjust|playing time|workload|deadl|provide|lethal|playmak|penalt|spot kick|end product|suppl|striker|outperform|offensive)/.test(
        clean,
      ))
  )
    return null;
  return {
    ids,
    intent: forced || c.intent,
    method: forced ? "Explicit request" : "Trained intent classifier",
  };
}
function measure(p, k) {
  if (k === "score") return rating(p)?.[0];
  if (k === "place") return rating(p)?.[1];
  if (k === "goals") return p[2];
  if (k === "pens") return p[3];
  if (k === "npg") return p[2] - p[3];
  if (!available(4)) return null;
  let v = {
    assists: p[5],
    minutes: p[11],
    contributions: p[2] + p[5],
    npg90: p[11] ? ((p[2] - p[3]) * 90) / p[11] : null,
    a90: p[11] ? (p[5] * 90) / p[11] : null,
    ga90: p[11] ? ((p[2] + p[5]) * 90) / p[11] : null,
  };
  if (deep)
    Object.assign(v, {
      chances: p[14],
      shots: p[7],
      xg: p[6],
      difference: p[2] - p[6],
      conversion: p[7] ? (100 * p[2]) / p[7] : null,
    });
  return v[k];
}
async function analyse(req, text) {
  if (req.top)
    return (
      topRatings() ||
      "Ratings need minutes and assists. Select a league season."
    );
  let { intent, ids } = req,
    pp = ids.map((id) => rows[id]),
    [p, q] = pp;
  let keys = plans[intent].filter((k) =>
    pp.every((t) => Number.isFinite(measure(t, k))),
  );
  if (intent === "rating" && !keys.includes("score"))
    throw Error(
      "Both minutes and assists are required. Minimum playing time here is " +
        cutoff() +
        " minutes.",
    );
  if (intent === "finishing" && !keys.includes("conversion"))
    throw Error(
      "Finishing needs shot data and at least one shot. Try La Liga 2015/16, World Cup 2022 or Euro 2024.",
    );
  if (
    !keys.length ||
    (!available(4) && intent !== "open") ||
    (intent === "workload" && !keys.includes("ga90"))
  )
    throw Error("Missing minutes or assists in this edition.");
  let trace = [req.method, "Check coverage", "Compute season metrics"],
    engine = "Browser";
  const selected = edition;
  if (online) {
    let result = await post("analyst", { edition, ids, text, intent });
    if (selected !== edition) return "";
    if (
      result.model_used &&
      [
        "goals",
        "pens",
        "npg",
        "minutes",
        "assists",
        "ga90",
        "npg90",
        "shots",
        "xg",
        "chances",
      ].includes(result.tool) &&
      !keys.includes(result.tool)
    )
      keys.push(result.tool);
    let tested =
      new Set(result.facts.map((f) => f.key)).size === keys.length &&
      result.facts.every(
        (f) =>
          keys.includes(f.key) &&
          f.values.length === pp.length &&
          f.values.every((n, j) => Math.abs(measure(pp[j], f.key) - n) < 0.001),
      );
    if (!tested || result.facts.length !== keys.length)
      throw Error("The two calculations disagree. No answer issued.");
    keys = result.facts.map((f) => f.key);
    trace = [req.method, ...result.trace, "Cross-check in browser"];
    engine = result.model_used ? "SQL + local LLM" : "SQL";
  }
  last = ids;
  let key = {
    finishing: "conversion",
    rating: "score",
    open: "npg",
    overall: "contributions",
    workload: "ga90",
    creation: "assists",
  }[intent];
  const lead = (k) =>
    !q
      ? esc(p[0])
      : Math.abs(measure(p, k) - measure(q, k)) < 0.000001
        ? "Both players"
        : esc(measure(p, k) > measure(q, k) ? p[0] : q[0]);
  let x = measure(p, key),
    y = q ? measure(q, key) : null;
  let title = q
    ? Math.abs(x - y) < 0.000001
      ? "Level on " + fields[key].toLowerCase()
      : lead(key) +
        " leads · " +
        round(Math.max(x, y)) +
        " vs " +
        round(Math.min(x, y))
    : esc(p[0]) + " · " + round(x);
  let explanation = {
    finishing:
      "Conversion measures the share of shots scored. " +
      (q && lead("difference") !== lead("conversion")
        ? "Goals minus xG gives a different result. "
        : "") +
      "Chance quality and shot volume matter.",
    rating:
      "60% non-penalty scoring percentile + 40% assist percentile. All positions, " +
      cutoff() +
      "+ minutes. This rates attacking production only.",
    open:
      q && lead("goals") !== lead("npg")
        ? "Removing penalties changes the result."
        : "Converted penalties have been subtracted from goals.",
    overall:
      "Goals and assists count equally. Playing more minutes can raise the total.",
    workload:
      "Goals plus assists divided by minutes, multiplied by 90. This compares output at equal playing time.",
    creation:
      "Assists depend on teammates converting shots." +
      (deep
        ? " Check chances created too."
        : " This edition lacks chance creation data."),
  }[intent];
  if (pp.some((t) => t[11] < cutoff()))
    explanation += " Small sample. Treat rates cautiously.";
  return (
    '<div class="tag">' +
    tasks[intent] +
    " · " +
    engine +
    "</div><h2>" +
    title +
    "</h2><b>" +
    fields[key] +
    "</b><p>" +
    explanation +
    '</p><div class="proof"><b>Evidence</b>' +
    pp.map((t) => "<b>" + esc(t[0]) + "</b>").join("") +
    (q ? "" : "<b></b>") +
    keys
      .map(
        (k) =>
          "<span>" +
          fields[k] +
          "</span>" +
          pp.map((t) => "<span>" + round(measure(t, k)) + "</span>").join("") +
          (q ? "" : "<span></span>"),
      )
      .join("") +
    '</div><details class="sep"><summary>How this answer was built</summary><p>' +
    trace.map(esc).join(" → ") +
    "</p></details>"
  );
}
