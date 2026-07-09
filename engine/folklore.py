"""
folklore.py — the valley's legends & the uncanny (phase 1.12)
=============================================================
The gothic side of a Hollow Hearth. The valley remembers its dead and half-
believes its stories — and here those stories become a thing the player can
gather, and sometimes lay to rest. Two layers, fused:

  • FOLKLORE as a set (the Collector) AND cold cases (the Investigator). A body
    of named LEGENDS, each tied to a place; some are a real old crime half-
    forgotten. You LEARN them — from an elder's telling, or from a relic you
    unearth (1.7's relic-folklore is exactly a legend's physical token). Learn a
    cold legend AND hold its token, go to the place, and you may LAY IT TO REST
    — a small, warm closure. The collector's folklore set and the sleuth's cold
    case are one thing.

  • THE UNCANNY, dialable and ambiguous (is it a ghost, or a guilty conscience
    and a rumour?). SUPERSTITION colours behaviour — at the dark of the moon,
    the timid and devout shun the lonely places. HAUNTINGS manifest omens at the
    valley's unquiet ground — a light in the mill, a chill at the crossroads —
    that read as gossip and a lead. BOTH default OFF (uncanny.superstition = 0,
    uncanny.haunt_chance = 0), so a classic town is byte-identical; turn them up
    for the gothic register.

PLAYER-ONLY for the folklore set (learning/laying live in the REPL). The uncanny
engine layer is default-off, so the headless NPC stream is byte-identical unless
you dial it on. State on the sim, snapshotted:
  sim.legends_known = set(keys)
  sim.legends_laid  = set(cold keys laid to rest)
"""
from .core import first, clamp, clampi, day_of, is_night


# key, name, place, cold?, token (a relic — 1.7), the tale, the lead (cold only)
LEGENDS = [
    {"key": "drowned", "name": "The Drowned Girl of the Millpond",
     "place": "the millpond", "cold": True, "token": "a child's shoe",
     "tell": "a child drowned in the millpond, long ago, and was never named; "
             "folk still leave the far side alone.",
     "lead": "the shoe you hold was a child's — and no child of the register "
             "ever went missing. Someone unnamed was grieved in secret."},
    {"key": "locket", "name": "The Locket No One Will Own",
     "place": "the Churchyard", "cold": True, "token": "a tarnished locket",
     "tell": "an old family kept a scandal quiet with coin, the story goes — a "
             "face in a locket no one will own to.",
     "lead": "the face in the locket matches no headstone here. A life was "
             "spent from the parish and paid to be forgotten."},
    {"key": "crossroads", "name": "The Crossroads Dead",
     "place": "the crossroads", "cold": True, "token": "a bone comb",
     "tell": "the crossroads was a burying-place once, before the church; the "
             "ground remembers what the register forgot.",
     "lead": "the comb is a woman's, and old. They buried the unshriven at "
             "crossroads — a death the church would not take in."},
    {"key": "mill-light", "name": "The Light in the Old Mill",
     "place": "the Mill", "cold": False, "token": None,
     "tell": "a lamp is seen in the mill of a night, though the wheel's been "
             "still for years and no one keeps it.", "lead": None},
    {"key": "bridge-toll", "name": "The Toll of the Old Bridge",
     "place": "the old bridge", "cold": False, "token": None,
     "tell": "cross the old bridge after dark without a coin for the water, they "
             "say, and it will take something of yours instead.", "lead": None},
    {"key": "hearth-guest", "name": "The Hearth-Guest",
     "place": "the Tavern", "cold": False, "token": None,
     "tell": "the Tavern keeps a chair no one sits in — for the hearth-guest, "
             "the old luck of the house, who must always find room.",
     "lead": None},
]
_BY_KEY = {lg["key"]: lg for lg in LEGENDS}
_BY_TOKEN = {lg["token"]: lg for lg in LEGENDS if lg["token"]}
HAUNTED_PLACES = tuple(lg["place"] for lg in LEGENDS
                       if lg["place"] in ("the millpond", "the Churchyard",
                                          "the crossroads", "the Mill",
                                          "the old bridge"))
TOTAL = len(LEGENDS)


def by_key(key):
    return _BY_KEY.get(key)


def legend_for_token(token):
    return _BY_TOKEN.get(token)


def known(sim):
    d = getattr(sim, "legends_known", None)
    if d is None:
        d = sim.legends_known = set()
    return d


def laid(sim):
    d = getattr(sim, "legends_laid", None)
    if d is None:
        d = sim.legends_laid = set()
    return d


def learn(sim, key):
    """Come to know a legend. Returns the legend if it's newly learned."""
    lg = by_key(key)
    if lg is None or key in known(sim):
        return None
    known(sim).add(key)
    return lg


def match(sim, q):
    q = (q or "").strip().lower()
    if not q:
        return None
    for lg in LEGENDS:
        if q in lg["key"] or q in lg["name"].lower() or q in lg["place"].lower():
            return lg
    return None


# ---- hearing a tale ------------------------------------------------------
def _elder_here(sim, player):
    """An older soul on hand who might share a tale — the eldest present."""
    ut = sim.tuning.uncanny
    here = [o for o in sim.residents
            if o.alive and not o.is_player and o.location == player.location
            and sim.tick >= o.travel_until and o.action != "sleep"
            and o.age >= ut.elder_age]
    if not here:
        return None
    return max(here, key=lambda o: o.age)


def hear(sim, player):
    """Hear a local legend from an elder on hand — one you don't know, fitting
    where you are if it can. Returns (message, ticks)."""
    elder = _elder_here(sim, player)
    if elder is None:
        return ("no one old enough for the old tales is about — try the Tavern, "
                "or the churchyard bench.", 0)
    unknown = [lg for lg in LEGENDS if lg["key"] not in known(sim)]
    if not unknown:
        return (f"{first(elder)} has no tale you've not already heard.", 0)
    unknown.sort(key=lambda lg: lg["place"] == player.location, reverse=True)
    lg = unknown[0]
    learn(sim, lg["key"])
    tail = ""
    if lg["cold"]:
        tail = "  There's the shape of something real in it — an old wrong, if " \
               "you'd chase it."
    return (f"{first(elder)} tells you a tale: {lg['name']}. \"{lg['tell']}\""
            f"{tail}", 2)


def sense(sim, player):
    """Standing in a haunted place, you may feel the legend that clings to it —
    a player-only way to learn one without an elder (fits the gothic wandering)."""
    here = [lg for lg in LEGENDS if lg["place"] == player.location
            and lg["key"] not in known(sim)]
    if not here:
        return None
    lg = here[0]
    learn(sim, lg["key"])
    return lg


# ---- laying a ghost to rest ---------------------------------------------
def can_lay(sim, player, key):
    lg = by_key(key)
    if lg is None or not lg["cold"]:
        return False, "that's a tale, not a grief to be laid."
    if key not in known(sim):
        return False, "you don't yet know that story well enough."
    if key in laid(sim):
        return False, "that one is already at peace."
    if lg["token"] not in sim.player_collection.get("relic", set()):
        return False, (f"you'd need what the ground kept of it — {lg['token']} — "
                       f"unearthed and in hand.")
    if player.location != lg["place"]:
        return False, f"it must be done where it lies — at {lg['place']}."
    return True, ""


def lay(sim, player, key):
    """Lay a cold legend to rest: name the unnamed, and let the place be quiet.
    Returns (message, ticks)."""
    ok, why = can_lay(sim, player, key)
    if not ok:
        return (why, 0)
    ut = sim.tuning.uncanny
    lg = by_key(key)
    laid(sim).add(key)
    quiet_place(sim, lg["place"])
    player.reputation = clampi(player.reputation + ut.lay_standing, -50, 50)
    from . import moods
    moods.remember(sim, player, "cheer", 0.6, f"laying {lg['name']} to rest")
    sim.town.remember(lg["place"], sim.tick,
                      f"an old grief was laid to rest here")
    sim.chron("event", f"{first(player)} laid {lg['name']} to rest. The valley "
                       f"sleeps a little easier for it.")
    return (f"You do what was never done: you name what the ground kept, and let "
            f"it lie. {lg['lead']} {lg['place'].capitalize()} is quiet now.", 3)


# ---- the uncanny engine layer (DEFAULT OFF → byte-identical) --------------
def dark_of_moon(sim):
    ut = sim.tuning.uncanny
    return (day_of(sim.tick) % ut.moon_days) < ut.dark_nights


def superstitious_avoidance(sim, r, place, action):
    """True if this soul would shun this spot now (dark of the moon, a lonely
    haunted place, a timid or devout heart). Only ever consulted when the dial is
    up — the caller gates on uncanny.superstition first."""
    p = sim.town.places.get(place)
    if p is None or "isolated" not in p.tags:
        return False
    if action not in ("socialize", "relax"):
        return False
    if not (r.has("timid") or r.has("devout")):
        return False
    return is_night(sim.tick) and dark_of_moon(sim)


def mark_unquiet(sim, place):
    """Record ground freshly troubled by a death — read only by the haunting
    layer, and only when it's dialled on. A harmless internal note otherwise."""
    sim.__dict__.setdefault("_unquiet", [])
    sim._unquiet.append((place, day_of(sim.tick)))
    sim._unquiet = sim._unquiet[-8:]


def quiet_place(sim, place):
    uq = sim.__dict__.get("_unquiet")
    if uq:
        sim._unquiet = [(pl, d) for pl, d in uq if pl != place]
    sim.__dict__.setdefault("_at_peace", set()).add(place)


def uncanny_daily(sim):
    """Manifest an omen at the valley's unquiet ground — ambiguous, atmospheric,
    and a lead. DEFAULT OFF: returns before touching any RNG unless the dial is
    up, so the headless stream is byte-identical to a classic town."""
    ut = sim.tuning.uncanny
    if not ut.haunt_chance:
        return
    rng = sim.stream("uncanny")
    if rng.random() >= ut.haunt_chance:
        return
    at_peace = sim.__dict__.get("_at_peace", set())
    # fresh graves trouble their ground; else the old haunted places do
    fresh = [pl for pl, d in sim.__dict__.get("_unquiet", [])
             if day_of(sim.tick) - d <= ut.unquiet_days and pl not in at_peace]
    pool = fresh or [p for p in HAUNTED_PLACES if p not in at_peace]
    if not pool:
        return
    place = rng.choice(pool)
    omens = ["a light where no lamp is kept", "a chill that has no wind in it",
             "a sound like weeping, then nothing", "footprints to the water and "
             "none away", "a door found open that was barred"]
    omen = rng.choice(omens)
    sim.chron("event", f"They speak of {place}: {omen}. Some say a soul that "
                       f"won't lie quiet; some say a guilty conscience.")
    for o in sim.residents:
        if o.alive and (o.home == place or o.location == place) \
                and (o.has("timid") or o.has("devout")):
            from . import moods
            moods.remember(sim, o, "fear", 0.4, f"the thing at {place}")
    # a player who knows the tied legend is handed a lead
    player = next((x for x in sim.residents if x.is_player), None)
    if player is not None and player.alive and len(sim.player_notices) < 12:
        lg = next((l for l in LEGENDS if l["place"] == place), None)
        tip = ""
        if lg and lg["cold"]:
            tip = f" (an old story haunts {place} — you might learn it, and " \
                  f"lay it to rest)"
        sim.player_notices.append(f"Word about town: something uncanny at "
                                  f"{place}.{tip}")


# ---- readout -------------------------------------------------------------
def folklore_lines(sim):
    k, ld = known(sim), laid(sim)
    lines = [f"THE VALLEY'S LEGENDS  ({len(k)}/{TOTAL} known)"]
    for lg in LEGENDS:
        if lg["key"] not in k:
            lines.append("   · (a tale you've not yet heard)")
            continue
        mark = "†" if lg["key"] in ld else ("✦" if lg["cold"] else " ")
        state = ""
        if lg["cold"]:
            state = "  — laid to rest" if lg["key"] in ld \
                else ("  — a cold case; " + ("you hold its token (lay it at "
                      + lg["place"] + ")" if lg["token"]
                      in sim.player_collection.get("relic", set())
                      else "find its token in the old ground"))
        lines.append(f" {mark} {lg['name']}  [{lg['place']}]{state}")
        lines.append(f"      \"{lg['tell']}\"")
    return lines
