"""
decor.py — home & decoration depth (phase 1.10)
===============================================
The Homebody / Decorator pillar (Animal Crossing's HHA, The Sims' build mode).
Phase 1e gave the player a comfort ladder and a charm counter — a snug room, but
an anonymous one. This adds the DEPTH: a catalogue of named furniture and decor
PIECES, each in a STYLE, placed into the ROOMS of your home. A room furnished
all of a piece (one coherent style) reads as HANDSOME; a jumble reads as
cluttered. The whole home earns an AESTHETIC, and — the load-bearing bit — a
fine home reads SOCIALLY: it rests you better, lifts your own spirits, and lets
you HOST a gathering whose warmth (guests cheered, standing gained) scales with
how handsome the place is.

This layers cleanly ON TOP of 1e: the old furnish/decorate ladder is the quick
baseline; placing named pieces is the deeper route, and both feed the aesthetic.

PLAYER-ONLY: every verb and effect flows from the player (there is no NPC home
to furnish), and daily/host are gated on the player existing — so the headless
NPC stream is byte-identical. State on the sim, snapshotted:
  sim.home_items = [{"key","room","tick"}]
  sim._host_cd   = day of the last home gathering
"""
from .core import first, clamp, clampi


ROOMS = ["the hearth-room", "the bedchamber", "the kitchen", "the parlour"]
STYLES = ("rustic", "genteel", "curio")

# key -> (name, room, style, quality, kind, price)
#   quality  : aesthetic points the piece is worth
#   kind     : "comfort" (body — rest) | "charm" (heart — spirits)
PIECES = {
    # the hearth-room
    "settle":     ("an oak settle",         ROOMS[0], "rustic",  2, "comfort", 18),
    "hearth-rug": ("a braided hearth-rug",  ROOMS[0], "rustic",  1, "charm",    8),
    "armchair":   ("a wing-back armchair",  ROOMS[0], "genteel", 2, "comfort", 24),
    "mantel-clock": ("a mantel clock",      ROOMS[0], "genteel", 3, "charm",   30),
    # the bedchamber
    "quilt-bed":  ("a good quilted bed",    ROOMS[1], "rustic",  3, "comfort", 28),
    "press":      ("a linen press",         ROOMS[1], "genteel", 2, "comfort", 20),
    "washstand":  ("a marble washstand",    ROOMS[1], "genteel", 2, "charm",   16),
    # the kitchen
    "dresser":    ("a Welsh dresser",       ROOMS[2], "rustic",  2, "charm",   22),
    "copper-pans": ("a rack of copper pans", ROOMS[2], "rustic",  1, "charm",   10),
    "spice-rack": ("a turned spice-rack",   ROOMS[2], "genteel", 1, "charm",    9),
    # the parlour
    "curio-cabinet": ("a cabinet of curios", ROOMS[3], "curio",  3, "charm",   26),
    "prints":     ("botanical prints",      ROOMS[3], "genteel", 2, "charm",   14),
    "ship-bottle": ("a ship in a bottle",   ROOMS[3], "curio",   1, "charm",    7),
    "pianoforte": ("a little pianoforte",   ROOMS[3], "genteel", 3, "comfort", 40),
}


def piece(key):
    p = PIECES.get(key)
    if p is None:
        return None
    n, room, style, quality, kind, price = p
    return {"key": key, "name": n, "room": room, "style": style,
            "quality": quality, "kind": kind, "price": price}


def match(q):
    """Find a piece key by loose name/key match."""
    q = (q or "").strip().lower()
    if not q:
        return None
    if q in PIECES:
        return q
    for k, (n, *_rest) in PIECES.items():
        if q in k or q in n.lower():
            return k
    return None


def placed(sim):
    return getattr(sim, "home_items", None) or []


def has(sim, key):
    return any(it["key"] == key for it in placed(sim))


def by_room(sim):
    rooms = {r: [] for r in ROOMS}
    for it in placed(sim):
        rooms.setdefault(it["room"], []).append(it)
    return rooms


def place(sim, key):
    """Put a bought piece in its room. Returns the piece dict."""
    p = piece(key)
    if p is None:
        return None
    sim.home_items = placed(sim) + [{"key": key, "room": p["room"],
                                     "tick": sim.tick}]
    return p


# ---- the aesthetic -------------------------------------------------------
def _room_score(items):
    """A room's worth: its pieces' quality, plus a bonus for a coherent style,
    minus a little for a jumble of three."""
    if not items:
        return 0.0
    base = sum(PIECES[it["key"]][3] for it in items)
    styles = [PIECES[it["key"]][2] for it in items]
    top = max(set(styles), key=styles.count)
    same = styles.count(top)
    coherence = (same - 1) * 1.5 if same >= 2 else 0.0     # reward a theme
    clutter = 1.0 if len(set(styles)) >= 3 else 0.0        # punish a jumble
    return base + coherence - clutter


def aesthetic(sim):
    """The whole home's aesthetic — the styled pieces, plus a nod to the bare
    comfort/charm ladder underneath."""
    from . import keepsakes
    rooms = by_room(sim)
    score = sum(_room_score(its) for its in rooms.values())
    score += 0.5 * getattr(sim, "player_comfort", 0)
    score += 0.5 * keepsakes.home_charm(sim)
    return score


TIERS = [(15, "a showpiece"), (8, "handsome"), (3, "snug"), (0, "bare")]


def tier(sim):
    a = aesthetic(sim)
    for thresh, name in TIERS:
        if a >= thresh:
            return name
    return "bare"


def tier_index(sim):
    """0 bare .. 3 showpiece."""
    names = [n for _t, n in reversed(TIERS)]
    return names.index(tier(sim))


def dominant_style(sim):
    styles = [PIECES[it["key"]][2] for it in placed(sim)]
    if not styles:
        return None
    return max(set(styles), key=styles.count)


def coherent_rooms(sim):
    """Rooms with ≥2 pieces all of one style — the mark of a decorator's hand."""
    n = 0
    for its in by_room(sim).values():
        styles = [PIECES[it["key"]][2] for it in its]
        if len(styles) >= 2 and len(set(styles)) == 1:
            n += 1
    return n


# ---- the payoffs (all player-only) ---------------------------------------
def rest_bonus(sim):
    """A handsome home rests the body a shade better (adds to sleep recovery)."""
    return sim.tuning.decor.rest_per_tier * tier_index(sim)


def daily(sim):
    """A home that is truly, handsomely yours lifts the spirits each morning —
    over and above the bare charm counter. Player-only; no player → no-op."""
    p = next((r for r in sim.residents if r.is_player), None)
    if p is None or not p.alive:
        return
    if sim.player_dwelling not in ("rented", "owned"):
        return
    if p.location != p.home or getattr(p, "homeless", False):
        return
    ti = tier_index(sim)
    if ti <= 0:
        return
    from . import moods
    moods.remember(sim, p, "cheer", clamp(sim.tuning.decor.home_cheer * ti),
                   f"a home that's {tier(sim)} — and all your own")


def can_host(sim):
    dt = sim.tuning.decor
    from .core import day_of
    last = getattr(sim, "_host_cd", -999)
    return day_of(sim.tick) - last >= dt.host_cooldown_days


def host(sim, player):
    """Throw a gathering at your home. Warmth scales with how handsome it is:
    present friends are cheered and your standing rises. Returns (msg, ticks)."""
    dt = sim.tuning.decor
    from .core import day_of
    if sim.player_dwelling not in ("rented", "owned"):
        return ("you've no home of your own to host in — a rented or bought "
                "cottage, first.", 0)
    if player.location != player.home:
        return (f"you'd host at home (go {player.home}).", 0)
    if not can_host(sim):
        return ("you've had folk round too lately — give it a few days.", 0)
    ti = tier_index(sim)
    ft = sim.tuning.life.friend_trust
    # who'll come: friends near enough to fetch, best-disposed first
    guests = [o for o in sim.residents
              if o.alive and not o.is_player and not sim._is_child(o)
              and sim.tick >= o.travel_until and o.action != "sleep"
              and o.rel(player.rid).trust >= ft // 2]
    guests.sort(key=lambda o: o.rel(player.rid).trust, reverse=True)
    guests = guests[:dt.max_guests]
    if not guests:
        return ("you'd want a friend or two to ask round first — no one to "
                "come just now.", 0)
    sim._host_cd = day_of(sim.tick)
    from . import moods
    cheer = dt.guest_cheer_base + dt.guest_cheer_per_tier * ti
    for o in guests:
        moods.remember(sim, o, "cheer", clamp(cheer),
                       f"a fine evening at {first(player)}'s")
        r = o.rel(player.rid)
        r.affinity = clampi(r.affinity + dt.guest_affinity)
    gain = dt.host_reputation_base + dt.host_reputation_per_tier * ti
    player.reputation = clampi(player.reputation + gain, -50, 50)
    player.needs["social"] = clamp(player.needs["social"] + 0.3)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.3)
    sim.town.remember(player.home, sim.tick,
                      f"{first(player)} hosted a gathering")
    names = ", ".join(first(o) for o in guests)
    look = {"bare": "plain but warm", "snug": "snug",
            "handsome": "handsome", "a showpiece": "the talk of the lane"}[tier(sim)]
    sim.chron("event", f"{first(player)} had folk round of an evening.")
    return (f"You have them round — {names}. The place looks {look}, and the "
            f"evening goes well; folk leave the warmer toward you.",
            dt.host_hours * _TPH())


# ---- readout -------------------------------------------------------------
def rooms_lines(sim):
    lines = [f"YOUR HOME  — {tier(sim)}  (aesthetic {aesthetic(sim):.0f})"]
    dom = dominant_style(sim)
    if dom:
        lines.append(f"  its character: {dom}"
                     + (f", {coherent_rooms(sim)} room(s) all of a piece"
                        if coherent_rooms(sim) else ""))
    rooms = by_room(sim)
    for r in ROOMS:
        its = rooms.get(r, [])
        if its:
            desc = ", ".join(f"{PIECES[it['key']][0]} ({PIECES[it['key']][2]})"
                             for it in its)
        else:
            desc = "—"
        lines.append(f"  {r}: {desc}")
    return lines


def catalogue_lines(sim):
    lines = ["PIECES TO BE HAD  (place <name>)"]
    for r in ROOMS:
        pcs = [k for k, v in PIECES.items() if v[1] == r]
        lines.append(f"  {r}:")
        for k in pcs:
            n, _room, style, quality, kind, price = PIECES[k]
            mark = "✔" if has(sim, k) else " "
            lines.append(f"    {mark} {n}  — {style}, £{price:g}")
    return lines


def _TPH():
    from .core import TICKS_PER_HOUR
    return TICKS_PER_HOUR
