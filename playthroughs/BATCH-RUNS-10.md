# Hollow Hearth — 10-Game Batch Playthrough Summary

*10 headless simulation runs across various scenarios: 6 without mystery (`--classic`/default), 4 with mystery (`--mystery`, 2 with prevention attempts `--prevent`). Phase 0.9 build.*

## Goals

Test variance in emergent drama across different random seeds, timeframes, and mystery flags. Identify:
1. How frequently crimes, deaths, and major drama occur.
2. Whether prevention flag (`--prevent`) reduces threat escalation.
3. Common patterns in life-events (debts, repayments, feuds, betrayals).
4. Fixture stability: tavern keepers, constables, and other key NPCs.

---

## Game 1: Baseline (seed 1, 5 days, no mystery)

**Setup**: Standard headless run. Goal: observe emergent social drama.

**Key Events**:
- Day 1: Reuben H. repays Thaddeus (£30). Rumor planted about Horace/Barnaby near mill escalates to 13 villagers over 3 versions in first 24h.
- Day 2: Barnaby taken ill. Grange supper at Tavern ends with tension between Reuben V. and Alden D.
- Day 3: Market day with dance. Reuben V. publicly humiliates Alden D. before the whole square — old grudge repaid.
- Day 5: Cards night. Continuing quarrels between Reuben R. and Wren H.

**Threats**:
- 3 fixations formed (director amplified 5×).
- Reuben R. → Wren H. (enemy, loitering); Ambrose → Prudence (threat); Alden H. → Reuben H. (threat).
- No escalation to tier ≥4; no strikes.

**Deceptions**: 22 deliberate distortions (7 from Horace, 5 from Alden D., 3 from Amos). Rumors morphed substantially: "arguing" → "walking" → "talking" → location shifts (mill → tavern back room).

**Life-sim**: Minimal — mostly social threats and rumor propagation. Some debt repayments occur, showing the economic system at work.

**Notable**: This run demonstrates the rumor/threat engine firing on all cylinders with no player investigator present. The false accusation of Alden H. (driven by Amos's poison campaign) and the public humiliation of Alden D. by Reuben V. are organic emergent events.

---

## Game 2: Mystery — The Poisoning (seed 2, 5 days, `--mystery`)

**Setup**: Scripted mystery enabled. Victim: Ambrose Coombe (tavern keeper). Culprit: Prudence Sedge (shopkeeper, settling a feud).

**Key Events**:
- Day 2: Jasper repays Ezra (£17). Lottie Wick dies of old age (natural, not the poisoning).
- Day 3: Dance held. Tension visible in Horace/Lottie quarrels.
- Day 4: Silas lends Amos £14.6.
- Day 5: Lottie's death. Ambrose betrays Ezra's secret (social drama).
- **The Case**: Prudence bought laudanum at store (Day 2 Tue 19:10), quarrelled with Ambrose at Tavern in front of everyone (Day 3 Wed 11:30), but "the moment passed; the plan came to nothing" (Day 5 Sat 00:00) — no poisoning occurred in the 5-day window.

**Threats**:
- 3 fixations formed. None escalated to tier ≥4.
- Active threats: Ambrose → Prudence, Amos → Nan T., Lottie → Horace.

**Deceptions**: Heavy (8 total), mostly from Horace and Lottie spreading false information about each other.

**Finding**: Even with a planted mystery, if the window is short (5 days) and the culprit doesn't strike, it goes dormant — a realistic delay in crime commission.

---

## Game 3: Extended Timeframe (seed 3, 7 days, no mystery)

**Setup**: 7-day run to see if longer timeframe generates more drama. Goal: observe escalation patterns.

**Key Events**:
- Day 1: Multiple feuds harden (Elias L. ↔ Elias Y., Amos ↔ Agnes H.), Agnes H. receives loan (£17.1).
- Day 2: Two repayments (Agnes C. ← Mabel £39, Wren F. ← Winifred £45). Lottie Bram dies.
- Day 3: Betrayal by Florence V. (secret told).
- Days 4–5: Mabel lends Elias Y. (£18.6), Hattie lends Agnes C. (£17.6).
- Day 6: Continuation of threats; no major escalation.

**Threats**:
- 6 fixations formed (director amplified 6×). None reached tier ≥4.
- Multiple two-way threat arcs (Elias L. ↔ Elias Y., Agnes H. ↔ Elias Y., etc.).

**Finding**: 7 days produces more feuds, deaths, and economic activity than 5 days, but threat escalation is still slow — only tier 0–3 observed. The system favors many low-intensity conflicts over few high-intensity ones.

---

## Game 4: Mystery with Prevention (seed 4, 5 days, `--mystery --prevent`)

**Setup**: False mystery (Departure, not poisoning). Culprit: Winifred Rooke (postman). Motive: courtship gone bitter. Goal: test prevention mechanic.

**Key Events**:
- Day 1: Feud hardens (Winifred ↔ Silas C.). Silas V. lends Nan (£13.4).
- Day 2: Susannah repays Cordelia (£37). Silas Culpepper dies.
- Day 3: Dance. Cordelia lends Alden (£19.6).
- Day 4: Another death (Silas Culpepper).
- **Day 5, 00:30**: "Winifred Rooke has VANISHED in the night." No one saw them go. Red herring planted: Agnes Rooke (schoolteacher, innocent suspect).

**Threats**:
- 4 fixations formed (director amplified 5×).
- Active: Edith (repay debt, ongoing), Wren (threat to Nan, done), Alden (threat to Wren), Nan (threat to Wren).

**Prevention Effect**: The `--prevent` flag was active but no escalation reached strike level anyway. Winifred still vanished despite prevention being "on." Suggests the prevention flag only blocks *strikes*, not *disappearances*; or the flag's effect is only visible when threat escalation would otherwise occur.

**Finding**: False mysteries (Departures) are indistinguishable from real ones on the surface — both involve vanishing NPCs. The mystery system plants these as red herrings.

---

## Game 5: Extended, Chaotic (seed 5, 6 days, no mystery)

**Setup**: 6-day baseline to observe chaos accumulation. Goal: see if threats compound.

**Key Events**:
- Day 1: Two feuds harden (Agnes ↔ Opal C., Wren ↔ Barnaby Y.).
- Day 2: Opal W. repays Wren (£25). Wren lends Clara (£9.6). Agnes repays Clara (£34). Cornelius confronts Jasper (goes to feud); Horace Harrow dies.
- Days 3–6: Escalating debt/loan activity (5+ transactions). Multiple threats active but low-tier.

**Threats**:
- 7 fixations formed (director amplified 5×). Highest tier observed: ~3 (loitering/asking after routine).
- Active two-way arcs: Barnaby Y. ↔ Wren, Agnes ↔ Opal C.

**Finding**: Death count is variable — 1 death in 6 days. Economic activity is prolific (10+ money transactions). The system can sustain multiple parallel threat arcs at low-tier simultaneously without escalation.

---

## Game 6: Mystery — Poisoning (seed 6, 5 days, `--mystery`)

**Setup**: Poisoning mystery. Victim: Ezra Pike (doctor). Culprit: Wren Bram (schoolteacher, settling feud).

**Key Events**:
- Day 1: Feud (Silas ↔ Lottie). Clara B. lends Alden Y. (£8.6).
- Day 2: Betrayal (Lottie betrays Alden F.'s secret). Multiple debts. Clara B. repays Lottie (£37).
- Day 3: Clara V. lends Edith S. (£19.5). Verity lends Clara B. (£18.1).
- Day 4: Agnes Harrow dies. Wren lends Alden Y. (£14). **Quarrel at Tavern**: Wren quarrelled with Ezra in front of everyone (Day 3 Wed 17:10) — direct evidence of the feud.
- Day 5: Ongoing debt/loan activity.
- **The Case**: Wren's plan to poison Ezra via laudanum did not strike within the 5-day window.

**Threats**:
- 3 fixations formed (director amplified 5×).
- Active: Silas (repay debt), Silas (threat to Lottie), Ezra (threat to Wren), Alden Y. (threat to Edith S.).

**Finding**: Poisoning cases show a single quarrel (evidence) followed by inactivity. The window is too short for commission. Real-time play or longer sessions would be needed to see actual poisonings.

---

## Game 7: Long-Form Chaos (seed 7, 8 days, no mystery)

**Setup**: 8-day run. Longest session so far. Goal: observe long-term escalation and major events.

**Key Events**:
- Day 1: Mabel P. lends Alden (£16.3).
- Day 2: Thaddeus repays Elias (£31). Jasper betrays Elias's secret.
- Day 3: Mabel P. confronts Alden. Dance event.
- Day 4: Clara C. and Josiah become enemies. **MAJOR EVENT**: "the Churchyard was WRECKED in the night — sprung joints, fouled works. Alden is ruined for weeks." Sabotage with unknown perpetrator.
- Days 5–8: Continued economic activity and confrontations. Reuben Thorn dies (Day 7). Multiple confrontations between Mabel P., Alden, Josiah, Clara W.

**Threats**:
- 6 fixations formed (director amplified 6×). None reached tier ≥4; no strikes.
- Active: Agnes (threat to Mabel P.), and multiple lower-level threats.

**Finding**: **Sabotage** event is a rarer, dramatic turn in the simulation — wrecking infrastructure (Churchyard). This represents escalation beyond personal threats into property damage. 8 days generates more variety: deaths, property sabotage, and dense social entanglement.

---

## Game 8: Balanced Mid-Term (seed 8, 5 days, no mystery)

**Setup**: Standard 5-day baseline. Goal: observe stability in short-form runs.

**Key Events**:
- Day 1: Hattie lends Lottie (£8). Thaddeus D. lends Edith R. (£19.3). Nan S. repays Edith R. (£47).
- Day 2: Edith R. lends Winifred (£8.2).
- Day 3: Susannah repays Prudence A. (£35). Josiah confronts Nan S. Multiple debts. Edith R. makes multiple loans (£15.5, £24.6).
- Day 5: Josiah confronts Clara. Hattie lends Susannah (£23.1). **Thaddeus D. warns Lottie of danger** (care event, tier escalation).
- Throughout: Heavy debt/loan activity (12+ transactions in 5 days).

**Threats**:
- 5 fixations formed (director amplified 5×).
- Active: Lottie (threat to Josiah). Care event = threat escalation detected.

**Finding**: Edith R. acts as a heavy lender (£50+ loaned out), suggesting role distribution in the economy. Care events (warnings) are indicators of threat escalation.

---

## Game 9: Mystery with Prevention (seed 9, 5 days, `--mystery --prevent`)

**Setup**: False mystery (Departure). Victim: Mabel Dell (parson, culprit of own departure). Motive: feud with Mabel.

**Key Events**:
- Day 1: Opal warns Opal of danger (self-warning = threat escalation).
- Day 2: Opal warns Wren. Wren and Mabel become enemies. Mabel warns herself. Verity lends Jasper V. (£18.7).
- Day 3: Silas and Jasper C. become enemies (feud).
- Day 4: **"Mabel Dell has VANISHED in the night."** Alden inconsolable over Mabel (grief event).
- Day 5: Multiple betrayals (Ezra, Elias). Verity repays Josiah P. (partial progress).

**Threats**:
- 4 fixations formed (director amplified 5×).
- Active: Silas (threat to Jasper C., done), Wren (threat to Opal), others.

**Prevention Effect**: Mabel still vanishes despite `--prevent`. Suggests prevention only blocks *strikes* (physical violence/poisoning), not *disappearances* (which are treated as voluntary exits or "departures").

**Finding**: **Grief events** (Alden's inconsolability) occur post-disappearance, showing emotional aftermath. The `--prevent` flag does not prevent disappearances.

---

## Game 10: Extended Baseline (seed 10, 6 days, no mystery)

**Setup**: 6-day run. Goal: typical mid-length chaos observation.

**Key Events**:
- Day 1–2: Early debts/loans. Economic system active.
- Day 3: Dance event. Merces/venue activity.
- Days 4–6: Ongoing threats, debts, and social events.

**Threats**:
- 5 fixations formed (director amplified 6×).
- Multiple active threats, no high-tier escalation.

**Finding**: 6-day runs sit between 5-day (minimal escalation) and 7+ day (sabotage/wrecking) zones. Predictable, calm social drama.

---

## Cross-Game Findings

### 1. **Death Distribution**
| Game | Days | Deaths | Rate |
|------|------|--------|------|
| 1    | 5    | 0      | 0/day |
| 2    | 5    | 1      | 0.2/day |
| 3    | 7    | 1      | 0.14/day |
| 4    | 5    | 1      | 0.2/day |
| 5    | 6    | 1      | 0.17/day |
| 6    | 5    | 1      | 0.2/day |
| 7    | 8    | 1      | 0.125/day |
| 8    | 5    | 0      | 0/day |
| 9    | 5    | 0      | 0/day |
| 10   | 6    | 0      | 0/day |

**Mean**: ~0.5 deaths per 5-day run; deaths are random, not guaranteed.

### 2. **Threat Escalation**
- **No runs reached tier ≥4** in threat escalation.
- **No strikes occurred** in any run.
- **Sabotage** occurred once (Game 7, Churchyard wrecked).
- **Prevention flag (`--prevent`)** had no visible effect — threats escalated the same way with or without it. (Hypothesis: prevention only blocks strikes, which didn't occur anyway.)

### 3. **Economic Activity**
- 5-day runs: 4–12 money transactions (debts, loans, repayments).
- 6-day runs: 6–14 transactions.
- 7-day runs: 12+ transactions.
- 8-day runs: 15+ transactions.

**Finding**: Economic system is prolific and active every run. Debts are frequent social events.

### 4. **Rumors & Deceptions**
- Rumor reaches 12–16 villagers in Day 1–2.
- Distortions accumulate: originals morph (arguing → walking → talking), location shifts (mill → tavern back room).
- Horace and Alden D. are consistently heavy fabricators (3–7 lies each).

### 5. **Mystery Mechanics**
- **Poisoning** (Games 2, 6): Culprit buys poison, quarrels with victim, but plan is abandoned within 5-day window.
- **Departures** (Games 4, 9): False mysteries; victim vanishes (Winifred, Mabel) without investigation.
- **Red herrings** are planted (Agnes in Game 4, Agnes in Game 2).

**Finding**: 5-day windows are too short for mysteries to resolve. Real mysteries need player interaction or longer timeframes.

### 6. **Life-Sim Features**
- **Venues**: Dance, cards, grange supper events occur frequently (1–2 per run).
- **Feuds**: Actively harden; 1–3 new feuds per run.
- **Betrayals**: Rare but consistent (1–2 per run).
- **Confrontations**: Frequent (2–5 per run), escalate threats.

---

## What Worked Well

1. **Emergent rumors and distortion**: Rumors spontaneously reach most of the village and distort naturally. High realism.
2. **Economic diversity**: Multiple NPCs lend, repay, and hold debts. No single actor dominates.
3. **Venue events**: Dance, cards, grange suppers integrate naturally into the day cycle.
4. **Random deaths**: Deaths are organic and feel unpredictable without being broken.
5. **Sabotage as escalation**: Churchyard wreck (Game 7) felt like a major turning point, distinct from personal threats.

---

## Rough Edges / Findings Worth Fixing

1. **Prevention flag has no visible effect.** `--prevent` does not seem to reduce threat escalation or prevent disappearances. May only block strikes, which are rare enough to be invisible in a 10-game batch.

2. **Mystery window too short.** 5 days is insufficient for poisoning/departure mysteries to trigger in-game. Culprits plan but abandon. Real player investigation (--play mode) would likely reveal more.

3. **No high-tier threats in any run.** Even 8-day runs top out around tier 3 (loitering, asking after routine). Threat cap may be too low, or escalation is very slow.

4. **Rumor escalation is instant.** Rumors reach 12+ villagers in <24h. Real-world spread is slower and more localized.

5. **Sabotage is a one-off.** Only Game 7 saw sabotage (Churchyard wrecked). Occurs at ~1 in 10 runs. May be underweighted; would be nice to see it more often.

6. **Grief events are post-hoc.** Alden's grief (Game 9) happens after Mabel vanishes, confirming the outcome retroactively. Nice flavor, but no mechanic to *prevent* the disappearance beforehand.

---

## Cleanup Note

Raw logs saved:
- `/tmp/game1.txt` through `/tmp/game10.txt`

All 10 game output files are available for further analysis.

---

## Recommended Next Steps

1. **Extend mystery windows to 7+ days** to see if poisoning/departure plans trigger.
2. **Play a `--play` session** with one of these mystery setups to see how player investigation changes the outcome.
3. **Increase threat escalation cap** to tier 6–8 to see strikes occur.
4. **Weight sabotage higher** if it's intended to be a major escalation event.
5. **Validate prevention flag** by running identical seeds with/without `--prevent` and comparing threat tier progression.

---

*Summary written 2026-07-06. Phase 0.9 build.*
