#!/usr/bin/env python3
"""
Hollow Hearth — keepsakes, gifting & home (Phase 1e, the Animal Crossing pillar)
================================================================================
Attachment, made a thing you can hold — and a thing that can be taken.

A keepsake is a small treasured object: a posy pressed in a book, a whittled
figure, a saint's token, a silver trinket. Folk acquire them by GIFT (from
someone dear) and cherish them by TEMPERAMENT — a devout soul treasures an icon,
a greedy one a trinket, a warm one a jar of preserves. How much a gift lands is
its *delight*: base worth plus the receiver's own taste. A well-judged gift warms
the bond hard and is kept close; a thoughtless one is merely polite.

This is the emotional payoff the threat ladder was waiting for. Tier-7 trespass
used to take an abstract "keepsake"; now it PLUNDERS the one a resident treasures
most, and the grief scales with the attachment — the more it was loved, the
worse its loss. Attachment made stealable (PHASE-1.md §1e).

A keepsake is a plain dict (like a memory), so it serializes with no ceremony:
  {"name", "kind", "attachment" 0..1, "from": rid|-1, "tick"}
Residents carry `r.keepsakes`; the player also DECORATES a home (`sim.player_decor`)
— comfort beyond the 1–3 furnishing ladder, a daily lift to the spirits at home.
"""
from .core import first, clamp, clampi

# kind -> (blurb, the temperaments that cherish it, base worth). The blurb is
# what the room sees; the traits are whose eyes light up.
KINDS = {
    "posy":     ("a posy of wildflowers",  ("warm", "cheerful", "sociable"), 0.30),
    "preserve": ("a jar of preserves",     ("warm", "generous"),             0.30),
    "ribbon":   ("a length of fine ribbon", ("proud", "cheerful"),           0.40),
    "carving":  ("a whittled figure",      ("diligent", "curious"),          0.45),
    "book":     ("a well-worn book",       ("curious", "devout"),            0.45),
    "icon":     ("a saint's carved token", ("devout",),                      0.55),
    "trinket":  ("a silver trinket",       ("greedy", "proud"),              0.55),
}
GIFTABLE = tuple(KINDS)                    # what the player may bring to give


def blurb(kind):
    return KINDS.get(kind, ("a small keepsake", (), 0.3))[0]


def delight(r, kind):
    """How much resident r treasures a gift of this kind, 0..1 — base worth lifted
    by their own taste, dimmed a touch for the hard-to-please."""
    _, traits, base = KINDS.get(kind, ("", (), 0.3))
    d = base + 0.20 * sum(1 for t in traits if r.has(t))
    if r.has("greedy") and kind not in ("trinket", "ribbon"):
        d -= 0.10                          # unmoved by things without worth
    if r.has("solitary"):
        d -= 0.05                          # slower to be touched by anyone
    return clamp(d)


def treasured(r):
    """The keepsake r holds dearest (what a thief would take, what most hurts to
    lose). Ties break on kind name for determinism, not acquisition order."""
    ks = getattr(r, "keepsakes", None)
    if not ks:
        return None
    return max(ks, key=lambda k: (k["attachment"], k["kind"], k["name"]))


def bestow(sim, r, kind, from_rid=-1, name=None, handmade=False):
    """Give r a keepsake of `kind`. Attachment = delight, deepened when it comes
    from someone dear (and a touch more when it was made by hand, not bought).
    Lays a cheer memory scaled by both. Returns (keepsake, d)."""
    from . import moods
    kt = sim.tuning.keepsakes
    d = delight(r, kind)
    giver = sim.byid(from_rid) if from_rid >= 0 else None
    dear = 0.0
    if giver is not None:
        rel = r.rel(from_rid)
        dear = clamp((rel.affinity + rel.trust) / 200.0)      # -1..1 -> ~0..1
    attach = clamp(d + dear * kt.from_dear_bonus
                   + (kt.handmade_bonus if handmade else 0.0))
    k = {"name": name or blurb(kind), "kind": kind,
         "attachment": round(attach, 3), "from": from_rid, "tick": sim.tick}
    r.keepsakes = getattr(r, "keepsakes", []) + [k]
    if len(r.keepsakes) > kt.collection_cap:                  # keep the dearest
        r.keepsakes.sort(key=lambda x: x["attachment"])
        del r.keepsakes[0]
    who = f" from {first(giver)}" if giver else ""
    moods.remember(sim, r, "cheer", kt.gift_cheer * (0.5 + attach),
                   f"was given {k['name']}{who}",
                   [from_rid] if from_rid >= 0 else ())
    return k, d


def give(sim, giver, recv, kind, handmade=False):
    """A player/NPC gift changes hands: bond warms by delight, and the token
    becomes something the receiver keeps. Returns (keepsake, delight)."""
    kt = sim.tuning.keepsakes
    k, d = bestow(sim, recv, kind, from_rid=giver.rid, handmade=handmade)
    rel = recv.rel(giver.rid)
    rel.affinity = clampi(rel.affinity + kt.gift_affinity * (0.5 + d))
    rel.trust = clampi(rel.trust + kt.gift_trust * d)
    return k, d


def plunder(sim, thief, victim):
    """Tier-7 trespass takes the token the victim treasures most. Returns its
    name (or None if they had nothing to lose). The grief scales with how loved
    it was — attachment made stealable."""
    from . import moods
    k = treasured(victim)
    if k is None:
        return None
    victim.keepsakes = [x for x in victim.keepsakes if x is not k]
    kt = sim.tuning.keepsakes
    moods.remember(sim, victim, "gloom", clamp(kt.loss_grief * k["attachment"]),
                   f"{k['name']} — treasured — was taken from their home",
                   [thief.rid])
    return k["name"]


# --------------------------------------------------- NPC-to-NPC emergent gifting
def maybe_gift(sim, a, b):
    """Called from sim.interact: now and then, fond folk press a small token on
    one another — courtship most of all. This is how the town grows things worth
    keeping (and, later, worth stealing) with no scripting."""
    kt = sim.tuning.keepsakes
    if not kt.enabled:
        return
    rel = a.rel(b.rid)
    if rel.affinity < kt.npc_gift_min_affinity:
        return
    chance = kt.npc_gift_chance
    if rel.bond in ("courting", "partner") or rel.attraction > 40:
        chance *= kt.courtship_mult
    if sim.stream("keepsakes").random() >= chance:
        return
    kind = _suits(sim, b)                 # a good friend gives what YOU would love
    give(sim, a, b, kind)


def best_gift_kind(r):
    """The kind r would most treasure, by their own nature — used both for NPC
    gift-picking and to hint the player after a gift that missed the mark."""
    return max(KINDS, key=lambda k: (round(delight(r, k), 3), k))


def _suits(sim, r):
    """Pick the kind r would most treasure (a well-judged gift), breaking ties by
    a named stream so it stays deterministic."""
    best = best_gift_kind(r)
    # small chance of a merely-thoughtful choice, for variety
    if sim.stream("keepsakes").random() < 0.25:
        opts = sorted(KINDS)
        return opts[int(sim.stream("keepsakes").random() * len(opts))]
    return best


# ------------------------------------------------------------ home & the player
def home_charm(sim):
    """Player's decorative pieces beyond bare furnishing — 0..N."""
    return len(getattr(sim, "player_decor", []) or [])


def daily(sim):
    """A decorated home of your own lifts the spirits, once a day, when you wake
    in it. Comfort furnishes the body; charm furnishes the heart."""
    kt = sim.tuning.keepsakes
    p = next((r for r in sim.residents if r.is_player), None)
    if p is None or not p.alive:
        return
    charm = home_charm(sim)
    if charm <= 0 or p.location != p.home or getattr(p, "homeless", False):
        return
    from . import moods
    moods.remember(sim, p, "cheer", clamp(kt.home_cheer * charm),
                   "a home made your own — small comforts about you")
