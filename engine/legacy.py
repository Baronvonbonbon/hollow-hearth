"""
legacy.py — generational legacy: children, parenting & the heir (phase 1.11)
===========================================================================
The Dynast arc (The Sims' generations, a family line that outlives you). Phase
1.4d gave the town births, paternity, and aging; this hands the PLAYER the other
half — a family to raise and a line to pass on:

  • the player's household can WELCOME A CHILD (1.4d's births skip the player's
    own marriage; here it's a thing you choose);
  • PARENTING shapes them — teach them a virtue, play with them — building an
    UPBRINGING that forms their character and gives them a head-start in life;
  • a FAMILY LINE accrues renown across the generations (your standing, titles,
    and civic works bake into a name the town remembers);
  • and when you die full of years, you may CONTINUE THROUGH YOUR HEIR — a grown
    child becomes the player, inherits the homestead and the family name's
    standing, and the campaign rolls on.

PLAYER-ONLY: every verb and effect flows from the player. Upbringing is keyed by
sim.upbringing (only ever written by the player's parenting), and the come-of-age
shaping no-ops for any child without an entry — so NPC children age exactly as
before and the headless NPC stream is byte-identical. State on the sim,
snapshotted:
  sim.upbringing    = {child_rid: {"bond","lessons":{subj:n},"play","gifts",...}}
  sim.family_legacy = {"name","carried","deeds","generations","titles"}
  sim._last_child_day
"""
from .core import first, clamp, clampi, day_of


# what a lesson forms — a virtue trait, and a skill it gives a head-start in
SUBJECTS = {
    "letters":  ("curious",  None,       "their letters and numbers"),
    "kindness": ("warm",     "social",   "to be kind to folk"),
    "work":     ("diligent", "farming",  "the worth of a day's work"),
    "craft":    ("diligent", "crafting", "to make things by hand"),
    "cooking":  ("diligent", "cooking",  "to keep a good table"),
    "honesty":  ("honest",   None,       "to tell the truth"),
    "faith":    ("devout",   None,       "their prayers"),
}


def upbringing(sim):
    d = getattr(sim, "upbringing", None)
    if d is None:
        d = sim.upbringing = {}
    return d


def _up(sim, child):
    return upbringing(sim).setdefault(
        child.rid, {"bond": 0, "lessons": {}, "play": 0, "care": 0,
                    "gifts": [], "grown": False})


# ---- who is family -------------------------------------------------------
def spouse(sim, player):
    for oid, rel in player.rels.items():
        if rel.bond == "partner":
            o = sim.byid(oid)
            if o and o.alive:
                return o
    return None


def player_children(sim, player):
    """Children in the player's household — kin to you (born or taken in, both get
    a family bond), or the spouse's that you're helping to raise."""
    sp = spouse(sim, player)
    out = []
    for o in sim.residents:
        if not o.alive or o.is_player or not sim._is_child(o):
            continue
        kin = o.rel(player.rid).bond == "family"
        step = sp is not None and o.rel(sp.rid).bond == "family"
        if kin or step:
            out.append(o)
    return out


def heirs(sim, player):
    """Grown children who could carry the line on — kin to you, or raised by you."""
    out = []
    for o in sim.residents:
        if not o.alive or o.is_player or sim._is_child(o):
            continue
        if o.rel(player.rid).bond == "family" or o.rid in upbringing(sim):
            out.append(o)
    return out


# ---- welcoming a child ---------------------------------------------------
def _birth_mother(sim, player, sp):
    """A childbearing-age woman in the marriage, if there is one (else the
    household adopts instead — open to every player)."""
    ft = sim.tuning.family
    for r in (player, sp):
        if r.sex == "F" and ft.fertile_min <= r.age <= ft.fertile_max:
            return r
    return None


def can_bear(sim, player):
    """Married, and not too soon after the last child. A couple who cannot bear
    (by sex or age) may ADOPT instead — the household is never closed to a child."""
    ft = sim.tuning.family
    sp = spouse(sim, player)
    if sp is None:
        return False, "you'd want a spouse to raise a child with, first."
    lt = sim.tuning.legacy
    since = day_of(sim.tick) - getattr(sim, "_last_child_day", -999)
    if since < lt.child_spacing_days:
        return False, "there's a little one to see to already — give it time."
    if len([c for c in player_children(sim, player)
            if c.rel(player.rid).bond == "family"]) >= ft.household_cap:
        return False, "yours is a full house already."
    return True, ""


def bear_child(sim, player):
    """The player's household welcomes a child — born to the marriage if it can,
    else taken in (an older child in need). Returns (child, message)."""
    from .world import _make_child
    lt = sim.tuning.legacy
    sp = spouse(sim, player)
    rng = sim.stream("legacy")
    mother = _birth_mother(sim, player, sp)
    if mother is not None:                    # a birth
        father = sp if mother is player else player
        child = _make_child(sim, rng, mother, father, age=0)
        verb, tail = "have a child", "The valley wets the baby's head."
    else:                                     # an adoption — an older child in need
        age = rng.randint(lt.adopt_age_min, lt.adopt_age_max)
        # name the child for the household (a social parent gives the surname)
        child = _make_child(sim, rng, player, sp, age=age)
        verb = "take in a child"
        tail = f"{first(child)}, {age}, had no one; now they have a home."
    sim._last_child_day = day_of(sim.tick)
    _up(sim, child)                           # opens their upbringing record
    sim.record("birth", player, child,
               f"{first(player)} and {first(sp)} {verb}, {first(child)}. {tail}")
    accrue(sim, player, lt.renown_per_child, f"took in {first(child)}"
           if mother is None else f"welcomed {first(child)}")
    kind = "begun a family" if mother is not None else "opened your home"
    return child, (f"{first(child)} is yours to raise now — you and {first(sp)} "
                   f"have {kind}. Raise them well (teach / play).")


# ---- parenting -----------------------------------------------------------
def teach(sim, player, child, subject):
    """Teach a child a virtue. Builds their upbringing and your bond. Returns msg."""
    lt = sim.tuning.legacy
    u = _up(sim, child)
    u["lessons"][subject] = u["lessons"].get(subject, 0) + 1
    u["bond"] = min(lt.bond_cap, u["bond"] + lt.teach_bond)
    _bond_rel(sim, player, child, lt.teach_affinity)
    from . import moods
    moods.remember(sim, child, "cheer", 0.3, f"a lesson with {first(player)}")
    trait, skill, blurb = SUBJECTS[subject]
    return (f"you sit with {first(child)} and teach them {blurb}. They are the "
            f"closer to you for it.")


def play(sim, player, child):
    """Play with a child — a happy childhood, and a bond that will last."""
    lt = sim.tuning.legacy
    u = _up(sim, child)
    u["play"] += 1
    u["bond"] = min(lt.bond_cap, u["bond"] + lt.play_bond)
    _bond_rel(sim, player, child, lt.play_affinity)
    from . import moods
    moods.remember(sim, child, "cheer", 0.5, f"playing with {first(player)}")
    player.needs["fun"] = clamp(player.needs["fun"] + 0.15)
    return (f"an afternoon with {first(child)} — a game by the hearth, a walk to "
            f"the mill. They will remember it, and you.")


def _bond_rel(sim, player, child, aff):
    r = child.rel(player.rid)
    r.affinity = clampi(r.affinity + aff)
    r.trust = clampi(r.trust + aff)


# ---- coming of age (called from family.age_tick; player-only via upbringing)
def on_come_of_age(sim, child):
    """A raised child steps into adult life shaped by their upbringing — a formed
    virtue, and standing from a good start. No-op unless the player raised them,
    so NPC children are untouched (byte-identical headless)."""
    u = upbringing(sim).get(child.rid)
    if u is None:
        return
    u["grown"] = True
    lt = sim.tuning.legacy
    # the strongest lesson forms a virtue
    formed = None
    if u["lessons"]:
        subj = max(u["lessons"], key=lambda k: u["lessons"][k])
        trait = SUBJECTS[subj][0]
        if trait not in child.traits:
            child.traits = list(child.traits) + [trait]
            formed = trait
        u["gifts"] = [SUBJECTS[s][1] for s in u["lessons"] if SUBJECTS[s][1]]
    quality = u["bond"] + sum(u["lessons"].values()) + u["play"]
    child.base_status = clampi(child.base_status
                               + min(lt.upbringing_status_cap,
                                     quality * lt.status_per_upbringing), 0, 100)
    note = "a happy, well-raised child" if quality >= lt.well_raised_min \
        else "a child of the valley"
    extra = f", grown {formed}" if formed else ""
    sim.chron("event", f"{first(child)} has come of age — {note}{extra}. Their "
                       f"upbringing shows.")


# ---- the family line -----------------------------------------------------
def legacy_of(sim, player=None):
    lg = getattr(sim, "family_legacy", None)
    if lg is None:
        name = (player.name.split()[-1] if player else "the line")
        lg = sim.family_legacy = {"name": name, "carried": 0.0,
                                  "deeds": [], "generations": 0, "titles": []}
    return lg


def accrue(sim, player, amount, deed):
    lg = legacy_of(sim, player)
    lg["carried"] += amount
    if deed and deed not in lg["deeds"]:
        lg["deeds"].append(deed)


def note_title(sim, player, title):
    """A title earned by any generation is the family's forever."""
    lg = legacy_of(sim, player)
    if title not in lg["titles"]:
        lg["titles"].append(title)
    accrue(sim, player, sim.tuning.legacy.renown_per_title, None)


def renown(sim, player):
    """The family's standing: what's carried from past generations, plus this
    life's own standing and honours."""
    lg = legacy_of(sim, player)
    own = 0.0
    if player and player.alive:
        own = 0.3 * player.standing() + sim.tuning.legacy.renown_per_title \
            * len(sim.player_titles)
    own += sim.tuning.legacy.renown_per_civic * len(getattr(sim, "civic_done", []))
    return lg["carried"] + own


# ---- the heir hand-off ---------------------------------------------------
def hand_off(sim, old, heir):
    """Continue the campaign through a grown child. The heir becomes the player,
    inherits the homestead and the family name's standing; personal progress
    (skills, catalogue, aspirations) begins anew for the new generation."""
    lt = sim.tuning.legacy
    lg = legacy_of(sim, old)
    # bank this life's renown into the line, and count the generation
    lg["carried"] = renown(sim, old) * lt.carry_fraction
    lg["generations"] += 1
    for t in list(sim.player_titles):
        if t not in lg["titles"]:
            lg["titles"].append(t)

    # the ancestor passes on (the old-age path set player_slain but never buried
    # them); their estate falls to the heir who carries the line
    old.is_player = False
    if old.alive:
        old.alive = False
        old.location = "— gone —"
        heir.wealth += old.wealth
        old.wealth = 0.0
        sim.record("death", old, None,
                   f"{first(old)} is laid to rest in the churchyard, full of years.")
    heir.is_player = True
    heir.alive = True
    heir.homeless = False
    # inherit the homestead: the heir takes the family seat and its contents
    if old.home in sim.town.places:
        heir.home = old.home
        sim.player_dwelling = "owned"
    else:
        sim.player_dwelling = "spouse" if spouse(sim, heir) else "tavern"
    heir.location = heir.home
    # the family name opens doors — a standing bump from the line's renown
    heir.reputation = clampi(heir.reputation
                             + min(lt.heir_status_cap, lg["carried"]
                                   * lt.status_per_renown), -50, 50)
    # a well-raised heir carries their upbringing's gifts into their own hands
    u = upbringing(sim).get(heir.rid, {})
    seed = sim.tuning.skills.xp_per_level * lt.heir_skill_levels
    sim.player_skills = {s: seed for s in u.get("gifts", [])}
    # a new life's personal slate (the homestead's goods stay; the person is new)
    sim.upbringing = {}                       # a fresh slate for the new parent
    sim.player_collection = {"forage": set(), "fish": set(), "relic": set()}
    sim.aspire_progress, sim.aspire_done = {}, []
    sim.aspire_focus, sim.aspire_offered = None, []
    sim.player_titles = []
    sim.player_notices = []
    sim.player_jailed = None
    sim.player_slain = None
    sim._last_child_day = -999
    sim.player_job_day = day_of(sim.tick)
    for s in ("player_worked", "player_labored", "player_farmed"):
        setattr(sim, s, set())
    sim.player_fired_days = {}

    sim.chron("event", f"The line goes on: {first(heir)} takes up the family "
                       f"seat. {lg['name']}, {_ordinal(lg['generations'] + 1)} "
                       f"generation.")
    sim.town.remember(heir.home, sim.tick,
                      f"{first(heir)} inherited the family home")
    sim.player_notices.append(
        f"You are {heir.name} now — {first(old)}'s child, come into the family "
        f"home and name. The valley remembers your people. Live your own life.")
    return heir


def _ordinal(n):
    return {1: "first", 2: "second", 3: "third", 4: "fourth",
            5: "fifth"}.get(n, f"{n}th")


# ---- readouts ------------------------------------------------------------
def household_lines(sim, player):
    sp = spouse(sim, player)
    lines = ["YOUR HOUSEHOLD"]
    lines.append(f"  spouse: {first(sp)}" if sp else "  no spouse yet "
                 "(court / propose)")
    kids = player_children(sim, player)
    if not kids:
        ok, why = can_bear(sim, player)
        lines.append("  no children yet" + (" — you might welcome one (child)"
                                             if ok else f" — {why}"))
    else:
        lines.append("  children:")
        for c in sorted(kids, key=lambda x: -x.age):
            u = upbringing(sim).get(c.rid)
            age = f"{c.age}" if sim._is_child(c) else f"{c.age}, grown"
            bond = ""
            if u:
                lessons = ", ".join(u["lessons"]) if u["lessons"] else "—"
                bond = f"  [bond {u['bond']}, taught: {lessons}, played {u['play']}]"
            lines.append(f"    {first(c)} ({age}){bond}")
    ok, why = can_bear(sim, player)
    if kids and ok:
        lines.append("  (you might welcome another — child)")
    return lines


def legacy_lines(sim, player):
    lg = legacy_of(sim, player)
    lines = [f"THE {lg['name'].upper()} LINE  "
             f"(generation {lg['generations'] + 1})",
             f"  renown: {renown(sim, player):.0f}"]
    if lg["titles"]:
        lines.append("  titles of the line: " + ", ".join(lg["titles"]))
    if lg["deeds"]:
        lines.append("  deeds remembered: " + "; ".join(lg["deeds"][-6:]))
    if lg["generations"] >= 1:
        lines.append(f"  the name has carried {lg['generations']} "
                     f"generation(s) now.")
    return lines
