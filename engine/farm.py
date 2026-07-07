#!/usr/bin/env python3
"""
Hollow Hearth — farm & craft (Phase 1f, the Stardew Valley pillar)
==================================================================
A production economy of your own, alongside the wage jobs: turn ground and
seasons into crops, crops and beasts into food and goods, and goods into coin —
or into the very tokens you press on the people you love.

The chain, end to end:
    seed --(days + the right SEASON)--> crop --(cook / craft)--> dish or good
    good --> sold at market for coin  |  eaten for a better meal  |  GIVEN away

Seasons gate everything (nothing takes root in winter — the larder is what
carries you through it), so the calendar you already have (core.season_of) finally
bites on daily life. Crafting closes the loop with the keepsakes pillar (1e): grow
flowers, tie a posy, give it to your sweetheart — a handmade gift is treasured a
little more than a bought one.

Player-side only (the townsfolk don't farm), so it's almost purely additive state
and verbs — the NPC sim loop and its determinism are untouched. State (all
snapshotted):
    sim.player_plots   [{crop, planted, ready_day, dead}]   — the growing rows
    sim.player_animals [{kind, fed_day}]                    — the coop
    sim.player_larder  {item: qty}                          — what you've put by
"""
from .core import day_of, season_of

# crop -> (season it grows in, days to ripen, seed cost, market value, yield)
CROPS = {
    "turnips":  ("spring", 4, 2.0,  5.0, 2),
    "flowers":  ("spring", 3, 2.0,  4.0, 1),   # -> craft a posy
    "herbs":    ("summer", 3, 2.0,  4.0, 2),   # -> cook a preserve
    "barley":   ("summer", 6, 3.0,  8.0, 3),   # -> cook bread
    "flax":     ("autumn", 5, 3.0,  6.0, 2),   # -> craft cloth -> ribbon
    "pumpkins": ("autumn", 6, 4.0, 11.0, 2),
}

# beast -> (what it yields daily when fed, purchase price, market value of yield)
ANIMALS = {
    "hen":  ("egg",  22.0, 2.0),
    "goat": ("milk", 40.0, 3.0),
}

# dish -> (ingredients {item:qty}, hunger recovery when eaten, keepsake kind|None,
#          market value)
COOK = {
    "bread":     ({"barley": 1},        0.55, None,       6.0),
    "omelette":  ({"egg": 2},           0.50, None,       5.0),
    "cheese":    ({"milk": 2},          0.35, None,      10.0),
    "preserve":  ({"herbs": 2},         0.30, "preserve",  7.0),
    "pie":       ({"pumpkins": 1,
                   "barley": 1},        0.70, None,      14.0),
}

# good -> (materials {item:qty}, the keepsake kind it becomes, market value)
CRAFT = {
    "cloth":   ({"flax": 2},    None,     5.0),   # an intermediate
    "ribbon":  ({"cloth": 1},   "ribbon", 8.0),
    "posy":    ({"flowers": 1}, "posy",   6.0),
}

SELLABLE = set(CROPS) | {a[0] for a in ANIMALS.values()} \
    | set(COOK) | set(CRAFT)


def season_now(sim):
    return season_of(sim.tick, sim.tuning.calendar.season_days)


# --------------------------------------------------------------------- larder
def larder(sim):
    d = getattr(sim, "player_larder", None)
    if d is None:
        d = sim.player_larder = {}
    return d


def have(sim, item, qty=1):
    return larder(sim).get(item, 0) >= qty


def add_item(sim, item, qty=1):
    d = larder(sim)
    d[item] = d.get(item, 0) + qty
    return d[item]


def take_item(sim, item, qty=1):
    """Remove qty of item; returns True if it was there to take."""
    d = larder(sim)
    if d.get(item, 0) < qty:
        return False
    d[item] -= qty
    if d[item] <= 0:
        del d[item]
    return True


def value_of(sim, item):
    ft = sim.tuning.farm
    if item in CROPS:
        return CROPS[item][3]
    if item in COOK:
        return COOK[item][3]
    if item in CRAFT:
        return CRAFT[item][3]
    for kind, cost, val in ANIMALS.values():
        if item == kind:
            return val
    return ft.default_value


# ---------------------------------------------------------------- the rows
def plant(sim, crop):
    """Sow a crop in a fresh row. Returns (ok, message). Wrong season refuses;
    winter takes nothing."""
    ft = sim.tuning.farm
    if crop not in CROPS:
        return False, "unknown"
    season, grow, seed, _val, _y = CROPS[crop]
    if season_now(sim) != season:
        return False, season
    plots = _plots(sim)
    if len(plots) >= ft.plot_cap:
        return False, "full"
    d = day_of(sim.tick)
    plots.append({"crop": crop, "planted": d, "ready_day": d + grow,
                  "dead": False})
    _mark_farmed(sim)
    return True, "ok"


def _mark_farmed(sim):
    """Record that the player did real farm labour today (a farmhand's own
    fieldwork counts toward their trade — playtest finding F)."""
    if hasattr(sim, "player_farmed"):
        sim.player_farmed.add(day_of(sim.tick))


def _plots(sim):
    p = getattr(sim, "player_plots", None)
    if p is None:
        p = sim.player_plots = []
    return p


def _animals(sim):
    a = getattr(sim, "player_animals", None)
    if a is None:
        a = sim.player_animals = []
    return a


def ripe_plots(sim):
    d = day_of(sim.tick)
    return [p for p in _plots(sim)
            if not p["dead"] and d >= p["ready_day"]]


def harvest(sim):
    """Gather every ripe row into the larder. Returns a dict {crop: qty}."""
    got = {}
    d = day_of(sim.tick)
    keep = []
    for p in _plots(sim):
        if not p["dead"] and d >= p["ready_day"]:
            crop = p["crop"]
            y = CROPS[crop][4]
            add_item(sim, crop, y)
            got[crop] = got.get(crop, 0) + y
        else:
            keep.append(p)
    sim.player_plots = keep
    if got:
        _mark_farmed(sim)
    return got


# -------------------------------------------------------------- the coop
def buy_animal(sim, kind):
    _animals(sim).append({"kind": kind, "fed_day": day_of(sim.tick)})


def feed_animals(sim):
    """A day's feed keeps the coop laying. Returns how many were fed."""
    d = day_of(sim.tick)
    for a in _animals(sim):
        a["fed_day"] = d
    if _animals(sim):
        _mark_farmed(sim)
    return len(_animals(sim))


# -------------------------------------------------------------- cook & craft
def cook(sim, dish):
    """Turn larder ingredients into a dish. Returns (ok, reason)."""
    if dish not in COOK:
        return False, "unknown"
    need, _rec, _keep, _val = COOK[dish]
    if not all(have(sim, i, q) for i, q in need.items()):
        return False, "short"
    for i, q in need.items():
        take_item(sim, i, q)
    add_item(sim, dish)
    return True, "ok"


def craft(sim, good):
    """Turn materials into a good (some become giftable keepsakes)."""
    if good not in CRAFT:
        return False, "unknown"
    need, _keep, _val = CRAFT[good]
    if not all(have(sim, i, q) for i, q in need.items()):
        return False, "short"
    for i, q in need.items():
        take_item(sim, i, q)
    add_item(sim, good)
    return True, "ok"


def keepsake_kind(item):
    """If a larder item can be given as a keepsake, the kind it becomes."""
    if item in COOK and COOK[item][2]:      # (ingredients, recovery, KIND, value)
        return COOK[item][2]
    if item in CRAFT and CRAFT[item][1]:    # (materials, KIND, value)
        return CRAFT[item][1]
    return None


def dish_recovery(item):
    return COOK[item][1] if item in COOK else None


def sell(sim, item, qty=1):
    """Sell produce/goods at market for coin. Returns (ok, coin_earned)."""
    if item not in SELLABLE or not have(sim, item, qty):
        return False, 0.0
    take_item(sim, item, qty)
    coin = value_of(sim, item) * qty
    return True, coin


# ---------------------------------------------------------------- daily tick
def daily(sim):
    """Advance the farm a day: rows wither if their season has passed unharvested;
    a fed coop yields into the larder. Player-only, so no NPC ripple."""
    ft = sim.tuning.farm
    d = day_of(sim.tick)
    for p in _plots(sim):
        if p["dead"]:
            continue
        # a crop out of its season for too long past ripening spoils in the ground
        if season_now(sim) != CROPS[p["crop"]][0] and d > p["ready_day"] + ft.spoil_grace:
            p["dead"] = True
    for a in _animals(sim):
        if d - a["fed_day"] <= ft.feed_grace:
            add_item(sim, ANIMALS[a["kind"]][0])   # a fed beast gives
