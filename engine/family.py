"""
family.py — births, paternity & the next generation (phase 1.4d/E)
==================================================================
Marriages (and, quietly, affairs) bear children. A child is a real resident —
young, kin to both parents and to their siblings, sharing the family home and
surname — so it swells the clan a will is fought over (1.4b) and gives the
parting drama (1.3) little ones to take sides. A child conceived while the
mother was straying may be the LOVER'S, not the husband's: a paternity secret
that hangs over the marriage and can be leveraged like any other (blackmail via
secret_lineages), or detonate when the affair comes to light.

Children are OUT of adult life: they don't court, scheme, hold a trade, or get
cast in a mystery (guarded by sim._is_child). There is no aging yet — a v1 that
gives the town a next generation without a full lifespan model.

Kept "occasional" by a per-couple cap and a town-wide child:adult ratio cap,
all on a dedicated stream("family"). Byte-identical when no marriage is fertile.
"""
from .core import first, clamp
from .world import _make_child
from . import rumor


def notify_illness(sim, r):
    """Let a player who knows them hear that r has taken ill, and WHERE — the
    ill keep to bed, out of the lanes, so a kindness like tending would never be
    stumbled on otherwise (1.5 playtest finding). Player-only; no engine change."""
    player = next((x for x in sim.residents if x.is_player), None)
    if player is None or not player.alive or sim.player_jailed:
        return
    if player.rel(r.rid).affinity > 5 and len(sim.player_notices) < 12:
        sim.player_notices.append(
            f"Word reaches you that {first(r)} has taken ill and keeps to bed "
            f"at {r.home}. You could look in on them. (tend {first(r).lower()})")


def age_tick(sim):
    """A year turns (once a season): everyone grows a year older. Children come
    of age into adult life; the old may sicken (a telegraphed decline the doctor
    can still turn) or, being already ill, mend or worsen. Deaths themselves fall
    at the daily frail-death check, which aging steadily feeds. Draws from a
    dedicated stream so the town's day-to-day stays put."""
    ft = sim.tuning.family
    rng = sim.stream("aging")
    # an active case shields its principals — they don't sicken of age mid-story
    # (so an old-age death can't orphan the evidence chain)
    cast = {c.rid for c in sim.mystery.cast.values() if c is not None} \
        if sim.mystery and not sim.mystery.resolved else set()
    for r in list(sim.residents):
        if not r.alive:
            continue
        r.age += 1
        if r.role == "child" and r.age >= ft.adult_age:
            r.role = "homemaker"                    # steps into adult life
            r.base_status = max(r.base_status, 30.0)
            from . import legacy                     # a raised child is shaped by
            if r.rid in getattr(sim, "upbringing", {}):  # their upbringing (1.11);
                legacy.on_come_of_age(sim, r)        # no-op for NPC children →
            else:                                    # byte-identical headless
                sim.chron("event", f"{first(r)} has come of age — a child of the "
                                   f"valley no longer.")
            continue
        if r.ill:
            # a younger ill soul may throw it off; the doctor's treat also mends
            if r.age < sim.tuning.director.frail_age \
                    and rng.random() < ft.recover_chance:
                r.ill = False
            continue
        if r.age >= ft.sicken_age \
                and rng.random() < ft.sicken_per_year * (r.age - ft.sicken_age + 1) \
                and r.rid not in cast:
            r.ill = True
            if r.is_player:
                sim.player_notices.append(
                    f"You feel your {r.age} years — a sickness settles in your "
                    f"chest that won't lift. See the doctor, or this may be your "
                    f"last season.")
            else:
                sim.chron("event",
                          f"{r.short}, {r.age} now, has taken ill and keeps to bed.")
                notify_illness(sim, r)

    # immigration keeps the valley from dwindling as its elders pass — new folk
    # come to a town with empty cottages, so births needn't carry it alone.
    target = sim.tuning.world.n_working + sim.tuning.world.n_idle
    adults = sum(1 for r in sim.residents if r.alive and not r.is_player
                 and not sim._is_child(r))
    if adults < target and rng.random() < ft.immigration_chance:
        from .world import spawn_newcomer
        spawn_newcomer(sim)


def _fertile_couples(sim):
    """Married pairs with a childbearing-age mother, each counted once."""
    ft = sim.tuning.family
    seen, out = set(), []
    for a in sim.residents:
        if not a.alive or a.is_player or a.rid in seen:
            continue
        for oid, rel in a.rels.items():
            if rel.bond != "partner":
                continue
            b = sim.byid(oid)
            if not b or not b.alive or b.is_player or b.rid in seen:
                continue
            mother = a if a.sex == "F" else (b if b.sex == "F" else None)
            if mother is None or not (ft.fertile_min <= mother.age <= ft.fertile_max):
                continue
            seen.add(a.rid); seen.add(b.rid)
            out.append((mother, b if mother is a else a))
            break
    return out


def _kin_children(sim, r):
    return [sim.byid(oid) for oid, rel in r.rels.items()
            if rel.bond == "family" and sim.byid(oid)
            and sim._is_child(sim.byid(oid))]


def daily(sim):
    ft = sim.tuning.family
    rng = sim.stream("family")
    alive = [r for r in sim.residents if r.alive and not r.is_player]
    kids = sum(1 for r in alive if sim._is_child(r))
    adults = sum(1 for r in alive if not sim._is_child(r))
    if adults == 0 or kids >= adults * ft.child_ratio_cap:
        return
    for mother, father in _fertile_couples(sim):
        if len(_kin_children(sim, mother)) >= ft.household_cap:
            continue
        if rng.random() < ft.birth_chance:
            bear_child(sim, mother, father, rng)
            return                          # at most one birth a day


def bear_child(sim, mother, father, rng):
    """A child is born to the marriage. If the mother was straying, the babe may
    be the lover's — a paternity secret. The child is kin to both (social)
    parents and their other children, and lives in the family home."""
    ft = sim.tuning.family
    # paternity: an active affair of the mother's may be the true begetting
    true_father = father
    for af in getattr(sim, "affairs", []):
        if af["resolved"]:
            continue
        ids = {af["a"], af["b"]}
        if mother.rid in ids:
            lover = sim.byid(next(iter(ids - {mother.rid})))
            if lover and lover.alive and lover is not father \
                    and rng.random() < ft.paternity_affair_chance:
                true_father = lover
            break

    child = _make_child(sim, rng, mother, father, age=0)   # the social father names it

    sim.record("birth", mother, child,
               f"{first(mother)} and {first(father)} have a new child, "
               f"{first(child)}. The valley wets the baby's head.")

    if true_father is not father:
        # a paternity secret: registered as leverage, and a shame the mother
        # carries. It surfaces as scandal if her affair is ever found out.
        f = rumor.inject(
            sim, mother.name, "has a secret:", "a private shame", mother.home,
            "of late", [mother], juiciness=ft.paternity_secret_juiciness,
            subject_rid=mother.rid, object_rid=true_father.rid, truth=True,
            note=f"{first(child)} may be {first(true_father)}'s, not "
                 f"{first(father)}'s — a thing {first(mother)} will not say.")
        sim.secret_lineages.setdefault(f.lineage, mother.rid)
        mother.has_shame = True
        from . import moods
        moods.remember(sim, mother, "fear", 0.5,
                       f"the truth about {first(child)}")
    return child
