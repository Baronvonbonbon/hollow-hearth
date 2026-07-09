"""
memoir.py — the memory book (phase 1.16)
========================================
The chronicle made personal. Where the casebook is the cold ledger of a crime,
the memory book is the warm one — the moments of a life kept for their own sake:
who you are and why you came, the day you married, a case seen through at last, a
child welcomed, the first frost, a friend laid in the churchyard. It captures
these as they happen, and you may jot your own.

It's the Drifter's reason to look closely and the counterweight to the casebook:
a life is not only the wrong done in it.

PLAYER-ONLY: observe() runs from the REPL after each command (never headless, so
the NPC stream is untouched); every entry is the player's own. State on the sim,
snapshotted:
  sim.memoir       = [{"day","tick","text","tag","opening"}]
  sim.memoir_marks = set   (tags already recorded, so a moment is kept but once)
"""
from .core import first, day_of, season_of


def book(sim):
    d = getattr(sim, "memoir", None)
    if d is None:
        d = sim.memoir = []
    return d


def _marks(sim):
    d = getattr(sim, "memoir_marks", None)
    if d is None:
        d = sim.memoir_marks = set()
    return d


def capture(sim, text, tag=None, opening=False):
    """Keep a moment. If `tag` is given the moment is kept only once. Returns
    True if a new entry was written."""
    if tag is not None:
        if tag in _marks(sim):
            return False
        _marks(sim).add(tag)
    book(sim).append({"day": day_of(sim.tick), "tick": sim.tick,
                      "text": text, "tag": tag or "", "opening": opening})
    return True


# ---- automatic capture ---------------------------------------------------
def observe(sim, player):
    """Watch the player's life for a moment worth keeping and write it down —
    once each. Called from the REPL after every action (player-only)."""
    if player is None or not player.alive:
        return

    # a title the valley has given you
    for t in getattr(sim, "player_titles", []):
        capture(sim, f"They began to call me {t}. I did not ask them to — which "
                     f"is how I know I earned it.", tag=f"title:{t}")

    # the day you married
    for oid, rel in player.rels.items():
        if rel.bond == "partner":
            o = sim.byid(oid)
            if o:
                capture(sim, f"I married {first(o)}. Whatever else this valley "
                             f"holds, it holds a home now.", tag=f"wed:{oid}")

    # a child welcomed into the household
    from . import legacy
    try:
        for c in legacy.player_children(sim, player):
            capture(sim, f"{first(c)} came into our household. A small, loud, "
                         f"astonishing thing.", tag=f"child:{c.rid}")
    except Exception:
        pass

    # a case seen through
    m = sim.mystery
    if m is not None and (getattr(m, "resolved", False)
                          or getattr(m, "prevention_claimed", False)):
        capture(sim, "The case that haunted me was seen through at last. I can "
                     "look at the lanes again and see only lanes.",
                tag=f"case:{getattr(sim, 'case_count', 1)}")

    # an old grief laid to rest (folklore, 1.12)
    for lg in getattr(sim, "legends_laid", ()):
        capture(sim, f"I laid an old grief of the valley — {lg.replace('_', ' ')} "
                     f"— to its rest. The ground felt lighter for it.",
                tag=f"laid:{lg}")

    # a dear one lost
    for oid, rel in player.rels.items():
        if rel.bond in ("partner", "family", "close_friend"):
            o = sim.byid(oid)
            if o is not None and not o.alive:
                capture(sim, f"{first(o)} was laid in the churchyard. I will keep "
                             f"them here, at least.", tag=f"loss:{oid}")

    # the turning of the seasons — the first of each, once a year
    _season_moment(sim)


_SEASON_LINE = {
    "spring": "The first green came back to the valley. It always surprises me.",
    "summer": "High summer, and the whole valley out of doors. A good time to "
              "be among folk.",
    "autumn": "The first cold snap, and woodsmoke on the lanes. The year turns "
              "toward the hearth.",
    "winter": "The first frost. The valley went quiet and white and close.",
}


def _season_moment(sim):
    s = season_of(sim.tick, sim.tuning.calendar.season_days)
    year = (day_of(sim.tick) - 1) // (sim.tuning.calendar.season_days * 4)
    capture(sim, _SEASON_LINE[s], tag=f"season:{s}:{year}")


# ---- readout -------------------------------------------------------------
def memoir_lines(sim):
    from . import background
    b = background.of(sim)
    lines = ["THE MEMORY BOOK"]
    if b:
        lines.append(f"  {b['name']} — {b['reason']}")
    entries = book(sim)
    if not entries:
        lines.append("  (empty yet. Life will fill it — or jot a moment with "
                     "'note <something>'.)")
        return lines
    lines.append("")
    for e in entries:
        head = "  ~ " if e.get("opening") else f"  Day {e['day']}: "
        lines.append(f"{head}{e['text']}")
    return lines
