# Phase 0.95 — The Cozy Door (headless)

> **Status: ✅ FULLY BUILT — all workstreams W1–W13** (2026-07-04).
> 51 tests green, ~300 dials. Live-verified on a 23-day endless run:
> the three-act arc, a rented-then-furnished cottage with a bearing garden,
> dismissal → new trade → **master farmhand** (rank 3), the Midsummer
> revels (seasons turning), act-3 case cast and fizzled, and — four days
> later — **case #2 cast by the campaign layer** (a Theft, new template,
> same grudge-holder). Also: worldgen now guarantees a constable (some
> seeds previously rolled lawless towns, silently breaking justice).
> Companion to `IMPLEMENTATION.md`, following `PHASE-0.9.md`.

The design north star, in the designer's words: *entice people with the
casual life simulator, then open the door to the mystery investigations when
tensions grow and after they've established attachment to their character,
the town, and the residents.*

The engine already generates the tensions the mystery casts from (debts,
soured courtships, feuds, the plot ladder). This phase builds the front half
of the funnel — reasons to live in the town before anything is wrong — and a
bridge that makes the mystery a *consequence of the life*, not a mode.

## The arc: three acts on one clock

- **Act 1 — A newcomer's year.** Pure life sim. No dark plots execute. The
  town's drama is romances, market days, debts, favors, festivals. The
  player gets a trade, a room, and (if they engage) friends.
- **Act 2 — Something is off.** The plot ladder's lower rungs wake: rumor
  campaigns, blackmail, sabotage. Petty, solvable, low-stakes mysteries
  that teach the casebook and build a reputation as someone who notices.
- **Act 3 — The mystery.** A harm plot casts — **from the player's own
  social graph**, so the victim or the culprit is someone they know.

**Acts are gated on attachment, not the calendar.** The sim measures
integration directly — friend-tier relationships, job tenure, days lived —
and the director advances the act when thresholds are crossed (with a
fallback day so an unengaged run still progresses). All dials
(`pacing.*`). Acts are enabled for `--play` (opt out with `--classic`);
headless/bot/test runs keep today's behavior.

## Workstreams

### Slice 1 (building now)

**W1 — Batch fixes** (from the 2026-07-04 playthrough findings)
- **Victims report crimes.** Anyone holding a first-hand crime fact about
  the player walks it to the Watch House within a day — conviction no
  longer depends on gossip luck.
- **Crime facts carry drama.** `drama()` treats `kind="crime"` as top-rung:
  they pressure standing, spread urgently, and alarm watchers.
- **`sleep` default capped** (~10h) — no more sleeping through the murder
  because you typed `sleep` at 10 A.M.
- **Concealed observation.** A player the culprit hasn't noticed no longer
  *blocks* covert steps (except the strike itself — you'd stop a murder in
  front of you): the scout happens, you witness it, the lurking fact lands
  (pre-event opportunity is finally reachable) — but being noticed makes
  the culprit wary. Watching is now a risk/reward choice, not a jam.
- **Spirits matter (mildly):** very low spirits add to perception-garble
  chance; status says so in words.
- Letter-glimpse dedupe; public chronicle events reach the player.

**W2 — The acts state machine** (`pacing.*` dials)
- `sim.act` (1/2/3) advanced daily by attachment gates: act 2 at
  N friend-tier ties + a minimum day (fallback day cap); act 3 likewise.
- Dark-goal execution gated: tiers 0–2 wait for act 2, harm waits for
  act 3. The mystery plan's deadline starts ticking when act 3 opens
  (`goals.plot_window_days`), not at world-gen.
- Each act change is telegraphed diegetically in the chronicle and to the
  player ("talk in the tavern has an edge to it lately").

**W3 — Cast from the player's graph**
- When act 3 opens, the mystery **re-casts** over the same motive edges,
  now weighted by the player's relationship warmth to each candidate pair
  (`pacing.cast_player_weight`) — the victim you'd grieve, or the culprit
  you'd vouch for. Solvability re-proven after recast. Without a player
  (or with `--classic`) casting is unchanged.

**W4 — Word reaches you**
- Public chronicle events (deaths, marriages, feuds, sabotage, gatherings)
  are queued to the player as "word about town" notices — the soap opera is
  legible even when you weren't in the room. Attachment needs a visible
  town.

### Slice 2 (building now)

**W5 — Favors** (the trust ladder with content)
- NPCs in trouble ask the player for help: a **loan** (their hard week is
  already in the ledger) or a **delivery** (a parcel to another resident).
  Requests arrive as notices; `favors` lists them; `lend <name>` /
  `deliver <name>` fulfil them; deadlines lapse with a relationship cost.
- Repayment rides the existing goal machinery: a helped NPC gets a
  `repay_debt` goal toward the player. Favors route the player around the
  map (organic witnessing) and unpaid social debts curdle exactly like
  everything else.

**W6 — Statements & the Watch**
- `whereabouts <name>` (post-event): take a statement about the crime
  night, minted as an **alibi fact** — the culprit's statement is a
  fabricated alibi that can mechanically contradict sightings; honest folk
  tell you where they truly were. Interrogation becomes systematic.
- `report <name>`: formally hand your held facts about a suspect to the
  constable — the honest lever between doing nothing and public
  accusation. Enough alarm and the constable opens a vigil. (Also the
  channel villains fear: it is how the town's case machinery gets fed.)

### Slice 3 (built 2026-07-04)

**W7 — A home of your own.** ✅ The dwelling ladder: tavern room → `home
rent` (your own cottage appears on the map, lanes rebuilt to reach it) →
`home buy` (the deed, no rent ever again). `furnish` (comfort improves
sleep), `garden` (plant, tend on a schedule, and a mature garden feeds you
free at your own table — or withers if neglected). And stakes: once you
have a purse and a cottage, desperate hands may turn it over in the night —
with a traceable culprit you can `report`.

**W8 — Job mastery.** ✅ Tenure ranks (— / trusted / master) with wage
multipliers and sharpened perks. Rank-3 lenses: the barkeep reads the
tavern's debt books; the post clerk becomes postmaster (the mail is theirs
at any hour, no trace); the deputy reads the constable's day-book. Three
new trades: **baker's help** (the dawn queue), **gravedigger's help** (old
ground gives up old stories — the town's buried history), **deputy**
(gated on the constable's trust). `apply <trade>` switches careers; a
dismissal closes that door for good.

**W9 — Calendar & festivals.** ✅ Four seasons (winter storms bite harder;
status shows the season); a feast every ten days named for the season —
Sowing Fair, Midsummer revels, Harvest Feast, Midwinter fire — that pulls
the whole village to the square: gossip surges, and every cottage stands
empty behind them (festivals are covert-step weather, emergently).

**W10 — Romance & household.** ✅ `court <name>` (needs warmth first, then
builds attraction) and `propose <name>` — marriage moves your spouse into
your cottage, or you into theirs (no more rent). A spouse's company
sustains spirits, and their eyes are your alibi.

**W11 — Four templates, one of them false.** ✅ The Disappearance, The
Theft (heirloom stolen, victim alive to testify, loot hidden under the
culprit's boards), The Poisoning (the victim fails on a clock — name the
dosing in time and they mend; wait and they die), and **The Departure**:
the vanished left of their own free will, every suspect is innocent, and
the resolution is a farewell letter, not a name. Template weights are
dials; `templates.force` pins one.

**W12 — The culprit endgame.** ✅ A pressed culprit (dialed suspicion)
makes moves, each at most once: burns the evidence (means gone before
your break-in), leans on the sighting witness (who is suddenly "sure of
nothing"), *befriends the investigator* (warmth, a stood drink — and a
poisoned tip pointing at the red herring), or flees in the night — bed
unslept-in, as good as a confession.

**W13 — One town, many cases.** ✅ A conviction removes the culprit to the
assizes and a newcomer arrives days later to take up the vacant trade (new
cottage, new lanes, new talk). When a case's story ends — resolved,
collapsed, or gone cold — the campaign waits out a cooldown and casts the
next one over the living town's current grudges, player-graph-weighted.
Past cases are remembered in the report.

## New dials
- `pacing.*` — acts enabled, act-2/act-3 friend thresholds, day minimums
  and fallback caps, cast player-graph weight.
- `favors.*` — request chance/day, loan amounts, delivery deadline days,
  fulfilment relationship rewards, lapse penalty.
- `justice.*` additions — victim report delay; concealment/notice chance
  for observed covert steps.

## Validation & tests
- Existing 32 tests stay green (acts default OFF outside `--play`).
- New: crime drama ranks top; a witnessed break-in convicts within ~2 days
  even when the witness is not the constable; sleep cap; acts gate dark
  execution and advance on friendship; act-3 recast is solvable and
  player-weighted; favors generate/fulfil/lapse with repayment goals;
  `whereabouts` mints alibi facts (culprit's is deliberate);
  `report` transfers facts and can trigger a vigil.
- Playtest: one run through the full arc — befriend in act 1, notice act-2
  pettiness, get an act-3 case cast from known faces, and solve it.

## Exit test (for the full phase, later slices included)
A new player spends their first hour purely living — job, favors, a
friend, a festival — and *asks for* the mystery when the tone shifts. The
case that arrives stars someone they'd treat to a drink. Losing them hurts;
catching the culprit costs something too.
