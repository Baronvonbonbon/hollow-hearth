#!/usr/bin/env python3
"""
Hollow Hearth — venues & events (Phase 1d)
==========================================
The town keeps a social calendar. Recurring gatherings — cards night at the
Tavern, the Sunday choir, a dance, the grange supper — pull the right folk to a
place at an hour, and while a gathering is on, meetings there are FLAVOURED by
what everyone's doing: the choir and the supper warm people to each other; a
dance kindles attraction; the card table swings coin and can sour into rivalry.
So this is where relationships form and drama surfaces in public — the room
where a feud finally boils over, or two people first dance.

It rides the existing machinery: a gathering is a timed pull on the utility AI
(like a festival), and its flavour hooks the interaction matrix. Attending lays
a small cheer memory (1c), so a good night out lifts the mood. The player can
`join` whatever is on.

State: sim.active_venue = {name, place, activity, draw, until} | None (snapshotted).
"""
from .core import first, clamp, clampi, weekday_of, hour_of, minute_of, \
    TICKS_PER_HOUR
from . import events as events_mod

# weekly rota. activity ∈ {cards, choir, dance, market, club}; draw is the
# trait/kind the gathering is *for* ("all" = everyone feels the pull a little).
SCHEDULE = [
    {"name": "cards night", "place": "the Tavern", "weekday": "Fri",
     "hour": 19, "hours": 3, "activity": "cards", "draw": "greedy",
     "blurb": "Cards night at the Tavern — coin on the table and eyes across it."},
    {"name": "the choir", "place": "the Church", "weekday": "Sun",
     "hour": 17, "hours": 2, "activity": "choir", "draw": "devout",
     "blurb": "The choir gathers at the Church; voices carry out over the lane."},
    {"name": "the dance", "place": "the Market Square", "weekday": "Wed",
     "hour": 19, "hours": 3, "activity": "dance", "draw": "sociable",
     "blurb": "A dance in the square — a fiddle, a lantern or two, and the young out in their best."},
    {"name": "the grange supper", "place": "the Tavern", "weekday": "Tue",
     "hour": 18, "hours": 2, "activity": "club", "draw": "all",
     "blurb": "The grange sups together at the Tavern — trade talk and long tables."},
]


def active(sim):
    return getattr(sim, "active_venue", None)


# ------------------------------------------------------------------ scheduling
def tick(sim):
    """Open a scheduled gathering on its hour; close it when its time is up."""
    vt = sim.tuning.venues
    if not vt.enabled:
        return
    av = active(sim)
    if av and sim.tick >= av["until"]:
        sim.active_venue = None
        av = None
    if av or minute_of(sim.tick) != 0:
        return
    wd, h = weekday_of(sim.tick), hour_of(sim.tick)
    for g in SCHEDULE:
        if g["weekday"] == wd and g["hour"] == h \
                and g["place"] in sim.town.places:
            sim.active_venue = {"name": g["name"], "place": g["place"],
                                "activity": g["activity"], "draw": g["draw"],
                                "until": sim.tick + g["hours"] * TICKS_PER_HOUR}
            sim.chron("event", g["blurb"])
            sim.events.emit(events_mod.Event(
                tick=sim.tick, kind="venue.open", place=g["place"],
                text=g["blurb"], visibility=events_mod.PUBLIC,
                data={"activity": g["activity"], "name": g["name"]}))
            return


def attendance_pull(sim, r):
    """(score, place) if r is drawn to the gathering that's on, else None.
    Read by sim.choose_action as a socialize candidate."""
    av = active(sim)
    if av is None:
        return None
    vt = sim.tuning.venues
    p = sim.town.places.get(av["place"])
    if not p or not p.can_admit(r, sim.town):
        return None
    pull = vt.base_pull
    if av["draw"] == "all":
        pull += vt.draw_bonus * 0.5
    elif r.has(av["draw"]):
        pull += vt.draw_bonus
    pull += vt.sociable_bonus if r.has("sociable") else 0.0
    pull -= vt.solitary_penalty if r.has("solitary") else 0.0
    m = r.mood or {}
    pull -= (m.get("gloom", 0.0) + m.get("fear", 0.0)) * vt.mood_damp
    return (pull, av["place"]) if pull > 0 else None


# ------------------------------------------------------------------- flavour
def flavour(sim, a, b, place):
    """Called from sim.interact: colour a meeting that happens AT the active
    gathering by what the room is doing. This is where the public drama lives."""
    av = active(sim)
    if av is None or place != av["place"]:
        return
    from . import moods
    vt, act = sim.tuning.venues, av["activity"]

    def warm(x, y, aff, tr=0.0):
        x.rel(y.rid).affinity = clampi(x.rel(y.rid).affinity + aff)
        if tr:
            x.rel(y.rid).trust = clampi(x.rel(y.rid).trust + tr)

    if act in ("choir", "club"):
        # a shared evening warms people (the club warms colleagues most)
        bump = vt.bond_affinity * (1.3 if act == "club"
                                   and a.faction == b.faction else 1.0)
        warm(a, b, bump, vt.bond_trust)
        warm(b, a, bump, vt.bond_trust)
        moods.remember(sim, a, "cheer", vt.cheer_memory,
                       f"a good evening at {av['name']}", [b.rid])
    elif act == "dance":
        for x, y in ((a, b), (b, a)):
            if x.rel(y.rid).bond not in ("family",):
                x.rel(y.rid).attraction = clampi(
                    x.rel(y.rid).attraction + vt.dance_attraction, 0, 100)
        moods.remember(sim, a, "cheer", vt.cheer_memory,
                       f"a turn about the floor at {av['name']}", [b.rid])
    elif act == "cards":
        # coin changes hands; a bad night can sour a friendship into rivalry
        winner, loser = (a, b) if sim.stream("venues").random() < 0.5 else (b, a)
        stake = min(vt.cards_stake, max(0.0, loser.wealth))
        loser.wealth -= stake
        winner.wealth += stake
        moods.remember(sim, winner, "cheer", vt.cheer_memory * 0.8,
                       f"a good hand at {av['name']}", [loser.rid])
        if sim.stream("venues").random() < vt.cards_sour:
            warm(loser, winner, -vt.bond_affinity)
            moods.remember(sim, loser, "anger", vt.cheer_memory,
                           f"lost coin — and temper — over cards to "
                           f"{first(winner)}", [winner.rid])
    # market: nothing extra; the rumor flow in interact() already thrives here

    if sim.stream("venues").random() < vt.drama_chance:
        _public_moment(sim, a, b, av)


def _public_moment(sim, a, b, av):
    """Occasionally a gathering throws a line worth remembering."""
    rel = a.rel(b.rid)
    if rel.affinity < -20:
        sim.chron("event", f"Words were had between {first(a)} and {first(b)} "
                           f"at {av['name']} — the room went quiet.")
    elif rel.attraction > 45 and av["activity"] == "dance":
        sim.chron("event", f"{first(a)} and {first(b)} danced every dance at "
                           f"{av['name']}; the town noted it.")
    sim.town.remember(av["place"], sim.tick,
                      f"{av['name']} was held here")
