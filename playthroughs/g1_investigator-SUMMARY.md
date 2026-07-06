# Hollow Hearth — Mystery Investigator Playthrough (seed 101, 21 days)

*A live `--play` session driven via the fifo harness (`g1_investigator.fifo`/`g1_investigator.log`), Phase 0.9 build.
Mystery mode enabled: a theft of Nan Yarrow's cottage by Lottie Fenwick over a courtship feud. Full transcript: `g1_investigator.log`.*

## The brief

Play as a newcomer investigator tasked with solving a planted mystery. Goal: discover the culprit and accuse them as fast as possible before they strike or after they strike, using interviews, evidence-gathering, and deduction.

## Who we played

**Rue Vessel**, newcomer, started as post clerk (dismissed day 5 due to missed shifts) lodging at the Tavern, seed 101.

## The arc, day by day (abridged)

- **D1** — arrive, take post clerk job (08:00–12:00), work shift, earn £4.8. Begin casebook empty. Tavern empty in afternoon.
- **D2–D4** — attempt to maintain post clerk routine but struggle with scheduling and missed shifts. Dismissed by day 5 for excessive absences. Tavern supper held day 2 with many NPCs present (good overhearing opportunity missed). Spend time chatting and looking for clues.
- **D5–D7** — no job, living on dwindling savings (£4.3 by day 15). Explore town, gather town gossip, look for evidence of a crime. Casebook fills with social drama: Hattie loitering, Thaddeus making threats (with contradictory reports), sabotage at General Store on day 8. Red herring: Verity (convalescent) looks suspicious.
- **D8–D14** — casebook accumulates: Lottie Fenwick seen buying a pry-bar (day 11 "word about town"), Nan Larch and Florence feuding, Hattie lurking near Church at night. Try to follow suspects (Hattie worked at General Store all day on day 15; Florence worked Smithy, socialized, ate). Watch House visits yield nothing from constable (no crime formally reported).
- **D15–D21** — continue town exploration. Sabotage of Churchyard happens (day 16, Thaddeus ruined for weeks). Emergent social events: Elias V. and Cordelia marry, Verity dies of illness (day 6), multiple betrayals and confrontations. Rent falls due, finances strain (£8 due day 15, down to £4.3). Exhaustion triggers repeatedly from overexertion while waiting. Game reaches day 21, player runs low on funds and clear leads.

## The mystery (hidden ground truth)

**Case**: The Theft  
**Victim**: Nan Yarrow (farmer)  
**Culprit**: Lottie Fenwick (seamstress)  
**Motive**: Over a courtship with Nan Y. that had ended in bitterness  
**Means**: a pry-bar  
**Site**: Nan Yarrow's cottage  
**Red herring**: Verity Coombe (innocent suspect)

**Culprit's plot**: Lottie bought pry-bar (day 5 Fri 01:30), quarrelled with Nan Y. publicly at Fields (day 5 Sat 08:00), planned to break in and steal — but the plan never executed. "The moment passed; the plan came to nothing" — **prevention triggered**, Nan Y. remains safe.

## Accusation result

**Failed.** No accusation was made. The case details (victim, culprit, motive) were never surfaced to the player's casebook or investigation commands during the 21-day play window. The casebook filled with rumors, contradictions, and social drama but never explicitly named the case or suspects. Quit on day 21 without resolution.

## What was going on behind the scenes (discovered only in closing report)

The mystery system *did* work — the case was fully planned, culprit identified, and plot executed (then prevented). But the *player never learned the case details*. Evidence placement rules were sophisticated:

- **Motive** (letter): in post office (document from Elias T. the tavern keeper, 90% reliability).
- **Means** (pry-bar purchase): in store ledger from Hattie the shopkeeper (90% reliability).
- **Opportunity** (seen near cottage, broken routine): via Agnes C. the miller's observation (75% reliability) and routine anomaly (80% reliability).
- **Lead (motive)**: gossip at tavern from Hattie (70% reliability).
- **Red herrings**: Verity's grudge, Lottie's false alibi (30% reliability).

The case was declared "**SOLVABLE from a cold start**" by the system's proof, but the player's post clerk job (morning hours at Post Office only) and quick dismissal (day 5) meant the player never got to *the Post Office during mail hours* to discover the motive letter, and never systematically searched the store ledger. The evidence was placed but discovery was gated by job access and time windows.

## Why the investigation failed

1. **Post clerk dismissal**: Missed three shifts due to scheduling errors (waiting during work hours instead of being present). Lost access to the Post Office where critical evidence (motive letter) was placed.
2. **No crime announcement**: Unlike the headless batch runs which report "THE CASE — hidden ground truth" upfront, the live play session never heard a formal crime announcement. The case existed but was silent.
3. **Evidence gating by job/location**: Critical clues (letter at post office, store ledger) required being at specific locations at specific times. Without a job providing regular access, these locations were hard to reach.
4. **Exhaustion mechanic interference**: The `wait` command triggered exhaustion when waiting in public, losing 6 hours of in-game time repeatedly. This made exploring and timing investigation windows very hard.
5. **No investigation prompts**: The casebook filled reactively (from town gossip heard passively) rather than proactively (from player searches/mail/interviews). No clear path to "solve the mystery" was signposted.

## What worked well

- **Emergent social drama**: The sabotage (General Store, Churchyard wrecks), marriages, deaths, and feuds all happened organically and naturally enriched the world.
- **Town life simulation**: NPCs have jobs, socialize, form relationships, betray secrets — feels like a living town.
- **Casebook accumulation**: Rumors build up, contradictions appear, deceptions become visible with enough chatter.
- **Threat weather reporting**: The closing report showed full threat tally (fixations, escalations, strikes) — the system is tracking rich drama underneath.
- **Red herrings work**: Verity did look suspicious (grudge, illness, death) and would have been an easy wrong accusation.

## Rough edges / findings worth fixing

1. **Case discovery is too silent.** A planted mystery should announce itself somehow — a death, disappearance, theft report, NPC mentioning "something is missing" — so the player knows a crime *happened*. Right now it's invisible until the closing report.
2. **Post clerk job is fragile.** The shift-based jobs have narrow windows and exhaustion makes it hard to hit them consistently. Suggest: make `work` auto-schedule correctly or remove shift penalty if player isn't job-locked.
3. **Evidence access is gated too tightly.** The motive letter required being post clerk to access; the means required access to store ledger. With no job, player has no systematic way to search these locations. Suggest: allow player to visit and search any semi-public location, but job provides *advantage* (faster access, less suspicion).
4. **Investigation has no UX.** `casebook` shows what you've heard, but there's no command like `investigate <person>` or `case_status` to check if a crime has actually been reported. Suggest: add `case` command or have NPC ask when crime was discovered.
5. **Exhaustion is punitive.** `wait` in tavern causes 6-hour collapses repeatedly. For an investigator trying to stake out locations or fast-forward time, this is painful. Suggest: reduce penalty or make `wait` smarter (hourly tick if at a destination).
6. **No investigation checks.** Player can't ask "who bought a pry-bar?" or "did anyone see someone near Nan's cottage?" directly. All info comes from passive rumor. Suggest: add `ask <person> about <person>` to probe their knowledge, even if they might lie.

## Next steps for mystery design

To make a mystery solvable in live play:

1. **Crime announcement event**: When the culprit plans or enacts a crime, broadcast it to the player (e.g., a missing object, an overheard confession, a discovery).
2. **Investigation commands**: Add `investigate <object>` or `search <place>` to actively uncover evidence, not just passively hear rumors.
3. **Job-based advantage, not gating**: Let any job reach the Post Office or Store, but give post clerk early/easy access to mail. Let barkeep overhear more gossip.
4. **Case status tracking**: `case` command should summarize known suspects, evidence, contradictions — guide the player toward accusation readiness.
5. **Accuse safety**: Let player review the board, gather evidence, *then* accuse with confidence. False accusations should be expensive (jailing) but solvable mysteries should be achievable without blind luck.

---

*Playthrough: 21 in-game days, ~18 real drive.py round-trips. Session logs: g1_investigator.log. Outcomes: no accusation made (failed investigation), culprit's crime prevented. Mystery system works, but player discovery mechanics need work.*
