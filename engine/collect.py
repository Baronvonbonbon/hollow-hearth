"""
collect.py — the collection pillar (phase 1.7)
==============================================
The Animal-Crossing dimension: gather the valley's flora, fauna, and old relics,
fill a catalogue, and give to the town's cabinet. Foraging and fishing are
seasonal, place-gated gathering loops; relics are unearthed while searching old
ground — and some carry a scrap of FOLKLORE that is really a half-forgotten
crime, so the collector and the sleuth walk the same lanes (the spine's hook).

PLAYER-ONLY (verbs live in the REPL), so the headless NPC stream is untouched.
State on the sim, snapshotted:
  sim.player_collection = {"forage": set, "fish": set, "relic": set}
  sim.town_collection   = set   (specimens given to the cabinet)
"""

# forageables by season — a wild larder that turns with the year
FORAGE = {
    "spring": ["wild garlic", "primroses", "morels", "sorrel"],
    "summer": ["blackberries", "chanterelles", "dog-roses", "meadowsweet"],
    "autumn": ["sloes", "hazelnuts", "penny-buns", "rosehips"],
    "winter": ["holly", "mistletoe", "winter cress", "chestnuts"],
}

# fish — some run only in certain seasons
_ALL = ("spring", "summer", "autumn", "winter")
FISH = {
    "minnow": _ALL, "roach": _ALL, "perch": _ALL, "carp": _ALL,
    "trout": ("spring", "summer"), "eel": ("summer", "autumn"),
    "pike": ("autumn", "winter"), "grayling": ("winter", "spring"),
}

# relics unearthed in old ground — a handful carry folklore (a cold lead)
RELICS = ["a Roman coin", "a clay pipe", "a rusted key", "a bone comb",
          "a lead token", "a child's shoe", "a tarnished locket",
          "an old horseshoe"]
FOLKLORE = {
    "a child's shoe": "they say a child drowned in the millpond, long ago, and "
                      "was never named; folk still leave the far side alone.",
    "a tarnished locket": "an old family kept a scandal quiet with coin, the "
                          "story goes — a face in a locket no one will own to.",
    "a bone comb": "the crossroads was a burying-place once, before the church; "
                   "the ground remembers what the register forgot.",
}
RELIC_PLACES = ("the Churchyard", "the Mill", "the old bridge", "the crossroads")
WATER = ("the millpond", "the old bridge")

TOTAL = sum(len(v) for v in FORAGE.values()) + len(FISH) + len(RELICS)


def _col(sim):
    return sim.player_collection


def season_now(sim):
    from . import farm
    return farm.season_now(sim)


def forageables_here(sim, place_kind):
    """In-season forageables, if you're on wild ground."""
    if place_kind != "outdoor":
        return []
    return list(FORAGE.get(season_now(sim), []))


def _pick(sim, pool, found, prefer_new):
    """A skilled hand (prefer_new>0) is likelier to turn up something UNFOUND."""
    if prefer_new and sim.rng.random() < prefer_new:
        unseen = [k for k in pool if k not in found]
        if unseen:
            pool = unseen
    return sim.rng.choice(pool)


def forage(sim, place_kind, prefer_new=0.0):
    """Find an in-season wild thing. Returns (key, is_new) or (None, reason)."""
    here = forageables_here(sim, place_kind)
    if not here:
        if place_kind != "outdoor":
            return None, "there's nothing to forage here — try the fields, the "\
                         "lanes, the churchyard."
        return None, "nothing is in season to forage just now."
    got = _pick(sim, here, _col(sim)["forage"], prefer_new)
    new = got not in _col(sim)["forage"]
    _col(sim)["forage"].add(got)
    return got, new


def fish(sim, prefer_new=0.0):
    """Land an in-season fish. Returns (key, is_new)."""
    s = season_now(sim)
    run = [k for k, seas in FISH.items() if s in seas]
    got = _pick(sim, run, _col(sim)["fish"], prefer_new)
    new = got not in _col(sim)["fish"]
    _col(sim)["fish"].add(got)
    return got, new


def unearth_relic(sim):
    """Turn up a relic in old ground. Returns (key, is_new, folklore|None)."""
    got = sim.rng.choice(RELICS)
    new = got not in _col(sim)["relic"]
    _col(sim)["relic"].add(got)
    return got, new, FOLKLORE.get(got)


def have(sim, key):
    c = _col(sim)
    return key in c["forage"] or key in c["fish"] or key in c["relic"]


def donate(sim, key):
    """Give a discovered specimen to the town's cabinet."""
    if not have(sim, key):
        return False
    sim.town_collection.add(key)
    return True


def found_count(sim):
    return sum(len(v) for v in _col(sim).values())


def season_complete(sim):
    """True if any season's forageables are all in the catalogue."""
    c = _col(sim)["forage"]
    return any(all(k in c for k in ks) for ks in FORAGE.values())


def catalogue_lines(sim):
    c = _col(sim)
    given = f", {len(sim.town_collection)} given to the town" \
        if sim.town_collection else ""
    lines = [f"THE CATALOGUE  ({found_count(sim)}/{TOTAL} known{given})",
             f"  season now: {season_now(sim)}",
             "  WILD THINGS (forage):"]
    for seas, ks in FORAGE.items():
        got = [k for k in ks if k in c["forage"]]
        lines.append(f"    {seas:<7} ({len(got)}/{len(ks)}): "
                     + (", ".join(got) if got else "—"))
    lines.append(f"  FISH ({len(c['fish'])}/{len(FISH)}): "
                 + (", ".join(sorted(c["fish"])) or "—"))
    lines.append(f"  RELICS ({len(c['relic'])}/{len(RELICS)}): "
                 + (", ".join(sorted(c["relic"])) or "—"))
    return lines
