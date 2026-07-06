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
    const buf = await (await fetch("game.zip")).arrayBuffer();
    pyodide.unpackArchive(buf, "zip");
    pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
    setBoot("reading the rolls…", 78);
    api = pyodide.pyimport("clients.web_state");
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
  QUICK.forEach((v) => {
    const b = document.createElement("button");
    b.className = "qv"; b.textContent = v;
    b.onclick = () => { send(v); $("cmd").focus(); };
    q.appendChild(b);
  });
}

/* ----------------------------------------------------------- rendering */
function render(v) {
  if (!v || !v.clock) return;
  renderHeader(v);
  renderMap(v.map);
  renderHere(v.here);
  renderStatus(v.player);
  renderHold(v.holdings);
  v.notices.forEach((n) => { addLine(n, "note"); readSigns.push(n); });
  if (readSigns.length > 24) readSigns.splice(0, readSigns.length - 24);
  renderSigns(v);
  if (v.over) gameOver(v.over);
}
const readSigns = [];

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
    s.title = "go " + L.name;
    s.onclick = () => send("go " + L.name.replace(/^the /, ""));
    leg.appendChild(s);
  });
}
function kindCode(k) {
  return { home: "h", social: "s", civic: "c", work: "w", outdoor: "o" }[k] || "p";
}

function renderHere(h) {
  const el = $("here");
  let html = `<div class="sub">at ${esc(h.place)}</div>`;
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
  el.querySelectorAll(".who").forEach((w) => {
    w.onclick = () => personMenu(w.dataset.n, w);
  });
}

const PERSON_VERBS = ["talk", "chat", "ask * about case", "treat", "follow",
                      "give * a posy", "warn", "report", "accuse"];
function personMenu(name, anchor) {
  // build a tiny inline verb row under the clicked person
  document.querySelectorAll(".pmenu").forEach((m) => m.remove());
  const box = document.createElement("div");
  box.className = "pmenu quick";
  PERSON_VERBS.forEach((tmpl) => {
    const b = document.createElement("button");
    b.className = "qv";
    const label = tmpl.replace(" *", "").replace(" about case", "…");
    b.textContent = label;
    b.onclick = (e) => {
      e.stopPropagation();
      const cmd = tmpl.includes("*")
        ? tmpl.replace("*", name)
        : `${tmpl.split(" ")[0]} ${name}`;
      box.remove();
      send(cmd.includes(name) ? cmd : `${tmpl} ${name}`);
    };
    box.appendChild(b);
  });
  anchor.after(box);
}

function renderStatus(p) {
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
  html += stat("home", `${p.dwelling}${p.comfort ? " · comfort " + p.comfort : ""}`
    + `${p.decor ? " · charm " + p.decor : ""}`);
  if (p.place_tags.length)
    html += `<div class="sub">this place</div><div>${p.place_privacy} — `
      + p.place_tags.map((t) => `<span class="chip">${esc(t)}</span>`).join("") + `</div>`;
  $("status").innerHTML = html;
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

/* ------------------------------------------------------------- game over */
function gameOver(over) {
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
  $("cmd").addEventListener("keydown", (e) => {
    if (e.key === "Enter") { const c = e.target.value; e.target.value = ""; send(c); }
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".who") && !e.target.closest(".pmenu"))
      document.querySelectorAll(".pmenu").forEach((m) => m.remove());
  });
  boot();
});
