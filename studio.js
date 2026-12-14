const bench = BENCH;
function available(i) {
  return (
    i >= 0 &&
    i < labels.length &&
    (deep || i < 4 || (club && [4, 5, 11, 12, 13].includes(i)))
  );
}
function expandScope(s) {
  return s
    .replace(/\b(epl|prem|premier league)\b/gi, "Premier League")
    .replace(/\blaliga\b/gi, "La Liga")
    .replace(/\bwc\b/gi, "World Cup")
    .replace(/\b(20\d\d)[\-\/](?:20)?(\d\d)\b/g, "$1/$2")
    .replace(/\b(1[5-9]|2[0-5])[\-\/](\d\d)\b/g, "20$1/$2")
    .replace(/(20[0-9]{2}) (?:fifa )?world cup/gi, "world cup $1")
    .replace(/(20[0-9]{2}) (?:uefa )?euro/gi, "euro $1")
    .replace(
      /(20\d\d\/\d\d) (la liga|premier league|ligue 1|bundesliga|serie a)/i,
      "$2 $1",
    );
}
function distance(a, b) {
  let v = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let r = [i];
    for (let j = 1; j <= b.length; j++)
      r.push(
        Math.min(
          v[j] + 1,
          r[j - 1] + 1,
          v[j - 1] + (a[i - 1] !== b[j - 1] ? 1 : 0),
        ),
      );
    v = r;
  }
  return v[b.length];
}
function cleanQuestion(raw) {
  let s = expandScope(raw)
    .replace(
      /\b(?:set up|created) (?:the )?(?:most )?goals (?:for others|for teammates)\b/gi,
      "most assists",
    )
    .replace(
      /\bfinished (?:the )?most chances as a percentage\b/gi,
      "highest shot conversion",
    )
    .replace(
      /\bwho (?:appeared|played) (?:the )?most(?: games)?\??$/gi,
      "most appearances",
    )
    .replace(
      /\bwhose distribution was most accurate\b/gi,
      "highest pass accuracy",
    )
    .replace(
      /\bwho (?:supplied|delivered) (?:the )?final ball for goals\b/gi,
      "most assists",
    )
    .replace(/\bwho(?: was| is)? (?:the )?top goalscorer\b/gi, "top scorer")
    .replace(/\b(gols|goasl|gaols|goalz)\b/gi, "goals")
    .replace(/\b(asists|assits|assit|asssts)\b/gi, "assists")
    .replace(
      /\bfind the net|hit the back of the net|hit the net|bagged|netted|bag\b/gi,
      "score",
    )
    .replace(
      /\bhow many times did (.+?) score\b/i,
      "how many goals did $1 score",
    )
    .replace(
      /\bhow many times has (.+?) scored\b/i,
      "how many goals did $1 score",
    )
    .replace(
      /\bset up (?:a goal|goals)|supplied the final ball(?: for goals)?\b/gi,
      "assists",
    )
    .replace(/\bmost clinical finisher\b/gi, "highest shot conversion")
    .replace(/\bmost creative player\b/gi, "most assists")
    .replace(/\bhow many goal involvements\b/gi, "how many goal contributions")
    .replace(/\bhow many did (.+?) score\b/gi, "how many goals did $1 score")
    .replace(/\b(g\/a|g\+a)\b/gi, "goal contributions")
    .replace(/\b(pens|pen goals)\b/gi, "penalties");
  const aliases = {
    lamine: "Lamine Yamal",
    yamal: "Lamine Yamal",
    "lamine yamal": "Lamine Yamal",
    fermin: "Fermin Lopez",
    cr7: "Cristiano Ronaldo",
    "leo messi": "Lionel Messi",
    leo: "Lionel Messi",
    lm10: "Lionel Messi",
    kiki: "Kylian Mbappe",
    "mo salah": "Mohamed Salah",
    lewa: "Robert Lewandowski",
    erling: "Erling Haaland",
    "vini jr": "Vinicius Junior",
    raphinha: "Raphinha",
  };
  const full = rows.map((p) => norm(p[0]));
  for (let [key, target] of Object.entries(aliases)) {
    if ((" " + norm(s) + " ").includes(" " + norm(target) + " ")) continue;
    let hits = full.filter(
      (n) => n === norm(target) || n.startsWith(norm(target) + " "),
    );
    if (hits.length === 1)
      s = s.replace(new RegExp("\\b" + key + "\\b", "gi"), hits[0]);
  }
  let ignore = new Set(
    "barca barcelona madrid club clubs spurs manchester chelsea arsenal liverpool spain england italy france madrid germany argentina brazil scout least most profile about forecast played playing player report create young older scored below above measure scorer goals score scored scorer players player assists through about before during penalty header headers creation chance chances accuracy numbers competition season comparison better minutes would which finishing goalscorer prediction predict forecast assists ranking goalscoring appearances tournament shots passes penalties xg winning defender forward midfield opponent strongest selected profile scouting league world football matches game goal contributions touches passes creative support expected attempts compared record premier bundesliga keeper crossing assists mileage produced".split(
      " ",
    ),
  );
  let words = [...new Set(full.map((n) => n.split(" ").at(-1)))];
  return s.replace(/\p{L}{5,}/gu, (w) => {
    let k = norm(w);
    if (ignore.has(k) || full.some((n) => n.split(" ").includes(k))) return w;
    let candidates = words.filter(
      (n) =>
        n.length >= 5 &&
        Math.abs(k.length - n.length) <= 1 &&
        distance(n, k) === 1,
    );
    if (
      candidates.length === 1 &&
      full.filter((n) => n.split(" ").includes(candidates[0])).length === 1
    )
      return candidates[0];
    return w;
  });
}
function scout(p) {
  let min = deep && !edition.startsWith("La") ? 180 : 900;
  let pool = rows.filter((r) => r[11] >= min);
  let summary =
    '<div class="card"><span class="tag">Player file / ' +
    esc(edition) +
    '</span><h2 class="space">' +
    esc(p[0]) +
    "</h2>" +
    evidence(p, 0);
  if (!deep && !club)
    return (
      summary +
      "<small>Only scorers are covered. Rate comparisons need minutes.</small></div>"
    );
  if (p[11] < min)
    return (
      summary +
      "<p>Fewer than " +
      min +
      " minutes. Peer comparisons are withheld for this sample.</p></div>"
    );
  const per = (r, i) => (90 * val(r, i)) / r[11];
  let ranks = (deep ? [0, 4, 8, 16, 9, 6] : [0, 4, 5])
    .map((i) => {
      let x = per(p, i);
      let q = pool.filter((r) => per(r, i) < x).length;
      return {
        i,
        x,
        rank: Math.round((100 * q) / Math.max(1, pool.length - 1)),
      };
    })
    .sort((a, b) => b.rank - a.rank);
  return (
    summary +
    "<h3>Per 90 vs " +
    (pool.length - 1) +
    " other players</h3><small>Share of peers with a lower rate · all positions · " +
    min +
    "+ minutes</small>" +
    ranks
      .map(
        ({ i, x, rank }) =>
          '<div class="space line"><span>' +
          labels[i] +
          " · " +
          x.toFixed(2) +
          "</span><b>" +
          rank +
          '%</b></div><div class="ruler" style="background:#393940"><i style="background:#ff72aa;width:' +
          rank +
          '%"></i></div>',
      )
      .join("") +
    "<p>Highest relative marker · " +
    labels[ranks[0].i] +
    ". Compare players in similar roles before drawing conclusions.</p></div>"
  );
}
function debate(a, b, focus = "finishing") {
  if (a === b) throw Error("Choose two different players.");
  const indices =
    focus === "creation"
      ? deep
        ? [4, 16, 9, 10]
        : [4, 5]
      : focus === "output"
        ? [0, 4, 5, 13]
        : deep
          ? [0, 1, 17, 7, 6]
          : [0, 1, 13];
  const chosen = indices.filter(
    (i) => available(i) && val(a, i) != null && val(b, i) != null,
  );
  if (!chosen.length) throw Error("No evidence here for that question.");
  const facts = chosen.map((i) => {
    let x = val(a, i),
      y = val(b, i);
    return (
      labels[i] +
      " · " +
      a[0] +
      " " +
      fmt(x, i) +
      " vs " +
      b[0] +
      " " +
      fmt(y, i)
    );
  });
  const lead = (i) =>
    val(a, i) === val(b, i)
      ? "Both players"
      : (val(a, i) > val(b, i) ? a : b)[0];
  let verdict;
  if (focus === "finishing") {
    verdict = !deep
      ? "Scoring volume is available. Finishing efficiency needs shot or xG data."
      : !chosen.includes(17)
        ? "Insufficient shots to compare conversion."
        : lead(17) +
          " " +
          (lead(17) === "Both players" ? "tie on" : "leads on") +
          " shot conversion. " +
          (lead(7) === lead(17)
            ? "Goals minus xG points the same way."
            : "Goals minus xG gives a different result.") +
          " A single season cannot establish lasting ability.";
  } else if (focus === "creation")
    verdict = deep
      ? "Compare chances created with assists. Finishing by teammates affects assist totals."
      : "Assists measure converted chances. Chance creation data is missing.";
  else
    verdict = available(5)
      ? "Totals reward playing time. Goals per 90 measures scoring pace only."
      : "Only scoring is available here.";
  return {
    facts,
    html:
      '<div class="card result"><span class="tag">' +
      focus +
      " / evidence</span><h2>" +
      esc(a[0]) +
      " vs " +
      esc(b[0]) +
      "</h2><p>" +
      esc(verdict) +
      "</p>" +
      bars(
        a,
        b,
        chosen.filter((i) => i !== 7),
      ) +
      (chosen.includes(7)
        ? '<p class="sep">' + esc(facts[chosen.indexOf(7)]) + "</p>"
        : "") +
      "<small>Left · " +
      esc(a[0]) +
      " &nbsp; / &nbsp; Right · " +
      esc(b[0]) +
      "</small></div>",
  };
}
function askLab(s) {
  let q = norm(s)
    .replace(norm(edition), "")
    .replace(norm(edition).replace("fifa ", "").replace("uefa ", ""), "");
  if (
    /\b(career|all time|against|final|team|best ever|this year|20\d\d|away|home|last|injury|world cup|league|defender|tackles|dribbles)\b/.test(
      q,
    )
  )
    throw Error("Choose one available edition and a supported trait.");
  let ids = names(q);
  if (!ids.length && /\b(his|him|their)\b/.test(q)) ids = last;
  if (!ids.length || ids.length > 2)
    throw Error("Name one player to scout, or two to debate.");
  last = ids;
  const [a, b] = ids.map((i) => rows[i]);
  if (b)
    return debate(
      a,
      b,
      /creative|creat|assist/.test(q)
        ? "creation"
        : /finisher|finish|clinical/.test(q)
          ? "finishing"
          : "output",
    ).html;
  if (/forecast|predict|projection/.test(q))
    return a[15] != null
      ? "<h2>" +
          esc(a[0]) +
          " · " +
          round(a[15]) +
          " projected G+A / 90</h2><p>2026/27 regular-minute scenario. Open the player in Discover to change minutes.</p>"
      : "Requires a 2025/26 player with 900+ minutes in one of the four covered leagues.";
  return scout(a);
}
function infer(vector) {
  let total = FOREST.bias;
  for (const tree of FOREST.trees) {
    let node = tree[0];
    while (node.length !== 1) {
      const [key, threshold, left, right, missingLeft] = node;
      let value = vector[key];
      node =
        tree[(value == null ? missingLeft : value <= threshold) ? left : right];
    }
    total += node[0];
  }
  return Math.max(0, total);
}
function analyst(p) {
  if (!model) return "";
  return (
    '<div class="card"><span class="tag">Local AI · Evidence selection</span><h3>Scout ' +
    esc(p[0]) +
    '</h3><p>Choose the scouting question. The model selects evidence and the app displays the recorded numbers.</p><textarea class="full" id="briefQ" maxlength="250">How much did this player contribute through goals and assists?</textarea><button class="primary space" id="briefGo">Build brief</button><div id="briefResult" aria-live="polite"></div></div>'
  );
}
function bindAnalyst(p) {
  if (!$("briefGo")) return;
  $("briefGo").onclick = async (e) => {
    const target = $("briefResult"),
      query = $("briefQ").value.trim();
    if (query.length < 2) return;
    let focus = norm(query),
      priority = /creative|assist|chance/.test(focus)
        ? [4, 5, 16, 9, 10]
        : /pass|distribution/.test(focus)
          ? [10, 9, 16]
          : /finish|clinical|shot/.test(focus)
            ? [17, 7, 8, 6]
            : [0, 1, 13];
    let ids = [...new Set([...priority, 0, 4, 5, 11, 12, 13, 1, 2, 3])]
      .filter((i) => available(i) && val(p, i) != null)
      .slice(0, 10);
    let evidence = ids.map((i) => labels[i] + " = " + fmt(val(p, i), i));
    target.textContent = "Reviewing player evidence…";
    e.target.disabled = true;
    try {
      let r = await post("brief", { evidence, query });
      let picks = r.chosen.map((n) => ids[n]);
      let relevant = priority.filter(
        (i) => ids.includes(i) && !picks.includes(i),
      );
      target.innerHTML =
        '<h3 class="space">' +
        esc(p[0]) +
        " · " +
        esc(edition) +
        '</h3><p class="sub">Model-selected evidence · check relevance</p>' +
        picks
          .map(
            (i) =>
              "<p>" + labels[i] + " · <b>" + fmt(val(p, i), i) + "</b></p>",
          )
          .join("") +
        "<details><summary>Evidence checked</summary>" +
        evidence
          .map((v, j) => "<p>[" + (j + 1) + "] " + esc(v) + "</p>")
          .join("") +
        "</details>" +
        (relevant.length
          ? "<p>Additional context · " +
            relevant
              .slice(0, 2)
              .map((i) => labels[i] + " " + fmt(val(p, i), i))
              .join(" · ") +
            "</p>"
          : "");
    } catch (err) {
      target.textContent = err.message;
    } finally {
      e.target.disabled = false;
    }
  };
}
