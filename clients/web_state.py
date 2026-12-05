#!/usr/bin/env python3
"""
Hollow Hearth — web state bridge (Pyodide)
==========================================
The browser client runs the REAL engine under Pyodide. This module is the thin
seam between them: it holds the running game and turns its state into one plain
JSON-able dict the panels render — including a Dwarf-Fortress-style ASCII map
grid projected here in Python (the browser just paints characters).

No I/O, no printing: like every client it consumes the headless engine's data.
The whole surface JS needs is three calls — new_game, do, view.
"""
import base64
import json
import zlib

from engine.sim import Sim
from engine.tuning import Tuning
from engine.core import (first, stamp, season_of, day_of, hour_of, phase_of,
                         FESTIVALS)
from engine import (snapshot, keepsakes, farm, venues, decor, aspire, social,
                    notoriety, background)
from .repl import (make_player, execute, advance, _present, _passersby, _pos,
                   _dist, JOBS)
from engine.core import TICKS_PER_HOUR, TICKS_PER_DAY, minute_of, tidy
from engine import memoir

# one running game, held here so JS stays stateless
GAME = {"sim": None, "player": None}

MAP_W, MAP_H = 56, 22          # character grid the map panel paints
MARKS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def season_now(sim):
    return season_of(sim.tick, sim.tuning.calendar.season_days)


# ----------------------------------------------------------------- lifecycle
def jobs():
    """The trades a newcomer may take, for the start screen."""
    return [{"name": n, "place": j["place"], "start": j["start"],
             "end": j["end"], "blurb": j["blurb"]} for n, j in JOBS.items()]


def _tuning():
    """The played game, as the CLI's `--play --mystery` builds it: the three-act
    arc (a cosy start, then tension, then the case) and a mystery to solve.
    Snapshots don't carry tuning, so loads rebuild it from here too."""
    t = Tuning()
    t.pacing.acts_enabled = True
    return t


START_HOUR = 7


def _wake_at_dawn(sim, player):
    """A new game opens at 07:00, not midnight: the first screen should show
    the town up and about, not a dark square with no one in it. The newcomer
    sleeps off the road in their tavern room while the town runs to morning,
    and wakes with the same fresh needs a midnight start would have."""
    fresh = dict(player.needs)
    player.action = "sleep"
    advance(sim, START_HOUR * TICKS_PER_HOUR)
    player.needs = fresh
    player.action = "idle"
    sim.player_notices.clear()


def new_game(seed, days, job=""):
    seed, days = int(seed), int(days)
    if days != 0:
        days = max(days, 5)              # a case needs room to unfold
    sim = Sim(seed, days, _tuning(), with_mystery=True)
    player = make_player(sim, job=job or "")
    _wake_at_dawn(sim, player)
    GAME["sim"], GAME["player"] = sim, player
    return view(intro=True)


def do(cmd):
    """Run one command; return its narration plus the fresh state view."""
    sim, player = GAME["sim"], GAME["player"]
    if sim is None:
        return {"out": "no game in progress", "view": {}}
    out = execute(sim, player, cmd)
    return {"out": out or "", "view": view()}


def tick(n=1):
    """Let time pass in small steps — the iso client's play button. The same
    as `wait`, but ten minutes at a time (and the same lift among company), so
    the town moves under your eyes instead of jumping an hour."""
    sim, player = GAME["sim"], GAME["player"]
    if sim is None:
        return {"out": "no game in progress", "view": {}}
    n = max(1, min(TICKS_PER_HOUR, int(n)))
    if player.alive and not (sim.player_jailed or sim.player_slain):
        lively = player.location in ("the Tavern", "the Market Square")
        festival = sim.tick < getattr(sim, "festival_until", -1) or \
            (getattr(sim, "gathering", None) is not None)
        if lively or festival:
            h = n / TICKS_PER_HOUR
            player.needs["fun"] = min(1.0, player.needs["fun"] + 0.05 * h)
            player.needs["social"] = min(1.0, player.needs["social"] + 0.04 * h)
        advance(sim, n, player)
        aspire.check(sim, player)
        memoir.observe(sim, player)
        social.observe(sim, player)
    return {"out": "", "view": view()}


# ------ JSON api the browser calls (strings in, JSON strings out — no proxies)
def api_jobs():
    return json.dumps(jobs())


def api_new_game(seed, days, job=""):
    # wrap like api_do so the browser always reads result.view
    return json.dumps({"out": "", "view": new_game(seed, days, job)})


def api_do(cmd):
    return json.dumps(do(cmd))


def api_tick(n=1):
    return json.dumps(tick(n))


def api_help():
    from .repl import __doc__ as repl_doc
    return json.dumps(repl_doc.split("Commands:")[1] if repl_doc else "")


def api_vocab():
    """The fixed vocabulary tab-completion needs (verbs and the static word
    lists). People and places come live from the view."""
    from .repl import COMMANDS
    return json.dumps({
        "verbs": sorted(COMMANDS.keys()),
        "jobs": list(JOBS.keys()),
        "keepsakes": list(keepsakes.GIFTABLE),
        "crops": list(farm.CROPS.keys()),
        "dishes": list(farm.COOK.keys()),
        "crafts": list(farm.CRAFT.keys()),
        "animals": list(farm.ANIMALS.keys()),
    })


def api_save():
    """The full game state as a JSON string (the same snapshot the CLI writes),
    for the browser to stash in localStorage."""
    sim = GAME["sim"]
    if sim is None:
        return "null"
    meta = {"day": day_of(sim.tick), "stamp": stamp(sim.tick),
            "name": sim.residents and next(
                (r.name for r in sim.residents if r.is_player), "—")}
    # compressed: a mid-game snapshot is megabytes of JSON, and the browser
    # gives a site only ~5 MB of localStorage for the autosave and every
    # named save together. v3 packs the snapshot first (snapshot.pack: a
    # lossless re-encoding, about a third smaller again), then zlib+base64.
    raw = json.dumps(snapshot.pack(snapshot.to_state(sim)),
                     separators=(",", ":"))
    z = base64.b64encode(zlib.compress(raw.encode("utf-8"), 6)).decode("ascii")
    return json.dumps({"v": 3, "z": z, "meta": meta})


def api_load(blob):
    """Restore a game from a saved JSON string; returns the fresh view."""
    data = json.loads(blob)
    if "z" in data:                       # v2/v3: compressed (v3 also packed)
        state = json.loads(zlib.decompress(base64.b64decode(data["z"])).decode("utf-8"))
    else:                                 # v1: the plain snapshot
        state = data["state"]
    sim = snapshot.from_state(state, _tuning())
    player = next((r for r in sim.residents if r.is_player), None)
    GAME["sim"], GAME["player"] = sim, player
    return json.dumps({"out": "— the town resumes where you left it —",
                       "view": view()})


# --------------------------------------------------------------- the ASCII map
def _map(sim, player):
    town = sim.town
    xs = [p.x for p in town.places.values()]
    ys = [p.y for p in town.places.values()]
    x0, x1 = min(xs) - 1, max(xs) + 1
    y0, y1 = min(ys) - 1, max(ys) + 1
    ch = [[" "] * MAP_W for _ in range(MAP_H)]
    cc = [["."] * MAP_W for _ in range(MAP_H)]        # colour-class codes

    def cell(x, y):
        cx = int((x - x0) / (x1 - x0) * (MAP_W - 1)) if x1 > x0 else 0
        cy = int((y1 - y) / (y1 - y0) * (MAP_H - 1)) if y1 > y0 else 0
        return max(0, min(MAP_W - 1, cx)), max(0, min(MAP_H - 1, cy))

    def put(cx, cy, c, code):
        ch[cy][cx] = c
        cc[cy][cx] = code

    # lanes first, so places and folk overprint them
    for a, nbrs in town.roads.items():
        for b in nbrs:
            pa, pb = town.places[a], town.places[b]
            steps = max(2, int(town.dist(a, b) * 3))
            for i in range(steps + 1):
                t = i / steps
                cx, cy = cell(pa.x + (pb.x - pa.x) * t, pa.y + (pb.y - pa.y) * t)
                if ch[cy][cx] == " ":
                    put(cx, cy, "·", "r")        # ·

    legend, i = [], 0
    for name, p in town.places.items():
        cx, cy = cell(p.x, p.y)
        if p.kind == "home":
            if ch[cy][cx] in (" ", "·"):
                put(cx, cy, "+", "h")
        else:
            m = MARKS[i % len(MARKS)]
            put(cx, cy, m, _kind_code(p.kind))
            legend.append({"mark": m, "name": name, "kind": p.kind,
                           "here": name == player.location})
            i += 1

    # folk you can actually see — fog of war by sight radius (as the text map)
    ppos = _pos(sim, player)
    sight = sim.tuning.spatial.sight_radius
    nearby = []
    for o in sim.residents:
        if o.is_player or not o.alive:
            continue
        po = _pos(sim, o)
        if po is None:
            continue
        seen = (o.location == player.location and sim.tick >= o.travel_until) \
            or (ppos and _dist(po, ppos) <= sight)
        if not seen:
            continue
        cx, cy = cell(*po)
        put(cx, cy, first(o)[0].lower(), "m")
        nearby.append({"rid": o.rid, "name": first(o), "role": o.role})
    if ppos:
        cx, cy = cell(*ppos)
        put(cx, cy, "@", "@")

    rows = ["".join(r) for r in ch]
    codes = ["".join(r) for r in cc]
    return {"rows": rows, "codes": codes, "legend": legend, "nearby": nearby}


# ---------------------------------------------------- the 3-D scene (iso client)
def _scene(sim, player):
    """Geometry for the isometric renderer: every place with its engine (x, y),
    the lane network, and the folk you can actually SEE right now — the same
    fog-of-war rule as the ASCII map, so the 3-D view never leaks knowledge the
    text game withholds. Positions are raw engine units; the client scales."""
    town = sim.town
    here = sim.town.places.get(player.location)
    places = [{"name": n, "kind": p.kind, "x": p.x, "y": p.y,
               "privacy": p.privacy, "tags": list(p.tags),
               "mine": p.kind == "home" and n == player.home,
               "owner": p.owner}
              for n, p in town.places.items()]
    roads, seen_edge = [], set()
    for a, nbrs in town.roads.items():
        for b in nbrs:
            key = (a, b) if a < b else (b, a)
            if key not in seen_edge:
                seen_edge.add(key)
                roads.append(list(key))
    ppos = _pos(sim, player)
    sight = sim.tuning.spatial.sight_radius
    folk = []
    for o in sim.residents:
        if o.is_player or not o.alive:
            continue
        po = _pos(sim, o)
        if po is None:
            continue
        walking = sim.tick < o.travel_until
        seen = (o.location == player.location and not walking) \
            or (ppos and _dist(po, ppos) <= sight)
        if not seen:
            continue
        folk.append({"rid": o.rid, "name": first(o), "full": o.name,
                     "role": o.role, "action": o.action, "sex": o.sex,
                     "age": o.age, "child": sim._is_child(o),
                     "x": round(po[0], 3), "y": round(po[1], 3),
                     "walking": walking, "from": o.travel_from,
                     "to": o.location, "ill": bool(o.ill)})
    return {
        "places": places, "roads": roads, "folk": folk,
        "me": {"x": round(ppos[0], 3) if ppos else 0.0,
               "y": round(ppos[1], 3) if ppos else 0.0,
               "from": player.travel_from, "at": player.location,
               "sex": player.sex, "rid": player.rid,
               # let in, or loitering by a stranger's fence (cmd_go's rule)
               "inside": bool(here.can_admit(player, sim.town)) if here
               else False},
        "sight": sight,
    }


def _kind_code(kind):
    return {"home": "h", "social": "s", "civic": "c",
            "work": "w", "outdoor": "o"}.get(kind, "p")


# ------------------------------------------------------------------- the view
def view(intro=False):
    sim, player = GAME["sim"], GAME["player"]
    if sim is None:
        return {}
    sd = sim.tuning.calendar.season_days
    season = season_of(sim.tick, sd)
    storm = sim.tick < getattr(sim, "_storm_until", -1)

    over = None
    if getattr(sim, "player_slain", None):
        over = {"kind": "slain", "text": sim.player_slain["text"]}
    elif getattr(sim, "player_jailed", None):
        v = sim.player_jailed
        over = {"kind": "jailed", "text": v["text"], "wrongful": v.get("wrongful")}
    elif sim.days > 0 and sim.tick >= sim.days * TICKS_PER_DAY:
        over = {"kind": "time", "text": "The days you gave yourself are spent."}

    present = [{"rid": o.rid, "name": first(o), "role": o.role,
                "action": o.action} for o in _present(sim, player)]
    passers = [{"rid": o.rid, "name": first(o), "role": o.role,
                "from": o.travel_from, "to": o.location}
               for o in _passersby(sim, player)]

    notices = [tidy(n) for n in sim.player_notices]
    sim.player_notices.clear()

    place = sim.town.places.get(player.location)
    return {
        "intro": intro,
        "over": over,
        "clock": {
            "stamp": stamp(sim.tick), "day": day_of(sim.tick),
            "hour": hour_of(sim.tick), "minute": minute_of(sim.tick),
            "phase": phase_of(sim.tick),
            "season": season, "festival": FESTIVALS.get(season, ""),
            "festival_on": sim.tick < getattr(sim, "festival_until", -1),
            "market_on": sim.is_market_day(day_of(sim.tick))
                         and 9 <= hour_of(sim.tick) < 17,
            "storm": storm, "days_total": sim.days,
        },
        "player": {
            "name": player.name, "alive": player.alive,
            "location": player.location,
            "place_privacy": place.privacy if place else "",
            "place_tags": list(place.tags) if place else [],
            "needs": {k: round(player.needs.get(k, 0.0), 3)
                      for k in ("energy", "hunger", "social", "fun")},
            "wealth": round(player.wealth, 1),
            "job": player.job, "job_rank": player.job_rank,
            "standing": round(player.standing(), 1),
            "dwelling": sim.player_dwelling,
            "comfort": sim.player_comfort,
            "decor": len(getattr(sim, "player_decor", []) or []),
            "home_pieces": len(getattr(sim, "home_items", []) or []),
            "home_tier": decor.tier(sim),
            "travelled": len(set(getattr(sim, "travel_log", []) or [])),
            "matches": len(getattr(sim, "matches_made", []) or []),
            "notoriety": round(getattr(sim, "notoriety", 0.0) or 0.0, 1),
        },
        "life": _life(sim, player),
        "here": {
            "place": player.location,
            "present": present, "passersby": passers,
        },
        "map": _map(sim, player),
        "scene": _scene(sim, player),
        "menus": _menus(sim, player),
        "holdings": _holdings(sim, player),
        "notices": notices,
        "log": [{"tick": t, "cat": c, "text": tidy(x)}
                for (t, c, x) in sim.log[-40:]],
    }


def _menus(sim, player):
    """Everything the click-menus need to be *rich AND honest*: the lists reflect
    what you can actually do where you stand and with what you hold right now."""
    season = season_now(sim)
    home = player.location == player.home \
        and sim.player_dwelling in ("rented", "owned")
    jobplace = JOBS.get(player.job, {}).get("place")
    av = venues.active(sim)
    can_cook = [d for d in farm.COOK
                if all(farm.have(sim, i, q) for i, q in farm.COOK[d][0].items())]
    can_craft = [g for g in farm.CRAFT
                 if all(farm.have(sim, i, q) for i, q in farm.CRAFT[g][0].items())]
    larder = sorted((getattr(sim, "player_larder", {}) or {}).keys())
    # a gift is free if you hold one you made; else it costs coin
    made = set(getattr(sim, "player_larder", {}) or {})
    give_kinds = [{"kind": k, "made": k in made} for k in keepsakes.GIFTABLE]
    return {
        "location": player.location,
        "at_home": home,
        "at_market": player.location == "the Market Square",
        "at_post": player.location == "the Post Office",
        "at_work": bool(jobplace) and player.location == jobplace,
        "venue_here": bool(av and av["place"] == player.location),
        "venue_name": av["name"] if av else "",
        "dwelling": sim.player_dwelling,
        "give_kinds": give_kinds,
        "plant": [c for c in farm.CROPS if farm.CROPS[c][0] == season],
        "cook": can_cook,
        "craft": can_craft,
        "sell": larder,
        "animals": list(farm.ANIMALS),
        "harvest_ready": bool(farm.ripe_plots(sim)),
        "has_animals": bool(getattr(sim, "player_animals", []) or []),
        "has_case": sim.mystery is not None,
    }


def _life(sim, player):
    """The soft-goal / self surfaces the depth panels read — titles, aspiration
    progress, the friendship circle, home tier, the wider world, notoriety."""
    bg = background.of(sim)
    confidants = len(social.confidants(sim, player))
    friends = sum(1 for o in sim.residents if o.alive and not o.is_player
                  and not sim._is_child(o) and social.tier_index(sim, o, player) >= 2)
    return {
        "background": bg["name"] if bg else "",
        "titles": list(getattr(sim, "player_titles", []) or []),
        "aspirations": {
            "done": len(getattr(sim, "aspire_done", []) or []),
            "total": len(aspire.ASPIRATIONS),
            "focus": (aspire.by_key(sim.aspire_focus) or {}).get("title", "")
            if getattr(sim, "aspire_focus", None) else "",
        },
        "circle": {"friends": friends, "confidants": confidants},
        "home_tier": decor.tier(sim),
        "travelled": len(set(getattr(sim, "travel_log", []) or [])),
        "matches": len(getattr(sim, "matches_made", []) or []),
        "notoriety": {"level": round(notoriety.level(sim), 1),
                      "band": notoriety.band(sim)},
        "companion": getattr(sim, "pet", None)["name"]
        if getattr(sim, "pet", None) and sim.pet.get("alive", True) else "",
        "legends_known": len(getattr(sim, "legends_known", set()) or set()),
        "memoir": len(getattr(sim, "memoir", []) or []),
    }


def _holdings(sim, player):
    d = day_of(sim.tick)
    plots = []
    for p in getattr(sim, "player_plots", []) or []:
        if p.get("dead"):
            st = "spoiled"
        elif d >= p["ready_day"]:
            st = "RIPE"
        else:
            st = f"{p['ready_day'] - d}d"
        plots.append({"crop": p["crop"], "state": st})
    animals = {}
    for a in getattr(sim, "player_animals", []) or []:
        animals[a["kind"]] = animals.get(a["kind"], 0) + 1
    keeps = sorted(getattr(player, "keepsakes", []),
                   key=lambda k: -k["attachment"])
    dearest = keeps[0]["name"] if keeps else None
    return {
        "larder": dict(getattr(sim, "player_larder", {}) or {}),
        "keepsakes": [{"name": k["name"], "dearest": k["name"] == dearest}
                      for k in keeps],
        "plots": plots,
        "animals": [{"kind": k, "n": n} for k, n in animals.items()],
    }
