#!/usr/bin/env python3
"""
Hollow Hearth — belief & social conviction (Phase 1b)
=====================================================
The resolution is social, not a verdict screen. As a threat climbs the ladder
it leaves traces in the rumor net (threat.py); here, every resident forms a
BELIEF that a particular neighbour is "the one behind it," built from the
threatening facts they hold — weighted by how reliable each is, and coloured by
who they are to the suspect (kin disbelieve; enemies over-believe).

The constable holds the belief that matters most, and acts on it the same way
they build a case against the player (justice.py), now generalised to anyone:

  watch_threshold  → keep a quiet eye (a committed vigil)
  warn_threshold   → take the quarry aside and warn them
  act_threshold    → step in and CHECK the menace (the arc is stopped —
                     "prevented"), or enough of the town is convinced to force it

So an escalating stalker can be halted by the valley coming to believe, before
the ladder reaches its top — and the same machinery protects the player when
the menace is aimed at them. The player's own `report` feeds the constable's
belief directly (it transfers the facts), making it the honest lever.
"""
from .core import first, clamp, day_of, TICKS_PER_DAY
from . import director

# menacing verbs, and how damning each is as testimony (loitering is not a
# hanging matter; a threat, or coming to blows, is another thing entirely)
MENACE_SEVERITY = {"loitering": 0.35, "lurking": 0.6,
                   "threatening": 1.0, "came to blows": 1.0}


def _menace_facts(observer, suspect_rid):
    out = []
    for f in observer.knows.values():
        if f.subject_rid != suspect_rid:
            continue
        sev = next((s for v, s in MENACE_SEVERITY.items() if v in f.verb), 0.0)
        if sev:
            out.append((f, sev))
    return out


def belief_of(sim, observer, suspect_rid):
    """observer's belief in [0..1] that suspect is behind the menace."""
    facts = _menace_facts(observer, suspect_rid)
    if not facts:
        return 0.0
    bt = sim.tuning.belief
    total = sum(sev * f.fidelity * (0.5 + 0.5 * f.juiciness) for f, sev in facts)
    b = total / (total + bt.half_evidence)     # saturating
    rel = observer.rel(suspect_rid)
    if rel.bond in ("family", "partner"):
        b *= bt.kin_discount
    elif rel.bond in ("enemy", "rival"):
        b = min(1.0, b * bt.foe_credulity)
    return clamp(b)


def constable(sim):
    return next((r for r in sim.residents
                 if r.role == "constable" and r.alive), None)


def town_conviction(sim, suspect_rid):
    """How many residents are convinced enough to count against the suspect."""
    bt = sim.tuning.belief
    return sum(1 for o in sim.residents
               if o.alive and o.rid != suspect_rid and not o.is_player
               and belief_of(sim, o, suspect_rid) >= bt.believer_min)


# ------------------------------------------------------------------- daily
def daily(sim):
    bt = sim.tuning.belief
    if not bt.enabled:
        return
    con = constable(sim)
    if con is None:
        return
    from .threat import _arc
    for a in sim.residents:
        if not a.alive or a.is_player or a is con:
            continue
        arc = _arc(a)
        if arc is None:
            continue
        victim = sim.byid(arc.target)
        if victim is None:
            continue
        b = belief_of(sim, con, a.rid)
        convinced = town_conviction(sim, a.rid)
        tier = arc.data.get("tier", 0)

        # you don't bind a neighbour over for loitering: the constable only
        # STEPS IN once belief is strong AND real menace has shown itself.
        if (b >= bt.act_threshold and tier >= bt.act_min_tier) \
                or convinced >= bt.town_min:
            # the town has seen enough: the constable checks the menace
            arc.state = "done"
            victim.warned = True
            director.note_outcome(sim, arc, "prevented")
            sim.__dict__.setdefault("_threat_cd", {})[(a.rid, arc.target)] = \
                day_of(sim.tick)
            who = "you" if victim.is_player else first(victim)
            sim.chron("event", f"{first(con)} takes {first(a)} in hand over "
                               f"{who} — bound over and watched. The menace is "
                               f"checked before it could come to its worst.")
        elif b >= bt.watch_threshold:
            con.vigil = (a.rid, sim.tick + 2 * TICKS_PER_DAY)
            if b >= bt.warn_threshold and not victim.warned:
                victim.warned = True
                who = "you" if victim.is_player else first(victim)
                sim.chron("suspicion",
                          f"{first(con)} has a quiet word with {who}: mind "
                          f"{first(a)}, and keep among folk after dark.")
