# Hollow Hearth — Second 20-Game Batch: Checking the Fixes

*20 goal-directed played sessions (seeds 241–260), run specifically to verify
the 2026-07-07 fixes for the first batch's findings. Roster weighted toward the
fixes (doubled-up antagonist / survivor / wrongly-accused / cash-farmer /
befriend-deeply / victim-stance games) with 8 regression games covering the six
profiles and the economy. Driver: `goalplay.py` + `run20b.py` → `roster2.json`.
Build: commit b2fee18.*

## Verdict at a glance

| Fix | Result | Evidence |
|-----|--------|----------|
| **D — slander costs standing** | ✅ **Strongly confirmed** | both antagonists ruined to **standing 0** (17–20 lies exposed each), still rich (£137–140) — the town turned on them |
| **E — jobless survival floor** | ✅ **Confirmed** | both survivors alive at £6.5 (25 day-labour stints + parish relief each); relief also caught 6 other broke players |
| **F — farmhand fieldwork counts** | ✅ **Strongly confirmed** | both cash-farmers reached **master rank at £133.7 / £141.7** (was £18, demoted-then-fired) — no demotion for tending crops |
| **A — wrongful suspicion reachable** | ✅ **Works, seed-dependent** | prowl telegraph fired in q06, q18, q20; the dedicated q05 missed on plot timing |
| **B — personal casting** | ⚠️ **Mechanic works, not organic** | **10/10 with forced friend-ties**, **0/10 organically** — needs broad friendships a 25-day run can't build |
| **C — household ravage** | ⚠️ **Mechanic works, not organic** | 3/8 with a seeded grievance; 0 in the victim-stance runs — provocation didn't spawn a lethal arc |
| Regression (6 profiles + economy) | ✅ **Healthy** | 4 player-named preventions, all profiles playing, job mastery £138.7, no crashes |

---

## The fixes that landed cleanly (D, E, F)

**D — player slander now has teeth.** Both antagonist runs (q01, q02) drove the
serial rumour-monger's **standing to 0** — 20 and 17 lies traced back to them,
each surfacing "*Word's got round that YOU started the ugly talk… your own name
pays for it*." In the first batch the identical playstyle left standing at 38.
The town now marks a spreader of poison, exactly as a physical criminal is
marked. (They stay rich — £137–140 — which is right: it's their *name*, not
their purse, that pays.)

**E — no one starves in the gutter any more.** Both no-job survivors (q03, q04)
lived to the day cap at **£6.5**, each doing **25 day-labour stints** and taking
**parish relief** twice. And the floor caught players it wasn't even aimed at:
six other games logged parish relief when a run of bad luck (befriending,
accusing, getting fired) left them broke. The £0.5 one-week-from-eviction spiral
of the first batch is gone.

**F — a farmhand can work their own land.** The two cash-farmers (q07, q08),
holding the estate post *and* planting/selling their own turnips, reached
**master rank with £133.7 and £141.7** — and were never demoted for the days
they spent farming instead of on the estate shift. Compare the first batch's
lone farmer: £18, demoted, then fired. The two economic engines now combine
gracefully for the trade they belong to.

**A — the constable's eye turns on a prowler.** The wrongful-suspicion telegraph
("*what takes you prowling about … the first the town will blame if it comes*")
fired whenever a player lurked a threatened victim during a live plot — seen in
q06, q18, and q20. It's **timing-sensitive**: the dedicated q05 run missed
because its plot collapsed before the prowl window opened. Reachable now, where
before it was effectively unreachable.

## The two that need more than a fix (B, C)

Both mechanics are **correct in isolation** — their unit tests pass, and a forced
setup fires them reliably — but this batch shows neither arises in *organic*
played runs, and the honest reason is the same: the precondition is a rare
intersection.

**B — personal casting.** A decisive test settled it: with **6 forced friend-tier
ties, the act-3 recast lands on a loved one 10/10** (the telegraph fires every
time). But across 10 organic befriend-deeply runs it fired **0/10**. The cause is
mechanical, not a bug: reaching friend-tier (trust ≥ 25) takes ~6–7 treats on one
person, and £20 of starting coin buys ~10 treats total — so a 25-day run can
build a *couple* of real friends at most, and the crime's motive web rarely
happens to include one of those two. Personal casting needs the player woven
**broadly** (many friend-tier ties), which is a long-campaign investment, not a
three-week one. *(This also corrects the first batch's addendum, which mis-read a
generic "curdled in the valley" line as the telegraph.)*

**C — household-as-hostage.** The tier-7/8 ravage fires **3/8 when an NPC is
handed a strong grievance directly**, but **0** in the two victim-stance runs
that tried to earn one through play. Crying wolf at neighbours tanked the
player's own standing to 0 (finding D, working) and got them fired — but it never
made anyone *obsessive* enough to climb the ladder to their door. The threat
system deliberately de-escalates most arcs; a lethal one aimed at the player is
rare by design, and provocation-by-accusation isn't a reliable way to summon one.

**What this means:** both features are reachable and both work — they are
*special-occasion* systems (the mystery turns personal; your home is violated),
and right now the occasion is rare enough that ordinary play seldom meets it.
Making them common would mean a **1.1b tuning decision** — bias the act-3 recast
harder toward a woven-in player's ties (or seed a loved-one grievance), and let
sustained provocation build a player-aimed arc faster. Neither is a bug to patch;
both are dials to turn if you want these moments to land more often.

## Regression — the core held

The eight regression games confirm nothing broke: **four player-named
preventions** (q13 textbook, q15 unreliable, q18 the dedicated prevent run, q20
hidden-opportunity), all six profiles generating and playing, **job mastery to
£138.7**, and the discovery signals firing throughout. The frame/confession/
contested runs reached 1–3 clues without closing — the expected "collapses to
2/3, prevention is the reliable win" shape of the emergent mystery, unchanged.

## Follow-ups

1. **Decide whether B and C should be common or stay rare.** If common: bias the
   act-3 recast toward a woven-in player's ties (and/or inject a loved-one
   grievance edge), and speed a player-targeted arc under sustained provocation.
   If rare-by-design: leave them, and treat the unit tests + forced batteries as
   sufficient coverage.
2. **Harness:** a genuinely broad-befriending policy (work for income, treat 6+
   people to friend-tier over a full campaign) would exercise B organically — the
   current driver can't fund it in 25 days.
3. Everything else from the first batch's ranked list is **done** (D, E, A, F)
   and confirmed here across fresh seeds.
