# Hollow Hearth — G9: Wrongly Accused? (seed 109, 14 days)

*Live --play session toward the goal of drawing suspicion then proving innocence. Phase 0.9 build.*

## The Brief

Behave in ways that appear suspicious without actually committing real crimes (loiter at night, follow people, rummage yards, make false accusations), draw the constable's attention, then clear the player's name using alibi statements and honest cooperation.

## Who We Played

**Rue Vessel**, newcomer, post clerk job (08:00–12:00), seed 109.

## The Arc, Day by Day (Abridged)

- **D1**: Chose post clerk. Immediately missed the morning shift (collapsed from exhaustion before work). Loitered suspiciously outside the Post Office, chatted with residents to learn rumors. Learned that Susannah betrayed a secret of Mabel V.

- **D2**: Followed Susannah to her cottage at night and loitered outside while she slept (03:50–06:10). Rummaged through her yard, found torn letter about a debt from Barnaby H. Susannah took ill (possibly from the intrusion). Missed second shift.

- **D3**: Followed Jasper to his cottage at night, loitered and rummaged through his yard. Found evidence: "Jasper and Barnaby H. have feuded for years." Missed third shift → **dismissed from post clerk job**.

- **D4–D5**: Made **four direct accusations without evidence**: accused Barnaby H., Jasper, Opal, and Cordelia in front of the tavern crowd. Each time, the town's suspicion **turned on me instead of them**. Standing dropped from 40 → 4 (very low). All accused parties now remember the insults and resent the player.

- **D6–D13**: Continued loitering, following people, and rummaging at night. No crimes occurred to accuse me of. Collapsed from exhaustion repeatedly. Failed to deliver Susannah's and Amos's favors (both noted: "You never helped X. It is remembered"). Paid rent on D8, dwindling from £18.5 → £6.

- **D14**: Attempted a breakin at Cordelia's cottage. Found nothing to steal; the game simulates evidence gathering, not theft. Quit session.

**Final Standing: 4** (tanked by false accusations). **Job: dismissed**. **Wealth: £6**. **Home: tavern room**. **Rent: paid**.

## What the Code Showed About Player-Suspicion Mechanics

Examined `engine/justice.py` lines 8–484. Key findings:

- **Player can be added to `wary_of` set** (line 297: `victim.wary_of.add(player.rid)`) — the code exists for victims to become wary of the player.
- **Player can be jailed** via `sim.player_jailed` with a `"wrongful"` boolean flag (lines 436, 483).
- **BUT**: No mechanism observed in this run for automatic wrongful accusation. Suspicion attaches to NPCs when they witness/overhear the player loitering, but the game doesn't fabricate crimes and blame the player unless:
  1. There's a scripted mystery (`--mystery` flag) with a planted culprit and crime, OR
  2. The player commits an actual crime (theft, etc.).

**Conclusion**: The player-suspicion arc (drawn into suspicion, then cleared) does **not exist for non-mystery runs**. Without a `--mystery` crime to blame, the game has no mechanism to falsely accuse the player.

## Behind-the-Scenes Drama (Never Solved, Only Witnessed)

The emergent threat/rumor system fired relentlessly:

- **Feuds formed**: Jasper ↔ Barnaby H., Cordelia ↔ Barnaby D., Thaddeus ↔ Barnaby D., Opal ↔ Barnaby H., and others.
- **Betrayals**: Susannah betrayed Mabel V.'s secret, Alden betrayed Amos's secret, Nan R. betrayed Opal's secret, Edith betrayed Thaddeus's secret.
- **Threat escalation**: 7 fixations formed (director amplified 6×); 5 reached tier ≥4 (loitering, asking after routine), but **none struck** (no violence, no theft, no crime).
- **Deceptions**: 350+ garbled and deliberate distortions across the town. Amos led with 34 lies, Jasper 32, Barnaby H. 25.
- **Rumor broadcast**: Markets, grange suppers, cards nights, dances all served as venues for gossip spread.

**Key narrative**: The town never escalated to actual crime — all threats stayed in the threat system (tier 0–4) without striking. No victim was harmed; no crime was committed by any NPC. The player's rummaging/following/accusations shaped this: the player was seen as a nuisance (hence standing 4), but there was no crime to hang on them and no mechanism to create a false charge.

## Rough Edges / Findings Worth Fixing

1. **Player-suspicion mechanic is incomplete or myth-tier**: The code exists for it, but the game never exercises it. Either:
   - It only works with `--mystery` flag.
   - It requires a real crime (theft, sabotage, etc.) to occur and then frames the player.
   - It's unfinished.
   - Test with `--mystery --prevent` to see if prevention stops false accusations.

2. **False accusations have no reciprocal cost**: The player can accuse anyone in front of a crowd, and while standing drops, the accused can't sue/retaliate. Only affinity with the accused person changes. No formal mechanism for the player to be reported to the constable for slander.

3. **Breakin doesn't trigger theft or arrest**: The game simulates breaking in and observing, but theft (stealing items, taking valuables) doesn't appear to be a mechanic. The command finds evidence, not loot.

4. **Collapse/exhaustion is brutal**: The player collapsed 5+ times, losing 6 hours each, making it hard to hold a job or maintain a schedule. Post clerk required 08:00–12:00 daily presence; impossible to sustain after missing one shift while collapsed.

5. **Favors/deliveries are unforgiving**: Missing Susannah's parcel and Amos's parcels permanently marked the player as unreliable ("You never helped X. It is remembered."). No second chance or way to redeem.

6. **No alibi/whereabouts mechanics engaged**: The player can command `whereabouts <name>` to gather alibis, but since no crime occurred to defend against, this mechanic went untested. It would be useful to see how alibi-gathering works when the player is actually accused of something.

## What Worked Well

- **Rumor distortion system is excellent**: Rumors spread naturally, morph on each retelling (arguing → walking → talking; locations shift), and accumulate 74+ garbled variants. Feels organic and realistic.
- **Standing/reputation system is tight**: False accusations immediately tank standing. Each accusation makes the player look worse, not the accused. Natural incentive to investigate *before* accusing.
- **Emergent feuds develop organically**: Multiple independent threads (Jasper/Barnaby H., Opal/Barnaby H., Cordelia/Barnaby D., etc.) without scripting.
- **Venues (dances, cards, grange suppers) integrate smoothly**: These feel like natural town events, not isolated mechanics.

## Conclusion

**Goal not achieved**: The wrongly-accused arc does not exist in non-mystery runs. The player cannot be falsely accused of a crime they didn't commit because there are no crimes for the system to misattribute.

**Alternative interpretations** worth testing:
1. Run the same setup with `--mystery --prevent` to see if false accusations occur when a mystery is planted.
2. Deliberately commit a crime (rummage, breakin, then somehow steal) and see if the player can be blamed for it.
3. Investigate the `whereabouts` and `report` commands more deeply — they may have mechanics only visible when a real case exists.

**What this run revealed**: The emergent threat/rumor/deception system is rich and self-resolving, but designed to track NPC drama, not entangle the player in wrongful accusations. The player is an observer/investigator/actor, not a suspect in the system's eyes unless explicit mystery conditions are set.

---

*Transcript: g9_falseaccused.log (687 lines). Session 14 days, seed 109, no mystery. Final standing 4, dismissed from job, £6 wealth, reputational damage from false accusations.*
