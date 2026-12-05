// Full-pass playtest batch (2026-12-04): the browser half.
// Drives the isometric client (and /classic/) in headless Chrome with real
// clicks and keys, checks what a player would see, and records console errors,
// timings and screenshots per session.
//
// Needs puppeteer-core and a Chrome; serve web/ first:
//   (cd web && python3 -m http.server 8765)
//   node fullpass_ui.mjs [outdir] [session-ids...]
// Software rendering runs at ~1 fps, so walks and tweens need generous waits.
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';

const BASE = process.env.BASE || 'http://localhost:8765/';
const OUT = process.argv[2] || 'fullpass/ui';
const ONLY = process.argv.slice(3);
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function session(id, title, opts, body) {
  if (ONLY.length && !ONLY.includes(id)) return null;
  const t0 = Date.now();
  const log = [], checks = [], errors = [], shots = [];
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new',
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
  const page = await browser.newPage();
  await page.setViewport({ width: opts.w || 1400, height: opts.h || 860, isMobile: !!opts.mobile, hasTouch: !!opts.mobile });
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) errors.push(`${m.type()}: ${m.text()}`.slice(0, 400)); });
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message.slice(0, 400)));
  const ctx = {
    page,
    note: (s) => { log.push(s); },
    check: (name, ok, detail) => { checks.push({ name, ok: !!ok, detail: detail === undefined ? '' : String(detail).slice(0, 300) }); log.push(`${ok ? 'PASS' : 'FAIL'} ${name}${detail !== undefined ? ' — ' + String(detail).slice(0, 200) : ''}`); },
    shot: async (name) => { const f = `${id}-${name}.jpg`; await page.screenshot({ path: path.join(OUT, f), type: 'jpeg', quality: 62 }); shots.push(f); },
    send: async (cmd) => { await page.evaluate((c) => send(c), cmd); log.push('> ' + cmd); },
    lastLines: (n) => page.evaluate((n) => [...document.querySelectorAll('#out .line')].slice(-n).map((d) => d.textContent), n),
    view: () => page.evaluate(() => (typeof V !== 'undefined' && V) ? { clock: V.clock, player: V.player, over: V.over, here: V.here } : null),
    dbg: () => page.evaluate(() => Town3D.debug()),
    // offsetParent is null for position:fixed overlays, so ask the computed style and the box
    visible: (sel) => page.evaluate((s) => { const e = document.querySelector(s); if (!e || e.classList.contains('hidden')) return false; const cs = getComputedStyle(e), r = e.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; }, sel),
    clickAt: async (x, y) => { await page.mouse.move(x, y); await page.mouse.down(); await sleep(60); await page.mouse.up(); },
    py: (code) => page.evaluate((c) => { window._py.runPython(c); return true; }, code),
    wait: sleep,
  };
  ctx.boot = async (o = {}) => {
    const tb = Date.now();
    await page.goto(BASE + (o.path || ''), { waitUntil: 'domcontentloaded' });
    if (o.path) return;
    await page.waitForFunction(() => !document.getElementById('start').classList.contains('hidden')
      || /would not wake/.test(document.getElementById('boot-msg').textContent), { timeout: 180000 });
    const msg = await page.$eval('#boot-msg', (e) => e.textContent);
    ctx.check('boots to the start screen', !/would not wake/.test(msg), `${((Date.now() - tb) / 1000).toFixed(1)}s, "${msg}"`);
    if (o.seed !== undefined) await page.$eval('#f-seed', (e, v) => { e.value = v; }, String(o.seed));
    if (o.days !== undefined) await page.$eval('#f-days', (e, v) => { e.value = v; }, String(o.days));
    if (o.job) {
      const ok = await page.evaluate((j) => { const b = [...document.querySelectorAll('#job-list .job')].find((x) => x.textContent.startsWith(j)); if (b) b.click(); return !!b; }, o.job);
      ctx.check(`job "${o.job}" offered`, ok);
    }
    if (o.noBegin) return;
    await page.click('#begin');
    await sleep(o.settle || 4000);
    ctx.check('HUD shows after Begin', await ctx.visible('#hud'));
  };
  let crashed = null;
  try { await body(ctx); } catch (e) { crashed = String(e && e.stack || e).slice(0, 800); log.push('!!! SESSION CRASHED: ' + crashed); }
  try { await ctx.shot('final'); } catch (e) { /* page gone */ }
  await browser.close();
  const res = { id, title, secs: Math.round((Date.now() - t0) / 1000), crashed, checks, errors: [...new Set(errors)], shots, log };
  const failed = checks.filter((c) => !c.ok).length;
  console.log(`${id} ${title}: ${checks.length - failed}/${checks.length} pass, ${res.errors.length} console errors${crashed ? ', CRASHED' : ''} (${res.secs}s)`);
  return res;
}

const S = [];

// ---- U01: start screen, every trade offered, a game begins
S.push(['u01', 'start screen and a first look', {}, async (c) => {
  await c.boot({ noBegin: true });
  const jobs = await c.page.$$eval('#job-list .job', (b) => b.map((x) => x.firstChild.textContent));
  c.check('start screen lists "no trade" + six trades', jobs.length === 7, jobs.join(', '));
  c.check('days defaults to 45', (await c.page.$eval('#f-days', (e) => e.value)) === '45');
  await c.shot('start');
  await c.page.click('#begin'); await c.wait(5000);
  const v = await c.view();
  c.check('game begins on day 1', v && v.clock.day === 1, v && v.clock.stamp);
  const d = await c.dbg();
  c.check('the valley is built (places, lamps)', d.places > 20 && d.lamps > 5, `${d.places} places, ${d.lamps} lamps`);
  c.check('intro line explains the controls', (await c.lastLines(3)).join(' ').includes('Click a building'));
  await c.shot('first-look');
}]);

// ---- U02: click a building to walk there; click it again for its menu
S.push(['u02', 'point-and-click travel and the place menu', {}, async (c) => {
  await c.boot({ seed: 7 });
  // a new game opens inside the Tavern, zoomed close: pull back so the square is in view
  await c.page.evaluate(() => { Town3D.zoomBy(2.4); }); await c.wait(3000);
  const xy = await c.page.evaluate(() => Town3D.screenOf('the Market Square'));
  c.check('Market Square projects inside the view', xy && xy[0] > 20 && xy[1] > 60 && xy[0] < 1380 && xy[1] < 660, xy);
  await c.clickAt(xy[0], xy[1]); await c.wait(9000);
  let v = await c.view();
  c.check('clicking the square walks you there', v.player.location === 'the Market Square', v.player.location);
  const xy2 = await c.page.evaluate(() => Town3D.screenOf('the Market Square'));
  await c.clickAt(xy2[0], xy2[1]); await c.wait(2500);
  const menu = await c.page.$$eval('.popmenu button, .popmenu .pm-title', (b) => b.map((x) => x.textContent.trim()).slice(0, 30));
  c.check('clicking where you stand opens the place menu', menu.length > 3, menu.slice(0, 12).join(' | '));
  await c.shot('place-menu');
  // pick "look" or the first plain item
  const picked = await c.page.evaluate(() => { const b = [...document.querySelectorAll('.popmenu button')].find((x) => /look|wait/i.test(x.textContent)); if (b) { b.click(); return b.textContent; } return null; });
  await c.wait(2000);
  c.check('a place-menu item runs a command', !!picked, picked);
  c.check('menu closes after choosing', !(await c.visible('.popmenu')));
  // the classic "go home" via the self menu
  await c.send('go tavern'); await c.wait(8000);
  v = await c.view();
  c.check('typed go reaches the Tavern', v.player.location === 'the Tavern', v.player.location);
}]);

// ---- U03: people — the Here panel, person menu, dialogue window
S.push(['u03', 'people: here panel, person menu, dialogue', {}, async (c) => {
  await c.boot({ seed: 11, job: 'barkeep' });
  await c.send('wait 10'); await c.wait(5000);       // morning: folk are about
  await c.send('go square'); await c.wait(9000);
  const who = await c.page.$$eval('#here .who', (w) => w.map((x) => x.textContent.trim()).slice(0, 8));
  c.check('the Here panel lists someone', who.length > 0, who.join(' | '));
  if (!who.length) return;
  await c.page.click('#here .who'); await c.wait(2500);
  const items = await c.page.$$eval('.popmenu button', (b) => b.map((x) => x.textContent.trim()));
  c.check('clicking a name opens the person menu', items.length > 3, items.slice(0, 14).join(' | '));
  await c.shot('person-menu');
  const talk = await c.page.evaluate(() => { const b = [...document.querySelectorAll('.popmenu button')].find((x) => /^talk|pass the time/i.test(x.textContent)); if (b) { b.click(); return b.textContent; } return null; });
  await c.wait(2500);
  c.check('talk is offered', !!talk, talk);
  c.check('the answer opens the dialogue window', await c.visible('#dialogue'));
  const txt = await c.page.$eval('#dlg-text', (e) => e.textContent);
  c.check('the dialogue has text', txt.length > 10, txt.slice(0, 160));
  await c.shot('dialogue');
  await c.page.keyboard.press('Escape'); await c.wait(800);
  c.check('Esc closes the dialogue', !(await c.visible('#dialogue')));
  // submenus: ask about …
  await c.page.click('#here .who'); await c.wait(1500);
  const sub = await c.page.evaluate(() => { const b = [...document.querySelectorAll('.popmenu button')].find((x) => /ask about|ask/i.test(x.textContent) && x.textContent.includes('›')); if (b) { b.click(); return b.textContent; } return null; });
  await c.wait(1200);
  const subItems = await c.page.$$eval('.popmenu button', (b) => b.map((x) => x.textContent.trim()));
  c.check('a submenu opens with a back button', !sub || subItems.some((t) => t.includes('back')), (sub || 'no submenu found') + ' → ' + subItems.slice(0, 6).join(' | '));
}]);

// ---- U04: the play button — time passes, holds and stops
S.push(['u04', 'play / pause, speeds, holds', {}, async (c) => {
  await c.boot({ seed: 13 });
  const t0 = (await c.view()).clock;
  await c.page.click('#t-play'); await c.wait(9000);
  let t1 = (await c.view()).clock;
  const mins = (x) => x.day * 1440 + x.hour * 60 + x.minute;
  c.check('▶ advances the clock', mins(t1) > mins(t0), `${t0.stamp} → ${t1.stamp}`);
  c.check('header shows playing state', await c.page.$eval('#hdr', (e) => e.classList.contains('playing')));
  await c.page.click('#t-speed'); await c.page.click('#t-speed');
  c.check('speed cycles to 4×', (await c.page.$eval('#t-speed', (e) => e.textContent)).includes('4'));
  // hold while a page is open
  await c.send('aspirations'); await c.wait(1500);
  const a = (await c.view()).clock; await c.wait(5000); const b = (await c.view()).clock;
  c.check('time holds while a book page is open', mins(a) === mins(b), `${a.stamp} / ${b.stamp}`);
  await c.page.keyboard.press('Escape'); await c.wait(4000);
  const d = (await c.view()).clock;
  c.check('time resumes after closing it', mins(d) > mins(b), d.stamp);
  await c.page.keyboard.press('p'); await c.wait(1500);
  const e1 = (await c.view()).clock; await c.wait(4000); const e2 = (await c.view()).clock;
  c.check('P pauses', mins(e1) === mins(e2), e2.stamp);
  // run hunger down so play stops itself
  await c.py('from clients import web_state as ws\nws.GAME["player"].needs["hunger"]=0.16');
  await c.page.keyboard.press('p'); await c.wait(12000);
  c.check('play stops itself when hunger runs low', !(await c.page.$eval('#hdr', (e) => e.classList.contains('playing'))), (await c.lastLines(2)).join(' / '));
  await c.shot('stopped');
}]);

// ---- U05: interiors — walk in, rotate, walk out
S.push(['u05', 'cut-away interiors', {}, async (c) => {
  await c.boot({ seed: 17 });
  let d = await c.dbg();
  c.check('starting at the Tavern opens its room', d.room === 'the Tavern', d.room);
  await c.shot('tavern');
  await c.page.keyboard.press('e'); await c.wait(3000);
  await c.shot('tavern-rotated');
  await c.send('go church'); await c.wait(10000);
  d = await c.dbg();
  c.check('walking to the Church swaps the room', d.room === 'the Church', d.room);
  await c.send('go square'); await c.wait(10000);
  d = await c.dbg();
  c.check('the open square closes the room', !d.room, d.room);
  const home = await c.page.evaluate(() => V.scene.places.find((p) => p.kind === 'home' && !/Tavern/.test(p.name)));
  await c.send('go ' + home.name.replace(/^the /, '')); await c.wait(10000);
  d = await c.dbg(); const v = await c.view();
  c.check("a stranger's cottage stays shut (yard only)", !d.room, `${v.player.location}: room ${d.room}`);
}]);

// ---- U06: the book window and its tabs
S.push(['u06', 'book window and tabs', {}, async (c) => {
  await c.boot({ seed: 19, job: 'post clerk' });
  await c.send('casebook'); await c.wait(1000);
  c.note('casebook with no case: ' + (await c.lastLines(1)).join(''));
  for (const cmd of ['aspirations', 'skills', 'bonds', 'help']) {
    await c.send(cmd); await c.wait(1200);
    const open = await c.visible('#win');
    const body = await c.page.$eval('#win-body', (e) => e.textContent.trim());
    c.check(`"${cmd}" opens the book page`, open && body.length > 20, body.slice(0, 100));
    await c.page.keyboard.press('Escape'); await c.wait(500);
  }
  await c.page.click('#me-card'); await c.wait(1200);
  const tabs = await c.page.$$eval('#win-tabs button', (b) => b.map((x) => x.textContent.trim()));
  c.check('portrait opens Character with tabs', tabs.length >= 4, tabs.join(' | '));
  for (let i = 0; i < tabs.length; i++) {
    await c.page.evaluate((i) => document.querySelectorAll('#win-tabs button')[i].click(), i); await c.wait(900);
    const body = await c.page.$eval('#win-body', (e) => e.textContent.trim());
    c.check(`tab "${tabs[i]}" has content`, body.length > 20, body.slice(0, 90));
    if (i === 1) await c.shot('tab');
  }
}]);

// ---- U07: saving and loading through the UI, autosave and continue
S.push(['u07', 'save, reload, continue, load', {}, async (c) => {
  await c.boot({ seed: 23, job: 'farmhand' });
  await c.send('go fields'); await c.wait(6000); await c.send('work'); await c.wait(2000);
  const before = await c.view();
  await c.page.click('#b-save'); await c.wait(600);
  await c.page.$eval('#name-input', (e) => { e.value = 'pass-test'; });
  await c.page.click('#name-ok'); await c.wait(1200);
  const toast = await c.page.$eval('#toast', (e) => e.textContent);
  c.check('named save reports success', /saved/.test(toast), toast);
  const sizes = await c.page.evaluate(() => Object.keys(localStorage).map((k) => [k, localStorage.getItem(k).length]));
  c.note('localStorage: ' + JSON.stringify(sizes));
  await c.page.reload({ waitUntil: 'domcontentloaded' });
  await c.page.waitForFunction(() => !document.getElementById('start').classList.contains('hidden'), { timeout: 180000 });
  c.check('Continue offered after reload', await c.visible('#continue'), await c.page.$eval('#continue', (e) => e.textContent));
  await c.page.click('#continue'); await c.wait(5000);
  const after = await c.view();
  c.check('continue restores the autosave', after && after.clock.stamp === before.clock.stamp && after.player.location === before.player.location, `${before.clock.stamp}@${before.player.location} vs ${after && after.clock.stamp}@${after && after.player.location}`);
  await c.send('wait 5'); await c.wait(3000);
  await c.page.click('#b-load'); await c.wait(800);
  const rows = await c.page.$$eval('#saves-list .save-row .nm', (r) => r.map((x) => x.textContent));
  c.check('load list shows autosave and the named save', rows.includes('pass-test') && rows.some((r) => /autosave/.test(r)), rows.join(' | '));
  await c.shot('saves');
  await c.page.evaluate(() => [...document.querySelectorAll('#saves-list .nm')].find((x) => x.textContent === 'pass-test').click());
  await c.wait(5000);
  const back = await c.view();
  c.check('loading the named save rewinds the clock', back.clock.stamp === before.clock.stamp, back.clock.stamp);
  const d = await c.dbg();
  c.check('the valley rebuilds after load', d.places > 20, d.places);
}]);

// ---- U08: the command line
S.push(['u08', 'command line, completion, history', {}, async (c) => {
  await c.boot({ seed: 29 });
  await c.page.keyboard.press('`'); await c.wait(500);
  c.check('` opens the command line', await c.visible('#console'));
  await c.page.type('#cmd', 'look'); await c.page.keyboard.press('Enter'); await c.wait(1500);
  c.check('typed look answers', (await c.lastLines(4)).join(' ').length > 20, (await c.lastLines(2)).join(' / '));
  await c.page.type('#cmd', 'asp'); await c.page.keyboard.press('Tab'); await c.wait(300);
  const comp = await c.page.$eval('#cmd', (e) => e.value);
  c.check('Tab completes a verb', /^aspir/.test(comp), comp);
  await c.page.$eval('#cmd', (e) => { e.value = ''; });
  await c.page.keyboard.press('ArrowUp'); await c.wait(200);
  c.check('↑ recalls history', (await c.page.$eval('#cmd', (e) => e.value)) === 'look');
  await c.page.$eval('#cmd', (e) => { e.value = ''; });
  await c.page.type('#cmd', 'frobnicate the moon'); await c.page.keyboard.press('Enter'); await c.wait(1000);
  c.check('an unknown verb answers politely', (await c.lastLines(1)).join('').includes('unknown command'), (await c.lastLines(1)).join(''));
  await c.page.keyboard.press('Escape'); await c.wait(300);
  c.check('Esc closes the command line', !(await c.visible('#console')));
}]);

// ---- U09: phone width
S.push(['u09', 'phone width (400×860, touch)', { w: 400, h: 860, mobile: true }, async (c) => {
  await c.boot({ seed: 31 });
  const over = await c.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  c.check('no horizontal scroll', over <= 1, `${over}px over`);
  const boxes = await c.page.evaluate(() => ['#hdr', '#me-card', '#here-card', '#bottom', '#actions', '#camctl'].map((s) => { const e = document.querySelector(s); if (!e) return [s, null]; const r = e.getBoundingClientRect(); return [s, Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)]; }));
  c.note('layout: ' + JSON.stringify(boxes));
  c.check('panels fit the screen width', boxes.every((b) => !b[1] && b[1] !== 0 || (b[1] >= -1 && b[2] <= 401)), JSON.stringify(boxes));
  await c.shot('phone');
  const btns = await c.page.$$eval('#actions button', (b) => b.map((x) => { const r = x.getBoundingClientRect(); return Math.min(r.width, r.height); }));
  c.check('action buttons are at least 36px', btns.length && Math.min(...btns) >= 36, `min ${Math.min(...btns).toFixed(0)}px of ${btns.length}`);
  await c.page.tap('#actions button'); await c.wait(1500);
  c.check('tapping an action does something', (await c.lastLines(2)).join('').length > 0, (await c.lastLines(1)).join(''));
  await c.shot('phone-after-tap');
}]);

// ---- U10: night, a storm, a festival, a market — the visual layers together
S.push(['u10', 'night, storm, festival, market (forced)', {}, async (c) => {
  await c.boot({ seed: 37 });
  await c.send('go square'); await c.wait(8000);
  await c.py('from clients import web_state as ws\ns=ws.GAME["sim"]\ns.days=0\ns.tick=(s.tick//144)*144+144*28+12*6\ns.festival_until=s.tick+30\ns._storm_until=s.tick+30');
  await c.send('wait 1'); await c.wait(9000);
  let d = await c.dbg();
  c.check('autumn festival dresses the square', d.fest && d.fest.season === 'autumn', JSON.stringify(d.fest));
  c.check('storm rains', d.weather === 'rain', d.weather);
  c.check('header announces the feast', /today/.test(await c.page.$eval('#h-season', (e) => e.textContent)));
  await c.shot('feast-in-rain');
  await c.py('from clients import web_state as ws\ns=ws.GAME["sim"]\ns.festival_until=-1\ns._storm_until=-1\nd=next(d for d in range(30,400) if s.is_market_day(d))\ns.tick=(d-1)*144+10*6');
  await c.send('wait 1'); await c.wait(6000);
  d = await c.dbg();
  c.check('the feast is cleared away after', !d.fest, JSON.stringify(d.fest));
  c.check('market day puts up stalls', d.market === true);
  await c.py('from clients import web_state as ws\ns=ws.GAME["sim"]\ns.tick=(s.tick//144)*144+23*6');
  await c.send('wait 1'); await c.wait(6000);
  d = await c.dbg();
  c.check('at night the lamps are lit', d.lampK > 0.9, d.lampK);
  c.check('stalls come down after five', d.market === false);
  await c.shot('night');
}]);

// ---- U11: the end of a short game, and starting again
S.push(['u11', 'a short game to its end', {}, async (c) => {
  await c.boot({ seed: 41, days: 5 });           // the web game floors a case-length game at 5
  for (let i = 0; i < 20; i++) {
    await c.send('sleep'); await c.wait(1500);
    if ((await c.view()).over) break;
    await c.send('wait 8'); await c.wait(1500);
    if ((await c.view()).over) break;
  }
  const v = await c.view();
  c.check('the game ends', !!v.over, v.over && v.over.text);
  c.check('the end comes after the days given (5)', v.clock.day > 5, `ended at ${v.clock.stamp}`);
  c.check('the ending card shows', await c.visible('#over'));
  await c.shot('over');
  const again = await c.page.evaluate(() => { const b = document.querySelector('#over button'); if (b) { b.click(); return b.textContent; } return null; });
  await c.page.waitForFunction(() => !document.getElementById('start').classList.contains('hidden'), { timeout: 180000 }).catch(() => {});
  c.check('"begin again" returns to the start screen', !!again && await c.visible('#start'), again);
}]);

// ---- U12: the classic text client still works
S.push(['u12', '/classic/ text client', {}, async (c) => {
  await c.boot({ path: 'classic/' });
  await c.page.waitForFunction(() => document.body.innerText.length > 50, { timeout: 180000 });
  await c.wait(20000);
  const text = await c.page.evaluate(() => document.body.innerText.slice(0, 400));
  c.note('classic start: ' + text.replace(/\s+/g, ' ').slice(0, 300));
  const begin = await c.page.evaluate(() => { const b = [...document.querySelectorAll('button')].find((x) => /begin|start|new/i.test(x.textContent) && x.offsetParent); if (b) { b.click(); return b.textContent; } return null; });
  await c.wait(5000);
  c.check('classic offers a way to begin', !!begin, begin);
  const input = await c.page.$('input[type=text], input:not([type]), textarea');
  c.check('classic has a command input', !!input);
  if (input) {
    await input.type('look'); await c.page.keyboard.press('Enter'); await c.wait(2000);
    const after = await c.page.evaluate(() => document.body.innerText);
    c.check('classic answers a command', /look/i.test(after) && after.length > 300, after.slice(-200).replace(/\s+/g, ' '));
  }
  await c.shot('classic');
}]);

// ---- U13: the morning start, and autosave only at quiet moments
const COUNT_SAVES = () => {
  window.__saves = [];
  const orig = Storage.prototype.setItem;
  Storage.prototype.setItem = function (k, v) {
    if (k === 'hh:autosave') window.__saves.push({ t: performance.now(), n: v.length });
    return orig.call(this, k, v);
  };
};
S.push(['u13', 'morning start and quiet-moment autosave', {}, async (c) => {
  await c.page.evaluateOnNewDocument(COUNT_SAVES);
  await c.boot({ seed: 5 });
  let v = await c.view();
  c.check('a new game opens at 07:00', /07:00$/.test(v.clock.stamp), v.clock.stamp);
  await c.wait(3000);
  const saves = () => c.page.evaluate(() => window.__saves.length);
  let n0 = await saves();
  c.check('the new game is autosaved once it settles', n0 >= 1, n0);
  for (const cmd of ['look', 'wait 1', 'look', 'wait 1']) { await c.send(cmd); await c.wait(250); }
  await c.wait(4000);
  let n1 = await saves();
  c.check('a burst of commands makes one autosave, not one each', n1 - n0 === 1, `${n1 - n0} saves for 4 commands`);
  const d0 = (await c.view()).clock.day;
  await c.page.evaluate(() => { setPlay(true); });
  await c.wait(30000);
  const during = (await saves()) - n1;
  v = await c.view();
  const sameDay = v.clock.day === d0;
  c.check('no autosave while time plays within a day', !sameDay || during === 0, `${during} saves, ${v.clock.stamp}`);
  await c.page.evaluate(() => { setPlay(false); });
  await c.wait(2000);
  const after = (await saves()) - n1 - during;
  c.check('stopping time saves', after === 1, after);
  // across midnight while playing: one save as the day turns
  await c.py('from clients import web_state as ws\ns=ws.GAME["sim"]\ns.tick=(s.tick//144)*144+143-3');
  await c.send('look'); await c.wait(2500);
  const n2 = await saves();
  await c.page.evaluate(() => { PLAY.speed = 4; setPlay(true); });
  await c.page.waitForFunction((d) => V && V.clock.day > d, { timeout: 90000 }, d0).catch(() => {});
  await c.wait(1500);
  const turned = (await saves()) - n2;
  await c.page.evaluate(() => { setPlay(false); });
  v = await c.view();
  c.check('the day turning while time plays saves once', turned === 1, `${turned} saves, now ${v.clock.stamp}`);
  // hiding the tab saves straight away
  await c.send('wait 1'); await c.wait(300);
  const n3 = await saves();
  await c.page.evaluate(() => { Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); });
  await c.wait(300);
  c.check('hiding the tab saves at once', (await saves()) - n3 === 1);
  const sizes = await c.page.evaluate(() => window.__saves.map((x) => x.n));
  c.note('autosave sizes: ' + sizes.join(', '));
  const reloadOk = await c.page.evaluate(() => { const b = localStorage.getItem('hh:autosave'); return !!b && JSON.parse(b).v === 3; });
  c.check('the autosave is a v3 (packed) save', reloadOk);
}]);

// ---- U14: the classic client waits for a quiet moment too
S.push(['u14', '/classic/ autosave after a burst', {}, async (c) => {
  await c.page.evaluateOnNewDocument(COUNT_SAVES);
  await c.boot({ path: 'classic/' });
  await c.page.waitForFunction(() => typeof api !== 'undefined' && api && !document.getElementById('start').classList.contains('hidden'), { timeout: 180000 }).catch(() => {});
  await c.page.evaluate(() => { const b = [...document.querySelectorAll('button')].find((x) => /begin/i.test(x.textContent) && x.offsetParent); if (b) b.click(); });
  await c.wait(5000);
  const st = await c.page.evaluate(() => V && V.clock && V.clock.stamp);
  c.check('classic opens at 07:00 too', /07:00$/.test(st || ''), st);
  const n0 = await c.page.evaluate(() => window.__saves.length);
  for (const cmd of ['look', 'wait 1', 'look']) { await c.page.evaluate((x) => send(x), cmd); await c.wait(200); }
  await c.wait(3500);
  const n1 = await c.page.evaluate(() => window.__saves.length);
  c.check('three commands, one autosave', n1 - n0 === 1, n1 - n0);
}]);

const results = [];
for (const [id, title, opts, body] of S) {
  const r = await session(id, title, opts, body);
  if (r) results.push(r);
}
fs.writeFileSync(path.join(OUT, ONLY.length ? 'ui-partial.json' : 'ui-results.json'), JSON.stringify(results, null, 1));
console.log('wrote', OUT);
