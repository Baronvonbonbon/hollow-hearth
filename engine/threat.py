#!/usr/bin/env python3
"""
Hollow Hearth — the threat ladder (Phase 1b)
============================================
Emergent psychological-thriller escalation, riding the same Goal/Step machinery
as everything else. There is no scripted "crime plan" any more. Instead, when an
actor's pressure toward someone (drives.py) clears their inhibition, they begin
to climb a ladder of increasingly threatening — and increasingly observable —
behaviour:

  1 brood     watching from afar            6 stalk      shadowing after dark
  2 loiter    hanging about their places    7 trespass   prowling their home
  3 probe     asking after their routine    8 sabotage   wrecking their trade
  4 smear     poisoning their name          9 strike     moving to harm them
  5 threaten  menace, or an unsigned letter

Each rung is a real, performed, witnessable act that leaves a trace in the rumor
net — so the town (and the player) can read the pattern before it peaks. Higher
rungs are covert (they wait for dark and no witnesses), and the climber covers
their tracks: planting alibis, and recruiting a co-conspirator whose loyalty can
later crack. De-escalation is real: a vented drive, or a spike of fear, sends
them back down or makes them give it up. The target can be anyone — including
the player, who is warned by the lower rungs before the ladder reaches its top.
"""
from .core import first, clamp, clampi, is_night, day_of, TICKS_PER_DAY
from . import drives, rumor, goals as goals_mod
from . import events as events_mod
from . import director, moods

# (tier, step_kind, gerund, covert, need_dark)
LADDER = [
    (1, "brood",    "brooding over {t}",                     False, False),
    (2, "loiter",   "loitering near {t}",                    False, False),
    (3, "probe",    "asking after {t}'s comings and goings", False, False),
    (4, "malign",   "poisoning {t}'s name",                  False, False),
    (5, "threaten", "threatening {t}",                       False, False),
    (6, "stalk",    "shadowing {t} after dark",              True,  True),
    (7, "trespass", "prowling {t}'s home",                   True,  True),
    (8, "wreck",    "wrecking {t}'s livelihood",             True,  True),
    (9, "assault",  "moving to harm {t}",                    True,  True),
]
_RUNG = {t[0]: t for t in LADDER}
MAX_TIER = 9


def _arc(r):
    for g in r.goals:
        if g.kind == "threat" and g.state == "active":
            return g
    return None


def _emit(sim, kind, actor, target, place, text, vis, tier):
    sim.events.emit(events_mod.Event(
        tick=sim.tick, kind=f"threat.{kind}", text=text, actor=actor.rid,
        target=(target.rid if target else -1), place=place, visibility=vis,
        data={"tier": tier}))


def _set_step(sim, g, tier):
    """Arm the arc's current rung as its next Step for the utility AI."""
    from .core import Step
    _, kind, _, covert, need_dark = _RUNG[tier]
    g.data["tier"] = tier
    g.steps.append(Step(kind=kind, target=g.target, covert=covert,
                        need_dark=need_dark))


def _target_place(sim, target):
    return target.workplace or target.home


def _reach(p, inh, tt):
    """The tier this pressure could sustain against this inhibition. The
    margin (p - inh), in tier_step units, sets how high the ladder goes."""
    if p < tt.climb_min_pressure:
        return 0
    return max(1, min(MAX_TIER, 1 + int((p - inh) / tt.tier_step)))


# ================================================================ daily manager
def daily(sim):
    """Spawn, climb, hold, or end each actor's threat arc from live pressure.
    Climbing is paced by pressure and time (not by whether the utility AI
    got round to the last rung) — but each rung is (re)armed as a real Step,
    so the behaviour is performed and leaves a trace when the actor acts."""
    tt = sim.tuning.threat
    if not tt.enabled:
        return
    today = day_of(sim.tick)
    cd = sim.__dict__.setdefault("_threat_cd", {})   # (a,b) -> day an arc ended

    for a in sim.residents:
        if not a.alive or a.is_player:
            continue
        arc = _arc(a)
        # a cared-for valley breeds fewer fixations: finished civic works raise
        # everyone's restraint. Player-only (sim.civic_calm is 0.0 headless), so
        # the NPC stream stays byte-identical.
        inh = drives.inhibition(sim, a) + getattr(sim, "civic_calm", 0.0)

        if arc is None:
            tops = [(drives.pressure(sim, a.rid, bid)
                     * (tt.player_target_weight
                        if sim.byid(bid) and sim.byid(bid).is_player else 1.0),
                     bid) for bid in sim.drives.get(a.rid, {})]
            tops = [(p, bid) for p, bid in tops
                    if sim.byid(bid) and sim.byid(bid).alive]
            if not tops:
                continue
            p, bid = max(tops)
            # onset bar: pressure clears the ladder AND the margin can carry
            # the arc past the first rung (else it's just simmering dislike),
            # and no arc toward this target ended too recently (anti-churn).
            if _reach(p, inh, tt) >= 2 \
                    and today - cd.get((a.rid, bid), -99) >= tt.reonset_cooldown \
                    and len([g for g in a.goals if g.kind == "threat"
                             and g.state == "active"]) < tt.max_active_per_actor:
                b = sim.byid(bid)
                g = goals_mod.Goal("threat", a.rid, bid, covert=False,
                                   urgency=clamp(max(p, tt.min_urgency)),
                                   data={"tier": 0, "motive":
                                         drives.dominant_kind(sim, a.rid, bid),
                                         "last_climb": today, "peak": 0})
                _set_step(sim, g, 1)
                a.goals.append(g)
                director.note_onset(sim, a.rid, bid)
                _emit(sim, "onset", a, b, "", f"{first(a)}'s thoughts have "
                      f"begun to circle {first(b)}.", events_mod.COVERT, 1)
            continue

        # --- manage an existing arc ---
        b = sim.byid(arc.target)
        if b is None or not b.alive:
            arc.state = "done"
            continue
        p = drives.pressure(sim, a.rid, arc.target)
        if b.is_player:
            p *= tt.player_target_weight
        arc.urgency = clamp(max(p, tt.min_urgency))
        tier = arc.data["tier"]
        arc.data["peak"] = max(arc.data.get("peak", 0), tier)
        reach = _reach(p, inh, tt)

        # de-escalation: the drive has cooled below even simmering — give up
        if reach == 0:
            arc.state = "done"
            cd[(a.rid, arc.target)] = today
            director.note_outcome(sim, arc, "cooled")
            arc.log.append((sim.tick, "the fixation cooled; they let it go"))
            _emit(sim, "abate", a, b, "", f"whatever had {first(a)} fixed on "
                  f"{first(b)} seems to have passed.", events_mod.COVERT, tier)
            continue

        # a lower-tier act may vent the drive and end the arc
        if tier >= 4 and sim.stream("threat").random() < tt.satisfied_chance:
            arc.state = "done"
            cd[(a.rid, arc.target)] = today
            director.note_outcome(sim, arc, "vented")
            arc.log.append((sim.tick, "having done that much, it eased"))
            continue

        # pace the climb (or step-down) by dwell time, one rung at a time
        if today - arc.data.get("last_climb", today) >= tt.dwell_days:
            if reach > tier and tier < MAX_TIER:
                tier += 1
                _maybe_tradecraft(sim, a, b, arc, tier)
            elif reach < tier:
                tier -= 1
            arc.data["last_climb"] = today
        # (re)arm the current rung so the behaviour keeps being attempted
        if arc.next_step() is None:
            _set_step(sim, arc, tier)
        else:
            arc.data["tier"] = tier

    _work_conspiracies(sim)


def _work_conspiracies(sim):
    """The weak link. A recruited accomplice's loyalty erodes as the heat rises —
    the more of the town that believes, the higher the arc has climbed, the
    faster their nerve goes. When it cracks they turn informer: the truth slips
    out (a real trace against the principal), a new investigative surface the
    player or constable can lean on. A timid or honest ally breaks soonest; a
    cunning, secretive one holds longest."""
    tt = sim.tuning.threat
    from . import belief
    for a in sim.residents:
        if not a.alive or a.is_player:
            continue
        arc = _arc(a)
        if arc is None or "ally" not in arc.data or arc.data.get("ally_cracked"):
            continue
        ally = sim.byid(arc.data["ally"])
        if ally is None or not ally.alive:
            arc.data["ally_cracked"] = True
            continue
        conviction = belief.town_conviction(sim, a.rid)
        tier = arc.data.get("tier", 0)
        erosion = (tt.ally_crack_base
                   + tt.ally_crack_conviction * conviction
                   + tt.ally_crack_tier * tier)
        if ally.has("timid"):
            erosion *= 1.5
        if ally.has("honest"):
            erosion *= 1.4
        if ally.has("secretive") or ally.has("cunning"):
            erosion *= 0.6
        loy = arc.data.get("ally_loyalty", 1.0) - erosion
        arc.data["ally_loyalty"] = loy
        if loy <= tt.ally_crack_floor:
            arc.data["ally_cracked"] = True
            _ally_cracks(sim, a, ally, sim.byid(arc.target), arc)


def _ally_cracks(sim, a, ally, b, arc):
    """The accomplice breaks and tells — a truthful trace against the principal
    reaches the town (and the constable), and the two are set at odds."""
    tier = arc.data.get("tier", 0)
    who = first(b) if b else "someone"
    con = next((r for r in sim.residents
                if r.role == "constable" and r.alive), None)
    hearers = [con] if con else []
    hearers += [o for o in sim.residents if o.alive and o is not a
                and o is not ally and o not in hearers][:2]
    rumor.inject(sim, a.name, "was heard threatening", (b.name if b else "someone"),
                 a.location or "the Tavern", "— and I helped hide it",
                 hearers, juiciness=0.9, subject_rid=a.rid,
                 object_rid=(b.rid if b else -1), truth=True,
                 note=f"{first(ally)} has broken: says {first(a)} has been moving "
                      f"against {who}, and that they had a hand in covering it.")
    ally.rel(a.rid).affinity = clampi(ally.rel(a.rid).affinity - 20)
    moods.remember(sim, ally, "fear", 0.5,
                   f"lost their nerve and informed on {first(a)}", [a.rid])
    if b is not None:
        _note_player(sim, b, f"word reaches you: {first(ally)} has cracked, and "
                     f"names {first(a)} — with a hand in it themselves.")
    _emit(sim, "crack", a, ally, ally.location or "",
          f"{first(ally)}'s nerve broke — the accomplice has talked.",
          events_mod.PUBLIC, tier)


def _maybe_tradecraft(sim, a, b, arc, tier):
    """Climbing into the covert rungs, a careful actor covers their tracks:
    plants an alibi, and may recruit a co-conspirator (loyalty can crack)."""
    rng = sim.stream("threat")
    if tier >= 6 and "alibi" not in arc.data:
        arc.data["alibi"] = True
        rumor.fabricate_alibi(sim, a, [o for o in sim.residents
                                       if o.alive and o is not a][:3])
        arc.log.append((sim.tick, "laid down a dull, careful account of the evenings"))
    if tier >= 5 and "ally" not in arc.data and rng.random() < 0.5:
        # an ally: someone who also dislikes the target, or whom a leverages
        cands = [o for o in sim.residents if o.alive and o is not a
                 and o is not b and not o.is_player
                 and (o.rel(b.rid).affinity < -10
                      or a.rel(o.rid).bond in ("family", "partner"))]
        if cands:
            ally = rng.choice(cands)
            arc.data["ally"] = ally.rid
            arc.data["ally_loyalty"] = 1.0
            # the ally will corroborate a's story — a shared, false alibi
            rumor.fabricate_alibi(sim, a, [ally])
            arc.log.append((sim.tick, f"drew {first(ally)} in — a second "
                                      f"voice to swear to their evenings"))
            _emit(sim, "recruit", a, ally, "", f"{first(a)} and {first(ally)} "
                  f"have grown thick lately, heads together.",
                  events_mod.LOCAL, tier)




# ================================================================ step handlers
# Signature matches the goals executor: fn(sim, r, g, s, target, observers).
# Every rung is performed for real and leaves a trace others can pick up.

def _witnesses(sim, r, target):
    """Who can see r act right now (the player included)."""
    return [o for o in sim.residents if o.alive and o is not r
            and o is not target and o.location == r.location
            and sim.tick >= o.travel_until and o.action != "sleep"]


def _note_player(sim, target, text):
    """If the player is the quarry, the deed reaches them as a felt signal."""
    if target.is_player and hasattr(sim, "player_notices") \
            and not sim.player_jailed and len(sim.player_notices) < 12:
        sim.player_notices.append(text)


def _tier(g):
    return g.data.get("tier", 1)


def _do_brood(sim, r, g, s, target, observers):
    s.done = True
    g.log.append((sim.tick, f"lingered where {first(target)} might pass"))
    seers = _witnesses(sim, r, target)
    if seers:
        rumor.inject(sim, r.name, "was seen loitering near", target.name,
                     r.location, "again", seers[:2],
                     juiciness=sim.tuning.threat.trace_juiciness * 0.6,
                     subject_rid=r.rid, object_rid=target.rid)
    _note_player(sim, target, f"you catch {first(r)} watching you — and "
                 f"looking away a beat too late.")
    _emit(sim, "brood", r, target, r.location,
          f"{first(r)} keeps turning up wherever {first(target)} is.",
          events_mod.LOCAL, _tier(g))


def _do_loiter(sim, r, g, s, target, observers):
    place = _target_place(sim, target)
    s.done = True
    g.log.append((sim.tick, f"loitered near {place}"))
    seers = _witnesses(sim, r, target) or [o for o in sim.residents
        if o.alive and o is not r and o.location == place][:1]
    if seers:
        rumor.inject(sim, r.name, "was seen lurking near", place, place,
                     "with no business there", seers[:2],
                     juiciness=sim.tuning.threat.trace_juiciness,
                     subject_rid=r.rid)
    _note_player(sim, target, f"{first(r)} is near your door again — the "
                 f"third time this week, and no reason for it.")
    _emit(sim, "loiter", r, target, place,
          f"{first(r)} was about {place} again, watching.",
          events_mod.LOCAL, _tier(g))


def _do_probe(sim, r, g, s, target, observers):
    s.done = True
    tellers = [o for o in observers if o is not target] or _witnesses(sim, r, target)
    who = tellers[0] if tellers else None
    if who:
        # they remember being asked — a fact about r's odd interest
        rumor.inject(sim, r.name, "was seen talking with", first(who),
                     r.location, f"asking after {first(target)}", [who],
                     juiciness=0.5, subject_rid=r.rid,
                     note=f"{first(r)} was asking after {first(target)}'s "
                          f"comings and goings.")
    g.log.append((sim.tick, f"asked after {first(target)}'s routine"))
    _note_player(sim, target, f"someone says {first(r)} has been asking "
                 f"where you go, and when.")
    _emit(sim, "probe", r, target, r.location,
          f"{first(r)} has been asking after {first(target)}.",
          events_mod.LOCAL, _tier(g))


def _do_malign(sim, r, g, s, target, observers):
    listeners = [o for o in observers if o is not target][:2]
    s.done = True
    if listeners:
        lie = rumor.inject(sim, target.name, "was heard threatening",
                           first(sim.stream("threat").choice(
                               [o for o in sim.residents
                                if o.alive and o is not target])),
                           "the tavern's back room", "late one evening",
                           listeners, juiciness=0.75, subject_rid=target.rid,
                           truth=False, deliberate=True, liar=r.rid)
        sim.lies_told.append((sim.tick, r.rid, "campaign", lie))
    g.log.append((sim.tick, f"spread an ugly tale about {first(target)}"))
    _note_player(sim, target, f"an ugly story about you is going round — it "
                 f"traces back to {first(r)}.")
    _emit(sim, "malign", r, target, r.location,
          f"{first(r)} is blackening {first(target)}'s name.",
          events_mod.PUBLIC, _tier(g))


def _do_threaten(sim, r, g, s, target, observers):
    s.done = True
    target.needs["fun"] = clamp(target.needs.get("fun", 0.5) - 0.2)
    moods.remember(sim, target, "fear", 0.6,
                   f"{first(r)} threatened them", [r.rid])
    holders = _witnesses(sim, r, target)
    if target in [o for o in sim.residents if o.location == r.location]:
        holders = holders  # face to face
    rumor.inject(sim, r.name, "was heard threatening", target.name,
                 r.location, "to their face" if observers else "by an unsigned note",
                 (holders or [target])[:3], juiciness=0.85, subject_rid=r.rid,
                 object_rid=target.rid)
    if not target.is_player:
        target.wary_of.add(r.rid)
    g.log.append((sim.tick, f"put fear into {first(target)}"))
    _note_player(sim, target, f"a note, no name to it: that you should watch "
                 f"yourself. The hand looks like {first(r)}'s.")
    _emit(sim, "threaten", r, target, r.location,
          f"{first(r)} has threatened {first(target)}.",
          events_mod.LOCAL, _tier(g))


def _do_stalk(sim, r, g, s, target, observers):
    # covert: the executor only lets this fire unwitnessed (or watched by a
    # concealed player). It leaves a night trace either way.
    s.done = True
    target.needs["fun"] = clamp(target.needs.get("fun", 0.5) - 0.15)
    moods.remember(sim, target, "fear", 0.45,
                   f"felt {first(r)} shadowing them in the dark", [r.rid])
    seers = _witnesses(sim, r, target)
    rumor.inject(sim, r.name, "was seen lurking near", _target_place(sim, target),
                 _target_place(sim, target), "after dark",
                 seers[:1] or [sim.stream("threat").choice(sim.residents)],
                 juiciness=0.8, subject_rid=r.rid)
    g.log.append((sim.tick, f"shadowed {first(target)} in the dark"))
    _note_player(sim, target, f"footsteps behind you in the dark, keeping "
                 f"your pace. When you turn, the lane is empty.")
    _emit(sim, "stalk", r, target, r.location,
          f"{first(r)} followed {first(target)} after dark.",
          events_mod.COVERT, _tier(g))


def _ravage_household(sim, player, tier):
    """Phase 1.1b: a player who is the quarry has a household to lose, and the
    dark arc reaches into it — telegraphed, tier by tier, so every loss is a
    warning as well as a blow. Deterministic (no threat-stream draws) so the
    NPC-facing sim and the victim battery are undisturbed; each strand fires
    only for an asset the player actually holds.
      tier 7 (trespass, inside the home): the larder is ransacked.
      tier 8 (wreck, the livelihood): the garden is trampled, a coop beast
      killed, the home's comfort marred.
    """
    lost = []
    if tier >= 7 and sim.player_larder:
        sim.player_larder = {}
        lost.append("your larder is ransacked — the winter stores strewn "
                    "and spoiled")
    if tier >= 8:
        g = sim.player_garden
        if g and g.get("mature") and not g.get("withered"):
            g["withered"] = True
            g["mature"] = False
            lost.append("your garden is trampled to ruin")
        live_rows = [p for p in sim.player_plots if not p.get("dead")]
        if live_rows:
            for p in live_rows:
                p["dead"] = True
            lost.append("your crop rows are torn up by the root")
        if sim.player_animals:
            beast = sim.player_animals.pop(0)
            lost.append(f"your {beast.get('kind', 'hen')} is found dead in "
                        f"the coop")
        if sim.player_dwelling in ("rented", "owned") and sim.player_comfort:
            sim.player_comfort = max(0, sim.player_comfort - 1)
            lost.append("your home is fouled — comfort you had built, undone")
    for line in lost:
        moods.remember(sim, player, "fear", 0.6,
                       "their home and living were violated", [])
        _note_player(sim, player, line + ".")


def _do_trespass(sim, r, g, s, target, observers):
    s.done = True
    place = target.home
    sim.town.remember(place, sim.tick, "someone had been inside, uninvited")
    # the thief takes the token the target treasures MOST — attachment violated;
    # the grief scales with how loved it was (phase 1e keepsakes).
    from . import keepsakes
    took = keepsakes.plunder(sim, r, target)
    rumor.inject(sim, "someone", "was seen lurking near", place, place,
                 "in the night", sim.residents, juiciness=0.85,
                 note=f"{place} was entered in the night — a shutter forced"
                      + (f"; {took} is gone." if took else "."))
    moods.remember(sim, target, "fear", 0.7,
                   "someone had been inside their home", [r.rid])
    g.log.append((sim.tick, f"got inside {first(target)}'s home"
                            + (f" and took {took}" if took else "")))
    _note_player(sim, target, "your shutter's been forced and your things "
                 "disturbed — someone was inside while you slept out.")
    if target.is_player:
        _ravage_household(sim, target, _tier(g))
    _emit(sim, "trespass", r, target, place,
          f"{first(target)}'s home was entered in the night.",
          events_mod.COVERT, _tier(g))


def _do_wreck(sim, r, g, s, target, observers):
    s.done = True
    place = target.workplace or target.home
    target.wealth = max(0.0, target.wealth - sim.tuning.plots.sabotage_damage)
    sim.town.remember(place, sim.tick, "the works were wrecked here")
    sim.record("sabotage", target, None,
               f"{place} was WRECKED in the night — {first(target)} is ruined "
               f"for weeks. By whom, no one saw.")
    rumor.inject(sim, "someone", "was seen lurking near", place, place,
                 "after dark", sim.residents, juiciness=0.85,
                 note=f"{place} was wrecked in the night — by someone.")
    if sim.stream("threat").random() < 0.3:
        w = sim.stream("threat").choice([o for o in sim.residents
                                         if o.alive and o is not r])
        rumor.inject(sim, r.name, "was seen lurking near", place, place,
                     "after dark", [w], juiciness=0.85, subject_rid=r.rid)
    g.log.append((sim.tick, f"wrecked {first(target)}'s livelihood"))
    _note_player(sim, target, f"your livelihood's been wrecked in the night — "
                 f"ruinous, deliberate.")
    if target.is_player:
        _ravage_household(sim, target, _tier(g))
    _emit(sim, "wreck", r, target, place,
          f"{first(target)}'s trade was wrecked in the night.",
          events_mod.PUBLIC, _tier(g))


def _do_assault(sim, r, g, s, target, observers):
    """The ladder's top. Reached only after sustained pressure through the
    telegraphing rungs below — never a bolt from the blue."""
    s.done = True
    g.state = "done"
    director.note_outcome(sim, g, "struck")
    if target.is_player:
        sim.player_slain = {
            "tick": sim.tick, "by": r.rid,
            "text": f"{first(r)} was waiting in the dark, and this time did "
                    f"not slip away. You had seen them circling for days — "
                    f"the watching, the notes, the forced shutter — and the "
                    f"reckoning came all the same."}
        _emit(sim, "strike", r, target, r.location,
              f"{first(r)} struck at {first(target)} (the player).",
              events_mod.LOCAL, 9)
        return
    # an NPC victim: violence lands, and the town wakes to it
    sim.record("disappearance", target, r,
               f"{first(target)} came to harm in the night — and {first(r)} "
               f"had been circling them for weeks.")
    seers = _witnesses(sim, r, target)
    rumor.inject(sim, r.name, "was seen lurking near", target.home,
                 target.home, "that night", seers or sim.residents[:3],
                 juiciness=0.95, subject_rid=r.rid, object_rid=target.rid)
    if sim.stream("threat").random() < 0.6:
        sim._die(target)
    _emit(sim, "strike", r, target, target.home,
          f"{first(r)} struck at {first(target)}.", events_mod.PUBLIC, 9)


goals_mod.HANDLERS.update({
    "brood": _do_brood, "loiter": _do_loiter, "probe": _do_probe,
    "malign": _do_malign, "threaten": _do_threaten, "stalk": _do_stalk,
    "trespass": _do_trespass, "wreck": _do_wreck, "assault": _do_assault,
})
