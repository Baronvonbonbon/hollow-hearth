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
    out = {}
    for rid in {f.subject_rid for f in player.knows.values() if f.subject_rid >= 0}:
        o = sim.byid(rid)
        if not o or o.is_player:
            continue
        out[rid] = sum(1 for cl in ("motive", "means", "opportunity")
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
        last_day = sim.tick >= (sim.days - 1) * TICKS_PER_DAY
        if best is not None and (counts[best] >= 3
                                 or (last_day and counts[best] >= 2)):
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
