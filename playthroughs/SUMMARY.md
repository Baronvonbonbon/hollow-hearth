# Hollow Hearth — Casual Life-Sim Playthrough (seed 777, 29 days)
*A single `--play` session driven live via the fifo harness (`casual.fifo`/`casual.log`), Phase 1 build.
No `--mystery` flag — this run leans entirely on the always-on emergent life-sim/threat systems
(`drives.py`/`threat.py`/`belief.py`/`director.py`) rather than a scripted `mystery.py` case.
Full transcript: `casual.log`.*

## The brief
Play as an ordinary resident — not an investigator — and see how far the slice-of-life
systems (home, farm, craft, romance, venues, job) carry a purely domestic playthrough,
while the town's own emergent drama plays out in the background, observed only as a
bystander would observe it.

## Who we played
**Rue Vessel**, newcomer, started as a farmhand lodging at the Tavern, seed 777.

## The arc, day by day (abridged)
- **D1** — arrive, take the farmhand shift, rent the empty cottage (£12/wk), plant a garden.
- **D2–D7** — daily rhythm forms: sleep, eat, work, tend garden, socialize at the Tavern.
  Garden neglected once, **goes over to weeds and is lost** — replanted, learned to tend it
  every day. First **cards night** (venue event) played, first two **favor** parcels
  delivered (Winifred S. → Edith, Winifred S. → Nan).
- **D8** — **rent missed** for the first time (spent down to £1.5 after eating scraps);
  the arrears are paid off next shift without lasting damage.
- **D9–D14** — garden matures (free meals from D9), first **turnip row** planted and sold
  at market (£5/turnip), cottage **furnished to 2/3 comfort**, first **Sowing Fair**
  festival, first **dance** (joined, big spirits boost), started **courting Hattie Rooke**
  (postman, met at the Tavern). Missed rent a second time (arrears cleared same day).
  **Decorated** the cottage (charm 1/5).
- **D15–D20** — seasons turn **spring → summer**; barley/herbs replace turnips as the
  plantable row; job promotion to **trusted**, then **master farmhand**; bought a **hen**
  for the coop, cooked **bread** and **omelette**; crafted and gave a **posy** to Hattie R.
  (politely declined — "not quite to their taste"); **Midsummer revels**, a second dance,
  more courting and treating.
- **D21–D26** — lent Edith £10.2 on request (favor), kept courting/treating Hattie R.
  whenever their paths crossed; two more festival/venue nights (choir, cards).
- **D27** — **Hattie R. accepts the proposal.** "Rue and Hattie R. are to be married! The
  whole valley will drink to it."
- **D28–D29** — a quiet married Sunday/Monday: garden tended, hen fed, rent paid, season
  turns **summer → autumn**. Ended here — job mastered, household established, married —
  a clean "happily ever after" stopping point. Final: £26.7, standing 34, master
  farmhand, cottage (comfort 2/3, charm 1/5), 1 hen, a barley row 3 days from ripening.

## What was going on behind the scenes (never investigated, only witnessed)
The emergent threat/social-justice system ran the whole time, generating real,
independently-resolving drama with no scripted mystery driving it:
- **Lottie Coombe** died of illness (D4).
- **Mabel** (the tavern keeper) developed a stalking fixation on **Hattie W.** — climbed
  to loitering/asking-after-routine, was **bound over and watched** by the constable
  (D18: "the menace is checked before it could come to its worst"), relapsed, and was
  **taken to the assizes** the morning of D27 — hours before Rue's own proposal to
  Hattie R. that afternoon.
- Unbeknownst to the player, **Mabel was simultaneously courting Hattie R.** (an
  NPC-initiated romance, D20) — a real love triangle running in parallel with the
  player's own courtship, resolved only because Mabel was arrested first.
- **Hattie R. herself** was carrying a low-grade grudge/threat arc against **Alden Pike**
  (public quarrels, denials) that never escalated past tier ~4 and fizzled when Alden
  died of old age (D19) — a reminder every resident runs the same drive/threat model,
  not just designated "culprits."
- **Alden Pike** died (D19); his **£105.9 estate passed to Florence**. Florence's own
  **Surgery was wrecked in the night** by an unseen hand shortly after (D19), and
  **Florence herself died** two days later (D21) — that thread went cold and was never
  solved ("the trail has gone cold; the town speaks of it only in low voices now").
- **Cornelius** was seen buying "an odd" iron cudgel at the store (D13) — a threat-ladder
  tell that never escalated further in the window played.
- A **Winifred S./Cornelius** fixation was still **active** at game's end.
- The three-act pacing director advanced the town from cozy (Act 1) to "old grudges
  finding their voices" (Act 2, ~D7) to "something has curdled in the valley" (Act 3, ~D11).
- Final threat-weather tally (`quit` report): **19 fixations formed**, director amplified
  **11**, **10** reached tier ≥4, **6** reached tier ≥6, **4** reached tier ≥8, **2 struck**;
  outcomes — 1 prevented, 1 removed (Mabel), 2 struck, 1 vented.

This is good evidence the Phase 1 pivot (emergent psychological arcs replacing the scripted
mystery) delivers real, varied, self-resolving drama even when the player never engages
with it directly — a genuine improvement over the old 10-game batch's "zero crimes
completed" finding.

## Life-sim systems exercised
- **Home ladder**: lodger's room → rented cottage → furnish (reached 2/3) → decorate
  (reached 1/5). Missed rent twice; both times recovered via `pay rent` without lasting
  penalty beyond a rough night.
- **Farm/garden**: free-food garden patch (lost once to neglect, replanted, tended
  correctly thereafter), rotating seasonal crop rows (turnips in spring; barley in
  summer), a hen coop (fed daily, eggs collected), cooking (bread, omelette) and
  crafting (posy), selling surplus at market.
- **Favors**: 4 parcel deliveries (all completed — 3 via "leave at their door" when the
  target was out, 1 in person) and 1 loan-on-request; none were missed or penalized.
- **Venues/festivals**: 2 Sowing/Midsummer fairs, 2 dances (joined both — the single
  best spirits recovery found), 2 cards nights (joined both — modest coin swings, solid
  spirits), 1 choir gathering (joined).
- **Romance**: courting from first meeting to proposal took roughly 19 days and ~9
  successful court actions plus 3 treats and 1 (rejected) gift — resolved in marriage.
- **Job**: farmhand progressed novice → trusted → master, each tier lifting wages.

## Rough edges / findings worth fixing
1. **`go cottage` resolves to the wrong home.** Typing "go cottage" sent the player to
   *Josiah Fenwick's* cottage ("not welcome inside") instead of their own; `go home`
   works correctly. The generic noun apparently matches the first cottage in a list
   rather than resolving to the player's own dwelling.
2. **Spirits/fun has no slack for a working player.** Unlike energy and hunger (which get
   a friendlier player-only decay multiplier, `energy_decay_mult`/`hunger_decay_mult`),
   fun/social decay at the full NPC rate — and passive `wait` at a lively venue
   (+0.05/hr) barely outpaces that decay (~0.054/hr). The "worn down — memory for detail
   suffers" flag was active more often than not across the 29 days, despite deliberate,
   frequent socializing. Only venue *events* (dance/cards/choir `join`) and `treat`
   reliably moved the needle. A farmhand who works alone in the fields all morning has
   no way to offset that time's fun decay at all.
3. **Garden neglect is all-or-nothing.** Missing a day or two of `garden` after the
   first planting reverted the whole 4-day investment to weeds with no intermediate
   warning beyond the original planting-time hint ("tend it every day or two") — easy to
   lose track of during a busy in-game week.
4. **Hunger crashes to 0% routinely after normal sleep.** Multiple mornings woke at
   0–16% hunger after an ordinary 7–10h sleep, and once forced a "scraps and charity"
   meal (worse recovery, at 0% money). The eat-before-bed / eat-on-waking margin feels
   tight for anyone not deliberately over-eating.
5. **Stale copy on missed rent.** The eviction message ("the tavern room is let to
   another") still names the *lodger's room* even after the player had upgraded to the
   rented cottage — cosmetic, but breaks immersion for anyone who's moved up the home
   ladder.
6. **`court` gives no signal when it's a no-op.** Repeated `court` attempts on the same
   person within the 20h cooldown return the identical flavor line whether or not any
   attraction/affinity was actually granted — it's easy to think courting is progressing
   every time you talk, when many attempts (chasing someone who leaves quickly) are
   silently wasted.
7. **`lend <name>` has no "leave it" fallback**, unlike `deliver`. Cash favors require
   physically catching the person, with no door-side option if they're out.
8. **Festivals have no food.** Even during a square-wide fair (Sowing Fair, Midsummer),
   `eat` still redirects to "the Tavern — or a garden of your own"; had to leave the
   festival to eat at home.
9. **Gift taste-matching has no in-game hint.** Giving a posy of wildflowers to a
   greedy/lazy character was declined as "not quite to their taste" — a nice depth
   mechanic, but there's no way to learn a person's preferences short of trial and error.

## What worked well
- The **attachment/courtship arc** (chat → treat → court → propose → marriage) is a
  satisfying, legible progression with real stakes (a rival NPC courting the same
  person, resolved by an unrelated justice-system event) — genuinely emergent romance,
  not scripted.
- **Job mastery** (novice → trusted → master) gives a clean, visible sense of progress
  tied to ordinary repeated play.
- **Venue events** (dance, cards, choir) are the standout spirits/fun lever and worth
  actively seeking out — far more effective than passively waiting.
- The **emergent threat/belief system** produced a full, varied, self-resolving arc
  (loitering → bound-over → relapse → arrest) entirely offscreen from a non-investigating
  player, plus two natural deaths and an inheritance — proof the Phase 1 pivot delivers
  a living town even when nobody plays detective.
- **Favors** (delivery/loan) integrate cleanly into a normal daily routine and reliably
  build goodwill without needing special handling.

## Cleanup note
All prior playthrough logs/notes (`g1`–`g10a`, their `.log`/`.notes.md`/`.fifo`/`.pid`/
`.holder`/`.off` files) and the previous `SUMMARY.md` were deleted at the start of this
session per request. `drive.py` and `launch.sh` (the harness tooling) were kept. This
session's raw transcript is `casual.log`.
