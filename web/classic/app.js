/* Hollow Hearth — browser client.
   Boots Pyodide, unpacks the real Python engine, and drives it through the same
   execute() the terminal REPL uses. All game state lives in Python; this file
   only sends commands and paints the panels from the JSON view it gets back. */

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.26.2/full/";
let api = null;           // clients.web_state module proxy
let job = "";             // chosen trade
const $ = (id) => document.getElementById(id);

/* ------------------------------------------------------------------ boot */
function setBoot(msg, pct) {
  $("boot-msg").textContent = msg;
  $("boot-fill").style.width = pct + "%";
}

async function boot() {
  try {
    setBoot("summoning the interpreter…", 12);
    const pyodide = await loadPyodide({ indexURL: PYODIDE_URL });
    window._py = pyodide;
    setBoot("unpacking the town…", 45);
    const buf = await (await fetch("../game.zip")).arrayBuffer();
    pyodide.unpackArchive(buf, "zip");
    pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
    setBoot("reading the rolls…", 78);
    api = pyodide.pyimport("clients.web_state");
    try { VOCAB = JSON.parse(api.api_vocab()); } catch (e) { /* keep defaults */ }
    loadHistory();
    setBoot("ready", 100);
    showStart();
  } catch (e) {
    setBoot("the town would not wake: " + e, 100);
    console.error(e);
  }
}

/* ---------------------------------------------------------------- start */
function showStart() {
  const jobs = JSON.parse(api.api_jobs());
  const list = $("job-list");
  const mk = (name, blurb, hrs) => {
    const b = document.createElement("button");
    b.className = "job";
    b.innerHTML = `${name}<small>${hrs} · ${blurb}</small>`;
    b.onclick = () => {
      job = (name === "no trade") ? "" : name;
      [...list.children].forEach((c) => c.classList.remove("sel"));
      b.classList.add("sel");
    };
    return b;
  };
  list.appendChild(mk("no trade", "live on your wits and your purse", "—"));
  jobs.forEach((j) =>
    list.appendChild(mk(j.name,
      j.blurb, `${String(j.start).padStart(2, "0")}–${String(j.end).padStart(2, "0")}`)));
  list.firstChild.classList.add("sel");

  $("boot").classList.add("hidden");
  $("start").classList.remove("hidden");
  $("begin").onclick = begin;

  // offer to resume the last autosaved game
  const auto = localStorage.getItem(AUTO);
  const cont = $("continue");
  if (auto) {
    let m = null; try { m = JSON.parse(auto).meta; } catch (e) { /* ignore */ }
    cont.textContent = m ? `↺ continue — ${m.name}, ${m.stamp}` : "↺ continue last game";
    cont.classList.remove("hidden");
    cont.onclick = () => loadKey(AUTO);
  }
}

function begin() {
  const seed = parseInt($("f-seed").value || "2", 10);
  const days = parseInt($("f-days").value || "45", 10);
  const res = JSON.parse(api.api_new_game(seed, days, job));
  $("start").classList.add("hidden");
  $("game").classList.remove("hidden");
  buildQuick();
  echoSystem(`You are ${res.view.player.name}, newly lodged at the Tavern. `
    + `Something here is wrong. Type 'help', or click the town.`);
  render(res.view);
  $("cmd").focus();
}

/* ------------------------------------------------------------- commands */
function send(cmd) {
  cmd = (cmd || "").trim();
  if (!cmd) return;
  echo(cmd);
  const res = JSON.parse(api.api_do(cmd));
  if (cmd === "help") { echoHelp(); }
  else if (res.out) { echoOut(res.out); }
  render(res.view);
}

function echo(t) { addLine(t, "echo"); }
function echoSystem(t) { addLine(t, "sys"); }
function echoOut(t) { addLine(t, ""); }
function echoHelp() { addLine(JSON.parse(api.api_help()).trim(), "sys"); }
function addLine(text, cls) {
  const d = document.createElement("div");
  d.className = "line " + cls;
  d.textContent = text;
  const out = $("out");
  out.appendChild(d);
  out.scrollTop = out.scrollHeight;
}

const QUICK = ["look", "wait 1", "sleep 7", "eat", "work", "status",
               "larder", "treasures", "casebook", "map"];
function buildQuick() {
  const q = $("quick");
  if (q.dataset.built) return;
  q.dataset.built = "1";
  QUICK.forEach((v) => {
    const b = document.createElement("button");
    b.className = "qv"; b.textContent = v;
    b.onclick = () => { send(v); $("cmd").focus(); };
    q.appendChild(b);
  });
}

/* ----------------------------------------------------------- rendering */
let V = null;              // the latest view, for the menus to read
const readSigns = [];
function render(v) {
  if (!v || !v.clock) return;
  V = v;
  renderHeader(v);
  renderMap(v.map);
  renderHere(v.here);
  renderStatus(v.player, v.life);
  renderHold(v.holdings);
  v.notices.forEach((n) => { addLine(n, "note"); readSigns.push(n); });
  if (readSigns.length > 24) readSigns.splice(0, readSigns.length - 24);
  renderSigns(v);
  saveSoon();
  if (v.over) gameOver(v.over);
}

function renderHeader(v) {
  $("h-clock").textContent = v.clock.stamp;
  $("h-season").textContent = v.clock.festival
    ? `${v.clock.season} · ${v.clock.festival}` : v.clock.season;
  $("h-weather").textContent = v.clock.storm ? "⛆ storm" : "";
  $("h-where").textContent = v.player.location;
  const s = v.player.standing;
  const st = $("h-standing");
  st.textContent = `standing ${s}`;
  st.classList.toggle("warn", s < 30);
}

function renderMap(m) {
  const codeCls = { r: "c-r", h: "c-h", s: "c-s", c: "c-c", w: "c-w",
                    o: "c-o", p: "c-p", m: "c-m", "@": "c-at" };
  let html = "";
  for (let y = 0; y < m.rows.length; y++) {
    const row = m.rows[y], codes = m.codes[y];
    let i = 0;
    while (i < row.length) {
      const code = codes[i];
      let j = i;
      while (j < row.length && codes[j] === code) j++;
      const seg = esc(row.slice(i, j));
      const cls = codeCls[code];
      html += cls ? `<span class="${cls}">${seg}</span>` : seg;
      i = j;
    }
    html += "\n";
  }
  $("map").innerHTML = html;

  const leg = $("legend");
  leg.innerHTML = "";
  m.legend.forEach((L) => {
    const s = document.createElement("span");
    s.className = "leg c-" + kindCode(L.kind) + (L.here ? " here" : "");
    s.innerHTML = `<span class="m c-${kindCode(L.kind)}">${L.mark}</span>${esc(L.name)}`;
    s.title = L.here ? "act here" : "go " + L.name;
    s.onclick = (e) => L.here
      ? popover(e.currentTarget, placeSections())
      : send("go " + L.name.replace(/^the /, ""));
    leg.appendChild(s);
  });
}
function kindCode(k) {
  return { home: "h", social: "s", civic: "c", work: "w", outdoor: "o" }[k] || "p";
}

function renderHere(h) {
  const el = $("here");
  let html = `<div class="sub place-act" title="what you can do here">`
    + `▸ at ${esc(h.place)}</div>`;
  if (h.present.length) {
    h.present.forEach((o) => {
      html += `<div class="who" data-n="${esc(o.name)}">${esc(o.name)} `
        + `<span class="r">${esc(o.role)}</span> — <span class="a">${esc(o.action)}</span></div>`;
    });
  } else html += `<div class="none">no one about</div>`;
  if (h.passersby.length) {
    html += `<div class="sub">on the lanes</div>`;
    h.passersby.forEach((o) => {
      html += `<div class="who pass" data-n="${esc(o.name)}">~ ${esc(o.name)} `
        + `<span class="r">${esc(o.role)}</span>, bound for ${esc(o.to)}</div>`;
    });
  }
  el.innerHTML = html;
  el.querySelector(".place-act").onclick = (e) => popover(e.currentTarget, placeSections());
  el.querySelectorAll(".who").forEach((w) => {
    w.onclick = () => popover(w, personSections(w.dataset.n));
  });
}

/* ---- generic popover action menu (sections → items → optional submenus) ---- */
let popEl = null;
function closePop() { if (popEl) { popEl.remove(); popEl = null; } }
function popover(anchor, sections) {
  closePop();
  const box = document.createElement("div");
  box.className = "popmenu"; box._anchor = anchor;
  document.body.appendChild(box); popEl = box;
  fillPop(box, sections);
}
function fillPop(box, sections) {
  box.innerHTML = "";
  sections.forEach((sec) => {
    if (sec.back) {
      const b = mkItem("‹ back", null, () => fillPop(box, sec.back()));
      b.classList.add("pm-back"); box.appendChild(b);
    }
    if (sec.title) {
      const t = document.createElement("div");
      t.className = "pm-title"; t.textContent = sec.title; box.appendChild(t);
    }
    (sec.items || []).forEach((it) => {
      box.appendChild(mkItem(it.label, it.hint, () => {
        if (it.sub) { fillPop(box, it.sub()); placePop(box); }
        else { closePop(); send(it.cmd); }
      }));
    });
    if (sec.empty && (!sec.items || !sec.items.length)) {
      const d = document.createElement("div");
      d.className = "pm-none"; d.textContent = sec.empty; box.appendChild(d);
    }
  });
  placePop(box);
}
function mkItem(label, hint, onclick) {
  const b = document.createElement("button");
  b.className = "pm-item";
  b.innerHTML = `<span>${esc(label)}</span>`
    + (hint ? `<span class="pm-hint">${esc(hint)}</span>` : "");
  b.onclick = (e) => { e.stopPropagation(); onclick(); };
  return b;
}
function placePop(box) {
  const a = box._anchor; if (!a) return;
  const r = a.getBoundingClientRect();
  const bw = box.offsetWidth, bh = box.offsetHeight;
  let x = Math.min(r.left, window.innerWidth - bw - 8);
  let y = r.bottom + 4;
  if (y + bh > window.innerHeight - 8) y = Math.max(8, r.top - bh - 4);
  box.style.left = Math.max(8, x) + "px";
  box.style.top = Math.max(8, y) + "px";
}

function atTavern() { return V && V.player && V.player.location === "the Tavern"; }

/* ---- the rich menus: context comes from the latest view V ---- */
function personSections(name) {
  const here = ((V.here && V.here.present) || []).map((p) => p.name);
  const m = V.menus || {};
  const askSub = () => [{
    back: () => personSections(name), title: `ask ${name} about…`,
    items: (m.has_case ? [{ label: "the case", cmd: `ask ${name} about case` }] : [])
      .concat(here.filter((n) => n !== name).map((n) =>
        ({ label: n, cmd: `ask ${name} about ${n}` }))),
    empty: "no one here to ask about",
  }];
  const giveSub = () => [{
    back: () => personSections(name), title: `give ${name}…`,
    items: (m.give_kinds || []).map((g) =>
      ({ label: g.kind, hint: g.made ? "made — free" : "£4", cmd: `give ${name} a ${g.kind}` })),
  }];
  return [
    { title: name, items: [
      { label: "talk", hint: "pass the time", cmd: `talk ${name}` },
      { label: "gossip", hint: "trade rumor", cmd: `chat ${name}` },
      { label: "ask about…", sub: askSub },
      { label: "their routine", hint: "habits", cmd: `routine ${name}` },
    ]},
    { title: "warmth", items: [
      ...(atTavern() ? [{ label: "stand a drink", hint: "treat", cmd: `treat ${name}` }] : []),
      { label: "give a gift…", sub: giveSub },
      { label: "court", hint: "romance", cmd: `court ${name}` },
      { label: "propose", cmd: `propose ${name}` },
    ]},
    { title: "mend & tend", items: [
      { label: "console", hint: "comfort the low", cmd: `console ${name}` },
      { label: "tend", hint: "sit with the ill", cmd: `tend ${name}` },
      { label: "praise", hint: "lift their name", cmd: `praise ${name}` },
      { label: "defend", hint: "rebut a rumor", cmd: `defend ${name}` },
      { label: "apologize", hint: "make amends", cmd: `apologize to ${name}` },
      { label: "invite along", hint: "a shared evening", cmd: `invite ${name}` },
      { label: "reconcile with…", sub: () => [{
        back: () => personSections(name), title: `reconcile ${name} and…`,
        items: here.filter((n) => n !== name).map((n) =>
          ({ label: n, cmd: `reconcile ${name} and ${n}` })),
        empty: "no one else here" }] },
      { label: "match with…", sub: () => [{
        back: () => personSections(name), title: `match ${name} with…`,
        items: here.filter((n) => n !== name).map((n) =>
          ({ label: n, cmd: `match ${name} and ${n}` })),
        empty: "no one else here" }] },
    ]},
    { title: "watch", items: [
      { label: "follow after dark", cmd: `follow ${name}` },
      { label: "take a statement", hint: "whereabouts", cmd: `whereabouts ${name}` },
      { label: "rummage their yard", hint: "risky", cmd: `rummage ${name}` },
      { label: "break in", hint: "very risky", cmd: `breakin ${name}` },
    ]},
    { title: "the law & the town", items: [
      { label: "warn them", cmd: `warn ${name}` },
      { label: "report to the law", cmd: `report ${name}` },
      { label: "spread a rumor", hint: "you become a liar", cmd: `spread ${name}` },
      { label: "accuse publicly", hint: "stake your name", cmd: `accuse ${name}` },
      { label: "make good a loan", hint: "lend", cmd: `lend ${name}` },
      { label: "deliver a parcel", cmd: `deliver ${name}` },
    ]},
  ];
}

function lifeSections() {
  const travelSub = () => [{ back: lifeSections, title: "a day's journey", items: [
    { label: "Harrowgate", hint: "market town", cmd: "travel harrowgate" },
    { label: "the Michaelmas Fair", hint: "autumn only", cmd: "travel fair" },
    { label: "Saltmarsh", hint: "the coast, 2 days", cmd: "travel saltmarsh" },
  ]}];
  const performSub = () => [{ back: lifeSections, title: "perform to the room", items: [
    { label: "the fiddle", cmd: "perform fiddle" }, { label: "a song", cmd: "perform song" },
    { label: "a tale", cmd: "perform tale" }, { label: "whittle", cmd: "perform whittling" },
  ]}];
  const petSub = () => [{ back: lifeSections, title: "take in a companion", items: [
    { label: "a dog", hint: "it guards", cmd: "adopt dog" },
    { label: "a cat", hint: "it forages", cmd: "adopt cat" },
  ]}];
  return [
    { title: "your life", items: [
      { label: "aspirations", hint: "soft goals", cmd: "aspirations" },
      { label: "the memory book", hint: "memoir", cmd: "memoir" },
      { label: "your circle", hint: "friendship tiers", cmd: "bonds" },
      { label: "practised skills", cmd: "skills" },
      { label: "the family line", hint: "legacy", cmd: "legacy" },
      { label: "your household", hint: "family", cmd: "family" },
    ]},
    { title: "pastimes & the town", items: [
      { label: "the catalogue", hint: "forage/fish/relics", cmd: "catalogue" },
      { label: "the valley's legends", hint: "folklore", cmd: "folklore" },
      { label: "your hobbies", cmd: "hobbies" },
      { label: "perform…", sub: performSub },
      { label: "town projects", hint: "civic", cmd: "projects" },
      { label: "join the contest", hint: "compete", cmd: "compete" },
    ]},
    { title: "bonds & the wider world", items: [
      { label: "read your letters", cmd: "letters" },
      { label: "your companion", hint: "pet", cmd: "companion" },
      { label: "take in a pet…", sub: petSub },
      { label: "where you can go", hint: "travel", cmd: "travel" },
      { label: "take a journey…", sub: travelSub },
      { label: "your rooms", hint: "decor", cmd: "rooms" },
      { label: "host friends", hint: "a gathering at home", cmd: "host" },
    ]},
  ];
}

function placeSections() {
  const m = V.menus || {}; const loc = m.location || "here";
  const waitSub = () => [{
    back: placeSections, title: "let time pass", items: [
      { label: "an hour", cmd: "wait 1" }, { label: "three hours", cmd: "wait 3" },
      { label: "till evening", cmd: "wait 6" }, { label: "sleep the night", cmd: "sleep 7" },
    ],
  }];
  const acts = [
    { label: "look around", cmd: "look" },
    { label: "search here", hint: "documents/objects", cmd: "search" },
    { label: "wait / rest…", sub: waitSub },
  ];
  if (m.venue_here) acts.splice(1, 0, { label: `join ${m.venue_name}`, hint: "take part", cmd: "join" });
  if (m.at_work) acts.push({ label: "work your shift", cmd: "work" });
  if (m.at_post) acts.push({ label: "read the post", hint: "mail", cmd: "mail" });
  const sections = [{ title: loc, items: acts }];

  if (m.at_home) {
    const sub = (title, list, verb, empty) => () => [{
      back: placeSections, title, empty,
      items: (list || []).map((x) => ({ label: x, cmd: `${verb} ${x}` })),
    }];
    sections.push({ title: "your home", items: [
      { label: "plant a crop…", sub: sub("sow a row", m.plant, "plant", "nothing is in season now") },
      ...(m.harvest_ready ? [{ label: "harvest", hint: "ripe", cmd: "harvest" }] : []),
      { label: "cook…", sub: sub("cook a dish", m.cook, "cook", "you lack the makings") },
      { label: "craft…", sub: sub("craft a good", m.craft, "craft", "you lack the materials") },
      ...(m.has_animals ? [{ label: "feed the coop", cmd: "feed" }] : []),
      { label: "tend the garden", cmd: "garden" },
      { label: "furnish", hint: "comfort", cmd: "furnish" },
      { label: "decorate", hint: "charm", cmd: "decorate" },
    ]});
  }
  if (m.at_market) {
    const sellSub = () => [{
      back: placeSections, title: "sell at market", empty: "your larder is bare",
      items: (m.sell || []).map((i) => ({ label: i, cmd: `sell ${i}` })),
    }];
    const coopSub = () => [{
      back: placeSections, title: "buy a beast",
      items: (m.animals || []).map((a) => ({ label: a, cmd: `coop ${a}` })),
    }];
    sections.push({ title: "the market", items: [
      { label: "sell wares…", sub: sellSub },
      { label: "buy livestock…", sub: coopSub },
    ]});
  }
  if (m.dwelling === "tavern")
    sections.push({ title: "lodging", items: [{ label: "rent a cottage", cmd: "home rent" }] });
  else if (m.dwelling === "rented")
    sections.push({ title: "lodging", items: [{ label: "buy your home", hint: "the deed", cmd: "home buy" }] });
  return sections;
}

function renderStatus(p, life) {
  const need = (k) => {
    const v = p.needs[k], pct = Math.round(v * 100);
    const cls = v < 0.25 ? "low" : v < 0.5 ? "mid" : "";
    return `<div class="need"><span class="lbl">${k}</span>`
      + `<span class="bar ${cls}"><i style="width:${pct}%"></i></span>`
      + `<span class="v">${pct}%</span></div>`;
  };
  const rankName = ["", "", "seasoned ", "master "][p.job_rank] || "";
  let html = need("energy") + need("hunger") + need("social") + need("fun");
  html += `<div class="sub">purse &amp; place</div>`;
  html += stat("coin", "£" + p.wealth);
  html += stat("trade", p.job ? `${rankName}${p.job}` : "none");
  html += stat("standing", p.standing);
  html += stat("home", `${p.dwelling}${p.home_tier ? " · " + p.home_tier : ""}`
    + `${p.comfort ? " · comfort " + p.comfort : ""}`);
  if (life) html += renderLife(life);
  if (p.place_tags.length)
    html += `<div class="sub">this place</div><div>${p.place_privacy} — `
      + p.place_tags.map((t) => `<span class="chip">${esc(t)}</span>`).join("") + `</div>`;
  $("status").innerHTML = html;
  const la = $("status").querySelector(".life-act");
  if (la) la.onclick = (e) => popover(e.currentTarget, lifeSections());
}
function renderLife(l) {
  let h = `<div class="sub life-act" title="your goals, bonds & pastimes">`
    + `▸ your life</div>`;
  if (l.background) h += stat("who", l.background);
  h += stat("aspirations", `${l.aspirations.done}/${l.aspirations.total}`
    + (l.aspirations.focus ? ` · ${l.aspirations.focus}` : ""));
  if (l.titles.length)
    h += `<div class="stat"><span class="k">titles</span><span>`
      + l.titles.map((t) => `<span class="chip heart">${esc(t)}</span>`).join(" ")
      + `</span></div>`;
  h += stat("circle", `${l.circle.friends} friends · ${l.circle.confidants} confidants`
    + (l.matches ? ` · ${l.matches} matched` : ""));
  const extras = [];
  if (l.companion) extras.push(`companion ${l.companion}`);
  if (l.travelled) extras.push(`${l.travelled}/3 places seen`);
  if (l.legends_known) extras.push(`${l.legends_known} legends`);
  if (l.memoir) extras.push(`${l.memoir} memories`);
  if (extras.length) h += stat("also", extras.join(" · "));
  if (l.notoriety.band !== "clear")
    h += `<div class="stat"><span class="k">notoriety</span>`
      + `<span class="chip low">${esc(l.notoriety.band)} (${l.notoriety.level})</span></div>`;
  return h;
}
function stat(k, v) {
  return `<div class="stat"><span class="k">${k}</span><span>${esc(String(v))}</span></div>`;
}

function renderHold(h) {
  let html = "";
  const larder = Object.entries(h.larder);
  html += `<div class="sub">larder</div>`;
  html += larder.length
    ? larder.map(([k, n]) => `<span class="chip">${n}× ${esc(k)}</span>`).join("")
    : `<div class="none">bare</div>`;
  html += `<div class="sub">keepsakes</div>`;
  html += h.keepsakes.length
    ? h.keepsakes.map((k) => `<span class="chip${k.dearest ? " heart" : ""}">`
        + `${k.dearest ? "♥ " : ""}${esc(k.name)}</span>`).join("")
    : `<div class="none">nothing treasured yet</div>`;
  if (h.plots.length || h.animals.length) {
    html += `<div class="sub">holding</div>`;
    h.plots.forEach((p) => html += `<span class="chip">${esc(p.crop)} (${esc(p.state)})</span>`);
    h.animals.forEach((a) => html += `<span class="chip">${a.n} ${esc(a.kind)}</span>`);
  }
  $("hold").innerHTML = html;
}

function renderSigns(v) {
  // left column: the felt signs you've read (the threat's telegraphing)
  let left = `<div class="sub">signs you've read</div>`;
  if (!readSigns.length) left += `<div class="none">nothing amiss… yet</div>`;
  else readSigns.slice().reverse().forEach((n) =>
    left += `<div class="sig-note">${esc(n)}</div>`);
  // right column: the town chronicle
  let right = `<div class="sub">the chronicle</div>`;
  const evs = v.log.filter((e) => e.cat !== "summary").slice(-16).reverse();
  if (!evs.length) right += `<div class="none">quiet, so far</div>`;
  evs.forEach((e) => right += `<div class="ev ${esc(e.cat)}">${esc(e.text)}</div>`);
  $("signs").innerHTML = `<div>${left}</div><div>${right}</div>`;
}

/* ------------------------------------------------------- save / load ---- */
const SP = "hh:save:", AUTO = "hh:autosave";
// A save costs a few hundred ms in Pyodide late in a game, so it waits for
// a quiet moment (~1.5 s after the last command, or the tab hidden/closed)
// instead of running after every command.
let saveDirty = false, saveTimer = null;
function saveSoon() {
  saveDirty = true;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flushSave, 1500);
}
function flushSave() {
  clearTimeout(saveTimer); saveTimer = null;
  if (!saveDirty) return;
  saveDirty = false;
  autosave();
}
document.addEventListener("visibilitychange", () => { if (document.hidden) flushSave(); });
window.addEventListener("pagehide", flushSave);
// a failed autosave must not go unnoticed: say so (once, until one succeeds)
let autosaveWarned = false;
function autosave() {
  if (!api || !V) return;
  try { localStorage.setItem(AUTO, api.api_save()); autosaveWarned = false; }
  catch (e) {
    if (autosaveWarned) return;
    autosaveWarned = true;
    echoSystem("⚠ The autosave failed: this browser's storage for the game is full. "
      + "Delete old saves or your progress won't survive a reload.");
    toast("autosave failed — storage full");
  }
}
function saveNamed() {
  if (!V) return;
  const def = "Day " + V.clock.day;
  const name = (window.prompt("name this save:", def) || "").trim();
  if (!name) return;
  try { localStorage.setItem(SP + name, api.api_save()); toast(`saved “${name}”`); }
  catch (e) { toast("couldn't save — storage full?"); }
}
function listSaves() {
  const out = [];
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    if (k !== AUTO && !k.startsWith(SP)) continue;
    let meta = null;
    try { meta = JSON.parse(localStorage.getItem(k)).meta; } catch (e) { /* skip */ }
    out.push({ key: k, name: k === AUTO ? "↺ autosave" : k.slice(SP.length), meta });
  }
  out.sort((a, b) => (a.key === AUTO ? -1 : b.key === AUTO ? 1 : a.name.localeCompare(b.name)));
  return out;
}
function openSaves() {
  const list = $("saves-list"); list.innerHTML = "";
  const saves = listSaves();
  if (!saves.length)
    list.innerHTML = `<div class="saves-empty">no saved games in this browser yet</div>`;
  saves.forEach((s) => {
    const row = document.createElement("div"); row.className = "save-row";
    const nm = document.createElement("span"); nm.className = "nm";
    nm.textContent = s.name; nm.onclick = () => loadKey(s.key);
    const when = document.createElement("span"); when.className = "when";
    when.textContent = s.meta ? `${s.meta.name} · ${s.meta.stamp}` : "";
    const del = document.createElement("button");
    del.className = "del"; del.textContent = "×"; del.title = "delete";
    del.onclick = (e) => { e.stopPropagation(); localStorage.removeItem(s.key); openSaves(); };
    row.append(nm, when, del); list.appendChild(row);
  });
  $("saves").classList.remove("hidden");
}
function loadKey(k) {
  const blob = localStorage.getItem(k); if (!blob) return;
  let res;
  try { res = JSON.parse(api.api_load(blob)); }
  catch (e) { toast("this save could not be read"); return; }
  ["saves", "start", "boot", "over"].forEach((id) => $(id).classList.add("hidden"));
  $("game").classList.remove("hidden");
  buildQuick();
  echoSystem(res.out); render(res.view); $("cmd").focus();
}
let toastT;
function toast(msg) {
  const t = $("toast"); t.textContent = msg; t.classList.remove("hidden");
  clearTimeout(toastT); toastT = setTimeout(() => t.classList.add("hidden"), 1900);
}

/* --------------------------------------------- history + tab-completion --- */
let VOCAB = { verbs: [], jobs: [], keepsakes: [], crops: [], dishes: [],
              crafts: [], animals: [] };
const PERSON_VERBS = new Set(["talk", "chat", "treat", "follow", "warn", "spread",
  "rummage", "breakin", "break", "whereabouts", "report", "accuse", "court",
  "propose", "lend", "deliver", "routine", "pay", "give", "ask"]);
const HIST_KEY = "hh:history";
let history = [], histIdx = 0, draft = "";
let comp = null;

function loadHistory() {
  try { history = JSON.parse(localStorage.getItem(HIST_KEY)) || []; }
  catch (e) { history = []; }
  histIdx = history.length;
}
function pushHistory(cmd) {
  if (!cmd) return;
  if (history[history.length - 1] !== cmd) history.push(cmd);
  if (history.length > 60) history = history.slice(-60);
  histIdx = history.length;
  try { localStorage.setItem(HIST_KEY, JSON.stringify(history)); } catch (e) { /* ok */ }
}
function setCaretEnd(input) { const v = input.value; input.value = ""; input.value = v; }
function histPrev(input) {
  if (!history.length) return;
  if (histIdx === history.length) draft = input.value;
  if (histIdx > 0) histIdx--;
  input.value = history[histIdx] || ""; setCaretEnd(input); resetComp();
}
function histNext(input) {
  if (histIdx >= history.length) return;
  histIdx++;
  input.value = histIdx === history.length ? draft : history[histIdx];
  setCaretEnd(input); resetComp();
}

function peopleCands() {
  const h = (V && V.here) || {};
  const names = [...(h.present || []), ...(h.passersby || [])]
    .map((o) => o.name.split(" ")[0]);
  return [...new Set(names)].map((t) => ({ token: t, label: t }));
}
function placeCands() {
  return ((V && V.map && V.map.legend) || []).map((p) =>
    ({ token: p.name.replace(/^the /, "").split(" ")[0].toLowerCase(), label: p.name }));
}
const listCands = (a) => (a || []).map((x) => ({ token: x, label: x }));

function candidatesFor(toks) {
  const i = toks.length - 1;
  if (i === 0) return listCands(VOCAB.verbs);
  const verb = toks[0].toLowerCase();
  const m = (V && V.menus) || {};
  if (verb === "give") return i === 1 ? peopleCands() : listCands(VOCAB.keepsakes);
  if (verb === "ask") {
    const a = toks.indexOf("about");
    if (a === -1) return i === 1 ? peopleCands() : [{ token: "about", label: "about" }];
    return peopleCands().concat([{ token: "case", label: "the case" }]);
  }
  if (verb === "go") return placeCands();
  if (verb === "plant") return listCands(m.plant || VOCAB.crops);
  if (verb === "cook") return listCands(m.cook || VOCAB.dishes);
  if (verb === "craft") return listCands(m.craft || VOCAB.crafts);
  if (verb === "sell") return listCands(m.sell || []);
  if (verb === "coop") return listCands(VOCAB.animals);
  if (verb === "apply") return listCands(VOCAB.jobs);
  if (verb === "home") return listCands(["rent", "buy"]);
  if (PERSON_VERBS.has(verb)) return peopleCands();
  return [];
}
function commonPrefix(arr) {
  if (!arr.length) return "";
  let p = arr[0];
  for (const s of arr) { let i = 0; while (i < p.length && i < s.length && p[i] === s[i]) i++; p = p.slice(0, i); }
  return p;
}
function tabComplete(input) {
  const text = input.value;
  if (comp && comp.full === text) {            // repeated Tab → cycle matches
    comp.idx = (comp.idx + 1) % comp.matches.length;
    input.value = comp.base + comp.matches[comp.idx].token;
    comp.full = input.value; setCaretEnd(input); showComp(); return;
  }
  const toks = text.split(" ");
  const last = toks[toks.length - 1];
  const base = text.slice(0, text.length - last.length);
  const cands = candidatesFor(toks)
    .filter((c) => c.token.toLowerCase().startsWith(last.toLowerCase()));
  resetComp();
  if (!cands.length) return;
  if (cands.length === 1) { input.value = base + cands[0].token + " "; setCaretEnd(input); return; }
  const cp = commonPrefix(cands.map((c) => c.token.toLowerCase()));
  if (cp.length > last.length) {
    const m0 = cands.find((c) => c.token.toLowerCase().startsWith(cp));
    input.value = base + m0.token.slice(0, cp.length);
    comp = { base, matches: cands, idx: -1, full: input.value };
  } else {
    input.value = base + cands[0].token;
    comp = { base, matches: cands, idx: 0, full: input.value };
  }
  setCaretEnd(input); showComp();
}
function showComp() {
  const el = $("comphint");
  if (!comp) { el.classList.add("hidden"); return; }
  el.innerHTML = comp.matches.map((mm, ix) =>
    `<span class="m${ix === comp.idx ? " on" : ""}">${esc(mm.label)}</span>`).join("");
  el.classList.remove("hidden");
}
function resetComp() { comp = null; $("comphint").classList.add("hidden"); }

/* ------------------------------------------------------------- game over */
function gameOver(over) {
  flushSave();
  const titles = {
    slain: "A LIFE CUT SHORT", jailed: "THE LOCK-UP", time: "THE DAYS ARE SPENT",
  };
  $("over-title").textContent = titles[over.kind] || "AN ENDING";
  $("over-text").textContent = over.text
    + (over.wrongful ? "  You are innocent of what they say. It does not matter tonight." : "");
  $("over").classList.remove("hidden");
}

/* --------------------------------------------------------------- helpers */
function esc(s) {
  return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

document.addEventListener("DOMContentLoaded", () => {
  const cmdEl = $("cmd");
  cmdEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const c = e.target.value.trim(); e.target.value = "";
      resetComp(); closePop();
      if (c) { pushHistory(c); send(c); }
    } else if (e.key === "Tab") {
      e.preventDefault(); tabComplete(e.target);
    } else if (e.key === "ArrowUp") {
      e.preventDefault(); histPrev(e.target);
    } else if (e.key === "ArrowDown") {
      e.preventDefault(); histNext(e.target);
    }
  });
  cmdEl.addEventListener("input", resetComp);   // typing invalidates a completion cycle
  // click outside an open popover (and not on the thing that opened it) closes it
  document.addEventListener("click", (e) => {
    if (popEl && !e.target.closest(".popmenu")
        && !e.target.closest(".who") && !e.target.closest(".place-act")
        && !e.target.closest(".leg")) closePop();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closePop(); });
  $("b-save").onclick = saveNamed;
  $("b-load").onclick = openSaves;
  $("saves-close").onclick = () => $("saves").classList.add("hidden");
  boot();
});
