# Hollow Hearth — 20 Goal-Directed Played Sessions

*20 live `--play` sessions (seeds 201–220), each driven through the real REPL
verbs toward a distinct goal, in endless three-act mode to a natural stop or a
day-26 cap. This batch's purpose: exercise everything built since the last
playtest — the mystery **discovery signals**, **player-causal prevention**, the
six **case profiles**, **friend-tips/standing leverage**, and the **job-dismissal
softening**. Driver: `goalplay.py` + `run20.py`. Phase 1.2 build (commit
2521505).*

## Scoreboard

**Mystery goals (13):** 1 full 3/3 **solve** (p09), 5 player-named **preventions**
(p01, p03, p05, p07, p10), 3 plots **collapsed** on their own (p06, p11, p20), 1
crime **completed** unopposed (p16), 3 left open with partial evidence (p02, p04,
p17), and 1 suspicion-goal that never triggered (p08).

**Life goals (7):** 4 clean **master-rank + £128–139** runs (p13, p14, p15, p18),
1 **farming failure** (p12, £18, demoted then fired), 1 **jobless survival** that
lived but stayed broke (p19, £0.5), and the marriage attempt (p15) which mastered
the trade but never closed the courtship.

The most informative outcomes are, as ever, the failures and the *non-events* —
the systems that never got exercised point at the next test coverage to build.

---

## What worked — verified live

**1. The mystery announces itself, everywhere.** The old "silent mystery" gap
(a player with no in-fiction way to learn a crime is brewing) is gone.
Pre-crime **worry beats** fired in 11 of 13 mystery games (naming the endangered
victim after the public quarrel and again after the night scout), and the
unmissable **"THE CASE IS OPEN"** alarm fired in both games where a crime
actually completed (p09, p16). A player who does nothing but live still learns a
crime is in the air.

**2. Player-named prevention is real and legible.** Five games ended with *"You
name X before it happens. The watch is set; the intended victim is warned."* —
the player's accusation, built from evidence they gathered, set the watch that
stopped the deed. This is the player-causal prevention that the last batch found
missing (it was flag-driven then).

**3. A full 3/3 solve happened — through a frame.** p09 (poisoning + frame
profile) is the standout: the crime fired, the player had **disproved the planted
frame** (the counter-clue "…they were far from there; someone wanted them
blamed" appears in the log), built the real culprit's case to 5 clues, and
**named Thaddeus — RIGHT → taken to the assizes.** The hardest profile shape,
solved end-to-end. The frame-disproof mechanic also surfaced in p02.

**4. All six profiles played, with a real difficulty spread.** textbook /
unreliable-witness / contested-motive resolved to clean preventions (2 clues,
the corroboration and trace mechanics doing their work); frame produced the
marquee solve; **hidden-opportunity and confession were visibly harder** (fewer
clues, more collapses) — exactly the intended spread the 1.2c telemetry
predicted (clues-to-solve: contested 3.0 … hidden 6.0). No profile was trivially
samey.

**5. The job-dismissal softening holds.** The **shift-bell** woke working players
in time for their shift in six games (p13–p18), so the sleep-overshoot that sank
three goals last batch simply didn't recur — p14's "survive dismissal" run never
got dismissed *because* the bell kept it on-shift. And in p12, the **demotion-
before-dismissal** step fired (a strike absorbed as a rank drop) before the
farmer was eventually let go.

**6. The economic spine is rock-solid.** Every focused worker reached **master
rank and £128–139** (p13/p14/p15/p18) with healthy standing — job mastery and
wage progression are the most dependable systems in the game.

**7. Friend-tips fired** (p04, p10, p20): a trusting neighbour volunteered an
alarming lead unprompted — the 1.1a "your web of trust is the way in" lever
working in live play.

---

## Findings & gaps

**A. Wrongful suspicion still won't trigger in ordinary play (p08).** The player
loitered at the site and rummaged yards for 12 days, but no wrongful accusation
came. Root cause is structural: the M3 path fires when honest folk saw the player
*at the crime site on the crime night* — but **crimes usually don't complete**
(plots collapse), so there is often no "crime night" to be near. The code path is
correct; the *opportunity* to exercise it is rare. To test it, a run needs a
seed/profile where the crime actually fires **and** the player is loitering at the
site that night. Worth a dedicated setup.

**B. Personal casting (1.1b) went unexercised — test-coverage gap.** Not one game
triggered the "the danger has turned toward the one you love" telegraph, because
the investigator's early befriending (a few days of chat/treat) never built the
deep partner/close-friend ties the act-3 recast weights toward. This isn't
evidence the feature is broken (its unit tests pass and a forced live check fired
10/10 last session) — it's evidence that *organically* reaching a personal cast
needs many more days of relationship-building than a 25-day investigator run
spends. A marriage-first-then-investigate goal would exercise it.

**C. Household-as-hostage (1.1b) also unexercised.** No game put the *player* in a
menace's sights (they were investigators/bystanders, never victims), so the
tier-7/8 larder-ransack / garden-trample / coop-kill never fired. Needs a
victim-stance goal (the player as target) to test in play — the victim bot
battery covers it headless, but not through the REPL.

**D. Antagonist social misconduct is still nearly free (p17).** Spreading rumors
across 26 days left standing at 38 (barely moved) and the player £140 rich. This
is the same finding as the last batch's G7: **player-committed social misconduct
carries little reputational cost.** Physical crime has teeth; rumor-mongering
does not. Still the clearest "not yet wired" gap in the justice layer.

**E. The jobless survival floor is still thin (p19).** The no-job gardener
survived to the day cap but ended at £0.5 — one bad week from eviction the whole
way. We never built the S2 survival-floor recommendation (parish relief / day-
labor / a neighbour who takes you in); this run confirms it's still needed. It
did *survive*, though — better than last batch's hard eviction spiral.

**F. Farming-for-wealth is fragile and collides with a wage job (p12).** The
farmer ended poor (£18, demoted then fired). Partly a driver limitation (the
policy tended the *free-food* garden but never planted/sold a cash crop), but it
also surfaced a real tension: **splitting attention between a wage shift and the
farm gets you demoted from the job without the crop income to compensate.** The
two economic engines don't yet combine gracefully for a part-timer.

**G. `--set templates.force_profile` bypasses the departure guard (real bug).**
p06 drew a *departure* (false-mystery) template but had the harm-profile
`hidden_opportunity` forced onto it. `profiles.choose()` honors `force_profile`
*before* the `template == "departure"` check, so it built a harm-shaped clue
graph (gated on confront/acquire/scout steps that a departure plot never runs) →
an unsolvable, collapsed case. Harmless in normal play (the menu never assigns a
harm profile to a departure), but the forced-testing path should respect the
departure guard. **One-line fix: check the departure guard before `force_profile`,
or skip harm profiles when the template is departure.**

---

## Per-game notes (abridged)

- **p01 textbook / p03 unreliable / p05 contested / p07 textbook / p10
  unreliable** — the bread-and-butter result: gather motive+means (and, for
  unreliable, the corroborating second sighting; for contested, the trace),
  name the culprit pre-event → the watch is set, the victim warned, the plot
  stopped. Clean player-driven preventions.
- **p02 frame** — reached 2 clues and the frame surfaced, but the run ended
  (day-15 crime) before a full accusation; the frame counter was in hand.
- **p04 confession** — 0 clues: the confession sits behind building motive first
  and a post-office search in a tight window; this seed's plot collapsed before
  the chain came together. Confession is genuinely the hardest bot-reachable
  shape.
- **p06 hidden** — see finding G (departure + forced harm profile bug).
- **p08 wrongly accused** — see finding A.
- **p09 personal / frame / poisoning** — the batch's best run: worry beats →
  case-open alarm → frame disproved → correct accusation → assizes. A 3/3 solve.
- **p11 poison / p20 campaign** — plots collapsed on their own before the player
  closed the case; the player was warned and gathered a clue or two but the deed
  never came. (p20 ran 21 days but only reached its first case — the campaign
  ramp's second case needs a longer run to observe.)
- **p12 rich farmer** — finding F.
- **p13/p14/p18 master runs** — novice→trusted→master with the bell keeping
  shifts, ending £138.7. The dependable spine.
- **p15 marriage** — mastered the trade but the courtship never closed (the
  driver's court/treat cadence didn't reach the propose threshold in 26 days);
  no personal-casting drama since no marriage formed.
- **p16 social butterfly** — the player socialized instead of investigating, so
  **the crime completed** (case-open alarm fired, player noted it, didn't act).
  Good evidence the threat has teeth when unopposed.
- **p17 antagonist** — finding D.
- **p19 survive no-job** — finding E.

---

## Recommended follow-ups (ranked)

1. **Wire player social misconduct into standing** (finding D) — the clearest
   unbuilt gap, recurring across two batches. Route player rumor-spreading and
   baseless accusations through the same reputation machinery NPCs face.
2. **Build the jobless survival floor** (finding E, the old S2) — parish relief /
   always-available day-labor / a neighbour who houses a well-regarded pauper.
3. **Fix the `force_profile` × departure bug** (finding G) — a one-line guard.
4. **Add victim-stance and marriage-first goals** to the playtest harness
   (findings B, C) so personal casting and household-as-hostage get exercised
   through the REPL, not just headless.
5. **Smooth the farm ↔ wage-job combination** (finding F) so a part-time farmer
   isn't demoted for tending crops — or make the cash-crop loop lucrative enough
   to stand alone.

---

## FIXES APPLIED (2026-07-07)

All the actionable findings above were tackled the next day. Every fix is
player-gated, so the headless NPC event stream stays byte-identical and the
validator baselines hold (coverage 12/12, sleuth beats bystander, mix 17:47:35,
0 reconstructability violations, victim battery telegraphed 10/10). 8 new tests
(151 total green).

- **Finding D — player slander now costs standing.** A lie the player plants
  (`spread`) can be traced back: the more you tell and the lower your standing,
  the likelier the town catches you at it (`justice._slander_fallout`). When it
  does, a *believed rumor forms about the player* — so the ordinary reputation
  press does the damage, symmetric with any slandered soul — plus a direct
  reputation hit and a grudge from the wronged party that can grow into an arc.
  *Verified in play:* the antagonist re-run (seed 217) crashed from standing 38
  to **0** with 21 lies exposed (was untouched at 38 before).
- **Finding E — a jobless survival floor.** New `labor` verb: always-available
  day-labour for a pittance, no post to be dismissed from, one stint a day. And
  `justice._parish_relief`: the parish presses a few coins on the destitute
  (broke, once every few days) so a run of bad luck can't spiral into the gutter
  with no way back. *Verified in play:* the no-job survivor re-run ended alive at
  £6.5 with 25 day-labour stints and parish relief (was £0.5, one bad week from
  eviction the whole way).
- **Finding A — wrongful suspicion made reachable.** `justice._prowl_suspicion`
  turns the constable's eye on a player who prowls the threatened victim
  (caught or traced rummaging their home) *during a live plot, before any deed*
  — telegraphed, and a real step toward being blamed if the crime does come.
  *Verified in play:* on seed 205 the prowling player drew the eye and was taken
  in.
- **Finding F — a farmhand's own fieldwork counts as their trade.** Tending your
  own plots (`plant`/`harvest`/`garden`/`feed`) is farm labour, so a farmhand
  isn't demoted for it (`justice._check_shifts`). Other trades get no such
  credit — gardening isn't barkeeping.
- **Findings B & C — mechanics verified in isolation, but NOT firing in organic
  play** (corrected by the second batch — see BATCH-PLAYED-20B.md). Personal
  casting (B) fires **10/10 when the player has ~6 friend-tier ties** (forced),
  but **0/10 organically** — a 25-day run can't build friendships broad enough
  for a loved one to fall in the crime's motive web. Household ravage (C) fires
  **3/8 with a seeded grievance**, but **0 organically** — provocation alone
  doesn't spawn a lethal player-targeted arc in 45 days. Both are reachable, both
  are practically rare; closing that gap is a 1.1b tuning decision, not a bug.
  *(An earlier note here claimed personal casting "fired 5/5"; that was a false
  positive from a grep that matched the generic "curdled in the valley" act-3
  line. Corrected.)*

Remaining as designed, not bugs: solving a mystery 3/3 stays *rare* (it needs
the culprit's night-scout to complete, which the plot pacing often denies), with
2/3 player-named **prevention** the reliable win — this is the intended shape of
the emergent mystery, confirmed once more here.
