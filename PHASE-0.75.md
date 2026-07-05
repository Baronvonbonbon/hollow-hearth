# Phase 0.75 — The Playable Investigator (headless)

> **Status: ✅ BUILT** (all five workstreams, 2026-07-03). Play it:
> `python3 phase0/sim.py 42 7 --mystery --play`. Validate it:
> `python3 phase0/validate.py`. 24 tests in `phase0/tests/run_tests.py`.
> Baseline validation table (10 seeds × 7 days): bystander 7/10 crimes,
> 0 solves; sleuth 4/10 crimes, 5/10 correct accusations (4 pre-event);
> meddler 5/10 crimes without ever accusing.

Companion to `IMPLEMENTATION.md`, following `PHASE-0.5.md`. Decisions locked
with the designer (2026-07-03): **headless REPL before Godot**, **structured
graded claims** (Obra Dinn-style, correctness and evidential support graded
separately), **dynamic plot escalation**, **full consequences for wrong
accusations**.

Goal: a player can live inside the sim in text, investigate, and *solve* a
mystery — before or after it happens — and the impact of every player verb is
validated by bot-player metrics, not vibes.

## Workstreams

### W1 — Structured facts & contradictions
- `Fact` gains `kind` (sighting | alibi | clue), `day`/`phase` (comparable
  time), `heard_from` (provenance). Organic mutation can corrupt day/phase —
  garbled rumors create *false* contradictions, on purpose.
- `contradicts(a, b)`: same subject, same day+phase, different located places.
  The culprit's fabricated alibi mechanically contradicts the scout-night
  sighting — the deduction moment emerges from the sim, not from authoring.
- NPCs use it lightly: a listener who holds a better-sourced contradicting
  fact rejects the new one and trusts the teller less.

### W2 — Asking (pull, not just push)
- `rumor.ask_about(asker, teller, subject)`: pulls the teller's best fact
  about a subject — through the deception pipeline, so answers can be lies.
- **Asking leaves tracks**: with a dialable chance the subject hears someone
  has been asking around → suspicion spike, wary-of the asker. Investigation
  is visible to the investigated.

### W3 — Plot registry & escalation (mundane → lethal)
- `plots.py`: plot templates as data over the existing Goal/Step machinery.
  - Tier 0 `rumor_campaign` — deliberately ruin a rival's name.
  - Tier 1 `blackmail` — extort a secret-holder; visible wealth flow is the evidence.
  - Tier 2 `sabotage` — wreck a rival's workplace at night; an *unattributed*
    whodunit fact ("the mill was wrecked — by whom?").
  - Tier 3 `harm` — the existing Disappearance plan.
- **Escalation daily check**: betrayal → rumor campaign; public humiliation →
  sabotage; a bled-dry blackmail victim → *harm against the blackmailer*.
  Plots spawn plots; the sim writes multi-act stories. (Escalated harms are
  emergent drama — the authored, solvability-proven case remains the cast one.)

### W4 — The player, the casebook, the board
- Player = a real resident (relationships, standing, access rules apply),
  excluded from AI/casting. Commands cost sim time.
- Verbs: `look go wait talk ask follow search warn spread casebook board
  accuse` — each mapped to existing systems (`follow` trips tail detection;
  `spread` reuses deliberate variants; `warn` feeds systemic prevention).
- **Clue elicitation is behavior-gated**: a clue becomes obtainable only after
  the plot step that creates it has actually happened (the store ledger exists
  once the culprit really bought the means). Pre-event solving is therefore
  possible and honest.
- **Board**: typed claims per suspect (motive / means / opportunity / who),
  marked supported / unsupported / contradicted strictly from facts the player
  holds. `accuse` before the event = prediction (correct → constable vigil +
  warning, the systemic prevention path; wrong → slander: the accused
  confronts you, standing drops, the real culprit is alerted and adapts).
  After the event = resolution, graded on WHO correctness *and* support.

### W5 — Bot players & impact validation
- `bots.py`: policies over the same command layer — `sleuth` (ask/search/
  follow/accuse), `shadow` (follow only), `meddler` (rumor warfare + warnings),
  `bystander` (control). `validate.py` runs them across seeds and reports
  solve rate, prevention rate, false accusations, days-to-solve.
- Acceptance: sleuth ≫ bystander on solve rate; meddler measurably shifts
  outcome distribution; every verb's absence degrades some metric.

## Exit test
Play one run yourself and: (1) catch the culprit's alibi contradicting a
sighting on the board, (2) accuse correctly *before* the strike and watch
systemic prevention fire, (3) accuse wrongly in another run and eat the full
social cost while the culprit goes quiet. Then `validate.py` confirms the
same loops statistically.
