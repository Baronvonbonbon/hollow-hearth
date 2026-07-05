# Implementation Plan — *Hollow Hearth*

Companion to `DESIGN.md`. Phased for a solo developer in **Godot 4**, front-loading
the risky parts and reaching a playable, fun *vertical slice* as early as possible.

> **Guiding principle:** build the simulation *headless first* — as a program that
> runs a town in text/log form with no graphics. If the sim isn't interesting to
> *read*, it won't be interesting to *watch*. Graphics come after the sim earns them.

---

## Architecture at a glance

```
┌──────────────────────────────────────────────────────────┐
│                        Presentation                        │
│   Iso renderer · camera · sprites · UI/Casebook · input    │
├──────────────────────────────────────────────────────────┤
│                     Simulation Core (headless)             │
│  Clock ─ Agents(needs,AI) ─ Schedules ─ Interactions       │
│  RelationshipGraph ─ Knowledge/RumorNet ─ EventBus         │
│  Chronicle ─ Director ─ ThreatSystem(precursors)           │
├──────────────────────────────────────────────────────────┤
│                       Mystery Layer                        │
│  Templates ─ Casting ─ ClueGraph ─ Placement ─ Solver      │
│  Precursors ─ Foreshadowing ─ Intervention/branching       │
├──────────────────────────────────────────────────────────┤
│               World Gen  ·  Data (Resources/JSON)          │
│  Map · residents · roles · traits · events · dialogue      │
└──────────────────────────────────────────────────────────┘
```

**Golden rule:** the Simulation Core must never import from Presentation. The world
should run correctly with the renderer turned off. This keeps it testable, lets the
sim tick faster than framerate, and makes save/load and debugging vastly easier.

**Data-driven from day one.** Traits, roles, event templates, mystery templates,
and dialogue live in Godot `Resource` files (or JSON) — not in code. Content grows
by editing data, not shipping logic.

---

## Phase 0 — Headless simulation core *(prove the lives are interesting)*  ✅ BUILT

> **Status: implemented, deepened, and passing the gate.** Pure-Python, no deps, 4 modules
> (`core` model · `world` gen · `sim` engine · `mystery`). Run `python3 phase0/sim.py`.
> It generates ~16 residents and runs a need-driven utility AI over several days, and the
> **interaction matrix** (relationships × traits × places × roles) now drives everything:
>
> - **Multi-dimensional relationships** (affinity/trust/respect/attraction) with evolving
>   **typed bonds** (friend/rival/enemy/family/partner/courting/colleague/mentor).
> - **A spatial map** — travel time, neighbourhoods, and places with owners, privacy, atmosphere
>   tags, and memory of what happened there.
> - **Full social structure** — wealth, standing, factions (old family / newcomer), institutions.
> - **Living histories** — interactions write durable life-events *during play* (debt, romance→
>   marriage, feud, betrayal, death→inheritance) that feed behaviour AND the mystery's motives.
> - The **rumor network** still mutates truth into misinformation; confided secrets are guarded.
>
> Different seeds yield different towns, dramas, and outcomes.

Goal: a console program that generates ~15 residents and simulates several days,
printing a readable Chronicle. No graphics.

- [x] `Clock`: ticks (10-min steps), hours→days→weekdays. *(speed/pause is a UI concern, deferred)*
- [x] `Resident` data model (see `DESIGN.md` §4.1) + a generator that rolls
      identity, traits, role, needs, and a plausible backstory.
- [x] `Needs` decay + `Utility AI` action selection (score actions vs. needs).
- [x] `Schedule` derived from role; agents move between abstract locations.
- [x] `Interaction` system: co-located agents run social interactions that update
      the `RelationshipGraph` and write `Memory` entries on both.
- [x] `Knowledge/RumorNet`: facts spread between interacting agents based on
      relationship + trait, and **degrade in fidelity** each hop (truth → variants).
      *Receive/spread among NPCs only — the player-injection tool comes in Phase 5.*
- [x] `EventBus` + `Chronicle` log of meaningful moments (+ curated daily summaries).
- [x] A text dump you can *read*, plus the telephone-game report showing one fact
      mutating across the whole town.

**Exit test:** read three simulated days and find at least one moment that makes you
go "huh, neat" — and watch one true fact turn into a garbled rumor across the graph.
If neither lands, iterate here — do **not** move on. This phase de-risks everything.

## Phase 0.5 — Intent, suspicion & dials *(headless, deepened)*  ✅ BUILT

> **Status: implemented and tested** (see `PHASE-0.5.md` for the full charter and
> `phase0/README.md` for usage). The sim went from *"a town where things happen"* to
> *"a town where people are up to something"*:
>
> - [x] `tuning.py` — **every behavioural constant is a named dial** (~160), grouped by
>       system; `--set group.dial=value` CLI overrides; `--dials` lists them.
> - [x] **Sightings** — a per-resident perception buffer (who/where/when/doing): the
>       substrate for testimony, alibis, and tail detection.
> - [x] **Goals & plans** (`goals.py`) — residents carry long-horizon goals read from
>       their histories; steps have preconditions (target present / after dark / no
>       witnesses) and compete with needs in the utility AI under a daily urgency ramp.
> - [x] **The crime is a real executed plan** — scripted precursors deleted; the culprit
>       physically buys, quarrels, scouts, strikes. Foreshadowing is emergent (what
>       bystanders witnessed leaks into the rumor net). Prevention is systemic, not a
>       flag branch: warned/wary victims refuse the lure; watchers at the site deny the
>       opening; stalled plots collapse — with the causal trail intact and solvable.
> - [x] **Motivated lying** (`rumor.py`) — soften / smear / deflect / frame at share
>       time; culprits fabricate alibis and frame the red herring; every lie tagged with
>       its liar (hidden ground truth) and audited in the end-of-run report.
> - [x] **Rumor reactions** — subjects hear what's said about them: distress,
>       (mis)attribution, confrontation / public denial / withdrawal, reputation damage.
> - [x] **Suspicion & counter-surveillance** (`suspicion.py`) — tail detection over
>       sightings; vigils (committed shadowing by the constable & the curious, incl.
>       night stake-outs); guardedness, routine perturbation, counter-disinformation;
>       urgency-vs-suspicion tension so a watched culprit delays but must eventually act.
> - [x] **Biographies** (`--bio`) and **lossless snapshots** (`--save/--load`, bit-exact
>       resume incl. RNG state).
> - [x] **Tests** (13, `tests/run_tests.py`: determinism, solvability, invariants,
>       dial plumbing, snapshot fidelity) and a **dial sweep harness** (`sweep.py`).
>
> Baseline balance at default dials: the crime lands in ~½–⅔ of runs; the town saves
> itself through gossip in ~⅓ (dial: `goals.victim_wary_facts`, `suspicion.*`);
> `--prevent` succeeds ~80%.

## Phase 0.75 — The playable investigator *(headless, playable)*  ✅ BUILT

> **Status: implemented and validated** (charter: `PHASE-0.75.md`). The sim is now a
> *game* in text: `python3 phase0/sim.py 42 7 --mystery --play`.
>
> - [x] **Typed, time-stamped facts + `contradicts()`** — sighting/alibi/clue kinds,
>       comparable day+phase, provenance; the culprit's fabricated alibi mechanically
>       clashes with true night sightings; garbled retellings manufacture *false*
>       contradictions to reconcile. NPCs reject better-contradicted gossip.
> - [x] **Asking (pull)** — `ask <name> about <name>` through the lying pipeline;
>       asking leaks back to the subject (investigation is visible).
> - [x] **Plot ladder** (`plots.py`) — rumor campaign → blackmail (dynamic, needs a
>       leaked secret) → sabotage (unattributed whodunit) → harm; **escalation**:
>       betrayal → smear campaign, humiliation → sabotage, bled-dry blackmail victim
>       → harm. Plots spawn plots during play.
> - [x] **Player REPL** (`player.py`, `--play`) — live in town; `talk ask follow
>       search warn spread casebook board accuse`. Clues are behavior-gated (the
>       ledger exists once the means were really bought). The **board** grades
>       motive/means/opportunity per suspect strictly from held facts. Accusations:
>       pre-event prediction (correct → watch set + victim warned; wrong → slander,
>       lost standing, alerted culprit) and post-event resolution graded on
>       correctness AND evidential support separately.
> - [x] **Bot players + impact validation** (`bots.py`, `validate.py`) — sleuth /
>       shadow / meddler / bystander drive the same command layer across seeds;
>       sleuth ≈ halves the crime rate vs. bystander and solves most cases.
> - [x] 24 tests total (contradictions, plot beats, player command gating,
>       accusation consequences, bot completion, sleuth-beats-bystander).

## Phase 0.9 — A life in the town *(headless, survival-lite + symmetry)*  ✅ BUILT

> **Status: implemented and live-verified** (charter: `PHASE-0.9.md`,
> decisions locked 2026-07-04). Endless by default:
> `python3 phase0/sim.py 42 --mystery --play`.
>
> - [x] **Spatial layer** — procedural MST road network over the generated
>       places; everyone (player included) has a continuous `position()` and
>       walks the lanes; `map`, `routine <name>`, passers-by in `look`, and a
>       hail radius that ends the "not here to talk to" churn.
> - [x] **Survival-lite** — player needs decay; `sleep/eat/work/pay rent`;
>       exhaustion garbles witnessed facts (rumor drift pointed at yourself)
>       with collapse as the floor; weekly rent, homelessness spiral.
> - [x] **Jobs as lenses** — barkeep (overhears the room), post clerk
>       (letters, incl. the case's motive letter), farmhand (sees the lanes);
>       wages, missed-shift dismissal.
> - [x] **Deep talk** — `chat <name> about <topic>` drip-feeds bios/ledger
>       through trust tiers (acquaintance/friend/confidant); `treat` buys
>       warmth; `warn` is finally reachable.
> - [x] **The town's justice** (`justice.py`) — `rummage`/`mail`/`breakin`
>       with caught-vs-traced evidence; the constable builds a case against
>       the player; the alibi test weighs the town's honest sightings of you;
>       correct evidenced arrest = **jail = game over**; the culprit can
>       frame you (rare, dialed, defensible).
> - [x] **Endless mode + aftermath** — no run horizon in `--play`; the crime
>       un-stopped triggers fear, grief, a churchyard gathering, a constable
>       inquiry — and the sim keeps going; plots keep spawning; weekly
>       market days.
> - [x] 32 tests total (+roads/positions, needs/collapse, garbled witnessing,
>       rent, chat tiers, trace→arrest→jail, aftermath continuity, endless
>       deadlines); bots gained survival reflexes and a `jailed` metric.

## Phase 0.95 — The Cozy Door *(headless, the attachment funnel)*  🚧 SLICES 1–2 BUILT

> **Status: slices 1–2 implemented and live-verified** (charter:
> `PHASE-0.95.md`, 2026-07-04). The design north star: entice with the
> casual life sim, open the door to the mystery when tensions grow and the
> player is attached to their character, the town, and its residents.
>
> - [x] **Three-act arc** gated on attachment (friend-tier ties) with
>       fallback days; `--play` runs get it, `--classic` opts out. Act 2
>       wakes the petty plots; act 3 opens the harm plot and starts its
>       clock. Diegetic telegraphs at each turn.
> - [x] **Cast from the player's graph** — act 3 re-casts the mystery over
>       the same motive edges weighted toward known faces; solvability
>       re-proven.
> - [x] **Favors** — NPCs ask for loans and deliveries (`favors`, `lend`,
>       `deliver`); repayment rides the existing goal machinery; lapsed
>       requests are remembered.
> - [x] **Word reaches you** — public chronicle events arrive as notices;
>       the town's soap opera is legible from anywhere.
> - [x] **Statements & the Watch** — `whereabouts` mints alibi facts (the
>       culprit's is a fabricated lie that can contradict sightings);
>       `report` hands evidence to the constable, who may open a vigil.
> - [x] **Batch fixes** — victims report crimes to the Watch (no more
>       gossip-luck convictions); crime facts are top-drama; `sleep`
>       default capped; a concealed player no longer blocks covert steps
>       (witnesses them instead, at detection risk); low spirits blur
>       memory; worldgen guarantees a constable.
> - [x] **W7 homes** — dwelling ladder (rent/buy a mapped cottage), furnish,
>       garden (grows, feeds, withers), player burglary with traces.
> - [x] **W8 job mastery** — ranks with wage/perk growth; rank-3 lenses
>       (tavern books / postmaster / constable's day-book); baker's help,
>       gravedigger's help, deputy (trust-gated); `apply` career switching.
> - [x] **W9 calendar** — seasons (winter storms), seasonal festivals every
>       ten days that pull the whole town to the square.
> - [x] **W10 romance** — `court`/`propose`, marital household (spouse home,
>       no rent, company sustains spirits).
> - [x] **W11 templates** — Disappearance / Theft / Poisoning (death clock,
>       curable by naming the dosing) / **Departure** (the false mystery:
>       no culprit; a farewell letter resolves it). Weighted dials.
> - [x] **W12 culprit endgame** — destroy evidence, intimidate the witness,
>       befriend the investigator (with a poisoned tip), flee in the night.
> - [x] **W13 campaign** — convictions remove culprits, newcomers fill the
>       vacancy, and after a cooldown the next case casts over current
>       grudges; past cases remembered in the report.
> - [x] 51 tests total, ~300 dials.

## Phase 1 — Isometric world & movement *(make it visible)*

- [ ] Iso `TileMap` + Y-sort depth sorting; scroll/zoom camera.
- [ ] One placeholder character sprite walking; A* pathfinding on the grid.
- [ ] A hand-made test town map (streets + a few buildings) to move around in.

## Phase 2 — Bind the sim to the world *(watch the town live)*

- [ ] Map abstract sim locations → real tiles/buildings.
- [ ] Render all residents; drive their movement from the Phase-0 schedule/AI.
- [ ] Day/night lighting; time-of-day HUD; pause + speed controls in-game.
- [ ] Click a resident → inspector panel (needs, role, visible relationships).

**Milestone:** you can watch a believable day unfold in an isometric town. Genuinely
motivating — this is where it starts to *feel* like a game.

## Phase 3 — Player: a life in town & the Casebook *(you're in the world)*

- [ ] Player character: move, approach residents, enter buildings.
- [ ] **Job & schedule**: pick/assign a job with work hours; a light life-sim tax of
      **work hours + money** only (no needs bars). Work occupies time you can't investigate.
- [ ] **Job-as-lens**: the job plugs the player into a specific `RumorNet` stream and grants
      access (postman → correspondence, barkeep → gossip, doctor → injuries, etc.).
- [ ] Dialogue/interaction UI: talk, ask about person/place/event.
- [ ] `Casebook`: people met, facts (with source + confidence), discovered
      relationship map. Facts flow in from what you witness, are told, and *overhear via your job*.
- [ ] Contradiction detection between held facts (including rumor variants of one truth).

## Phase 4 — Mystery + anticipate/intervene, one template end-to-end *(the hook)*

> **Core systems prototyped headless in `phase0/mystery.py`** (run `python3 phase0/sim.py 42 6
> --mystery`, or `--prevent`). Casting, clue graph, placement, solver, precursor chain, and the
> prevent/aftermath branch all work in text. What remains for Phase 4 proper is the **player-facing
> interactive layer** (Casebook UI, deduction board) once graphics exist.

- [x] Author **one** `MysteryTemplate` — **The Disappearance**.
- [x] `Casting` engine: fit roles onto residents by trait/history/relationship rules
      (motive grounded in real generated history: feud / debt / jilted courtship).
- [x] `ClueGraph` + `Placement`: clues as testimony / documents / objects / observations,
      placed on **job-holders** (postman/shopkeeper/miller/gossip), wired to true history, with red herrings.
- [x] **Precursor chain + foreshadowing**: the threat matures over days; each precursor emits
      a soft signal that **leaks into the rumor net and mutates**.
- [x] **Intervention & branching**: `--prevent` foils the plot; a prevented event still leaves its
      causes behind (residents **die** on a missed threat — victim removed from the sim).
- [x] `Solver`: proves a path to the resolution over **persistent causal facts**, re-casts if no path.
- [ ] `Deduction board` UI: form claims from facts; mark supported/contradicted/unsupported. *(needs graphics)*
- [ ] `Resolution` UX: player commits who/how/why; graded ending; town reacts. Best ending = *understood **and** prevented*. *(needs graphics)*

**Milestone = the Vertical Slice.** One town, one solvable mystery you can investigate **and**
try to head off. Playtest for *fun*, not completeness. This is the go/no-go moment.

## Phase 5 — Variety, information warfare & content *(replayability)*

- [ ] **Player-injected rumors**: let the player *plant true warnings or lies* into the `RumorNet`
      (protect a target, bait a culprit, sway the town) — with emergent, not-fully-controllable spread.
- [ ] Procedural town-map generator (replace the hand-made map).
- [ ] 3–5 mystery templates; more roles (each a distinct investigative lens), traits, events, dialogue.
- [ ] `Director` tuning for pacing (lulls vs. spikes; nudging clue & threat surfacing).
- [ ] Save/load (trivial *because* the sim core is headless & serializable).

## Phase 6 — Polish & feel *(ship-quality)*

- [ ] Layered procedural character sprites (body/hair/clothes + palette swaps).
- [ ] Audio, weather, seasons, UI polish, onboarding.
- [ ] Balancing: need rates, clue availability, difficulty of deduction.
- [ ] Accessibility, settings, performance pass.

---

## Data model sketches (starting point, not final)

```gdscript
# Resident (Godot Resource)
class_name Resident
var id: int
var name: String
var age: int
var appearance_seed: int
var traits: Array[StringName]          # ["warm","secretive","ambitious"]
var needs: Dictionary                  # {"energy":0.8,"social":0.3,...}
var role: StringName                   # "baker"
var home_id: int
var work_id: int
var history: Array[LifeEvent]
var memory: Array[Fact]                 # witnessed/known facts
var secrets: Array[Fact]

# Relationship edge (directed)
class_name Relationship
var from_id: int
var to_id: int
var type: StringName                    # friend/rival/family/romantic/professional/secret
var affinity: float                     # -100..100
var shared_history: Array[String]

# Fact / clue node (also the unit that travels the RumorNet)
class_name Fact
var id: int
var subject: int                        # about whom/what
var predicate: StringName               # "was_at","owes","is_secretly"
var object                              # person id / place id / value
var source: int                         # who told you / how you learned it
var confidence: float                   # player's certainty
var reliable: bool                      # ground-truth (hidden from player)
var fidelity: float                     # 1.0 = intact; degrades each rumor hop
var origin_fact: int                    # which true fact this is a variant of (for contradiction UI)

# Job — the player's (or an NPC's) lens on the town
class_name Job
var id: StringName                      # "postman","barkeep","doctor"...
var work_hours: Array                   # schedule blocks that consume player time
var wage: int
var info_streams: Array[StringName]     # which RumorNet channels / access this grants
var access_locations: Array[int]        # places the role can enter/search

# Threat — a maturing event the player may foresee & intervene on
class_name Threat
var id: int
var kind: StringName                    # "harm","flight","fraud"...
var target: int
var instigator: int
var precursors: Array                   # ordered steps that must complete to fire
var foreshadow_signals: Array[Fact]     # soft cues each precursor emits
var fire_time: int                      # when it resolves if uninterrupted
var state: StringName                   # brewing/prevented/altered/fired

# Mystery template
class_name MysteryTemplate
var id: StringName
var roles: Dictionary                   # role -> casting constraints
var clue_graph: ClueGraph               # nodes + unlock edges (over PERSISTENT causal facts)
var placements: Array                   # how each clue is embodied
var threats: Array[Threat]              # optional maturing events tied to the case
var resolution: Array                   # claims required to "win"
```

---

## Risks & how this plan defends against them

| Risk | Mitigation baked into the plan |
|---|---|
| **Mystery isn't solvable / feels arbitrary** | Templated skeletons + graph `Solver` that *proves* a path before the run starts (Phase 4). |
| **Player prevents events → erases the mystery** | Clues attach to **persistent causal facts** (motive/means/history/relationships), not to the event; `Solver` validates over those. Prevention removes a tragedy, not the truth. |
| **Rumor/misinformation system spirals in complexity** | Ship it in stages: NPC-to-NPC spread + fidelity decay in Phase 0; player-injected rumors deferred to Phase 5, only after the receive-only loop is solid. |
| **"Anticipate events" is unreadable — players never notice** | Soft foreshadowing with *multiple* redundant signals per precursor; tune signal strength in playtesting; job-as-lens guarantees at least one reliable channel. |
| **Sim is boring to watch** | Headless Phase 0 gate — prove it's interesting to *read* before adding graphics. |
| **Scope explodes** | Vertical slice (12–20 residents, 1 mystery) is the first real target; everything else is post-slice. |
| **Coupling makes it unmaintainable** | Hard rule: Simulation Core never imports Presentation; all content is data. |
| **Solo burnout** | Each phase ends in something playable/motivating; visible progress by Phase 2. |
| **Art is a bottleneck** | Placeholder art through Phase 4; procedural layered sprites deferred to Phase 6. |

---

## Recommended immediate next steps

1. Confirm the four assumptions at the top of `DESIGN.md` (POV, mystery model, engine, scope).
2. Lock the **first mystery template** (I recommend *The Disappearance*).
3. Start **Phase 0**: I can help you scaffold the headless sim (Resident model,
   needs/utility AI, interaction + relationship graph, Chronicle logger) so you have a
   readable living town to iterate on within the first sitting.
```
