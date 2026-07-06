#!/usr/bin/env python3
"""
Hollow Hearth — suspicion & counter-surveillance
================================================
Anyone with something to hide (a covert goal, a guilty secret) tracks a
suspicion level. It rises when the same face keeps turning up wherever they
go (tail detection over the Sighting buffer), when rumors about their secret
circulate, and when they're confronted. It decays over quiet days.

Effects, in escalating order (thresholds are dials):
  guarded   -> they clam up in conversation (rumor.maybe_share reads this)
  perturbed -> covert goal steps get postponed / routines break (goals.candidate)
  counter   -> the cunning start seeding disinformation about themselves

The other side of the coin: WATCHERS. A resident who has accumulated dramatic
rumors about someone may start shadowing them (the constable especially).
Their presence produces the sightings that trip tail detection — the whole
cat-and-mouse loop closes with no scripting.
"""

from .core import (first, clamp, drama, is_night, day_of, TICKS_PER_HOUR,
                  TICKS_PER_DAY)
from . import rumor


# ============================================================= tail detection
def _intimate(r, oid):
    rel = r.rels.get(oid)
    return rel is not None and rel.bond in ("family", "partner")


def detect_tails(sim, r):
    """Same face, several odd places, short window -> someone is following me."""
    tn = sim.tuning.suspicion
    window = tn.tail_window_hours * TICKS_PER_HOUR
    cutoff = sim.tick - window
    odd_by_who, hub_by_who = {}, {}
    for s in r.sightings:
        if s.tick < cutoff:
            continue
        o = sim.byid(s.who)
        if o is None or _intimate(r, s.who):
            continue
        # seeing someone at their own workplace or home is no anomaly
        if s.where in (o.workplace, o.home):
            continue
        p = sim.town.places.get(s.where)
        if p is not None and ("busy" in p.tags or "drink" in p.tags):
            hub_by_who.setdefault(s.who, set()).add(s.where)
        else:
            odd_by_who.setdefault(s.who, set()).add(s.where)
    for who in set(odd_by_who) | set(hub_by_who):
        odd = odd_by_who.get(who, set())
        hubs = hub_by_who.get(who, set())
        # everyone drifts through the busy hubs; those count for at most one.
        # a real tail turns up in the odd corners of your day.
        score = len(odd) + min(1, len(hubs))
        if odd and score >= tn.tail_places_min and who not in r.wary_of:
            r.wary_of.add(who)
            r.suspicion = clamp(r.suspicion + tn.tail_gain)
            o = sim.byid(who)
            sim.chron("suspicion",
                      f"{first(r)} keeps glimpsing {first(o)} wherever they "
                      f"go — the feeling of being watched settles in.")


# ================================================================== watchers
def _alarming_facts(sim, watcher, about_rid):
    tn = sim.tuning.suspicion
    return [f for f in watcher.knows.values()
            if f.subject_rid == about_rid
            and (drama(f) >= tn.watch_drama_min
                 or f.juiciness >= tn.alarm_juiciness)]


def renew_vigils(sim):
    """Once a day, the alarmed decide whether to keep an eye on a suspect.
    A vigil is a committed campaign (a day or two of shadowing), not a whim —
    that persistence is what makes tails detectable and covert steps risky."""
    tn = sim.tuning.suspicion
    for r in sim.residents:
        if not r.alive or r.is_player:
            continue
        if r.vigil and sim.tick <= r.vigil[1]:
            continue                     # already on watch
        r.vigil = None
        if not (r.role == "constable" or r.has("curious")):
            continue
        best = None
        for o in sim.residents:
            if o is r or not o.alive:
                continue
            n = len(_alarming_facts(sim, r, o.rid))
            if n >= (1 if sim.prevent else tn.watch_facts_min) \
                    and (best is None or n > best[0]):
                best = (n, o.rid)
        if best is None:
            continue
        committed = sim.prevent or sim.rng.random() < (
            tn.constable_vigilance if r.role == "constable"
            else tn.base_vigilance)
        if committed:
            r.vigil = (best[1], sim.tick + 2 * TICKS_PER_DAY)
            o = sim.byid(best[1])
            sim.chron("suspicion",
                      f"{first(r)} has heard enough about {first(o)} to start "
                      f"keeping a quiet eye on them.")


def watch_candidate(sim, r):
    """Should r spend this stretch shadowing their suspect? -> (score, place, target)"""
    tn = sim.tuning.suspicion
    if not r.vigil or sim.tick > r.vigil[1]:
        return None
    o = sim.byid(r.vigil[0])
    if o is None or not o.alive or o.action == "sleep":
        return None
    loc = sim.town.places.get(o.location)
    if loc is None or not loc.can_admit(r, sim.town):
        return None
    score = tn.watch_weight
    if r.role == "constable":
        score += tn.constable_watch_bonus
    if is_night(sim.tick):
        # a suspect awake and abroad after dark: worth losing sleep over
        score += tn.night_watch_bonus
    if sim.prevent:
        score *= tn.vigilant_mult
    return (score, o.location, o.rid)


def maybe_warn(sim):
    """A watcher who can link a threat to a target quietly warns the target.
    `--prevent` sharpens this reflex — but only in a headless town. When a
    player is playing, warning the endangered is THEIR lever to pull; the
    town's own watchers stay at their natural vigilance."""
    tn = sim.tuning.suspicion
    vigilant = sim.prevent and not any(
        r.is_player and r.alive for r in sim.residents)
    for w in sim.residents:
        if not w.alive:
            continue
        if not (w.role == "constable"
                or (vigilant and w.has("curious"))):
            continue
        threats = {}
        for f in w.knows.values():
            if f.subject_rid >= 0 and (drama(f) >= tn.watch_drama_min
                                       or f.juiciness >= tn.alarm_juiciness):
                threats.setdefault(f.subject_rid, []).append(f)
        for who, facts in threats.items():
            if len(facts) < (1 if vigilant else tn.warn_facts_min):
                continue
            if not vigilant and sim.rng.random() > tn.base_vigilance:
                continue
            # who seems to be in this person's way? the most-named object
            targets = [f.object_rid for f in facts if f.object_rid >= 0]
            if not targets:
                continue
            victim = sim.byid(max(set(targets), key=targets.count))
            suspect = sim.byid(who)
            if victim is None or not victim.alive or victim.warned:
                continue
            victim.warned = True
            victim.warned_by = w.rid
            sim.chron("suspicion",
                      f"{first(w)} takes {first(victim)} aside and quietly "
                      f"warns them: be careful around {first(suspect)}, and "
                      f"stay among folk after dark.")
            sim.record("care", w, victim,
                       f"{first(w)} warned {first(victim)} of danger.")


# =============================================================== daily upkeep
def daily(sim):
    tn = sim.tuning.suspicion
    for r in sim.residents:
        if not r.alive:
            continue
        if r.covert_business():
            detect_tails(sim, r)
        r.suspicion = clamp(r.suspicion - tn.daily_decay)
        # the cornered and cunning muddy the waters about themselves
        if (r.suspicion > tn.counter_threshold and r.covert_business()
                and r.has("cunning")
                and sim.rng.random() < tn.counter_disinfo_chance):
            listeners = [o for o in sim.residents
                         if o.alive and o is not r
                         and r.rel(o.rid).affinity > 0][:3]
            if listeners:
                rumor.fabricate_alibi(sim, r, listeners)
    renew_vigils(sim)
    maybe_warn(sim)
