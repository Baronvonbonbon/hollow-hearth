#!/usr/bin/env python3
"""
Hollow Hearth — the plot ladder
===============================
Plots from mundane to lethal, all riding the same Goal/Step machinery as the
mystery's crime (goals.py). Tiers:

  0  rumor_campaign  ruin a rival's name with deliberate lies
  1  blackmail       extort someone whose secret you hold (cast dynamically —
                     it needs a secret to exist first)
  2  sabotage        wreck a rival's trade in the night (an unattributed
                     whodunit: the town knows THAT, not WHO)
  3  harm            the Disappearance plan (mystery.py / goals.make_dark_goal)

Mundane plots are the honest red herrings: the figure abroad at midnight may
be a saboteur, a blackmailer, a lover — or the killer.

ESCALATION: plots spawn plots. A betrayal breeds a rumor campaign; a public
humiliation breeds sabotage; a blackmail victim bled dry turns on the
blackmailer with real harm. The sim writes its own multi-act stories.
(Escalated harms are emergent drama; the authored, solvability-proven case
remains the one the mystery layer casts.)
"""

from .core import Goal, Step, first, clamp, clampi, day_of, drama, TICKS_PER_DAY, TICKS_PER_HOUR
from . import goals as goals_mod
from . import rumor

TIERS = {"rumor_campaign": 0, "blackmail": 1, "sabotage": 2, "harm": 3}


def _dark_load(r):
    return sum(1 for g in r.goals
               if g.state == "active" and g.kind in TIERS and TIERS[g.kind] > 0)


def _slots(sim, r):
    return (r.alive and not r.is_player
            and _dark_load(r) < sim.tuning.plots.max_dark_per_person)


# ============================================================== worldgen casts
def assign_plots(sim):
    """Seed tier-0 and tier-2 plots from the generated social fabric.
    (Blackmail and escalations arrive dynamically, during play.)"""
    tn = sim.tuning.plots
    # tier 0: a fierce or cunning soul sets out to ruin an enemy's name
    haters = [(a, oid) for a in sim.residents
              for oid, rel in a.rels.items()
              if rel.bond in ("rival", "enemy")
              and (a.has("cunning") or a.has("hot_tempered") or a.has("proud"))]
    sim.rng.shuffle(haters)
    for a, oid in haters:
        b = sim.byid(oid)
        if b and _slots(sim, a) and sim.rng.random() < tn.campaign_chance:
            a.goals.append(Goal(
                "rumor_campaign", a.rid, b.rid, covert=True,
                urgency=sim.tuning.goals.start_urgency,
                steps=[Step("smear", target=b.rid, place="the Tavern")]))
            break
    # tier 2: rival tradesfolk — one may take a darker view of competition
    owners = [r for r in sim.residents
              if r.workplace and sim.town.places.get(r.workplace)
              and sim.town.places[r.workplace].owner == r.rid]
    pairs = [(a, b) for a in owners for b in owners
             if a is not b and a.rel(b.rid).bond in ("rival", "enemy")]
    sim.rng.shuffle(pairs)
    for a, b in pairs:
        if _slots(sim, a) and (a.has("cunning") or a.has("greedy")) \
                and sim.rng.random() < tn.sabotage_chance:
            a.goals.append(Goal(
                "sabotage", a.rid, b.rid, covert=True,
                urgency=sim.tuning.goals.start_urgency,
                steps=[Step("sabotage", place=b.workplace, target=b.rid,
                            covert=True, need_dark=True)]))
            break


# ============================================================ dynamic spawns
def check_escalations(sim):
    """Daily: secrets curdle into blackmail; wounds curdle into darker plots."""
    tn = sim.tuning.plots
    if not hasattr(sim, "escalated"):
        sim.escalated = set()

    # blackmail: a schemer holds someone's guilty secret
    for r in sim.residents:
        if not _slots(sim, r) or not (r.has("cunning") or r.has("greedy")):
            continue
        for lin, subj in sim.secret_lineages.items():
            if lin in r.knows and subj != r.rid \
                    and (r.rel(subj).affinity < 30
                         or r.rel(subj).bond in ("rival", "enemy"))\
                    and ("bm", subj, r.rid) not in sim.escalated:
                if sim.rng.random() < tn.blackmail_chance:
                    sim.escalated.add(("bm", subj, r.rid))
                    v = sim.byid(subj)
                    r.goals.append(Goal(
                        "blackmail", r.rid, subj, covert=True,
                        urgency=sim.tuning.goals.start_urgency,
                        steps=[Step("demand", target=subj, covert=True)]
                        + [Step("collect", target=subj)
                           for _ in range(tn.blackmail_collections)],
                        data={"secret": lin}))
                    sim.chron("event",
                              f"{first(r)} has been turning something over — "
                              f"something they know about {first(v)}.")
                break

    # wounds -> darker plots (each ledger event escalates at most once)
    for i, e in enumerate(sim.ledger):
        if e.tick < 0 or i in sim.escalated:
            continue
        victim, offender = sim.byid(e.a), sim.byid(e.b)
        if not victim or not offender or not victim.alive or not offender.alive:
            continue
        if e.kind == "betrayal" and _slots(sim, victim) \
                and (victim.has("proud") or victim.has("hot_tempered")) \
                and sim.rng.random() < tn.escalate_betrayal:
            sim.escalated.add(i)
            victim.goals.append(Goal(
                "rumor_campaign", victim.rid, offender.rid, covert=True,
                urgency=sim.tuning.goals.start_urgency + 0.3,
                steps=[Step("smear", target=offender.rid,
                            place="the Tavern")]))
            sim.chron("event", f"{first(victim)} will not forgive "
                               f"{first(offender)} — and has begun to talk.")
        elif e.kind == "slight" and _slots(sim, victim) \
                and (victim.has("cunning") or victim.has("hot_tempered")):
            wp = sim.town.places.get(offender.workplace)
            if wp and wp.owner == offender.rid \
                    and sim.rng.random() < tn.escalate_humiliation:
                sim.escalated.add(i)
                victim.goals.append(Goal(
                    "sabotage", victim.rid, offender.rid, covert=True,
                    urgency=sim.tuning.goals.start_urgency + 0.3,
                    steps=[Step("sabotage", place=offender.workplace,
                                target=offender.rid, covert=True,
                                need_dark=True)]))
                sim.chron("event", f"Humiliation sits ill with "
                                   f"{first(victim)}; their eye keeps drifting "
                                   f"to {offender.workplace}.")

    # a blackmail victim bled dry may turn on the blackmailer — with harm
    for r in sim.residents:
        for g in r.goals:
            if g.kind != "blackmail" or g.state != "active":
                continue
            v = sim.byid(g.target)
            payments = g.data.get("paid", 0)
            if not v or not v.alive or not _slots(sim, v):
                continue
            desperate = v.wealth < tn.desperation_wealth or \
                payments >= tn.blackmail_collections
            if desperate and ("harm", v.rid) not in sim.escalated \
                    and sim.rng.random() < tn.escalate_blackmail:
                sim.escalated.add(("harm", v.rid))
                deadline = (sim.days * TICKS_PER_DAY - TICKS_PER_HOUR
                            if sim.days > 0 else
                            sim.tick + sim.tuning.goals.plot_window_days
                            * TICKS_PER_DAY)
                site = sim.rng.choice(["the millpond", "the old bridge",
                                       "the crossroads"])
                goals_mod.make_dark_goal(sim, v, r,
                                         "a heavy iron cudgel", site, deadline)
                sim.chron("event",
                          f"Desperation is writing something dark in "
                          f"{first(v)}'s face.")


# =============================================================== step handlers
def _do_smear(sim, r, g, s, target, observers):
    tn = sim.tuning.plots
    listeners = [o for o in observers if o.rid != g.target][:2]
    if not listeners:
        return                          # stay on the step; try again later
    lie = rumor.inject(
        sim, target.name, "was heard threatening",
        first(sim.rng.choice([o for o in sim.residents
                              if o.alive and o is not target])),
        sim.rng.choice(["the mill", "the crossroads", "the tavern's back room"]),
        "late one evening", listeners, juiciness=0.7,
        subject_rid=target.rid, truth=False, deliberate=True, liar=r.rid)
    for o in listeners:
        lie_v = lie.copy()
        lie_v.heard_from = r.rid
        o.knows[lie.lineage] = lie_v
    sim.lies_told.append((sim.tick, r.rid, "campaign", lie))
    s.successes += 1
    g.log.append((sim.tick, f"whispered poison about {first(target)} "
                            f"to {first(listeners[0])}"))
    if s.successes >= tn.smear_successes:
        s.done = True
        g.state = "done"
        g.log.append((sim.tick, f"the campaign against {first(target)} "
                                f"has done its work"))


def _do_demand(sim, r, g, s, target, observers):
    s.done = True
    target.needs["fun"] = clamp(target.needs["fun"] - 0.3)
    sim.record("blackmail", r, target,
               f"{first(r)} and {first(target)} spoke low and briefly; "
               f"{first(target)} left pale.")
    g.log.append((sim.tick, f"put the price to {first(target)}: silence "
                            f"is not free"))


def _do_collect(sim, r, g, s, target, observers):
    tn = sim.tuning.plots
    amt = min(tn.blackmail_payment, max(0.0, target.wealth))
    target.wealth -= amt
    r.wealth += amt
    target.needs["fun"] = clamp(target.needs["fun"] - 0.15)
    g.data["paid"] = g.data.get("paid", 0) + 1
    s.done = True
    g.log.append((sim.tick, f"collected £{amt:g} from {first(target)}"))
    if observers and sim.rng.random() < 0.5:
        rumor.inject(sim, target.name, "was seen walking with", first(r),
                     r.location, "in a hurry", observers[:2], juiciness=0.6,
                     subject_rid=target.rid, object_rid=r.rid)
    if all(x.done for x in g.steps):
        g.state = "done"


def _do_sabotage(sim, r, g, s, target, observers):
    tn = sim.tuning.plots
    place = sim.town.places[r.location]
    target.wealth = max(0.0, target.wealth - tn.sabotage_damage)
    sim.town.remember(place.name, sim.tick, "the works were wrecked here")
    s.done = True
    g.state = "done"
    g.log.append((sim.tick, f"wrecked the works at {place.name}"))
    sim.record("sabotage", target, None,
               f"{place.name} was WRECKED in the night — sprung joints, "
               f"fouled works. {first(target)} is ruined for weeks. "
               f"By whom, no one saw.")
    # the town learns THAT it happened; only a lucky passerby learns WHO
    rumor.inject(sim, "someone", "was seen lurking near", place.name,
                 place.name, "after dark", sim.residents, juiciness=0.85,
                 note=f"{place.name} was wrecked in the night — by someone.")
    if sim.rng.random() < 0.25:
        w = sim.rng.choice([o for o in sim.residents
                            if o.alive and o is not r and o.rid != g.target])
        rumor.inject(sim, r.name, "was seen lurking near", place.name,
                     place.name, "after dark", [w], juiciness=0.85,
                     subject_rid=r.rid)
        g.log.append((sim.tick, f"...but {first(w)} glimpsed them slipping away"))


goals_mod.HANDLERS.update({"smear": _do_smear, "demand": _do_demand,
                           "collect": _do_collect, "sabotage": _do_sabotage})
