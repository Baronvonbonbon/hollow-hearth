#!/usr/bin/env python3
"""
Hollow Hearth — snapshots
=========================
Full JSON serialization of a running sim: residents (relationships, knowledge,
sightings, goals, suspicion), places, the ledger, the rumor bookkeeping, the
mystery layer, and the RNG state — so a loaded town continues *exactly* as it
would have (same seed-stream, same futures). This is the save/load groundwork
and the enabler for regression tests.

    python3 sim.py 42 4 --save town.json          # run 4 days, save
    python3 sim.py --load town.json 2             # ...continue 2 more days

Tuning is not stored; it comes from the CLI at load time (so you can change
dials mid-life if you want to).

Note on mystery runs: the culprit's plan keeps its ORIGINAL deadline (set for
the horizon of the run that saved it). Extending a loaded town's days does not
grant the plot extra time — the saved town committed to its timeline.
"""

import json
from dataclasses import asdict

from .core import (Resident, Rel, Fact, Sighting, LifeEvent, Place, Goal, Step)


# ------------------------------------------------------------------- helpers
def _json_default(o):
    if isinstance(o, (set, frozenset)):
        return sorted(o) if all(isinstance(x, (int, str)) for x in o) else list(o)
    raise TypeError(f"not serializable: {type(o)}")


def _goal_to(g):
    return {"kind": g.kind, "owner": g.owner, "target": g.target,
            "covert": g.covert, "urgency": g.urgency, "deadline": g.deadline,
            "steps": [asdict(s) for s in g.steps], "state": g.state,
            "log": [list(x) for x in g.log], "data": g.data}


def _goal_from(d):
    return Goal(kind=d["kind"], owner=d["owner"], target=d["target"],
                covert=d["covert"], urgency=d["urgency"],
                deadline=d["deadline"],
                steps=[Step(**s) for s in d["steps"]], state=d["state"],
                log=[tuple(x) for x in d["log"]], data=d["data"])


def _pursuing_to(r):
    if not r.pursuing:
        return None
    g, s = r.pursuing
    gi = next((i for i, x in enumerate(r.goals) if x is g), None)
    si = next((i for i, x in enumerate(g.steps) if x is s), None)
    if gi is None or si is None:         # a goal no longer on the list
        return None
    return [gi, si]


def _pursuing_from(r, d):
    if not d:
        return None
    gi, si = d
    if gi >= len(r.goals) or si >= len(r.goals[gi].steps):
        return None
    g = r.goals[gi]
    return (g, g.steps[si])


def _escalated_to(sim):
    esc = getattr(sim, "escalated", set())
    return sorted((list(x) if isinstance(x, tuple) else x for x in esc),
                  key=repr)


def _resident_to(r):
    return {
        "rid": r.rid, "name": r.name, "sex": r.sex, "age": r.age,
        "traits": r.traits, "role": r.role, "workplace": r.workplace,
        "work_start": r.work_start, "work_end": r.work_end, "home": r.home,
        "home_owned": r.home_owned, "wealth": r.wealth,
        "base_status": r.base_status, "reputation": r.reputation,
        "rumor_rep": r.rumor_rep, "faction": r.faction,
        "institutions": r.institutions,
        "rels": {k: asdict(v) for k, v in r.rels.items()},
        "knows": {k: asdict(v) for k, v in r.knows.items()},
        "events": r.events, "needs": r.needs, "location": r.location,
        "action": r.action, "busy_until": r.busy_until,
        "travel_until": r.travel_until, "travel_from": r.travel_from,
        "travel_started": r.travel_started, "alive": r.alive, "ill": r.ill,
        "short": r.short,
        "job": r.job, "job_fired": r.job_fired,
        "missed_shifts": r.missed_shifts, "homeless": r.homeless,
        "job_rank": r.job_rank, "job_shifts": r.job_shifts,
        "fired_from": r.fired_from,
        "mood": dict(r.mood), "memories": [dict(m) for m in r.memories],
        "keepsakes": [dict(k) for k in r.keepsakes],
        "sightings": [asdict(s) for s in r.sightings],
        "goals": [_goal_to(g) for g in r.goals],
        "pursuing": _pursuing_to(r),
        "watching": r.watching, "suspicion": r.suspicion,
        "wary_of": sorted(r.wary_of), "warned": r.warned,
        "warned_by": r.warned_by,
        "vigil": list(r.vigil) if r.vigil else None,
        "has_shame": r.has_shame, "means_held": r.means_held,
        "reacted": sorted(r.reacted), "is_player": r.is_player,
    }


def _resident_from(d):
    r = Resident(d["rid"], d["name"], d["sex"], d["age"], d["traits"],
                 d["role"], d["workplace"], d["work_start"], d["work_end"],
                 d["home"])
    r.home_owned = d["home_owned"]; r.wealth = d["wealth"]
    r.base_status = d["base_status"]; r.reputation = d["reputation"]
    r.rumor_rep = d["rumor_rep"]; r.faction = d["faction"]
    r.institutions = d["institutions"]
    r.rels = {int(k): Rel(**v) for k, v in d["rels"].items()}
    r.knows = {int(k): Fact(**v) for k, v in d["knows"].items()}
    r.events = d["events"]; r.needs = d["needs"]; r.location = d["location"]
    r.action = d["action"]; r.busy_until = d["busy_until"]
    r.travel_until = d["travel_until"]; r.alive = d["alive"]; r.ill = d["ill"]
    r.travel_from = d.get("travel_from", "")
    r.travel_started = d.get("travel_started", 0)
    r.short = d["short"]
    r.job = d.get("job", ""); r.job_fired = d.get("job_fired", False)
    r.missed_shifts = d.get("missed_shifts", 0)
    r.homeless = d.get("homeless", False)
    r.job_rank = d.get("job_rank", 1)
    r.job_shifts = d.get("job_shifts", 0)
    r.fired_from = d.get("fired_from", [])
    r.mood = dict(d.get("mood", {}))
    r.memories = [dict(m) for m in d.get("memories", [])]
    r.keepsakes = [dict(k) for k in d.get("keepsakes", [])]
    r.sightings = [Sighting(**s) for s in d["sightings"]]
    r.goals = [_goal_from(g) for g in d["goals"]]
    # the step under way, by position (older saves: None — the agent re-decides)
    r.pursuing = _pursuing_from(r, d.get("pursuing"))
    r.watching = d["watching"]; r.suspicion = d["suspicion"]
    r.wary_of = set(d["wary_of"]); r.warned = d["warned"]
    r.warned_by = d.get("warned_by", -1)
    r.vigil = tuple(d["vigil"]) if d["vigil"] else None
    r.has_shame = d["has_shame"]; r.means_held = d["means_held"]
    r.reacted = set(d["reacted"])
    r.is_player = d.get("is_player", False)
    return r


def _fact_or_none(d):
    return Fact(**d) if d else None


def _mystery_to(m):
    if m is None:
        return None
    return {
        "cast": {k: v.rid for k, v in m.cast.items()},
        "motive": m.motive, "means": m.means, "site": m.site,
        "event_fired": m.event_fired, "event_day": m.event_day,
        "template": m.template, "resolved": m.resolved,
        "prevention_claimed": m.prevention_claimed,
        "closed_tick": m.closed_tick, "cold": m.cold,
        "moves": sorted(m.moves), "fled": m.fled,
        "worry_told": sorted(m.worry_told),
        "profile": m.profile.name,
        "solution_path": m.solution_path,
        "discoverable": sorted(m.discoverable),
        "player_found": sorted(m.player_found),
        "clue_facts": m.clue_facts,
        "clues": [{"cid": c.cid, "claim": c.claim, "text": c.text,
                   "prereqs": c.prereqs, "source_kind": c.source_kind,
                   "source_rid": c.source_rid, "reliability": c.reliability,
                   "supports": c.supports, "about_rid": c.about_rid,
                   "unlocked_by": c.unlocked_by,
                   "corroborates": c.corroborates,
                   "counter_to": c.counter_to} for c in m.clues.values()],
    }


def _mystery_from(d, sim):
    if d is None:
        return None
    from .mystery import Mystery, Clue
    m = Mystery.__new__(Mystery)
    m.sim, m.rng = sim, sim.rng
    m.start = "case_opened"
    m.cast = {k: sim.byid(v) for k, v in d["cast"].items()}
    m.motive, m.means, m.site = d["motive"], d["means"], d["site"]
    m.event_fired = d["event_fired"]
    m.event_day = d.get("event_day", -1)
    m.template = d.get("template", "disappearance")
    m.resolved = d.get("resolved", False)
    m.prevention_claimed = d.get("prevention_claimed", False)
    m.closed_tick = d.get("closed_tick")
    m.cold = d.get("cold", False)
    m.moves = set(d.get("moves", []))
    m.fled = d.get("fled", False)
    m.worry_told = set(d.get("worry_told", []))
    from . import profiles as profiles_mod
    m.profile = profiles_mod.by_name(d.get("profile", "textbook"))
    m.solution_path = d["solution_path"]
    m.discoverable = set(d["discoverable"])
    m.player_found = set(d.get("player_found", []))
    m.clue_facts = {k: v for k, v in d.get("clue_facts", {}).items()}
    m.clues = {c["cid"]: Clue(**c) for c in d["clues"]}
    culprit = m.cast["culprit"]
    m.goal = next(g for g in culprit.goals if g.kind == "harm")
    return m


# ----------------------------------------------------------------- API
def to_state(sim):
    return {
        "version": 1,
        "seed": sim.seed, "days": sim.days, "tick": sim.tick,
        "with_mystery": sim.with_mystery, "prevent": sim.prevent,
        "next_lineage": sim.next_lineage,
        "rng_state": _rng_to(sim.rng.getstate()),
        "rng_streams": {name: _rng_to(s.getstate())
                        for name, s in sim._streams.items()},
        "log": [list(x) for x in sim.log],
        "told": sorted(sim.told),
        "told_log": [list(x) for x in sim.told_log],
        "pair_cd": [[min(k), max(k), v] for k, v in sim.pair_cd.items()],
        "logged_quarrels": sorted(sorted(k) for k in sim.logged_quarrels),
        "seed_milestones": sorted(sim.seed_milestones),
        "secret_lineages": {str(k): v for k, v in sim.secret_lineages.items()},
        "lies_told": [[t, rid, mode, asdict(v)]
                      for (t, rid, mode, v) in sim.lies_told],
        "day_stats": sim.day_stats,
        "seed_fact": asdict(sim.seed_fact) if sim.seed_fact else None,
        "seed_witness": sim.seed_witness.rid if sim.seed_witness else -1,
        "storm_until": getattr(sim, "_storm_until", -1),
        "illness_done": getattr(sim, "_illness_done", False),
        "player_crimes": sim.player_crimes,
        "crime_lineages": {str(k): v for k, v in sim.crime_lineages.items()},
        "player_framed": sim.player_framed,
        "slander_exposed": sorted(sim.slander_exposed),
        "player_arrears": sim.player_arrears,
        "player_worked": sorted(sim.player_worked),
        "player_job_day": sim.player_job_day,
        "player_fired_days": dict(sim.player_fired_days),
        "player_labored": sorted(sim.player_labored),
        "player_relief_day": sim.player_relief_day,
        "player_farmed": sorted(sim.player_farmed),
        "player_jailed": sim.player_jailed,
        "player_slain": sim.player_slain,
        "drives": {str(a): {str(b): dict(v) for b, v in tgts.items()}
                   for a, tgts in sim.drives.items()},
        "desperation": {str(a): v for a, v in sim.desperation.items()},
        "drives_mark": sim._drives_mark,
        "affairs": [dict(a) for a in sim.affairs],
        "prev_homes": {str(k): v for k, v in sim.prev_homes.items()},
        "aspire_progress": {k: list(v) for k, v in sim.aspire_progress.items()},
        "aspire_done": list(sim.aspire_done),
        "aspire_focus": sim.aspire_focus,
        "aspire_offered": list(sim.aspire_offered),
        "player_titles": list(sim.player_titles),
        "player_collection": {k: sorted(v)
                              for k, v in sim.player_collection.items()},
        "town_collection": sorted(sim.town_collection),
        "player_skills": dict(sim.player_skills),
        "civic_progress": dict(sim.civic_progress),
        "civic_done": list(sim.civic_done),
        "civic_calm": sim.civic_calm,
        "revel_revived": sim.revel_revived,
        "drama": sim.__dict__.get("_drama"),
        "threat_cd": [[a, b, d] for (a, b), d
                      in sim.__dict__.get("_threat_cd", {}).items()],
        "accusations": {str(k): v
                        for k, v in sim.__dict__.get("accusations", {}).items()},
        "bindovers": {str(k): v
                      for k, v in sim.__dict__.get("_bindovers", {}).items()},
        "player_chats": [[list(k), v] for k, v in sim.player_chats.items()],
        "gathering": list(sim.gathering) if sim.gathering else None,
        "act": sim.story_act,
        "favors": sim.favors,
        "player_dwelling": sim.player_dwelling,
        "player_comfort": sim.player_comfort,
        "player_decor": list(sim.player_decor),
        "home_items": [dict(it) for it in sim.home_items],
        "host_cd": sim.__dict__.get("_host_cd"),
        "upbringing": {str(rid): u for rid, u in sim.upbringing.items()},
        "family_legacy": sim.family_legacy,
        "last_child_day": sim.__dict__.get("_last_child_day", -999),
        "legends_known": sorted(sim.legends_known),
        "legends_laid": sorted(sim.legends_laid),
        "travel_log": list(sim.travel_log),
        "traded_abroad": sim.traded_abroad,
        "last_trip_day": sim.__dict__.get("_last_trip_day", -999),
        "player_background": sim.player_background,
        "memoir": [dict(e) for e in sim.memoir],
        "memoir_marks": sorted(sim.memoir_marks),
        "friend_milestones": {str(k): v for k, v in sim.friend_milestones.items()},
        "matches_made": [list(m) for m in sim.matches_made],
        "last_overture_day": sim.__dict__.get("_last_overture_day", -999),
        "notoriety": sim.notoriety,
        "did_wrong": sim.did_wrong,
        "notoriety_marks": sorted(sim.notoriety_marks),
        "pet": sim.pet,
        "mailbox": [dict(m) for m in sim.mailbox],
        "last_letter_day": sim.__dict__.get("_last_letter_day", -999),
        "player_garden": sim.player_garden,
        "player_plots": [dict(p) for p in sim.player_plots],
        "player_animals": [dict(a) for a in sim.player_animals],
        "player_larder": dict(sim.player_larder),
        "case_count": sim.case_count,
        "cold_cases": sim.cold_cases,
        "escalated": _escalated_to(sim),
        "newcomer_queue": [list(v) for v in sim.newcomer_queue],
        "festival_until": sim.festival_until,
        "active_venue": sim.active_venue,
        "ledger": [asdict(e) for e in sim.ledger],
        "institutions": sim.institutions,
        "places": [asdict(p) for p in sim.town.places.values()],
        "travel_speed": sim.town.travel_speed,
        "neighbor_radius": sim.town.neighbor_radius,
        "residents": [_resident_to(r) for r in sim.residents],
        "mystery": _mystery_to(sim.mystery),
    }


def _rng_to(state):
    version, internal, gauss = state
    return [version, list(internal), gauss]


def _rng_from(data):
    return (data[0], tuple(data[1]), data[2])


def from_state(state, tuning=None):
    state = unpack(state)                # a packed save reads the same
    from .sim import Sim
    from .world import TownMap
    from .tuning import Tuning
    sim = Sim(state["seed"], state["days"], tuning or Tuning(),
              with_mystery=state["with_mystery"], prevent=state["prevent"],
              skip_gen=True)
    sim.tick = state["tick"]
    sim.next_lineage = state["next_lineage"]
    sim.rng.setstate(_rng_from(state["rng_state"]))
    import random
    sim._streams = {}
    for name, st in state.get("rng_streams", {}).items():
        g = random.Random()
        g.setstate(_rng_from(st))
        sim._streams[name] = g
    sim.log = [tuple(x) for x in state["log"]]
    sim.told = {tuple(x) for x in state["told"]}
    sim.told_log = [tuple(x) for x in state["told_log"]]
    sim.pair_cd = {frozenset((a, b)): v for a, b, v in state["pair_cd"]}
    sim.logged_quarrels = {frozenset(k) for k in state["logged_quarrels"]}
    sim.seed_milestones = set(state["seed_milestones"])
    sim.secret_lineages = {int(k): v
                           for k, v in state["secret_lineages"].items()}
    sim.lies_told = [(t, rid, mode, Fact(**v))
                     for t, rid, mode, v in state["lies_told"]]
    sim.day_stats = state["day_stats"]
    if state["storm_until"] >= 0:
        sim._storm_until = state["storm_until"]
    sim._illness_done = state["illness_done"]
    sim.player_crimes = state.get("player_crimes", [])
    sim.crime_lineages = {int(k): v for k, v
                          in state.get("crime_lineages", {}).items()}
    sim.player_framed = state.get("player_framed", False)
    sim.slander_exposed = set(state.get("slander_exposed", []))
    sim.player_arrears = state.get("player_arrears", 0.0)
    sim.player_worked = set(state.get("player_worked", []))
    sim.player_job_day = state.get("player_job_day", 1)
    sim.player_fired_days = dict(state.get("player_fired_days", {}))
    sim.player_labored = set(state.get("player_labored", []))
    sim.player_relief_day = state.get("player_relief_day", -99)
    sim.player_farmed = set(state.get("player_farmed", []))
    sim.player_jailed = state.get("player_jailed")
    sim.player_slain = state.get("player_slain")
    sim.drives = {int(a): {int(b): dict(v) for b, v in tgts.items()}
                  for a, tgts in state.get("drives", {}).items()}
    sim.desperation = {int(a): v
                       for a, v in state.get("desperation", {}).items()}
    sim._drives_mark = state.get("drives_mark", 0)
    sim.affairs = [dict(a) for a in state.get("affairs", []) or []]
    sim.prev_homes = {int(k): v
                      for k, v in state.get("prev_homes", {}).items()}
    sim.aspire_progress = {k: list(v)
                           for k, v in state.get("aspire_progress", {}).items()}
    sim.aspire_done = list(state.get("aspire_done", []) or [])
    sim.aspire_focus = state.get("aspire_focus")
    sim.aspire_offered = list(state.get("aspire_offered", []) or [])
    sim.player_titles = list(state.get("player_titles", []) or [])
    pc = state.get("player_collection") or {}
    sim.player_collection = {k: set(pc.get(k, []))
                             for k in ("forage", "fish", "relic")}
    sim.town_collection = set(state.get("town_collection", []) or [])
    sim.player_skills = dict(state.get("player_skills", {}) or {})
    sim.civic_progress = dict(state.get("civic_progress", {}) or {})
    sim.civic_done = list(state.get("civic_done", []) or [])
    sim.civic_calm = float(state.get("civic_calm", 0.0) or 0.0)
    sim.revel_revived = bool(state.get("revel_revived", False))
    if state.get("drama") is not None:
        sim._drama = state["drama"]
    sim._threat_cd = {(a, b): d for a, b, d in state.get("threat_cd", [])}
    sim.accusations = {int(k): v
                       for k, v in state.get("accusations", {}).items()}
    sim._bindovers = {int(k): v
                      for k, v in state.get("bindovers", {}).items()}
    sim.player_chats = {tuple(k): v
                        for k, v in state.get("player_chats", [])}
    g = state.get("gathering")
    sim.gathering = tuple(g) if g else None
    sim.story_act = state.get("act", 1)
    sim.favors = state.get("favors", [])
    sim.player_dwelling = state.get("player_dwelling", "tavern")
    sim.player_comfort = state.get("player_comfort", 0)
    sim.player_decor = state.get("player_decor", []) or []
    sim.home_items = [dict(it) for it in state.get("home_items", []) or []]
    if state.get("host_cd") is not None:
        sim._host_cd = state["host_cd"]
    sim.upbringing = {int(rid): u
                      for rid, u in (state.get("upbringing") or {}).items()}
    sim.family_legacy = state.get("family_legacy")
    sim._last_child_day = state.get("last_child_day", -999)
    sim.legends_known = set(state.get("legends_known", []) or [])
    sim.legends_laid = set(state.get("legends_laid", []) or [])
    sim.travel_log = list(state.get("travel_log", []) or [])
    sim.traded_abroad = bool(state.get("traded_abroad", False))
    sim._last_trip_day = state.get("last_trip_day", -999)
    sim.player_background = state.get("player_background")
    sim.memoir = [dict(e) for e in state.get("memoir", []) or []]
    sim.memoir_marks = set(state.get("memoir_marks", []) or [])
    sim.friend_milestones = {int(k): v for k, v
                             in (state.get("friend_milestones") or {}).items()}
    sim.matches_made = [list(m) for m in state.get("matches_made", []) or []]
    sim._last_overture_day = state.get("last_overture_day", -999)
    sim.notoriety = float(state.get("notoriety", 0.0) or 0.0)
    sim.did_wrong = bool(state.get("did_wrong", False))
    sim.notoriety_marks = set(state.get("notoriety_marks", []) or [])
    sim.pet = state.get("pet")
    sim.mailbox = [dict(m) for m in state.get("mailbox", []) or []]
    sim._last_letter_day = state.get("last_letter_day", -999)
    sim.player_garden = state.get("player_garden")
    sim.player_plots = [dict(p) for p in state.get("player_plots", []) or []]
    sim.player_animals = [dict(a) for a in state.get("player_animals", []) or []]
    sim.player_larder = dict(state.get("player_larder", {}) or {})
    sim.case_count = state.get("case_count", 1)
    sim.cold_cases = state.get("cold_cases", [])
    # plots.py's never-twice ledger (older saves didn't keep it)
    if "escalated" in state:
        sim.escalated = {tuple(x) if isinstance(x, list) else x
                         for x in state["escalated"]}
    sim.newcomer_queue = [tuple(v) for v in state.get("newcomer_queue", []) or []]
    sim.festival_until = state.get("festival_until", -1)
    sim.active_venue = state.get("active_venue")
    sim.ledger = [LifeEvent(**e) for e in state["ledger"]]
    sim.institutions = state["institutions"]
    town = TownMap(state["travel_speed"], state["neighbor_radius"])
    for p in state["places"]:
        p = dict(p)
        p["memories"] = [tuple(m) for m in p["memories"]]
        town.add(Place(**p))
    town.build_roads()               # deterministic from place coordinates
    sim.town = town
    sim.residents = [_resident_from(d) for d in state["residents"]]
    sim.seed_fact = _fact_or_none(state["seed_fact"])
    sim.seed_witness = sim.byid(state["seed_witness"]) \
        if state["seed_witness"] >= 0 else None
    sim.mystery = _mystery_from(state["mystery"], sim)
    return sim


def save(sim, path):
    with open(path, "w") as f:
        json.dump(to_state(sim), f, default=_json_default)


def load(path, tuning=None):
    with open(path) as f:
        return from_state(json.load(f), tuning)


# ------------------------------------------------------- compact save format
# to_state() stays the plain, diffable form. pack() is a lossless re-encoding
# for writing it somewhere small (the browser's ~5 MB of localStorage): the
# same rumor is held by many villagers (and often logged as a lie), so facts
# go into one de-duplicated table that residents reference by index; facts,
# sightings and relationships are written as rows in a declared field order
# instead of repeating their keys; the sorted "told" triples are
# delta-encoded. About a third smaller compressed, and the growth per
# in-game day roughly halves. unpack(pack(s)) == s (as JSON).
def _fields(cls):
    from dataclasses import fields
    return [f.name for f in fields(cls)]


def pack(state):
    from .core import Fact as _F, Sighting as _S, Rel as _R
    FF, SF, RF = _fields(_F), _fields(_S), _fields(_R)
    table, index = [], {}

    def ref(d):
        row = [d[f] for f in FF]
        try:
            key = tuple((x.__class__, x) for x in row)   # 1 vs 1.0 vs True
            hash(key)
        except TypeError:                # a field that isn't a plain scalar
            key = json.dumps(row, separators=(",", ":"),
                             default=_json_default)
        i = index.get(key)
        if i is None:
            i = index[key] = len(table)
            table.append(row)
        return i

    out = dict(state)
    res = []
    for r in state["residents"]:
        r = dict(r)
        r["knows"] = [[int(k), ref(v)] for k, v in r["knows"].items()]
        r["sightings"] = [[s[f] for f in SF] for s in r["sightings"]]
        r["rels"] = [[int(k)] + [v[f] for f in RF] for k, v in r["rels"].items()]
        res.append(r)
    out["residents"] = res
    out["lies_told"] = [[t, rid, mode, ref(v)]
                        for t, rid, mode, v in state["lies_told"]]
    told = [list(x) for x in state["told"]]
    if all(isinstance(a, int) for x in told for a in x):
        prev, enc = [0, 0, 0], []
        for x in told:
            enc.append([a - b for a, b in zip(x, prev)])
            prev = x
        out["told"] = enc
        out["told_delta"] = True
    out["facts"] = table
    out["packed"] = {"v": 1, "fact": FF, "sighting": SF, "rel": RF}
    return out


def unpack(state):
    if "packed" not in state:
        return state                     # already the plain form
    meta = state["packed"]
    FF, SF, RF = meta["fact"], meta["sighting"], meta["rel"]
    facts = [dict(zip(FF, row)) for row in state["facts"]]
    out = {k: v for k, v in state.items()
           if k not in ("packed", "facts", "told_delta")}
    res = []
    for r in state["residents"]:
        r = dict(r)
        r["knows"] = {str(k): dict(facts[i]) for k, i in r["knows"]}
        r["sightings"] = [dict(zip(SF, row)) for row in r["sightings"]]
        r["rels"] = {str(row[0]): dict(zip(RF, row[1:])) for row in r["rels"]}
        res.append(r)
    out["residents"] = res
    out["lies_told"] = [[t, rid, mode, dict(facts[i])]
                        for t, rid, mode, i in state["lies_told"]]
    if state.get("told_delta"):
        prev, dec = [0, 0, 0], []
        for x in state["told"]:
            prev = [a + b for a, b in zip(x, prev)]
            dec.append(prev)
        out["told"] = dec
    return out
