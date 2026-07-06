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
def _build_textbook(m):
    """Reproduce the pre-1.2 clue graph exactly (mystery._build_textbook_clues
    is the verbatim original body of build_clues)."""
    m._build_textbook_clues()


# P1 — the pre-1.2 graph: motive + means + opportunity -> identity, a passive
# red herring, single-source clues. The plurality profile and the one
# --classic-clues pins. (For the FALSE mystery the same builder produces the
# departure trail; template and profile are orthogonal — see PHASE-1.2.md.)
TEXTBOOK = CaseProfile(
    name="textbook",
    claims=("motive", "means", "opportunity"),
    convergence=frozenset({"motive", "means", "proximity"}),
    build=_build_textbook,
    depth={"motive": 2, "means": 1, "opportunity": 2},
    corroborate=(),
    false_trail="passive",
)

REGISTRY = {p.name: p for p in (TEXTBOOK,)}


def choose(sim, template):
    """Pick the profile for a case. 1.2a: always TEXTBOOK. 1.2b: weighted by
    tuning + campaign progression, with --classic-clues pinning TEXTBOOK."""
    if getattr(sim.tuning.templates, "classic_clues", False):
        return TEXTBOOK
    return TEXTBOOK


def by_name(name):
    return REGISTRY.get(name, TEXTBOOK)
