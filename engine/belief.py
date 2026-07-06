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
from .core import first, clamp, clampi, day_of, TICKS_PER_DAY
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


def _accusation(sim, suspect_rid):
    return sim.__dict__.get("accusations", {}).get(suspect_rid, 0.0)


def belief_of(sim, observer, suspect_rid):
    """observer's belief in [0..1] that suspect is behind the menace — from the
    threatening traces they hold, plus the weight of any public accusation the
    town is chewing on."""
    facts = _menace_facts(observer, suspect_rid)
    bt = sim.tuning.belief
    acc = _accusation(sim, suspect_rid) * bt.accusation_pull
    if not facts and acc <= 0:
        return 0.0
    total = sum(sev * f.fidelity * (0.5 + 0.5 * f.juiciness)
                for f, sev in facts) + acc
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


def _town_menace_severity(sim, suspect_rid):
    """Total menacing-trace weight the town holds about a suspect — the ground
    an accusation stands on (or doesn't)."""
    seen = set()
    total = 0.0
    for o in sim.residents:
        if not o.alive:
            continue
        for f, sev in _menace_facts(o, suspect_rid):
            if f.lineage not in seen:          # count each distinct trace once
                seen.add(f.lineage)
                total += sev * f.fidelity
    return total


def public_accuse(sim, accuser, suspect):
    """Accuse as a PUBLIC SPEECH ACT — the player stakes their reputation to
    shift what the town believes. No verdict screen: the accusation's weight
    feeds every resident's belief (so the constable's action thresholds may now
    trip), but it only 'lands' on ground that real menace-traces support. Cry
    wolf and your own standing pays, and the wronged party earns a grudge that
    can itself grow into something. Returns a result dict."""
    from . import drives
    from .threat import _arc
    bt = sim.tuning.belief
    town_sev = _town_menace_severity(sim, suspect.rid)
    grounded = _arc(suspect) is not None or town_sev >= bt.accuse_grounding_min
    weight = clamp(accuser.standing() / 100.0)      # your word is worth your name
    accs = sim.__dict__.setdefault("accusations", {})
    accs[suspect.rid] = accs.get(suspect.rid, 0.0) + weight
    con = constable(sim)
    if grounded:
        accuser.reputation = clampi(accuser.reputation + bt.true_accuse_credit)
        if con is not None and _arc(suspect) is not None:
            con.vigil = (suspect.rid, sim.tick + 2 * TICKS_PER_DAY)
        sim.chron("suspicion",
                  f"{first(accuser)} names {first(suspect)} before the town — "
                  f"and there is enough already whispered to make it stick in "
                  f"folk's minds. Eyes turn.")
    else:
        accuser.reputation = clampi(accuser.reputation - bt.false_accuse_penalty)
        suspect.rel(accuser.rid).affinity = clampi(
            suspect.rel(accuser.rid).affinity - 15)
        ds = drives._ds(sim, suspect.rid, accuser.rid)   # the wronged resent it
        ds["grievance"] = clamp(ds["grievance"] + bt.false_accuse_grievance)
        sim.chron("suspicion",
                  f"{first(accuser)} points at {first(suspect)} with nothing to "
                  f"show for it. The town mutters — not at the accused, but at "
                  f"the accuser. {first(suspect)} will not forget it.")
    return {"grounded": grounded, "town_severity": round(town_sev, 2),
            "belief": belief_of(sim, con, suspect.rid) if con else 0.0,
            "conviction": town_conviction(sim, suspect.rid)}


# ------------------------------------------------------------------- daily
def daily(sim):
    bt = sim.tuning.belief
    if not bt.enabled:
        return
    # a public accusation is a thing of the moment; it fades day by day
    accs = sim.__dict__.get("accusations")
    if accs:
        for k in list(accs):
            accs[k] *= bt.accusation_decay
            if accs[k] < 0.05:
                del accs[k]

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
            # the town has seen enough: the constable steps in.
            arc.state = "done"
            victim.warned = True
            sim.__dict__.setdefault("_threat_cd", {})[(a.rid, arc.target)] = \
                day_of(sim.tick)
            who = "you" if victim.is_player else first(victim)
            bo = sim.__dict__.setdefault("_bindovers", {})
            bo[a.rid] = bo.get(a.rid, 0) + 1
            if bo[a.rid] >= bt.bindover_limit:
                # a repeat offender: bound over before and back at it — removed.
                director.note_outcome(sim, arc, "removed")
                a.alive = False
                a.location = "— taken —"
                ct = sim.tuning.campaign
                sim.newcomer_due = (sim.tick + ct.newcomer_delay_days
                                    * TICKS_PER_DAY, a.role, a.workplace)
                sim.record("disappearance", a, con,
                           f"{first(a)} — bound over once already and found "
                           f"circling {who} again — is taken to the assizes. "
                           f"The valley will not give a second warning.")
            else:
                director.note_outcome(sim, arc, "prevented")
                sim.chron("event", f"{first(con)} takes {first(a)} in hand over "
                                   f"{who} — bound over and watched. The menace "
                                   f"is checked before it could come to its worst.")
        elif b >= bt.watch_threshold:
            con.vigil = (a.rid, sim.tick + 2 * TICKS_PER_DAY)
            if b >= bt.warn_threshold and not victim.warned:
                victim.warned = True
                who = "you" if victim.is_player else first(victim)
                sim.chron("suspicion",
                          f"{first(con)} has a quiet word with {who}: mind "
                          f"{first(a)}, and keep among folk after dark.")
