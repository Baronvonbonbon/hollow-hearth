"""
hearts.py — affairs, jealousy & partings (phase 1.3)
====================================================
Romance used to be a one-way ratchet: court, marry, `locked` until death. This
adds the falling-OUT of love as a bounded, dialable thread of arcs on the sim:

    sim.affairs = [{"a": rid, "b": rid, "since": tick,
                    "discovered": bool, "resolved": bool, "found": day}, ...]

An affair forms between a strongly-drawn pair where at least one is spoken-for
(the *strayer*); it runs as the existing covert `tryst` goal (night meetings +
the odd leaked rumor). Then `daily()` carries it through DISCOVERY (a wronged
spouse finds out → jealousy grievance, which the drives/threat ladder already
knows how to escalate), and one of three RESOLUTIONS — **elopement** (the strayer
leaves their marriage for the lover), **bust-up** (the affair collapses), or
**fizzle** (it cools unseen). Estranged pairs may, rarely, RECONCILE.

Kept "occasional" by a town-wide cap (`hearts.max_affairs`) and low daily
chances. All rolls draw from a dedicated `stream("hearts")`, so the choice of who
strays never reshuffles the rest of the town's day. The player is never *made*
to stray here — player affairs begin from the REPL (`court` a married soul);
this module only runs the NPC drama and the fallout that reaches the player.
"""
from .core import Goal, Step, first, clamp, day_of


def _partner_of(sim, r):
    for oid, rel in r.rels.items():
        if rel.bond == "partner":
            o = sim.byid(oid)
            if o and o.alive:
                return o
    return None


def _in_affair(sim, x, y):
    s = {x.rid, y.rid}
    return any(not af["resolved"] and {af["a"], af["b"]} == s
               for af in sim.affairs)


def _live(sim):
    return [af for af in sim.affairs if not af["resolved"]]


def _affair_cap(sim):
    """The town-wide cap on live affairs, scaled to population so a bigger town
    stays proportionally as scandalous (1.4e). At the baseline size this is just
    hearts.max_affairs."""
    ht = sim.tuning.hearts
    n = sum(1 for r in sim.residents if r.alive and not r.is_player
            and not sim._is_child(r))          # children don't have affairs
    base = sim.tuning.world.density_baseline
    return max(ht.max_affairs, int(round(ht.max_affairs * n / max(1, base))))


def _notice(sim, text):
    player = next((r for r in sim.residents if r.is_player), None)
    if player is not None and player.alive and not sim.player_jailed \
            and len(sim.player_notices) < 12:
        sim.player_notices.append(text)


def start_affair(sim, a, b):
    """Kindle an affair between a and b (≥1 spoken-for): the record, the covert
    tryst goals that drive the night meetings, and a hidden note in the ledger.
    Returns the affair dict. Used by daily() and by the player's REPL courtship
    of a married soul."""
    site = sim.stream("hearts").choice(["the millpond", "the old bridge"])
    af = {"a": a.rid, "b": b.rid, "since": sim.tick,
          "discovered": False, "resolved": False, "found": -1}
    sim.affairs.append(af)
    for x, y in ((a, b), (b, a)):
        if not any(g.kind == "tryst" and g.target == y.rid and g.state == "active"
                   for g in x.goals):
            x.goals.append(Goal(
                "tryst", x.rid, y.rid, covert=True,
                urgency=sim.tuning.goals.start_urgency,
                steps=[Step("tryst", target=y.rid, place=site,
                            covert=True, need_dark=True)],
                data={"site": site}))
    from .core import LifeEvent
    sim.ledger.append(LifeEvent(sim.tick, "romance", a.rid, b.rid,
                                f"{first(a)} and {first(b)} nurse a secret "
                                f"affection.", {"secret": True}))
    return af


def _members(sim, af):
    return sim.byid(af["a"]), sim.byid(af["b"])


def _discover(sim, af):
    """A wronged spouse finds out. Fires jealousy for each straying member and
    marks the affair known. Returns True if anyone was actually betrayed."""
    a, b = _members(sim, af)
    if not a or not b or not a.alive or not b.alive:
        return False
    fired = False
    for m, lover in ((a, b), (b, a)):
        spouse = _partner_of(sim, m)
        if spouse is None or spouse is lover:
            continue
        sim._jealousy(spouse, m, lover)
        fired = True
        sim.chron("betrayal",
                  f"{first(spouse)} has learned of {first(m)} and "
                  f"{first(lover)} — and the whole valley soon will.")
        if spouse.is_player:
            _notice(sim, f"You find out: {first(m)}, your own, has been meeting "
                         f"{first(lover)} in secret. (confront / forgive / leave)")
        elif m.is_player or lover.is_player:
            _notice(sim, f"Word is out about you and "
                         f"{first(lover if m.is_player else m)}. "
                         f"{first(spouse)} knows.")
    af["discovered"] = True
    af["found"] = day_of(sim.tick)
    return fired


def _elope(sim, af):
    """The strayer(s) leave their marriage for the lover, and the two wed."""
    a, b = _members(sim, af)
    for m in (a, b):
        sp = _partner_of(sim, m)
        if sp is not None:
            sim.dissolve_partnership(m, sp, reason="left for another")
    af["resolved"] = True
    # a player's own marriage always runs through the REPL (propose): here we
    # only free the way and tell them the lover has chosen them.
    if a.is_player or b.is_player:
        lover = b if a.is_player else a
        _notice(sim, f"{first(lover)} has left everything for you. The way is "
                     f"clear now, if your heart is set. (propose {first(lover).lower()})")
        return
    # two NPCs — seal the scandalous new match (both must now be unpartnered)
    if not sim._partnered(a) and not sim._partnered(b):
        sim._wed(a, b)
        sim.record("marriage", a, b,
                   f"{first(a)} and {first(b)}, who caused such a scandal, are "
                   f"to be married after all!")


def _bustup(sim, af):
    """The affair collapses in acrimony. The lovers fall out; a still-married
    strayer may creep back toward their spouse."""
    a, b = _members(sim, af)
    from .core import clampi
    from . import drives
    if a and b:
        ht = sim.tuning.hearts
        for x, y in ((a, b), (b, a)):
            r = x.rel(y.rid)
            keep = r.attraction                 # how hard it will be to let go
            r.attraction = 0.0
            r.affinity = clampi(r.affinity - 25)
            if r.bond not in ("partner", "family"):
                r.bond = "rival"
            # a strong flame, snuffed, can curdle into fixation — "if I can't
            # have you" — the classic spurned-lover threat (feeds the ladder)
            if keep >= sim.tuning.hearts.elope_attraction_min:
                ds = drives._ds(sim, x.rid, y.rid)
                ds["obsession"] = clamp(ds["obsession"] + ht.bustup_obsession)
        sim.chron("feud", f"Whatever there was between {first(a)} and "
                          f"{first(b)} has curdled — they cannot bear the "
                          f"sight of one another now.")
        for m in (a, b):
            sp = _partner_of(sim, m)
            if sp is not None:
                sim._adj(m, sp, aff=6, trust=3)   # a chastened creep-back
    af["resolved"] = True


def _try_reconcile(sim, rng):
    """An estranged pair may, rarely, mend and re-partner (full soap)."""
    ht = sim.tuning.hearts
    seen = set()
    for a in sim.residents:
        if not a.alive or a.is_player:
            continue
        for oid, rel in list(a.rels.items()):
            if rel.bond != "estranged" or oid in seen:
                continue
            b = sim.byid(oid)
            if not b or not b.alive or b.is_player:
                continue
            seen.add(a.rid)
            if sim._partnered(a) or sim._partnered(b):
                continue
            if rel.affinity > -10 and rng.random() < ht.reconcile_chance:
                sim._wed(a, b)
                sim.record("reconcile", a, b,
                           f"{first(a)} and {first(b)} have come back to one "
                           f"another — older, and the wiser for it.")
                return


def _form(sim, rng):
    """Kindle a new affair between the most-drawn eligible pair (≥1 spoken-for,
    neither the player — player affairs start from the REPL)."""
    ht = sim.tuning.hearts
    best = None
    for a in sim.residents:
        if not a.alive or a.is_player:
            continue
        for oid, ra in a.rels.items():
            if a.rid >= oid or ra.bond in ("family", "partner"):
                continue
            b = sim.byid(oid)
            if not b or not b.alive or b.is_player:
                continue
            rb = b.rel(a.rid)
            spoken = sim._partnered(a) or sim._partnered(b)
            if not spoken or _in_affair(sim, a, b):
                continue
            # not with one's own spouse; both at least drawn
            if _partner_of(sim, a) is b or _partner_of(sim, b) is a:
                continue
            pull = min(ra.attraction, rb.attraction)
            if pull >= ht.form_attraction_min and (best is None or pull > best[0]):
                best = (pull, a, b)
    if best:
        _, a, b = best
        start_affair(sim, a, b)


def daily(sim):
    ht = sim.tuning.hearts
    rng = sim.stream("hearts")
    # prune the dead & the settled
    for af in sim.affairs:
        a, b = _members(sim, af)
        if not a or not b or not a.alive or not b.alive:
            af["resolved"] = True

    for af in _live(sim):
        a, b = _members(sim, af)
        if not af["discovered"]:
            # an unseen affair either comes to light or, in time, cools away
            if rng.random() < ht.discover_chance:
                _discover(sim, af)
            elif day_of(sim.tick) - day_of(af["since"]) >= ht.fizzle_days:
                af["resolved"] = True         # it quietly burned out
                for x, y in ((a, b), (b, a)):
                    x.rel(y.rid).attraction = clamp(
                        x.rel(y.rid).attraction - 10, 0, 100)
        else:
            # known to the town — it must break one way or the other
            pull = min(a.rel(b.rid).attraction, b.rel(a.rid).attraction)
            if pull >= ht.elope_attraction_min and rng.random() < ht.elope_chance:
                _elope(sim, af)
            elif rng.random() < ht.bustup_chance:
                _bustup(sim, af)

    # a new spark, if the town isn't already busy enough
    if len(_live(sim)) < _affair_cap(sim) and rng.random() < ht.form_chance:
        _form(sim, rng)

    _try_reconcile(sim, rng)
