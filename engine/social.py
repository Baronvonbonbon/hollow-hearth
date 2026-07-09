"""
social.py — friendship tiers, matchmaking & overtures (phase 1.17)
==================================================================
The socialite's depth pass (§1.2). Three small adds, all resting on the existing
relationship graph:

  • NAMED FRIENDSHIP TIERS — a bond with you climbs a legible ladder
    (acquaintance → friend → confidant → bosom friend) off the same trust/affinity
    the whole game already tracks; crossing a rung is a MILESTONE with a warm word
    and a small payoff, and the higher rungs NAME perks you already earn (a
    confidant tells you straight and volunteers leads; a bosom friend will vouch
    for you and warn you of danger).
  • MATCHMAKING AS A VERB — introduce two unattached souls; your standing, your
    social hand, and their trust in you decide whether it takes. A spark you lit
    seeds real attraction the romance loop then carries to courtship.
  • NPC OVERTURES — the warmth runs both ways: a well-disposed soul reaches out
    to YOU first, unprompted — an invitation, a small gift left on your step, a
    confidence shared.

PLAYER-ONLY: tiers/overtures are read/laid only for the player; the matchmaking
and overture writes happen only in the REPL / behind a no-player guard, so the
headless NPC stream is byte-identical (daily() returns before any RNG when there
is no player). State on the sim, snapshotted:
  sim.friend_milestones = {rid: highest_tier_index_announced}
  sim.matches_made      = [[a_rid, b_rid], ...]
  sim._last_overture_day
"""
from .core import first, clamp, clampi, day_of


# the ladder: (key, label, min trust, min affinity, the perk it names)
TIERS = [
    ("acquaintance", "an acquaintance", 8, 10,
     "a face you know"),
    ("friend", "a friend", 25, 22,
     "they'll pass you the time, and a kindness"),
    ("confidant", "a confidant", 42, 40,
     "they tell you straight, and bring you what they hear"),
    ("bosom", "a bosom friend", 58, 55,
     "they'll vouch for you, and warn you of harm"),
]


def _milestones(sim):
    d = getattr(sim, "friend_milestones", None)
    if d is None:
        d = sim.friend_milestones = {}
    return d


def matches(sim):
    d = getattr(sim, "matches_made", None)
    if d is None:
        d = sim.matches_made = []
    return d


def tier_index(sim, o, player):
    """How far up the ladder o stands toward the player (0 = a stranger)."""
    r = o.rel(player.rid)
    idx = 0
    for i, (_k, _lab, tr, aff, _p) in enumerate(TIERS, start=1):
        if r.trust >= tr and r.affinity >= aff:
            idx = i
    return idx


def tier_label(sim, o, player):
    idx = tier_index(sim, o, player)
    return TIERS[idx - 1][1] if idx else "a stranger"


def confidants(sim, player):
    return [o for o in sim.residents if o.alive and not o.is_player
            and not sim._is_child(o) and tier_index(sim, o, player) >= 3]


# ---- milestones (player-only, called after each command) -----------------
def observe(sim, player):
    """Announce, once each, the first time a soul crosses onto a named rung of
    your friendship ladder — with a small warm payoff."""
    if player is None or not player.alive:
        return
    st = sim.tuning.social
    ms = _milestones(sim)
    for o in sim.residents:
        if not o.alive or o.is_player or sim._is_child(o):
            continue
        idx = tier_index(sim, o, player)
        prev = ms.get(o.rid, 0)
        if idx <= prev:
            if idx < prev:                    # a bond that cooled — track it down
                ms[o.rid] = idx
            continue
        ms[o.rid] = idx
        # announce each newly-earned NAMED rung (friend and above)
        for i in range(max(prev, 1), idx):
            key, label, _tr, _aff, perk = TIERS[i]
            player.reputation = clampi(player.reputation
                                       + st.milestone_reputation, -50, 50)
            from . import moods
            moods.remember(sim, player, "cheer", st.milestone_cheer,
                           f"{first(o)} is {label} now")
            if len(sim.player_notices) < 12:
                sim.player_notices.append(
                    f"♥ {first(o)} is now {label} — {perk}.")


# ---- matchmaking ---------------------------------------------------------
def _eligible(sim, o, player):
    return (o.alive and not o.is_player and not sim._is_child(o)
            and o.rid != player.rid and not sim._partnered(o)
            and not any(rl.bond == "courting" for rl in o.rels.values()))


def can_match(sim, player, a, b):
    """(ok, why-not) — two souls you might introduce."""
    if a is None or b is None or a is b:
        return False, "you need two different people to introduce."
    if not _eligible(sim, a, player) or not _eligible(sim, b, player):
        return False, (f"matchmaking is for two who are both free to be "
                       f"courted — one of them is already spoken for.")
    if a.rel(b.rid).bond == "family":
        return False, f"{first(a)} and {first(b)} are kin — no matching there."
    if a.rel(b.rid).affinity < sim.tuning.social.match_min_affinity \
            or b.rel(a.rid).affinity < sim.tuning.social.match_min_affinity:
        return False, (f"{first(a)} and {first(b)} can barely stand each other — "
                       f"no spark to fan.")
    return True, ""


def make_match(sim, player, a, b):
    """Introduce two souls. Your standing, your social hand, and their trust in
    you decide it; success seeds attraction the romance loop carries on. Returns
    (message, ticks)."""
    from . import skills, moods
    st = sim.tuning.social
    ok, why = can_match(sim, player, a, b)
    if not ok:
        return why, 0
    trust = (a.rel(player.rid).trust + b.rel(player.rid).trust) / 2
    chance = (st.match_base + trust / 200 + (player.standing() - 40) / 200
              + (skills.level(sim, "social") - 1) * st.match_per_skill)
    if sim.rng.random() > chance:
        # a warm try that doesn't take — no harm, a little wiser
        return (f"you bring {first(a)} and {first(b)} together for a word, but "
                f"the spark won't catch today. These things can't be forced.",
                2 * _TPH())
    for x, y in ((a, b), (b, a)):
        r = x.rel(y.rid)
        r.attraction = clampi(r.attraction + st.match_attraction, 0, 100)
        r.affinity = clampi(r.affinity + st.match_affinity)
    moods.remember(sim, a, "cheer", 0.4, f"a warm evening — {first(player)}'s doing",
                   [b.rid])
    moods.remember(sim, b, "cheer", 0.4, f"a warm evening — {first(player)}'s doing",
                   [a.rid])
    matches(sim).append([a.rid, b.rid])
    player.reputation = clampi(player.reputation + st.match_reputation, -50, 50)
    sim.record("matchmaking", a, b,
               f"{first(a)} and {first(b)} were seen with their heads together "
               f"after {first(player)} put them in each other's way.")
    return (f"you steer {first(a)} and {first(b)} into each other's company, and "
            f"something kindles — a glance held a beat too long. The valley will "
            f"see where it goes; you lit it.", 3 * _TPH())


# ---- NPC overtures (player-only daily) -----------------------------------
def daily(sim):
    """Once in a while a well-disposed soul reaches out to YOU first — an
    invitation, a small gift, a confidence. Player-only: nothing but the player's
    own state and notices is touched, so the NPC stream is byte-identical."""
    player = next((r for r in sim.residents if r.is_player), None)
    if player is None or not player.alive or sim.player_jailed:
        return
    st = sim.tuning.social
    d = day_of(sim.tick)
    if d - getattr(sim, "_last_overture_day", -999) < st.overture_spacing_days:
        return
    rng = sim.stream("social")
    # notoriety cools the town's warmth toward you (1.18); no-op if unset
    heat = getattr(sim, "notoriety", 0.0)
    chance = st.overture_chance * clamp(1.0 - heat / st.overture_heat_floor)
    if rng.random() >= chance:
        return
    # a friend (confidant likeliest) makes the first move
    pool = [o for o in sim.residents if o.alive and not o.is_player
            and not sim._is_child(o) and tier_index(sim, o, player) >= 2]
    if not pool:
        return
    pool.sort(key=lambda o: o.rel(player.rid).trust, reverse=True)
    o = pool[0] if rng.random() < 0.5 else rng.choice(pool)
    sim._last_overture_day = d
    kind = rng.choice(["invite", "gift", "confide"])
    _overture(sim, player, o, kind)


def _overture(sim, player, o, kind):
    from . import moods, keepsakes
    st = sim.tuning.social
    r = o.rel(player.rid)
    fn = first(o)
    if kind == "gift":
        keepsakes.bestow(sim, player, keepsakes.best_gift_kind(player),
                         from_rid=o.rid)
        r.affinity = clampi(r.affinity + st.overture_affinity)
        msg = (f"{fn} has left a small something on your step — a token, no "
               f"occasion but your friendship.")
    elif kind == "invite":
        r.affinity = clampi(r.affinity + st.overture_affinity)
        r.trust = clampi(r.trust + st.overture_trust)
        msg = f"{fn} sought you out to ask you along of an evening — glad of you."
    else:  # confide
        r.trust = clampi(r.trust + st.overture_trust * 1.5)
        moods.remember(sim, player, "cheer", 0.25, f"a confidence from {fn}",
                       [o.rid])
        msg = (f"{fn} drew you aside and told you something they'd tell few — "
               f"they trust you with it.")
    if len(sim.player_notices) < 12:
        sim.player_notices.append(f"♥ {msg} (bonds)")


# ---- readout -------------------------------------------------------------
def circle_lines(sim, player):
    """Your circle, grouped by the rung folk stand on."""
    by_tier = {i: [] for i in range(1, len(TIERS) + 1)}
    for o in sim.residents:
        if not o.alive or o.is_player or sim._is_child(o):
            continue
        idx = tier_index(sim, o, player)
        if idx >= 1:
            by_tier[idx].append(o)
    lines = ["YOUR CIRCLE  (folk climb the ladder as trust & warmth grow)"]
    any_named = False
    for i in range(len(TIERS), 0, -1):
        who = by_tier[i]
        if not who:
            continue
        any_named = True
        key, label, _tr, _aff, perk = TIERS[i - 1]
        names = ", ".join(sorted(first(o) for o in who))
        lines.append(f"  {label.upper()} — {perk}")
        lines.append(f"      {names}")
    if not any_named:
        lines.append("  (no one yet above a passing acquaintance. Warmth and "
                     "time will change that.)")
    made = matches(sim)
    if made:
        lines.append(f"  matches you sparked: {len(made)}")
    return lines


def _TPH():
    from .core import TICKS_PER_HOUR
    return TICKS_PER_HOUR
