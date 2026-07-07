# PHASE 1.2 — Procedural Clue-Graph Variation

*Design draft for review. Follows PHASE-1.1 (complete). The biggest
replayability lever on the mystery track: make every case a different *shape*,
not just a different cast.*

## The problem

Every mystery in the game today is the **same graph**. `mystery.build_clues`
hand-assembles one fixed structure onto whatever cast was drawn:

```
case_opened ─┬─ bad_blood ─┬─ motive ────┐
             │             ├─ proximity ─┤
             │             └─ anomaly ────┤→ identity  (auto-converges when
             └─ means ──────────────────┘             motive+means+proximity held)
   red herrings: rh_grudge (motive, false), alibi (lead, false)
```

The claim set is always `motive / means / opportunity`; the convergence is always
"hold all three"; the red herrings are always **passive** (ignorable noise, never
a trail you must actively disprove); every clue stands on a **single** source, so
reliability never has to be weighed against a second witness. `board`, the accuse
contract (`claim_support`, `accuse`), and the sleuth bot (`_board_counts`) are all
hardwired to that triple.

The consequence, seen across the playthrough batches: once a player has solved two
or three cases, they know the shape cold — go to the store for means, tail the
suspect at night for opportunity, read a letter for motive, name them. The *cast*
varies (and 1.1b now makes it personal), but the *puzzle* does not. The mystery
is the game's namesake system and its least replayable one.

## What this delivers

A **clue-graph generator** driven by a **case profile** — a small, weighted menu
of recognizable mystery *archetypes* that vary the graph's shape, depth, the
bottleneck claim, what clinches the identity, and whether false trails must be
actively broken. Same causal substrate (motive from the ledger, means from the
store, opportunity at the site — all still real, all still emergent), different
puzzle each time.

## Invariants this must not break

The mystery layer earns its keep by being *provably fair*. Nothing below may
compromise:

1. **Solvability.** The re-cast loop in `mystery.setup` (8 tries, re-roll until
   `solve()` proves the convergence reachable from a cold start) stays the
   gatekeeper. A generated profile that isn't solvable is discarded, not shipped.
2. **Determinism.** Case generation draws only from a dedicated
   `stream("casegen")`; the headless NPC event stream stays byte-identical.
3. **The accuse contract.** Convict still needs ≥2 supported claims, prevent ≥1
   (`accuse_convict_min`/`accuse_prevent_min`) — generalized over the profile's
   claim set, not the hardcoded triple.
4. **The bot invariant.** `sleuth` must still out-solve `bystander` in the
   validator — across the profile mix, not just the textbook case (see the open
   question on teaching the bot).
5. **Regression.** A `--classic-clues` dial forces the current fixed graph
   (profile P1) so the pre-1.2 7-day baseline stays reproducible byte-for-byte
   (mirrors `--classic-casting`).

## The design

### Case profile

A `CaseProfile` is a declarative description the generator reads — not code per
case. Each profile names:

- **claim set** — which claims the case turns on (a subset/superset of
  `motive / means / opportunity`, plus new claims: `witness` (an eyewitness ID),
  `confession` (a co-conspirator or document naming the culprit), `trace` (a
  physical tie — the plundered keepsake, a dropped token)).
- **depth per claim** — 1 hop (a single clue) or 2 hops (an intermediate clue
  gates the real one), and which plot **step** unlocks it. The *bottleneck* claim
  is the one made 2-hop and gated behind a late step (the night scout, the
  co-conspirator crack).
- **corroboration** — claims flagged `needs_corroboration` require **two
  independent supporting clues** (or one of reliability ≥ `high_reliability`) to
  read as `supported`. This is where "weigh the unreliable witness" lives.
- **false trail** — `passive` (today's ignorable herring) or **`active`**: the
  herring carries a planted means+opportunity and reads as `supported` on the
  board **until** the player finds a specific `counter` clue that
  `contradicts()` it, flipping it to `disputed`. A frame you must break, not noise
  you must ignore.
- **convergence** — the requirement that unlocks `identity`. Not always "all three
  of motive/means/opportunity"; a profile may converge on `{motive, confession}`,
  `{trace, opportunity}`, `{means, witness, motive}`, etc.

### The clue-graph generator (`mystery.build_clues` → `build_clues(profile)`)

The generator walks the profile and mints `Clue`s onto the real causal facts,
placing each on a fitting job-holder (the existing `_role_holder`/`_neutral`
lens logic is unchanged — a clue still lives where a job can reach it). New `Clue`
fields:

- `corroborates: str` — the claim this clue independently supports (for
  corroboration counting; a claim can have several).
- `counter_to: str` — the cid this clue disproves (for active false trails;
  discovering it disputes the framed suspect).

`case_opened` and the template-specific spine (theft/poisoning/departure) are
unchanged. The profile shapes the *middle* of the graph.

### Generalizing the readers

- **`solve()`** already does a fixpoint over `prereqs`; it gains a
  profile-supplied **convergence target** (was hardcoded `"identity"` reachable)
  and, for `needs_corroboration` claims, asserts **≥2** independent supporting
  clues are discoverable (not just one). For `active` false trails it asserts the
  `counter_to` clue is discoverable — a frame you *cannot* break is not a fair
  case.
- **`claim_support()`** generalizes from the hardcoded triple to: count distinct
  discovered clues whose `corroborates == claim`; a claim reads `supported` when
  that count ≥ (2 if `needs_corroboration` else 1), or a single clue of
  reliability ≥ `high_reliability` is held; `disputed` when a held `counter_to`
  clue contradicts it (existing `contradicts()` path, generalized).
- **The convergence auto-add** in `_grant` (today `{motive,means,proximity} ⊆
  player_found → identity`) reads the profile's convergence set instead.
- **`board`** renders the case's actual claim set as columns (2–4 of them), still
  a compact table; an `active` frame shows the herring's row with a `≠` once
  disputed. Legible, just not always three fixed columns.
- **`_board_counts`** (the sleuth bot) reads the convergence set from the profile
  rather than the literal `("motive","means","opportunity")`.

### The v1 profile menu

Each is a recognizable archetype with a distinct graph signature. Weighted in
`tuning.templates`; the classic profile stays the plurality so the game still
*feels* familiar, with the others as spice.

| # | Profile | Graph signature | The puzzle it poses |
|---|---------|-----------------|---------------------|
| P1 | **Textbook** | today's exact graph, passive herring | the baseline; what `--classic-clues` forces |
| P2 | **Hidden opportunity** | motive+means public/shallow; opportunity 2-hop, gated behind the night scout, is the bottleneck | everyone can see *why* and *how* — you must prove *when/where* |
| P3 | **The frame** | an **active** false trail: the herring has planted means+opportunity; the real culprit's motive is the subtle thread; a `counter` clue breaks the frame | someone is being set up — clear them and find who did the setting |
| P4 | **Unreliable witness** | opportunity rests on a single low-reliability testimony; `needs_corroboration` — a second sighting or a `trace` must back it | one witness isn't enough; find the corroboration or the physical tie |
| P5 | **The confession** | convergence on `{motive, confession}`; the confession is a co-conspirator who cracks (reuses `threat._work_conspiracies` loyalty) or a document naming the culprit, reached only after motive is built | work the weak link, not the physical evidence |
| P6 | **Contested motive** | means is the spine; **two** plausible motives point at two people, one real; disambiguate via a `trace` | the physical evidence is clear; the *why* (and thus the *who*) is the hard part |

The four **templates** (disappearance / theft / poisoning / departure) stay
orthogonal — a profile shapes the trail, the template shapes the deed. The false
mystery (`departure`) gets its own compatible profiles (the trail still ends in
the letter; profiles vary how contested/corroborated the path to it is).

## Suggested milestones

1. **1.2a — the generator, P1-only, + `--classic-clues`.** Refactor
   `build_clues` to read a profile; ship *only* P1 (reproducing today's graph
   exactly) and the `classic_clues` dial. **Exit: the 7-day mystery baseline is
   byte-identical** — a pure, safe refactor with the seam in place.
2. **1.2b — corroboration + active disproof.** The two new clue mechanics and the
   `claim_support`/`solve`/`board` generalization; add P3 (frame) and P4
   (unreliable witness), the two profiles that exercise them.
3. **1.2c — teach the bot + telemetry.** Generalize the sleuth solver to
   corroborate and disprove; add the profile-coverage battery and difficulty
   telemetry to `clients/validate`. Re-establish sleuth-beats-bystander across the
   mix.
4. **1.2d — variable convergence + campaign scaling.** P5 (confession, wiring the
   co-conspirator crack) and P6 (contested motive); optional difficulty ramp so
   early campaign cases skew textbook and later ones skew hard.

## Validation (extending the harness)

- **Profile-coverage battery** (new): for every profile × N seeds, assert the
  generator yields a `solve()`-provable case within the re-cast budget (no profile
  is ever unsolvable). The generalized successor to today's single solvability
  check.
- **Difficulty telemetry** (new): mean clues-to-convergence and mean plot-steps-
  to-solvable per profile, printed by `clients/validate` — so the spread is
  visible and tunable, not guessed.
- **Sleuth-beats-bystander**, aggregated across the profile mix (the core
  impact test, now over varied shapes).
- **Determinism**: same seed → identical event-stream hash; the generator's
  `stream("casegen")` draws never perturb the town sim.
- **Reconstructability**: every shipped case is solvable from cold start (the
  invariant, now over variable convergence targets).

## State & snapshot changes

- `Clue` gains `corroborates`, `counter_to` (both default `""` → P1 unaffected).
- `Mystery` gains `profile` (name) and `convergence` (the claim requirement set);
  both snapshotted, both defaulting to the P1/textbook values on load of an old
  save.
- `tuning.templates` gains per-profile weights + `classic_clues: bool`;
  `tuning.player` gains `high_reliability` (the single-clue-suffices threshold)
  and `corroboration_min` (default 2).

## Interactions with existing systems

- **1.1b personal casting** stacks cleanly: a *frame* profile (P3) where the
  framed herring is someone the player loves, or a *confession* profile (P5) where
  the cracking co-conspirator is a friend, is the richest possible case — the
  procedural shape and the personal stakes multiply.
- **The threat co-conspirator loyalty** (`threat._work_conspiracies`) is the
  ready-made engine for P5's confession — a conspirator who cracks already emits a
  truthful trace against the principal; the profile just makes that the
  convergence clincher.
- **1.1a friend-tips / venue reads** become more valuable as the graph deepens: a
  corroborating second sighting (P4) or the absence that breaks a frame's alibi
  (P3) is exactly what a friend's tip or a gathering-read can surface.

## Open questions (decide before 1.2b)

1. **Profile count for v1** — the full six above, or start with P1–P4 (textbook,
   hidden-opportunity, frame, unreliable-witness) and defer P5/P6 to 1.2d?
   (Recommend: P1–P4 first; they cover the two new mechanics without the
   co-conspirator wiring.)
2. **Teach the bot the new mechanics, or gate the invariant?** The sleuth bot must
   still beat the bystander. Either teach it corroboration + disproof (more work,
   keeps the invariant honest across all profiles), or assert sleuth-beats-
   bystander only on the profiles the current bot can handle and treat the harder
   ones as human-only for now. (Recommend: teach it — a bot that can't solve a
   profile is a sign the profile may be unfair to a human too.)
3. **Board legibility** — does the board reveal the convergence requirement
   upfront ("this case needs motive + a witness"), or must the player infer the
   shape from what sticks? (Recommend: reveal it — the fun is in *gathering* the
   evidence, not in guessing the win condition; discovery lives in the clues, not
   the rules.)
4. **Campaign difficulty ramp** — flat-random profile choice, or scale toward
   harder profiles as the campaign's case count climbs? (Recommend: a gentle ramp
   — case #1 skews textbook to teach the shape, later cases skew hard — but make
   it a dial so it can be turned off.)

## BUILD STATUS

**Phase 1.2a — the generator seam, P1-only, + `--classic-clues` — DONE.** The
pure, byte-identical refactor that puts the profile seam in place. Per the
ratified build choices: the **full declarative `CaseProfile`** is stood up now
(all fields, inert ones included) in a **new `engine/profiles.py`**.
- `engine/profiles.py`: the `CaseProfile` dataclass (name, claims, convergence,
  build, + the `depth`/`corroborate`/`false_trail` fields declared now but not
  yet honored — 1.2b consumes them), the single `TEXTBOOK` profile, a `REGISTRY`,
  and `choose(sim, template)` (always textbook for now; respects
  `templates.classic_clues`).
- `mystery.build_clues` now dispatches to `self.profile.build(self)`; the
  original body is `_build_textbook_clues` (verbatim), so the graph is
  reproduced exactly. `setup()` picks the profile before the re-cast loop;
  `open_act3` reuses it.
- `Clue` gains `corroborates`/`counter_to` (default `""`); `Mystery` gains
  `profile`. `templates.classic_clues` dial + `--classic-clues` flag added.
- Snapshot persists the profile name and the two new Clue fields (old saves load
  as textbook / empty).

**Exit criterion met:** headless mystery + 45-day threat + 7-day stream hashes
byte-identical to pre-1.2 (`b52f0fe9…`, `02c3b436…`, `874b8abf…`). 7 new tests
(129 total green); validator unchanged (sleuth 5/5, mix 17:47:35, 0
reconstructability violations, victim battery 10/10). Dial: `templates.classic_clues`.

**Phase 1.2b — corroboration, active false trails, P2–P4 — DONE.** Built with
the recommended answers (P1–P4 first; teach the bot; board reveals convergence;
campaign ramp deferred to 1.2d). The clue graph now varies its *shape* per case.

- **Profiles** (`engine/profiles.py` metadata + `mystery.py` builders): **P2
  hidden_opportunity** (motive/means shallow, opportunity gated two hops deep
  behind a new `whereabouts` clue), **P3 frame** (an *active* false trail:
  planted means + a planted sighting make the herring look guilty until a
  `counter_to` letter disputes it), **P4 unreliable_witness** (opportunity rests
  on a low-reliability sighting that must be corroborated by a second tell).
  Weighted selection from a dedicated `stream("casegen")` so the choice never
  shifts the town sim; departure keeps its textbook trail; a `force_profile`
  dial for tests.
- **Mechanics** (all profile-driven, textbook byte-preserved): `claim_support`
  counts `corroborates` clues, requires `corroboration_min` for a `corroborate`
  claim (or one clue ≥ `high_reliability`), and disputes a supporting clue when
  its `counter_to` is held; `solve()` generalized to the profile convergence
  target + asserts corroborated claims and the frame's counter are reachable;
  the `_grant` auto-converge reads `profile.convergence`.
- **Board** reveals "This case turns on: …" plus a per-profile hint (open Q3).
- **Bot** (open Q2): `_board_counts` reads `profile.claims`; `Sleuth` accuses on
  full convergence, and on the last day only on a strict lead — never a tie with
  a framed suspect. Result: **0 wrong accusations across all four profiles**,
  sleuth still beats bystander.

New dials: `templates.w_textbook/w_hidden/w_frame/w_unreliable` + `force_profile`;
`player.high_reliability` (0.85), `corroboration_min` (2). 14 profile tests (136
total green). Validator: sleuth 5/10 correct & 0 wrong vs bystander 0/10 across
the mix, 0 reconstructability violations, mix 17:47:35, victim battery 10/10.
`--classic-clues` still reproduces the pre-1.2 baseline.

**Phase 1.2c — coverage battery + difficulty telemetry — DONE.**
`clients/validate.py` now prints a **case-profile coverage** table (every
profile × N seeds must generate a solvable case; a `!!` flag on any gap) and a
**difficulty read** — mean clues-to-convergence per profile plus the
corroboration/active-frame markers, so the spread is visible (textbook 5.0,
hidden 6.0, contested 3.0, …) and tunable.

**Phase 1.2d — the confession & contested-motive profiles + campaign ramp —
DONE.**
- **P5 confession** (`mystery._build_confession_clues`): thin physical evidence;
  convergence on `{motive, confession}`. The confession is a statement lodged
  with the post (a document), reachable by the bot's search policy and gated
  behind building motive first.
- **P6 contested_motive** (`_build_contested_motive_clues`): the means is plain,
  but two motives point two ways (a false motive planted on the herring); a
  physical `trace` parts the guilty from the merely bitter. Convergence on
  `{means, trace}`.
- New claim types `confession`/`trace` flow through the generic readers;
  `accuse()` now weighs the **profile's** claim set (motive/confession for P5),
  not the fixed triple — textbook unchanged.
- **Campaign difficulty ramp** (`profiles.choose` + `templates.difficulty_ramp`
  / `ramp_cases`): a town's first case draws only the gentle profiles; the hard
  half (frame/unreliable/confession/contested) fades in by ~case 3. Dial-off
  opens the full menu immediately.
- Bot hardened: the last-day accusation now needs a strict lead of ≥2 supported
  claims (a lone emergent motive never convicts) → **0 wrong accusations across
  all six profiles**.

New dials: `templates.w_confession`/`w_contested`, `difficulty_ramp`,
`ramp_cases`. 13 new tests (142 total green). Validator: all six profiles
solvable 12/12, sleuth 5/5 beats bystander with 0 wrong, 0 reconstructability
violations, mix 17:47:35, victim battery 10/10.

---

## PHASE 1.2 COMPLETE

Six case profiles over a weighted, difficulty-ramped menu, each a distinct
puzzle over the same emergent causal facts:

| # | Profile | The puzzle |
|---|---------|-----------|
| P1 | textbook | build motive + means + opportunity |
| P2 | hidden_opportunity | opportunity is the wall, two hops deep |
| P3 | frame | an innocent is set up — disprove the frame |
| P4 | unreliable_witness | one witness isn't enough — corroborate |
| P5 | confession | thin evidence — build motive, get the confession |
| P6 | contested_motive | two motives, one trace to part them |

**Totals:** 4 milestones (1.2a seam → 1.2b corroboration/disproof/P2–P4 → 1.2c
coverage+telemetry → 1.2d P5/P6+ramp); 34 new tests (142 green); every profile
provably solvable; sleuth beats bystander across the mix with zero wrong
accusations; `--classic-clues` reproduces the pre-1.2 baseline byte-for-byte.
Commits 930de67, 893fa1f, 2521505.
