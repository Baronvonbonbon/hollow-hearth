# Phase 0.5 + 0.75 + 0.9 + 0.95 — Headless Village Simulation, now a life with an arc

A text-only proof that the *lives* are interesting before any graphics exist —
with intent, and with you in it. People pursue long-horizon goals from petty
to lethal, lie on purpose, hear what the town says about them and push back,
and notice when someone keeps turning up wherever they go. Every behavioural
constant is a named dial. And you don't just visit: you lodge at the Tavern
with a trade to work, rent falling due, and a body that tires — on a road
network where everyone (you included) has a real position and can be seen
coming. The town watches you back: your doings leave sightings, traces, and
talk, and enough evidence puts YOU in the lock-up (game over). There is no
clock — the town keeps living after the crime, and after you solve it.

And the game has an arc (Phase 0.95, "The Cozy Door"): played runs open as
a pure life sim — a trade to master (ranks unlock each job's inner books),
favors asked and owed, a cottage to rent, buy, furnish, and garden, seasons
and feast days, even a courtship and a household — then the town's tensions
wake (act 2), and only once you're woven in does a case cast (act 3),
**weighted toward the faces you know**, from a template book that includes
theft, slow poison, and one false mystery where no crime happened at all.
Cornered culprits burn evidence, lean on witnesses, befriend you with
poisoned tips, or flee in the night; convictions bring newcomers to fill
the vacancy, and after a quiet spell the next case casts over whatever the
town's grudges have become. Acts advance on attachment, not the calendar
(`--classic` for the old behavior).

## Run it

```bash
python3 sim.py                        # the living village: seed 42, 5 days
python3 sim.py 7 8                    # seed 7, 8 days

python3 sim.py 42 6 --mystery         # + the mystery (The Disappearance)
python3 sim.py 42 6 --prevent         # same, with a vigilant investigator
python3 sim.py 42 --mystery --play    # PLAY IT — endless, until you quit
python3 sim.py 42 7 --mystery --play  # ...or give yourself a bounded week
python3 sim.py 42 --mystery --play --job "post clerk"   # pick your trade

python3 sim.py --dials                # list all ~300 tuning dials
python3 sim.py 42 6 --mystery --set rumor.mutation_chance=0.8 \
                               --set suspicion.constable_vigilance=0.9
python3 sim.py 42 6 --mystery --bio all       # full biography of everyone
python3 sim.py 42 6 --bio "Hattie"            # ...or one person

python3 sim.py 42 4 --save town.json          # save a running town
python3 sim.py --load town.json 3             # continue it 3 more days

python3 sim.py 42 --mystery --play --classic  # skip the three-act arc
python3 tests/run_tests.py                    # regression & invariant suite (51)
python3 sweep.py rumor.mutation_chance 0.1,0.5,0.9 --mystery   # balance tool
python3 validate.py --seeds 10                # bot players: is impact real?
```

No dependencies — pure Python 3 standard library.

## Architecture (13 modules)

| File | Responsibility |
|---|---|
| `core.py` | Data model: `Resident`, `Rel`, `Fact` (typed, time-stamped), `Sighting`, `Goal`/`Step`, `Place`, clock, `contradicts()` |
| `tuning.py` | **Every behavioural constant**, named and grouped; `--set`/`--dials` plumbing |
| `world.py` | Generation: map, roles, factions, institutions, relationships — and the **road network** (MST lanes, paths, continuous `position()`) |
| `rumor.py` | The information system: organic drift, **motivated lying**, sharing, **asking**, **reactions**, reputation — and `receive()`, where an exhausted player garbles what they witness |
| `goals.py` | Long-horizon intent: goal assignment, step preconditions, execution — incl. the crime |
| `plots.py` | **The plot ladder** (rumor campaign → blackmail → sabotage → harm) + **escalation** |
| `suspicion.py` | Tail detection over sightings, vigils (watchers), warnings, counter-disinformation |
| `sim.py` | The engine: needs/AI (player needs too), interaction matrix, director, tick loop, reports, bios |
| `mystery.py` | Template casting, clue graph, solver, clue elicitation, the board, accusations — and the **aftermath** (the town reacts; the run continues) |
| `justice.py` | **The town's ledger against you**: crime ground truth, traces, rent, shifts, framing, the constable's case, the alibi test, jail |
| `player.py` | **The playable life**: jobs, needs verbs, chat/treat, snooping, map/routine, endless REPL (`--play`) |
| `bots.py` / `validate.py` | Bot players (now with survival reflexes) over the same commands; impact metrics |
| `snapshot.py` | Lossless JSON save/load, including RNG state (resumes are bit-exact) |

Import graph stays acyclic: `core ← tuning ← (world, rumor, goals, suspicion, justice) ← sim ← mystery`.

## What it simulates

Everything from Phase 0 — needs-driven utility AI, the interaction matrix
(relationship × traits × place × role), multi-dimensional relationships with
evolving bonds, the spatial map with privacy and atmosphere, living histories,
factions and institutions — plus the Phase 0.5 systems:

- **Goals & plans** — residents carry 0–2 long-horizon goals read out of their
  history (repay a debt, win back an old flame, humiliate a rival, keep a
  secret affair alive), decomposed into steps with preconditions (*target
  present*, *after dark*, *no witnesses*). Goal urgency ramps daily and
  competes with needs in the utility AI, so plans get delayed by circumstance
  but keep pressing.
- **The crime is a real plan.** The mystery's culprit physically buys the
  means, picks the public quarrel, scouts the site after dark, and strikes —
  every step witnessable and disruptable. All foreshadowing is emergent:
  whatever bystanders actually saw leaks into the rumor net and mutates.
- **Motivated lying** — at share time an agent may *choose* to distort:
  soften (protect self/kin/friends), smear (enemies), or deflect/frame a
  third party when the fact implicates them. The culprit fabricates alibis
  and frames the red herring. Lies carry hidden `deliberate`/`liar_rid` tags,
  so the report can audit *who poisoned the well* vs. honest garbling.
- **Hearing about yourself** — a rumor reaching its own subject triggers the
  reaction pipeline: distress, attribution of who spread it (**often wrong**
  — misblame breeds new feuds), then confrontation, hot public denial, or
  withdrawal, plus standing damage as negative talk saturates the town.
- **Suspicion & counter-surveillance** — anyone with something to hide tracks
  suspicion. The same face turning up in the odd corners of their day (tail
  detection over the sighting buffer) makes them wary; wary people clam up,
  break routine, postpone covert steps, and (if cunning) seed disinformation
  about themselves. Meanwhile the constable and the curious, once they've
  heard enough, commit to **vigils** — day-long shadowing campaigns, staking
  out suspects abroad after dark. Goal urgency keeps ramping against
  suspicion, so a watched culprit delays, relocates... and eventually must
  move anyway.
- **Systemic prevention** — there is no scripted "prevented" branch. Warn the
  victim (or let gossip reach them), and the lure fails; crowd the site, and
  the culprit finds no opening; enough failed attempts and the plot collapses
  — while motive, means, and the quarrel all still happened, so the case
  stays fully reconstructable. `--prevent` just makes the town's natural
  watchers vigilant enough to do this reliably (~80%). Without it the town
  still saves itself in roughly a third of runs — through gossip.
- **The plot ladder & escalation** (`plots.py`) — plots from mundane to
  lethal on the same machinery: rumor campaigns, blackmail (cast dynamically
  once a confided secret leaks to a schemer), night sabotage (an
  *unattributed* whodunit), and harm. Plots spawn plots: a betrayal breeds a
  smear campaign, a public humiliation breeds sabotage, and a blackmail
  victim bled dry may turn killer. Mundane plots are the honest red herrings.
- **Typed, time-stamped facts & contradictions** — facts carry kind
  (sighting / alibi / clue), a comparable day+phase, and provenance
  (`heard_from`). `contradicts()` catches the same person placed in two
  places at once — the culprit's fabricated alibi mechanically clashes with
  a true night sighting. Garbled retellings can corrupt the *time* too, so
  honest error manufactures false contradictions; reconciling them is the
  game. NPCs reject better-contradicted gossip and trust the teller less.
- **Asking (pull)** — `rumor.ask_about` pulls what someone knows about a
  subject, filtered through the same lying pipeline. Asking leaves tracks:
  word can get back to the subject that someone's been asking around.

## Playing it (`--play`)

You are a newcomer lodging at the Tavern. `help` lists the verbs: `look, go,
wait, talk, ask <name> about <name|case>, follow, search, warn, spread,
casebook, board, accuse`. The mechanics you're playing against are the real
ones:

- **Clues are behavior-gated** — the store ledger exists only after the
  culprit really bought the means; testimony opens only when the case gives
  you the right questions. Pre-event, you read the emergent signals instead
  (quarrels, odd purchases, someone abroad at night).
- **The board** marks motive / means / opportunity per suspect strictly from
  facts *you hold* — including disputed marks when an alibi contradicts a
  sighting. It never peeks at ground truth.
- **Accusing early is a gamble with teeth**: name the right person before the
  strike and the watch is set and the victim warned (systemic prevention);
  name the wrong one and your standing craters, the accused hates you, and
  the real culprit goes careful.
- **Investigation is visible**: following someone can make them wary of you;
  asking around gets back to the subject. The town watches you back.

`validate.py` runs bot players (sleuth / shadow / meddler / bystander)
through the same command layer across seeds — the acceptance test that every
player verb measurably matters (sleuth roughly halves the crime rate vs. the
bystander and solves most cases; the meddler bends outcomes without ever
accusing).

## What to look for in the output

1. **THE CHRONICLE** — day-by-day notable moments, now including 👁 suspicion
   beats: vigils forming, tails noticed, spooked routine breaks, quiet warnings.
2. **THE PLOT, AS IT ACTUALLY UNFOLDED** — the culprit's own diary: each step
   performed, each night they waited while there were "eyes about," each
   refused lure.
3. **DELIBERATE DISTORTIONS** — who lied, how often, and an example of each
   liar's work, vs. the honest-error variants.
4. **GOALS & DEEDS** — what everyone was really up to, and how it went.
5. **SUSPICION** — who felt watched and what it did to them.
6. **`--bio`** — one person's whole life: ties, history, designs, what they
   believe, and what the town believes about them.

## Tuning

`python3 sim.py --dials` lists every dial. The interesting levers:

| Dial | What it does |
|---|---|
| `rumor.mutation_chance` | how fast truth rots per retelling |
| `deception.*` | how readily people soften / smear / deflect |
| `reaction.misattribute_chance` | how often the wrong person gets confronted |
| `suspicion.base_vigilance`, `constable_vigilance` | how nosy the town is |
| `suspicion.tail_places_min`, `tail_window_hours` | how detectable a tail is |
| `goals.victim_wary_facts` | how much gossip it takes to save a victim |
| `goals.urgency_ramp` | how hard goals press against caution |

`sweep.py` measures a dial's effect across seeds so balancing is empirical:

```bash
python3 sweep.py suspicion.base_vigilance 0.05,0.15,0.4 --mystery --seeds 12
```

## What is deliberately NOT here (later phases)

- No graphics — Phase 1 (isometric renderer) onward.
- No *player* character, job-as-lens for the player, or interactive Casebook —
  Phase 3. (The mystery layer proves the systems in text; the solver plays the
  "ideal investigator".)
- Player-injected rumors — Phase 5 (NPCs already inject deliberate lies; the
  player verb will reuse `rumor.inject` + `deliberate_variant`).
- One mystery template so far (The Disappearance); more — Phase 5.
- Movement is abstract (named locations + travel time; no pathfinding).

## Map to the design

- Residents / needs / relationships / history → `../DESIGN.md` §4
- Emergent stories & the director → `../DESIGN.md` §5
- Rumor propagation & misinformation → `../DESIGN.md` §6.6
- Anticipation & intervention → `../DESIGN.md` §6.7
- This phase's charter → `../PHASE-0.5.md`
