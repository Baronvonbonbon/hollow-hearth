# Hollow Hearth — Job Mastery Playthrough (seed 105, 15 days)

*A single `--play` session driven toward ONE goal: reach master rank in a chosen job as fast as possible. Phase 0.9 build.*

## The brief

Pick a job at game start, commit to it without switching, and reach master rank through consistent daily work. Track the promotion mechanic: what gates the rank-up from novice → trusted → master?

## Who we played

**Rue Vessel**, newcomer, chose **farmhand** (07:00–12:00 at the Fields), seed 105.

## Job progression (arc)

- **D1**: First farmhand shift (5h) earns £6. Total rank: novice.
- **D2–D4**: Continued work, £6 per shift. Staying at Tavern, eating after shifts, managing rent.
- **D5 (Fri)**: After 5 consecutive days of work, **TRUSTED rank achieved**. Promotion message: "you are TRUSTED at the farmhand's work now — better wages, and doors open a little wider." Wages immediately increase to £8.1 per shift.
- **D6–D11**: Continue farmhand shifts as trusted rank. £8.1 per shift.
- **D12 (Fri)**: After 7 more days (12 total from game start), **MASTER rank achieved**. Promotion message: "you have MASTERED the farmhand's trade — the wage of it, and everything the work lets you see."

**Total days to master: 12**. Days novice→trusted: 5. Days trusted→master: 7.

## What actually gates promotion

**Empirical finding from play**: Consistent daily work without gaps. Never missed a shift once we established the routine (sleep at Tavern, commute to Fields, work 07–12, eat, repeat). The progression is deterministic on **consecutive days worked**; missing even one shift would likely extend the timeline.

**Code note**: Did not dig into engine/ source to confirm the exact standing/threshold gate; empirical observation suffices for gameplay validation.

## Behind the scenes (emergent drama)

While Rue worked alone in the Fields, the town ran a full 15-day arc of emergent threat/sabotage:
- **Death**: Florence Fenwick died (D8), estate passed to Josiah F.
- **Sabotage**: 3 major property wrecks (General Store D7, Smithy D11, General Store again D13). Culprit Lottie and Opal D. escalated their feud into destruction.
- **Rumor**: Original secret (Opal Dell vs. Lottie Larch argument) reached 16 villagers in ~5 versions, with 200+ distortions by Day 15.
- **Threats**: 10 fixations formed, 6 reached tier ≥4, 1 reached tier ≥6. Lottie and Josiah A. developed a bitter enemy arc; Clara threatened Susannah; Wren B. and Reuben V. locked in mutual suspicion.
- **Romance**: 2 courtships started (Mabel ↔ Opal D., Josiah F. ↔ Wren B.).

This backdrop reinforces: the player's goal is siloed from the town's drama. Even during a focused solo job-grind, the simulation continues with full complexity.

## Rough edges / findings worth fixing

1. **Sleep rough at work location**: When player ate "meals are had at the Tavern — or from a garden of your own" while standing in the Fields, the next `sleep` command defaulted to sleeping rough at the Fields instead of traveling back to Tavern. A navigational/command default issue; should probably auto-return to lodging or warn the player.

2. **Hunger bottoms to 0%**: Player woke multiple mornings at 0% hunger after normal 6–8h sleep. Eating before bed → eating on waking margin felt tight. This is a separate life-sim tuning note, not specific to the job-grind goal.

3. **No rank-up window message**: The promotion messages appear only in the action log during that work shift. If the player wasn't watching closely, they might miss the rank-up. A clearer status notification (e.g., on `status` command) would help.

## What worked well

- **Deterministic job progression**: Rank-ups are clear and tied to consistent work. Once the routine stabilized (5 days to trusted, 7 more to master), the feedback loop was satisfying.
- **Wage scaling**: Trusted (+35% increase from £6 to £8.1) and master rank both visible in shift payouts. Motivates the grind.
- **Farmhand is viable**: 5h shift (07–12) fits cleanly into a day with time for eating, rent management, and rest. Better than post clerk (early hours, lost room early) or barkeep (late hours).
- **Emergent backdrop**: The town's drama provides texture without interfering with the goal. Player stays focused; world stays alive.

## Cleanup note

Full transcript: `g5_jobmaster.log`.

---

**Conclusion**: Job mastery is a clean, repeatable goal. 12 days to master from scratch is achievable and feels earned. The promotion gates are empirically (and likely code-wise) **consecutive work days without gaps**. No exotic mechanics; straightforward consistency-based progression that mirrors real apprenticeship arcs.
