"""
companions.py — an animal companion (phase 1.13)
================================================
A dog or a cat: a bond that isn't a person, and a warm one for the lonely. You
adopt it, feed and walk it, and it comes to love you. It is part of the
household — and it feeds the spine:

  • a DOG growls when someone means you ill — an early threat tell, read off a
    live threat arc aimed at you (or a hostile soul lurking by your door after
    dark), before you might otherwise notice;
  • a CAT drags home an odd token — sometimes a trinket or a relic for the
    catalogue, and once in a while a real object-CLUE the case turns on.

PLAYER-ONLY: there is exactly one companion, the player's; every effect is a
player-facing notice or a player-only grant, and daily() reads NPC state without
writing it — so the headless NPC stream is byte-identical. State on the sim,
snapshotted:
  sim.pet = None | {"kind","name","affection","adopted","fed_day","walked_day",
                    "age_days","alive"}
"""
from .core import first, clamp, clampi, day_of, is_night


KINDS = {
    "dog": {"the": "a dog", "bring": False, "guard": True},
    "cat": {"the": "a cat", "bring": True,  "guard": False},
}
DEFAULT_NAMES = {"dog": "Shep", "cat": "Tibs"}


def pet(sim):
    return getattr(sim, "pet", None)


def has_pet(sim):
    p = pet(sim)
    return p is not None and p.get("alive", True)


def adopt(sim, player, kind, name=None):
    """Take in a companion. Returns (pet, message) or (None, why)."""
    if kind not in KINDS:
        return None, "you can take in a dog or a cat."
    if has_pet(sim):
        cur = pet(sim)
        return None, f"you already have {cur['name']} to see to."
    d = day_of(sim.tick)
    p = {"kind": kind, "name": name or DEFAULT_NAMES[kind],
         "affection": sim.tuning.companions.adopt_affection,
         "adopted": d, "fed_day": d, "walked_day": d, "age_days": 0,
         "alive": True}
    sim.pet = p
    sim.chron("event", f"{first(player)} has taken in {KINDS[kind]['the']}, "
                       f"{p['name']}.")
    return p, (f"{p['name']} is yours now — {KINDS[kind]['the']} to keep you "
               f"company. Feed it, walk it, and it will love you for it.")


def feed(sim, player):
    ct = sim.tuning.companions
    p = pet(sim)
    if not has_pet(sim):
        return None
    if p["fed_day"] == day_of(sim.tick):
        return f"{p['name']} has been fed today already."
    p["fed_day"] = day_of(sim.tick)
    p["affection"] = clamp(p["affection"] + ct.feed_affection)
    return f"you feed {p['name']}; it wolfs it down and looks up glad."


def walk(sim, player):
    ct = sim.tuning.companions
    p = pet(sim)
    if not has_pet(sim):
        return ("you keep no companion to walk. (adopt a dog or cat)", 0)
    if p["walked_day"] == day_of(sim.tick):
        return (f"{p['name']} has had its walk today — it dozes, content.", 1)
    p["walked_day"] = day_of(sim.tick)
    p["affection"] = clamp(p["affection"] + ct.walk_affection)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.1)
    player.needs["social"] = clamp(player.needs["social"] + 0.05)
    extra = _sniff_out(sim, player) if p["kind"] == "dog" else _bring_home(sim, player)
    tail = f" {extra}" if extra else ""
    return (f"you take {p['name']} out — a turn about the lanes clears your "
            f"head, and gladdens it.{tail}", ct.walk_hours * _TPH())


# ---- the spine hooks -----------------------------------------------------
def _threat_to_player(sim, player):
    """A soul on an active threat arc aimed at you — the thing the dog smells."""
    for a in sim.residents:
        if not a.alive or a.is_player:
            continue
        for g in a.goals:
            if g.kind == "threat" and g.state == "active" \
                    and g.target == player.rid:
                return a
    return None


def _lurker_near_home(sim, player):
    """A hostile soul loitering by your door after dark."""
    if not is_night(sim.tick):
        return None
    for o in sim.residents:
        if o.alive and not o.is_player and o.location == player.home \
                and sim.tick >= o.travel_until \
                and o.rel(player.rid).affinity <= -25:
            return o
    return None


def _sniff_out(sim, player):
    """The dog's tell — read-only over NPC state, surfaced as a felt signal."""
    a = _threat_to_player(sim, player) or _lurker_near_home(sim, player)
    if a is None:
        return ""
    p = pet(sim)
    # you may not know WHO, only that the hackles rose — a real, early warning
    who = first(a) if player.rel(a.rid).affinity <= -10 \
        or any(s.who == a.rid for s in player.sightings) else "someone"
    return (f"{p['name']} stops dead and growls low at {who} — its hackles up. "
            f"It has caught something you have not.")


def _bring_home(sim, player):
    """The cat's find — a real object clue when the case has one loose, else a
    relic for the catalogue or a small trinket. All player-only grants."""
    ct = sim.tuning.companions
    rng = sim.stream("companions")
    if rng.random() >= ct.cat_find_chance:
        return ""
    p = pet(sim)
    # a real clue the case turns on, if one's loose
    if sim.mystery and not sim.mystery.resolved:
        c = _loose_object_clue(sim, player)
        if c is not None:
            sim.mystery._grant(sim, player, c)
            return (f"{p['name']} pads in and drops something at your feet — "
                    f"and it stops you cold: “{c.text}”")
    # else a relic for the catalogue
    from . import collect
    if rng.random() < ct.cat_relic_chance:
        key, new, lore = collect.unearth_relic(sim)
        tag = " — new for the catalogue!" if new else ""
        return f"{p['name']} brings you {key} from who-knows-where{tag}"
    trinket = rng.choice(["a bright button", "a bird's feather", "a chewed cork",
                          "a scrap of ribbon", "a smooth pebble"])
    return f"{p['name']} proudly drops {trinket} at your feet."


def _loose_object_clue(sim, player):
    m = sim.mystery
    for c in m.clues.values():
        if c.cid in m.player_found or c.source_rid < 0:
            continue
        if c.source_kind not in ("document", "object"):
            continue
        if not m.step_done(c.unlocked_by):
            continue
        return c
    return None


# ---- daily (player-only) -------------------------------------------------
def daily(sim):
    """Affection ebbs when neglected; a much-loved beast is a daily comfort; and
    a badly-neglected one may drift away (mourned). Player-only → no NPC ripple."""
    p = pet(sim)
    if p is None or not p.get("alive", True):
        return
    player = next((r for r in sim.residents if r.is_player), None)
    if player is None or not player.alive:
        return
    ct = sim.tuning.companions
    d = day_of(sim.tick)
    p["age_days"] = p.get("age_days", 0) + 1
    neglected = (d - p["fed_day"] > 1) or (d - p["walked_day"] > 2)
    if neglected:
        p["affection"] = clamp(p["affection"] - ct.neglect_decay)
    elif p["affection"] >= ct.content_affection and player.location == player.home:
        from . import moods
        moods.remember(sim, player, "cheer", ct.company_cheer,
                       f"{p['name']} at your side")
        player.needs["social"] = clamp(player.needs["social"] + ct.company_social)
    # a long-neglected companion drifts off to kinder hands
    if p["affection"] <= 0.0 and d - p["fed_day"] > ct.stray_days:
        p["alive"] = False
        from . import moods
        moods.remember(sim, player, "gloom", 0.6, f"{p['name']}, gone")
        sim.chron("event", f"{p['name']} has drifted off to kinder hands. "
                           f"{first(player)} feels the empty hearth.")
        if len(sim.player_notices) < 12:
            sim.player_notices.append(
                f"{p['name']} is gone — too long left hungry. The house is "
                f"quiet without it.")


def status_line(sim):
    p = pet(sim)
    if p is None or not p.get("alive", True):
        return "You keep no companion. (adopt a dog or a cat)"
    a = p["affection"]
    mood = "devoted to you" if a >= 0.8 else "fond of you" if a >= 0.5 \
        else "warming to you" if a >= 0.25 else "wary still"
    return (f"{p['name']} the {p['kind']} — {mood}. "
            f"(feed / walk to keep it happy)")


def _TPH():
    from .core import TICKS_PER_HOUR
    return TICKS_PER_HOUR
