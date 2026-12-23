// Guided tour and sample-question chips. Loaded after ui.js by pack.py, so it
// can call the existing go()/runAsk() handlers and report-search controls.
// Every chip runs the real feature; nothing here fabricates a result.
(function () {
  const style = document.createElement("style");
  style.textContent = `
    #tourStrip{display:flex;flex-wrap:wrap;align-items:center;gap:7px;margin:0 0 14px}
    #tourStrip .tourLabel{font-size:12px;font-weight:700;color:var(--muted);letter-spacing:.4px;text-transform:uppercase}
    #tourStrip .chip{border:1px solid var(--edge);background:var(--panel)}
    #tourStrip .chip:hover{border-color:var(--accent)}
    #tourBtn{white-space:nowrap}
    .tourGlow{outline:2px solid var(--accent)!important;outline-offset:3px;border-radius:12px}
    #tourCard{position:fixed;left:50%;transform:translateX(-50%);bottom:16px;z-index:60;
      width:min(560px,94vw);background:var(--panel);color:var(--ink);
      border:1px solid var(--accent);border-radius:14px;padding:16px 18px;
      box-shadow:0 18px 50px rgba(0,0,0,.45)}
    #tourCard h2{font-size:18px;margin:2px 0 6px}
    #tourCard p{color:var(--muted);margin:0 0 12px}
    #tourCard .tourMeta{font-size:12px;font-weight:700;color:var(--accent);letter-spacing:.5px;text-transform:uppercase}
    #tourCard .tourBtns{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
    #tourCard .tourBtns .spacer{flex:1}
    @media(max-width:520px){#tourCard{bottom:10px;padding:14px}#tourBtn{font-size:12px;padding:6px 8px}}
  `;
  document.head.append(style);

  const pair = () => [rows[A][0], rows[B][0]];
  const ask = async (view, text) => {
    go(view);
    $("query").value = text;
    await runAsk();
  };
  const actions = {
    compare: () => {
      const [a, b] = pair();
      return ask(0, "Compare the attacking ratings of " + a + " and " + b);
    },
    equal: async () => {
      // Equal-minutes is a follow-up, so establish the comparison first.
      await actions.compare();
      $("query").value = "What if they played equal minutes?";
      await runAsk();
    },
    verify: () => ask(2, rows[A][0] + " scored " + rows[A][2] + " goals"),
    report: async () => {
      go(5);
      $("sample").click();
      $("rq").value = "Who netted?";
      $("search").click();
    },
    unsupported: async () => {
      go(5);
      $("sample").click();
      $("rq").value = "What was the attendance?";
      $("search").click();
    },
  };

  // Sample chips, visible on the landing (Discover) and Ask views.
  const strip = document.createElement("div");
  strip.id = "tourStrip";
  strip.setAttribute("aria-label", "Sample questions");
  const chips = [
    ["▶ 60-second tour", null, "primary", () => startTour()],
    ["Compare " + pair().join(" vs "), "compare"],
    ["What if they played equal minutes?", "equal"],
    ["Verify a scoring claim", "verify"],
    ["Search reports: Who netted?", "report"],
    ["Ask unsupported: attendance?", "unsupported"],
  ];
  const label = document.createElement("span");
  label.className = "tourLabel";
  label.textContent = "Try";
  strip.append(label);
  for (const [text, key, cls, fn] of chips) {
    const b = document.createElement("button");
    b.className = cls || "chip";
    if (!key) b.id = "tourBtn";
    b.textContent = text;
    b.onclick = fn || (() => actions[key]());
    strip.append(b);
  }
  $("grid").before(strip);

  // Keep the strip on landing/Ask only; other views have their own examples.
  const syncStrip = () => {
    strip.style.display = mode === 3 || mode === 0 ? "flex" : "none";
  };
  const originalGo = go;
  go = function (i) {
    originalGo(i);
    syncStrip();
  };
  syncStrip();

  const steps = [
    {
      title: "1 · Compare two players",
      text: "Touchline compares attacking output with the numbers behind it, not just a verdict. This ran a real comparison in Ask.",
      run: actions.compare,
      target: () => $("answers"),
    },
    {
      title: "2 · Equal minutes",
      text: "Follow-ups keep context. Asking about equal minutes re-rates both players per 90, so playing time stops hiding the answer.",
      run: actions.equal,
      target: () => $("answers"),
    },
    {
      title: "3 · Verify a claim",
      text: "Verify checks one stat at a time against the selected season and shows the recorded value. Change the number and the verdict changes.",
      run: actions.verify,
      target: () => $("answers"),
    },
    {
      title: "4 · Search report evidence",
      text: "Reports finds the original passage instead of paraphrasing it. The example note was loaded and searched for “Who netted?”",
      run: actions.report,
      target: () => $("record"),
    },
    {
      title: "5 · It says when it doesn't know",
      text: "The same report was asked about attendance, which it never mentions. No matching evidence is the answer — no invented detail.",
      run: actions.unsupported,
      target: () => $("record"),
    },
  ];

  let card = null;
  let step = 0;
  let highlighted = null;

  function clearHighlight() {
    if (highlighted) highlighted.classList.remove("tourGlow");
    highlighted = null;
  }
  function endTour() {
    clearHighlight();
    if (card) card.remove();
    card = null;
    document.removeEventListener("keydown", onKey);
  }
  function onKey(e) {
    if (e.key === "Escape") endTour();
  }
  async function showStep(i) {
    step = Math.max(0, Math.min(i, steps.length - 1));
    const s = steps[step];
    card.querySelector(".tourMeta").textContent =
      "60-second tour · Step " + (step + 1) + " of " + steps.length;
    card.querySelector("h2").textContent = s.title;
    card.querySelector("p").textContent = s.text;
    card.querySelector("[data-tour=back]").disabled = step === 0;
    card.querySelector("[data-tour=next]").textContent =
      step === steps.length - 1 ? "Finish" : "Next →";
    clearHighlight();
    await s.run();
    const t = s.target();
    if (t && card) {
      highlighted = t;
      t.classList.add("tourGlow");
      t.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  }
  function startTour() {
    endTour();
    card = document.createElement("div");
    card.id = "tourCard";
    card.setAttribute("role", "dialog");
    card.setAttribute("aria-label", "Guided tour");
    card.innerHTML =
      '<div class="tourMeta"></div><h2></h2><p aria-live="polite"></p>' +
      '<div class="tourBtns"><button data-tour="skip" class="ghost">Skip tour</button>' +
      '<span class="spacer"></span><button data-tour="back">← Back</button>' +
      '<button data-tour="next" class="primary">Next →</button></div>';
    document.body.append(card);
    card.querySelector("[data-tour=skip]").onclick = endTour;
    card.querySelector("[data-tour=back]").onclick = () => showStep(step - 1);
    card.querySelector("[data-tour=next]").onclick = () =>
      step === steps.length - 1 ? endTour() : showStep(step + 1);
    document.addEventListener("keydown", onKey);
    showStep(0);
  }
})();

// Tour verified locally: chips + 5 steps, zero errors.
