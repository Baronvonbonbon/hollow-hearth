/* Hollow Hearth — isometric browser client.
   Boots Pyodide, unpacks the real Python engine, and drives it through the same
   execute() the terminal REPL uses. All game state lives in Python. This file
   sends commands (from clicks on the 3-D town, menus and the action bar) and
   paints the HUD from the JSON view it gets back; town3d.js draws the valley.

   The menu builders (personSections / lifeSections / placeSections), popover
   and tab-completion code are shared verbatim with classic/app.js. */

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
    setBoot("raising the valley…", 4);
    Town3D.init($("world"), {
      place: onPlaceClick, person: onPersonClick, self: onSelfClick, hover: onHover,
    });
    let artPct = 0, pyPct = 0;
    const bump = () => setBoot(artPct < 1 ? "raising the valley…" : "summoning the interpreter…",
      Math.round(8 + 45 * artPct + 40 * pyPct));
    const art = Town3D.load((f) => { artPct = f; bump(); });
    const py = (async () => {
      const pyodide = await loadPyodide({ indexURL: PYODIDE_URL });
      window._py = pyodide; pyPct = 0.6; bump();
      const buf = await (await fetch("game.zip")).arrayBuffer();
      pyodide.unpackArchive(buf, "zip");
      pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
      api = pyodide.pyimport("clients.web_state");
      pyPct = 1; bump();
    })();
    await Promise.all([art, py]);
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
let JOBS = [];
function showStart() {
  const jobs = JSON.parse(api.api_jobs());
  JOBS = jobs;
  const list = $("job-list");
  const mk = (name, blurb, hrs) => {
    const b = document.createElement("button");
    b.className = "job";
    b.innerHTML = `${esc(name)}<small>${esc(hrs)} · ${esc(blurb)}</small>`;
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

  const auto = lsGet(AUTO);
  const cont = $("continue");
  if (auto) {
    let m = null; try { m = JSON.parse(auto).meta; } catch (e) { /* ignore */ }
    cont.textContent = m ? `↺ continue — ${m.name}, ${m.stamp}` : "↺ continue last game";
    cont.classList.remove("hidden");
    cont.onclick = () => loadKey(AUTO);
  }
}

function enterGame() {
  ["saves", "start", "boot", "over"].forEach((id) => $(id).classList.add("hidden"));
  $("hud").classList.remove("hidden");
  buildActions();
}

function begin() {
  const seed = parseInt($("f-seed").value || "2", 10);
  const days = parseInt($("f-days").value || "45", 10);
  const res = JSON.parse(api.api_new_game(seed, days, job));
  enterGame();
  echoSystem(`You are ${res.view.player.name}, newly lodged at the Tavern. `
    + `Something here is wrong. Click a building to walk there, a face to speak to them; `
    + `Q/E turn the view, WASD or right-drag pans, the wheel zooms. (\` opens the command line.)`);
  render(res.view);
}

/* ------------------------------------------------------------- commands */
// verbs whose answer is a page to read, not a line of narration
const BOOK_VERBS = new Set(["casebook", "board", "aspirations", "memoir", "bonds", "skills",
  "legacy", "family", "catalogue", "folklore", "hobbies", "projects", "letters", "companion",
  "rooms", "status", "larder", "treasures", "routine", "map", "help", "notes", "mail",
  "jobs", "journal", "almanac", "travel"]);
// verbs spoken to someone — the answer shows in the dialogue window
const TALK_VERBS = new Set(["talk", "chat", "ask", "treat", "court", "propose", "console",
  "tend", "praise", "apologize", "whereabouts", "invite", "give", "warn", "lend", "deliver",
  "defend", "reconcile", "match"]);

function send(cmd) {
  cmd = (cmd || "").trim();
  if (!cmd) return;
  closePop();
  echo(cmd);
  const res = JSON.parse(api.api_do(cmd));
  const verb = cmd.split(/\s+/)[0].toLowerCase();
  const arg = cmd.split(/\s+/).slice(1).join(" ");
  let out = res.out || "";
  if (cmd === "help") out = JSON.parse(api.api_help()).trim();
  const lines = out.split("\n").length;
  if (out && (BOOK_VERBS.has(verb) && (lines > 2 || verb === "help")) && !(verb === "travel" && arg)) {
    addLine(firstLine(out) + "  (see the open page)", "");
    openReading(cmd, out);
  } else if (out && TALK_VERBS.has(verb)) {
    echoOut(out);
    const who = (arg.split(/\s+(?:about|and|a|an)\s+/)[0] || arg).replace(/^to\s+/, "");
    showDialogue(who, out);
  } else if (out) {
    echoOut(out);
  }
  render(res.view);
}
function firstLine(t) { const l = t.trim().split("\n")[0]; return l.length > 90 ? l.slice(0, 88) + "…" : l; }

function echo(t) { addLine(t, "echo"); }
function echoSystem(t) { addLine(t, "sys"); }
function echoOut(t) { addLine(t, ""); }
function addLine(text, cls) {
  const d = document.createElement("div");
  d.className = "line " + cls;
  d.textContent = text;
  const out = $("out");
  out.appendChild(d);
  while (out.children.length > 400) out.removeChild(out.firstChild);
  out.scrollTop = out.scrollHeight;
}

/* -------------------------------------------------- dialogue window ---- */
function showDialogue(who, text) {
  const nm = (who || "").trim();
  $("dlg-who").textContent = nm ? nm.charAt(0).toUpperCase() + nm.slice(1) : "";
  $("dlg-text").textContent = text;
  $("dialogue").classList.remove("hidden");
}
function hideDialogue() { $("dialogue").classList.add("hidden"); }

/* -------------------------------------------------------- action bar --- */
const ACTIONS = [
  { k: "look", i: "👁", label: "look", cmd: "look" },
  { k: "wait", i: "⌛", label: "wait…", pop: () => placeSections()[0].items.find((x) => x.sub).sub() },
  { k: "sleep", i: "☾", label: "sleep", cmd: "sleep 7" },
  { k: "eat", i: "🍞", label: "eat", cmd: "eat" },
  { k: "work", i: "⚒", label: "work", cmd: "work" },
  { k: "here", i: "⌂", label: "here…", pop: () => placeSections() },
  { k: "case", i: "✎", label: "casebook", cmd: "casebook" },
  { k: "board", i: "⚖", label: "board", cmd: "board" },
  { k: "life", i: "❦", label: "your life", win: "life" },
  { k: "char", i: "☺", label: "character", win: "char" },
  { k: "hold", i: "⚱", label: "holdings", win: "hold" },
  { k: "chron", i: "☰", label: "chronicle", win: "chron" },
];
function buildActions() {
  const box = $("actions");
  if (box.dataset.built) return;
  box.dataset.built = "1";
  ACTIONS.forEach((a) => {
    const b = document.createElement("button");
    b.className = "act"; b.title = a.label;
    b.innerHTML = `<b>${a.i}</b>${esc(a.label)}`;
    b.onclick = (e) => {
      if (a.cmd) send(a.cmd);
      else if (a.pop) popover(b, a.pop());
      else if (a.win) openWin(a.win);
      e.stopPropagation();
    };
    box.appendChild(b);
  });
}

/* ------------------------------------------------------ the 3-D clicks --- */
function pointAnchor(e) {
  const x = e.clientX, y = e.clientY;
  return { getBoundingClientRect: () => ({ left: x, right: x, top: y, bottom: y }) };
}
function onPlaceClick(name, e) {
  if (!V) return;
  if (name === V.player.location) { popover(pointAnchor(e), placeSections()); return; }
  send("go " + name);
}
function onPersonClick(name, e, meta) {
  if (!V) return;
  const h = V.here || {};
  const near = [...(h.present || []), ...(h.passersby || [])].some((o) => o.name === name);
  let secs = personSections(name);
  if (!near) {
    // out of earshot: offer to walk over first (the engine needs you beside them)
    const go = meta && meta.at ? [{ label: `walk to ${meta.at}`, hint: "to reach them", cmd: `go ${meta.at}` }] : [];
    secs = [{ title: `${name} — out of earshot`, items: go.concat([
      { label: "their routine", hint: "habits", cmd: `routine ${name}` }]) }];
  }
  popover(pointAnchor(e), secs);
}
function onSelfClick(e) {
  if (!V) return;
  popover(pointAnchor(e), [{ title: "you", items: [
    { label: "your condition", cmd: "status" },
    { label: "what you carry", cmd: "larder" },
    { label: "eat something", cmd: "eat" },
    { label: "sleep the night", cmd: "sleep 7" },
    { label: "go home", cmd: "go home" },
  ]}].concat(placeSections()));
}
function onHover(meta, e) {
  const tip = $("tip");
  if (!meta || meta.kind === "ground" || popEl) { tip.classList.add("hidden"); return; }
  let html = "";
  if (meta.kind === "place") {
    const here = V && meta.name === V.player.location;
    html = `${esc(meta.name)}<br><small>${here ? "you are here — click to act" : "click to walk here"}</small>`;
  } else if (meta.kind === "person") {
    html = `${esc(meta.full || meta.name)}<br><small>${esc(meta.role || "")}</small>`;
  } else if (meta.kind === "me") {
    html = `you<br><small>click for your own doings</small>`;
  }
  tip.innerHTML = html;
  tip.style.left = (e.clientX + 14) + "px";
  tip.style.top = (e.clientY + 12) + "px";
  tip.classList.remove("hidden");
}

/* ---------------------------------------------------- letting time pass */
// The play button runs the engine ten minutes at a time, so the town moves
// under your eyes. It holds while a menu, page or dialogue is open, and stops
// outright for anything that matters: a notice, flagging strength, the end.
const PLAY = { on: false, speed: 1, timer: null };
const STEP_MS = { 1: 900, 2: 450, 4: 200 };
function playing() { return PLAY.on; }
function setPlay(on) {
  PLAY.on = !!on && !!V && !V.over;
  $("t-play").textContent = PLAY.on ? "❚❚" : "▶";
  $("t-play").classList.toggle("on", PLAY.on);
  $("t-play").title = PLAY.on ? "stop time (P)" : "let time pass (P)";
  $("hdr").classList.toggle("playing", PLAY.on);
  clearTimeout(PLAY.timer);
  if (!PLAY.on) flushSave();       // stopping time is a quiet moment: save then
  if (PLAY.on) PLAY.timer = setTimeout(playStep, STEP_MS[PLAY.speed]);
}
function cycleSpeed() {
  PLAY.speed = PLAY.speed === 1 ? 2 : PLAY.speed === 2 ? 4 : 1;
  $("t-speed").textContent = PLAY.speed + "×";
}
function timeHeld() {
  const open = (id) => !$(id).classList.contains("hidden");
  return !!popEl || document.hidden || ["dialogue", "win", "namebox", "saves", "over"].some(open);
}
function playStep() {
  if (!PLAY.on) return;
  if (!timeHeld() && api && V) {
    const before = Object.assign({ hour: V.clock.hour }, V.player.needs);
    const res = JSON.parse(api.api_tick(1));
    const v = res.view;
    render(v, STEP_MS[PLAY.speed] / 1000);
    const n = v.player.needs;
    const flagging = ["energy", "hunger"].find((k) => n[k] < 0.15 && before[k] >= 0.15);
    if (v.over) { setPlay(false); return; }
    // town gossip and aspiration hints scroll past; what touches YOU stops the clock
    if (v.notices.some((t) => !/^(word about town|✦)/.test(t))) { setPlay(false); toast("time stops — see the log"); return; }
    const j = JOBS.find((x) => x.name === v.player.job);
    if (j && v.clock.hour === j.start && before.hour !== j.start && v.player.location !== j.place) {
      setPlay(false); toast(`your shift begins at ${j.place}`); return;
    }
    if (flagging) { setPlay(false); toast(flagging === "energy" ? "you're dead on your feet" : "you're faint with hunger"); return; }
  }
  PLAY.timer = setTimeout(playStep, STEP_MS[PLAY.speed]);
}

/* ----------------------------------------------------------- rendering */
let V = null;              // the latest view, for the menus to read
const readSigns = [];
function render(v, step) {
  if (!v || !v.clock) return;
  V = v;
  renderHeader(v);
  renderHere(v.here);
  renderMe(v.player);
  v.notices.forEach((n) => { addLine(n, "note"); readSigns.push(n); });
  if (readSigns.length > 24) readSigns.splice(0, readSigns.length - 24);
  try { Town3D.update(v, { step: step || 0 }); } catch (e) { console.error(e); }
  if (!$("win").classList.contains("hidden") && WIN.tab !== "read") paintWin();
  noteChange(v, !!step);
  if (v.over) gameOver(v.over);
}

function renderHeader(v) {
  $("h-clock").textContent = v.clock.stamp;
  $("h-season").textContent = v.clock.festival_on
    ? `✦ ${v.clock.festival} today` : v.clock.market_on ? `${v.clock.season} · market day` : v.clock.festival
    ? `${v.clock.season} · ${v.clock.festival}` : v.clock.season;
  $("h-season").classList.toggle("feast", !!v.clock.festival_on);
  $("h-weather").textContent = !v.clock.storm ? ""
    : v.clock.season === "winter" ? "❄ snowstorm" : "⛆ storm";
  $("h-where").textContent = v.player.location;
  const s = v.player.standing;
  const st = $("h-standing");
  st.textContent = `standing ${s}`;
  st.classList.toggle("warn", s < 30);
}

function needBar(p, k) {
  const v = p.needs[k], pct = Math.round(v * 100);
  const cls = v < 0.25 ? "low" : v < 0.5 ? "mid" : "";
  return `<div class="need"><span class="lbl">${k}</span>`
    + `<span class="bar ${cls}"><i style="width:${pct}%"></i></span>`
    + `<span class="v">${pct}%</span></div>`;
}
function renderMe(p) {
  const rankName = ["", "", "seasoned ", "master "][p.job_rank] || "";
  $("me-name").textContent = p.name;
  $("me-sub").textContent = p.job ? `${rankName}${p.job}` : "no trade";
  $("me-needs").innerHTML = ["energy", "hunger", "social", "fun"].map((k) => needBar(p, k)).join("");
  $("me-purse").textContent = `£${p.wealth} · ${p.dwelling}`;
}

function renderHere(h) {
  const el = $("here");
  $("here-title").textContent = "at " + h.place;
  let html = `<div class="sub place-act" title="what you can do here">▸ act here</div>`;
  if (h.present.length) {
    h.present.forEach((o) => {
      html += `<div class="who" data-n="${esc(o.name)}">${esc(o.name)} `
        + `<span class="r">${esc(o.role)}</span><br><span class="a">${esc(o.action)}</span></div>`;
    });
  } else html += `<div class="none">no one about</div>`;
  if (h.passersby.length) {
    html += `<div class="sub">on the lanes</div>`;
    h.passersby.forEach((o) => {
      html += `<div class="who pass" data-n="${esc(o.name)}">~ ${esc(o.name)} `
        + `<span class="r">${esc(o.role)}</span><br><span class="a">bound for ${esc(o.to)}</span></div>`;
    });
  }
  el.innerHTML = html;
  el.querySelector(".place-act").onclick = (e) => popover(e.currentTarget, placeSections());
  el.querySelectorAll(".who").forEach((w) => {
    w.onclick = () => popover(w, personSections(w.dataset.n));
  });
}

/* ------------------------------------------------------ book windows --- */
const WIN = { tab: "char", read: null };
const TABS = [["char", "Character"], ["life", "Your life"], ["hold", "Holdings"],
  ["chron", "Chronicle"], ["read", "Reading"]];
function openWin(tab) { WIN.tab = tab; $("win").classList.remove("hidden"); paintWin(); }
function closeWin() { $("win").classList.add("hidden"); }
function openReading(cmd, text) { WIN.read = { cmd, text }; openWin("read"); }
function paintWin() {
  const tabs = $("win-tabs"); tabs.innerHTML = "";
  TABS.forEach(([k, label]) => {
    if (k === "read" && !WIN.read) return;
    const b = document.createElement("button");
    b.textContent = k === "read" && WIN.read ? WIN.read.cmd : label;
    b.className = WIN.tab === k ? "on" : "";
    b.onclick = () => { WIN.tab = k; paintWin(); };
    tabs.appendChild(b);
  });
  const body = $("win-body");
  if (!V) return;
  if (WIN.tab === "char") body.innerHTML = charHTML(V.player, V.life);
  else if (WIN.tab === "life") { body.innerHTML = ""; body.appendChild(menuBook(lifeSections())); }
  else if (WIN.tab === "hold") body.innerHTML = holdHTML(V.holdings);
  else if (WIN.tab === "chron") body.innerHTML = chronHTML(V);
  else if (WIN.tab === "read" && WIN.read) {
    body.innerHTML = `<pre></pre>`;
    body.firstChild.textContent = WIN.read.text;
  }
  body.scrollTop = 0;
}
// the life menus as a page of buttons; submenus open as popovers
function menuBook(sections) {
  const wrap = document.createElement("div");
  sections.forEach((sec) => {
    if (sec.title) { const t = document.createElement("div"); t.className = "sub"; t.textContent = sec.title; wrap.appendChild(t); }
    const grid = document.createElement("div"); grid.className = "book-menu";
    (sec.items || []).forEach((it) => {
      const b = document.createElement("button");
      b.innerHTML = `${esc(it.label)}${it.hint ? `<small>${esc(it.hint)}</small>` : ""}`;
      b.onclick = (e) => { e.stopPropagation(); if (it.sub) popover(b, it.sub()); else send(it.cmd); };
      grid.appendChild(b);
    });
    wrap.appendChild(grid);
  });
  return wrap;
}
function charHTML(p, life) {
  const rankName = ["", "", "seasoned ", "master "][p.job_rank] || "";
  let html = `<div class="sub">${esc(p.name)}</div>`;
  html += ["energy", "hunger", "social", "fun"].map((k) => needBar(p, k)).join("");
  html += `<div class="sub">purse &amp; place</div>`;
  html += stat("coin", "£" + p.wealth);
  html += stat("trade", p.job ? `${rankName}${p.job}` : "none");
  html += stat("standing", p.standing);
  html += stat("home", `${p.dwelling}${p.home_tier ? " · " + p.home_tier : ""}`
    + `${p.comfort ? " · comfort " + p.comfort : ""}`);
  if (life) html += lifeHTML(life);
  if (p.place_tags.length)
    html += `<div class="sub">this place</div><div>${esc(p.place_privacy)} — `
      + p.place_tags.map((t) => `<span class="chip">${esc(t)}</span>`).join("") + `</div>`;
  return html;
}
function lifeHTML(l) {
  let h = `<div class="sub">your life</div>`;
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
      + `<span><span class="chip low">${esc(l.notoriety.band)} (${l.notoriety.level})</span></span></div>`;
  return h;
}
function stat(k, v) {
  return `<div class="stat"><span class="k">${k}</span><span>${esc(String(v))}</span></div>`;
}
function holdHTML(h) {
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
  return html;
}
function chronHTML(v) {
  let left = `<div class="sub">signs you've read</div>`;
  if (!readSigns.length) left += `<div class="none">nothing amiss… yet</div>`;
  else readSigns.slice().reverse().forEach((n) => left += `<div class="sig-note">${esc(n)}</div>`);
  let right = `<div class="sub">the chronicle</div>`;
  const evs = v.log.filter((e) => e.cat !== "summary").slice(-24).reverse();
  if (!evs.length) right += `<div class="none">quiet, so far</div>`;
  evs.forEach((e) => right += `<div class="ev ${esc(e.cat)}">${esc(e.text)}</div>`);
  return `<div class="cols"><div>${left}</div><div>${right}</div></div>`;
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


/* ------------------------------------------------------- save / load ---- */
const SP = "hh:save:", AUTO = "hh:autosave";
function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
function lsSet(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } }
// A save costs a few hundred ms in Pyodide late in a game, so it never runs
// on every step: a change marks the game dirty, and the save happens at a
// quiet moment — time stopped, ~1.5 s after the last command, the tab hidden
// or closed — or, while time plays, once each in-game day.
let saveDirty = false, saveTimer = null, savedDay = -1;
function noteChange(v, playing) {
  saveDirty = true;
  if (savedDay < 0) savedDay = v.clock.day;
  if (playing) {
    if (v.clock.day !== savedDay) { savedDay = v.clock.day; flushSave(); }
    return;
  }
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flushSave, 1500);
}
function flushSave() {
  clearTimeout(saveTimer); saveTimer = null;
  if (!saveDirty) return;
  saveDirty = false;
  if (V) savedDay = V.clock.day;
  autosave();
}
document.addEventListener("visibilitychange", () => { if (document.hidden) flushSave(); });
window.addEventListener("pagehide", flushSave);
// a failed autosave must not go unnoticed: say so (once, until one succeeds)
let autosaveWarned = false;
function autosave() {
  if (!api || !V) return;
  if (lsSet(AUTO, api.api_save())) { autosaveWarned = false; return; }
  if (!autosaveWarned) {
    autosaveWarned = true;
    echoSystem("⚠ The autosave failed: this browser's storage for the game is full. "
      + "Delete old saves (load ▸ ×) or your progress won't survive a reload.");
    toast("autosave failed — storage full");
  }
}
function saveNamed() {
  if (!V) return;
  const box = $("namebox"), inp = $("name-input");
  inp.value = "Day " + V.clock.day;
  box.classList.remove("hidden"); inp.focus(); inp.select();
  const done = (ok) => {
    box.classList.add("hidden");
    $("name-ok").onclick = $("name-cancel").onclick = inp.onkeydown = null;
    if (!ok) return;
    const name = inp.value.trim(); if (!name) return;
    toast(lsSet(SP + name, api.api_save()) ? `saved “${name}”` : "couldn't save — storage full?");
  };
  $("name-ok").onclick = () => done(true);
  $("name-cancel").onclick = () => done(false);
  inp.onkeydown = (e) => { if (e.key === "Enter") done(true); if (e.key === "Escape") done(false); };
}
function listSaves() {
  const out = [];
  let n = 0; try { n = localStorage.length; } catch (e) { return out; }
  for (let i = 0; i < n; i++) {
    const k = localStorage.key(i);
    if (k !== AUTO && !k.startsWith(SP)) continue;
    let meta = null;
    try { meta = JSON.parse(lsGet(k)).meta; } catch (e) { /* skip */ }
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
    del.onclick = (e) => { e.stopPropagation(); try { localStorage.removeItem(s.key); } catch (x) { /* */ } openSaves(); };
    row.append(nm, when, del); list.appendChild(row);
  });
  $("saves").classList.remove("hidden");
}
function loadKey(k) {
  const blob = lsGet(k); if (!blob) return;
  let res;
  try { res = JSON.parse(api.api_load(blob)); }
  catch (e) { toast("this save could not be read"); return; }
  enterGame();
  setPlay(false);
  Town3D.reset && Town3D.reset();
  echoSystem(res.out); render(res.view);
}
let toastT;
function toast(msg) {
  const t = $("toast"); t.textContent = msg; t.classList.remove("hidden");
  clearTimeout(toastT); toastT = setTimeout(() => t.classList.add("hidden"), 1900);
}

/* ------------------------------------------------------------- game over */
function gameOver(over) {
  setPlay(false);
  const titles = {
    slain: "A Life Cut Short", jailed: "The Lock-up", time: "The Days Are Spent",
  };
  $("over-title").textContent = titles[over.kind] || "An Ending";
  $("over-text").textContent = over.text
    + (over.wrongful ? "  You are innocent of what they say. It does not matter tonight." : "");
  $("over").classList.remove("hidden");
}

/* --------------------------------------------------------------- helpers */
function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}
function toggleConsole(show) {
  const c = $("console");
  const on = show === undefined ? c.classList.contains("hidden") : show;
  c.classList.toggle("hidden", !on);
  if (on) $("cmd").focus(); else $("cmd").blur();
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
    } else if (e.key === "`" || e.key === "Escape") {
      e.preventDefault(); toggleConsole(false);
    }
    e.stopPropagation();
  });
  cmdEl.addEventListener("input", resetComp);
  // clicks outside an open popover close it (the 3-D canvas closes it on press)
  document.addEventListener("click", (e) => {
    if (popEl && !e.target.closest(".popmenu") && e.target.id !== "world"
        && !e.target.closest(".who") && !e.target.closest(".place-act")
        && !e.target.closest(".act") && !e.target.closest(".book-menu")) closePop();
  });
  $("world").addEventListener("pointerdown", () => { closePop(); $("tip").classList.add("hidden"); });
  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT") return;
    if (e.key === "Escape") { closePop(); hideDialogue(); closeWin(); }
    if (e.key === "`") { e.preventDefault(); toggleConsole(true); }
    if ((e.key === "p" || e.key === "P") && !$("hud").classList.contains("hidden")) setPlay(!PLAY.on);
  });
  $("b-save").onclick = saveNamed;
  $("t-play").onclick = () => setPlay(!PLAY.on);
  $("t-speed").onclick = cycleSpeed;
  $("b-load").onclick = openSaves;
  $("saves-close").onclick = () => $("saves").classList.add("hidden");
  $("dlg-close").onclick = hideDialogue;
  $("win-close").onclick = closeWin;
  $("me-card").onclick = () => openWin("char");
  document.querySelectorAll("#camctl button").forEach((b) => {
    b.onclick = () => ({
      rotl: () => Town3D.rotate(-1), rotr: () => Town3D.rotate(1),
      in: () => Town3D.zoomBy(1 / 1.25), out: () => Town3D.zoomBy(1.25),
      ctr: () => Town3D.recenter(),
    })[b.dataset.c]();
  });
  boot();
});
