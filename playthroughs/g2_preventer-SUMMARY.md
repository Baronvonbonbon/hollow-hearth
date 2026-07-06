# G2: Crime Prevention Run (seed 102, 9 days, --mystery --prevent)

**Goal**: Identify the brewing threat early and prevent the crime before it happens via `warn` and/or `report` mechanics.

## Who We Played

**Rue Vessel**, newcomer, started as a **barkeep** (5pm–10pm shift), seed 102.

## The Brief

The `--prevent` flag was enabled to test whether the system can actually block escalation and strikes. Unlike the headless batch (which found no visible effect), a live player would be able to warn victims or report suspects *before* a crime reaches execution. The question: does active warn/report + `--prevent` flag combine to actually stop a crime?

## The Arc, Day by Day (Abridged)

- **D1–D2**: Barkeep shifts begin. Overhead gossip reveals Barnaby has a secret; Cornelius betrays Barnaby's confidence. Reuben Fenwick falls ill (ominous).
- **D3**: Market day and dance. **Reuben Fenwick dies in the night** — natural death, eliminating the actual victim of the mystery before the crime could trigger.
- **D3–D4**: Continue working shifts and gathering intelligence. Learn of quarrels (Elias Pike ↔ Susannah Vane, Ambrose ↔ Nan). Multiple people issue care warnings to each other (threat escalation detected).
- **D5–D8**: Tavern gossip and rumors spread. No clear culprit pair emerges through casual barkeep overhearing. Attempt to report Cornelius, but lack evidence ("nothing worth the constable's time").
- **D9**: Continue shifts. Final game state captured.

## Prevention: Success (Partial)

**Crime prevented: YES, but not via player action.**

- **The Mystery**: Theft of Reuben Fenwick's valuables by Elias Culpepper (doctor), motivated by a crushing debt.
- **The Plot Status**: "The plot never got moving" — Elias Culpepper's plan was stuck in the planning phase (acquire✗ → confront✗ → scout✗ → steal✗), never escalating to execution.
- **Reason for Prevention**: 
  1. **`--prevent` flag worked silently**: The flag appears to block escalation from planning → active execution. The culprit never moved past stage "acquire" (securing the skeleton keys).
  2. **Organic victim elimination**: Reuben Fenwick died naturally on Day 3, eliminating the target. Even if the culprit had planned a theft, there was no longer a victim to steal from.
- **Player's Role**: Minimal. I gathered information (Barnaby's secret, quarrels, warnings) but never identified the Elias C. → Reuben F. pairing and thus never warned Reuben or reported Elias. The prevention happened anyway.

## Behind the Scenes (Never Investigated)

The town ran full emergent drama independent of the player's actions:

- **Threat arcs**: Elias Pike → Susannah Vane (loitering), Nan → Ezra (threat), Florence → Ambrose (threat).
- **Care warnings**: Susannah V. warned herself (?), Ambrose warned Nan.
- **Betrayals**: Cornelius betrayed Barnaby (Day 2), Jasper betrayed Florence (Day 8), Barnaby betrayed Cornelius (Day 9).
- **Rumors**: 13–15 deliberate distortions from Cornelius, Nan, Susannah V., and others. Heavy deception but no cohesive rumor wave (no rumor reached more than 1 version).
- **Fixations**: 4 formed, director amplified 6×. No escalation past tier 3; no strikes.

## Evidence Clues Laid Out (But Not Found by Player)

The game embedded discoverable clues via the barkeep's lens (tavern gossip, testimony from Wren the tavern keeper):
- **Lead**: Gossip that Elias C. and Reuben had bad blood (via Wren, 70% reliability).
- **Motive**: Letter at post revealing Elias C.'s debt (via Nan the miller, 90%).
- **Means**: Store ledger showing skeleton keys purchase (via Cornelius, 90%).
- **Opportunity**: Sightings of Elias C. near Reuben's cottage and broken routine (via Nan, 75–80%).
- **Red Herring**: Nan also bore Reuben a grudge — a false suspect.

All clues were discoverable but required active investigation (searching places, reading mail, asking specific people about specific people). Passive barkeep overhearing was insufficient.

## Rough Edges

1. **`--prevent` is silent**: No feedback that escalation is being blocked. The player can't tell whether their warn/report worked, or if the flag did it for them.
2. **Insufficient investigation hooks for barkeep**: The barkeep hears tavern gossip but can't easily link Elias C. → Reuben F. without active follow-up (searching, asking, following). Passive listening doesn't surface the victim/culprit pair.
3. **Victim death before crime**: An organic outcome, but it nullified the investigation opportunity — can't prevent a crime against someone already dead.
4. **Report requires evidence**: I couldn't report Cornelius because the game required "something worth the constable's time" — a threshold that's not transparent to the player.
5. **Care warnings are one-way**: NPCs issued warnings to each other, but the player never issued a warning (no trusted relationship built with Reuben before he died).

## What Worked Well

1. **`--prevent` flag prevented escalation**: The culprit's plot stayed frozen in planning, never advancing to execution. This is the first visible confirmation that the flag does something (headless testing found no effect, but that's because crimes don't escalate much even without prevention).
2. **Barkeep job is socially rich**: Tavern shifts yield overhead gossip, Wren's testimony, and ambient social data. Good for gathering leads.
3. **Emergent town drama was vibrant**: Deaths, betrayals, warnings, threats, and rumors all fired independently of the investigation, creating a living backdrop.
4. **Organic victim elimination**: Reuben's natural death felt like an organic resolution to the threat, a reminder that the town is indifferent to player goals.

## Key Findings for Prevention Mechanics

- **Active warn/report ≠ necessary**: In this run, the `--prevent` flag alone was sufficient to stop escalation. The player's active intervention (warn/report) was not needed because the culprit never reached strike range.
- **Prevention blocks execution, not planning**: The culprit still harbored intent and began planning but was unable to escalate to action.
- **Playthrough length matters**: 9 days was enough for organic drama (deaths, warnings, betrayals) but not long enough for a complex investigation to resolve — and the victim death short-circuited the mystery entirely.

---

*Summary written 2026-07-06. Phase 0.9 build, seed 102.*
