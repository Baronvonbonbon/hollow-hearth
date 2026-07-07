# PHASE 1.3 — Hearts: affairs, jealousy & partings

*Design of record. Prompted by the casual 100-day playtest (see
`playthroughs/CASUAL-100.md`), which surfaced the double-marriage bug and the
thinness of the romance layer. Ratified by the user via AskUserQuestion
(2026-07-07): **player fully involved · full soap · occasional · jilted suitors
carry a grudge**.*

## The gap

Romance today is a one-way ratchet: unattached mutually-attracted pairs court, then
marry, then `locked` forever (only death parts them). Secret affairs (`tryst`
goals) exist but are shallow — they raise attraction and leak a rumor, and nothing
comes of them: no jealousy, no discovery-with-teeth, no parting, no remarriage.
Love triangles are actively *suppressed*. The town can fall in love but never fall
out of it.

## The build

A new `engine/hearts.py` owns an **affair → jealousy → parting → remarriage**
lifecycle as a small set of bounded, dialable arcs (`sim.affairs`), plus a reusable
parting primitive on the sim. Everything routes into machinery that already exists
(drives/grievance → threat ladder; rumor delivery; moods; the director's arc cap),
so a betrayed spouse can already turn dangerous, and a parting already lays grief.

### The parting primitive — `sim.dissolve_partnership(a, b, reason)`
Unlock both bonds → `estranged` (a new emergent bond value; affinity floored
negative, attraction reset). The **home-owner keeps the home**; the one who moved in
returns to their `prev_home` (stashed at marriage in `sim.prev_homes`) or, failing
that, lodges rough. Lays a gloom mood memory on both, a chron `parting` beat, and
frees both to re-partner. Divorce, elopement, and the player's `leave` all call it.

### Affair lifecycle (`hearts.daily`, dedicated `stream("hearts")`, capped)
- **Formation** — occasionally seed an affair between a strongly-attracted pair
  where ≥1 is spoken-for and not already straying; spawns the covert `tryst` goal
  (night-meetings + leaked rumor, as today) and an affair record. Capped town-wide
  (`max_affairs`) → "occasional".
- **Discovery / jealousy** — when an affair rumor reaches the betrayed spouse (or a
  chance roll), mark discovered: the spouse gains a **grievance toward the rival**
  (`drives._ds`, → the threat ladder) and an affinity/trust wound toward the
  strayer; anger+gloom mood memories; a `betrayal` chron beat naming it. Once.
- **Resolution** — a mature/discovered affair resolves one of three ways:
  **elopement** (strayer leaves spouse for the lover → `dissolve` + remarry),
  **bust-up** (affair collapses → lovers feud and/or strayer reconciles with
  spouse), or **fizzle** (cools quietly). All dialable; elopement rare.
- **Jilted suitor** — a courtship broken by a rival wedding (the bug-fix path)
  now leaves the jilted party a real affinity wound toward both the wedded and the
  rival, and a seed of grievance. Drama, not a silent demotion.

### Player, fully involved
- **As the third party** — `court` may now target a married NPC (an affair): it
  builds attraction but `propose` still refuses until their marriage dissolves —
  the affair must mature and they must leave their spouse for you first.
- **As the betrayed** — if the player's spouse strays, discovery gives the player a
  telegraphed notice and the jealousy grievance, plus verbs: `confront <name>`
  (spouse or rival — a scene with consequences), `forgive <name>` (cool the wound,
  maybe save the marriage), `leave <name>` (player-initiated parting → `dissolve`).
- **Remarriage** — once parted, both player and NPC are eligible to court and wed
  again.

### Full-soap extras
- **Reconciliation** — an estranged pair may, rarely, warm back and re-partner.
- **Kin take sides** — a wronged spouse's family gains an affinity wound toward the
  strayer/rival.
- **Contested home** — handled by the owner-keeps-it rule in the primitive.

## Invariants & guards
- Marriage stays **exclusive** (the 1.3-motivating bug): no one holds two `partner`
  bonds; every wedding clears other courtships (`_break_courtships`).
- **Bounded**: `max_affairs` cap + low daily formation chance = "occasional".
- **Determinism**: affair rolls draw from `stream("hearts")`; NPC-behaviour change
  shifts headless baselines (like 1.1b) — run-to-run determinism holds, guarded by
  the test suite + cross-process test. `--classic-clues` remains the frozen clue-
  graph pin (unaffected).
- New state snapshotted: `sim.affairs`, `sim.prev_homes`. New `estranged` bond
  rides the generic rel serialization.

## Milestones
- **1.3a** — parting primitive + `estranged` bond + jealousy injector + jilted
  grudge + tuning `Hearts` + snapshot. (foundation, tests)
- **1.3b** — `hearts.py` affair lifecycle (formation/discovery/resolution), daily
  hook, cap. (NPC drama, tests)
- **1.3c** — player verbs (`leave`/`confront`/`forgive`) + affair courtship of a
  married NPC + player-as-betrayed telegraph. (tests)
- **1.3d** — reconciliation + kin-take-sides. (tests)
