"""
notoriety.py — heat, and the villain's win (phase 1.18)
=======================================================
The schemer's depth pass (§1.8). Two small adds:

  • A NOTORIETY / HEAT meter — the town's darkening regard for YOU. It rises when
    you do the shady things the valley would frown on (whisper an ugly lie, go
    through a neighbour's midden, read another's post, break into a cottage) and
    cools, slowly, when you live quiet. High heat sours the town's warmth: folk
    stop reaching out (social overtures dry up), and the constable starts to keep
    an eye your way.
  • THE VILLAIN'S WIN as a real soft-goal — do a wrong the valley would damn you
    for, cool the talk back to nothing, and stand a respected pillar all the
    while: the last soul they'd ever suspect. (The aspiration lives in aspire.py;
    this module keeps the score.)

PLAYER-ONLY: heat is the player's alone — raised only from the player's own
risky verbs (REPL), decayed by a daily() that returns at once when no player
exists — so the headless NPC stream is byte-identical. State on the sim,
snapshotted:
  sim.notoriety      = float 0..100
  sim.did_wrong      = bool   (you have done a genuine covert wrong)
  sim.notoriety_marks = set   (threshold notices already given)
"""
from .core import clamp, first


# heat thresholds and the word the town uses at each
BANDS = [
    (0.0,  "clear",           ""),
    (20.0, "whispered about", "There's talk about you, low and careful. Nothing "
                              "you can answer — but you feel the room cool."),
    (45.0, "watched",         "The constable's eye has found you. Folk who owe "
                              "you nothing step wide of your shadow now."),
    (70.0, "notorious",       "You have a name in the valley, and it is not a "
                              "good one. Doors close before you reach them."),
]


def level(sim):
    return float(getattr(sim, "notoriety", 0.0) or 0.0)


def _marks(sim):
    d = getattr(sim, "notoriety_marks", None)
    if d is None:
        d = sim.notoriety_marks = set()
    return d


def band(sim):
    """The word the town would use for you now."""
    lv, name = level(sim), "clear"
    for thr, nm, _blurb in BANDS:
        if lv >= thr:
            name = nm
    return name


def heat(sim, amount, reason="", wrong=False):
    """Raise (or, negative, ease) the player's heat. Player-only. Crossing a band
    upward fires its notice once. `wrong=True` also marks a genuine covert deed."""
    player = next((r for r in sim.residents if r.is_player), None)
    if player is None:
        return
    before = level(sim)
    sim.notoriety = clamp(before + amount, 0.0, 100.0)
    if wrong:
        sim.did_wrong = True
    if amount > 0:
        for thr, nm, blurb in BANDS:
            if before < thr <= sim.notoriety and nm not in _marks(sim):
                _marks(sim).add(nm)
                if blurb and len(sim.player_notices) < 12:
                    sim.player_notices.append(f"⚑ {blurb}")


def daily(sim):
    """Talk dies down when you give it nothing to feed on — heat cools a little
    each quiet day. Player-only → no player, no change, byte-identical."""
    player = next((r for r in sim.residents if r.is_player), None)
    if player is None or not player.alive:
        return
    nt = sim.tuning.notoriety
    lv = level(sim)
    if lv <= 0:
        return
    sim.notoriety = clamp(lv - nt.cool_per_day, 0.0, 100.0)
    # once you've dropped back to clear, the bands can startle you again
    if sim.notoriety < BANDS[1][0]:
        _marks(sim).clear()


# ---- readout -------------------------------------------------------------
def status_line(sim):
    """A line for status when your name has begun to darken. '' if clear."""
    lv = level(sim)
    if lv < BANDS[1][0]:
        return ""
    return f"  notoriety: {band(sim)} ({lv:.0f}/100) — live quiet and it will fade"
