# Phase 0.5 — Intent, Suspicion & Dials

> **Status: ✅ BUILT** (all eight workstreams, 2026-07-03). See
> `phase0/README.md` for usage, `tests/run_tests.py` for the guarantees, and
> `sweep.py` for the balancing workflow. Two deviations from the plan below:
> W6's watchers became committed **vigils** (day-long shadowing campaigns,
> incl. night stake-outs) after per-decision coin-flip watching proved too
> diffuse to ever intersect a 3-hour covert window; and prevention thresholds
> are relaxed automatically in `--prevent` mode rather than using a separate
> investigator agent.

Companion to `IMPLEMENTATION.md`. Slots between the built Phase 0 and Phase 1
(graphics). Goal: upgrade the headless sim from *"a town where things happen"*
to *"a town where people are up to something"* — intentional misinformation,
reactions to rumors about oneself, surveillance & suspicion with routine
adaptation, goal-driven lives (good and bad), full tuning dials, and complete
individual histories.

**Design choices assumed** (defaults picked after review; change any and the
plan flexes):

- **Deception model:** *motivated lying* — agents distort facts by motive
  (protect, smear, deflect, frame), no theory-of-mind belief modeling.
- **Suspicion scope:** *everyone with a secret* — anyone holding a guilty
  secret or covert goal tracks suspicion; innocents with secrets behave
  suspiciously too (free red herrings).
- **Goal system:** *all residents* — the crime becomes just one "dark goal";
  scripted precursors are deleted.
- **Dials:** *Python dataclasses + CLI `--set` overrides*; sweep harness as a
  stretch.

---

## Why the current code can't do what's asked (root causes)

| Requirement | Blocker in current code |
|---|---|
| Intentional misinformation | `Fact.retell()` mutates by coin-flip; no agent ever *chooses* to lie |
| Misdirection | Culprit's false alibi is a static clue node; never pushed into the rumor net; red herring never framed |
| React to rumors about self | `maybe_share` never checks if listener *is* the subject; `reputation` never moves from rumors |
| Notice being watched → change routine | No observation records; "witnessing" is passive co-location; nothing to detect a tail with |
| Work toward goals, good and bad | Agents are purely need-driven; `schedule_precursors()` fires at hard-coded ticks and *narrates* the crime — the culprit-agent never actually goes anywhere |
| Dials for all interaction values | ~40 tuning constants inlined across 4 files |
| Full individual live histories | Global ledger exists, but residents don't remember *interactions/sightings* (no alibi/testimony substrate), no per-person biography view |

The keystone is the **goal/plan layer (W3)**: until the culprit physically
executes a plan, there is nothing to observe, nothing to get suspicious about,
and nothing to disrupt. Everything else hangs off it.

---

## Workstreams (in build order)

### W1 — `tuning.py`: the dials *(do first — everything else reads it)*

Nested dataclasses, one per system, every parameter named and documented:

```python
@dataclass
class RumorTuning:
    mutation_chance: float = 0.5      # was inline in core.Fact.retell
    fidelity_decay_mutate: float = 0.76
    fidelity_decay_clean: float = 0.92
    base_willingness: float = 0.14
    secret_guard_factor: float = 0.06
    ...

@dataclass
class Tuning:
    needs: NeedsTuning
    interaction: InteractionTuning
    rumor: RumorTuning
    deception: DeceptionTuning
    suspicion: SuspicionTuning
    goals: GoalTuning
    director: DirectorTuning
```

- `Sim(seed, days, tuning=Tuning())`; every module takes it from the sim.
- CLI: `python3 sim.py 42 6 --set rumor.mutation_chance=0.3 --set suspicion.tail_window=3`.
- Migration task: sweep all four files for magic numbers and move them in
  (needs decay rates, verb weights, feud threshold −45, quarrel escalation,
  wealth transfers, travel speed, death odds…). Grep-audit when done: no float
  literals in behavioral code paths.

### W2 — Perception & memory substrate

- **`Sighting(tick, who, where, doing)`** — whenever agents share a place,
  each records who they saw (capped ring buffer per resident + decay dial).
  This single structure powers: alibis, testimony ("I saw her at the mill
  Tuesday"), pattern observations ("he's never home after dark"), and tail
  detection (W6).
- **`Fact` gets `subject_rid` / `object_rid`** alongside the name strings, so
  "is this rumor about *me*?" and "does this implicate my friend?" are O(1)
  checks. Also `deliberate: bool` and `liar_rid` (hidden ground truth for the
  report — "who poisoned the well").
- Move `Fact` import in `mystery.py` to `core` (not via `sim`); fix
  `__import__("core")` in `world.py`.

### W3 — Goals & plans *(the keystone)*

- **`Goal(kind, target_rid, covert, urgency, deadline_pressure)`** — assigned
  at worldgen from the ledger (debt → *escape/repay it*; breakup → *win them
  back* or *make them regret it*; feud → *humiliate rival*; poverty +
  ambition → *take over a trade*) and emergently during play. 0–2 per
  resident; most are benign, some are dark.
- **`Plan` = ordered `Step`s with preconditions**: *be at place P*, *target
  present*, *target alone*, *have item I*, *after dark*, and — critical for
  W6 — *no distrusted observers present*.
- **Execution**: goal steps enter `choose_action` as candidates, scored by
  `urgency × goal_weight_dial` against needs. A blocked step waits; urgency
  ramps with time (dial), so plans are delayed by circumstance but not
  abandoned. Steps physically move the agent — the culprit *actually walks*
  to the store, the quarrel, the millpond.
- **Rewrite `mystery.py`'s threat half**: casting stays; delete
  `schedule_precursors`/`_p_*` narration. Instead the cast culprit receives a
  covert plan (*acquire means → confront victim → scout site → strike*).
  Foreshadowing now emerges for free: real witnessed actions (Sightings +
  `_witness_fact`) leak into the rumor net and mutate. The solver still
  validates over persistent causal facts.
- Prevention becomes systemic instead of a `--prevent` flag branch: a step
  whose preconditions can never be met (victim warned/kept away, means
  confiscated, culprit watched at the site) stalls the plan past its window.

### W4 — Intentional misinformation & misdirection

At share time, the speaker picks a **mode** (weighted by traits, relationship
to subject & listener, and self-interest; all dials):

| Mode | Trigger | Effect |
|---|---|---|
| truthful | honest trait, neutral subject | pass variant with normal decay |
| soften | subject is self, friend, kin, partner | downgrade verb, blur place/when |
| smear | subject is enemy/rival | escalate verb, inflate certainty |
| **deflect/frame** | fact implicates me or an intimate | swap subject toward someone I dislike |
| withhold | secretive, or fact too dangerous | don't share; remember who asked |

- Lies are tracked (`deliberate`, `liar_rid`) so the end-of-run report can show
  *organic drift vs. deliberate poison* — and later, so the player can trace a
  lie to its source.
- **Culprit cover-up steps** (part of the W3 plan): actively seed the false
  alibi, frame the red herring — misdirection as *behavior*, not a static clue.

### W5 — Hearing about yourself: the reaction pipeline

When a fact arrives whose `subject_rid == listener.rid` (or a confidant
relays it), it doesn't file as gossip — it triggers:

1. **Emotional** — mood/needs hit scaled by juiciness × how negative (dial).
2. **Attribution** — ask the teller for their source; walk `told` records a
   hop or two; **misattribution is allowed and desirable** (blaming the wrong
   spreader creates feuds the mystery can cast from).
3. **Social response verbs** (new in the interaction matrix): `deny`
   (public, at a busy place — injects a counter-fact), `confront` /
   `accuse` (targets believed originator; can cascade to quarrel/feud), or
   *lean in* if proud/hot-tempered.
4. **Reputation** — standing shifts with negative-rumor penetration
   (recompute from holder count × drama × fidelity; dial). Reputation loss
   feeds back into goal urgency (a shamed debtor gets desperate).
5. **If the rumor touches their secret/covert goal** → suspicion spike (W6).

### W6 — Suspicion & counter-surveillance

Per-resident `suspicion: float` for anyone with a covert goal or guilty
secret (i.e., cast culprit, adulterers, debt-dodgers, secret-holders):

- **Raised by**: the same face appearing in Sightings across ≥N distinct
  places within a window (tail detection — this is why W2 exists); rumors
  circulating about their secret (W5.5); being questioned or confronted.
  Decays over quiet days (dial).
- **Effects**, in escalating order (thresholds are dials):
  - *guarded*: share-willingness drops, lie modes weight up;
  - *perturbed routine*: shuffle step execution times, prefer alternate
    places/routes, abort a covert step if a distrusted observer is present;
  - *counter-moves*: seed disinformation about their own whereabouts,
    confront the suspected follower.
- **The tension dial**: `urgency` (W3) keeps ramping while suspicion delays.
  A watched culprit postpones, relocates, improvises — but eventually *must*
  move. That's the cat-and-mouse, and it works identically for the innocent
  secret-keeper (red herring behavior for free).

### W7 — Full individual histories & serialization

- **Biography view**: `--bio "Wren"` (or all) prints a resident's generated
  backstory, ledger events, bonds over time, goals held/completed/abandoned,
  notable sightings, rumors they believe *and* rumors believed about them.
- Interaction memory (from W2 Sightings) + memory decay dial.
- **JSON snapshot** of full sim state (save/load groundwork, and the enabler
  for golden-file regression tests).

### W8 — Verification & sweep harness *(stretch)*

- Golden tests: fixed seed → identical chronicle (guards refactors).
- Invariants each tick: dead agents never act; solver path exists; no orphan
  facts.
- Sweep runner: N seeds × dial grid → metrics table (rumor penetration %,
  deliberate-lie share, feuds formed, preventions, deaths, mean suspicion
  peak). This is how the dials get *tuned* instead of guessed.

---

## Sequencing & effort (solo, rough sessions)

| Order | Work | Size | Unblocks |
|---|---|---|---|
| 1 | W1 dials + constant migration | 1–2 | everything |
| 2 | W2 sightings + Fact rids | 1 | W4, W5, W6 |
| 3 | W3 goals/plans + mystery rewrite | 3–4 | W5, W6 (the big one) |
| 4 | W4 motivated lying | 1–2 | richer W5 |
| 5 | W5 rumor reactions | 1–2 | W6 spikes |
| 6 | W6 suspicion/counter-surveillance | 2 | the headline feature |
| 7 | W7 bios + snapshot | 1 | W8 |
| 8 | W8 tests + sweeps | 1–2 | safe iteration |

New modules: `tuning.py`, `goals.py`, `suspicion.py`; extract rumor logic from
`sim.py` into `rumor.py` while touching it. Keep the import graph acyclic:
`core ← tuning ← (world, rumor, goals, suspicion) ← sim ← mystery`.

**Exit test for Phase 0.5** (same spirit as Phase 0's): read one run and see —
a lie deliberately planted and traced to its liar in the report; a resident
confronting the *wrong* person over a rumor about themselves; the culprit
visibly breaking routine after being tailed, then striking anyway when
urgency wins. If all three land in text, the design is proven for graphics.
