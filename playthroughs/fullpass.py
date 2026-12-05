#!/usr/bin/env python3
"""
Full-pass playtest batch (2026-12-04) — the engine half.

Unlike the earlier batches (which built a Sim directly), every game here is
played through clients/web_state — new_game / api_do / api_tick / api_save /
api_load — the exact calls both web clients make. So the run tests what ships.

Each game: a policy picks commands turn by turn; after every turn the harness
checks invariants on the JSON view; every few in-game days it round-trips a
save (api_save -> api_load) and compares the views; once per game it checks
that a loaded save continues identically to the live game (RNG restored).

Run (repo root):  python3 -m playthroughs.fullpass [-j 4] [only-ids...]
Writes playthroughs/fullpass/<id>.log, roster.json, checks.json.
"""
import sys, os, json, math, time, random, traceback, copy
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import first, day_of, hour_of, TICKS_PER_DAY
from engine import snapshot, aspire, civic, hobbies, farm
from clients import web_state as ws
from clients import repl
from playthroughs import goalplay as G

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("FULLPASS_OUT") or os.path.join(HERE, "fullpass")
TICK = "__tick__"                       # pseudo-command: the play button


# ------------------------------------------------------------------ helpers
def here_folk(sim, p):
    return [o for o in sim.residents if o.alive and not o.is_player
            and o.location == p.location and o.action != "sleep"
            and sim.tick >= o.travel_until]


def fname(o):
    return first(o).lower()


def festival_on(sim):
    return sim.tick < getattr(sim, "festival_until", -1)


def basics(sim, p, st):
    """Keep body and job together; None if nothing is pressing."""
    h = hour_of(sim.tick)
    j = repl.JOBS.get(p.job)
    if j and not p.job_fired and j["start"] <= h < j["end"]:
        return "work" if p.location == j["place"] else "go " + j["place"].split()[-1]
    if h >= 22 or h < 5:
        return "sleep"
    if p.needs["hunger"] < 0.4:
        return "eat"
    if p.needs["energy"] < 0.3:
        return "sleep"
    return None


def _kids(sim, p):
    from engine.family import _kin_children
    return [k for k in _kin_children(sim, p) if k and k.alive]


def sane(sim, p, cmd):
    """Harness fixes for the older goalplay policies (found in the first run of
    this batch): 'eat' is refused away from the Tavern unless you have a garden,
    and 'chat <name>' wants a topic. Rewrite those so the bots play sensibly and
    the results describe the game, not the bots."""
    if cmd == "eat" and p.location != "the Tavern" and not (
            p.location == p.home and sim.player_garden):
        return "go tavern"
    parts = cmd.split()
    if parts and parts[0] == "chat" and " about " not in cmd and len(parts) > 1:
        return cmd + " about " + ["life", "work", "family", "friends", "past"][sim.tick % 5]
    return cmd


# ------------------------------------------------------------ new policies
def life(focus, job=""):
    """A rounded life that leans on one of the newer systems. The base keeps
    the player fed, rested and at work; the focus decides what fills the day.
    Also reads the journals now and then (0-tick commands a player opens)."""
    reads = ["status", "skills", "bonds", "aspirations", "memoir", "projects",
             "hobbies", "family", "legacy", "treasures", "catalogue", "folklore",
             "casebook", "board", "larder", "rooms", "furniture", "favors", "letters"]

    def policy(sim, p, st, i):
        b = basics(sim, p, st)
        if b:
            return b
        if i % 23 == 7:
            return reads[(i // 23) % len(reads)]
        # festivals: everyone goes, the keen compete and perform
        if festival_on(sim):
            if p.location != "the Market Square":
                return "go square"
            if st.get("competed") != sim.festival_until:
                st["competed"] = sim.festival_until
                return "compete"
            if focus == "hobby" and i % 2 == 0:
                return "perform " + st.get("hobby", "song")
            return "wait 1"
        if not p.job and job and i % 9 == 0:
            return "apply " + job
        if i % 17 == 3 and sim.player_dwelling == "tavern" and p.wealth > 4:
            return "pay rent"
        f = FOCUS[focus]
        cmd = f(sim, p, st, i)
        if cmd:
            return cmd
        here = here_folk(sim, p)
        if here and i % 3 == 0:
            return f"chat {fname(here[i % len(here)])}"
        return "go tavern" if p.location != "the Tavern" else "wait 2"
    return policy


def f_aspire(sim, p, st, i):
    if not getattr(sim, "aspire_focus", None) or i % 40 == 1:
        keys = [a["key"] for a in aspire.ASPIRATIONS]
        done = set(getattr(sim, "aspire_done", []) or [])
        left = [k for k in keys if k not in done]
        if left:
            return "aspire " + left[(i // 40) % len(left)]
    if i % 11 == 0:
        return "goals"
    here = here_folk(sim, p)
    if here and i % 2:
        o = here[i % len(here)]
        return ["treat", "praise", "console", "chat"][i % 4] + " " + fname(o)
    return None


def f_hobby(sim, p, st, i):
    st.setdefault("hobby", hobbies.HOBBIES and list(hobbies.HOBBIES)[i % 4] or "song")
    if i % 3 == 0:
        if p.location not in ("the Tavern", "the Market Square"):
            return "go tavern"
        return "perform " + st["hobby"]
    if i % 29 == 0:
        st["hobby"] = list(hobbies.HOBBIES)[(i // 29) % 4]
    return None


def f_civic(sim, p, st, i):
    if i % 4 == 0:
        k = [pr["key"] for pr in civic.PROJECTS][(i // 40) % len(civic.PROJECTS)]
        return "contribute " + k
    if i % 7 == 0:
        return "forage" if i % 14 else "fish"
    if i % 13 == 0 and getattr(sim, "player_catalogue", None):
        return "donate " + next(iter(sim.player_catalogue))
    return None


def f_home(sim, p, st, i):
    if sim.player_dwelling == "tavern":
        return "home rent" if p.wealth >= 15 else None
    if sim.player_dwelling == "rented" and p.wealth >= 120 and i % 5 == 0:
        return "home buy"
    if p.location != p.home:
        return "go " + p.home.split()[-1] if i % 2 else None
    seq = ["furnish", "decorate", "garden", "rooms", "furniture", "host", "garden"]
    if st.get("invite_cd", 0) <= 0 and i % 6 == 0:
        st["invite_cd"] = 12
        best = sorted((o for o in sim.residents if o.alive and not o.is_player
                       and not sim._is_child(o)),
                      key=lambda o: -p.rel(o.rid).affinity)[:1]
        if best:
            return "invite " + fname(best[0])
    st["invite_cd"] = st.get("invite_cd", 0) - 1
    return seq[i % len(seq)]


def f_family(sim, p, st, i):
    partner = next((sim.byid(rid) for rid, r in p.rels.items()
                    if r.bond == "partner"), None)
    if partner:
        if i % 5 == 0:
            return "child"
        kids = _kids(sim, p)
        if kids and i % 3 == 0:
            k = kids[i % len(kids)]
            return (f"teach {fname(k)} kindness" if i % 2 else f"play {fname(k)}")
        return "family" if i % 9 == 0 else None
    # court the warmest unattached adult
    if not st.get("beloved"):
        cands = [o for o in sim.residents if o.alive and not o.is_player
                 and not sim._is_child(o)
                 and not any(r.bond == "partner" for r in o.rels.values())]
        if cands:
            st["beloved"] = first(max(cands, key=lambda o: p.rel(o.rid).affinity))
    b = G._find_named(sim, st.get("beloved", "")) if st.get("beloved") else None
    if not b:
        st.pop("beloved", None)
        return None
    if b.location != p.location:
        return "go " + b.location.split()[-1]
    r = p.rel(b.rid)
    if r.attraction >= 55 and r.affinity >= 40 and i % 3 == 0:
        return "propose " + fname(b)
    return ["court", "treat", "chat", "give"][i % 4] + " " + fname(b) + \
        (" a posy" if i % 4 == 3 else "")


def f_wander(sim, p, st, i):
    seq = ["forage", "fish", "catalogue", "hear", "folklore", "travel", "skills"]
    c = seq[i % len(seq)]
    if c == "fish" and p.location not in ("the millpond", "the old bridge"):
        return "go millpond"
    if c == "travel":
        return None if i % 3 else "travel " + ["market", "fair", "coast"][(i // 21) % 3]
    return c


def f_social(sim, p, st, i):
    here = here_folk(sim, p)
    if len(here) >= 2 and i % 11 == 0:
        return f"match {fname(here[0])} and {fname(here[1])}"
    if len(here) >= 2 and i % 13 == 0:
        return f"reconcile {fname(here[0])} and {fname(here[1])}"
    if here:
        o = here[i % len(here)]
        verbs = ["treat", "praise", "chat", "talk", "console", "defend", "give"]
        v = verbs[i % len(verbs)]
        return f"{v} {fname(o)}" + (" a ribbon" if v == "give" else "")
    return "go " + ["tavern", "square", "church", "store"][i % 4]


FOCUS = {"aspire": f_aspire, "hobby": f_hobby, "civic": f_civic,
         "home": f_home, "family": f_family, "wander": f_wander,
         "social": f_social}


def fuzzer(seed):
    """Click anything: random verbs with random (often wrong) arguments — the
    menus' worst case. Looks for crashes and nonsense, not outcomes."""
    R = random.Random(seed)
    verbs = list(repl.COMMANDS)
    places = ["tavern", "square", "church", "mill", "store", "post", "smithy",
              "fields", "bridge", "millpond", "crossroads", "home", "nowhere"]
    things = ["posy", "ribbon", "turnips", "hen", "fiddle", "case", "", "9",
              "-3", "99999", "a", "the the", "é", "🔥"]

    def policy(sim, p, st, i):
        if R.random() < 0.15:
            return TICK + str(R.randint(1, 6))
        if R.random() < 0.1:
            b = basics(sim, p, st)
            if b:
                return b
        v = R.choice(verbs)
        if v in ("quit",):
            v = "look"
        folk = [o for o in sim.residents if o.alive and not o.is_player]
        name = fname(R.choice(folk)) if folk and R.random() < 0.8 else R.choice(things)
        shape = R.randint(0, 5)
        if shape == 0:
            return v
        if shape == 1:
            return f"{v} {name}"
        if shape == 2:
            return f"{v} {R.choice(places)}"
        if shape == 3:
            return f"{v} {name} about {R.choice(['case', 'work', name])}"
        if shape == 4:
            return f"{v} {name} and {fname(R.choice(folk)) if folk else 'x'}"
        return f"{v} {R.choice(things)} {R.choice(things)}"
    return policy


def idler(eat=False):
    """Only the play button (an hour at a time). eat=True: a passive player
    who also eats and sleeps; eat=False: never touches anything."""
    def policy(sim, p, st, i):
        if eat:
            h = hour_of(sim.tick)
            if h >= 23 or h < 5:
                return "sleep"
            if p.needs["hunger"] < 0.35:
                return "eat"
        return TICK + "6"
    return policy


def wrap(pol, fallback):
    """The older goalplay policies stop at their own day caps; play on with a
    rounded life so every game reaches its real ending."""
    def policy(sim, p, st, i):
        if not st.get("_fell"):
            c = pol(sim, p, st, i)
            if c is not None:
                return c
            st["_fell"] = True
        return fallback(sim, p, st, i)
    return policy


# ---------------------------------------------------------------- roster
J = ["barkeep", "post clerk", "farmhand", "baker's help", "gravedigger's help"]
ROSTER = [
    # id, title, seed, days, job, policy-builder
    ("e01", "investigate (barkeep)", 301, 45, "barkeep", lambda: wrap(G.investigate(), life("social", "barkeep"))),
    ("e02", "investigate (post clerk)", 302, 45, "post clerk", lambda: wrap(G.investigate(), life("social", "post clerk"))),
    ("e03", "investigate + warn the victim", 303, 45, "barkeep", lambda: wrap(G.investigate(warn_victim=True), life("social", "barkeep"))),
    ("e04", "investigate, never befriend", 304, 45, "farmhand", lambda: wrap(G.investigate(befriend=False), life("wander", "farmhand"))),
    ("e05", "investigate (gravedigger)", 305, 45, "gravedigger's help", lambda: wrap(G.investigate(), life("social", "gravedigger's help"))),
    ("e06", "investigate, short game", 306, 20, "barkeep", lambda: wrap(G.investigate(), life("social", "barkeep"))),
    ("e07", "master a trade (barkeep)", 307, 45, "barkeep", lambda: wrap(G.make_life("barkeep"), life("aspire", "barkeep"))),
    ("e08", "master a trade (baker's help)", 308, 45, "baker's help", lambda: wrap(G.make_life("baker's help"), life("aspire", "baker's help"))),
    ("e09", "master a trade (post clerk)", 309, 45, "post clerk", lambda: wrap(G.make_life("post clerk"), life("aspire", "post clerk"))),
    ("e10", "cash farmer", 310, 45, "farmhand", lambda: wrap(G.cash_farmer(), life("home", "farmhand"))),
    ("e11", "cash farmer, second seed", 311, 45, "farmhand", lambda: wrap(G.cash_farmer(), life("home", "farmhand"))),
    ("e12", "befriend deeply", 312, 45, "barkeep", lambda: wrap(G.befriend_deeply(), life("social", "barkeep"))),
    ("e13", "draw suspicion on yourself", 313, 30, "", lambda: wrap(G.get_suspected(), life("wander"))),
    ("e14", "make enemies, be a target", 314, 45, "barkeep", lambda: wrap(G.victim_stance(), life("home", "barkeep"))),
    ("e15", "survive with no job", 315, 45, "", lambda: wrap(G.subsist(), life("wander"))),
    ("e16", "survive with no job, second seed", 316, 45, "", lambda: wrap(G.subsist(), life("wander"))),
    ("e17", "rumour-monger (antagonist)", 317, 45, "barkeep", lambda: wrap(G.make_life("barkeep", spread=True), life("social", "barkeep"))),
    ("e18", "socialite who treats everyone", 318, 45, "barkeep", lambda: wrap(G.make_life("barkeep", social=True), life("social", "barkeep"))),
    ("e19", "aspirations hunter", 319, 45, "barkeep", lambda: life("aspire", "barkeep")),
    ("e20", "aspirations hunter, no job", 320, 45, "", lambda: life("aspire")),
    ("e21", "hobbyist & festival performer", 321, 45, "barkeep", lambda: life("hobby", "barkeep")),
    ("e22", "hobbyist, long game", 322, 60, "post clerk", lambda: life("hobby", "post clerk")),
    ("e23", "civic leader (projects)", 323, 45, "farmhand", lambda: life("civic", "farmhand")),
    ("e24", "civic leader, second seed", 324, 45, "gravedigger's help", lambda: life("civic", "gravedigger's help")),
    ("e25", "homemaker (rent, furnish, host)", 325, 45, "barkeep", lambda: life("home", "barkeep")),
    ("e26", "homemaker, aims to buy", 326, 60, "post clerk", lambda: life("home", "post clerk")),
    ("e27", "family (court, wed, children)", 327, 60, "barkeep", lambda: life("family", "barkeep")),
    ("e28", "family, second seed", 328, 60, "baker's help", lambda: life("family", "baker's help")),
    ("e29", "wanderer & collector (travel, forage, fish)", 329, 45, "farmhand", lambda: life("wander", "farmhand")),
    ("e30", "matchmaker & peacemaker", 330, 45, "barkeep", lambda: life("social", "barkeep")),
    ("e31", "fuzzer: random clicks", 331, 30, "barkeep", lambda: fuzzer(331)),
    ("e32", "fuzzer, no job", 332, 30, "", lambda: fuzzer(332)),
    ("e33", "idler: play button only", 333, 30, "barkeep", lambda: idler(False)),
    ("e34", "watcher: play, eat, sleep", 334, 45, "barkeep", lambda: idler(True)),
    ("e35", "100-day life, set length", 335, 100, "barkeep", lambda: life("aspire", "barkeep")),
    ("e36", "endless life to day 100", 336, 0, "post clerk", lambda: life("family", "post clerk")),
]


# ------------------------------------------------------------- invariants
def check_view(v, prev_tick, sim):
    bad = []
    c = v.get("clock") or {}
    if sim.tick < prev_tick:
        bad.append(f"clock went backwards {prev_tick} -> {sim.tick}")
    pl = v.get("player") or {}
    for k, x in (pl.get("needs") or {}).items():
        if not (isinstance(x, (int, float)) and 0 <= x <= 1):
            bad.append(f"need {k}={x} out of [0,1]")
    for k in ("wealth", "standing"):
        x = pl.get(k)
        if not isinstance(x, (int, float)) or math.isnan(x) or math.isinf(x):
            bad.append(f"{k}={x} not finite")
    if isinstance(pl.get("wealth"), (int, float)) and pl["wealth"] < -0.01:
        bad.append(f"wealth negative ({pl['wealth']})")
    sc = v.get("scene") or {}
    names = {p["name"] for p in sc.get("places", [])}
    me = sc.get("me") or {}
    if names and me.get("at") not in names:
        bad.append(f"scene.me.at '{me.get('at')}' not a place")
    for a, b in sc.get("roads", []):
        if a not in names or b not in names:
            bad.append(f"road {a}|{b} to an unknown place")
    for f in sc.get("folk", []):
        if not all(isinstance(f.get(k), (int, float)) and math.isfinite(f[k]) for k in ("x", "y")):
            bad.append(f"folk {f.get('name')} has no finite position")
        if f.get("to") and f["to"] not in names:
            bad.append(f"folk {f.get('name')} bound for unknown '{f['to']}'")
    for k in ("hour", "minute", "day"):
        if not isinstance(c.get(k), int):
            bad.append(f"clock.{k} missing")
    return bad


def strip(v):
    v = copy.deepcopy(v)
    for k in ("notices", "intro"):
        v.pop(k, None)
    return v


def diff_keys(a, b, path="", out=None, limit=12):
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: only in {'loaded' if k in b else 'live'}")
            else:
                diff_keys(a[k], b[k], f"{path}.{k}", out, limit)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for n, (x, y) in enumerate(zip(a, b)):
            diff_keys(x, y, f"{path}[{n}]", out, limit)
    elif a != b:
        out.append(f"{path}: {str(a)[:60]!r} -> {str(b)[:60]!r}")
    return out


def determinism_check(steps=("wait 4", "talk x", "sleep", "work", "wait 6")):
    """A loaded save must continue exactly like the live game."""
    sim, p = ws.GAME["sim"], ws.GAME["player"]
    blob = snapshot.to_state(sim)
    # through the packed form the web save writes (snapshot.pack), so the check
    # also proves the compact encoding loses nothing
    twin = snapshot.from_state(json.loads(json.dumps(snapshot.pack(blob))), ws._tuning())   # the web game's tuning (acts on)
    tp = next(r for r in twin.residents if r.is_player)
    for c in steps:
        repl.execute(sim, p, c)
        repl.execute(twin, tp, c)
    a = json.dumps(snapshot.to_state(sim), sort_keys=True, default=str)
    b = json.dumps(snapshot.to_state(twin), sort_keys=True, default=str)
    if a == b:
        return None
    da, db = json.loads(a), json.loads(b)
    return diff_keys(da, db, "state")


# ------------------------------------------------------------------ runner
def play(gid):
    gid, title, seed, days, job, mk = next(e for e in ROSTER if e[0] == gid)
    t0 = time.time()
    lines = [f"# {gid} — {title}", f"seed {seed} · days {days or 'endless'} · job {job or '(none)'}",
             "played through clients/web_state (api_do / api_tick / api_save / api_load)", ""]
    res = {"id": gid, "title": title, "seed": seed, "days": days, "job": job,
           "turns": 0, "errors": [], "invariants": [], "unknown": [], "rejected": 0,
           "saveload": [], "determinism": None, "slow": [], "notices": 0}
    v = json.loads(ws.api_new_game(seed, days, job))["view"]
    sim, p = ws.GAME["sim"], ws.GAME["player"]
    lines.append("[intro] " + " ".join((v.get("intro") or "").split())[:600] if isinstance(v.get("intro"), str) else "[intro]")
    pol = mk()
    st = {}
    prev = sim.tick
    stall = 0
    cap_day = 100 if days == 0 else days + 2
    last_save_day = 1
    det_done = False
    over = None
    cmd_time = {}
    for i in range(20000):
        sim, p = ws.GAME["sim"], ws.GAME["player"]
        if day_of(sim.tick) > cap_day:
            lines.append(f"    ## stopped at the harness cap (day {cap_day})")
            break
        try:
            cmd = pol(sim, p, st, i)
        except Exception as e:
            res["errors"].append({"where": "policy", "cmd": None, "day": day_of(sim.tick),
                                  "error": repr(e)})
            cmd = "wait 2"
        if cmd is None:
            lines.append("    ## policy finished")
            break
        cmd = sane(sim, p, cmd)
        if stall >= 6:
            cmd = "sleep" if (hour_of(sim.tick) >= 21 or hour_of(sim.tick) < 5) else "wait 3"
            stall = 0
        before = sim.tick
        stamp = f"[D{day_of(sim.tick):02d} {hour_of(sim.tick):02d}h]"
        t1 = time.time()
        try:
            if cmd.startswith(TICK):
                r = json.loads(ws.api_tick(int(cmd[len(TICK):])))
                shown = f"(play ▶ {cmd[len(TICK):]}×10min)"
            else:
                r = json.loads(ws.api_do(cmd))
                shown = cmd
        except Exception:
            tb = traceback.format_exc()
            res["errors"].append({"where": "engine", "cmd": cmd, "day": day_of(sim.tick),
                                  "error": tb.strip().splitlines()[-1], "trace": tb[-1500:]})
            lines.append(f"{stamp} > {cmd}\n    !!! EXCEPTION: {tb.strip().splitlines()[-1]}")
            stall += 1
            continue
        dt = time.time() - t1
        verb = cmd.split()[0] if not cmd.startswith(TICK) else "▶"
        cmd_time.setdefault(verb, []).append(dt)
        if dt > 0.5:
            res["slow"].append({"cmd": cmd, "day": day_of(before), "secs": round(dt, 2)})
        res["turns"] += 1
        out = r.get("out") or ""
        v = r.get("view") or {}
        sim, p = ws.GAME["sim"], ws.GAME["player"]
        lines.append(f"{stamp} > {shown}")
        for ln in out.splitlines():
            lines.append("    " + ln)
        for n in v.get("notices") or []:
            lines.append("    ! " + n)
            res["notices"] += 1
        if out.startswith("unknown command"):
            res["unknown"].append(cmd)
        for b in check_view(v, prev, sim):
            res["invariants"].append({"day": day_of(sim.tick), "cmd": cmd, "what": b})
            lines.append("    !!! INVARIANT: " + b)
        stall = stall + 1 if sim.tick == before else 0
        prev = sim.tick
        if v.get("over"):
            over = v["over"]
            lines.append(f"    ## GAME OVER ({over.get('kind')}): {over.get('text')}")
            break
        # save/load round trip every three in-game days
        d = day_of(sim.tick)
        if d - last_save_day >= 3:
            last_save_day = d
            live = strip(ws.view())
            blob = ws.api_save()
            loaded = strip(json.loads(ws.api_load(blob))["view"])
            dk = diff_keys(live, loaded, "view")
            res["saveload"].append({"day": d, "bytes": len(blob), "diffs": dk})
            if dk:
                lines.append(f"    !!! SAVE/LOAD differs on day {d}: " + "; ".join(dk[:5]))
            if not det_done and d >= 5:
                det_done = True
                res["determinism"] = determinism_check() or "identical"
                if res["determinism"] != "identical":
                    lines.append("    !!! DETERMINISM: loaded save diverged: " + "; ".join(res["determinism"][:5]))
    sim, p = ws.GAME["sim"], ws.GAME["player"]
    v = ws.view()
    pl = v["player"]
    life_ = v.get("life") or {}
    res.update({
        "end_day": day_of(sim.tick), "end_stamp": v["clock"]["stamp"],
        "over": over, "alive": pl.get("alive"),
        "wealth": pl.get("wealth"), "standing": pl.get("standing"),
        "job_now": pl.get("job"), "rank": pl.get("job_rank"),
        "dwelling": pl.get("dwelling"),
        "married": any(r.bond == "partner" for r in p.rels.values()),
        "children": len(_kids(sim, p)),
        "aspirations_done": (life_.get("aspirations") or {}).get("done"),
        "titles": life_.get("titles"),
        "friends": (life_.get("circle") or {}).get("friends"),
        "home_tier": life_.get("home_tier"),
        "notoriety": (life_.get("notoriety") or {}).get("band"),
        "memoir": life_.get("memoir"),
        "mystery": None, "wall_secs": round(time.time() - t0, 1),
        "cmd_ms": {k: round(1000 * sum(x) / len(x), 1) for k, x in cmd_time.items()},
        "cmd_ms_max": {k: round(1000 * max(x), 1) for k, x in cmd_time.items()},
    })
    m = sim.mystery
    if m:
        res["mystery"] = {"template": m.template, "profile": m.profile.name,
                          "solved": bool(m.resolved), "prevented": bool(m.prevention_claimed),
                          "fired": bool(m.event_fired), "clues": len(m.player_found),
                          "plot": getattr(m.goal, "state", None), "act": getattr(sim, "story_act", None)}
    # the campaign: every closed case, then the one still running
    res["cases"] = list(getattr(sim, "cold_cases", []) or [])
    if m:
        res["cases"].append({"case": getattr(sim, "case_count", 1), "template": m.template,
                             "outcome": ("resolved" if m.resolved else "prevented (named)" if m.prevention_claimed
                                         else "committed" if m.event_fired else "plan " + str(getattr(m.goal, "state", "?"))),
                             "current": True})
    chron = [x for x in sim.log if x[1] in ("event", "death", "betrayal", "feud", "care")]
    res["chronicle_events"] = len(chron)
    lines += ["", "## final status", repl.execute(sim, p, "status")]
    lines += ["", "## town chronicle (events)"] + [f"  {stamp_of(t)} [{k}] {x}" for t, k, x in chron[-60:]]
    open(os.path.join(OUT, f"{gid}.log"), "w").write("\n".join(lines) + "\n")
    print(f"{gid} done in {res['wall_secs']}s — day {res['end_day']}, "
          f"{'over: ' + over['kind'] if over else 'no ending'}, errors {len(res['errors'])}, "
          f"inv {len(res['invariants'])}", flush=True)
    return res


def stamp_of(t):
    from engine.core import stamp
    return stamp(t)


def main():
    os.makedirs(OUT, exist_ok=True)
    args = sys.argv[1:]
    jobs = 4
    if args[:1] == ["-j"]:
        jobs, args = int(args[1]), args[2:]
    todo = [e[0] for e in ROSTER if not args or e[0] in args]
    with Pool(jobs, maxtasksperchild=1) as pool:
        results = pool.map(play, todo, chunksize=1)
    path = os.path.join(OUT, "roster.json" if not args else "roster-partial.json")
    json.dump(results, open(path, "w"), indent=1, default=str)
    print("wrote", path)


if __name__ == "__main__":
    main()
