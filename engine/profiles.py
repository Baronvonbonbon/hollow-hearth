#!/usr/bin/env python3
"""
Hollow Hearth — case profiles (Phase 1.2)
=========================================
A **CaseProfile** is a declarative description of a mystery's *shape* — the
claims it turns on, how deep each one is to reach, what corroboration it
demands, whether its false trail must be actively disproven, and what clinches
the culprit's identity. The mystery layer reads a profile to GENERATE its clue
graph, so every case can be a different *puzzle* over the same emergent causal
facts (motive from the ledger, means from the store, opportunity at the site).

Phase 1.2a ships the declarative seam and ONE profile — `TEXTBOOK`, which
reproduces the pre-1.2 clue graph byte-for-byte. The `depth`, `corroborate`,
and `false_trail` fields are already declared (so 1.2b is pure addition) but
are not yet honored by the generator; `TEXTBOOK.build` simply calls the
mystery's original clue-minting logic. 1.2b onward grows `REGISTRY` and teaches
the generator (and `claim_support`/`solve`/`board`) to read the inert fields.

See PHASE-1.2.md for the full design and the profile menu.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CaseProfile:
    """The shape of one case. Fields marked [1.2b] are declared now for a
    stable seam but are not yet consumed by the generator or the readers."""
    name: str
    claims: tuple                       # the claims this case turns on
    convergence: frozenset              # cids whose discovery clinches identity
    build: object                       # callable(mystery) -> None; mints clues
    depth: dict = field(default_factory=dict)        # [1.2b] claim -> hops (1|2)
    corroborate: tuple = ()             # [1.2b] claims needing >=2 clues
    false_trail: str = "passive"        # [1.2b] passive | active


# --------------------------------------------------------------- the menu
# Each builder is a thin wrapper over a Mystery method (the clue-minting is
# deeply coupled to the Mystery's cast/role-holders, so it lives there; the
# profile here declares the SHAPE the readers consume).
TEXTBOOK = CaseProfile(
    name="textbook",
    claims=("motive", "means", "opportunity"),
    convergence=frozenset({"motive", "means", "proximity"}),
    build=lambda m: m._build_textbook_clues(),
    depth={"motive": 2, "means": 1, "opportunity": 2},
    corroborate=(),
    false_trail="passive",
)

# P2 — the obvious motive & means; opportunity is the wall (2-hop, gated).
HIDDEN_OPPORTUNITY = CaseProfile(
    name="hidden_opportunity",
    claims=("motive", "means", "opportunity"),
    convergence=frozenset({"motive", "means", "proximity"}),
    build=lambda m: m._build_hidden_opportunity_clues(),
    depth={"motive": 1, "means": 1, "opportunity": 3},
    corroborate=(),
    false_trail="passive",
)

# P3 — an innocent is framed; the board points at them until you disprove it.
FRAME = CaseProfile(
    name="frame",
    claims=("motive", "means", "opportunity"),
    convergence=frozenset({"motive", "means", "proximity"}),
    build=lambda m: m._build_frame_clues(),
    depth={"motive": 2, "means": 1, "opportunity": 2},
    corroborate=(),
    false_trail="active",
)

# P4 — one shaky witness; opportunity must be corroborated by a second tell.
UNRELIABLE_WITNESS = CaseProfile(
    name="unreliable_witness",
    claims=("motive", "means", "opportunity"),
    convergence=frozenset({"motive", "means", "proximity", "anomaly"}),
    build=lambda m: m._build_unreliable_clues(),
    depth={"motive": 2, "means": 1, "opportunity": 2},
    corroborate=("opportunity",),
    false_trail="passive",
)

REGISTRY = {p.name: p for p in
            (TEXTBOOK, HIDDEN_OPPORTUNITY, FRAME, UNRELIABLE_WITNESS)}

# the harm-template menu (departure keeps its bespoke trail → textbook only)
_HARM_MENU = ("textbook", "hidden_opportunity", "frame", "unreliable_witness")


def choose(sim, template):
    """Pick the profile for a case, from a DEDICATED rng stream so the choice
    never shifts the town simulation. --classic-clues (or a forced profile)
    overrides; the false mystery (departure) always keeps textbook."""
    tt = sim.tuning.templates
    if getattr(tt, "force_profile", "") in REGISTRY:
        return REGISTRY[tt.force_profile]
    if getattr(tt, "classic_clues", False) or template == "departure":
        return TEXTBOOK
    weights = {"textbook": tt.w_textbook, "hidden_opportunity": tt.w_hidden,
               "frame": tt.w_frame, "unreliable_witness": tt.w_unreliable}
    names = list(_HARM_MENU)
    w = [max(0.0, weights[n]) for n in names]
    if sum(w) <= 0:
        return TEXTBOOK
    return REGISTRY[sim.stream("casegen").choices(names, weights=w)[0]]


def by_name(name):
    return REGISTRY.get(name, TEXTBOOK)
