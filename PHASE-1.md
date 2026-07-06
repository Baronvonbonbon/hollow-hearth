# PHASE 1 — The Headless Simulator: Emergent Threat & Full Life Sim

*Design of record for the pivot away from the gamified mystery. Decisions locked 2026-07-05.*

## Vision

The town is a full life simulator (The Sims × Stardew Valley × Animal Crossing × Habbo).
The "mystery" is no longer a cast case with a clue graph and a 3/3 verdict — it is an
**emergent psychological-thriller arc**: threatening behavior that grows gradually out of
ordinary life-sim interactions, escalates through observable stages, is covered up by its
actor, and resolves through **social conviction** — the town collectively coming to believe —
not through checkboxes. The player can be the investigator, a bystander, or **the victim**.

The engine is **headless**: a pure simulation core emitting a typed event stream, consumed
equally by the REPL client, test bots, validation harnesses, and (later) a Godot frontend.

## Locked decisions

| # | Question | Decision |
|---|----------|----------|
| 1 | Sequencing | **Headless refactor first** — extract `engine/` + event stream, port everything, keep tests green, then build new systems on the clean core |
| 2 | Resolution loop | **Social justice sim** — no verdict screen; testimony/evidence shift what people believe; the constable and town act on collective belief (same machinery that can jail the player, generalized to all residents) |
| 3 | Player-victim stakes | **Full stakes, telegraphed** — the player can ultimately be harmed or killed (game over), but escalation is always observable in stages and defenses exist |
| 4 | Life-sim pillars | **All four**: Sims moods/memories, Stardew farm/craft, AC home/gifting, Habbo venues/events |

## What survives from phase0 (the keepers)

- **rumor.py** — the deception/distortion/garble pipeline is the star; it becomes the
  canonical *perception filter* of the event stream.
- **suspicion.py** — feeling-watched / counter-surveillance feeds inhibition.
- **justice.py** — the "town's ledger against you" generalizes into the belief/conviction
  system for *everyone*, not just the player.
- **goals.py** utility AI — covert steps competing with needs is exactly the right chassis;
  the threat ladder becomes new step vocabulary, not a new executor.
- **plots.py** escalation seed (rumor_campaign → blackmail → sabotage → harm) — the germ of
  the ladder; it gets absorbed and extended.
- Campaign continuity, needs/economy, homes/garden, romance, festivals, seasons — all stay.
- **mystery.py templates** survive only as *scenario seeds for tests*, never runtime scripts.
- The **3/3 solvability prover** is demoted to a headless validation harness (see Validation).

---

## Phase 1a — Headless engine extraction

```
game/
  engine/            # pure sim. NO print/input. NO I/O.
    core.py world.py sim.py rumor.py goals.py plots.py
    justice.py suspicion.py tuning.py snapshot.py
    events.py        # NEW: typed EventBus
    drives.py        # NEW (1b)
    threat.py        # NEW (1b)
    belief.py        # NEW (1b)
    director.py      # NEW (1b): pacing governor
  clients/
    repl.py          # current player.py UX, as a consumer
    bots.py validate.py sweep.py
    telemetry.py     # drama curves, arc reports
  tests/
    run_tests.py     # ported 51 + new suites
```

- **EventBus (`events.py`)**: every observable phenomenon — action performed, sighting,
  speech, chron entry, need change, weather — is a typed `Event` with actor, location,
  visibility (public / semi / private / covert), and payload. Observers receive events
  through the rumor perception filter (distance, presence, walls, garble). The REPL renders
  events; Godot will render the same stream. *No system prints; reports are data.*
- **RNG discipline**: named streams (`rng("weather")`, `rng("social")`, `rng("threat")`…)
  so new features never shift unrelated outcomes for a given seed.
- **Snapshot/replay**: daily full-state serialization (extend snapshot.py); a replay harness
  re-runs a seed and asserts an identical event-stream hash (determinism test).
- **Exit criteria**: all existing tests green against `engine/`; REPL plays identically;
  `python -m clients.validate` reproduces current baselines.

## Phase 1b — The threat system (the core ask)

### Drives (`drives.py`)
Per **(actor, target)** pair: `grievance`, `obsession`, `desperation` — fed continuously by
life-sim events (betrayal, humiliation, public slight, debt, rejection, jealousy, grief,
rivalry, inheritance dispute, romantic loss). Against them, **inhibition**: standing to
lose, family/church ties, temperament (timid/devout raise it; hot_tempered/cunning lower
it), and *fear of being watched* (suspicion.py). Drives decay slowly; obsession decays
slowest and is fed by proximity and rumination (brooding at home alone).

### The ladder (`threat.py`)
Escalating, **individually observable** behaviors — each is a goal-step run through the
existing utility AI, each leaves traces through the normal sighting/rumor channels:

| Tier | Behavior | Typical trace |
|------|----------|---------------|
| 1 | brooding, watching from afar | seen idle where target frequents |
| 2 | loitering near target's home/work | repeated presence, "no business there" |
| 3 | probing others about target's routine | tellers remember being asked |
| 4 | hurtful rumor campaign | poisoned whispers (exists today) |
| 5 | threats — verbal, or unsigned letters | the letter itself; overheard menace |
| 6 | night stalking / following | night sightings, target's unease |
| 7 | trespass, break-in, token theft | disturbed yard, forced shutter, missing keepsake |
| 8 | sabotage of livelihood | wrecked workplace (exists today) |
| 9 | confrontation / violence | the event, witnesses, aftermath |

**Climb rule**: climb when `drive > inhibition + tier_cost`; each tier has a dwell time.
**De-escalation is real**: reconciliation events, satisfaction at a lower tier (the rumor
campaign *worked*), or spiking fear (caught once, warned by constable) can send an actor
back down or out. Most arcs SHOULD fizzle; some must land (see director).

### Tradecraft
After tier-4+ acts, the actor may:
- **Perform normalcy** — over-friendliness toward the investigator (exists as "befriend").
- **Plant alibis** — fabricate_alibi (exists), now used proactively per escalation.
- **Destroy evidence** — burn/sink (exists).
- **Recruit co-conspirators** — NEW: leverage (holds their secret / owed debt) or loyalty
  (family, lover) brings an accomplice: they lie for the actor, provide alibis, run
  errands, mislead. Conspirators have a **loyalty score that cracks** under pressure —
  player/constable can work the weak link (new investigative surface, new tragedy surface).

### Pacing governor (`director.py`)
Emergence alone produces flat runs (10-game batch: zero completed crimes). The director
**never invents a motive**; it selects the most dramatically loaded *existing* tension and
amplifies pressure on it (a failed harvest, a public slight at the festival, a debt called
in) so that per 45-day window: ≥1 arc reaches tier 6+, with outcome variety across runs
targeting roughly **landed : prevented : fizzled ≈ 25 : 40 : 35**. Acts become emergent
properties: Act 1/2 = drives accumulating; "Act 3" = the window where an arc crosses tier 5
and the town *feels* it (doors close at dusk).

### The player as target
Same machinery pointed at the player: grievances the player earns (wrong public
accusations, getting caught snooping, courtship rivalry, standing insults) feed NPC drives
against them. Signals surface at every tier — a figure at the lane's end twice in one week,
your midden disturbed, an unsigned letter, your garden trampled, a shutter forced.
**Defense verbs**: stay among folk, lock up, confront early, ask for protection, expose.
Death is possible at tier 9 — but only ever after observable escalation the player had
chances to read and act on.

## Phase 1b (same milestone) — Belief & social justice (`belief.py`)

- Every resident holds **belief-in-guilt** per (suspect, deed) built from facts they hold,
  weighted by: fact reliability, trust in the teller, their own sightings, and their
  relationship to the suspect (kin disbelieve; enemies over-believe).
- The **constable builds cases against any resident** — justice.py's weigh-the-case logic,
  generalized from player-only to everyone. Wrongful convictions stay possible (a lynchy
  town is part of the genre — and the player can cause one).
- **Player levers** (all speech/social acts, no verdict screen):
  - `report` — hand facts to the law (transfers evidence, exists).
  - `accuse` — reframed as a **public speech act**: stakes your reputation to shift town
    belief. Consequences flow from belief thresholds, not from a scoring popup.
  - `warn` / `protect` / `expose <conspirator>` — prevention levers.
- **Town action thresholds** on collective belief: quiet watch → open shunning → arrest.

## Phases 1c–1f — Life-sim pillars (one per milestone, in this order)

1. **1c — Sims: moods & memories.** Emotional state vector (cheer, gloom, fear, anger,
   loneliness…) tinting action choice, speech, and rumor behavior; episodic memories with
   salience/decay ("the night the smithy burned"). *First because everything else feeds on
   it* — moods are inputs to drives (anger lowers inhibition; fear raises it).
2. **1d — Habbo: venues & events.** Pub games (cards, darts), choir, dances, market-day
   stalls, club meetings; shared rituals where relationships form and drama surfaces in
   public; the player can host and participate.
3. **1e — AC: home & gifting.** Decoration beyond comfort 1–3, gift preferences by trait,
   keepsakes/collections (which tier-7 theft can violate — attachment made stealable),
   letters with enclosures.
4. **1f — Stardew: farm & craft.** Garden → crops/seasons/animals, cooking, crafting, a
   production economy alongside jobs.

## Validation (successor to the 3/3 prover)

- **Arc reconstructability prover**: for every arc that reaches tier N, assert a
  reconstructable evidence trail exists (traces + witnesses + documents sufficient for a
  correct belief cascade) — solvability, regrown for emergence.
- **Bot policy batteries**: bystander / sleuth / shadow / meddler + new **victim** policy
  (plays a targeted player: does telegraphing give survivable warning?).
- **Drama telemetry**: tension curve per run, arcs per run, tier distribution, outcome mix
  vs. the 25:40:35 target.
- **Determinism**: same seed → identical event-stream hash.

## BUILD STATUS (updated 2026-07-05)

**Phase 1a — headless engine — DONE.** `engine/` (pure, zero stdout/stdin) +
`clients/` (repl, bots, validate, sweep) + `tests/`; root `hollow.py` CLI.
`engine/events.py` typed EventBus (visibility levels, kind-prefix subscribe,
`stream_hash`). Named RNG streams (`sim.stream(name)`), snapshotted. Reports are
data (`report_lines`/`bio_lines`); clients render. Commits 7c40435, 758b18c,
3b6d4b6.

**Phase 1b — emergent threat + social conviction — DONE (core).** Commits
ea43ffe (drives+ladder), 98074c6 (director+telemetry), 12a2d08 (belief).
- `drives.py` — grievance/obsession/desperation vs inhibition, off the live
  relationship graph; `top_pressures()`.
- `threat.py` — the 9-rung ladder (brood→loiter→probe→malign→threaten→stalk→
  trespass→wreck→assault), each a real witnessable Step leaving rumor-net
  traces; covert high rungs; tradecraft (alibi + co-conspirator w/ crackable
  loyalty); reach+dwell paced climb, de-escalation, anti-churn. Targets the
  PLAYER with full stakes (tier 9 → `player_slain` game-over, telegraphed).
- `director.py` — amplifies the town's top EXISTING grudge only when quiet;
  never invents motive; serializable drama telemetry (THREAT WEATHER report).
- `belief.py` — per-resident belief-in-guilt from severity-weighted menace
  traces, kin/foe bias; constable watch→warn→check; protects the player;
  `report` feeds it. Calibrated mix ≈ 3% struck / 52% prevented / 45% fizzled.
- 61 tests green; determinism + snapshot-resume preserved; validator baseline
  intact for 7-day runs (threat is short-run-quiet).

**Phase 1c — moods & memories — DONE** (commit b8ce7a0). `engine/moods.py`:
episodic memories (valence + decaying intensity) as the substrate; mood
(cheer/gloom/fear/anger) as their readout plus needs/weather. Closes the loop
with threat — anger disinhibits, fear restrains the drives; cheer/gloom/fear
tint action choice; threat rungs lay fear memories on the quarry. Bio shows
what a resident "carries with them." Snapshotted; 65 tests.

**Cross-process determinism leak — FIXED** (commit 7d43179). Root cause was NOT
the rumor path: `build_roads()` iterated `in_tree` (a set of place-name strings)
and broke MST distance ties by first-found, so PYTHONHASHSEED reshaped the
spanning tree → different travel distances → different goal-candidate travel
penalties → divergent runs. Fixed with an order-independent argmin over
`(distance, a, b)`. Guarded by `test_cross_process_determinism` (two subprocesses,
different hash seeds, compared).

**Phase 1d — venues & events — DONE.** `engine/venues.py`: a weekly social
rota (cards night, Sunday choir, a dance, the grange supper). A gathering is a
timed pull on the utility AI (a `socialize` candidate weighted by trait draw,
sociable/solitary temperament, and mood — gloom/fear keep you home); while it's
on, meetings AT the place are flavoured by the activity — choir/club warm
affinity+trust (colleagues most), a dance kindles attraction, cards swing coin
and can sour a friendship into rivalry — each laying cheer/anger memories (1c)
and occasionally throwing a public moment. Player `join`s from the REPL; `look`
flags a gathering in swing. Snapshotted (`active_venue`); determinism +
validator baseline intact; 69 tests.

**Phase 1e — keepsakes, gifting & home — DONE.** `engine/keepsakes.py`: the
Animal Crossing pillar — attachment made a thing you can hold, and a thing that
can be taken. A keepsake is a small treasured object (posy, carving, icon,
trinket…); how much a gift lands is its *delight* = base worth + the receiver's
temperament (a devout soul treasures an icon, a greedy one a trinket). A
well-judged gift warms the bond hard and is kept close. Fond folk press tokens
on each other emergently through `interact` (courtship most of all), so the town
grows things worth keeping with no scripting (~70–95 keepsakes/run). The payoff:
tier-7 trespass now PLUNDERS the token the victim treasures most, and the grief
scales with its attachment — the abstract "a keepsake is gone" became "the thing
they loved best is gone." Player verbs: `give` (suit it to their nature),
`decorate` (home charm beyond the 1–3 comfort ladder — a daily lift to the
spirits at home), `treasures` (what you hold dear, and what a night-thief could
take). Snapshotted (`r.keepsakes`, `sim.player_decor`); cross-process
determinism and the crime/prevention baseline intact; 75 tests.

**Phase 1f — farm & craft — DONE.** `engine/farm.py`: the Stardew pillar — a
production economy of your own alongside the wage jobs. The full chain: seed
→ (days + the right SEASON) → crop → (cook / craft) → dish or good → sold at
market for coin, eaten for a better meal, or GIVEN away. Seasons finally bite
on daily life (nothing takes root in winter; the larder carries you through).
Six seasonal crops, a coop (hen/goat that lay if fed daily), five recipes and
three crafts — and crafting closes the loop with 1e: grow flowers → tie a posy
→ give it, and a *handmade* gift is treasured over a bought one (`give` pulls it
free from the larder). Player verbs: `plant`/`harvest`, `coop`/`feed`,
`cook`/`craft`, `sell`, `larder`; `eat` now prefers your own cooking.
Player-only, so the NPC sim loop is untouched — the event-stream hash is
byte-identical to pre-1f and the crime/prevention baseline is unchanged.
Snapshotted (`player_plots`/`player_animals`/`player_larder`); 82 tests.

**All four life-sim pillars are now built** (1c Sims moods · 1d Habbo venues ·
1e AC home/gifting · 1f Stardew farm/craft), atop the headless engine (1a) and
the emergent threat + social-conviction core (1b). Phase 1 is content-complete.

**Refinements & validation — DONE.**
- **`accuse` as a public speech act** (`belief.public_accuse`): with no cast
  case, accusing stakes the player's standing to shift town belief. A grounded
  accusation (real menace-traces already whispered) takes hold and turns the
  constable's eye; a baseless one recoils — standing lost, and the wronged party
  earns a grudge that can itself grow into an arc against the player. Belief now
  folds in a decaying accusation weight; `accusations` snapshotted.
- **Bind-over escalation to removal** (`belief.daily`): a stalker checked
  `bindover_limit` times (2) is no longer just re-warned — the constable takes
  them to the assizes (removed, vacancy → `newcomer_due`). `_bindovers`
  snapshotted; new `removed` outcome in the telemetry.
- **Co-conspirator loyalty cracks** (`threat._work_conspiracies`): a recruited
  accomplice's loyalty erodes with town conviction + tier height (timid/honest
  crack soonest; cunning/secretive hold). On cracking they turn informer — a
  *truthful* trace against the principal reaches the town and constable, and the
  two are set at odds. The "work the weak link" surface, now live.
- **Validation**: arc-reconstructability prover (`bots.arc_evidence_violations`
  — 0 violations across the batch); **victim bot policy** + `run_victim` battery
  (force the player into a menace's sights, passive vs. defending) proving the
  locked promise — *full stakes but always telegraphed* (a lethal-tuned config
  lands, and every death is preceded by warnings). `python -m clients.validate`
  now prints the victim battery and threat-weather (outcome mix + prover).
- 88 tests; determinism preserved; 7-day mystery validator baseline unchanged.

**Outcome-mix tuning — DONE (moderate).** The emergent mix had run
≈ landed 0% : prevented ~60% : fizzled ~38% — the social-conviction machinery
prevented almost everything. Retuned toward a deadlier-but-still-protected
valley: `threat.tier_step` 0.08→0.045 (arcs climb higher for the same
pressure), `belief.act_min_tier` 5→6 (the constable steps in a rung later), and
`threat.satisfied_chance` 0.10→0.05 (less venting) — dwell unchanged, so pacing
holds. Result ≈ **landed 16% : prevented 46% : fizzled 36%** (measured, 12
seeds × 45 days): a few arcs now complete per batch, the town still usually
intervenes, and every player death stays telegraphed (victim battery 12/12).
The 7-day mystery validator baseline is byte-for-byte unchanged (short runs
give arcs no time to climb), so nothing else moved.

**Phase 1 is complete** — headless engine, emergent threat + social conviction,
all four life-sim pillars, the refinements, and the validation harness.

## Migration notes

- `board` becomes a debug/telemetry client view; `casebook` stays (player memory).
- `mystery.py` clue graph deleted from runtime; templates → test scenario seeds.
- `player.py` splits: verb parsing/rendering → `clients/repl.py`; verb *semantics* that
  belong to the world (what a warn or report does) → engine.
- **Do `git init` + initial commit before 1a begins** (repo is not under version control;
  a whole-tree restructure without history is unnecessary risk).
