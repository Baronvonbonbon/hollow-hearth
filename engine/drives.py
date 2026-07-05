#!/usr/bin/env python3
"""
Hollow Hearth — drives: the psychology under emergent threat (Phase 1b)
=======================================================================
The scripted 4-step crime is gone. In its place, every resident carries
continuous psychological pressure toward the people in their life:

  grievance   resentment — grows from enmity and fresh wounds, fades slowly
  obsession   fixation — romantic/possessive, rises and fades slowest of all
  desperation actor-scoped — poverty, debt, disgrace; it DISINHIBITS

Against pressure stands **inhibition**: standing to lose, family ties, a
timid or devout temperament, and the fear of being watched. When pressure
toward someone clears inhibition, the actor begins to climb the threat ladder
(threat.py). Nothing here is authored per-NPC; it is read off the living
relationship graph, so the stalker, the obsessive, and the vengeful emerge
from ordinary life-sim events — and any of them can fixate on the player.

State lives on the sim (snapshotted):
  sim.drives[a_rid][b_rid] = {"grievance": f, "obsession": f}
  sim.desperation[a_rid]   = f
"""
from .core import clamp, first

# fresh negative life-events that jolt grievance toward whoever they wounded
WOUND_KINDS = ("betrayal", "slight", "feud", "sabotage", "theft",
               "poisoning", "blackmail", "disappearance")

# temperament shifts inhibition (restraint). Not tuning dials: these are
# character, and kept in code so the tuning surface stays flat/serializable.
TRAIT_INHIBITION = {
    "timid": +0.20, "devout": +0.15, "solitary": +0.05, "generous": +0.05,
    "proud": -0.05, "greedy": -0.08, "cunning": -0.10, "hot_tempered": -0.18,
}


def _ds(sim, a_rid, b_rid):
    return sim.drives.setdefault(a_rid, {}).setdefault(
        b_rid, {"grievance": 0.0, "obsession": 0.0})


def desperation(sim, a):
    return sim.desperation.get(a.rid, 0.0)


def inhibition(sim, a):
    """How much this actor holds back — [0..~1.2]. Higher = safer to be near."""
    dt = sim.tuning.drives
    inh = dt.inhibition_base
    inh += a.standing() / 100.0 * dt.inhibition_standing
    if any(r.bond in ("partner", "family") and sim.byid(oid) and sim.byid(oid).alive
           for oid, r in a.rels.items()):
        inh += dt.inhibition_ties
    for t in a.traits:
        inh += TRAIT_INHIBITION.get(t, 0.0)
    inh += a.suspicion * dt.inhibition_fear
    inh -= desperation(sim, a) * dt.desperation_disinhibits
    # mood (phase 1c): a hot temper of the moment lowers the guard; fright
    # raises it. Anger is how an old wound, kept warm as memory, disinhibits.
    mt = sim.tuning.mood
    mood = a.mood or {}
    inh -= mood.get("anger", 0.0) * mt.anger_disinhibits
    inh += mood.get("fear", 0.0) * mt.fear_inhibits
    return clamp(inh, 0.0, 1.5)


def pressure(sim, a_rid, b_rid):
    """The drive to act against b, net of nothing — compared to inhibition
    by the threat ladder. max(grievance, obsession) + a slice of desperation."""
    st = sim.drives.get(a_rid, {}).get(b_rid)
    if not st:
        return 0.0
    dt = sim.tuning.drives
    base = max(st["grievance"], st["obsession"])
    return clamp(base + sim.desperation.get(a_rid, 0.0) * dt.desperation_pressure)


def dominant_kind(sim, a_rid, b_rid):
    st = sim.drives.get(a_rid, {}).get(b_rid, {})
    return "obsession" if st.get("obsession", 0) >= st.get("grievance", 0) \
        else "grievance"


# ---------------------------------------------------------------- daily update
def daily(sim):
    """Advance every actor's drives from the current relationship graph and
    any fresh wounds since the last pass. Cheap: O(residents × relations)."""
    dt = sim.tuning.drives
    if not hasattr(sim, "drives"):
        sim.drives, sim.desperation = {}, {}

    # 1) fresh wounds jolt grievance toward whoever they actually hurt —
    #    routed by negative affinity, so ledger arg-order doesn't matter.
    mark = getattr(sim, "_drives_mark", 0)
    for e in sim.ledger[mark:]:
        if e.kind not in WOUND_KINDS or e.a < 0 or e.b < 0:
            continue
        for x, y in ((e.a, e.b), (e.b, e.a)):
            xr = sim.byid(x)
            if not xr or not xr.alive:
                continue
            neg = max(0.0, -xr.rel(y).affinity) / 100.0
            if neg > 0:
                st = _ds(sim, x, y)
                st["grievance"] = clamp(st["grievance"] + dt.wound_spike * neg)
    sim._drives_mark = len(sim.ledger)

    # 2) relationship-driven grievance/obsession + actor desperation
    for a in sim.residents:
        if not a.alive or a.is_player:
            continue                     # the player's own drives aren't AI'd
        # desperation (actor scope)
        desp_t = 0.0
        if a.wealth < dt.desperation_wealth:
            desp_t += dt.desperation_broke
        if a.standing() < dt.low_standing:
            desp_t += dt.desperation_shame
        if any(g.state == "active" and g.kind in ("repay_debt", "blackmail")
               for g in a.goals):
            desp_t += dt.desperation_debt
        d0 = sim.desperation.get(a.rid, 0.0)
        rate = dt.desperation_gain if desp_t > d0 else dt.desperation_decay
        sim.desperation[a.rid] = clamp(d0 + (desp_t - d0) * rate)

        spoken_a = any(r.bond == "partner" for r in a.rels.values())
        for bid, rel in list(a.rels.items()):
            b = sim.byid(bid)
            if not b or not b.alive or b is a:
                continue
            st = _ds(sim, a.rid, bid)
            # grievance target from bond + dislike
            gt = 0.0
            if rel.bond == "enemy":
                gt += dt.grievance_enemy
            elif rel.bond == "rival":
                gt += dt.grievance_rival
            gt += max(0.0, -rel.affinity) / 100.0 * dt.grievance_affinity
            gt = clamp(gt)
            g0 = st["grievance"]
            r_ = dt.grievance_gain if gt > g0 else dt.grievance_decay
            st["grievance"] = clamp(g0 + (gt - g0) * r_)
            # obsession target from attraction (forbidden or unrequited) + proximity
            ot = 0.0
            if rel.attraction > dt.attraction_min:
                reciprocal = b.rel(a.rid).attraction
                spoken = spoken_a or any(r.bond == "partner"
                                         for r in b.rels.values())
                if spoken or reciprocal < dt.attraction_min:
                    ot = rel.attraction / 100.0 * dt.obsession_attraction
            near = sum(1 for s in a.sightings if getattr(s, "who", -1) == bid)
            ot = clamp(ot + min(dt.obsession_prox_cap, near * dt.obsession_prox))
            o0 = st["obsession"]
            r_ = dt.obsession_gain if ot > o0 else dt.obsession_decay
            st["obsession"] = clamp(o0 + (ot - o0) * r_)


def top_pressures(sim, min_pressure=0.0):
    """(a_rid, b_rid, pressure) sorted desc — the town's live tensions.
    Used by the threat ladder and the pacing director."""
    out = []
    for a_rid, targets in sim.drives.items():
        for b_rid in targets:
            p = pressure(sim, a_rid, b_rid)
            if p >= min_pressure:
                out.append((a_rid, b_rid, p))
    out.sort(key=lambda t: -t[2])
    return out
