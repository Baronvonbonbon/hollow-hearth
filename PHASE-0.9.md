# Phase 0.9 — A Life in the Town (headless)

> **Status: ✅ BUILT** (all six workstreams, 2026-07-04). Play it:
> `python3 phase0/sim.py 42 --mystery --play` (endless by default; add a day
> count for a bounded run, `--job <trade>` to skip the prompt). 32 tests in
> `phase0/tests/run_tests.py`. Live-verified: an honest week (job, meals,
> rent day, dismissal-by-truancy, crime aftermath with funeral gathering and
> constable inquiry, sim running past its old horizon) and a crime spree
> (rummage → diary from a break-in → traced token → arrest →
> "THE LOCK-UP — GAME OVER" with full truth report).
> Companion to `IMPLEMENTATION.md`, following `PHASE-0.75.md`.

Decisions locked with the designer (2026-07-04):

1. **Jail = hard game over.** A correct, evidenced accusation against the
   player ends the run; the final report reveals the whole truth.
2. **Choosable jobs**, each with work hours, wages, and a distinct
   information channel — your job is your lens, not just a tax.
3. **Needs bite through perception**: an exhausted/hungry player *garbles the
   facts they witness* (the rumor-mutation machinery pointed at yourself),
   with collapse as the hard floor. No verb-gating.
4. **The culprit can frame the player** — rare, tuned, and defensible.
5. *(this message)* **No hard time limit**: `--play` runs endlessly; if the
   crime happens un-stopped the town reacts and the simulation keeps going.
6. *(this message)* **A real spatial layer**: simulated positions on a
   procedural road network, travel time, visible comings and goings — you can
   physically follow people around town, and the place feels alive.

Motivation (from the 2026-07-03 play sessions): 24/7 stakeouts were dominant
because the player never sleeps; `warn` never landed because trust had no
ladder; the player already leaks into the rumor net organically — the
symmetric half of the game wants to exist.

## Workstreams

### W1 — The spatial layer (positions, roads, routines)
- **Procedural road network**: a minimum-spanning-tree of lanes over the
  generated places (village center = the Market Square hub), built per seed.
  `TownMap` gains `roads` (adjacency), `path(a, b)` (waypoint list), and
  road-distance-based `travel_ticks`.
- **Continuous position**: every resident (player included) has a simulated
  position — at a place, or interpolated along the road path while
  travelling (`travel_from` + `travel_started` + `travel_until`). Nothing
  teleports.
- **Visibility**: `look` shows who is *here* and who is *passing nearby*
  ("Silas comes up the lane from the Mill"). New verbs:
  - `map` — an ASCII town map with places, lanes, yourself, and everyone
    you can currently see.
  - `routine <name>` — your own observed pattern of a person, reconstructed
    from *your* sightings (place by phase of day). No omniscience: you know
    what you've seen.
- **Hail fix**: someone within hailing distance (arriving/leaving/passing)
  can be talked to — they pause for you. Kills the "listed by look, but not
  here to talk to" churn.
- `follow` becomes spatial: you trail at a distance along the roads; the
  existing tail-detection loop is unchanged (they can still notice).

### W2 — Survival-lite: needs, money, lodging
- **Player needs decay** (energy, hunger; social/fun feed mood flavor).
  Recovery is explicit: `sleep [hours]` (your tavern room), `eat` (costs
  money at the tavern; a meal is also a social scene). `wait` recovers
  nothing.
- **Garbled perception**: below an energy/hunger threshold, facts you
  witness or are told may arrive *mutated* (wrong name, wrong place, wrong
  time) via the existing organic-drift machinery, flagged only by a soft
  hint ("you were dead on your feet — did you see it right?"). Your own
  casebook becomes unreliable exactly when you overreach.
- **Collapse floor**: at zero energy you drop where you stand and lose
  hours; you wake with the morning gone.
- **Rent**: due every week to the tavern keeper, collected automatically.
  Can't pay → you lose the room: sleeping rough halves recovery **and puts
  you abroad at night in the sighting record** — poverty makes you look
  suspicious to the same machinery you use on suspects.

### W3 — Jobs as lenses
- Choose a trade at game start (prompt, or `--job <name>`):
  - **barkeep** — evening shift at the Tavern; while working you passively
    overhear the room (extra rumor pulls from patrons).
  - **post clerk** — morning shift at the Post Office; letters cross your
    counter (chances to glimpse residents' affairs, and the case's motive
    letter once it exists — the legitimate version of mail-snooping).
  - **farmhand** — morning shift in the Fields; you see the lanes (extra
    sightings of everyone moving through the open ground — routine intel).
- `work` during shift hours earns the wage. Skipping shifts repeatedly gets
  you dismissed — and the rent still falls due. The job is the honest
  investigation channel; losing it pushes you toward the dishonest ones.

### W4 — Deep talk: histories, friendship, trust
- `chat <name> about <topic>` — topics: `life`, `work`, `family`, `friends`,
  `enemies`, `the past`, or another resident's name. Draws on what the sim
  already knows (traits, bonds, the living-history ledger) and drip-feeds
  the `--bio` content through conversation, gated by trust tier:
  stranger → acquaintance → friend → confidant. Deeper topics need deeper
  trust; hitting a sore topic too early costs affinity.
- `treat <name>` — stand them a drink/meal at the tavern (costs money,
  warms them measurably). The intended trust ladder: chat + treats + time →
  friend → `warn` finally lands, secrets surface, warnings are believed.
- Repeated same-day chats hit diminishing returns (no friendship grinding).

### W5 — Snooping, evidence, and the town's justice (symmetry)
- **Risky verbs**, ascending: `rummage <name>` (their midden/yard; low
  yield: a discarded letter, debt notes — or the wrapping that held *the
  means*), `read mail` (at the Post Office; medium), `break into <name>`
  (their cottage; high yield: diaries hint at covert designs, hidden means,
  letters — the culprit's house holds real evidence).
- **Caught vs. traced**: caught in the act = a witnessed fact about YOU,
  immediately in the rumor net, plus a furious owner. Unseen ≠ safe: each
  act can leave a **trace** (forced shutter, rifled drawers) discovered
  later — "someone was at my letters" — and with a smaller chance the trace
  points at you by name. Ground truth of everything you actually did is
  kept in `sim.player_crimes`.
- **The town investigates you with your own machinery**: the constable
  accumulates evidence-grade facts about the player exactly as the player
  builds a board against suspects. Enough evidence → a public confrontation:
  - Facts you truly committed → **jail. Game over.** The report prints the
    truth of the whole town, including what you got away with until then.
  - False facts (garbled gossip, or a deliberate frame) → **the alibi
    test**: the town's own sightings of you at the claimed time are weighed.
    Seen elsewhere by honest witnesses → cleared, and the accusation
    rebounds on your accuser. No alibi → wrongly jailed — still game over,
    and the report shows you were framed.
- **Framing**: once the player gets close (culprit wary of you + suspicion
  high), the culprit may — rarely, dialed — plant a lie that puts *you* near
  the site after dark, or point the constable your way. Your best defense is
  having lived visibly: witnesses, workmates, the barkeep who saw you all
  evening.

### W6 — Endless mode & the aftermath
- **No hard time limit**: `--play` defaults to endless (`days 0`); a day
  count still works for bounded runs, bots, and tests. `quit` prints the
  full report whenever you stop.
- The mystery plot gets a **relative window** (dial: `goals.plot_window_days`)
  instead of a run-horizon deadline.
- **If the crime happens, the town reacts and life goes on**: a fear ripple
  (needs, night habits), kin grieve, a funeral gathering at the churchyard,
  the constable opens their own vigil on whoever the town's rumors point at,
  gossip surges — and then the plot ladder keeps spawning new schemes, the
  player can still solve the cold case, and the world does not end.
- Market day becomes weekly in endless mode.

## New dials (groups)
- `spatial.*` — walk speed, sight radius, hail radius.
- `life.*` — player need decay multipliers, garble thresholds/chance,
  collapse floor/hours, meal price, rent amount/period, wages, shift times,
  missed-shift limit, treat cost/warmth.
- `justice.*` — rummage/mail/break-in yields, caught radii, trace and
  trace-to-player chances, constable evidence threshold, alibi sighting
  minimum, frame chance/threshold.

## Validation & tests
- Bots gain need-satisfaction reflexes (eat/sleep between investigation
  beats) so `validate.py` stays honest under survival pressure; new outcome
  metric: `jailed`.
- New tests: player needs decay & collapse; garbled witnessing under
  exhaustion; rent collection & homelessness; chat gates by trust tier;
  break-in leaves a trace that reaches the constable; jail ends the run;
  spatial: `travel_ticks` respects roads, positions interpolate, `look`
  sees passers-by; endless: sim runs past any horizon, crime aftermath
  fires, plots keep spawning.
- Existing 24 tests must keep passing (property-based; seed-sensitive
  expectations updated where the road network legitimately shifts
  trajectories).

## Exit test
Live one week in town without touching the case: hold the job, make a
friend, pay rent. Then in the same run: use the job's lens on the case,
break into the culprit's cottage for the diary, get traced, survive the
constable's confrontation on an alibi — and watch the town keep living
after the verdict, whichever way it went.
