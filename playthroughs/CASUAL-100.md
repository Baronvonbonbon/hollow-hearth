# A Casual 100-Day Life in Hollow Hearth

*Seed 360 · barkeep · played 2026-07-07 via `playthroughs/casual100.py` — a rounded,
reactive life (keep the taps, make friends, court, pay half a mind to the town's
trouble), not a goal-run. Full transcript in `casual100.log`; the town's own
day-by-day chronicle in `casual100_chronicle.md`; final village report in
`casual100_report.txt`.*

You are **Rue Vessel**, a curious newcomer who takes the evening shift behind the
Tavern taps and never really leaves. Over one hundred days Rue works ninety-nine
shifts, stands the room two hundred and sixty-eight rounds, and by the end has
*mastered* the trade. But the story the town tells around Rue is far larger than
Rue's own.

## Rue's own thread — the quiet win

A newcomer with £20 and a room becomes, by day 100, a **master barkeep** worth
£94, standing 38, with nine real friends and a wife. On **Day 21** Rue proposes to
**Edith Larch** — the 56-year-old tavern keeper, Rue's own boss — and she says
yes. "The whole valley will drink to it." Rue moves into Edith's home and never
does put down roots of his own (no cottage, no garden, no farm — marriage
short-circuited the whole homesteading ladder; see findings). A modest, contented
life lived almost entirely inside the Tavern's warm light — while just outside it,
the valley slowly comes apart.

## The town's thread — a campaign of seven cases

Casual play over a long horizon isn't one mystery; it's a **campaign**. Seven
cases rose and fell around Rue over the hundred days:

| # | The case | Marked-in-the-dark | How it ended |
|---|----------|--------------------|--------------|
| 1 | poisoning of **Amos Fenwick** | Amos Dell | **collapsed — Rue prevented it** |
| 2 | departure of Amos Dell | (himself) | cold — he vanished Day 24 |
| 3 | departure of Lottie Pike | (herself) | resolved — vanished Day 42 |
| 4 | theft from Mabel Ashby | Reuben Thorn | cold — Reuben *fled* Day 74 |
| 5 | disappearance of **Edith Larch** | Silas Dell | collapsed |
| 6 | disappearance of Ambrose Vane | Ezra Rooke | collapsed |
| 7 | disappearance of Ambrose Vane | Opal Vane | *still open at Day 100* |

Rue's one decisive act came early. By **Day 10**, listening at the taps and asking
around, he'd built motive and opportunity against **Amos Dell** — and named him
before the poison was ever poured. *"You name Amos D. before it happens. The watch
is set; the intended victim is warned."* (2/3 support.) Amos Fenwick lived. Amos
Dell, cornered and watched, **vanished in the night** two weeks later — flight, as
good as a confession.

After that, Rue did what an ordinary neighbour does: asked after the case at the
Tavern most days, warned a friend once, and otherwise let the watch and the town
handle it. The remaining six cases washed over him as ambient dread — *"Something
has curdled in the valley; you can feel it in how doors close at dusk."*

## The valley regulates itself — beautifully

Across **every** simmering grudge in town (not just the headline cases), the
hundred days tallied: **6 prevented, 6 removed to the assizes, 1 struck, 8 vented
and cooled.** In a hundred days of gathering menace, **only one soul was actually
lost to violence** — **Wren Fenwick**, Day 30, whom **Horace** had been circling
for weeks. Horace was hauled before the assizes twenty days later.

The constable's watch is the quiet hero of the run. One after another, prowlers
who'd been bound over once and were *caught circling their target again* were taken
to the assizes: **Cordelia** (D34), **Horace** (D50), **Winifred** (D64),
**Amos A.** (D66), **Amos F.** (D73), **Silas** (D77). Six removals, no lynchings,
one killing. The system holds over the long haul.

## The best small ironies

- **The rescued becomes the hunter.** Amos Fenwick, whose life Rue *saved* on Day
  10, curdled over the following weeks into a prowler himself — and was taken to
  the assizes on Day 73 for circling Ambrose. Mercy on Day 10 bought the town a
  menace by Day 73.
- **Rue married a marked woman.** Edith — Rue's wife — was herself the designated
  victim of **case #5**: Silas Dell spent weeks *"loitering near Edith Larch's
  cottage."* Rue never knew his own home was a stakeout. Silas's plot collapsed;
  Edith ended the run with the **highest standing in town (49)** — and a habit of
  betraying confided secrets that would make a gossip blush.
- **The liar at the center.** Opal Vane — the one still moving in the dark when the
  clock ran out (case #7) — told **68 lies** over the hundred days, more than
  anyone. The town closed on a drift of **162 garbled rumor-variants**; the truth
  was in there somewhere, half-drowned.

## Findings

**BUG — a player's marriage doesn't take the spouse off the market.** On Day 21,
three hours after Edith said *yes* to Rue, the town crier announced *"Edith and
Amos A. are to be married!"* By that evening, asking Edith about her family
returned it plainly:

> Edith speaks of their own: family — Cordelia; **partner — Amos A.; partner — Rue.**

Edith is married to two people at once. `cmd_propose` locks the bond on both sides
(`ra.locked = ro.locked = True`), but the NPC courtship/marriage path that pairs
residents never checks that its target is already locked to the player — so it
re-weds the player's spouse out from under them. Amos Ashby carried *"partner of
Edith"* to his grave while Rue still lived in Edith's house as her husband. **The
NPC marriage path should honor an existing `locked`/partner bond (especially the
player's) before pairing anyone.**

**DESIGN NOTE — marrying-in skips a whole content pillar.** Because Rue married
before renting a cottage, `player_dwelling` jumped straight to `"spouse"` and the
entire homesteading ladder (cottage → furnish → decorate → garden → farm → coop →
sell) never unlocked — comfort 0, keepsakes 0, zero harvests. A casual player who
finds love early quietly loses access to Stardew-pillar content for the rest of the
game. Worth considering: let a married-in player still adopt/improve the spouse's
home (furnish/decorate/garden the spouse's cottage).

**OBSERVATION — casual ≠ one mystery.** Over 100 days the engine ran a *campaign*
of seven cases. A non-bloodhound player naturally engages one or two decisively
(Rue prevented case #1) and experiences the rest as weather. That's a good shape —
but note the headline "current case" (#7, Opal→Ambrose) was never surfaced to Rue
as strongly as case #1 was; late cases arrive as generic *"the case is open"*
notices without the earlier worry-beat build-up. The discovery signal may fatigue
over a long campaign.

**POSITIVE — long-run balance is excellent.** 6:6:1:8 (prevented:removed:struck:
vented) over a hundred days, one killing, no runaway death-spiral, and a justice
system that visibly earns its keep. The town felt *alive and self-correcting*, not
scripted.
