#!/usr/bin/env python3
"""
Hollow Hearth — goals & plans
=============================
Long-horizon intent for every resident, benign or dark. A Goal decomposes into
Steps with preconditions (be at place P, target present, after dark, no
witnesses); step candidates compete with needs inside the utility AI, weighted
by an urgency that ramps daily — so plans are delayed by circumstance (or by
the feeling of being watched) but not abandoned, until a deadline kills them.

The mystery's crime is just one covert goal here ("harm"): the culprit really
buys the means, really quarrels, really scouts the site after dark, and really
strikes — every step physically performed, witnessable, and disruptable. All
foreshadowing is emergent: whatever bystanders actually saw leaks into the
rumor net and mutates.
"""

from .core import (Goal, Step, first, clamp, clampi, is_night, hour_of, day_of,
                  drama, TICKS_PER_DAY, TICKS_PER_HOUR)
from . import rumor

DARK_KINDS = ("harm",)


# ============================================================== worldgen wiring
def assign_goals(sim):
    """Read the ledger and hand out long-horizon goals (benign ones here;
    the dark goal is cast by the mystery layer)."""
    tn = sim.tuning.goals

    def slots(r):
        return len([g for g in r.goals if g.state == "active"]) < tn.max_goals

    for i, e in enumerate(sim.ledger):
        a, b = sim.byid(e.a), sim.byid(e.b)
        if not a or not a.alive:
            continue
        if e.kind == "debt" and e.active and b and b.alive and slots(a):
            amt = float(e.data.get("amount", 20))
            a.goals.append(Goal(
                "repay_debt", a.rid, b.rid, urgency=tn.start_urgency,
                steps=[Step("repay", target=b.rid, wealth_min=amt)],
                data={"amount": amt, "ledger": i}))
        elif e.kind == "breakup" and b and b.alive and slots(a):
            ra = a.rel(b.rid)
            if ra.attraction > 10 and sim.rng.random() < tn.winback_chance:
                a.goals.append(Goal(
                    "win_back", a.rid, b.rid, urgency=tn.start_urgency,
                    steps=[Step("court", target=b.rid)]))
            elif ra.affinity < -15 and sim.rng.random() < tn.humiliate_chance:
                a.goals.append(Goal(
                    "humiliate", a.rid, b.rid, urgency=tn.start_urgency,
                    steps=[Step("humiliate", target=b.rid,
                                place="the Market Square")]))
        elif e.kind == "feud" and e.tick < 0 and b and b.alive \
                and slots(a) and a.has("proud"):
            a.goals.append(Goal(
                "humiliate", a.rid, b.rid, urgency=tn.start_urgency * 0.8,
                steps=[Step("humiliate", target=b.rid,
                            place="the Market Square")]))

    # a secret affair: two mutually-drawn people, at least one spoken for
    if sim.rng.random() < tn.tryst_chance:
        pairs = []
        for a in sim.residents:
            for oid, ra in a.rels.items():
                b = sim.byid(oid)
                if not b or a.rid >= oid or ra.bond in ("family",):
                    continue
                rb = b.rel(a.rid)
                spoken = any(x.bond == "partner" for x in a.rels.values()) or \
                    any(x.bond == "partner" for x in b.rels.values())
                if spoken and ra.bond != "partner" \
                        and min(ra.attraction, rb.attraction) > 25:
                    pairs.append((min(ra.attraction, rb.attraction), a, b))
        if pairs:
            pairs.sort(key=lambda p: -p[0])
            _, a, b = pairs[0]
            site = sim.rng.choice(["the millpond", "the old bridge"])
            for x, y in ((a, b), (b, a)):
                x.goals.append(Goal(
                    "tryst", x.rid, y.rid, covert=True,
                    urgency=tn.start_urgency,
                    steps=[Step("tryst", target=y.rid, place=site,
                                covert=True, need_dark=True)],
                    data={"site": site}))
            sim.ledger.append(type(sim.ledger[0])(
                tick=-1, kind="romance", a=a.rid, b=b.rid,
                text=f"{first(a)} and {first(b)} nurse a secret affection.",
                data={"secret": True}))


def make_dark_goal(sim, culprit, victim, means, site, deadline_tick,
                   template="disappearance"):
    """The mystery's event as a real, executed, interruptible plan — the
    step list varies by template (W11), but every step is physically
    performed, witnessable, and disruptable."""
    tn = sim.tuning.goals
    if template == "theft":
        steps = [Step("acquire", place="the General Store"),
                 Step("confront", target=victim.rid),
                 Step("scout", place=victim.home, covert=True,
                      need_dark=True),
                 Step("steal", place=victim.home, target=victim.rid,
                      covert=True, need_dark=True)]
    elif template == "poisoning":
        steps = [Step("acquire", place="the General Store"),
                 Step("confront", target=victim.rid),
                 Step("scout", place=victim.home, covert=True,
                      need_dark=True),
                 Step("dose", place=victim.home, target=victim.rid,
                      covert=True, need_dark=True)]
    elif template == "departure":
        steps = [Step("settle", place="the General Store"),
                 Step("letter", place="the Post Office"),
                 Step("depart", place=site, covert=True, need_dark=True)]
    else:
        steps = [Step("acquire", place="the General Store"),
                 Step("confront", target=victim.rid),
                 Step("scout", place=site, covert=True, need_dark=True),
                 Step("strike", place=site, target=victim.rid,
                      covert=True, need_dark=True)]
    g = Goal("harm", culprit.rid, victim.rid, covert=True,
             urgency=tn.start_urgency, deadline=deadline_tick,
             steps=steps,
             data={"means": means, "site": site, "template": template})
    # darkness displaces tenderness: drop any benign design on the same person
    for old in culprit.goals:
        if old.target == victim.rid and old.state == "active":
            old.state = "failed"
            old.log.append((0, "whatever warmth this was, it curdled into "
                               "something darker"))
    culprit.goals.insert(0, g)
    return g


# ================================================================ daily upkeep
def daily(sim):
    tn = sim.tuning.goals
    for r in sim.residents:
        for g in r.goals:
            if g.state != "active":
                continue
            g.urgency = min(3.0, g.urgency + tn.urgency_ramp)
            if g.deadline >= 0 and sim.tick > g.deadline:
                g.state = "failed"
                g.log.append((sim.tick, "the moment passed; the plan came "
                                        "to nothing"))
                if not g.next_step() is None and g.kind == "harm":
                    tgt = sim.byid(g.target)
                    toward = f" toward {first(tgt)}" if tgt else ""
                    sim.chron("event", f"Whatever {first(r)} intended"
                                       f"{toward}, the chance for it has "
                                       f"slipped away.")
                    _credit_prevention(sim, r, tgt)


def _credit_prevention(sim, culprit, target):
    """A collapsed harm plot whose victim the PLAYER put on guard is the
    player's win, and the game says so."""
    if target is None or not target.warned:
        return
    player = next((x for x in sim.residents
                   if x.is_player and x.alive), None)
    if player is None or target.warned_by != player.rid:
        return
    sim.player_notices.append(
        f"It comes out in the telling: {first(target)} kept among folk and "
        f"barred the door because YOU warned them. Whatever was meant for "
        f"them never found its moment.")


def _warning_held(sim, culprit, target, flavor):
    """The victim just refused the culprit's approach because they were
    warned — if the player's warning did it, the player hears of it."""
    player = next((x for x in sim.residents
                   if x.is_player and x.alive), None)
    if (player is None or not target.warned
            or target.warned_by != player.rid):
        return
    key = ("warning_held", culprit.rid, target.rid, day_of(sim.tick))
    seen = sim.__dict__.setdefault("_warning_held_told", set())
    if key in seen:
        return
    seen.add(key)
    sim.player_notices.append(
        f"Word reaches you: {flavor.format(v=first(target))} Your warning "
        f"is holding.")


def _act_allows(sim, g):
    """The cozy door: dark designs wait for their act (played runs only).
    Act 2 wakes the petty plots; act 3 opens the harm plot."""
    if not sim.tuning.pacing.acts_enabled:
        return True
    if g.kind in DARK_KINDS:
        return sim.story_act >= 3
    if g.kind in ("rumor_campaign", "blackmail", "sabotage"):
        return sim.story_act >= 2
    return True


# ============================================================== the utility hook
def candidate(sim, r):
    """The best actionable goal step right now, as a utility-AI candidate.
    Returns (score, place, goal, step) or None."""
    tn, stn = sim.tuning.goals, sim.tuning.suspicion
    for g in r.goals:
        if g.state != "active":
            continue
        s = g.next_step()
        if s is None:
            # threat arcs are lifecycle-managed by threat.daily (they re-arm
            # the next rung); the executor must not retire them between rungs.
            if g.kind != "threat":
                g.state = "done"
            continue
        if not _act_allows(sim, g):
            continue
        if g.kind in DARK_KINDS:
            if day_of(sim.tick) < tn.dark_start_day:
                continue
            # one dark step per day: the plot matures, and the town gets
            # time to gossip about each move before the next
            if (g.steps.index(s) > 0
                    and day_of(sim.tick) <= g.data.get("last_step_day", 0)):
                continue
        if s.need_dark and not (hour_of(sim.tick) >= tn.covert_hour_start
                                or hour_of(sim.tick) < 4):
            continue
        if s.wealth_min and r.wealth < s.wealth_min:
            continue
        # feeling watched: covert steps get postponed... up to a point
        if s.covert and r.suspicion > stn.perturb_threshold:
            if g.urgency <= r.suspicion * stn.urgency_override \
                    and sim.rng.random() < stn.abort_chance:
                key = (g.kind, day_of(sim.tick))
                if key not in sim.aborted_today:
                    sim.aborted_today.add(key)
                    g.log.append((sim.tick, "held off — the feeling of being "
                                            "watched was too strong"))
                    sim.chron("suspicion",
                              f"{first(r)} breaks their routine and keeps to "
                              f"home — something has them spooked.")
                continue
        place = _resolve_place(sim, r, s)
        if place is None:
            continue
        score = tn.base_weight * g.urgency
        if s.covert:
            score += 0.3          # the appointed hour concentrates the mind
        if g.kind == "threat":
            score += sim.tuning.threat.score_bonus   # fixation crowds the day out
        return (score, place, g, s)
    return None


def _resolve_place(sim, r, s):
    if s.place:
        p = sim.town.places.get(s.place)
        if p is None:
            return None
        # a prowler needs no invitation: covert steps (scouting the victim's
        # cottage, the break-in, the dosed supper) go where the door would
        # never open for them — that is the point. Without this, theft and
        # poisoning plans could never reach the victim's home and always ran
        # out their clock.
        if s.covert or p.can_admit(r, sim.town):
            return s.place
        return None
    target = sim.byid(s.target)
    if not target or not target.alive:
        return None
    loc = sim.town.places.get(target.location)
    if loc is None:
        return None
    # a quarrel can be had on the doorstep: a victim who keeps to their own
    # cottage (ill, frightened) can't hide from it the way a lock stops a guest
    doorstep = s.kind == "confront" and target.location == target.home
    if not (doorstep or loc.can_admit(r, sim.town)):
        return None
    if target.action == "sleep":
        return None
    return target.location


# ================================================================== execution
def try_execute(sim, r):
    """Called each tick while r.action == 'pursue' and r has arrived."""
    if not r.pursuing:
        r.action = "idle"
        return
    g, s = r.pursuing
    tn = sim.tuning.goals
    if g.state != "active" or s.done:
        _stop(r)
        return

    target = sim.byid(s.target) if s.target >= 0 else None
    present = sim.present_at(r.location, exclude=r)
    observers = [o for o in present if o is not target]

    # a player the actor hasn't noticed doesn't BLOCK a covert step (except
    # the strike itself — no one commits murder in front of a witness, seen
    # or not): the deed happens and the watcher truly witnesses it. But the
    # shadow in the hedge may resolve into a face.
    blockers = observers
    if s.covert:
        concealed = [o for o in observers
                     if o.is_player and o.rid not in r.wary_of
                     and s.kind != "strike"]
        if concealed and sim.rng.random() \
                < sim.tuning.justice.concealed_notice_chance:
            for o in concealed:
                r.wary_of.add(o.rid)
            r.suspicion = clamp(r.suspicion + 0.15)
            g.log.append((sim.tick, "caught a shape watching from the dark"))
            concealed = []
        blockers = [o for o in observers if o not in concealed]

    ready = True
    if target is not None and s.kind in ("repay", "court", "humiliate",
                                         "confront", "tryst", "demand",
                                         "collect"):
        ready = target in present
    if s.kind == "humiliate":
        ready = ready and len(observers) >= 1        # needs an audience
    if s.covert and blockers:
        ready = False                                # needs NO audience
        for o in blockers:
            if o.rid in r.wary_of:
                r.suspicion = clamp(r.suspicion + 0.05)

    if ready:
        HANDLERS[s.kind](sim, r, g, s, target, observers)
        if g.kind in DARK_KINDS and s.done:
            g.data["last_step_day"] = day_of(sim.tick)
            if sim.mystery and g is sim.mystery.goal:
                sim.mystery.note_step(sim, s.kind)
        _stop(r)
        return

    # not yet — loiter until patience runs out
    if sim.tick >= r.busy_until - 1:
        s.attempts += 1
        if s.covert and blockers:
            g.log.append((sim.tick, f"waited at {r.location}, but there were "
                                    f"eyes about ({first(blockers[0])})"))
        if s.attempts >= tn.max_attempts:
            g.state = "failed"
            g.log.append((sim.tick, "gave it up — the chance never came"))
        _stop(r)


def _stop(r):
    r.pursuing = None
    r.action = "idle"


# ------------------------------------------------------------- step handlers
def _do_acquire(sim, r, g, s, target, observers):
    means = g.data.get("means", "a coil of rope")
    r.means_held.append(means)
    r.wealth = max(0.0, r.wealth - 3.0)
    s.done = True
    g.log.append((sim.tick, f"bought {means} at the store"))
    if g.kind in DARK_KINDS:
        shopman = sim.byid(sim.town.places["the General Store"].owner)
        witnesses = [o for o in ([shopman] if shopman else []) + observers if o]
        sim.chron("event", f"{r.name} was seen buying {means} at the store — "
                           f"an odd purchase, folk thought.")
        rumor.inject(sim, r.name, "was seen buying", means, "the store",
                     "this week", witnesses, juiciness=0.6,
                     subject_rid=r.rid)


def _do_confront(sim, r, g, s, target, observers):
    sim._adj(r, target, aff=-12)
    sim._adj(target, r, aff=-12)
    p = sim.town.places[r.location]
    sim.v_quarrel(r, target, p)
    s.done = True
    g.log.append((sim.tick, f"quarrelled with {first(target)} at {p.name} "
                            f"in front of everyone"))
    if g.kind in DARK_KINDS:
        site = g.data.get("site", p.name)
        f = rumor.inject(sim, r.name, "was seen arguing with", target.name,
                         site, "that night", sim.rng.sample(
                             [o for o in sim.residents
                              if o.alive and o not in (r, target)],
                             k=min(3, len(sim.residents) - 2)),
                         juiciness=0.9, subject_rid=r.rid,
                         object_rid=target.rid)
        sim.seed_fact = f
        holders = [o for o in sim.residents if f.lineage in o.knows]
        sim.seed_witness = holders[0] if holders else target


def _do_scout(sim, r, g, s, target, observers):
    s.done = True
    g.log.append((sim.tick, f"scouted {r.location} after dark"))
    seen_by = observers or ([sim.rng.choice(
        [o for o in sim.residents
         if o.alive and o is not r and o.rid != g.target])]
        if sim.rng.random() < 0.4 else [])
    if seen_by:
        w = seen_by[0]
        w.observe(sim.tick, r.rid, r.location, "lurking")
        sim.chron("event", f"{first(r)} was glimpsed near {r.location} after "
                           f"dark, where they had no business.")
        rumor.inject(sim, r.name, "was seen lurking near", r.location,
                     r.location, "after dark", seen_by, juiciness=0.7,
                     subject_rid=r.rid)
        g.log.append((sim.tick, f"...and was glimpsed there by {first(w)}"))


def _do_strike(sim, r, g, s, target, observers):
    tn = sim.tuning.goals
    # the quarrel itself is no news to the victim — only OTHER signals about
    # the culprit (the odd purchase, the lurking) make them refuse the lure
    # (the same town-size-scaled threshold the break-in and the dosing face)
    wary = target.alive and _victim_wary(sim, r, target)
    if wary or not target.alive:
        s.attempts += 1
        g.log.append((sim.tick, f"sent word to lure {first(target)} out — "
                                f"but they would not come"))
        if target.alive:
            _warning_held(sim, r, target,
                          "someone tried to draw {v} out after dark, and "
                          "{v} would not go.")
        if s.attempts >= tn.lure_attempts_notice and not target.warned:
            target.warned = True
            sim.chron("suspicion",
                      f"{first(target)} has received strange notes urging "
                      f"them out after dark — and has grown careful.")
        if s.attempts >= tn.max_attempts:
            g.state = "failed"
            g.log.append((sim.tick, "the plan has collapsed; the moment "
                                    "will not come again"))
            _credit_prevention(sim, r, target)
        return
    target.alive = False
    target.location = "— gone —"
    s.done = True
    g.state = "done"
    g.log.append((sim.tick, f"lured {first(target)} to {r.location} — and "
                            f"{first(target)} was never seen again"))
    sim.record("disappearance", target, r,
               f"{target.name} has VANISHED in the night near {r.location}. "
               f"No one saw them go.")
    rumor.inject(sim, target.name, "has vanished without trace near",
                 r.location, r.location, "in the night", sim.residents,
                 juiciness=0.95, subject_rid=target.rid)
    if sim.mystery and target is sim.mystery.cast.get("victim"):
        sim.mystery.event_fired = True
        sim.mystery.event_day = day_of(sim.tick)
        sim.mystery.aftermath(sim)
    else:
        _grief_ripple(sim, target)


def _grief_ripple(sim, victim):
    """A disappearance shakes the town even outside the cast mystery."""
    for o in sim.residents:
        if not o.alive:
            continue
        o.needs["fun"] = clamp(o.needs["fun"] - 0.1)
        rel = o.rels.get(victim.rid)
        if rel and rel.bond in ("family", "partner", "close_friend"):
            o.needs["fun"] = clamp(o.needs["fun"] - 0.25)
            o.needs["social"] = clamp(o.needs["social"] - 0.2)


def _do_repay(sim, r, g, s, target, observers):
    amt = g.data.get("amount", 20.0)
    r.wealth -= amt
    target.wealth += amt
    idx = g.data.get("ledger", -1)
    if 0 <= idx < len(sim.ledger):
        sim.ledger[idx].active = False
    sim._adj(r, target, aff=6, resp=4)
    sim._adj(target, r, aff=8, trust=10, resp=6)
    s.done = True
    g.state = "done"
    sim.record("repayment", r, target,
               f"{first(r)} has paid {first(target)} back the £{amt:g} owed — "
               f"a weight off both their shoulders.")


def _do_court(sim, r, g, s, target, observers):
    p = sim.town.places[r.location]
    sim.v_flirt(r, target, p)
    sim.bond_update(r, target)
    sim.bond_update(target, r)
    s.successes += 1
    if s.successes >= sim.tuning.goals.court_successes:
        s.done = True
        g.state = "done"
        g.log.append((sim.tick, f"has been courting {first(target)} in earnest"))


def _do_humiliate(sim, r, g, s, target, observers):
    p = sim.town.places[r.location]
    sim.v_insult(r, target, p)
    s.done = True
    g.state = "done"
    sim.record("slight", r, target,
               f"{first(r)} humiliated {first(target)} before the whole "
               f"square — an old grudge, repaid in public.")
    rumor.inject(sim, r.name, "had a bitter quarrel with", target.name,
                 "the Market Square", "on market day", observers,
                 juiciness=0.75, subject_rid=r.rid, object_rid=target.rid)


def _do_tryst(sim, r, g, s, target, observers):
    p = sim.town.places[r.location]
    sim.v_flirt(r, target, p)
    sim._adj(r, target, trust=6)
    sim._adj(target, r, trust=6)
    s.successes += 1
    g.log.append((sim.tick, f"met {first(target)} at {p.name}, out of sight"))
    # anyone who stumbles on them has the juiciest tale of the season
    passersby = [o for o in sim.residents if o.alive
                 and o not in (r, target) and o.location == r.location]
    if passersby or sim.rng.random() < 0.15:
        seen_by = passersby or [sim.rng.choice(
            [o for o in sim.residents if o.alive and o not in (r, target)])]
        f = rumor.inject(sim, r.name, "was seen walking with", target.name,
                         p.name, "after dark", seen_by, juiciness=0.9,
                         subject_rid=r.rid, object_rid=target.rid)
        # 1.4a: a privately-glimpsed affair is LEVERAGE — a secret held over the
        # strayer that a cunning or grasping witness can turn into blackmail
        # (plots.check_escalations picks it up from secret_lineages).
        if sim.tuning.hearts.affair_is_leverage and r.rel(target.rid).bond \
                != "partner":
            sim.secret_lineages.setdefault(f.lineage, r.rid)
        sim.chron("rumor", f"Someone glimpsed {first(r)} and {first(target)} "
                           f"together at {p.name}, after dark...")
        r.suspicion = clamp(r.suspicion + 0.2)
        target.suspicion = clamp(target.suspicion + 0.2)
    if s.successes >= sim.tuning.goals.tryst_successes:
        s.done = True
        g.state = "done"


def _victim_wary(sim, r, target):
    """Warned (or rumor-saturated) victims bar their doors and mind their
    food — the same systemic prevention the lure faces. The rumour threshold
    scales with the town's size (1.4f): a bigger, chattier town carries more
    idle menace-talk, so it takes proportionally MORE of it to truly spook a
    victim — otherwise every plot would collapse under ambient gossip before it
    could fire. At the baseline size this is just goals.victim_wary_facts."""
    tn = sim.tuning.goals
    n = sum(1 for x in sim.residents if x.alive)
    base = max(1, sim.tuning.world.density_baseline)
    thresh = max(tn.victim_wary_facts,
                 int(round(tn.victim_wary_facts * n / base)))
    return target.warned or sum(
        1 for f in target.knows.values()
        if f.subject_rid == r.rid and f.object_rid != target.rid
        and f.juiciness >= 0.6) >= thresh


def _do_steal(sim, r, g, s, target, observers):
    tn, tt = sim.tuning.goals, sim.tuning.templates
    if _victim_wary(sim, r, target):
        s.attempts += 1
        g.log.append((sim.tick, "found the house barred and new locks on "
                                "the shutters"))
        _warning_held(sim, r, target,
                      "someone tried {v}'s door in the night and found it "
                      "barred, new locks on the shutters.")
        if s.attempts >= tn.max_attempts:
            g.state = "failed"
            g.log.append((sim.tick, "the chance never came; the thing "
                                    "stays where it is"))
            _credit_prevention(sim, r, target)
        return
    target.wealth = max(0.0, target.wealth - tt.heirloom_value)
    r.means_held.append("the stolen heirloom")
    s.done = True
    g.state = "done"
    g.log.append((sim.tick, f"slipped inside and took the thing "
                            f"{first(target)} loved best"))
    sim.record("theft", target, r,
               f"{first(target)}'s cottage was ENTERED in the night; their "
               f"dearest possession is gone. By whom, no one saw.")
    rumor.inject(sim, target.name, "has vanished without trace near",
                 "their own hearth", target.home, "in the night",
                 sim.residents, juiciness=0.9, subject_rid=target.rid,
                 note=f"{first(target)}'s treasured heirloom was stolen in "
                      f"the night.")
    if sim.mystery and target is sim.mystery.cast.get("victim"):
        sim.mystery.event_fired = True
        sim.mystery.event_day = day_of(sim.tick)
        sim.mystery.aftermath(sim)


def _do_dose(sim, r, g, s, target, observers):
    tn = sim.tuning.goals
    if _victim_wary(sim, r, target):
        s.attempts += 1
        g.log.append((sim.tick, "the larder was locked away and the dog "
                                "set loose"))
        _warning_held(sim, r, target,
                      "{v} has taken to locking the larder and minding "
                      "every plate set before them.")
        if s.attempts >= tn.max_attempts:
            g.state = "failed"
            g.log.append((sim.tick, "the moment for it has passed"))
            _credit_prevention(sim, r, target)
        return
    target.ill = True
    s.done = True
    g.state = "done"
    g.log.append((sim.tick, f"salted {first(target)}'s supper with what "
                            f"was bought for it"))
    sim.record("poisoning", target, r,
               f"{first(target)} collapsed at their own table and lies "
               f"grey. The doctor will not say the word.")
    rumor.inject(sim, target.name, "has vanished without trace near",
                 "their sickbed", target.home, "since that morning",
                 sim.residents, juiciness=0.9, subject_rid=target.rid,
                 note=f"{first(target)} lies gravely, strangely ill.")
    if sim.mystery and target is sim.mystery.cast.get("victim"):
        sim.mystery.event_fired = True
        sim.mystery.event_day = day_of(sim.tick)
        sim.mystery.aftermath(sim)


def _do_settle(sim, r, g, s, target, observers):
    s.done = True
    g.log.append((sim.tick, "quietly settled every account in town"))
    shopman = sim.byid(sim.town.places["the General Store"].owner)
    if shopman:
        rumor.inject(sim, r.name, "was seen talking with", first(shopman),
                     "the store", "counting coin", [shopman], juiciness=0.5,
                     subject_rid=r.rid,
                     note=f"{first(r)} settled every account they had, "
                          f"quietly.")


def _do_letter(sim, r, g, s, target, observers):
    s.done = True
    g.log.append((sim.tick, "left a sealed letter with the post, to be "
                            "found when it mattered"))


def _do_depart(sim, r, g, s, target, observers):
    s.done = True
    g.state = "done"
    g.log.append((sim.tick, f"walked out past {r.location} and did not "
                            f"look back"))
    r.alive = False
    r.location = "— away —"
    sim.record("disappearance", r, None,
               f"{r.name} has VANISHED in the night. No one saw them go, "
               f"and no one knows to say if they will be found.")
    rumor.inject(sim, r.name, "has vanished without trace near",
                 r.location, g.data.get("site", "the crossroads"),
                 "in the night", sim.residents, juiciness=0.95,
                 subject_rid=r.rid)
    if sim.mystery and r is sim.mystery.cast.get("victim"):
        sim.mystery.event_fired = True
        sim.mystery.event_day = day_of(sim.tick)
        sim.mystery.aftermath(sim)


HANDLERS = {"acquire": _do_acquire, "confront": _do_confront,
            "scout": _do_scout, "strike": _do_strike, "repay": _do_repay,
            "court": _do_court, "humiliate": _do_humiliate,
            "tryst": _do_tryst, "steal": _do_steal, "dose": _do_dose,
            "settle": _do_settle, "letter": _do_letter,
            "depart": _do_depart}
