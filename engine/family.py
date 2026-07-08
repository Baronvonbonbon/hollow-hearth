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
