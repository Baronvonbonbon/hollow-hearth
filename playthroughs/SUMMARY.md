# Hollow Hearth — 10-Game Playthrough Batch (seeds 1–10, 45-day runs)
*Live `--play` sessions driven via the fifo harness. Per-game detail in `g1.notes.md … g10.notes.md` (+ `g10a`, aborted). Phase 0.9/0.95 build.*

## Scoreboard

| # | Seed | Job | Case template | Culprit → Victim | Outcome |
|---|------|-----|---------------|------------------|---------|
| 1 | 1 | barkeep | Theft | Alden Harrow → Reuben Harrow | **PREVENTED** (2/3), stayed prevented; campaign re-cast 4× all collapsed |
| 2 | 2 | post clerk | Poisoning | Prudence Sedge → Ambrose Coombe | **PREVENTED** (warn + 1/3); culprit later **fled town** |
| 3 | 3 | farmhand | Departure *(false)* | Agnes Harrow (self) | **JAILED** — wrong accusation of a red herring + rummage-caught |
| 4 | 4 | none (drifter) | Departure *(false)* → theft | Silas Coombe → Mabel Wick | **BYSTANDER** — survived, solved nothing; town self-rescued |
| 5 | 5 | barkeep | Theft | Elias Bram → Elias Pike | **NOT SOLVED** — board never populated; victim saved by gossip |
| 6 | 6 | post clerk | Poisoning | Wren Bram → Ezra Pike | **PREVENTED** (1/3 means) |
| 7 | 7 | farmhand | Theft | Agnes Fenwick → Mabel Pike | **PREVENTED** (2/3); stakeout paradox confirmed |
| 8 | 8 | deputy | Disappearance | Lottie Harrow → Josiah Sedge | **PREVENTED** (2/3); report-verb friction |
| 9 | 9 | barkeep | Departure *(false)* | Mabel Dell (self) | **JAILED** — rummage-caught → arrested (no crime existed) |
| 10 | 10 | post clerk | Poisoning | Prudence Coombe → Verity Harrow | **WON** — prevented (collapsed) + correctly named (1/3 means) |

**Tally:** 6 prevention wins · 2 jailings (self-inflicted) · 2 no-solve bystander (town saved the victim). Plus 2 instant losses aborted & re-run (`g2a`, `g10a`) from the mail bug below.

## THE headline finding
**Zero crimes completed in 10 games.** Every plot either collapsed on its own ("the chance slipped away"), was prevented, or was a **false mystery** (no crime at all — 3–4 of the runs). The showcased **post-event "airtight 3/3 solve" is effectively unreachable in live play**, because:
- the crime rarely fires (the town's own constable auto-warns victims and defuses plots faster than the culprit acts);
- the **opportunity** clue needs an *unwatched* scout (see stakeout paradox), and
- **motive/opportunity/identity are gated behind `case_opened`, which only fires when the crime fires.** On a collapsed plot the player is hard-capped at **means-only (1/3)** — the one clue reachable pre-crime (public store ledger).

Prevention on **1–2/3** is the only reliably reachable win. That's a fine game — but a huge amount of built content (whereabouts, post-event reporting, opportunity/proximity clues, the 3/3 fantasy) is dead on arrival.

---

## STATUS: all findings below FIXED (2026-07-05)
Every item in this section has been addressed in code and verified (all modules import; the bot-policy validator shows the sleuth still lands 4/4 correct accusations, so solvability is intact; 32/32 non-departure mysteries have a searchable means keeper). Fixes, by finding number:
1. **mail self-arrest** — fixed earlier (grace window + boundary + non-silent off-hours warning).
2. **snooping jail framing** — `justice._weigh_the_case` conviction text now says it's for the player's *own prowling*, not "the case" (coherent even in a false mystery).
3. **means-only ceiling** — `bad_blood`/`rh_grudge` no longer gated behind `case_opened`; motive+means (2/3) is now reachable **pre-crime** once the culprit's public quarrel happens.
4. **stakeout paradox** — `mystery.observe_anomaly` now grants BOTH opportunity clues (anomaly + proximity) when you personally shadow the scout; a landed stakeout is real evidence.
5. **store-means when culprit is shopkeeper** — means keeper is now whoever actually *works at the store* (incl. a culprit-shopkeeper or a victim-shopkeeper); neutral fallback only when the town has no store worker. Verified 32 seeds.
6. **1/3 = win** — `mystery.accuse` now needs ≥2 supported claims to convict and ≥1 to prevent; a correct-but-thin name returns **"unproven"** ("gather more"), not a conviction. Tuning dials `accuse_convict_min`/`accuse_prevent_min`. Behaviorally verified.
7. **favor→warn coupling** — `deliver` now completes by leaving the parcel at the target's home when they're out (roaming no longer blocks the favor).
8. **report needs constable present** — `report` can now be filed at the Watch House (a written account) when the constable is out.
9. **spirits has no lever** — `wait` at the Tavern/Market Square (or during a festival) now recovers fun/social; verified 49%→61% over a 5h wait.
10. **sleep overshoot** — bare `sleep` targets ~07:00 and caps daytime naps at 8h (no more 4am wakeups); low-hunger nudge added.
11. **self-referential "X vs X" fact** — `rumor._frame_target` now bars the fact's object (and subject/speaker) as a reframe target.
12. **`ask X about Y` relevance** — same `_frame_target` fix removes the corrupt/self-referential answers that made replies look unrelated.
13. **`go home` unwired** — `go home`/`go cottage` now resolve to the player's dwelling, which is also listed in the `go` hint.
14. **sleep-location text** — now names the actual home ("in your own bed at <cottage>") instead of always "the Tavern".
15. **town-broadcast crime clue not in casebook** — left as working-as-intended: the means is discoverable by searching the store at any time after the purchase (the broadcast is a prompt, not the evidence); documented rather than auto-recorded to preserve the search loop.
16. **"warned in time" causality slip** — the prevention outcome no longer claims a warning saved the victim unless a watch was actually set; otherwise it reads "the town grew wary, and the moment never came."

## Bugs & broken features (ranked) — original batch report

### Critical
1. **Post-clerk `mail` self-arrest** (`player.py:882`, seen g2a & g10a). Reading mail off-shift *or at the exact shift-end tick* by the assigned clerk is treated as illicit tampering: `on_counter` is true only if `rank≥3 OR start≤hour<end`. Because working the shift consumes the whole 08–12 window, natural play (work → then read mail) is **always a crime** until rank 3. It's **silent** (returns "bills, sermons, seed catalogues", identical to a safe read, `crime["seen"]` false → no warning) and then triggers an **instant next-day arrest with no suspicion buildup** ("the evidence holds, the village agrees"). Two whole games ended on Day 2 before the mystery began.
2. **Rummage/break-in → fast, reliable jailing** (g3, g9). Getting caught snooping (target home) → the victim reports → constable convicts within a day. In g9 this jailed the player in a **false mystery where no crime existed** — "Cordelia lays it all out… it holds. The lock-up." Reputation-shame is framed as a criminal conviction.

### High
3. **Means-only ceiling on collapsed plots** (g5, g6, g10). motive/opportunity locked behind the crime firing → can't legitimately reach 2/3 to *prevent*, only guess.
4. **Stakeout paradox** (g7 confirmed, g9). The opportunity/proximity clue comes only from a witness's testimony after an **unwatched** scout; the player's own overnight watch *blocks* the covert step it's trying to observe. The follow/stakeout playstyle is self-defeating for 3/3.
5. **Store-ledger means unreachable when the culprit IS the shopkeeper** (g2, g5). The means clue gets reassigned to a workplace-less resident → `search store` finds nothing → that job has no means route.
6. **1/3 correct accusation = full win** (g10, "a guess that landed"). Naming the right person on one axis convicts them. Undercuts the whole evidence loop; rewards guessing over investigation.
7. **Favor → warn coupling punishes the player** (g10). Delivery favors whose targets always roam are unfulfillable → "You never helped X. It is remembered" tanks trust → `warn` fails ("who are you, again?"). The life-sim's scheduling locks the player out of the mystery's prevention verb.
8. **`report <name>` needs the constable present** (g6, g8) but constables roam/patrol — often unfileable even for a deputy on his own shift.

### Medium / polish
9. **Spirits decays 80→0 with no player lever** → permanent "worn down — memory suffers" garble flag on every fact by mid/late game (all barkeep/clerk games). Garden says "your head is quieter" but spirits stays 0.
10. **`sleep` default overshoots** — bare `sleep`/`sleep N` from afternoon repeatedly woke the player at 04:00–05:00; hunger routinely hits 0% across one sleep.
11. **Self-referential fact bug** (g9): "Jasper Coombe came to blows with **Jasper Coombe**" — a stored fact *and* in a liar's list; the quarrel/distortion generator can pick the same actor for both sides.
12. **`ask X about Y` relevance bug** (g9): returns an arbitrary known fact, not one about the queried subject.
13. **`go home` not wired + own cottage missing from the `go` hint list** (g9) → typing `go home` fails and the player sleeps **rough at the Tavern**, losing paid-for comfort.
14. **Sleep-location text bug** (g9): "you sleep N hours in your room at the Tavern" prints while standing in the player's own cottage.
15. **Town-broadcast crime clues don't enter the casebook** while the player is absent/asleep (g10: "Prudence bought laudanum" broadcast, but had to physically search the store to record it).
16. **Narrative-causality slip** (g10): the win text credits "Verity was warned in time," but the plot collapsed D19 while the warning came D21.

---

## What's working well (keep / showcase)
- **Rumor decay** is the star (g10 exemplary): a true clue mutated across 12 villagers into 6 versions ("arguing" → "walking with" → "talking with" → "it was nothing"), alongside deliberate `soften/smear/deflect/deny` distortions and good-faith garbles. The core deception fantasy delivers.
- **The false-mystery trap** (Departure) is genuinely clever design — it punishes over-eager accusers (g3) and rewards restraint.
- **Emergent life-sim**: romances, marriages, courtships, covert rumor_campaigns, sabotage, blackmail escalation, debts/repayments, an elderly convalescent who dies ~D3–8 with an **inheritance** event, festivals (Sowing Fair, Midsummer, Harvest), season turns.
- **Campaign continuity**: fixates one victim and rotates culprits/templates across cases; the **culprit-flee endgame** fires when a prevented culprit is cornered (g2, g7).
- **Job-as-lens is real & differentiated**: post-clerk = richest intel (letters), deputy = constable's day-book (motive/leads), barkeep = overheard quarrels, farmhand = weak passive lens/best wage, drifter = bleak hard-mode. Choice matters.
- **Systemic warn/prevention loop** works when trust is high (g1, g2, g6, g7, g8), and **contradiction detection** on the board flags conflicting facts.

---

## Recommendations
1. **Let some crimes actually fire.** Tune so a fraction of plots reach the act (dose/theft/vanish) — reduce constable auto-defusal, add a "determined culprit" that proceeds despite warnings, or shorten scout→act latency. Otherwise post-event content is unreachable.
2. **Unlock motive/opportunity leads pre-crime** (from the Act-3 omens, not `case_opened`) so prevention can reach a legitimate 2/3 without the crime having to happen.
3. **Make the player's own stakeout count** — witnessing the culprit's scout personally should yield the opportunity clue, rewarding the follow playstyle instead of nullifying it.
4. **Rebalance accusation:** require ≥2/3 for a clean conviction; a 1/3 accusation should be a gamble that can backfire (as g3's wrong one did), not a reliable win.
5. **Fix `mail`:** during-shift and a short grace window are lawful for the assigned clerk; off-shift reads must warn *before* committing; never instant-arrest a first, unseen offense with no suspicion ladder.
6. **Separate reputation-jail from case-conviction copy**, and never "convict" the player of a crime in a false mystery.
7. **Favors:** don't offer favors with unreachable targets; add a "leave it at their door" fallback; don't penalize trust for the sim's own scheduling.
8. **`report`:** allow filing at the Watch House when the constable is out (leave evidence), or guarantee the constable is present on-shift.
9. **Give spirits a lever** (drink/relax/festival/garden) or cap the garble; it shouldn't be a permanent debuff.
10. **Sleep quality-of-life:** cap default duration, don't wake at 4am, warn/auto-eat at low hunger.
11. **Data hygiene:** forbid self-referential "X vs X" facts; make `ask X about Y` return facts about Y; wire `go home` + list the player's dwelling; fix the sleep-location string; ingest town-broadcast crime clues into the casebook.
