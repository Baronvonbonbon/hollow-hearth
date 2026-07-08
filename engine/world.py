#!/usr/bin/env python3
"""
Hollow Hearth — world generation
================================
Builds the town: the spatial map of places, the residents, their roles/status,
the factions and institutions they belong to, and the seeded web of
multi-dimensional relationships and prior life-events. All randomness flows
through `sim.rng` so a seed reproduces a whole town; all quantities read from
`sim.tuning.world`.
"""

from .core import (Resident, Rel, Place, LifeEvent, TRAITS, clampi, first,
                    TICKS_PER_DAY)

# ----------------------------------------------------------------------------
# Content pools
# ----------------------------------------------------------------------------
MALE = ["Silas", "Josiah", "Ambrose", "Ezra", "Barnaby", "Thaddeus", "Amos",
        "Jasper", "Cornelius", "Alden", "Wren", "Elias", "Reuben", "Horace"]
FEMALE = ["Mabel", "Edith", "Hattie", "Prudence", "Winifred", "Clara", "Agnes",
          "Lottie", "Florence", "Cordelia", "Nan", "Susannah", "Verity", "Opal"]
SURNAMES = ["Ashby", "Coombe", "Fenwick", "Marsh", "Pike", "Rooke", "Sedge",
            "Thorn", "Vane", "Wick", "Yarrow", "Bram", "Culpepper", "Dell",
            "Harrow", "Larch"]

# role: (workplace, start, end, base_status, institution, owner_operated)
ROLES = {
    "parson":       ("the Church", 7, 19, 76, "Church", False),
    "doctor":       ("the Surgery", 8, 17, 78, "", False),
    "constable":    ("the Watch House", 9, 20, 64, "Watch", False),
    "schoolteacher":("the Schoolhouse", 8, 15, 66, "Church", False),
    "shopkeeper":   ("the General Store", 8, 18, 54, "Market", True),
    "tavern keeper":("the Tavern", 11, 23, 50, "Market", True),
    "miller":       ("the Mill", 6, 16, 50, "Market", True),
    "baker":        ("the Bakery", 5, 13, 50, "Market", True),
    "blacksmith":   ("the Smithy", 7, 17, 52, "Market", True),
    "postman":      ("the Post Office", 7, 15, 48, "Watch", False),
    "seamstress":   ("the Draper's", 9, 17, 45, "Market", True),
    "farmer":       ("the Fields", 6, 18, 40, "Grange", False),
    "gravedigger":  ("the Churchyard", 8, 16, 30, "Church", True),
}
WORKING_ROLES = ["parson", "doctor", "constable", "schoolteacher", "shopkeeper",
                 "tavern keeper", "miller", "baker", "blacksmith", "postman",
                 "seamstress", "farmer", "farmer", "gravedigger"]
IDLE = {"retired": 46, "homemaker": 40, "convalescent": 34}

# fixed public geography (name, kind, x, y, privacy, tags)
PUBLIC_PLACES = [
    ("the Market Square", "social", 0, 0, "public", ["busy", "open"]),
    ("the Tavern", "social", 1, 1, "public", ["drink", "loud"]),
    ("the Church", "civic", -2, 2, "public", ["quiet", "sacred"]),
    ("the Churchyard", "outdoor", -3, 3, "semi", ["quiet", "sacred", "isolated"]),
    ("the General Store", "work", 1, -1, "semi", ["busy"]),
    ("the Post Office", "work", 2, 0, "semi", []),
    ("the Surgery", "work", -1, -1, "semi", ["quiet"]),
    ("the Smithy", "work", 2, 2, "semi", ["loud"]),
    ("the Schoolhouse", "work", -2, -1, "semi", []),
    ("the Bakery", "work", 0, 2, "semi", []),
    ("the Mill", "work", 3, -2, "semi", ["isolated"]),
    ("the Draper's", "work", -1, 2, "semi", []),
    ("the Watch House", "civic", 2, -2, "semi", []),
    ("the Fields", "outdoor", 5, 4, "public", ["open"]),
    ("the old bridge", "outdoor", 5, -4, "public", ["isolated", "quiet"]),
    ("the millpond", "outdoor", 3, -3, "public", ["isolated", "quiet"]),
    ("the crossroads", "outdoor", 6, 0, "public", ["isolated"]),
]
SOCIAL_PLACES = ["the Tavern", "the Market Square", "the Church", "the General Store"]


class TownMap:
    def __init__(self, travel_speed=2.5, neighbor_radius=2.2):
        self.places = {}
        self.travel_speed = travel_speed
        self.neighbor_radius = neighbor_radius
        self.roads = {}                 # name -> set(name): the lane network
        self._paths = {}                # (a, b) -> [names]: path cache
    def add(self, p): self.places[p.name] = p
    def get(self, name): return self.places.get(name)
    def dist(self, a, b):
        pa, pb = self.places[a], self.places[b]
        return ((pa.x - pb.x) ** 2 + (pa.y - pb.y) ** 2) ** 0.5

    # ---- the procedural road network: lanes over the generated places ----
    def build_roads(self):
        """A minimum-spanning-tree of lanes rooted at the Market Square: every
        place is reachable, journeys follow believable paths through town, and
        travel time comes from distance actually walked."""
        names = list(self.places)
        if not names:
            return
        start = "the Market Square" if "the Market Square" in self.places \
            else names[0]
        self.roads = {n: set() for n in names}
        self._paths = {}
        in_tree = {start}
        while len(in_tree) < len(names):
            best = None
            # argmin over (distance, a, b): the full-tuple comparison breaks
            # distance ties by name, so the tree is identical regardless of
            # set-iteration order (hash randomisation must not reshape the map).
            for a in sorted(in_tree):
                for b in names:
                    if b in in_tree:
                        continue
                    cand = (self.dist(a, b), a, b)
                    if best is None or cand < best:
                        best = cand
            _, a, b = best
            self.roads[a].add(b)
            self.roads[b].add(a)
            in_tree.add(b)

    def path(self, a, b):
        """Waypoint list along the lanes from a to b (unique on a tree)."""
        if a == b:
            return [a]
        key = (a, b)
        hit = self._paths.get(key)
        if hit is not None:
            return hit
        if not self.roads or a not in self.roads or b not in self.roads:
            return [a, b]                # roads not built yet: as the crow flies
        parent = {a: None}
        frontier = [a]
        while frontier and b not in parent:
            nxt = []
            for n in frontier:
                for m in self.roads[n]:
                    if m not in parent:
                        parent[m] = n
                        nxt.append(m)
            frontier = nxt
        if b not in parent:
            return [a, b]
        out = [b]
        while parent[out[-1]] is not None:
            out.append(parent[out[-1]])
        out.reverse()
        self._paths[key] = out
        return out

    def road_dist(self, a, b):
        p = self.path(a, b)
        return sum(self.dist(p[i], p[i + 1]) for i in range(len(p) - 1))

    def travel_ticks(self, a, b):
        if a == b:
            return 0
        if a not in self.places or b not in self.places:
            return 1
        return max(1, round(self.road_dist(a, b) / self.travel_speed))

    def position(self, r, tick):
        """A resident's simulated position: at their place, or partway along
        the lanes if they are walking. Returns (x, y) or None."""
        dest = self.places.get(r.location)
        if dest is None:
            return None
        if (tick >= r.travel_until or not r.travel_from
                or r.travel_from not in self.places):
            return (dest.x, dest.y)
        route = self.path(r.travel_from, r.location)
        total = sum(self.dist(route[i], route[i + 1])
                    for i in range(len(route) - 1))
        dur = max(1, r.travel_until - r.travel_started)
        frac = max(0.0, min(1.0, (tick - r.travel_started) / dur))
        walked = total * frac
        acc = 0.0
        for i in range(len(route) - 1):
            seg = self.dist(route[i], route[i + 1])
            if seg > 0 and acc + seg >= walked:
                t = (walked - acc) / seg
                pa, pb = self.places[route[i]], self.places[route[i + 1]]
                return (pa.x + (pb.x - pa.x) * t, pa.y + (pb.y - pa.y) * t)
            acc += seg
        return (dest.x, dest.y)

    def neighbors(self, home_name, radius=None):
        """Other homes within `radius` — the basis of the proximity effect."""
        radius = radius if radius is not None else self.neighbor_radius
        out = []
        for n, p in self.places.items():
            if p.kind == "home" and n != home_name and \
                    self.dist(home_name, n) <= radius:
                out.append(n)
        return out
    def remember(self, name, tick, text):
        p = self.places.get(name)
        if p and p.privacy != "private":
            p.memories.append((tick, text))


# ----------------------------------------------------------------------------
def generate_world(sim):
    rng, wt = sim.rng, sim.tuning.world
    town = TownMap(wt.travel_speed, wt.neighbor_radius)
    for (name, kind, x, y, priv, tags) in PUBLIC_PLACES:
        town.add(Place(name, kind, x, y, owner=-1, privacy=priv, tags=list(tags)))
    sim.town = town
    sim.ledger = []
    sim.institutions = {"Church": [], "Watch": [], "Market": [], "Grange": []}

    residents = _make_residents(sim, rng, wt)
    sim.residents = residents
    _assign_short_names(residents)
    _place_homes(sim, rng)
    town.build_roads()
    _assign_factions_institutions(sim, rng, wt)
    _seed_relationships(sim, rng, wt)
    _seed_histories(sim, rng, wt)
    _seed_families(sim, rng, wt)         # 1.4d: a few established young families
    return residents


def _make_residents(sim, rng, wt):
    roles = WORKING_ROLES[:]
    rng.shuffle(roles)
    # every town keeps the law: if the shuffle would drop the constable,
    # swap them into the working set (the justice loop depends on one)
    if wt.n_working < len(roles) and "constable" not in roles[:wt.n_working]:
        i = roles.index("constable")
        roles[wt.n_working - 1], roles[i] = roles[i], roles[wt.n_working - 1]
    used, residents, rid = set(), [], 0

    def name(sex):
        pool = MALE if sex == "M" else FEMALE
        while True:
            full = f"{rng.choice(pool)} {rng.choice(SURNAMES)}"
            if full not in used:
                used.add(full)
                return full

    for i in range(wt.n_working + wt.n_idle):
        sex = rng.choice("MF")
        nm = name(sex)
        traits = rng.sample(list(TRAITS), rng.choice([2, 2, 3]))
        if i < wt.n_working:
            role = roles[i % len(roles)]
            wp, ws, we, base, inst, owned = ROLES[role]
            age = rng.randint(20, 64)
        else:
            role = rng.choice(list(IDLE))
            wp, ws, we, base, inst, owned = "", 0, 0, IDLE[role], "", False
            age = rng.randint(66, 82) if role != "homemaker" else rng.randint(24, 55)
        r = Resident(rid, nm, sex, age, traits, role, wp, ws, we,
                     home=f"{nm}'s cottage", base_status=float(base))
        r.wealth = round(rng.uniform(20, 80) * (base / 50.0), 1)
        r.needs = {k: round(rng.uniform(0.55, 0.9), 2)
                   for k in ("energy", "hunger", "social", "fun")}
        # owner-operated trades own their workplace
        if wp and owned and wp in sim.town.places:
            sim.town.places[wp].owner = rid
        residents.append(r)
        rid += 1
    return residents


def _assign_short_names(residents):
    counts = {}
    for r in residents:
        counts[r.name.split()[0]] = counts.get(r.name.split()[0], 0) + 1
    for r in residents:
        fn = r.name.split()[0]
        r.short = fn if counts[fn] == 1 else f"{fn} {r.name.split()[1][0]}."


def _place_homes(sim, rng):
    """Scatter cottages in rings around the village, forming little neighbourhoods."""
    import math
    town = sim.town
    n = len(sim.residents)
    for i, r in enumerate(sim.residents):
        ang = (i / n) * 2 * math.pi + rng.uniform(-0.25, 0.25)
        rad = rng.uniform(4.5, 8.0)
        x, y = round(math.cos(ang) * rad, 1), round(math.sin(ang) * rad, 1)
        town.add(Place(r.home, "home", x, y, owner=r.rid, privacy="private",
                       capacity=6, tags=["quiet"]))
        r.location = r.home


def _assign_factions_institutions(sim, rng, wt):
    for r in sim.residents:
        # a slice of the village are "newcomers" — a real social fault line
        r.faction = "newcomer" if rng.random() < wt.newcomer_chance else "old_family"
        _, _, _, _, inst, _ = ROLES.get(r.role, ("", 0, 0, 0, "", False))
        if inst:
            r.institutions.append(inst)
            sim.institutions[inst].append(r.rid)
        if r.has("devout") and "Church" not in r.institutions:
            r.institutions.append("Church")
            sim.institutions["Church"].append(r.rid)


def _set(a, b, bond, aff, trust, resp, attr, mutual=True, lock=False, note=""):
    ra = a.rel(b.rid)
    ra.bond, ra.affinity, ra.trust, ra.respect, ra.attraction = bond, aff, trust, resp, attr
    ra.locked = lock
    if note:
        ra.log.append(note)
    if mutual:
        rb = b.rel(a.rid)
        rb.bond, rb.affinity, rb.trust, rb.respect, rb.attraction = bond, aff, trust, resp, attr
        rb.locked = lock
        if note:
            rb.log.append(note)


def _dens(wt, res, base):
    """Scale a fixed seed-count to the town's size and density dial, so a bigger
    town stays as relationally rich as a small one. At the baseline population
    with density 1.0 this returns `base` unchanged (classic behaviour)."""
    return int(round(base * wt.density * len(res) / max(1, wt.density_baseline)))


def _seed_relationships(sim, rng, wt):
    res = sim.residents

    # baseline acquaintance with a mild in-group / out-group bias by faction
    for a in res:
        for b in res:
            if a.rid < b.rid:
                bias = 8 if a.faction == b.faction else -6
                base = rng.randint(-8, 16) + bias
                _set(a, b, "acquaintance", base, base // 2, rng.randint(-5, 10), 0,
                     mutual=True)

    # family: cluster same-surname folk into kin. `family_max` sets how large a
    # clan can get — a bigger family means more heirs to a will and more kin to
    # take sides, so it feeds the inheritance & parting drama (1.4b/1.3).
    by_sur = {}
    for r in res:
        by_sur.setdefault(r.name.split()[1], []).append(r)
    for sur, members in by_sur.items():
        clan = members[:max(2, wt.family_max)]
        if len(clan) >= 2:
            for i in range(len(clan)):
                for j in range(i + 1, len(clan)):
                    a, b = clan[i], clan[j]
                    _set(a, b, "family", 55, 55, 45, 0, lock=True,
                         note=f"{a.short} and {b.short} are kin ({sur})")

    # marriages (partners share a home)
    singles = [r for r in res if 24 <= r.age <= 70
               and not any(rr.bond == "family" for rr in r.rels.values())]
    rng.shuffle(singles)
    for i in range(0, len(singles) - 1, 2):
        if rng.random() < wt.marriage_chance and i + 1 < len(singles):
            a, b = singles[i], singles[i + 1]
            _set(a, b, "partner", 70, 70, 60, 55, lock=True,
                 note=f"{a.short} and {b.short} are married")
            b.home = a.home                      # move in together
            sim.town.places[a.home].capacity = 8

    # colleagues within the same institution
    for inst, ids in sim.institutions.items():
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = _byid(res, ids[i]), _byid(res, ids[j])
                ra = a.rel(b.rid)
                if not ra.locked:
                    _set(a, b, "colleague", ra.affinity + 12, ra.trust + 10,
                         ra.respect + 12, 0, note=f"fellow {inst}")

    # mentor / apprentice: an elder and a youth sharing a craft institution
    market = [r for r in res if "Market" in r.institutions]
    market.sort(key=lambda r: r.age)
    if len(market) >= 2:
        youth, elder = market[0], market[-1]
        if elder.age - youth.age > 15:
            _set(elder, youth, "mentor", 40, 45, 55, 0, mutual=False,
                 note=f"{elder.short} took on {youth.short} as an apprentice")
            youth.rel(elder.rid).bond = "apprentice"

    # open rivalries & strong friendships between pairs not already bonded otherwise
    free = [(a, b) for a in res for b in res
            if a.rid < b.rid and not a.rel(b.rid).locked
            and a.rel(b.rid).bond == "acquaintance"]
    rng.shuffle(free)
    n_riv = _dens(wt, res, wt.n_rivalries)
    n_fri = _dens(wt, res, wt.n_friendships)
    for a, b in free[:n_riv]:
        _set(a, b, "rival", -55, -35, rng.randint(-10, 20), 0,
             note=f"{a.short} and {b.short} are rivals")
    for a, b in free[n_riv:n_riv + n_fri]:
        _set(a, b, "close_friend", 62, 58, 40, 0,
             note=f"{a.short} and {b.short} are close")


def _make_child(sim, rng, mother, father, age=0):
    """Create a child resident kin to both (social) parents and their other
    children, living in the family home. Shared by worldgen family-seeding and
    mid-game births (family.py). Returns the child."""
    sex = rng.choice("MF")
    surname = father.name.split()[1]
    pool = MALE if sex == "M" else FEMALE
    used = {r.name for r in sim.residents}
    name = f"{rng.choice(pool)} {surname}"
    for _ in range(40):
        if name not in used:
            break
        name = f"{rng.choice(pool)} {surname}"
    rid = max(r.rid for r in sim.residents) + 1
    traits = rng.sample(list(TRAITS), 2)
    child = Resident(rid, name, sex, age, traits, "child", "", 0, 0,
                     home=mother.home, base_status=10.0)
    child.faction = father.faction
    child.wealth = 0.0
    child.needs = {k: 0.8 for k in ("energy", "hunger", "social", "fun")}
    child.location = mother.home

    def kids_of(r):
        return [sim.byid(oid) for oid, rl in r.rels.items()
                if rl.bond == "family" and sim.byid(oid)
                and sim.byid(oid).role == "child"]
    for parent in (mother, father):
        _set(parent, child, "family", 60, 60, 50, 0, lock=True,
             note=f"{first(parent)}'s child")
    for sib in set(kids_of(mother) + kids_of(father)):
        if sib and sib.rid != rid:
            _set(sib, child, "family", 45, 45, 40, 0, lock=True, note="sibling")
    for o in sim.residents:
        if o is not child and o.rid not in child.rels and not o.is_player:
            base = rng.randint(-3, 8)
            _set(o, child, "acquaintance", base, base // 2, 0, 0, mutual=True)
    counts = {}
    for o in sim.residents:
        counts[o.name.split()[0]] = counts.get(o.name.split()[0], 0) + 1
    fn = name.split()[0]
    child.short = fn if counts.get(fn, 0) == 0 else f"{fn} {surname[0]}."
    sim.residents.append(child)
    return child


def _seed_families(sim, rng, wt):
    """Start the town with a few established young families — a fertile married
    couple, some already with children — so there is a next generation from the
    off, and marriages that can still bear (1.4d)."""
    ft = sim.tuning.family
    res = list(sim.residents)
    n = _dens(wt, res, wt.n_families)
    if n <= 0:
        return                          # no draws when off — baseline preserved

    def unwed(r):
        return not any(x.bond == "partner" for x in r.rels.values())
    men = [r for r in res if r.sex == "M" and 22 <= r.age <= 52 and unwed(r)]
    women = [r for r in res if r.sex == "F"
             and ft.fertile_min <= r.age <= ft.fertile_max and unwed(r)]
    rng.shuffle(men); rng.shuffle(women)
    made = 0
    for w in women:
        if made >= n or not men:
            break
        # a husband who isn't already her kin
        h = next((m for m in men if w.rel(m.rid).bond != "family"), None)
        if h is None:
            continue
        men.remove(h)
        _set(h, w, "partner", 70, 70, 60, 55, lock=True,
             note=f"{h.short} and {w.short} are married")
        w.home = h.home
        if h.home in sim.town.places:
            sim.town.places[h.home].capacity = 8
        span = max(1, w.age - ft.fertile_min)
        for _ in range(rng.choice([0, 1, 1, 2])):
            _make_child(sim, rng, w, h, age=rng.randint(1, min(15, span)))
        made += 1


def _seed_histories(sim, rng, wt):
    """Prior life-events that pre-load the ledger and colour relationships."""
    res = sim.residents

    def add(kind, a, b, text, **data):
        ev = LifeEvent(tick=-1, kind=kind, a=a.rid, b=(b.rid if b else -1),
                       text=text, data=data)
        sim.ledger.append(ev)
        a.events.append(len(sim.ledger) - 1)
        if b:
            b.events.append(len(sim.ledger) - 1)

    # newcomers: a "moved to the valley" note
    for r in res:
        if r.faction == "newcomer":
            add("arrival", r, None,
                f"{r.short} moved to the valley {rng.randint(2, 18)} years ago.")

    # a few pre-existing debts, past courtships, feuds, and bereavements
    pairs = [(a, b) for a in res for b in res if a.rid < b.rid]
    rng.shuffle(pairs)
    used = set()

    def take(n):
        out = []
        for (a, b) in pairs:
            if a.rid in used or b.rid in used:
                continue
            out.append((a, b)); used.add(a.rid); used.add(b.rid)
            if len(out) == n:
                break
        return out

    for a, b in take(_dens(wt, res, wt.n_debts)):   # debts (borrower owes lender)
        amt = rng.randint(15, 60)
        add("debt", a, b, f"{a.short} owes {b.short} a debt of £{amt}.", amount=amt)
        a.rel(b.rid).trust -= 15; b.rel(a.rid).respect -= 10

    for a, b in take(_dens(wt, res, wt.n_breakups)):  # past courtships that soured
        add("breakup", a, b,
            f"{a.short} and {b.short} once courted; it ended badly.")
        a.rel(b.rid).attraction = 20; a.rel(b.rid).affinity -= 20
        b.rel(a.rid).attraction = 10; b.rel(a.rid).affinity -= 25

    for a, b in take(_dens(wt, res, wt.n_feuds)):     # long feuds
        add("feud", a, b, f"{a.short} and {b.short} have feuded for years.")
        _set(a, b, "enemy", -70, -55, -20, 0, note="an old feud")

    for r in rng.sample(res, 2):            # bereavements (a kin who has died)
        add("death", r, None, f"{r.short} tends a grave in the churchyard.",
            past=True)


def _byid(res, rid):
    for r in res:
        if r.rid == rid:
            return r
    return None


# ---------------------------------------------------------------- campaign
def open_vacancy(sim, r):
    """r has died or been removed while holding a working role. Someone
    already in the valley — their apprentice, or else whichever idle
    townsperson knew them best — may step into the trade at once; failing
    that, a stranger will arrive in a couple of days (spawn_newcomer)."""
    if r.role not in ROLES:
        return                            # idle folk leave no trade to fill
    successor = _find_successor(sim, r)
    if successor is not None:
        was_apprentice = successor.rel(r.rid).bond == "apprentice"
        old_role = successor.role
        _promote(sim, successor, r)
        who = "apprentice" if was_apprentice else "neighbour"
        _o = f"{first(successor)}, {r.short}'s {who}, takes up the trade " \
             f"of {r.role} in their stead" \
             + (f" — the {old_role} the valley managed without." if old_role
                and old_role not in IDLE else "") + "."
        sim.record("succession", successor, r, _o)
    else:
        ct = sim.tuning.campaign
        sim.newcomer_queue.append((sim.tick + ct.newcomer_delay_days
                                    * TICKS_PER_DAY, r.role, r.workplace))


def _find_successor(sim, r):
    """A living resident fit to take over r's trade: their apprentice
    first (they already know the craft), else whichever idle townsperson
    (retired/homemaker/convalescent) held them dearest."""
    apprentice = next((o for o in sim.residents if o.alive and o.rid != r.rid
                       and o.rel(r.rid).bond == "apprentice"), None)
    if apprentice:
        return apprentice
    idle = [o for o in sim.residents
            if o.alive and o.rid != r.rid and o.role in IDLE]
    if not idle:
        return None
    idle.sort(key=lambda o: o.rel(r.rid).affinity, reverse=True)
    return idle[0]


def _promote(sim, successor, r):
    """Move successor into r's vacated role, workplace, and institution."""
    wp, ws, we, base, inst, owned = ROLES[r.role]
    for old_inst in list(successor.institutions):
        ids = sim.institutions.get(old_inst)
        if ids and successor.rid in ids:
            ids.remove(successor.rid)
    successor.institutions = []
    successor.role = r.role
    successor.workplace = wp
    successor.work_start = ws
    successor.work_end = we
    successor.base_status = round((successor.base_status + base) / 2, 1)
    if inst:
        successor.institutions.append(inst)
        sim.institutions.setdefault(inst, []).append(successor.rid)
    if wp and owned and wp in sim.town.places:
        sim.town.places[wp].owner = successor.rid


def spawn_newcomer(sim, role="", workplace=""):
    """A removal leaves a vacancy; a stranger takes it up. The campaign's
    engine: new faces keep the town alive across cases."""
    import math
    rng = sim.rng
    used = {r.name for r in sim.residents}
    sex = rng.choice("MF")
    pool = MALE if sex == "M" else FEMALE
    name = next((f"{rng.choice(pool)} {rng.choice(SURNAMES)}"
                 for _ in range(40)), None)
    while name in used:
        name = f"{rng.choice(pool)} {rng.choice(SURNAMES)}"
    rid = max(r.rid for r in sim.residents) + 1
    traits = rng.sample(list(TRAITS), rng.choice([2, 2, 3]))
    if role and role in ROLES:
        wp, ws, we, base, inst, owned = ROLES[role]
        wp = workplace or wp
    else:
        role, wp, ws, we, base, inst, owned = "homemaker", "", 0, 0, 40, "", False
    r = Resident(rid, name, sex, rng.randint(22, 58), traits, role, wp,
                 ws, we, home=f"{name}'s cottage", base_status=float(base))
    r.faction = "newcomer"
    r.wealth = round(rng.uniform(15, 45), 1)
    r.needs = {k: round(rng.uniform(0.6, 0.9), 2)
               for k in ("energy", "hunger", "social", "fun")}
    ang = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(5.0, 8.0)
    sim.town.add(Place(r.home, "home", round(math.cos(ang) * rad, 1),
                       round(math.sin(ang) * rad, 1), owner=rid,
                       privacy="private", capacity=6, tags=["quiet"]))
    sim.town.build_roads()               # the lanes reach the new cottage
    r.location = r.home
    if wp and owned and wp in sim.town.places:
        sim.town.places[wp].owner = rid
    if inst:
        r.institutions.append(inst)
        sim.institutions.setdefault(inst, []).append(rid)
    counts = {}
    for o in sim.residents:
        counts[o.name.split()[0]] = counts.get(o.name.split()[0], 0) + 1
    fn = name.split()[0]
    r.short = fn if counts.get(fn, 0) == 0 else f"{fn} {name.split()[1][0]}."
    sim.residents.append(r)
    for o in sim.residents:
        if o is not r:
            base_aff = rng.randint(-5, 10)
            _set(o, r, "acquaintance", base_aff, base_aff // 2,
                 rng.randint(-5, 8), 0, mutual=True)
    sim.record("arrival", r, None,
               f"{first(r)} has come to the valley"
               + (f" to take up the {role}'s work" if role != "homemaker"
                  else "") + ". New face, new talk.")
    sim.chron("event", f"{first(r)} has arrived in the valley — "
                       f"{'the new ' + role if role != 'homemaker' else 'a stranger'}"
                       f", lodging where the last life left off.")
    return r
