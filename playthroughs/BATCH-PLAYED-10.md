# Hollow Hearth — 10 Goal-Directed Played Sessions

*10 live `--play` sessions, each driven turn-by-turn toward a distinct player goal (not headless batch runs — see [BATCH-RUNS-10.md](BATCH-RUNS-10.md) for that). Seeds 101–110, endless mode (no day cap), each played to a natural stopping point. Phase 0.9/1 build, 2026-07-06.*

## Results at a glance

| # | Goal | Seed | Days | Outcome |
|---|------|------|------|---------|
| G1 | Solve the mystery fastest | 101 | 21 | **Failed** — case never surfaced to player |
| G2 | Prevent the crime | 102 | 9 | **Succeeded** — but `--prevent` flag did it, not player action |
| G3 | Get rich via farming | 103 | 20 | **Succeeded** — £20 → £138.9 (7×) |
| G4 | Fastest marriage | 104 | 12 | **Failed** — courtship collapsed under sabotage/betrayal fallout |
| G5 | Job mastery | 105 | 12 | **Succeeded** — novice→trusted (D5)→master (D12) |
| G6 | Social butterfly | 106 | 6 | **Inconclusive** — FIFO harness broke, player commands didn't register |
| G7 | Antagonist | 107 | 4 | **Caught** — arrested for breakin, game over |
| G8 | Survive with no job | 108 | 16 | **Failed** — evicted D15, dismissed D16 |
| G9 | Wrongly accused → clear name | 109 | 14 | **Not achievable this build** — no mechanic triggers wrongful suspicion without `--mystery` |
| G10 | Build the best home | 110 | 25 | **Partial** — reached rented cottage only, couldn't afford to buy |

**3 of 10 clean wins, 1 ambiguous win (G2), 1 technical failure to get real data (G6), 5 genuine failures** — and the failures are the most informative part of this batch: they expose real design gaps rather than just bad luck.

---

## G1 — Solve the mystery fastest (seed 101, 21 days)

Played post clerk for information access. **Never solved it.** The planted mystery (Lottie Fenwick plotting theft from Nan Yarrow) never announced itself — no NPC ever says "someone stole from Nan," no constable opens a case. The casebook filled with ordinary town gossip (loitering, threats, contradictions) but nothing flagged as *the* crime. Key evidence was gated behind the post-clerk job specifically, and losing that job (missed shifts) permanently cut off the investigation path. Gave up at Day 21, low on funds, no lead.

**Interesting emergent moments**: A Churchyard sabotage on Day 16 ("sprung joints, fouled works — Thaddeus is ruined for weeks") played out entirely as background color. A death on Day 6 cascaded into an inheritance and a Day-17 marriage (Cordelia + Elias V.) — clean emergent causality, just not what the player came to investigate.

**Core finding**: **the mystery is silent.** There's no discovery trigger. A player who doesn't already know the ground truth (which only headless reports reveal) has no in-fiction way to learn a crime is even brewing.

---

## G2 — Prevent the crime (seed 102, 9 days, `--mystery --prevent`)

Played barkeep. The plotted theft (Elias Culpepper → Reuben Fenwick, over debt) never escalated past the planning stage (acquire→confront→scout→steal, all unchecked) — and the intended victim died of natural causes on Day 3 anyway, which would have ended the plot regardless. Player investigation (tavern gossip, a failed `report` attempt against the wrong suspect) never actually identified the real pairing in time to act.

**Core finding**: this is the first run across both batches where `--prevent` visibly did something — it blocked escalation past the planning tier. The earlier headless batch found "no visible effect" only because those runs' plots didn't escalate far enough to test it. But prevention here was **silent and flag-driven, not player-driven** — the player's own warn/report actions were never actually load-bearing. Combined with G1's finding, both mystery-goal sessions suggest the investigation loop needs a stronger signal path (a discovery event, clearer evidence-to-suspect linkage) before player-driven solving or prevention is really testable.

---

## G3 — Get rich via farming (seed 103, 20 days) — SUCCESS

Farmhand + cottage + garden + turnip/herb rotation. **£20 → £138.9**, a 7× return. The single best lever was the **master farmhand promotion** (Day 12, wages ~£4.8→£8-10/shift, a ~50% jump) — bigger than any crop income. Turnips (£10 per 4-day harvest) beat the free-food garden (worth ~£1.5/day saved) as the second-best lever. Rent (£12/week) kept the loop honest by forcing continued work rather than let wealth trivialize.

**Cost of the grind**: spirits crashed to 0% by Day 20 ("worn down — memory suffers") — solo fieldwork (7am–12pm, alone) earns zero morale and there's no venue activity during work hours, so a profitable farmhand becomes an exhausted, low-standing pariah (standing 35 by D20) even while winning economically.

**Behind the scenes**: a full threat arc played out independently — Opal Marsh was murdered by Opal Vane on Day 19 after weeks of escalating loitering/threats (13 fixations formed, 2 struck), and a constable had to intervene in an unrelated Amos–Hattie flare-up. None of it touched the player.

**Contrast with the earlier casual playthrough** (29 days, married, comfort-focused, ended at £26.7): same job-mastery system, opposite priorities, wildly different wealth outcome — confirms the economy responds meaningfully to how a player chooses to spend their days.

---

## G4 — Fastest marriage (seed 104, 12 days) — FAILED

Courted Cordelia Fenwick from Day 1, warmed her quickly, but the courtship collapsed under three compounding failures: (1) betrayals by her own cousin and friend (Days 7–9) caused her to permanently withdraw socially with no recovery mechanic in sight; (2) the barkeep job's demands plus courting drained the player's energy into 3 missed shifts and a Day-9 firing, destabilizing the player's own footing mid-courtship; (3) a sabotage chain (Horace wrecking the Tavern then the Bakery) hit Cordelia's own social circle as collateral. First proposal (Day 9) got a "not yet" with no legible signal of how much more courting was needed; a second attempt was refused outright (Day 11).

**Core finding**: courtship has no resilience to bystander drama — a betrayal between two *other* NPCs can permanently tank a courtship target's availability, and the player has no way to see it coming or counter it. Compare to the earlier casual playthrough (seed 777), where courtship succeeded in ~19 days specifically because the rival threat arc resolved (arrest) before it could interfere — this run shows the same class of interference going the other way.

---

## G5 — Job mastery (seed 105, 12 days) — SUCCESS

Reached **master** rank in a chosen job in 12 days flat: trusted at Day 5 (5 consecutive work days), master at Day 12 (7 more). The trigger is simply an unbroken work streak — no hidden standing threshold or skill mechanic, just consistency. Wages scaled with each rank (~35% jump at trusted). Minor friction: sleeping at the workplace sometimes defaults to a rough sleep instead of returning home, and hunger decay felt aggressive overnight (repeated 0%-hunger wake-ups).

**Core finding**: job promotion is a clean, honest, low-mystery system — the most "does what it says" of all ten goals. Useful as a baseline for how legible progression *should* feel elsewhere in the game.

---

## G6 — Social butterfly (seed 106, 6 days) — INCONCLUSIVE (technical failure)

The FIFO harness broke down for this session — player commands weren't reliably registering, so most of the 6-day log is just background town drama rather than player-driven action: two enemy feuds, a death, several betrayals, 89+ NPC chats and 15+ deliberate distortions spreading independent of the player, 7 threat fixations active. No real data on friend-building strategy was captured.

**Core finding (methodological)**: multi-word REPL commands (`chat <name> about <topic>`, `treat <name>`) sent through the fifo/drive.py harness are more failure-prone than the single-word or short commands other sessions relied on more heavily — worth a retry with more conservative command batching, or treating this goal as needing the interactive REPL directly rather than the fifo-driver pattern. **This result should be treated as a dropped run, not a game-design finding**, and is a good candidate to redo if the social-affinity system specifically needs testing.

---

## G7 — Antagonist (seed 107, 4 days) — CAUGHT

Escalated deliberately: 3 rumor-spreads (2 landed) → 1 silent, undetected rummage → 1 breakin, which was witnessed by the resident (Nan) and triggered an immediate scream and arrest by the constable. Game over via lock-up on Day 4.

**Core finding**: the justice system *does* catch flagrant physical crime (breakin) reliably, but the social layer is oddly disconnected from it — the player's standing barely moved (40→33) despite two successful rumor-plants being logged as lies, no NPC confronted the player beforehand, and the arrest narration was generic enough to conflate several different possible misdeeds. Rumor-mongering appears to carry no reputation cost at all for the player specifically, even though it visibly registers in the world state. **Standing and player-directed social suspicion are not fully wired up** — physical crime has teeth, social misconduct doesn't (yet).

---

## G8 — Survive with no job (seed 108, 16 days) — FAILED (evicted)

Planted a garden Day 1, rented a cottage (£12/week) immediately, survived on minimal tavern scraps for the 8-day garden-maturity window with essentially no margin (£8 buffer against £12 rent). It worked exactly once — then a late job pickup (Day 13) whose first shift landed Day 14 counted as an immediate miss, contributing to a 3-strikes dismissal on Day 16, on top of an eviction on Day 15 from an earlier rent shortfall. No recovery path existed once evicted.

**Core finding**: the free-garden strategy for surviving without a job is *real* but the margin is razor-thin and punishes any single miscalculation (a missed garden-tend day, one extra meal) with a cascade — eviction leads to worse sleep, which leads to worse everything, with no floor to catch a struggling player. There's also no income safety net at all for a jobless player: no favor requests, no loans offered to someone with nothing to offer back.

---

## G9 — Wrongly accused → clear name (seed 109, 14 days) — GOAL NOT ACHIEVABLE THIS BUILD

Tried to draw organic suspicion via loitering, following, and rummaging (no `--mystery` flag, relying on the always-on threat system). That didn't trigger anything resembling wrongful suspicion. The player then tried the opposite lever — making false public accusations against four different NPCs — which **did** tank the player's own standing from 40 to 4, as the town correctly disbelieved and turned on an accuser without evidence. But that's a different phenomenon (self-inflicted social damage from bad accusations) than the intended one (being wrongly blamed for someone else's crime).

**Core finding**: grepping the engine confirmed the code has the right *hooks* for this (`victim.wary_of.add(player.rid)`, a `wrongful` flag on `sim.player_jailed`), but nothing in a non-`--mystery` run exercises them — there's no crime for the player to be scapegoated for. **This goal needs a `--mystery` run where the player behaves suspiciously near the actual crime scene/timing** to have any chance of triggering the wrongful-suspicion path; it cannot be produced in a mystery-less sandbox. Worth a redo with that setup specifically.

---

## G10 — Build the best home (seed 110, 25 days) — PARTIAL

Reached a rented cottage (£12/week, Day 7) via barkeep wages but never accumulated the ~£120 needed to buy outright. The barkeep job was lost and re-taken three times due to a recurring sleep/shift-timing conflict (an 8-hour sleep after an evening shift overshoots the next 7-8am shift), each firing forcing a move to a worse-paying job and dropping standing (40→26→15). By Day 25 the player was broke and facing eviction again.

**Core finding**: the "3 missed shifts = permanent dismissal" rule is unforgiving and compounds — this is the third session in this batch (with G4 and G8) to independently hit the same job-dismissal/sleep-scheduling friction, which is a strong signal it's a systemic issue rather than one unlucky run. Net weekly income (~£28 after rent) leaves only a ~£7 buffer against any inefficiency, making the buy-a-home goal effectively gated behind flawless shift-timing across weeks, which the sleep granularity (whole-hour blocks) doesn't really support.

---

## Cross-cutting findings (the real payoff of this batch)

**1. The mystery/investigation loop is the weakest system tested.** Three of the ten goals touched it directly or adjacently (G1, G2, G9) and all three came back with the same root complaint: the game never *announces* that a crime is happening or has happened. Everything downstream — investigation, prevention, wrongful accusation — depends on a discovery signal that doesn't currently exist for the player.

**2. Job dismissal (3 missed shifts) is a recurring failure point, not a one-off.** It broke G4's courtship, G8's survival attempt, and G10's home-buying attempt independently — three unrelated goals, three unrelated seeds, same mechanic doing the damage. Combined with the whole-hour sleep granularity, shift timing is fragile enough that any secondary goal (courting, farming hard, saving aggressively) tends to collide with it.

**3. Physical crime is punished; social misconduct is not (yet).** G7 confirms the constable/justice system reacts hard to a witnessed breakin, but rumor-spreading and accusation-mongering by the player barely register on standing (G7), except when it's a *false public accusation*, which does land (G9) — suggesting the standing system responds to specific triggers rather than a general "town's opinion of you" model.

**4. Wealth-building and job-mastery are the two systems that worked exactly as designed.** G3 (7× wealth growth) and G5 (clean master-rank progression in 12 days) both delivered legible, satisfying, bug-free arcs — a useful contrast showing the life-sim economic spine is solid even where the mystery/justice spine is not.

**5. Bystander drama can wreck player goals with no visibility or counter-play.** G4's courtship collapsed because of betrayals between two *other* NPCs; the player had no way to see it coming or intervene. This is the flip side of the earlier casual playthrough's finding that bystander drama can *resolve in the player's favor* by luck (a rival arrested before it mattered) — here the same class of randomness broke a goal instead.

---

## Recommended follow-ups

1. **Add a crime-discovery event** (overheard gossip, a constable announcement, a victim's complaint) that fires early in `--mystery` runs so investigation/prevention goals have something to grab onto — this alone would likely fix G1, G2, and G9's core complaint.
2. **Loosen or add nuance to the 3-strike job dismissal**, or add partial-hour sleep granularity, given it independently sank three different goal-runs.
3. **Wire player standing to player-committed social misconduct** (rumor-spreading, false accusations) more consistently — right now only false public accusations and witnessed physical crime move the needle.
4. **Retry G6 (social butterfly)** with more conservative single-word command batching through the fifo harness, or drive it via direct stdin instead — the result this time is a dropped run, not a design finding.
5. **Retry G9 specifically under `--mystery`**, with the player deliberately loitering near the actual crime scene/timing, to actually test the wrongful-suspicion code path that exists but went unexercised here.

---

*10 full transcripts and per-game summaries: `g1_investigator.log`/`.md` through `g10_homebuilder.log`/`.md` in this directory. See [INDEX.md](INDEX.md) for the full file list, and [BATCH-RUNS-10.md](BATCH-RUNS-10.md) for the earlier headless (non-played) 10-seed batch.*
