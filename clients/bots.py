#!/usr/bin/env python3
"""
Hollow Hearth — bot players
===========================
Scripted investigator policies that drive the exact same command layer a
human uses (player.execute). They exist to VALIDATE player impact: if the
sleuth doesn't out-solve the bystander, or the meddler doesn't bend outcomes,
a mechanic is broken — and validate.py will say so in numbers.

Policies:
  bystander  does nothing (control)
  sleuth     asks, searches, follows, and accuses on evidence
  shadow     picks the most-talked-about person and tails them
  meddler    warns apparent targets and poisons the well — never accuses
"""

from engine.core import first, drama, is_night, TICKS_PER_DAY
from .repl import make_player, execute, COMMANDS
from engine.sim import Sim
from engine.tuning import Tuning


def _suspect(sim, player):
    """Whom does the held evidence point at? (no ground-truth peeking)"""
    scores = {}
    for f in player.knows.values():
        if f.subject_rid >= 0:
            o = sim.byid(f.subject_rid)
            if o and not o.is_player:
                scores[f.subject_rid] = scores.get(f.subject_rid, 0) \
                    + f.juiciness * (1 + 0.3 * drama(f))
    if not scores:
        return None
    return sim.byid(max(scores, key=scores.get))


def _board_counts(sim, player):
    m = sim.mystery
    # phase 1.2b: read the case profile's claim set (still motive/means/
    # opportunity for the v1 profiles, but sourced from the profile, and
    # `claim_support` now respects corroboration and a broken frame).
    claims = m.profile.claims if m and getattr(m, "profile", None) \
        else ("motive", "means", "opportunity")
    out = {}
    for rid in {f.subject_rid for f in player.knows.values() if f.subject_rid >= 0}:
        o = sim.byid(rid)
        if not o or o.is_player:
            continue
        out[rid] = sum(1 for cl in claims
                       if m.claim_support(sim, player, cl, rid) == "supported")
    return out


class Bystander:
    def next(self, sim, player):
        return "wait 24"


class Sleuth:
    """Rounds of tavern-talk, targeted asking, searching, night tails —
    and an accusation when (and only when) the board supports one."""
    def __init__(self):
        self.queue = []
        self.asked = set()

    def next(self, sim, player):
        counts = _board_counts(sim, player)
        best = max(counts, key=counts.get) if counts else None
        # the full profile convergence is <n_claims> supported claims; a frame
        # (P3) leaves the innocent looking 2/3 until the counter is found, so
        # on the last day only commit to a STRICT lead — never a tie with a
        # framed suspect.
        n_claims = len(sim.mystery.profile.claims) \
            if sim.mystery and getattr(sim.mystery, "profile", None) else 3
        if best is not None:
            runner = max((v for k, v in counts.items() if k != best),
                         default=0)
            last_day = sim.tick >= (sim.days - 1) * TICKS_PER_DAY
            # a lone claim is never enough (a single emergent motive shouldn't
            # convict on the last day of a 2-claim case); the endgame needs a
            # strict lead of at least two supported claims.
            endgame = last_day and counts[best] >= max(2, n_claims - 1) \
                and counts[best] > runner
            if counts[best] >= n_claims or endgame:
                return f"accuse {first(sim.byid(best))}"
        if self.queue:
            return self.queue.pop(0)
        here = [o for o in sim.residents
                if o.alive and not o.is_player
                and o.location == player.location and o.action != "sleep"]
        suspect = _suspect(sim, player)
        if is_night(sim.tick) and suspect:
            return f"follow {first(suspect)}"
        plan = ["go tavern", "look"]
        for o in here[:3]:
            plan.append(f"ask {first(o)} about case")
            if suspect and o.rid != suspect.rid \
                    and (o.rid, suspect.rid) not in self.asked:
                self.asked.add((o.rid, suspect.rid))
                plan.append(f"ask {first(o)} about {first(suspect)}")
        plan += ["go store", "search", "go post", "search",
                 "go square", "look", "wait 2"]
        self.queue = plan[1:]
        return plan[0]


class Shadow:
    def next(self, sim, player):
        suspect = _suspect(sim, player)
        if suspect is None:
            return "go tavern" if player.location != "the Tavern" else "wait 3"
        return f"follow {first(suspect)}"


class Meddler:
    def __init__(self):
        self.warned = set()
        self.t = 0

    def next(self, sim, player):
        self.t += 1
        # warn whoever the talk says is in someone's way
        for f in player.knows.values():
            if f.object_rid >= 0 and drama(f) >= 2 \
                    and f.object_rid not in self.warned:
                target = sim.byid(f.object_rid)
                if target and target.alive:
                    self.warned.add(f.object_rid)
                    if target.location == player.location:
                        return f"warn {first(target)}"
                    return f"go {target.location.replace('the ', '')}"
        suspect = _suspect(sim, player)
        if suspect and self.t % 5 == 0:
            return f"spread {first(suspect)}"
        return ["go tavern", "look", "talk", "wait 2"][self.t % 4] \
            if True else "wait 2"


class Victim:
    """Plays someone the town's menace may fall upon. Reads the warning signs
    and DEFENDS: reports the stalker to the law once they can name them (asking
    for protection — it feeds the constable's belief), stays among folk by day,
    and locks up at night. Validates the locked decision that full stakes are
    always telegraphed and survivable."""
    def __init__(self):
        self.reported = set()

    def next(self, sim, player):
        menacer = _player_menacer(sim, player)
        if menacer is not None and menacer.rid not in self.reported:
            self.reported.add(menacer.rid)
            return f"report {first(menacer)}"     # ask the law for protection
        if is_night(sim.tick):
            return "sleep 7"                       # lock up after dark
        if player.location != "the Tavern":
            return "go tavern"                     # stay among folk
        return "wait 2"


def _player_menacer(sim, player):
    """The NPC (if any) whose threat arc is aimed at the player. A validation
    harness peek — it tests whether the DEFENCE MECHANICS can save you in time,
    not blind play."""
    from engine.threat import _arc
    for r in sim.residents:
        if r.alive and not r.is_player:
            g = _arc(r)
            if g is not None and g.target == player.rid:
                return r
    return None


def _target_the_player(sim, player):
    """Seed a strong grudge so an NPC's arc reliably onsets against the player —
    so the victim scenario can be exercised on demand rather than waited for."""
    cands = sorted((r for r in sim.residents if r.alive and not r.is_player
                    and r.role != "constable"),
                   key=lambda r: (not r.has("hot_tempered"), r.standing()))
    if not cands:
        return None
    a = cands[0]
    ds = sim.drives.setdefault(a.rid, {}).setdefault(
        player.rid, {"grievance": 0.0, "obsession": 0.0})
    ds["grievance"], ds["obsession"] = 0.95, 0.8
    return a


def run_victim(seed, days, tuning=None, defend=True):
    """Force the player into a menace's sights, then either DEFEND (the Victim
    policy) or stand passive. Returns survival/telegraph metrics."""
    sim = Sim(seed, days, tuning or Tuning())      # emergent world, no cast case
    player = make_player(sim)
    menacer = _target_the_player(sim, player)
    policy = Victim()
    total = days * TICKS_PER_DAY
    peak = 0
    while sim.tick < total and not sim.player_jailed \
            and not getattr(sim, "player_slain", None):
        from engine.threat import _arc
        g = _arc(menacer) if menacer and menacer.alive else None
        if g is not None:
            peak = max(peak, g.data.get("peak", g.data.get("tier", 0)))
        if defend:
            if player.needs["energy"] < 0.25:
                cmd = "sleep 7"
            elif player.needs["hunger"] < 0.25:
                cmd = "eat" if player.location == "the Tavern" else "go tavern"
            else:
                cmd = policy.next(sim, player)
            before = sim.tick
            execute(sim, player, cmd)
            if sim.tick == before:
                execute(sim, player, "wait 1")
        else:
            sim.step()
    slain = bool(getattr(sim, "player_slain", None))
    return {
        "seed": seed, "targeted": menacer is not None,
        "peak_tier": peak, "slain": slain,
        "telegraph_notices": len(sim.player_notices),
        # the core invariant: never slain without prior telegraphing
        "telegraphed_if_slain": (not slain) or len(sim.player_notices) > 0,
        "removed": menacer is not None and not menacer.alive and not slain,
    }


def arc_evidence_violations(sim):
    """Arc-reconstructability prover: every arc that climbed to a menacing tier
    (>=5) must have left the town a reconstructable trace (menace-severity > 0).
    Returns a list of (actor_rid, peak) that climbed high yet left nothing —
    which should always be empty. Solvability, regrown for emergence."""
    from engine.belief import _town_menace_severity
    bad = []
    for r in sim.residents:
        for g in r.goals:
            if g.kind == "threat" and g.data.get("peak", 0) >= 5:
                if _town_menace_severity(sim, r.rid) <= 0.0:
                    bad.append((r.rid, g.data.get("peak", 0)))
    return bad


POLICIES = {"bystander": Bystander, "sleuth": Sleuth, "shadow": Shadow,
            "meddler": Meddler}


def run_bot(seed, days, policy_name, tuning=None):
    """One bot playthrough -> outcome metrics dict."""
    sim = Sim(seed, days, tuning or Tuning(), with_mystery=True)
    player = make_player(sim)
    policy = POLICIES[policy_name]()
    total = days * TICKS_PER_DAY
    accusation = None
    commands = 0
    while sim.tick < total and commands < 400 and not sim.player_jailed:
        # survival reflexes shared by every policy: the body comes first
        if player.needs["energy"] < 0.25:
            cmd = "sleep 7"
        elif player.needs["hunger"] < 0.25:
            cmd = "eat" if player.location == "the Tavern" else "go tavern"
        else:
            cmd = policy.next(sim, player)
        commands += 1
        if not cmd or cmd.startswith("talk") and len(cmd.split()) == 1:
            execute(sim, player, "wait 1")
            continue
        if sim.player_jailed:
            break
        before_tick = sim.tick
        if cmd.startswith("accuse"):
            from .repl import _find
            target = _find(sim, cmd.split(None, 1)[1])
            m = sim.mystery
            pre = not m.event_fired and m.goal.state == "active"
            execute(sim, player, cmd)
            accusation = {"pre_event": pre,
                          "correct": target is m.cast["culprit"]}
            # run out the clock to see consequences
            while sim.tick < total:
                sim.step()
            break
        execute(sim, player, cmd)
        if sim.tick == before_tick:
            execute(sim, player, "wait 1")    # never spin without time passing
    m = sim.mystery
    g = m.goal
    return {
        "seed": seed, "policy": policy_name,
        "crime": m.event_fired,
        "prevented": (not m.event_fired) and g.state != "active",
        "accused": accusation is not None,
        "accused_correct": bool(accusation and accusation["correct"]),
        "accused_pre": bool(accusation and accusation["pre_event"]),
        "clues_found": len(m.player_found),
        "facts_held": len(player.knows),
        "standing": player.standing(),
        "jailed": bool(sim.player_jailed),
    }
