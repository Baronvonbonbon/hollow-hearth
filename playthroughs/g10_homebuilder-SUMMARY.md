# G10: Build the Best Home (seed 110, 25 days)

*A --play session driven live toward maxing out the home ladder: room → rented cottage → owned outright → furnished → decorated.*

## The Brief

Play as a newcomer with one goal: climb the economic ladder to build the finest home possible. Start lodging at the Tavern (£8/week rent), save for a cottage (£12/week), then for purchasing it (£120), and finally maximize comfort and charm through furnishing and decorating.

## Who We Played

**Rue Vessel**, newcomer, seed 110.

## The Arc, Day by Day

### Days 1–7: Get the Cottage

- **D1 Mon**: Pick barkeep (17:00–22:00, steady £6-8 per shift). Start £20, rent £8 due in 7 days.
- **D2 Tue**: First work shift, earn £6; now £26.
- **D3–D7 Wed–Sun**: Consistent shifts; average earning £8/shift (promoted to "trusted barkeep" by Day 6, wages improve). Accumulate to £56.3 by end of D7.
- **D7 Sun evening**: Pay rent (£8) and **rent the cottage** (£12/week). First rung of the home ladder climbed. Remaining: £35.3.

**Cost of cottage rent**: £12/week.

### Days 8–16: Attempt to Save for Purchase (FAILURE)

Goal: earn £120 to buy the cottage outright, leaving £35.3 → need £84.7 more.

- **D8–D12 Mon–Fri**: Continue barkeep shifts. Earn ~£8/shift × 5 shifts/week = ~£40/week net (after rent £12/week = £28/week gain).
- **D12 Fri**: Hit £56.3, check "home buy" — costs £120; I need £63.7 more.
- **D13–D16 Sat–Tue**: Continue shifts, but **timing breaks down**. Multiple missed shifts due to poor sleep/work scheduling (sleeping 8h after a shift puts next day's 17:00 shift out of reach).
- **D16 Tue**: **Dismissed from barkeep post** for missing 3 shifts. Standing drops to 26. Left with £38.3.

### Days 17–25: Job Churn & Collapse

- **D17 Wed**: Switch to farmhand (07:00–12:00). Again struggle with timing; miss shifts.
- **D20 Sat**: **Dismissed from farmhand** after 3 missed shifts. Standing now 15. Down to £29.3.
- **D21 Sun**: Switch to post clerk (08:00–12:00). One more timing disaster loop.
- **D25 Thu**: **Dismissed from post clerk** after 3 missed shifts. Broke (£11.3), standing 15, rent due in 4 days (impossible to pay).
- **D25 Thu morning**: Planted a garden at the cottage (4-day maturation) as a last-ditch effort to generate subsistence income; quit.

## Final State

- **Home tier**: Rented cottage (not owned; furnish/decorate impossible without funds).
- **Days played**: 25.
- **Total £ spent on housing**: £8 (tavern room, 1 week) + £12×3 weeks = £44 on rent. Still owe £12 for current week (unpaid).
- **Progress**: ✓ Rented cottage, ✗ Did not buy, ✗ Did not furnish or decorate.

## Behind-the-Scenes Drama (Observed)

- Opal Vane died (D3).
- General Store was sabotaged/wrecked (D21, Josiah Y. ruined for weeks).
- Lottie and Thaddeus started courting (D9) and engaged to marry (D24).
- Silas Vane built a strong reputation for wrongdoing over 25 days; village became suspicious (rumor reached 17 NPCs in distorted form).
- Multiple loan/debt cycles among NPCs; economic activity remained robust throughout.

## What Went Wrong

1. **Job dismissal threshold is brutal (3 missed shifts)**: Once work timing breaks even once, recovery is nearly impossible. Each missed shift is weighted equally, and there's no grace period or retraining.

2. **Sleep/work cycle is inflexible**: 
   - A 4-hour shift (post clerk 08:00–12:00) followed by 8-hour sleep (→ 20:00) leaves 12 hours until the next 08:00 shift. Eating + waiting often pushes past 08:00. 
   - A 5-hour shift (barkeep/farmhand) has similar issues.
   - There's no natural loop; the player must hand-craft exact wait times to hit shifts, or sleep less (but then hunger/energy crashes faster).

3. **Player standing collapses on dismissal**: Standing drops from 40 → 26 → 15 after two dismissals. Lower standing may limit job options or wages; by end, I could only access the same low-tier jobs (post clerk, farmhand), keeping the cycle.

4. **Rent is a hard floor**: Cottage rent (£12/week) vs. barkeep wages (£8/shift × 5 = £40/week) leaves only £28/week for meals, which cost £1.5 each. Two meals/day = £3/day = £21/week, leaving £7/week buffer—enough to buy 1-2 extra meals or pay for miscellaneous costs, but **zero savings** if any shift is missed.

5. **Purchasing power is out of reach for players**: The cottage costs £120. At £28/week net savings (ideal, no mishaps), that's 4+ weeks of perfect work. In reality, sleeping and missing shifts seems inevitable with current UX.

## Rough Edges

1. **No "quicksave" for sleep**: A player at 19:00 who sleeps 8 hours will wake at 03:00 next day, overshooting a 07:00 or 08:00 shift. Sleep duration is binary (some hours or a full 8h default), making precise scheduling tedious.

2. **Rent auto-deduction is silent**: Rent day just says "£12 to the tavern keeper" and the balance updates. No warning in advance; a player living paycheck-to-paycheck (like Rue) can't plan for it.

3. **Job dismissal is final for a career**: Once dismissed from barkeep, that job is "closed" — can never return. The three-strike rule locks out a player from a job permanently, even if they've moved on and improved.

4. **No loans or emergency income**: If a player is 1 day away from rent and broke, there's no emergency fallback (outside of NPC loans, which require relationships).

## What Worked Well

- **The cottage rental is a real milestone**: Renting triggered a town notice ("Rue has taken the little cottage — a newcomer no longer, maybe"), which felt meaningful.
- **Job variety is clear**: Each job (barkeep, farmhand, post clerk, etc.) has a distinct shift window and wage. The choice feels real.
- **Economic NPC activity is lively**: Even while the player struggled, the town's loan/repayment/debt cycles continued realistically (17 NPCs doing ~100+ economic actions over 25 days).

## Conclusion

**Goal outcome**: Failed. Reached rented cottage (1/5 rungs) but could not sustain funds for purchase or upgrades.

**Why it failed**: The combination of job dismissal rules (3-strike), inflexible shift windows, mandatory sleep cycles, and a rent floor leaves no margin for error. A player who misses even one shift enters a death spiral: lower standing → fewer job options → same wages → easier to miss next shift → dismissal → forced to pick a worse job. The cottage purchase (£120) is mathematically reachable over 4–5 weeks, but operationally it requires perfect play, which the UX discourages.

**Recommendation**: This goal exposes a real design issue in the economic loop for players aiming for wealth accumulation. Either the job dismissal penalty should be softer (grace period, standing recovery), or alternative income streams (gardening, crafting, selling) should be more viable as a primary economic driver—which they may be, but would require a different approach than wages.

---

*Final transcript: playthroughs/g10_homebuilder.log, seed 110.*
