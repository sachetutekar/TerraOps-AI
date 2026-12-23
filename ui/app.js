const $ = (id) => document.getElementById(id),
  fmt = (x) => x.toLocaleString("en-US"),
  usd = (x) => "$" + fmt(x),
  mm = (x) => "$" + (x / 1e6).toFixed(2) + "M",
  percent = (x, y) => (y ? ((100 * x) / y).toFixed(1) + "%" : "—");
const esc = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (x) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        x
      ],
  );
const svg = (d, n = 18) =>
  '<svg aria-hidden="true" width="' +
  n +
  '" height="' +
  n +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.75">' +
  d +
  "</svg>";
const I = (key, n) =>
  svg(
    '<path d="' +
      {
        atlas: "M3 5L9 2L15 5L21 2V19L15 22L9 19L3 22ZM9 2V19M15 5V22",
        grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
        spark:
          "M10 3Q11 11 19 12Q11 13 10 21Q9 13 1 12Q9 11 10 3Z M19 2V8M16 5H22M19 17V21M17 19H21",
        book: "M5 4Q5 2 7 2H20V22H6Q3 22 3 19V6Q3 4 5 4ZM4 18H20M8 7H15M8 11H13",
        review: "M8 5H4V22H20V5H16M8 3H16V7H8ZM8 14L11 17L16 11",
        leaf: "M20 3C20 9 23 21 10 20C0 19 1 7 10 6Q16 6 20 3ZM3 22L15 11",
        land: "M2 9L12 4L22 9L12 14ZM2 13L12 18L22 13M2 17L12 22L22 17",
        down: "M6 9L12 15L18 9",
        out: "M6 18L18 6M6 6H18V18",
        right: "M4 12H20M13 5L20 12L13 19",
        up: "M12 20V4M5 11L12 4L19 11",
        money: "M12 2V22M18 6H9C4 6 4 12 9 12H15C20 12 20 18 15 18H6",
        trend: "M2 17L9 10L13 14L22 5M15 5H22V12",
        flag: "M12 3L23 21H1ZM12 10V14M12 17V17.3",
        close: "M6 6L18 18M18 6L6 18",
        farm: "M3 21V10L12 3L21 10V21ZM8 21V13H16V21M11 9H13",
        file: "M5 2H14L20 8V22H5ZM14 2V8H20M9 12H16M9 16H16",
        download: "M12 3V16M6 10L12 16L18 10M3 16V21H21V16",
      }[key] +
      '"/>',
    n,
  );
const scopes = ["All funds", "Fund I", "Fund II", "Fund III"],
  names = ["Overview", "Ask Terra", "Sources", "Reviews", "Field atlas"],
  questions = [
    "How many acres are certified organic?",
    "How did revenue change from Q2 to Q3?",
    "Which farms have land in transition?",
  ];
let page = 0,
  fund = 0,
  mode = "revenue",
  currentQuestion = "",
  queued = false,
  log = [],
  sort = "farm",
  desc = false;
const info = () => data.scopes[fund],
  sum = (key, end = 9) =>
    info()
      .monthly.slice(end - 3, end)
      .reduce((v, r) => v + r[key], 0);
const delta = (k) => sum(k) - sum(k, 6),
  grow = (k) => percent(Math.abs(delta(k)), sum(k, 6));
function go(p) {
  page = p;
  render();
  window.scrollTo(0, 0);
  window.frameElement?.scrollIntoView({ block: "start" });
}
function selectFund(x) {
  fund = +x;
  currentQuestion = "";
  render();
}
function render() {
  $("nav").innerHTML = names
    .map(
      (name, i) =>
        '<button data-page="'+i+'" class="' +
        (i === page ? "current" : "") +
        '" ' +
        (i === page ? 'aria-current="page"' : "") +
        ' onclick="go(' +
        i +
        ')">' +
        I(["grid", "spark", "book", "review","atlas"][i]) +
        name +
        (i === 3 && data.difference ? " <b>1</b>" : "") +
        "</button>",
    )
    .join("");
  const onMap = page === 4;
  $("hero").hidden=onMap;
  $("main").hidden=onMap;
  $("atlas").hidden=!onMap;
  document.querySelector(".demo").textContent=onMap?"WSDA · 2025 release":"Demo data";
  if(onMap){
    const frame=$("atlas-frame");
    if(!frame.hasAttribute("srcdoc")) frame.srcdoc=mapDocument;
    return;
  }
  $("heading").textContent = [
    "Portfolio overview",
    "Ask Terra",
    "Source library",
    "Review queue",
  ][page];
  $("filters").innerHTML =
    (page === 3
      ? ""
      : `<label class="filter">${I("land", 17)}<select aria-label="Fund" onchange="selectFund(this.value)">${scopes.map((s, i) => '<option value="' + i + '" ' + (i === fund ? "selected" : "") + ">" + s + "</option>").join("")}</select>${I("down", 15)}</label>`) +
    '<span class="asof">Q3 2026 &nbsp; · &nbsp; As of Sep 30, 2026</span>';
  $("main").innerHTML =
    [overview, ask, sources, reviews][page]() +
    `<footer class="row"><div>TerraOps AI &nbsp; / &nbsp; Independent prototype by Sachet Utekar</div><div>Fictional portfolio · Session-only changes</div></footer>`;
  if (!page) {
    drawChart();
    farmTable();
  }
  if (page === 1 && !currentQuestion)
    $("question").focus({ preventScroll: true });
}
function stat(title, key, num, detail, spark, action) {
  let chart = "";
  if (spark) {
    let vals = info().monthly.map((r) => r[spark]),
      lo = Math.min(...vals),
      hi = Math.max(...vals),
      path = vals
        .map(
          (v, i) =>
            (i ? "L" : "M") +
            i * 12 +
            " " +
            (35 - (30 * (v - lo)) / (hi - lo || 1)),
        )
        .join(" ");
    chart = `<svg class="spark" viewBox="0 0 98 43"><defs><linearGradient id="s${key}" x2="0" y2="1"><stop stop-color="#94b673" stop-opacity=".35"/><stop offset="1" stop-color="#94b673" stop-opacity="0"/></linearGradient></defs><path fill="url(#s${key})" d="${path}V43H0Z"/><path fill="none" stroke="#549063" stroke-width="2" stroke-linejoin="round" d="${path}"/></svg>`;
  }
  return `<button class="card stat" onclick="${action}"><span class="align"><span class="symbol">${I(key, 19)}</span>${title}</span><span class="big">${num}</span>${chart}<small>${detail}</small></button>`;
}
function change(k) {
  return (
    '<span class="rise">' +
    (delta(k) >= 0 ? "↗ " : "↘ ") +
    grow(k) +
    "</span> vs Q2"
  );
}
function form() {
  return `<form class="query" onsubmit="event.preventDefault();submitQ(this.elements.q.value)"><input name="q" id="question" autocomplete="off" aria-label="Ask about Q3 portfolio data" maxlength="280" placeholder="Ask about your portfolio…" required><button aria-label="Ask Terra">${I("up", 19)}</button></form>`;
}
function examples() {
  return (
    '<div class="examples"><small>SUGGESTED QUESTIONS</small>' +
    questions
      .map(
        (q, i) =>
          '<button class="suggest" onclick="submitQ(questions[' +
          i +
          '])">' +
          q +
          I("out", 17) +
          "</button>",
      )
      .join("") +
    "</div>"
  );
}
function alertBox() {
  return data.difference
    ? `<aside class="strip"><span class="symbol">${I("flag", 19)}</span><div><strong>Certification mismatch</strong>The portfolio letter and farm register differ by ${fmt(Math.abs(data.difference))} acres.</div><button onclick="go(3)">${queued ? "View review" : "Review discrepancy"} ${I("right", 16)}</button></aside>`
    : "";
}
function overview() {
  const d = info();
  return `<div class="stats">
 ${stat("Managed acres", "land", fmt(d.acres), d.farms + " farms across 2 states", null, "source('farms')")}
 ${stat("Certified organic", "leaf", fmt(d.certified), '<span class="rise">' + percent(d.certified, d.acres) + "</span> of acreage", null, "submitQ(questions[0])")}
 ${stat("Q3 revenue", "money", mm(sum("revenue")), change("revenue"), "revenue", "source('ledger')")}
 ${stat("Net operating income", "trend", mm(sum("noi")), change("noi"), "noi", "submitQ('What is Q3 NOI?')")}
 </div>
 <div class="pair"><section class="card"><div class="titlebar"><h2>Financial performance</h2><div class="toggle">${["revenue", "noi"].map((k) => '<button class="' + (mode === k ? "on" : "") + '" aria-pressed="' + (mode === k) + '" onclick="setMode(this)">' + (k === "noi" ? "NOI" : "Revenue") + "</button>").join("")}</div></div>
 <div class="legend"><span><i class="dot"></i><span id="ylabel"></span></span><span><i class="dot yellow"></i>Operating expenses</span></div><div id="graph"></div></section>
 <section class="card ask"><div><h2>${I("spark", 26)}Ask Terra</h2><div class="muted">Check a figure against its source.</div></div>${form()}${examples()}</section></div>
 ${!fund ? alertBox() : '<div class="sub"></div>'}
 <section class="card farmtable"><div class="titlebar"><h2>Farm holdings</h2><button class="btn" onclick="downloadCSV('records')">${I("download", 16)}Export CSV</button></div><div id="farms" class="tablewrap"></div></section>`;
}
function setMode(b) {
  mode = b.textContent === "NOI" ? "noi" : "revenue";
  for (const x of b.parentNode.children) {
    x.classList.toggle("on", x === b);
    x.setAttribute("aria-pressed", x === b);
  }
  drawChart();
}
function drawChart() {
  const graph = $("graph");
  if (!graph) return;
  const m = info().monthly,
    w = graph.clientWidth,
    h = graph.clientHeight,
    labels = "Jan Feb Mar Apr May Jun Jul Aug Sep".split(" ");
  $("ylabel").textContent = mode === "noi" ? "Net operating income" : "Revenue";
  const max = Math.max(...m.flatMap((r) => [r[mode], r.expenses])),
    step =
      max > 2000000
        ? 500000
        : max > 1000000
          ? 300000
          : max > 500000
            ? 200000
            : 100000,
    n = Math.ceil(max / step),
    x = (i) => 49 + ((w - 64) * i) / 8,
    y = (v) => h - 29 - ((h - 43) * v) / (step * n);
  let s =
    '<svg width="100%" height="100%" role="img" aria-label="Monthly financial performance, January to September 2026. Exact values available in Sources."><defs><linearGradient id="area" x2="0" y2="1"><stop stop-color="#70a876" stop-opacity=".32"/><stop offset="1" stop-color="#70a876" stop-opacity=".025"/></linearGradient></defs>';
  for (let i = 0; i <= n; i++)
    s += `<text x="0" y="${y(i * step) + 4}">${i ? "$" + (i * step >= 1e6 ? (i * step) / 1e6 + "M" : (i * step) / 1e3 + "k") : "$0"}</text><path stroke="#e1e7df" stroke-dasharray="4 4" d="M49 ${y(i * step)}H${w - 15}"/>`;
  labels.forEach((l, i) => {
    if (w >= 385 || !(i % 2))
      s +=
        '<text x="' +
        x(i) +
        '" y="' +
        (h - 4) +
        '" text-anchor="middle">' +
        l +
        "</text>";
  });
  for (const k of [mode, "expenses"]) {
    let p = "M49 " + y(m[0][k]),
      color = k === mode ? "#24724e" : "#e5a23c";
    for (let i = 1; i < 9; i++) {
      let mid = (x(i - 1) + x(i)) / 2;
      p +=
        " C" +
        mid +
        " " +
        y(m[i - 1][k]) +
        " " +
        mid +
        " " +
        y(m[i][k]) +
        " " +
        x(i) +
        " " +
        y(m[i][k]);
    }
    if (k === mode)
      s += '<path fill="url(#area)" d="' + p + " V" + y(0) + ' H49Z"/>';
    s +=
      '<path d="' +
      p +
      '" fill="none" stroke="' +
      color +
      '" stroke-width="2.8"/>';
    m.forEach(
      (r, i) =>
        (s += `<circle r="3.5" fill="white" stroke="${color}" stroke-width="2.2" cx="${x(i)}" cy="${y(r[k])}"/>`),
    );
  }
  graph.innerHTML = s + '</svg><div class="tip" hidden></div>';
  const tip = graph.lastChild;
  graph.onpointermove = graph.onpointerdown = (e) => {
    const i = Math.min(
      8,
      Math.max(
        0,
        Math.round(
          ((e.clientX - graph.getBoundingClientRect().left - 49) * 8) /
            (w - 64),
        ),
      ),
    );
    tip.innerHTML =
      "<b>" +
      labels[i] +
      " 2026</b><br>" +
      (mode === "noi" ? "NOI" : "Revenue") +
      " " +
      usd(m[i][mode]) +
      "<br>Expenses " +
      usd(m[i].expenses);
    tip.hidden = false;
    tip.style.left = Math.min(w - tip.offsetWidth, x(i) + 8) + "px";
  };
  graph.onpointerleave = () => (tip.hidden = true);
}
window.addEventListener("resize", drawChart);
function sortBy(k) {
  desc = sort === k ? !desc : false;
  sort = k;
  farmTable();
}
function farmTable() {
  const d = info(),
    keys = {
      farm: "Farm",
      fund: "Fund",
      region: "County",
      crop: "Crop",
      acres: "Managed acres",
      certified: "Certified",
      transition: "In transition",
    };
  $("farms").innerHTML =
    "<table><thead><tr>" +
    Object.entries(keys)
      .map(
        ([k, v]) =>
          `<th><button onclick="sortBy('${k}')">${v}${sort === k ? (desc ? " ↓" : " ↑") : ""}</button></th>`,
      )
      .join("") +
    "</tr></thead><tbody>" +
    [...d.records]
      .sort(
        (a, b) =>
          (desc ? -1 : 1) *
          String(a[sort]).localeCompare(String(b[sort]), "en", {
            numeric: true,
          }),
      )
      .map(
        (r) =>
          `<tr><td><button class="farm" onclick="farm(${d.records.indexOf(r)})">${I("farm", 16)} ${esc(r.farm)}</button></td><td>${scopes[r.fund]}</td><td>${esc(r.region)}</td><td>${esc(r.crop)}</td><td>${fmt(r.acres)}</td><td>${fmt(r.certified)}<div class="bar"><i style="width:${percent(r.certified, r.acres)}"></i></div></td><td>${fmt(r.transition)}</td></tr>`,
      )
      .join("") +
    "</tbody></table>";
}
function submitQ(q) {
  if (!q.trim()) return;
  currentQuestion = q.trim();
  go(1);
}
const library = {
  farms: ["Farm register", "Certified, transitioning and total acres · Sep 30"],
  ledger: ["Operating ledger", "Monthly revenue and expenses · Jan–Sep"],
  letter: ["Q3 investor letter", "All funds · Certification disclosure · p. 2"],
};
function link(k) {
  return `<button class="source" onclick="source('${k}')">${I(k === "letter" ? "file" : "land", 21)}<span>${library[k][0]}<small>${library[k][1]}</small></span>${I("out")}</button>`;
}
function answer(q) {
  if (/walla[ -]walla|wsda|washington state|wine grapes?|county inventory|regional acreage|mapped acres/i.test(q))
    return '<p>Ask Terra covers the fictional portfolio. The Walla Walla survey is a separate regional dataset and cannot establish fund ownership or certification.</p><button class="btn primary" onclick="go(4)">Explore the field atlas</button>';

  let d = info(),
    s = q
      .toLowerCase()
      .replace(/[?!.,]/g, "")
      .trim(),
    a = [],
    refs = [],
    hold = false;
  const unknown =
    "I can check Q3 certified acres, land in transition, managed acreage, revenue, operating expenses or NOI. Choose a fund above and try one of the suggested questions.";
  const match = s.match(/\bfund +(iii|ii|i|1|2|3)\b/);
  if (
    match &&
    +(["", "i", "ii", "iii"].indexOf(match[1]) > 0
      ? ["", "i", "ii", "iii"].indexOf(match[1])
      : match[1]) !== fund
  )
    return (
      "<p>Select the requested fund above and ask again. This view covers " +
      scopes[fund] +
      ".</p>"
    );
  s = s
    .replace(/\bfund +(iii|ii|i|1|2|3)\b/g, "")
    .replace(/\ball funds\b/g, "");
  const supported =
    /^(how many|how much|what|show|list|give|how did|which|compare|check|tell|total|net|q3|noi|revenue|certified|organic|managed|expenses|acres|land|transition|operating|draft|prepare|is|are|verify|portfolio|why)\b/;
  if (
    !supported.test(s) ||
    /\b(why|predict|projected|next|last|forecast|q1|q4|202[0-57-9]|202[0-9]\d|201\d|quarter 4|quarter 1|january|february|march|april|may|june|july|august|september|oregon|california|fund|funds|by|per|each|farms? in (?:ca|or)|yield|margin|return|budget|valuation|price|sold|sell|shareholders?|dividends?|largest|smallest|ranking|highest|lowest|more|less|send|email address|all time|ytd|annual|average|increase in acres)\b/.test(
      s,
    ) ||
    s.match(/\b(?:19|20)\d{2}\b/g)?.some((year) => year !== "2026") ||
    data.scopes[0].records.some((r) => s.includes(r.farm.toLowerCase())) ||
    (/q2/.test(s) && !(/q3/.test(s) && /revenue|income|noi|expense/.test(s)))
  )
    return "<p>" + unknown + "</p>";
  const add = (title, value, body, src) => {
    a.push(
      `<div class="kicker">${title}</div><div class="answerNum">${value}</div><p>${body}</p>`,
    );
    refs.push(src);
  };
  if (/certif|organic|discrepan|mismatch/.test(s)) {
    hold = !!data.difference && !fund;
    add(
      "Certified organic · Sep 30",
      fmt(d.certified) + " acres",
      percent(d.certified, d.acres) +
        " of " +
        fmt(d.acres) +
        " managed acres. Transitioning parcels are excluded." +
        (hold
          ? " The investor letter lists " +
            fmt(data.quoted) +
            " acres. The figure is on hold for external use."
          : ""),
      "farms",
    );
    if (!fund) refs.push("letter");
  }
  if (/transition/.test(s))
    add(
      "In transition · Sep 30",
      fmt(d.transition) + " acres",
      d.records
        .filter((r) => r.transition > 0)
        .map((r) => esc(r.farm) + " (" + fmt(r.transition) + ")")
        .join(" · "),
      "farms",
    );
  if (!a.length && /managed|acre|farms|holdings/.test(s))
    add(
      "Managed land · Sep 30",
      fmt(d.acres) + " acres",
      d.farms + " farms in the selected portfolio.",
      "farms",
    );
  for (const [k, test, label] of [
    ["revenue", /revenue/, "Revenue"],
    ["noi", /net operating income|\bnoi\b/, "Net operating income"],
    ["expenses", /expenses?|costs/, "Operating expenses"],
  ]) {
    if (test.test(s))
      add(
        label + " · Q3 2026",
        usd(sum(k)),
        "Q2 totaled " +
          usd(sum(k, 6)) +
          ". " +
          label +
          " " +
          (delta(k) >= 0 ? "rose" : "fell") +
          " by " +
          usd(Math.abs(delta(k))) +
          " (" +
          grow(k) +
          ")." +
          (k === "noi"
            ? " Calculated as revenue minus operating expenses."
            : ""),
        "ledger",
      );
  }
  if (!a.length) return "<p>" + unknown + "</p>";
  const draft = /draft|prepare|email/.test(s);
  return (
    a.join("") +
    (hold ? alertBox() : "") +
    (draft && !hold
      ? "<p><strong>Internal draft only.</strong> The figures above require human review before use.</p>"
      : "") +
    "<h3>Supporting records</h3>" +
    [...new Set(refs)].map(link).join("")
  );
}
function ask() {
  return `<section class="panel"><div class="card">${form()}<p class="muted">Guided Q&A · Rule-based lookups for ${scopes[fund].toLowerCase()} · Q3 2026</p>${currentQuestion ? '<h3 class="question">' + esc(currentQuestion) + '</h3><div aria-live="polite" class="sub">' + answer(currentQuestion) + "</div>" : ""}</div><div class="card">${examples()}</div></section>`;
}
function sources() {
  return `<section class="panel"><section class="card"><h2>Portfolio records</h2><p>Open a record to inspect the figures behind the dashboard. Fund filters apply to the register and ledger. The letter covers all funds.</p>${Object.keys(library).map(link).join("")}</section><section class="card"><h2>Metric definitions</h2><p><b>Certified organic share</b> = certified acres ÷ total managed acreage. Land in transition is tracked separately.</p><p><b>Net operating income</b> = operating revenue − operating expenses.</p><p><b>Quarterly change</b> = (Q3 total − Q2 total) ÷ Q2 total. The selected fund applies to both quarters.</p></section></section>`;
}
function queue() {
  queued = !queued;
  log.push(
    new Date().toLocaleTimeString() +
      " · " +
      (queued ? "Assigned to Farm Operations" : "Assignment removed") +
      " · Release remains blocked",
  );
  render();
}
function reviews() {
  return `<section class="panel"><section class="card">${
    !data.difference
      ? "<h2>No open discrepancies</h2>"
      : `
 <div class="kicker warning">External release blocked · All funds</div><h2>Organic certification mismatch</h2><div class="answerNum">${fmt(Math.abs(data.difference))} acres</div>
 <p>The Q3 letter reports ${fmt(data.quoted)} acres. Farm records support ${fmt(data.scopes[0].certified)} certified acres at September 30. Confirm the parcel certificates and correct the source before releasing a figure.</p>
 ${link("letter")}${link("farms")}
 <p><b>Owner</b> &nbsp; ${queued ? "Farm Operations · Awaiting confirmation" : "Unassigned"}</p>
 <button class="btn primary" onclick="queue()">${queued ? "Undo assignment" : "Assign to Farm Operations"}</button>
 <p class="muted">Simulation only. Assignment stays in this session. No message or investor communication is sent.</p>`
  }</section>
 <section class="card"><h2>Review history</h2><p class="history">Register checked against investor letter · ${data.difference ? "Mismatch flagged" : "Matched"}</p>${log.map((l) => '<p class="history">' + esc(l) + "</p>").join("")}</section></section>`;
}
function modal(title, body, tag) {
  const el = $("modal");
  el.innerHTML = `<button class="close" aria-label="Close" onclick="$('modal').close()">${I("close")}</button><div class="kicker">${tag}</div><h2>${title}</h2>${body}`;
  el.showModal();
  el.scrollTop = 0;
}
function farm(i) {
  const r = info().records[i];
  modal(
    esc(r.farm),
    `<p>${esc(r.region)} · ${esc(r.crop)} · ${scopes[r.fund]}</p><div class="answerNum">${fmt(r.acres)} acres</div>
 <div class="bar" style="height:18px"><i style="width:${percent(r.certified, r.acres)}"></i><em style="width:${percent(r.transition, r.acres)}"></em></div>
 <p>Certified organic &nbsp; <b>${fmt(r.certified)}</b></p><p>In transition &nbsp; <b>${fmt(r.transition)}</b></p><p>Other acreage &nbsp; <b>${fmt(r.acres - r.certified - r.transition)}</b></p>`,
    "Farm register · Sep 30, 2026",
  );
}
function source(k) {
  const scope = page === 3 ? 0 : fund,
    d = data.scopes[scope];
  if (k === "letter")
    return modal(
      "Investor letter",
      '<div class="doc">' +
        esc(data.letter) +
        '</div><p class="muted">Synthetic excerpt · investor_letter.txt</p>',
      "All funds · Q3 2026",
    );
  const fields =
      k === "farms"
        ? ["farm", "acres", "certified", "transition"]
        : ["month", "revenue", "expenses", "noi"],
    prop = k === "farms" ? "records" : "monthly";
  const rows = d[prop];
  const table =
    '<div class="tablewrap"><table><thead><tr>' +
    fields
      .map(
        (f) =>
          "<th>" +
          {
            farm: "Farm",
            acres: "Acres",
            certified: "Certified",
            transition: "Transition",
            month: "Month",
            expenses: "Expenses",
            revenue: "Revenue",
            noi: "NOI",
          }[f] +
          "</th>",
      )
      .join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (r) =>
          "<tr>" +
          fields
            .map(
              (f, i) =>
                "<td>" +
                (i === 0 ? esc(r[f]) : k === "farms" ? fmt(r[f]) : usd(r[f])) +
                "</td>",
            )
            .join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>";
  modal(
    library[k][0],
    table +
      `<p class="muted">${k === "farms" ? "farms.csv · As of Sep 30" : "ledger.csv · NOI is calculated from the two preceding columns."}</p><button class="btn" onclick="downloadCSV('${prop}',${scope})">${I("download")}Export CSV</button>`,
    scopes[scope] + " · 2026",
  );
}
function downloadCSV(key, scope = fund) {
  const rows = data.scopes[scope][key],
    keys = Object.keys(rows[0]),
    csv = [
      keys.join(","),
      ...rows.map((r) =>
        keys
          .map((k) => '"' + String(r[k]).replaceAll('"', '""') + '"')
          .join(","),
      ),
    ].join("\r\n");
  const a = document.createElement("a");
  a.download = "terraops-" + key + "-" + scope + ".csv";
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
window.addEventListener("message",event=>{
  const frame=$("atlas-frame"),h=event.data?.atlasHeight;
  if(event.source===frame.contentWindow && Number.isFinite(h) && h>=500 && h<4000)
      frame.style.height=h+"px";
});
landscape();
render();
