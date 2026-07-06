# PHASE 1.1 — Weaving the Two Tracks

*Design draft for review. Follows PHASE-1 (complete) and the 2026-07-06
discovery/prevention/dismissal pass (commit d05a225). Decisions below are
**proposed, not locked** — see "Open questions" at the end.*

## The problem

Phase 1 built two excellent games that share a town but barely touch: an
**emergent psychological-thriller** (drives → threat ladder → social conviction)
and a **full life sim** (moods, venues, home/gifting, farm/craft, jobs, romance).
The playthrough batches proved both work in isolation — and proved they don't
meet:

- The **casual seed-777 run** married, mastered a trade, and built a household
  across 29 days while a stalking arc climbed to arrest, a love triangle formed,
  two residents died, and a surgery was sabotaged — *entirely offscreen*. A
  genuine "living town" strength, but the player's domestic life gave them zero
  purchase on any of it.
- The **goal-directed batch** (BATCH-PLAYED-10) had the investigator goals
  (G1/G2/G9) and the domestic goals (G3/G5/G10) come back as if from two
  different products. The mystery never asked what you'd farmed or whom you'd
  befriended; the life sim never noticed a murder was brewing next door.

Phase 1's Act-3 recast (`mystery.open_act3` → `cast_player_weight`) already
gestures at the fix — *"Attachment turns the same mechanics from puzzle into
betrayal."* Phase 1.1 makes that gesture the whole point: **your life becomes
your leverage in the mystery, and the mystery reaches into your life.**

## Design principle

> Every domestic system the player has invested in — standing, friendships, a
> trade, a household, a marriage — should be **spendable as investigative or
> defensive power**, and should be **placed at risk by the town's dark arc**.
> Neither track should be playable as if the other did not exist.

Two corollaries that keep this honest:

- **No new parallel systems.** Every seam below extends an existing hook
  (`_job_perk`, `public_accuse`, `open_act3`, `_burgle_player`, the rel graph,
  the favor loop). We are wiring, not inventing.
- **Determinism discipline, with eyes open.** The 1e/1f pillars stayed
  *player-only* so the NPC event stream was byte-identical. Phase 1.1 cannot —
  1.1b changes who gets **cast** and 1.1a lets NPCs **tip the player unprompted**,
  both of which move NPC behavior. So baselines *will* shift. That is an
  accepted cost; the guardrail moves from "byte-identical stream" to "the
  arc-reconstructability prover and victim battery still pass, and the outcome
  mix stays near 25:40:35." (See Validation.)

## What we extend (the hooks)

| Seam | Existing code it grows from |
|------|------------------------------|
| Standing as believability | `belief.public_accuse` (weight = `standing/100`); `warn` gated on `warn_standing_min`; `report` transfers facts |
| Job as a lens | `repl._job_perk` (barkeep overhear, clerk letters, deputy day-book, farmhand sightlines) |
| Friends as sources | the rel graph (`friend_trust`), `player_friend_count`, the favor loop (`justice._favors_daily`) |
| Casting your circle | `mystery.open_act3` + `cast_player_weight`; `cast_roles(player, player_weight)` |
| The crime hits your home | `justice._burgle_player`, `_maybe_frame`, tier-7 keepsake plunder (`threat`/`keepsakes`), the M3 site-sighting suspicion |
| Grief & aftermath | moods episodic memories (1c); `world.open_vacancy`; `drives` (a grudge earned) |

---

## Phase 1.1a — Your life is your investigative kit *(life → mystery)*

The smallest, most-felt milestone: mostly wiring domestic capital into the
mystery levers that already exist.

### Standing is the currency of being believed
Standing (`base_status + reputation + rumor_rep`) is earned across the whole
life sim — job mastery, favors done, festival presence, marriage, a charming
home — but today it only gates `warn` and weights `public_accuse`. Make it the
**central believability economy**:

- `report`, `accuse`, and `warn` all scale their town-belief impact by standing,
  legibly (the REPL tells you *"your word carries — folk will act on it"* vs.
  *"you're a newcomer; bring proof, not talk"*).
- A **newcomer arc**: standing is deliberately low at arrival, so early-game the
  investigator *must* build a life first to be heard — the two tracks are
  sequenced, not parallel. This reframes G1's 21-day stall (nobody would act on
  the newcomer's word) as intended difficulty with a clear ladder out of it.

### Friends are sources and vouchers
A resident who trusts the player (`trust ≥ friend_trust`, or bond friend/close)
becomes an **investigative asset**, through the existing rel graph and favor loop:

- **Unprompted tips.** A worried friend volunteers what they've seen — the
  pre-crime worry beats (just built) can be *addressed to a friend of the victim*
  who then tells the player directly, not just broadcast to the town.
- **Truthful answers.** `ask` from a trusting friend resists the lie/soften
  machinery (they level with you); a stranger still spins.
- **Vouching.** A friend backs your `report`/`accuse`, adding their standing to
  yours against the belief threshold — the social version of a corroborating
  witness.

### The household buys investigation
Coin and keepsakes (farm/job/craft output) become investigative spend, reusing
verbs that exist: `treat` loosens a reluctant tongue at the Tavern; a
well-judged `give` (1e delight) opens a witness who'd otherwise clam up; a loan
called in (the favor ledger) buys a look at a ledger or a night's watch.

**Exit criteria:** a played `--mystery` run where a high-standing, well-connected
player provably solves/prevents *faster* than a friendless newcomer on the same
seed (the sleuth-vs-newcomer analogue of sleuth-vs-bystander).

---

## Phase 1.1b — The mystery casts the people you love *(mystery → life)*

Where Act 3 already recasts toward the player's warm ties, widen and deepen it so
the crime is *personal*, and make the emotional stakes real through systems that
already exist.

### Cast your circle
`open_act3`'s `cast_player_weight` currently nudges victim/culprit toward faces
the player knows. Extend the casting to deliberately surface the highest-drama
personal configurations when the player has woven in:

- **The victim is someone you love** — spouse, courtship target, close friend.
  Prevention stops being a puzzle and becomes protecting your own.
- **The culprit is someone you trust** — a friend, a rival you underestimated,
  even (at the extreme) a spouse with a secret. Discovery carries betrayal.
- **The red herring is a loved one** — the town's suspicion falls on someone you'd
  vouch for, forcing the accuse/defend tension onto a personal axis.

The relationship graph and moods make this nearly free: grief already scales with
attachment (1e), fear memories already land on a threatened quarry (1c).

### The crime damages what you've built
A player who is the *target* of an arc already faces burglary (`_burgle_player`),
framing (`_maybe_frame`), and keepsake plunder (tier 7). Fold the rest of the
household into the escalation ladder as readable tiers of loss: a trampled
garden, a killed coop animal, a sabotaged home — each a telegraphed signal (per
the locked "full stakes, telegraphed" promise) *and* a real hit to the farm/home
economy. Losing the two tracks' separation means the threat finally has your
domestic investments as hostages.

### Your reputation is collateral
The M3 site-sighting suspicion (built d05a225) already makes a snooping player a
suspect. Tie its resolution to standing: honest folk's alibi-sightings clear you
*more readily the higher your standing* — the life you built is what saves you
from another's crime, and a friendless prowler hangs for it.

**Determinism note:** this milestone changes NPC casting → new validator
baselines. The prover must still find every cast arc reconstructable; the outcome
mix must hold.

---

## Phase 1.1c — Shared surfaces: venues & festivals as investigation

Venues (1d) and festivals are where the town's drama already surfaces in public —
the culprit's `confront` step happens "in front of everyone," a warned victim is
safe "among folk." Make gatherings a **first-class investigative and defensive
surface** for the player, not just a spirits lever:

- `join`ing a gathering becomes an act of observation: who avoids whom, who is
  conspicuously absent, whose public quarrel you witness first-hand (a stronger,
  self-witnessed clue than second-hand gossip).
- A festival is the safest place for a threatened player or a warned loved one —
  "stay among folk after dark" becomes a concrete, located choice.
- Hosting/participating builds the standing (1.1a) that makes you believed — the
  social pillar feeds the investigation pillar directly.

This is the lightest milestone: it re-labels existing venue mechanics as
mystery-relevant and adds observation payloads to `join`.

---

## Phase 1.1d — The campaign remembers your entanglement

The campaign layer (`_campaign`, `cold_cases`, `open_vacancy`) already spawns new
trouble after a case closes. Make the *next* case carry the personal residue of
the last:

- **Solving at a personal cost.** If the culprit was your friend or kin, their
  family carries a grudge — seeded straight into `drives` as grievance against the
  player, which can itself climb the threat ladder into a new arc *aimed at you*.
  The investigator's win has a tail.
- **Grief that persists.** A loved one you failed to save leaves fear/gloom
  memories (1c) that tint your play into the next chapter — the campaign is
  emotionally continuous, not a fresh reset.
- **A reputation that precedes you.** The town remembers whether your last
  accusation was grounded or baseless (standing already records it); the next
  case starts you higher or lower on the believability ladder.

**Exit criteria:** a multi-case campaign run where solving case *n* demonstrably
shapes the drives/moods/standing that case *n+1* inherits.

---

## Validation (extending the Phase 1 harness)

- **Sleuth-vs-newcomer battery** (new): same seed, a well-connected high-standing
  player vs. a friendless newcomer — assert the former reaches a correct
  belief/prevention outcome faster. The 1.1a proof.
- **Arc-reconstructability prover** (existing) must pass unchanged after 1.1b's
  recast — a personally-cast arc is still a fair, solvable arc.
- **Victim battery** (existing) extended: a player with domestic assets at risk
  (garden/coop/keepsakes/spouse) still gets telegraphed warning before any loss —
  the "full stakes, telegraphed" promise holds when the stakes are domestic.
- **Outcome mix** stays near landed:prevented:fizzled ≈ 25:40:35 despite casting
  and tip changes.
- **Determinism**: same seed → identical event-stream hash *within* 1.1 (baselines
  re-cut once at 1.1b; guarded thereafter).

## Suggested sequence

1. **1.1a** — standing/friends/household as leverage. Highest felt value, lowest
   risk (mostly wiring; player-facing; NPC stream barely moves).
2. **1.1b** — casting your circle. The emotional core; the one milestone that
   moves NPC baselines, so do it deliberately and re-cut baselines once.
3. **1.1c** — venues as investigation. Light; can slot in any time after 1.1a.
4. **1.1d** — campaign residue. Depends on 1.1a/1.1b having personal stakes to
   carry forward.

## Open questions (need a decision before build)

1. **How personal should 1.1b go?** Cap the emotional stakes at "close friend /
   rival," or allow **spouse-as-culprit / spouse-as-victim** — the highest-drama,
   highest-risk-of-feeling-cheap option? (Recommend: allow it, but rare and only
   when the relationship history genuinely supports the motive.)
2. **Is the newcomer standing-gate (1.1a) a feature or a frustration?** It makes
   early investigation deliberately hard until you build a life. Intended arc, or
   should a newcomer have *some* baseline way to be heard? (Recommend: intended,
   but give one always-available lever — walking hard evidence to the Watch House,
   which `report` already supports.)
3. **Determinism cost of 1.1b** is real (new baselines). Acceptable, or do we want
   a `--classic-casting` dial that preserves the old warmth-blind cast for
   regression runs? (Recommend: add the dial; cheap insurance.)
4. **Scope of "household as hostage" (1.1b):** all domestic assets (garden, coop,
   home, keepsakes, spouse), or start with the two that already have loss
   machinery (keepsake plunder, burglary) and grow from there? (Recommend: start
   narrow, extend once the tier-loss framing proves out.)

## BUILD STATUS

**Phase 1.1a — your life is your investigative kit — DONE** (from the design
draft; open questions still pending for 1.1b–d). Three seams wired, all
player-facing so the headless NPC stream is byte-identical:
- **Friends level with you** (`rumor.ask_about`): a resident who trusts the
  player (`trust ≥ player.friend_levels_min`) and bears the subject no grudge
  answers *truthfully* — bypassing the soften/smear/deflect machinery. Player
  only; NPC↔NPC asking unchanged.
- **Friends volunteer leads** (`justice._friend_tips`, new daily hook on a
  dedicated `stream("friendtip")`): once/day a trusting friend hands the player
  an alarming/case fact they lack — the direct answer to G1's "no way in." Dial
  `player.friend_tip_chance`.
- **Standing/vouching make `report` land** (`repl.cmd_report`): a player of
  standing (`≥ player.vouch_standing_min`), or one a present friend vouches for,
  gets the constable to act on one fewer fact, with legible feedback ("your word
  carries weight" vs. a newcomer's "bring more than talk").

Verified: 5 new tests (109 total green); validator byte-identical (sleuth 5/5,
mix 17:47:35, 0 reconstructability violations, victim battery 10/10 telegraphed);
determinism holds (headless + mystery stream hashes unchanged). Live payoff over
8 seeds — leads reaching a *connected* player's casebook vs. a *friendless* one:
**58 vs 30**, and on seed 102 (a friendless dead end, 0 leads, mirroring G1/G2)
the connected player got 6. Dials added: `friend_tip_chance` (0.34),
`friend_levels_min` (25), `vouch_standing_min` (45).

**Phase 1.1b — the mystery casts the people you love — DONE.** Open questions
ratified: spouse/partner allowed as culprit or victim but rare & motive-gated
(the casting is ledger-grievance-driven, so an intimate is only cast when a real
edge supports it); newcomer gate kept with the Watch House always working
(unchanged — `report` already files there regardless of standing); the
`--classic-casting` dial added; household-as-hostage covers **all** assets.

- **Personal casting telegraph** (`mystery._telegraph_personal`, fired after
  `open_act3`'s recast): when the recast lands the victim or culprit on someone
  the player holds dear — partner, family, close friend, an in-progress courtship
  (`attraction ≥ 0.6·propose`), or a trusted friend — the player gets a felt
  notice and a `fear`/`gloom` mood memory (1c), so attachment reads as dread
  rather than a puzzle. Strangers get nothing (the mystery stays impersonal when
  the player hasn't woven in).
- **`--classic-casting` dial** (`pacing.classic_casting`, flag in `hollow.py`):
  reproduces the pre-1.1b warmth-blind cast — `open_act3` keeps the worldgen cast
  and never recasts. Regression insurance for old baselines.
- **Household as hostage** (`threat._ravage_household`, wired into the player
  branches of `_do_trespass`/`_do_wreck`): a player who is the quarry loses real
  domestic assets as the arc climbs — tier 7 (inside the home) ransacks the
  larder; tier 8 (livelihood wrecked) tramples the garden, kills a coop beast,
  tears up crop rows, and mars home comfort. Each strand fires only for an asset
  actually held, each is telegraphed and lays a fear memory. **Deterministic (no
  threat-stream draws)** so the NPC sim and the victim battery are undisturbed.

Verified: 6 new tests (115 total green). Headless mystery + 45-day threat stream
hashes **byte-identical** to pre-1.1b (all changes player-gated). Validator
unchanged: sleuth 5/5, mix 17:47:35, 0 reconstructability violations, victim
battery 10/10 telegraphed (household losses add warnings, never deaths). Live:
personal telegraph fires 10/10 in richly-woven played runs. Dial added:
`pacing.classic_casting` (False).

**Phase 1.1c — venues as an investigation surface — DONE.** `join`ing a
gathering (`repl._read_the_room`, folded into `cmd_join`) is now an act of
reading the town, not just a spirits lever:
- **First-hand sightings**: everyone present is recorded to the player's own
  sighting buffer (feeds `routine`/`whereabouts`/alibi) — worth more than
  second-hand gossip.
- **Conspicuous absence**: a face already in the player's casebook who is
  markedly *not* at a well-attended gathering is flagged ("half the valley is
  here — but not X").
- **Visible rifts**: two attendees who are enemies/rivals (or deeply hostile)
  are read off the room ("X keeps to the far side from Y").

Player-only (a REPL command; no engine change), so nothing in the NPC sim or
determinism moved. 3 new tests (118 total green).

**Phase 1.1d — the campaign remembers your entanglement — DONE.** A case now
leaves residue on the player, wired through the drives/moods systems that carry
across campaign boundaries:
- **Solving at a personal cost** (`mystery._solve_fallout`, on conviction): the
  culprit's kin (family/partner/close friend) bear the player a real grudge —
  `solve_kin_grudge` grievance seeded into `drives` (which can itself climb the
  threat ladder into a *new arc aimed at the player*), plus an anger memory and a
  telegraphed notice ("their grief has your face on it now").
- **Naming a friend is a private grief**: if the culprit was the player's own
  friend/kin, a gloom memory and a notice mark the hollow win.
- **A lost loved one is carried** (`mystery.aftermath`): when a beloved victim
  falls, a strong `lost_love_grief` gloom memory persists on the player into the
  chapters to come — grief that isn't a clue to be filed.
- **Reputation precedes you**: already recorded — `public_accuse` banks whether
  your last accusation was grounded, and standing carries it into the next case.

Player-gated, so the headless mystery + threat stream hashes stay byte-identical.
4 new tests (122 total green). Validator unchanged (sleuth 5/5 — the accuse path
that fires the fallout is exercised — mix 17:47:35, 0 violations, victim battery
10/10). Dials added: `campaign.solve_kin_grudge` (0.4), `campaign.lost_love_grief`
(0.9).

---

## PHASE 1.1 COMPLETE

All four milestones built atop the Phase 1 engine, every change player-gated so
the headless NPC simulation and its determinism are byte-identical throughout:

| Milestone | What it wove |
|-----------|--------------|
| 1.1a | Standing/friends/household as investigative leverage — friends level with you, volunteer leads, and vouch for your word |
| 1.1b | The mystery casts the people you love (telegraphed), a `--classic-casting` regression dial, and your whole household as a hostage of the dark arc |
| 1.1c | Venues as an investigation surface — attendance, conspicuous absences, visible rifts |
| 1.1d | The campaign remembers — a solved culprit's kin bear a grudge that can grow, and grief persists into the next case |

**Totals:** 20 new tests (122 green); headless mystery + 45-day threat stream
hashes byte-identical to pre-1.1; validator unchanged across every milestone
(sleuth 5/5, outcome mix 17:47:35, 0 reconstructability violations, victim
battery 10/10 telegraphed). Commits d7c8366 (doc+1.1a), cc199b7 (1.1b), 87cd0bc
(1.1c), and this one (1.1d).

**Next candidates** (from the recommendations pass, not yet specced): the sim
track's spirits floor for solo workers and survival floor for the jobless
(S1/S2); the mystery track's procedural clue-graph variation (the big
replayability lever); or a Godot frontend consuming the event stream.
