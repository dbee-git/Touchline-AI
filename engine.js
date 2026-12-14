const $ = (id) => document.getElementById(id),
  esc = (x) =>
    String(x)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
const norm = (s) =>
  String(s)
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replaceAll("ø", "o")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
const labels = [
  "Goals",
  "Non-penalty goals",
  "Penalties scored",
  "Scoring matches",
  "Assists",
  "Goals + assists",
  "Expected goals",
  "Goals minus xG",
  "Shots",
  "Completed passes",
  "Pass accuracy",
  "Appearances",
  "Minutes (est.)",
  "Goals per 90",
  "Late goals",
  "Headers scored",
  "Chances created",
  "Shot conversion",
];
const val = (p, i) =>
  [
    p[2],
    p[2] - p[3],
    p[3],
    p[4],
    p[5],
    p[2] + p[5],
    p[6],
    p[2] - p[6],
    p[7],
    p[8],
    p[9] ? (100 * p[8]) / p[9] : null,
    p[10],
    p[11],
    p[11] ? (90 * p[2]) / p[11] : null,
    p[12],
    p[13],
    p[14],
    p[7] ? (100 * p[2]) / p[7] : null,
  ][i];
const round = (n) => Math.round(n * 100) / 100,
  fmt = (n, i) =>
    n == null ? "—" : round(n) + ([10, 17].includes(i) ? "%" : "");
let edition,
  rows,
  club,
  deep,
  metrics,
  A,
  B,
  mode = 1,
  model = "",
  last = [],
  generation = 0,
  pages = [],
  reportName = "",
  chat = [];
const local = ["127.0.0.1","localhost","[::1]"].includes(location.hostname),
  el = $("app"),
  side = $("side"),
  scope = $("scope");
const terms = [
  [1, "non penalty goals?|npg|goals? (?:excluding|without) (?:pens|penalties)"],
  [13, "goals? per 90|goals? per ninety"],
  [5, "g a|ga|goals? (?:and |plus )?assists?|goal contributions?"],
  [7, "goals? minus xg|xg overperformance|outperformed xg"],
  [6, "xg|expected goals?"],
  [10, "pass accuracy|pass completion(?: rate)?"],
  [17, "shot conversion(?: rate)?"],
  [16, "chances? created|chances?"],
  [14, "late goals?"],
  [15, "headers?(?: scored)?|headed goals?"],
  [3, "scoring matches|scoring games"],
  [2, "penalties(?: scored)?|pens|penalty goals?"],
  [4, "assists?"],
  [8, "shots?"],
  [9, "(?:completed )?passes(?: completed)?"],
  [11, "appearances|games played"],
  [12, "minutes(?: played)?"],
  [0, "goals?|scorers?|scores?|scored|outscored"],
];
function metric(s) {
  for (let [i, re] of terms)
    if (new RegExp("\\b(?:" + re + ")\\b").test(s)) return i;
  return -1;
}
function names(s) {
  let found = [],
    used = " " + s + " ";
  let entries = rows.map((p, i) => [norm(p[0]), i]);
  for (let [full, i] of [...entries].sort(
    (a, b) => b[0].length - a[0].length,
  )) {
    if (used.includes(" " + full + " ")) {
      if (entries.filter((e) => e[0] === full).length > 1)
        throw Error(
          "That name matches multiple players. Use the Compare selectors.",
        );
      found.push([s.indexOf(full), i]);
      used = used.replace(" " + full + " ", "  ");
    }
  }
  for (let w of used.split(" ")) {
    if (
      w.length < 3 ||
      [
        "and",
        "did",
        "who",
        "how",
        "most",
        "top",
        "the",
        "has",
        "had",
        "for",
        "more",
        "with",
        "than",
        "got",
      ].includes(w)
    )
      continue;
    let hits = entries.filter(([n]) => n.split(" ").at(-1) === w);
    if (hits.length > 1)
      throw Error("Multiple players match “" + w + "”. Use the full name.");
    if (hits.length) found.push([s.indexOf(w), hits[0][1]]);
  }
  return [...new Set(found.sort((a, b) => a[0] - b[0]).map((x) => x[1]))];
}
function ranking(i) {
  const threshold = club || edition.startsWith("La") ? 900 : 180;
  return rows
    .filter(
      (p) =>
        val(p, i) != null &&
        (i !== 13 || p[11] >= threshold) &&
        (i !== 10 || p[9] >= 30) &&
        (i !== 17 || p[7] >= 5),
    )
    .sort((a, b) => val(b, i) - val(a, i));
}
const note = (i) =>
  ({
    13:
      "At least " +
      (club || edition.startsWith("La") ? 900 : 180) +
      " estimated minutes",
    10: "At least 30 passes",
    17: "At least 5 shots",
  })[i] || "";
function rankHTML(i, n = 5) {
  const list = ranking(i),
    cut = val(list[Math.min(n, list.length) - 1], i);
  let rank = 0;
  return (
    "<h2>" +
    labels[i] +
    "</h2><small>" +
    esc(edition) +
    " · Ties included " +
    note(i) +
    "</small>" +
    list
      .filter((p) => val(p, i) >= cut)
      .map((p, j) => {
        if (!j || val(p, i) !== val(list[j - 1], i)) rank = j + 1;
        return (
          '<div class="rank"><small>' +
          rank +
          "</small><div><b>" +
          esc(p[0]) +
          "</b><small>" +
          esc(p[1]) +
          '</small></div><span class="number">' +
          fmt(val(p, i), i) +
          "</span></div>"
        );
      })
      .join("")
  );
}
function bars(a, b, indices) {
  return indices
    .map((i) => {
      let x = val(a, i),
        y = val(b, i),
        mx = Math.max(Math.abs(x), Math.abs(y), 0.0001),
        bar = (n) =>
          '<div><i style="width:' +
          (Math.abs(n || 0) * 100) / mx +
          '%"></i></div>';
      return (
        '<div class="stat"><div class="line"><b>' +
        fmt(x, i) +
        "</b><span>" +
        labels[i] +
        "</span><b>" +
        fmt(y, i) +
        '</b></div><div class="bar">' +
        bar(x) +
        bar(y) +
        "</div></div>"
      );
    })
    .join("");
}
function verdict(p, i, op, n, q = null) {
  let x = val(p, i);
  if (x == null || n == null || !Number.isFinite(n))
    throw Error("Insufficient evidence for that rate.");
  let yes = {
    "=": x === n,
    ">": x > n,
    "<": x < n,
    ">=": x >= n,
    "<=": x <= n,
  }[op];
  if (yes == null) throw Error("Choose a comparison.");
  return (
    '<span class="pill ' +
    (yes ? "ok" : "") +
    '">' +
    (yes ? "TRUE" : "FALSE") +
    " · THIS EDITION</span><h2>" +
    esc(p[0]) +
    " · " +
    labels[i] +
    " = " +
    fmt(x, i) +
    "</h2><p>Checked " +
    x.toFixed(3).replace(/\.?0+$/, "") +
    " " +
    esc(op) +
    " " +
    n +
    (q ? " (" + esc(q[0]) + ")" : "") +
    "</p>" +
    evidence(p, i)
  );
}
function evidence(p, i) {
  return (
    "<small>" +
    esc(p[1]) +
    " · " +
    esc(edition) +
    "</small><p>" +
    p[2] +
    " goals − " +
    p[3] +
    " penalties = " +
    (p[2] - p[3]) +
    " non-penalty goals." +
    (club
      ? " " +
        p[5] +
        " assists · " +
        p[10] +
        " appearances · " +
        p[11] +
        " minutes."
      : deep
        ? " " +
          p[5] +
          " assists · " +
          p[7] +
          " shots · " +
          p[6] +
          " xG · " +
          p[8] +
          "/" +
          p[9] +
          " passes completed · " +
          p[11] +
          " estimated minutes."
        : "") +
    "</p>"
  );
}
function evaluatePlan(action, ids, i, n = 5, op = "=", num = null) {
  if (!available(i))
    throw Error(
      "This metric is unavailable here. Try La Liga 2015/16, World Cup 2022 or Euro 2024 for detailed stats.",
    );
  if (action === "rank" && !ids.length) {
    last = [];
    return rankHTML(i, n);
  }
  if (!ids.length || ids.length > 2)
    throw Error(
      "Use one or two players listed in this edition. Missing records do not imply zero.",
    );
  let [p, q] = ids.map((id) => rows[id]);
  last = ids;
  if (action === "verify" && (!q || num === null))
    return verdict(p, i, op, q ? val(q, i) : num, q);
  if (action === "compare" && q) {
    let x = val(p, i),
      y = val(q, i);
    return (
      "<h2>" +
      esc(p[0]) +
      " vs " +
      esc(q[0]) +
      "</h2><p>" +
      labels[i] +
      " · " +
      (x == null || y == null
        ? "Incomplete data"
        : x === y
          ? "Level"
          : esc((x > y ? p : q)[0]) + " leads by " + fmt(Math.abs(x - y), i)) +
      "</p>" +
      bars(p, q, [
        ...new Set([
          i,
          0,
          1,
          ...(deep ? [4, 6, 8] : club ? [4, 5, 11] : [2, 3]),
        ]),
      ])
    );
  }
  if (action === "player" && !q)
    return (
      "<h2>" +
      esc(p[0]) +
      '</h2><div class="big">' +
      fmt(val(p, i), i) +
      "</div>" +
      labels[i] +
      "<p></p>" +
      evidence(p, i)
    );
  throw Error("Please specify each player and one measurable claim.");
}
function interpret(raw, checking = false) {
  raw = cleanQuestion(raw);
  if (
    /\b(?:goals?|scored) (?:at (?!least|most)|after|before|during the|from outside|in extra)|\b(?:per half|last \d+|this year|only in|without penalties and|corners|keeper|goal difference|offside|shots on|won|defensive|injury|penalties missed)\b/i.test(
      raw,
    )
  )
    throw Error("That filter isn't available. Try one season total.");

  let s = norm(
    raw.replaceAll("+", " plus ").replace(/\bcr7\b/gi, "Cristiano Ronaldo"),
  );
  if (!s) throw Error("Enter a question first.");
  let current = norm(edition);
  s = s
    .replace(current, "")
    .replace(current.replace("fifa ", "").replace("uefa ", ""), "")
    .trim();
  if (
    /\b(19\d\d|20\d\d|world cup|la liga|league|euro|serie a|bundesliga|season|career|all time|yesterday|today|last year|ucl|finals?|against|home|away|group stage|knockout|first half|second half|away games?|friendly|friendlies|free kicks?|left foot|right foot|outside|inside|open play|home games?|qualifiers?|first leg|second leg|extra time|stoppage time|shootouts?|last minute|in a row|winning|win|wins|points|offsides?|crosses|per 90 minutes played|touches|goalkeeper|goals conceded|conceded|clean sheets?|yellow cards?|yellow|red cards?|tackles?|dribbles?|saves?|offsides?|best|worst|missed|xg per|per game|per match|on target|hat tricks?)\b/.test(
      s,
    )
  )
    throw Error(
      "That scope or filter is unsupported. Select one edition above and ask for a listed metric.",
    );
  let i = metric(s),
    ids = names(s);
  if (/\b(least|fewest|lowest)\b/.test(s) && !s.includes("at least"))
    throw Error("Only highest-first rankings are available.");
  if (i < 0 && /\b(compare|vs|versus|stats|profile)\b/.test(s)) i = 0;
  if (i < 0 && /\b(score|scored)\b/.test(s)) i = 0;
  if (!ids.length && /^(and |what about |how about |their |his |he )/.test(s))
    ids = last;
  if (ids.length === 1 && /\b(?:what about|how about)\b/.test(s) && i === -1)
    i = 0;
  let top = s.match(/\btop (\d+)\b/);
  if (
    /\b(by|from|for|in) (barcelona|real madrid|spain|argentina|france|england|germany|brazil|portugal)\b/.test(
      s,
    )
  )
    throw Error(
      "Team-specific filters are not supported. Choose a player or an edition-wide ranking.",
    );
  if (
    !checking &&
    !ids.length &&
    /\b(top|leader|leaders|highest|most|rank|ranking|leaderboard|leading)\b/.test(
      s,
    )
  ) {
    if (
      /\b(for|by team|among|from|in the|team|club|under|over|at least|more than)\b/.test(
        s,
      )
    )
      throw Error("Only edition-wide player rankings are supported.");
    let n = top ? +top[1] : 5;
    if (n < 1 || n > 20) throw Error("Choose a top list from 1 to 20.");
    return evaluatePlan("rank", [], i, n);
  }
  let nums =
    raw
      .replace(/ligue 1/gi, "")
      .replace(/\b(?:19|20)\d\d(?:\/\d\d)?\b|per 90|cr7/gi, "")
      .match(/-?\d+(?:\.\d+)?/g) || [];
  if ((checking || nums.length) && ids.length) {
    let rest = " " + s + " ";
    for (let id of ids) {
      let full = norm(rows[id][0]);
      rest = rest.includes(" " + full + " ")
        ? rest.replace(" " + full + " ", " ")
        : rest.replace(" " + full.split(" ").at(-1) + " ", " ");
    }
    if (
      rest
        .trim()
        .split(/\s+/)
        .some(
          (w) =>
            !/^([0-9]+|is|it|true|that|did|does|have|had|has|was|were|he|got|recorded|made|score|scored|outscored|exactly|at|least|most|over|under|more|fewer|less|than|above|below|higher|lower|equal|same|as|the|goals?|assists?|and|plus|g|a|ga|contributions?|penalties|pens|non|penalty|npg|expected|xg|shots?|completed|passes|pass|accuracy|appearances|minutes|played|per|late|headers?|headed|chances|created|scoring|matches|games|conversion|rate|in|during|this|tournament|edition|verify|check|claim)$/.test(
              w,
            ),
        )
    )
      throw Error(
        "Unsupported claim detail. Use the numeric claim builder or one of the examples.",
      );
    if (
      /\b(goals?|scored)\b.*\b(assists?|shots?|passes)\b/.test(rest) &&
      ![4, 5, 8, 9].includes(i)
    )
      throw Error("Please check one metric at a time.");
  }
  if (
    nums.length > 1 ||
    /\b(not|never|didn t|didnt|or more|combined|together)\b/.test(s)
  )
    throw Error("Please use one positive claim with a single metric.");
  let op =
    /\bat least\b/.test(s) || raw.includes(">=")
      ? ">="
      : /\bat most\b/.test(s) || raw.includes("<=")
        ? "<="
        : /\b(more|over|above|outscored|higher|exceeded)\b/.test(s) ||
            raw.includes(">")
          ? ">"
          : /\b(less|fewer|under|below|lower)\b/.test(s) || raw.includes("<")
            ? "<"
            : "=";
  if (ids.length === 2) {
    if (nums.length)
      throw Error("Compare two players without a numeric target.");
    if (
      (checking || /^(did|has|is|was) /.test(s)) &&
      op === "=" &&
      !/\b(equal|same|tied)\b/.test(s)
    )
      throw Error("Specify more, fewer or equal.");
    return evaluatePlan(
      checking ||
        /^(did|has|is|was) /.test(s) ||
        (!s.startsWith("who") && op !== "=")
        ? "verify"
        : "compare",
      ids,
      i,
      5,
      op,
    );
  }
  if (
    nums.length &&
    /\b(vs|versus|than [a-z]+)\b/.test(s) &&
    !s.match(/than \d/)
  )
    throw Error("Check the second player name.");
  if (
    nums.length &&
    /\b(more|less|fewer|higher|lower)\b/.test(s) &&
    !s.includes("than")
  )
    throw Error("Use “more than” or “fewer than” with a number.");
  if (nums.length) return evaluatePlan("verify", ids, i, 5, op, +nums[0]);
  if (checking) throw Error("Include a number or compare two players.");
  if (/\b(vs|versus|than|compare)\b/.test(s))
    throw Error("I could not identify both players. Try their full names.");
  return evaluatePlan("player", ids, i);
}
