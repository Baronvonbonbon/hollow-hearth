#!/usr/bin/env python3
"""
Hollow Hearth — the information system
======================================
Everything about how knowledge moves and rots. Three layers:

1. ORGANIC DRIFT — honest retelling still mutates details (the telephone game).
2. MOTIVATED LYING — agents *choose* to distort at share time: soften to
   protect themselves or someone dear, smear an enemy, or deflect/frame a
   third party when the fact implicates them. Lies are tagged (`deliberate`,
   `liar_rid`) as hidden ground truth, so a run can be audited afterwards.
3. REACTIONS — when a rumor's subject hears what's being said about them:
   distress, (mis)attribution of who spread it, confrontation or public
   denial, reputation damage, and — if it touches a secret — a suspicion spike.

All functions take the sim as first argument; nothing here holds state.
"""

from .core import (Fact, RUMOR_VERBS, RUMOR_PLACES, RUMOR_WHENS, PHASES, drama,
                  contradicts, first, clamp, clampi, day_of, phase_of)


# ============================================================== construction
def inject(sim, subject, verb, obj, place, when, holders, juiciness,
           subject_rid=-1, object_rid=-1, truth=True, deliberate=False,
           liar=-1, kind="sighting", day=None, phase=None, note=""):
    """Mint a new fact lineage and hand it to `holders`. Unless told
    otherwise, the fact is stamped with the sim's current day/phase."""
    f = Fact(sim.next_lineage, subject, verb, obj, place, when, 1.0, juiciness,
             truth, subject_rid, object_rid, deliberate, liar, kind,
             day_of(sim.tick) if day is None else day,
             phase_of(sim.tick) if phase is None else phase,
             -1, note)
    sim.next_lineage += 1
    for r in holders:
        if r.alive:
            receive(sim, r, f)
    return f


def receive(sim, r, f):
    """Hand a fact to a holder. An exhausted or starving PLAYER may garble
    what they witness or are told — the drift machinery pointed at yourself.
    (Physical clue facts are exempt: paper doesn't blur, memory does.)"""
    if r.is_player and f.kind in ("sighting", "alibi") and not f.note:
        lt = sim.tuning.life
        n = r.needs
        low_spirits = n.get("fun", 1.0) < 0.15
        worn = (n.get("energy", 1.0) < lt.garble_energy
                or n.get("hunger", 1.0) < lt.garble_hunger
                or low_spirits)
        chance = lt.garble_chance if not low_spirits else \
            lt.garble_chance + sim.tuning.justice.low_spirits_garble
        if worn and sim.rng.random() < chance:
            v = organic_retell(sim, f)
            v.heard_from = f.heard_from
            r.knows.setdefault(v.lineage, v)
            if hasattr(sim, "player_notices"):
                sim.player_notices.append(
                    "(You were dead on your feet just then — are you sure "
                    "you got that right?)")
            return
    r.knows.setdefault(f.lineage, f)


# ============================================================== organic drift
def organic_retell(sim, f):
    """Honest retelling: details still drift, fidelity decays."""
    tn = sim.tuning.rumor
    v = f.copy()
    if sim.rng.random() < tn.mutation_chance:
        v.is_truth = False
        v.fidelity *= tn.fidelity_decay_mutated
        what = sim.rng.choice(["verb", "place", "when"])
        if what == "verb":
            i = RUMOR_VERBS.index(v.verb) if v.verb in RUMOR_VERBS else 1
            v.verb = RUMOR_VERBS[max(0, min(len(RUMOR_VERBS) - 1,
                                            i + sim.rng.choice([-1, 1])))]
        elif what == "place":
            v.place = sim.rng.choice(RUMOR_PLACES)
        else:
            v.when = sim.rng.choice(RUMOR_WHENS)
            # a garbled 'when' can shift the remembered time itself —
            # which is how honest error manufactures FALSE contradictions
            if v.day >= 0 and sim.rng.random() < tn.time_garble_chance:
                if sim.rng.random() < 0.5:
                    v.day = max(1, v.day + sim.rng.choice([-1, 1]))
                else:
                    v.phase = sim.rng.choice(PHASES)
    else:
        v.fidelity *= tn.fidelity_decay_intact
    return v


# ============================================================= motivated lies
def _shift_verb(v, delta):
    if v.verb in RUMOR_VERBS:
        i = RUMOR_VERBS.index(v.verb)
        v.verb = RUMOR_VERBS[max(0, min(len(RUMOR_VERBS) - 1, i + delta))]


def _frame_target(sim, speaker, fact):
    """Whom would the speaker rather this was about?"""
    # never reframe the tale onto the person it is already ABOUT, nor onto
    # its object — that would read as "X came to blows with X".
    barred = {fact.subject_rid, fact.object_rid, speaker.rid}
    if (sim.mystery and sim.mystery.cast
            and speaker is sim.mystery.cast.get("culprit")):
        rh = sim.mystery.cast.get("red_herring")
        if rh and rh.alive and rh.rid not in barred:
            return rh
    tn = sim.tuning.deception
    disliked = [(rel.affinity, oid) for oid, rel in speaker.rels.items()
                if rel.affinity < tn.frame_dislike_max
                and oid not in barred]
    if disliked:
        disliked.sort()
        target = sim.byid(disliked[0][1])
        if target and target.alive:
            return target
    others = [r for r in sim.residents if r.alive and r.rid not in barred]
    return sim.rng.choice(others) if others else None


def choose_mode(sim, speaker, fact):
    """Pick truthful / soften / smear / deflect, weighted by motive & trait."""
    tn = sim.tuning.deception
    w = {"truthful": tn.truthful_base
         + (tn.honest_bonus if speaker.has("honest") else 0)}
    subj_rel = speaker.rels.get(fact.subject_rid)
    about_self = fact.subject_rid == speaker.rid
    dear = about_self or (subj_rel and (
        subj_rel.bond in ("family", "partner", "close_friend")
        or subj_rel.affinity > tn.soften_affinity_min))

    if dear and drama(fact) >= 2:
        w["soften"] = tn.soften_close
    if subj_rel and (subj_rel.bond in ("rival", "enemy")
                     or subj_rel.affinity < tn.smear_affinity_max):
        w["smear"] = tn.smear_hostile \
            + (tn.smear_hot_bonus if speaker.has("hot_tempered") else 0)
    if about_self and drama(fact) >= tn.deflect_drama_min:
        w["deflect"] = tn.deflect_self
    elif dear and drama(fact) >= tn.deflect_drama_min + 1:
        w["deflect"] = tn.deflect_self * 0.4       # frame to shield an intimate

    lie_mult = tn.honest_lie_mult if speaker.has("honest") else 1.0
    if speaker.has("cunning"):
        lie_mult *= tn.cunning_lie_mult
    for k in ("soften", "smear", "deflect"):
        if k in w:
            w[k] *= lie_mult
    modes, weights = zip(*w.items())
    return sim.rng.choices(modes, weights=weights)[0]


def deliberate_variant(sim, speaker, fact, mode):
    """Build the distorted version the speaker chooses to pass on."""
    v = fact.copy()
    v.deliberate, v.liar_rid = True, speaker.rid
    if mode == "soften":
        _shift_verb(v, -sim.rng.choice([1, 2]))
        v.when = "some while ago"
        v.juiciness = max(0.3, v.juiciness - 0.2)
    elif mode == "smear":
        _shift_verb(v, +sim.rng.choice([1, 2]))
        v.juiciness = min(1.0, v.juiciness + 0.15)
    elif mode == "deflect":
        t = _frame_target(sim, speaker, fact)
        if t is None:
            return organic_retell(sim, fact)
        v.subject, v.subject_rid = t.name, t.rid
    v.is_truth = False
    v.fidelity *= 0.8
    return v


def fabricate_alibi(sim, liar, listeners, day=None, phase="night"):
    """A covert-goal holder plants a false, boring account of their evening.
    Stamped as an ALIBI for last night — so it can mechanically contradict
    any true sighting of them abroad."""
    spot = sim.rng.choice(["the Tavern", "the Church", liar.home])
    f = inject(sim, liar.name, "was seen talking with", "neighbours", spot,
               "all that evening", listeners, juiciness=0.5,
               subject_rid=liar.rid, truth=False, deliberate=True,
               liar=liar.rid, kind="alibi",
               day=(max(1, day_of(sim.tick) - 1) if day is None else day),
               phase=phase)
    sim.chron("rumor", f"{first(liar)} is at pains to mention having spent "
                       f"the whole evening at {spot}.")
    return f


# ==================================================================== sharing
def maybe_share(sim, speaker, listener):
    tn = sim.tuning.rumor
    tellable = [f for f in speaker.knows.values()
                if f.juiciness > tn.tellable_juiciness
                and (speaker.rid, listener.rid, f.lineage) not in sim.told]
    if not tellable:
        return
    fact = max(tellable, key=lambda f: f.juiciness * (1 + 0.3 * drama(f)))
    rel = speaker.rel(listener.rid)
    willing = tn.base_willingness + fact.juiciness * tn.juiciness_factor \
        + (tn.gossipy_bonus if speaker.has("gossipy") else 0) \
        - (tn.secretive_penalty if speaker.has("secretive") else 0) \
        + (tn.friend_bonus if rel.affinity > tn.friend_affinity_min else 0) \
        - (tn.foe_penalty if rel.affinity < tn.foe_affinity_max else 0)
    # a confided secret is guarded — only a gossip or a schemer tends to leak it
    if fact.lineage in sim.secret_lineages:
        willing *= tn.secret_guard_factor
        if speaker.has("gossipy") or speaker.has("cunning"):
            willing *= tn.secret_leak_mult
    # people hesitate (a little) to repeat a rumor to its own subject
    if fact.subject_rid == listener.rid:
        willing *= tn.about_self_mult
    # the guarded clam up entirely about themselves and their doings
    stn = sim.tuning.suspicion
    if speaker.covert_business() and speaker.suspicion > stn.guarded_threshold:
        willing *= stn.guard_share_mult
    if sim.rng.random() > willing:
        return
    sim.told.add((speaker.rid, listener.rid, fact.lineage))
    sim.told_log.append((speaker.rid, listener.rid, fact.lineage))

    # betrayal: passing on a secret entrusted to you
    subj = sim.secret_lineages.get(fact.lineage)
    if subj is not None and speaker.rid != subj and listener.rid != subj:
        victim = sim.byid(subj)
        if victim:
            victim.rel(speaker.rid).trust = clampi(victim.rel(speaker.rid).trust - 40)
            victim.rel(speaker.rid).affinity = clampi(victim.rel(speaker.rid).affinity - 25)
            sim.record("betrayal", victim, speaker,
                       f"{first(speaker)} betrayed a secret {first(victim)} had confided.")
            del sim.secret_lineages[fact.lineage]

    mode = choose_mode(sim, speaker, fact)
    if mode == "truthful":
        variant = organic_retell(sim, fact)
    else:
        variant = deliberate_variant(sim, speaker, fact, mode)
        sim.lies_told.append((sim.tick, speaker.rid, mode, variant))

    variant.heard_from = speaker.rid

    # the subject hears what's being said about them
    if variant.subject_rid == listener.rid:
        listener.knows[variant.lineage] = variant
        hear_about_self(sim, listener, speaker, variant)
        return

    # belief revision: if this can't square with something better-sourced the
    # listener already holds, it gets rejected — and the teller looks shifty
    for held in listener.knows.values():
        if not contradicts(variant, held):
            continue
        held_trust = 999.0 if held.heard_from < 0 else \
            listener.rel(held.heard_from).trust
        if held_trust > listener.rel(speaker.rid).trust:
            listener.rel(speaker.rid).trust = clampi(
                listener.rel(speaker.rid).trust
                - sim.tuning.rumor.reject_trust_hit)
            return
        break

    existing = listener.knows.get(fact.lineage)
    if existing:
        if drama(variant) > drama(existing) and sim.rng.random() < tn.adopt_drama_chance:
            pass
        elif (variant.fidelity > existing.fidelity + tn.adopt_fidelity_margin
              and sim.rng.random() < tn.adopt_fidelity_chance):
            pass
        elif sim.rng.random() < tn.adopt_anyway_chance:
            pass
        else:
            return
    if listener.is_player:
        listener.knows.pop(fact.lineage, None)
        receive(sim, listener, variant)
    else:
        listener.knows[fact.lineage] = variant

    if sim.seed_fact and fact.lineage == sim.seed_fact.lineage:
        holders = sim.seed_holders()
        new = [m for m in (2, 5, 8, 12, len(sim.residents))
               if holders >= m and m not in sim.seed_milestones]
        if new:
            sim.seed_milestones.update(new)
            versions = len({r.knows[sim.seed_fact.lineage].text()
                            for r in sim.residents if sim.seed_fact.lineage in r.knows})
            sim.chron("rumor", f"The rumor has reached {holders} villagers in "
                               f"{versions} version(s). {first(listener)} now says: "
                               f"“{variant.text()}”")


# ==================================================================== asking
def ask_about(sim, asker, teller, subject_rid):
    """A direct question: pull the teller's best fact about a subject —
    filtered through the same deception pipeline, so the answer can be a lie.
    Asking leaves tracks: word may get back to the subject that someone has
    been asking around. Returns the fact told, or None."""
    tn = sim.tuning.rumor
    known = [f for f in teller.knows.values()
             if f.subject_rid == subject_rid
             and (asker.rid, -1, f.lineage) not in sim.told]
    if subject_rid == teller.rid:
        known = []                      # nobody informs on themselves this way
    rel = teller.rel(asker.rid)
    answered = None
    if known:
        fact = max(known, key=lambda f: f.juiciness * (1 + 0.3 * drama(f)))
        willing = tn.base_willingness + tn.ask_willing_bonus \
            + fact.juiciness * tn.juiciness_factor \
            + (tn.gossipy_bonus if teller.has("gossipy") else 0) \
            - (tn.secretive_penalty if teller.has("secretive") else 0) \
            + (tn.friend_bonus if rel.affinity > tn.friend_affinity_min else 0) \
            - (tn.foe_penalty if rel.affinity < tn.foe_affinity_max else 0)
        if fact.lineage in sim.secret_lineages:
            willing *= tn.secret_guard_factor
        stn = sim.tuning.suspicion
        if teller.covert_business() and teller.suspicion > stn.guarded_threshold:
            willing *= stn.guard_share_mult
        if sim.rng.random() < willing:
            # phase 1.1a: a friend levels with the player. Someone who trusts
            # you and bears you no ill will over the subject tells it straight
            # — the friendships you build are worth more than any interrogation.
            # (player only; NPC↔NPC asking is unchanged.)
            pt = sim.tuning.player
            befriended = (asker.is_player and rel.trust >= pt.friend_levels_min
                          and rel.affinity > 0
                          and fact.subject_rid != asker.rid)
            mode = "truthful" if befriended else choose_mode(sim, teller, fact)
            if mode == "truthful":
                answered = organic_retell(sim, fact)
            else:
                answered = deliberate_variant(sim, teller, fact, mode)
                sim.lies_told.append((sim.tick, teller.rid, mode, answered))
            answered.heard_from = teller.rid
            receive(sim, asker, answered)
            answered = asker.knows.get(answered.lineage, answered)
            sim.told.add((asker.rid, -1, fact.lineage))
            sim.told_log.append((teller.rid, asker.rid, fact.lineage))
    # the leak: the subject hears that someone has been asking about them
    subject = sim.byid(subject_rid)
    if subject and subject.alive and subject is not asker \
            and sim.rng.random() < tn.ask_leak_chance:
        subject.wary_of.add(asker.rid)
        if subject.covert_business():
            subject.suspicion = clamp(
                subject.suspicion + sim.tuning.suspicion.rumor_spike)
        sim.chron("suspicion",
                  f"Word reaches {first(subject)} that {first(asker)} has "
                  f"been asking about them.")
    return answered


# ================================================================== reactions
def attribute_source(sim, subject, teller, fact):
    """Whom does the subject decide to blame? Often right; sometimes not."""
    tn = sim.tuning.reaction
    sources = [s for (s, l, lin) in sim.told_log
               if lin == fact.lineage and l == teller.rid and s != subject.rid]
    holders = [r for r in sim.residents
               if r.alive and fact.lineage in r.knows
               and r.rid not in (subject.rid, teller.rid)]
    if sim.rng.random() < tn.misattribute_chance and holders:
        return sim.rng.choice(holders)           # the wrong end of the string
    if sources:
        return sim.byid(sim.rng.choice(sources))
    return teller


def hear_about_self(sim, subject, teller, fact):
    """The reaction pipeline: what it does to you to hear your own name."""
    tn = sim.tuning.reaction
    if fact.lineage in subject.reacted or drama(fact) < tn.react_drama_min:
        return
    subject.reacted.add(fact.lineage)
    severity = drama(fact) / (len(RUMOR_VERBS) - 1)

    # 1. distress
    subject.needs["fun"] = clamp(subject.needs["fun"] - tn.distress * severity)
    subject.needs["social"] = clamp(subject.needs["social"] - tn.distress * severity * 0.5)

    # 2. if it brushes a secret, the skin crawls
    stn = sim.tuning.suspicion
    if subject.covert_business():
        subject.suspicion = clamp(subject.suspicion + stn.rumor_spike)

    # 3. respond: confront, deny, or withdraw
    blamed = attribute_source(sim, subject, teller, fact)
    bold = subject.has("proud") or subject.has("hot_tempered")
    meek = subject.has("timid") or subject.has("secretive")
    if bold and blamed and blamed.alive:
        subject.rel(blamed.rid).affinity = clampi(
            subject.rel(blamed.rid).affinity - tn.confront_affinity_hit)
        subject.rel(blamed.rid).trust = clampi(
            subject.rel(blamed.rid).trust - tn.confront_trust_hit)
        blamed.rel(subject.rid).affinity = clampi(
            blamed.rel(subject.rid).affinity - tn.confront_affinity_hit * 0.6)
        truly = any(s == blamed.rid and lin == fact.lineage
                    for (s, l, lin) in sim.told)
        wrongly = "" if truly else " — though the tale never came from them"
        sim.record("slight", subject, blamed,
                   f"{first(subject)} confronted {first(blamed)} over the talk "
                   f"going round{wrongly}.")
        sim.chron("rumor", f"{first(subject)} confronted {first(blamed)} over "
                           f"the rumor: “{fact.text()}”{wrongly}.")
        sim._maybe_feud(subject, blamed, sim.town.places[subject.location])
        subject.suspicion = clamp(subject.suspicion + stn.confront_spike * 0.5) \
            if subject.covert_business() else subject.suspicion
    elif not meek and sim.rng.random() < tn.deny_chance:
        denial = fact.copy()
        denial.verb = RUMOR_VERBS[0]
        denial.when = "and it was nothing"
        denial.is_truth, denial.deliberate, denial.liar_rid = False, True, subject.rid
        denial.juiciness = max(0.3, denial.juiciness - 0.25)
        teller.knows[denial.lineage] = denial
        sim.lies_told.append((sim.tick, subject.rid, "deny", denial))
        sim.chron("rumor", f"{first(subject)} hotly denies the story: "
                           f"“{denial.text()}”, they insist.")
    else:
        sim.chron("rumor", f"{first(subject)} has heard what the village is "
                           f"saying about them, and keeps to themselves.")


# =============================================================== reputation
def daily_reputation(sim):
    """The town's believed rumors press on people's standing."""
    tn = sim.tuning.reaction
    n = max(1, len(sim.residents) - 1)
    for r in sim.residents:
        if not r.alive:
            continue
        pressure = 0.0
        for o in sim.residents:
            if o is r or not o.alive:
                continue
            for f in o.knows.values():
                if f.subject_rid == r.rid and drama(f) >= 3:
                    pressure += f.juiciness * drama(f) / 5.0
        old = r.rumor_rep
        r.rumor_rep = -min(tn.rep_cap, pressure * tn.rep_pressure_factor)
        if (old > -tn.rep_notice_threshold
                and r.rumor_rep <= -tn.rep_notice_threshold):
            sim.chron("rumor", f"The village has begun to look askance at "
                               f"{first(r)} — the talk is doing its work.")
