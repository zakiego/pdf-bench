// pdf-bench site: renders everything from data/<machine>.json. No framework, no build.
// Eight languages get a hue from the validated palette; the rest share "Other" gray.
const LANG_ORDER = ["Python", "Rust", "Go", "JavaScript", "Java", "C#", "C/C++", "Ruby", "Swift", "PHP", "Perl"];
const LANG_VAR = {
  Python: "--py", Rust: "--rs", Go: "--go", JavaScript: "--js",
  Java: "--java", "C#": "--cs", "C/C++": "--c", Ruby: "--rb",
};
const TASKS = [
  { id: "extract", label: "Extract text" },
  { id: "render", label: "Render pages" },
  { id: "merge", label: "Merge" },
  { id: "count", label: "Open and count pages" },
];
const ACC_DOCS = ["prose", "unicode", "columns", "tables", "nospaces", "shuffled"];
const ACC_LABEL = {
  prose: "Prose", unicode: "11 scripts", columns: "2 columns", tables: "Tables",
  nospaces: "No spaces", shuffled: "Shuffled lines",
};

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const color = (lang) => `var(${LANG_VAR[lang] || "--muted"})`;
const fmtMs = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(ms >= 10000 ? 1 : 2)} s` : ms >= 10 ? `${ms.toFixed(0)} ms` : `${ms.toFixed(ms >= 1 ? 1 : 2)} ms`);
const fmtNum = (n) => (n >= 1000 ? Math.round(n).toLocaleString("en-US") : n >= 100 ? n.toFixed(0) : n.toFixed(1));
const pct = (x) => `${Math.round(x * 100)}%`;

let D, libs, primary, runIndex, machines = [], state = { lang: null, sort: "speed", dir: -1, task: "extract", doc: "huge", machine: null };
let tipsReady = false;

function machineFromUrl() {
  try { return new URLSearchParams(location.search).get("machine"); } catch { return null; }
}

fetch("/data/machines.json")
  .then((r) => r.json())
  .then((list) => {
    machines = list;
    const want = machineFromUrl();
    state.machine = list.some((m) => m.id === want) ? want : list[0]?.id;
    renderMachineTabs();
    return load(state.machine);
  })
  .catch((e) => {
    $("#headline").insertAdjacentHTML("afterend", `<p class="muted">Couldn't load results (${esc(e.message)})</p>`);
  });

function renderMachineTabs() {
  const el = $("#machine-tabs");
  if (!el) return;
  el.hidden = machines.length < 2;
  el.innerHTML = machines.map((m) => `<button class="tab" role="tab" aria-selected="${m.id === state.machine}" data-machine="${esc(m.id)}">${esc(m.label)}</button>`).join("");
  el.onclick = (e) => {
    const b = e.target.closest(".tab");
    if (!b || b.dataset.machine === state.machine) return;
    state.machine = b.dataset.machine;
    try { history.replaceState(null, "", state.machine === machines[0].id ? location.pathname : `?machine=${state.machine}`); } catch {}
    renderMachineTabs();
    load(state.machine);
  };
}

function load(machine) {
  return fetch(`/data/${machine}.json`).then((r) => r.json()).then((data) => {
    D = data;
    libs = D.libs;
    primary = libs.filter((l) => !l.variant_of);
    runIndex = new Map(D.runs.map((r) => [`${r.lib}|${r.task}|${r.doc}`, r]));
    derive();
    renderHero();
    renderStats();
    renderFilters();
    renderBoard();
    renderSpeed();
    renderHeat();
    renderRobust();
    renderRuntimes();
    renderMethod();
    if (!tipsReady) { setupTips(); tipsReady = true; }
  });
}

const run = (lib, task, doc) => runIndex.get(`${lib}|${task}|${doc}`);

function derive() {
  for (const l of libs) {
    const ex = run(l.id, "extract", "huge");
    l.speed = ex?.ok ? 2000 / (ex.median_ms / 1000) : null;
    l.mem = ex?.ok ? ex.peak_rss_mb : null;
    const big = run(l.id, "extract", "bigtext");
    l.big = big?.ok ? big.median_ms / 1000 : null;
    l.bigFail = big && !big.ok ? (/out of memory/.test(big.error || "") ? "Out of memory" : /timeout/.test(big.error || "") ? "Over 10 min" : "Failed") : null;
    const acc = D.accuracy.filter((a) => a.lib === l.id);
    l.acc = acc.length === ACC_DOCS.length ? acc.reduce((s, a) => s + a.order, 0) / acc.length : null;
    const rob = D.robustness.find((r) => r.lib === l.id);
    if (rob) {
      const vals = ["iso", "aes256", "truncated"].map((k) => rob[k]?.status);
      l.robustList = vals;
      l.robust = vals.reduce((s, v) => s + (v === "pass" ? 1 : v === "partial" ? 0.5 : 0), 0);
    } else l.robust = null;
  }
}

function langDot(lang) {
  return `<i class="dot" style="background:${color(lang)}"></i>`;
}

function legend(el, langs) {
  const named = LANG_ORDER.filter((x) => langs.has(x) && LANG_VAR[x]);
  const other = LANG_ORDER.filter((x) => langs.has(x) && !LANG_VAR[x]);
  el.innerHTML = named.map((x) => `<span>${langDot(x)}${esc(x)}</span>`).join("")
    + (other.length ? `<span>${langDot(other[0])}${esc(other.join(", "))}</span>` : "");
}

function renderHero() {
  const rows = primary.filter((l) => l.speed).sort((a, b) => b.speed - a.speed);
  $("#headline").textContent = `${primary.length} PDF libraries tested on the same files`;
  const max = rows[0]?.speed || 1;
  const top = rows.slice(0, 14);
  $("#race").innerHTML = top.map((l, i) => `
    <li data-tip="<b>${esc(l.name)}</b> ${esc(l.lang)}<br>${fmtNum(l.speed)} pages/s">
      <span class="nm">${esc(l.name)}</span>
      <span class="track"><span class="bar" style="width:${Math.max(1.5, (l.speed / max) * 100)}%;background:${color(l.lang)};--i:${i}"></span></span>
      <span class="val">${fmtNum(l.speed)}</span>
    </li>`).join("");
  $("#stage-unit").textContent = `pages per second, top ${top.length} of ${rows.length}`;
  legend($("#legend-hero"), new Set(top.map((l) => l.lang)));
}

function renderStats() {
  const langs = new Set(primary.map((l) => l.lang));
  const jobs = D.runs.length;
  const fastest = primary.filter((l) => l.speed).sort((a, b) => b.speed - a.speed)[0];
  const best = primary.filter((l) => l.acc != null).sort((a, b) => b.acc - a.acc)[0];
  const stats = [
    [primary.length, "libraries"],
    [langs.size, "languages"],
    [jobs.toLocaleString("en-US"), "timed jobs"],
    [fastest ? fmtNum(fastest.speed) : "-", fastest ? `pages/s, ${fastest.name}` : "pages/s"],
  ];
  $("#stats").innerHTML = stats.map(([b, s]) => `<div class="stat"><b>${esc(b)}</b><span>${esc(s)}</span></div>`).join("");
  if (best) $("#stats").dataset.best = best.name;
}

function renderFilters() {
  const langs = LANG_ORDER.filter((x) => primary.some((l) => l.lang === x));
  const btn = (val, label, dot) => `<button class="chip" aria-pressed="${state.lang === val}" data-lang="${esc(val ?? "")}">${dot || ""}${esc(label)}</button>`;
  $("#filters").innerHTML = btn(null, "All") + langs.map((x) => btn(x, x, langDot(x))).join("");
  $("#filters").onclick = (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    state.lang = b.dataset.lang || null;
    renderFilters();
    renderBoard();
  };
}

function renderBoard() {
  const rows = primary.filter((l) => !state.lang || l.lang === state.lang);
  const key = state.sort;
  const val = (l) => (key === "name" ? l.name.toLowerCase() : key === "lang" ? LANG_ORDER.indexOf(l.lang) : l[key]);
  rows.sort((a, b) => {
    const va = val(a), vb = val(b);
    if (va == null && vb == null) return a.name.localeCompare(b.name);
    if (va == null) return 1;
    if (vb == null) return -1;
    const lower = key === "mem" || key === "big" ? 1 : -1; // less memory or time is better
    const d = typeof va === "string" ? va.localeCompare(vb) : va - vb;
    return (key === "name" || key === "lang" ? 1 : lower) * d * (state.dir === -1 ? 1 : -1);
  });
  const maxSpeed = Math.max(...primary.map((l) => l.speed || 0));
  const dash = `<span class="dash">-</span>`;
  $("#lb tbody").innerHTML = rows.map((l) => {
    const why = l.speed == null && !l.tasks.includes("extract") ? "No text extraction" : "";
    const sp = l.speed == null ? (why ? `<span class="dash" title="${why}">-</span>` : dash)
      : `<span class="cellbar">${fmtNum(l.speed)}<i style="width:${Math.max(2, (l.speed / maxSpeed) * 48)}px"></i></span>`;
    const robTip = l.robustList ? ["RC4", "AES-256", "Truncated"].map((n, i) => `${n}: ${l.robustList[i] || "n/a"}`).join("<br>") : "";
    const dots = l.robustList ? `<span class="robust-dots" data-tip="${robTip}">${l.robustList.map((s) => `<i class="${s === "pass" ? "on" : s === "partial" ? "half" : ""}"></i>`).join("")}</span>` : dash;
    return `<tr>
      <td><span class="sm-dot">${langDot(l.lang)}</span><a href="${esc(l.url)}" rel="noopener">${esc(l.name)}</a>${l.version ? `<span class="ver">${esc(shortVer(l))}</span>` : ""}</td>
      <td class="hide-sm"><span class="lang">${langDot(l.lang)}${esc(l.lang)}</span></td>
      <td class="hide-sm muted">${esc(l.engine)}</td>
      <td class="num">${sp}</td>
      <td class="num hide-sm">${l.big != null ? `${l.big < 10 ? l.big.toFixed(1) : Math.round(l.big)} s` : l.bigFail ? `<span class="dash">${l.bigFail}</span>` : dash}</td>
      <td class="num">${l.acc == null ? dash : pct(l.acc)}</td>
      <td class="num">${dots}</td>
      <td class="num hide-sm">${l.mem == null ? dash : `${Math.round(l.mem).toLocaleString("en-US")} MB`}</td>
    </tr>`;
  }).join("");
  document.querySelectorAll("#lb th button").forEach((b) => {
    if (b.dataset.sort === state.sort) b.setAttribute("aria-sort", state.dir === -1 ? "descending" : "ascending");
    else b.removeAttribute("aria-sort");
    b.onclick = () => {
      if (state.sort === b.dataset.sort) state.dir *= -1;
      else { state.sort = b.dataset.sort; state.dir = -1; }
      renderBoard();
    };
  });
}

function shortVer(l) {
  const v = String(l.version);
  if (l.id === "pdfkit") return "macOS " + (v.match(/Version ([\d.]+)/)?.[1] || v);
  return v.length > 14 ? v.slice(0, 14) : v;
}

function docsFor(task) {
  return [...new Set(D.runs.filter((r) => r.task === task).map((r) => r.doc))];
}

function renderSpeed() {
  const tabs = $("#task-tabs");
  tabs.innerHTML = TASKS.map((t) => {
    const n = new Set(D.runs.filter((r) => r.task === t.id && !libs.find((l) => l.id === r.lib)?.variant_of).map((r) => r.lib)).size;
    return `<button class="tab" role="tab" aria-selected="${t.id === state.task}" data-task="${t.id}">${t.label}<span class="count">${n}</span></button>`;
  }).join("");
  tabs.onclick = (e) => {
    const b = e.target.closest(".tab");
    if (!b) return;
    state.task = b.dataset.task;
    const docs = docsFor(state.task);
    state.doc = docs.includes("huge") ? "huge" : docs.includes("iso") ? "iso" : docs[0];
    renderSpeed();
  };
  const docMeta = new Map(D.docs.map((d) => [d.id, d]));
  const order = D.docs.map((d) => d.id);
  const docs = docsFor(state.task).sort((a, b) => order.indexOf(a) - order.indexOf(b));
  $("#doc-chips").innerHTML = docs.length > 1 ? docs.map((d) => `<button class="chip" aria-pressed="${d === state.doc}" data-doc="${d}">${esc(docMeta.get(d)?.title || d)}</button>`).join("") : "";
  $("#doc-chips").onclick = (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    state.doc = b.dataset.doc;
    renderSpeed();
  };
  const rs = D.runs.filter((r) => r.task === state.task && r.doc === state.doc && !libs.find((l) => l.id === r.lib)?.variant_of);
  const ok = rs.filter((r) => r.ok).sort((a, b) => a.median_ms - b.median_ms);
  const bad = rs.filter((r) => !r.ok);
  const lmin = Math.log10(Math.max(0.01, Math.min(...ok.map((r) => r.median_ms)) / 2));
  const lmax = Math.log10(Math.max(...ok.map((r) => r.median_ms)));
  const meta = docMeta.get(state.doc);
  $("#speed-bars").innerHTML = ok.map((r) => {
    const l = libs.find((x) => x.id === r.lib);
    const w = lmax > lmin ? ((Math.log10(r.median_ms) - lmin) / (lmax - lmin)) * 100 : 100;
    const pagesNote = r.pages_ok === false ? `<br>Pages: got ${r.pages}, expected ${r.expected_pages}` : "";
    const driftNote = r.drift ? `<br>Timed while the machine ran ${r.drift.toFixed(2)}x slower than its best` : "";
    const tip = `<b>${esc(l.name)}</b> ${esc(l.lang)}<br>Median ${fmtMs(r.median_ms)} over ${r.n} runs<br>First run ${fmtMs(r.first_ms)}<br>Peak memory ${r.peak_rss_mb ?? "-"} MB${r.chars != null ? `<br>${r.chars.toLocaleString("en-US")} characters` : ""}${pagesNote}${driftNote}`;
    return `<div class="brow" data-tip="${esc(tip)}">
      <span class="nm">${langDot(l.lang)}<span>${esc(l.name)}</span></span>
      <span class="track"><span class="bar" style="width:${Math.max(1, w)}%;background:${color(l.lang)}"></span></span>
      <span class="val">${fmtMs(r.median_ms)}${r.pages_ok === false ? " *" : ""}${r.drift ? " ~" : ""}</span>
    </div>`;
  }).join("") || `<p class="muted">No runs yet</p>`;
  const wrongPages = ok.filter((r) => r.pages_ok === false);
  let fails = "";
  if (wrongPages.length) fails += `<p>* Wrong page count: ${wrongPages.map((r) => esc(libs.find((x) => x.id === r.lib).name)).join(", ")}</p>`;
  const drifted = ok.filter((r) => r.drift);
  if (drifted.length) fails += `<p>~ Timed on a slowed-down machine: ${drifted.map((r) => esc(libs.find((x) => x.id === r.lib).name)).join(", ")}</p>`;
  if (bad.length) {
    fails += `<b>Failed on ${esc(meta?.title || state.doc)}</b><ul>${bad.map((r) => `<li>${esc(libs.find((x) => x.id === r.lib).name)}: ${esc(cleanErr(r.error))}</li>`).join("")}</ul>`;
  }
  $("#speed-fails").innerHTML = fails;
}

function cleanErr(e) {
  return String(e || "").replace(/\/Users\/[^\s]+\/pdf-bench\//g, "").split("\n")[0].slice(0, 140);
}

function heatColor(x) {
  // One hue, light to dark: blue on the dark surface. 0 -> near surface, 1 -> full blue.
  const a = 0.04 + 0.42 * Math.max(0, Math.min(1, x)) ** 2;
  return `rgba(51, 140, 237, ${a.toFixed(3)})`;
}

function renderHeat() {
  const rows = primary.filter((l) => l.acc != null).sort((a, b) => b.acc - a.acc);
  const acc = new Map(D.accuracy.map((a) => [`${a.lib}|${a.doc}`, a]));
  const head = `<thead><tr><th scope="col">Library</th>${ACC_DOCS.map((d) => `<th scope="col" class="col">${ACC_LABEL[d]}</th>`).join("")}<th scope="col" class="col">Average</th></tr></thead>`;
  const body = rows.map((l) => {
    const cells = ACC_DOCS.map((d) => {
      const a = acc.get(`${l.id}|${d}`);
      if (!a || a.failed) return `<td class="cell fail" data-tip="<b>${esc(l.name)}</b><br>Failed on ${ACC_LABEL[d]}">fail</td>`;
      const tip = `<b>${esc(l.name)}</b>, ${ACC_LABEL[d]}<br>Right words, any order: ${pct(a.content)}<br>Right words, right order: ${pct(a.order)}`;
      return `<td class="cell" style="background:${heatColor(a.order)}" data-tip="${esc(tip)}">${Math.round(a.order * 100)}</td>`;
    }).join("");
    return `<tr><td><span class="lang">${langDot(l.lang)}${esc(l.name)}</span></td>${cells}<td class="cell"><b>${Math.round(l.acc * 100)}</b></td></tr>`;
  }).join("");
  $("#heat").innerHTML = head + `<tbody>${body}</tbody>`;
}

const ICON = {
  pass: `<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="currentColor" opacity=".18"/><path d="M4.8 8.3l2.1 2.1 4.3-4.6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  partial: `<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="currentColor" opacity=".18"/><path d="M5 8h6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`,
  fail: `<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="currentColor" opacity=".18"/><path d="M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`,
};

function robCell(r, kind) {
  const s = r?.status || "n/a";
  if (s === "n/a") return `<td><span class="st na">-</span></td>`;
  const label = { pass: "Works", partial: "Partly", fail: "Fails" }[s];
  const bits = [];
  if (r.pages != null) bits.push(`Pages: ${r.pages}`);
  if (r.chars != null) bits.push(`Characters: ${r.chars.toLocaleString("en-US")}`);
  if (r.match_plain != null) bits.push(`Matches the unencrypted text: ${pct(r.match_plain)}`);
  if (r.error) bits.push(`Error: ${esc(cleanErr(r.error))}`);
  return `<td><span class="st ${s}" data-tip="${esc(bits.join("<br>") || label)}">${ICON[s]}${label}</span></td>`;
}

function renderRobust() {
  const rows = primary.filter((l) => l.robust != null).sort((a, b) => b.robust - a.robust || a.name.localeCompare(b.name));
  const rob = new Map(D.robustness.map((r) => [r.lib, r]));
  $("#rob").innerHTML = `<thead><tr><th scope="col">Library</th><th scope="col">RC4 encrypted spec</th><th scope="col">AES-256 encrypted</th><th scope="col">Truncated file</th></tr></thead><tbody>${rows.map((l) => {
    const r = rob.get(l.id);
    return `<tr><td><span class="lang">${langDot(l.lang)}${esc(l.name)}</span></td>${robCell(r.iso)}${robCell(r.aes256)}${robCell(r.truncated)}</tr>`;
  }).join("")}</tbody>`;
}

function renderRuntimes() {
  const groups = libs.filter((l) => !l.variant_of && libs.some((v) => v.variant_of === l.id));
  const cards = [];
  for (const base of groups) {
    const task = base.tasks.includes("extract") ? "extract" : "merge";
    const doc = task === "extract" ? "huge" : "arxiv+irs+huge";
    const entries = [["Node", base.id], ["Bun", `${base.id}@bun`], ["Deno", `${base.id}@deno`]]
      .map(([rt, id]) => [rt, run(id, task, doc)]).filter(([, r]) => r);
    if (entries.length < 2) continue;
    const okRuns = entries.filter(([, r]) => r.ok);
    const max = Math.max(...okRuns.map(([, r]) => r.median_ms));
    const min = Math.min(...okRuns.map(([, r]) => r.median_ms));
    cards.push(`<div class="rt-card">
      <h3>${esc(base.name)}</h3>
      <p>${task === "extract" ? "Extract text, 2,000 pages" : "Merge 2,157 pages"}</p>
      ${entries.map(([rt, r]) => r.ok
        ? `<div class="rt-row" data-tip="<b>${esc(base.name)} on ${rt}</b><br>Median ${fmtMs(r.median_ms)}<br>Peak memory ${r.peak_rss_mb ?? "-"} MB"><span>${rt}</span><span class="track"><span class="bar${r.median_ms === min ? " best" : ""}" style="width:${(r.median_ms / max) * 100}%"></span></span><span class="val">${fmtMs(r.median_ms)}</span></div>`
        : `<div class="rt-row"><span>${rt}</span><span class="muted">failed</span><span></span></div>`).join("")}
    </div>`);
  }
  $("#rt").innerHTML = cards.join("") || `<p class="muted">No runtime runs yet</p>`;
}

const ver = (s) => (s ? (String(s).match(/\d+\.\d+(\.\d+)?/) || [s])[0] : "");

function renderMethod() {
  const m = D.machine || {};
  const rt = m.runtimes || {};
  // CI runs each language group on its own runner, and runners differ in CPU.
  const shards = m.shards || [];
  const models = new Set(shards.map((s) => s.cpu)).size;
  const size = `${m.cores || "?"} cores, ${m.memory_gb || "?"} GB`;
  const kv = [
    ["CPU", shards.length ? `${models} ${models === 1 ? "model" : "models"} across ${shards.length} runners, ${size} each` : `${m.cpu || "-"}, ${size}`],
    ["Control job", m.control_ms && fmtMs(m.control_ms)],
    ["OS", m.os],
    ["Python", ver(rt.python)], ["Node", ver(rt.node)], ["Bun", ver(rt.bun)], ["Deno", ver(rt.deno)], ["Go", ver(rt.go)],
    ["Rust", ver(rt.rustc)], ["Java", rt.java && "OpenJDK " + ver(rt.java)], [".NET", ver(rt.dotnet)], ["PHP", ver(rt.php)],
    ["Perl", ver(rt.perl)], ["Ruby", ver(rt.ruby)], ["Swift", ver(rt.swift)],
    ["Run on", m.date],
  ].filter(([, v]) => v);
  $("#machine").innerHTML = kv.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("");
  const timed = shards.some((s) => s.control_ms);
  const controlTip = "Time for the same fixed work on every runner so lower means a faster machine";
  $("#runners-title").hidden = $("#runners").hidden = !shards.length;
  $("#runners").innerHTML = `<thead><tr><th scope="col">Runner</th><th scope="col">CPU</th>${timed ? `<th scope="col" class="num" data-tip="${controlTip}">Control job</th>` : ""}</tr></thead><tbody>${shards.map((s) => `<tr><td>${esc(s.id)}</td><td>${esc(s.cpu || "-")}</td>${timed ? `<td class="num">${s.control_ms ? fmtMs(s.control_ms) : "-"}</td>` : ""}</tr>`).join("")}</tbody>`;
  $("#docs").innerHTML = `<thead><tr><th scope="col">File</th><th scope="col" class="num">Pages</th></tr></thead><tbody>${D.docs.map((d) => `<tr><td data-tip="${esc(d.note || d.title)}">${esc(d.title)}</td><td class="num">${d.pages.toLocaleString("en-US")}</td></tr>`).join("")}</tbody>`;
  $("#updated").textContent = `Results from ${m.date || D.generated}`;
}

function setupTips() {
  const tip = $("#tip");
  let current = null;
  const show = (el, x, y) => {
    tip.innerHTML = el.dataset.tip;
    tip.hidden = false;
    const r = tip.getBoundingClientRect();
    const left = Math.min(window.innerWidth - r.width - 8, Math.max(8, x + 14));
    const top = y + 18 + r.height > window.innerHeight ? y - r.height - 12 : y + 18;
    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  };
  document.addEventListener("pointermove", (e) => {
    const el = e.target.closest("[data-tip]");
    if (!el) { if (current) { tip.hidden = true; current = null; } return; }
    current = el;
    show(el, e.clientX, e.clientY);
  });
  document.addEventListener("pointerleave", () => { tip.hidden = true; });
  document.addEventListener("scroll", () => { tip.hidden = true; current = null; }, { passive: true });
}

// Theme switch: dark by default, light on request, remembered per browser.
(() => {
  const btn = document.getElementById("theme-btn");
  if (!btn) return;
  const root = document.documentElement;
  const meta = document.querySelector('meta[name="theme-color"]');
  const sync = () => {
    const light = root.dataset.theme === "light";
    btn.setAttribute("aria-label", light ? "Switch to dark theme" : "Switch to light theme");
    if (meta) meta.content = light ? "#fdfcfc" : "#08090a";
  };
  btn.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
    sync();
  });
  sync();
})();
