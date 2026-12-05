#!/usr/bin/env python3
"""
Hollow Hearth — the town's ledger against you
=============================================
Phase 0.9: the symmetric half of the game. The player's doings generate
sightings, traces, and gossip exactly like anyone else's — and the constable
builds a case against the player with the same motive/means/opportunity logic
the player uses on suspects.

  - record_crime()   ground truth of a snooping act (rummage / mail / break-in),
                     plus the immediate "caught red-handed" fact if witnessed.
  - daily()          traces surface, rent falls due, shifts are missed, the
                     culprit may frame you, and the constable weighs the case.
  - The verdict: cited facts you truly committed convict you (JAIL = game
    over). False facts get the ALIBI TEST — the town's honest sightings of you
    at the claimed hour, weighed in your favor. Cleared, the accusation
    rebounds; unclearable, you hang for another's lie (also game over — the
    report tells the truth).

Imports only core + rumor; called from sim.step's daily hooks and player verbs.
"""

from .core import (first, clamp, clampi, drama, day_of, phase_of, hour_of,
                  TICKS_PER_DAY, TICKS_PER_HOUR)
from . import rumor

CRIME_TEXT = {
    "rummage":  ("going through {v}'s midden", "someone had been through "
                 "{v}'s midden and yard"),
    "mail":     ("at letters that were not theirs", "letters at the Post "
                 "Office had been opened and clumsily resealed"),
    "break_in": ("inside {v}'s cottage uninvited", "{v}'s cottage was entered "
                 "in their absence — a shutter forced"),
}


def get_player(sim):
    return next((r for r in sim.residents if r.is_player), None)


# ============================================================== ground truth
def record_crime(sim, player, kind, victim, place, witnesses):
    """A snooping act happened. Witnessed -> a caught-red-handed fact spreads
    at once. Unseen -> it may still leave a trace, discovered later."""
    jt = sim.tuning.justice
    crime = {"tick": sim.tick, "kind": kind,
             "victim": victim.rid if victim else -1, "place": place,
             "day": day_of(sim.tick), "phase": phase_of(sim.tick),
             "seen": bool(witnesses), "trace": False, "traced": False,
             "discovered": bool(witnesses)}
    caught_doing, _ = CRIME_TEXT[kind]
    vname = first(victim) if victim else place
    if witnesses:
        f = rumor.inject(
            sim, player.name, "was caught red-handed", vname, place, "in the "
            "act", witnesses, juiciness=jt.caught_juiciness,
            subject_rid=player.rid, kind="crime",
            note=f"{first(player)} was caught {caught_doing.format(v=vname)}.")
        sim.crime_lineages[f.lineage] = len(sim.player_crimes)
        if victim:
            victim.rel(player.rid).affinity = clampi(
                victim.rel(player.rid).affinity - jt.owner_fury_affinity)
            victim.rel(player.rid).trust = clampi(
                victim.rel(player.rid).trust - jt.owner_fury_affinity)
        sim.chron("suspicion",
                  f"{first(player)} was caught {caught_doing.format(v=vname)} "
                  f"— {first(witnesses[0])} saw everything.")
        sim.player_notices.append(
            f"You were seen. By morning the whole town will have the tale.")
    else:
        base = jt.rummage_trace_chance if kind == "rummage" else jt.trace_chance
        crime["trace"] = sim.rng.random() < base
        if crime["trace"]:
            crime["traced"] = sim.rng.random() < jt.trace_to_player_chance
    sim.player_crimes.append(crime)
    return crime


# ============================================================== daily upkeep
def daily(sim):
    player = get_player(sim)
    if player is None:
        return
    _surface_traces(sim, player)
    _report_crimes(sim, player)
    _collect_rent(sim, player)
    _check_shifts(sim, player)
    _favors_daily(sim, player)
    _friend_tips(sim, player)
    _slander_fallout(sim, player)
    _parish_relief(sim, player)
    _prowl_suspicion(sim, player)
    _garden_daily(sim, player)
    _burgle_player(sim, player)
    _maybe_frame(sim, player)
    if sim.mystery:
        sim.mystery.culprit_moves(sim)
    _campaign(sim, player)
    if player.alive and not sim.player_jailed:
        _weigh_the_case(sim, player)


# ============================================================ W7: household
def _garden_daily(sim, player):
    ht = sim.tuning.homes
    g = sim.player_garden
    if not g or g.get("withered"):
        return
    d = day_of(sim.tick)
    since_tend = d - g["tended"]
    if since_tend > ht.garden_tend_days:
        g["withered"] = True
        g["mature"] = False
        sim.player_notices.append(
            "Your garden has gone over to weeds — untended too long.")
    elif since_tend == ht.garden_tend_days:
        sim.player_notices.append(
            "Weeds are creeping into the garden — tend it soon, or lose it.")
    elif not g["mature"] and d - g["planted"] >= ht.garden_grow_days:
        g["mature"] = True
        sim.player_notices.append(
            "The garden has come in: greens, roots, and enough to eat "
            "free at your own table.")


def _burgle_player(sim, player):
    """Once you have a home and a purse, you're worth robbing — the same
    desperation machinery, pointed back at you."""
    ht = sim.tuning.homes
    if (sim.player_dwelling not in ("rented", "owned")
            or not player.alive
            or player.wealth < ht.burglary_wealth_min
            or sim.rng.random() > ht.burglary_chance):
        return
    burglars = [r for r in sim.residents
                if r.alive and not r.is_player and r.wealth < 15
                and (r.has("cunning") or r.has("greedy"))]
    if not burglars:
        return
    b = sim.rng.choice(burglars)
    loss = min(ht.burglary_loss, player.wealth)
    player.wealth -= loss
    b.wealth += loss
    sim.player_notices.append(
        f"Your cottage was turned over in the night — £{loss:g} gone from "
        f"the tin. The shutter hangs forced.")
    from . import rumor as rumor_mod
    if sim.rng.random() < ht.burglary_trace_chance:
        rumor_mod.inject(sim, b.name, "was seen lurking near", player.home,
                         player.home, "in the night", [player],
                         juiciness=0.8, subject_rid=b.rid,
                         note=f"A neighbour glimpsed {first(b)} by your "
                              f"fence in the night.")
        sim.player_notices.append(
            f"A neighbour murmurs: {first(b)} was seen by your fence. "
            f"You could report it.")
    sim.chron("suspicion", f"{first(player)}'s cottage was robbed in the "
                           f"night; the town clucks and bars its doors.")


# ============================================================ W13: campaign
def _campaign(sim, player):
    """One town, many cases: when a case's story ends — solved, prevented,
    fizzled, or gone cold — trouble eventually finds the valley again."""
    m = sim.mystery
    ct = sim.tuning.campaign
    if (m is None or not sim.tuning.pacing.acts_enabled
            or sim.story_act < 3 or not player.alive):
        return
    if m.closed_tick is None:
        if m.resolved:
            m.closed_tick = sim.tick
        elif m.goal.state == "failed":
            m.closed_tick = sim.tick
            _tell_near_miss(sim, player, m)
        elif m.event_fired and m.event_day > 0 and \
                day_of(sim.tick) - m.event_day > ct.cold_case_cooldown_days:
            m.closed_tick = sim.tick
            m.cold = True
            sim.chron("event", "The trail has gone cold; the town speaks "
                               "of it only in low voices now.")
        return
    cooldown = (ct.cold_case_cooldown_days if m.cold
                else ct.case_cooldown_days) * TICKS_PER_DAY
    if sim.tick - m.closed_tick < cooldown:
        return
    V, C = m.cast["victim"], m.cast["culprit"]
    sim.cold_cases.append({
        "case": sim.case_count, "template": m.template,
        "victim": V.name, "culprit": C.name,
        "outcome": ("resolved" if m.resolved else
                    "cold" if m.cold else "collapsed")})
    living = [r for r in sim.residents if r.alive and not r.is_player]
    if len(living) < 6:
        return                           # too few left for new trouble
    sim.case_count += 1
    from .mystery import Mystery
    new = Mystery(sim)
    new.open_act3(sim)
    sim.mystery = new
    sim.chron("event", "Trouble does not sleep long in the valley: "
                       "something new is moving under the surface.")


def _tell_near_miss(sim, player, m):
    """A plan that fizzles should still read as a story: once the danger has
    passed, the town pieces together what nearly happened. (If the player's
    own warning held it off, goals._credit_prevention has already said so.)"""
    V, C = m.cast["victim"], m.cast["culprit"]
    if V.warned and V.warned_by == player.rid:
        return
    done = [s.kind for s in m.goal.steps if s.done]
    signs = []
    if "acquire" in done:
        signs.append(f"bought {m.means}")
    if "confront" in done:
        signs.append(f"had words with {first(V)} in front of folk")
    if "scout" in done:
        signs.append("was seen where they had no business after dark")
    if "settle" in done or "letter" in done:
        signs.append("put their affairs in order as if for a long road")
    how = (f"{first(C)} " + (", ".join(signs[:-1]) + " and " + signs[-1]
                            if len(signs) > 1 else signs[0])
           if signs else f"{first(C)} was brooding on something")
    if m.template == "departure":
        sim.chron("event", f"Whatever drove {first(C)} to think of leaving "
                           f"has passed; they stay.")
        sim.player_notices.append(
            f"It comes out in the telling: {how}. Whatever they meant to run "
            f"from, they never went.")
        return
    sim.chron("event", f"The dread over {first(V)} lifts; whatever "
                       f"{first(C)} meant by them never came to pass.")
    sim.player_notices.append(
        f"It comes out in the telling: {how}. Whatever was meant for "
        f"{first(V)} never found its moment. A near thing.")


def _report_crimes(sim, player):
    """A villager who KNOWS the player did it doesn't wait for gossip to
    wander — they walk it to the Watch House. Conviction no longer depends
    on the luck of the rumor net."""
    constable = _constable(sim)
    if constable is None:
        return
    for r in sim.residents:
        if r.is_player or not r.alive or r is constable:
            continue
        for f in r.knows.values():
            if (f.kind == "crime" and f.subject_rid == player.rid
                    and f.lineage in sim.crime_lineages
                    and f.lineage not in constable.knows):
                constable.knows[f.lineage] = f.copy()
                sim.chron("suspicion",
                          f"{first(r)} goes to the Watch House about "
                          f"{first(player)}.")
                return                   # one grievance reaches the law per day


# ================================================================== favors
def _favors_daily(sim, player):
    """NPCs in trouble ask the player for help — the trust ladder with
    content. Requests lapse if ignored, and that is remembered."""
    ft = sim.tuning.favors
    d = day_of(sim.tick)
    for fv in sim.favors:
        if not fv["done"] and not fv.get("lapsed") and d > fv["deadline"]:
            fv["lapsed"] = True
            asker = sim.byid(fv["asker"])
            if asker and asker.alive:
                asker.rel(player.rid).affinity = clampi(
                    asker.rel(player.rid).affinity - ft.lapse_affinity)
                sim.player_notices.append(
                    f"You never helped {first(asker)}. It is remembered.")
    if not player.alive or sim.player_jailed:
        return
    open_favors = sum(1 for fv in sim.favors
                      if not fv["done"] and not fv.get("lapsed"))
    if open_favors >= 2 or sim.rng.random() > ft.request_chance:
        return
    cands = [r for r in sim.residents
             if r.alive and not r.is_player
             and r.rel(player.rid).affinity > 0]
    if not cands:
        return
    hard_up = [r for r in cands if r.wealth < 20]
    if hard_up and sim.rng.random() < 0.6:
        asker = sim.rng.choice(hard_up)
        amount = round(sim.rng.uniform(ft.loan_min, ft.loan_max), 1)
        sim.favors.append({"kind": "loan", "asker": asker.rid, "target": -1,
                           "amount": amount, "deadline": d + ft.deadline_days,
                           "done": False})
        sim.player_notices.append(
            f"{first(asker)} takes you aside: a hard week — could you lend "
            f"£{amount:g}? (lend {first(asker).lower()})")
    else:
        asker = sim.rng.choice(cands)
        others = [r for r in sim.residents
                  if r.alive and not r.is_player and r is not asker]
        if not others:
            return
        target = sim.rng.choice(others)
        sim.favors.append({"kind": "delivery", "asker": asker.rid,
                           "target": target.rid, "amount": 0.0,
                           "deadline": d + ft.deadline_days, "done": False})
        sim.player_notices.append(
            f"{first(asker)} asks a kindness: carry a parcel to "
            f"{first(target)} when you can. (deliver "
            f"{first(target).lower()})")


def _prowl_suspicion(sim, player):
    """Wrongful suspicion, made reachable (playtest finding A). The M3 path in
    mystery.aftermath needs a completed crime AND the player at the scene that
    night — but plots usually collapse, so it rarely fired. Here the eye turns
    BEFORE any deed: a newcomer who prowls the threatened victim (rummaging
    their yard, or glimpsed near the site after dark) while a plot is live
    draws the constable's questions — telegraphed, and a real step toward being
    blamed for another's crime if it does come."""
    m = sim.mystery
    if (m is None or sim.player_jailed or not player.alive
            or m.event_fired or sim.story_act < 3
            or m.goal.state != "active"):
        return
    constable = _constable(sim)
    victim = m.cast.get("victim")
    if constable is None or victim is None or player.rid in constable.wary_of:
        return
    # the player has prowled the victim (caught or traced rummaging / breaking
    # into their home), OR an honest soul saw them near the site after dark
    suspicious = player.rid in victim.wary_of or any(
        c["victim"] == victim.rid for c in sim.player_crimes)
    seen_by = None
    if not suspicious:
        for o in sim.residents:
            if o.is_player or not o.alive:
                continue
            for s in o.sightings:
                if (s.who == player.rid and s.where in (m.site, victim.home)
                        and phase_of(s.tick) == "night"
                        and sim.tick - s.tick < 3 * TICKS_PER_DAY):
                    seen_by = o
                    break
            if seen_by:
                break
        suspicious = seen_by is not None
    if not suspicious:
        return
    constable.wary_of.add(player.rid)
    constable.vigil = (player.rid, sim.tick + 2 * TICKS_PER_DAY)
    where = m.site if seen_by else f"{first(victim)}'s place"
    sim.chron("suspicion",
              f"{first(constable)} has heard the newcomer keeps odd hours "
              f"about {where} — and wonders what business a stranger has there "
              f"with the valley so uneasy.")
    sim.player_notices.append(
        f"{first(constable)} stops you, hard-eyed: what takes you prowling "
        f"about {where}, with everyone on edge? A stranger seen where trouble "
        f"is brewing is the first the town will blame if it comes. Mind how "
        f"it looks.")


def _parish_relief(sim, player):
    """The survival floor (playtest finding E): a resident down to nothing is
    not left to starve. The parish presses a few coins on the destitute — not
    a living, but a hand off the ground, so a run of bad luck need not spiral
    into the gutter with no way back."""
    lt = sim.tuning.life
    if not player.alive or sim.player_jailed:
        return
    d = day_of(sim.tick)
    if player.wealth > lt.parish_wealth_max:
        return
    if d - sim.player_relief_day < lt.parish_period_days:
        return
    sim.player_relief_day = d
    player.wealth += lt.parish_relief
    keeper = next((r for r in sim.residents
                   if r.role in ("parson", "constable") and r.alive), None)
    who = first(keeper) if keeper else "the parish"
    sim.player_notices.append(
        f"{who} presses £{lt.parish_relief:g} into your hand — parish relief "
        f"for the hard-up. “No one goes without in this valley, not while "
        f"there's a loaf to share.”")


def _slander_fallout(sim, player):
    """Player rumor-mongering is no longer free (playtest finding D). A lie the
    player planted can be traced back to them — the more they've told and the
    lower their standing, the likelier the town catches them. When it does, a
    believed rumor forms ABOUT the player (so the ordinary reputation press
    does the standing damage, symmetric with any slandered soul), their name
    takes a direct hit, and the wronged party earns a grudge that can grow."""
    jt = sim.tuning.justice
    if not player.alive or sim.player_jailed:
        return
    open_lies = [v for (t, liar, mode, v) in sim.lies_told
                 if liar == player.rid and mode == "player"
                 and v.lineage not in sim.slander_exposed]
    if not open_lies:
        return
    heat = jt.slander_expose_base * len(open_lies)
    heat *= max(0.3, 1.0 - player.standing() / 150.0)   # a name buys some doubt
    if sim.rng.random() > heat:
        return
    v = open_lies[0]
    sim.slander_exposed.add(v.lineage)
    target = sim.byid(v.subject_rid)
    tname = first(target) if target else "a neighbour"
    audience = [o for o in sim.residents
                if o.alive and not o.is_player][:5]
    rumor.inject(sim, player.name, "had a bitter quarrel with", tname,
                 "the tavern", "of late", audience, juiciness=0.8,
                 subject_rid=player.rid,
                 note=f"{first(player)} was caught putting ugly, baseless "
                      f"talk about {tname} about town — a spreader of poison.")
    player.reputation = clampi(player.reputation - jt.slander_spread_hit,
                               -50, 50)
    if target and target.alive:
        target.rel(player.rid).affinity = clampi(
            target.rel(player.rid).affinity - jt.slander_grudge)
        from . import drives
        ds = drives._ds(sim, target.rid, player.rid)
        ds["grievance"] = clamp(ds["grievance"] + jt.slander_grievance)
    sim.chron("suspicion",
              f"It comes out that {first(player)} has been spreading poison "
              f"about {tname} — and the town marks them for it.")
    sim.player_notices.append(
        f"Word's got round that YOU started the ugly talk about {tname}. "
        f"Folk look at you differently now — your own name pays for it.")


def _friend_tips(sim, player):
    """Phase 1.1a: a friend who fears for the valley brings the player what
    they've seen — unbidden. The web of trust you build IS the way in: a
    played investigator no longer depends on stumbling across a lead (the
    G1 complaint), because the people who think well of you tell you things.
    Only alarming knowledge travels this way, and only from real friends."""
    from . import suspicion as susp
    pt = sim.tuning.player
    lt = sim.tuning.life
    if not player.alive or sim.player_jailed:
        return
    rng = sim.stream("friendtip")
    if rng.random() > pt.friend_tip_chance:
        return
    friends = [r for r in sim.residents
               if r.alive and not r.is_player
               and r.rel(player.rid).trust >= lt.friend_trust]
    rng.shuffle(friends)
    for friend in friends:
        fresh = [f for f in friend.knows.values()
                 if f.lineage not in player.knows and f.subject_rid >= 0
                 and f.subject_rid != player.rid
                 and (f.kind in ("crime", "clue")
                      or f.juiciness >= sim.tuning.suspicion.alarm_juiciness
                      or drama(f) >= sim.tuning.suspicion.watch_drama_min)]
        if not fresh:
            continue
        f = max(fresh, key=lambda f: (f.kind in ("crime", "clue"),
                                      f.juiciness, drama(f)))
        copy = f.copy()
        copy.heard_from = friend.rid
        rumor.receive(sim, player, copy)
        subj = sim.byid(f.subject_rid)
        about = first(subj) if subj else "someone"
        sim.player_notices.append(
            f"{first(friend)} takes you aside — they trust you, and they're "
            f"uneasy: “{f.text()}” (about {about})")
        return                           # one friend unburdens themselves a day


def _surface_traces(sim, player):
    """Yesterday's unseen snooping gets noticed by its victims."""
    jt = sim.tuning.justice
    for i, c in enumerate(sim.player_crimes):
        if c["discovered"] or not c["trace"]:
            continue
        if sim.tick - c["tick"] < TICKS_PER_HOUR * 6:
            continue                     # not before the next morning
        c["discovered"] = True
        victim = sim.byid(c["victim"])
        vname = first(victim) if victim else c["place"]
        _, found_txt = CRIME_TEXT[c["kind"]]
        holders = [r for r in ([victim] if victim else [])
                   + [_constable(sim)] if r]
        if c["traced"]:
            f = rumor.inject(
                sim, player.name, "was caught red-handed", vname, c["place"],
                "by what they left behind", holders,
                juiciness=jt.trace_juiciness, subject_rid=player.rid,
                kind="crime", day=c["day"], phase=c["phase"],
                note=f"{found_txt.format(v=vname)} — and a token dropped "
                     f"there traces to {first(player)}.")
            sim.crime_lineages[f.lineage] = i
            if victim:
                victim.wary_of.add(player.rid)
            sim.chron("suspicion",
                      f"{found_txt.format(v=vname)[0].upper()}"
                      f"{found_txt.format(v=vname)[1:]} — and something left "
                      f"behind points at {first(player)}.")
        else:
            rumor.inject(
                sim, "someone", "was seen lurking near", c["place"],
                c["place"], "in the night", holders,
                juiciness=jt.trace_juiciness * 0.8, kind="crime",
                day=c["day"], phase=c["phase"],
                note=f"{found_txt.format(v=vname)[0].upper()}"
                     f"{found_txt.format(v=vname)[1:]} — by whom, no one "
                     f"knows.")
            sim.chron("suspicion",
                      f"{found_txt.format(v=vname)[0].upper()}"
                      f"{found_txt.format(v=vname)[1:]}.")


def _collect_rent(sim, player):
    lt = sim.tuning.life
    d = day_of(sim.tick)
    if d <= 1 or (d - 1) % lt.rent_period_days != 0 or not player.alive:
        return
    if sim.player_dwelling in ("owned", "spouse"):
        return                           # no landlord over your own hearth
    on_tavern = sim.player_dwelling == "tavern"
    base = lt.rent if on_tavern else sim.tuning.homes.cottage_rent
    dwelling_noun = "room at the Tavern" if on_tavern else "cottage"
    keeper = next((r for r in sim.residents
                   if r.role == "tavern keeper" and r.alive), None)
    due = base + sim.player_arrears
    if player.wealth >= due:
        player.wealth -= due
        if keeper:
            keeper.wealth += due
        sim.player_arrears = 0.0
        if player.homeless:
            player.homeless = False
            sim.player_notices.append(
                f"Arrears settled — your old {dwelling_noun} is yours again.")
        else:
            sim.player_notices.append(f"Rent day: £{due:g} to the tavern "
                                      f"keeper. £{player.wealth:.1f} left.")
    elif on_tavern and player.homeless and due >= lt.arrears_writeoff:
        # the debt has run past what the keeper will carry: they let the room for
        # good and write off what's owed. A hard exit from the arrears spiral —
        # you owe nothing now (so the roots path reopens: home rent), but the town
        # marks you the lodger who skipped a debt.
        sim.player_arrears = 0.0
        player.reputation = clampi(
            player.reputation - lt.arrears_standing_hit, -50, 50)
        sim.chron("event", f"{first(player)}'s room at the Tavern is let for "
                           f"good — the keeper writes off the debt, and mutters "
                           f"about it to whoever will listen.")
        sim.player_notices.append(
            f"The tavern keeper has given up on you as a lodger and written off "
            f"the £{due:g} — you owe nothing now, though the town knows you "
            f"skipped it. A cottage of your own is the only roof left to seek "
            f"('home rent').")
    else:
        sim.player_arrears = due
        if not player.homeless:
            player.homeless = True
            if keeper:
                keeper.rel(player.rid).affinity = clampi(
                    keeper.rel(player.rid).affinity - 10)
            sim.chron("event", f"{first(player)} cannot make the rent; the "
                               f"{dwelling_noun} is let to another.")
            sim.player_notices.append(
                f"You cannot make the rent (£{due:g} owed). No room tonight — "
                f"you sleep where you can, and folk notice who walks late. "
                f"(pay what you can with 'pay rent'; 'labor' for day-work)")


def _check_shifts(sim, player):
    lt, mt = sim.tuning.life, sim.tuning.mastery
    if not player.job or player.job_fired or not player.alive:
        return
    yesterday = day_of(sim.tick) - 1
    if yesterday < 1:
        return
    if yesterday <= sim.player_job_day:
        return                           # the day you were taken on is free
    if yesterday in sim.player_worked:
        player.missed_shifts = 0
        return
    # a farmhand who spent the day working their OWN land was still at farm
    # labour — the trade doesn't dismiss them for it (playtest finding F)
    if player.job == "farmhand" and yesterday in sim.player_farmed:
        player.missed_shifts = 0
        return
    player.missed_shifts += 1
    if player.missed_shifts >= lt.missed_shift_limit:
        if player.job_rank > 1:
            # earned standing absorbs the blow: demoted, not dismissed
            player.job_rank -= 1
            player.job_shifts = mt.rank2_shifts if player.job_rank == 2 else 0
            player.missed_shifts = 0
            sim.player_notices.append(
                f"One shift too many gone undone: you are DEMOTED at the "
                f"{player.job}'s work. The slate is wiped — but so is the "
                f"rank you had earned.")
            return
        player.job_fired = True
        if player.job not in player.fired_from:
            player.fired_from.append(player.job)
        sim.player_fired_days[player.job] = day_of(sim.tick)
        sim.chron("event", f"{first(player)} has been dismissed — the "
                           f"{player.job}'s work went undone once too often.")
        sim.player_notices.append(
            f"You are dismissed from your post as {player.job}. The wage "
            f"stops; the rent will not. (In {lt.rehire_days} days, hat in "
            f"hand, they may take you back.)")
    else:
        sim.player_notices.append(
            f"You missed yesterday's shift ({player.missed_shifts} of "
            f"{lt.missed_shift_limit} before dismissal).")


def _maybe_frame(sim, player):
    """A culprit who feels the player closing in may plant a lie that puts
    the player near the site after dark. Rare, dialed, and defensible —
    if the town has honestly seen you elsewhere."""
    jt = sim.tuning.justice
    if sim.player_framed or not sim.mystery or not player.alive:
        return
    C = sim.mystery.cast.get("culprit")
    if not C or not C.alive:
        return
    if C.suspicion < jt.frame_threshold or player.rid not in C.wary_of:
        return
    if sim.rng.random() > jt.frame_chance:
        return
    sim.player_framed = True
    site = sim.mystery.site
    holders = [r for r in [_constable(sim)] if r]
    holders += [o for o in sim.residents
                if o.alive and not o.is_player and o is not C
                and o.has("gossipy")][:2]
    f = rumor.inject(
        sim, player.name, "was seen lurking near", site, site, "after dark",
        holders, juiciness=0.85, subject_rid=player.rid, truth=False,
        deliberate=True, liar=C.rid, kind="crime",
        day=max(1, day_of(sim.tick) - 1), phase="night",
        note=f"{first(player)} was seen prowling near {site} after dark — "
             f"or so the whisper goes.")
    sim.lies_told.append((sim.tick, C.rid, "frame", f))
    sim.chron("suspicion", f"An ugly whisper is going round about "
                           f"{first(player)} — someone started it on purpose.")


def _constable(sim):
    return next((r for r in sim.residents
                 if r.role == "constable" and r.alive), None)


def _weigh_the_case(sim, player):
    """The constable weighs what they hold against the player. Any cited
    fact the player truly committed convicts. False facts face the alibi
    test: honest sightings of the player elsewhere at that hour clear them."""
    jt = sim.tuning.justice
    constable = _constable(sim)
    if constable is None:
        return
    evidence = [f for f in constable.knows.values()
                if f.kind == "crime" and f.subject_rid == player.rid]
    if not evidence:
        return
    direct = [f for f in evidence if f.lineage in sim.crime_lineages]
    if not direct and len(evidence) < jt.evidence_min:
        return

    guilty = [f for f in evidence if f.lineage in sim.crime_lineages]
    if guilty:
        sim.player_jailed = {
            "tick": sim.tick, "wrongful": False,
            "charges": [f.text() for f in evidence],
            "text": f"{first(constable)} lays it out before the village — not "
                    f"the mystery you were chasing, but your own prowling, "
                    f"seen and traced: going where you had no right. It "
                    f"holds. You are taken to the lock-up."}
        sim.chron("event", f"{first(constable)} arrests {first(player)} for "
                           f"prowling — caught going where they had no right.")
        return

    # every cited fact is false — weigh the town's honest sightings of you
    cleared_all = True
    for f in evidence:
        witnesses = 0
        for o in sim.residents:
            if o.is_player or not o.alive:
                continue
            for s in o.sightings:
                if (s.who == player.rid and day_of(s.tick) == f.day
                        and phase_of(s.tick) == f.phase
                        and s.where != f.place):
                    witnesses += 1
                    break
        if witnesses < jt.alibi_sightings_min:
            cleared_all = False
    if cleared_all:
        for f in evidence:
            constable.knows.pop(f.lineage, None)
        liars = {f.liar_rid for f in evidence
                 if f.deliberate and f.liar_rid >= 0}
        sim.chron("suspicion",
                  f"{first(constable)} put the stories about {first(player)} "
                  f"to the town's own eyes — and the stories fell apart.")
        sim.player_notices.append(
            "The constable came asking hard questions, but honest folk had "
            "seen you elsewhere. You are cleared — and someone's lie just "
            "failed.")
        for lrid in liars:
            liar = sim.byid(lrid)
            if liar:
                liar.suspicion = clamp(liar.suspicion + 0.25)
                constable.wary_of.add(lrid)
                sim.chron("suspicion",
                          f"{first(constable)} now wonders where that tale "
                          f"about {first(player)} began...")
    else:
        sim.player_jailed = {
            "tick": sim.tick, "wrongful": True,
            "charges": [f.text() for f in evidence],
            "text": f"{first(constable)} lays the accusations before the "
                    f"village. They are lies — but no honest soul saw you "
                    f"elsewhere that night, and the town wants someone to "
                    f"blame. You are taken to the lock-up, innocent."}
        sim.chron("event", f"{first(constable)} arrests {first(player)} on "
                           f"tales that happen to be false — but no one can "
                           f"say otherwise.")
