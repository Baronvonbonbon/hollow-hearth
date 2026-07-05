# Design Document — *Hollow Hearth* (working title)

> A slice-of-life town simulator where you're a newcomer piecing together a
> hidden truth from what you witness. Every town is procedurally generated;
> every resident has a history, a role, relationships, and a daily life that
> unfolds — and changes — on its own.

**Status:** initial design. Built on these assumptions (change any and I'll revise):
> - **Player POV:** embodied newcomer/investigator, isometric 2.5D
> - **Mystery model:** templated mysteries cast onto random residents
> - **Engine:** Godot 4
> - **Scope:** solo hobby project → aim for a fun *vertical slice* first, architected to scale
> - **Tone:** cozy with a dark undercurrent (Sims warmth on the surface, quiet dread underneath)
> - **Setting/era:** early-1900s village — *chosen to protect the mechanic* (no phones/GPS/cameras
>   means "limited knowledge" is free and diegetic; letters & telegrams become physical evidence)
> - **Player model:** *embedded resident* — you live in town with a **job and a daily schedule**; the
>   opening arc is finding your footing (your role, your routine) as the mystery seeps in
> - **Player agency:** *active participant* — you anticipate events and try to **stop or help** them;
>   residents can **die** or have their plots foiled/aided by your interventions
> - **Mystery spread:** propagates socially — travels person-to-person through what each resident
>   actually knows, **mutating into misinformation** as it passes along the relationship graph
> - **Stakes:** soft deadlines — no global clock, but opportunities are time-sensitive & missable

---

## 1. Pillars (what must be true for this to work)

1. **A town that feels alive without the player.** Residents act on needs,
   schedules, and relationships whether or not you're watching. Stories emerge
   from their interactions, not from scripts.
2. **Knowledge is earned, never given.** You only know what you've witnessed or
   been told. Testimony can be wrong, biased, or partial. The mystery is solved
   by *reconciling* facts, not by reaching a marker.
3. **Every playthrough is a different town and a different telling.** The people,
   their histories, the map, and the shape of the mystery are re-rolled each run.
4. **Small and legible beats big and opaque.** A 20-person town where you can
   learn everyone beats a 200-person town that's a blur. Depth over headcount.

## 2. The three reference DNA strands

| Reference | What we take | What we deliberately don't |
|---|---|---|
| **The Sims** | Need-driven agents, autonomous lives, rich relationships, emergent drama | Player-as-god micromanagement; building/decorating as the core loop |
| **Blade Runner (1997)** | Each playthrough differs; you're an investigator among suspects; ambiguity | Fully random culprit with no authored craft (too risky — see §6) |
| **Return of the Obra Dinn** | Deduce from partial evidence; a casebook you fill in; the satisfaction of *fitting* | Frozen time; a single fixed puzzle |

## 3. Player fantasy & core loop

You **move to** the town as an outsider and have to *make a life* here: you take a
**job**, settle into a **daily schedule**, and slowly find your place. That ordinary
routine is also your window on the town — and something here is wrong. As you work,
gossip, and watch, you begin to sense trouble coming, and you get to decide whether
to look away or to step in.

**The two intertwined loops:**

*Investigate & deduce (the Obra Dinn thread)*
1. **Live** — go to work, follow your routine; your **job** feeds you information (§3.1).
2. **Observe & engage** — notice patterns, absences, tensions; talk, ask, follow, search.
3. **Record** — facts, contradictions, and relationships land in your **Casebook**.
4. **Deduce** — connect facts on a board; the game surfaces contradictions and gaps.

*Anticipate & intervene (the new active thread — §6.7)*
5. **Foresee** — soft foreshadowing (an ominous rumor, a worried remark, rising tension on
   a relationship) warns you that *something* may happen soon — but not exactly what or when.
6. **Act** — try to stop or help it: warn a target, be present, confront someone, broker peace,
   or **steer the rumor mill** yourself. Residents can be saved — or die — based on what you do.
7. **Live with it** — the town diverges from your choices; new facts and threats emerge.

**Session shape:** real-time sim with pause + speed controls (pause / 1× / 2× / 3×).
Days pass; the town keeps living; opportunities (a festival, a funeral, someone
leaving town, *a threat maturing*) are time-sensitive — which is where the stakes live.

### 3.1 Your job = your lens (the "learning your role" hook)

You need work, and *which* work you do shapes what you can learn and where you can go.
The job is a **mechanic, not flavor** — it's your information and access channel:

| Job | What it reveals / grants |
|---|---|
| **Postman** | The *flow of correspondence* — who writes to whom, parcels, return addresses |
| **Barkeep / innkeeper** | Loose-tongued **gossip**, who drinks with whom, who's flush or desperate |
| **Doctor / apothecary** | Injuries, illnesses, what people quietly buy — bodies don't lie |
| **Gravedigger / sexton** | Deaths, burials, what the town would rather forget |
| **Shopkeeper** | Who's buying what (rope, tickets, mourning clothes) — purchases as tells |
| **Schoolteacher / clergy** | Families' inner lives, confessions, children's unguarded truths |

The opening arc — settling in, earning trust, learning the rhythm of your role — *is* the
onboarding, and it doubles as the reason your knowledge is naturally partial. A different
job on a different run means a genuinely different way into the same town.

> **Life-sim depth is deliberately light:** you budget **work hours and money**, not a wall of
> needs bars. Money funds travel, favors, and searching; work hours are the time you must
> spend *not* investigating. That's the whole life-sim tax — the focus stays on people.

## 4. Residents — the heart of the sim

Each resident is an autonomous agent. Data-driven so content scales without code.

### 4.1 Anatomy of a resident
```
Resident
├─ Identity      name, age, pronouns, appearance seed (layered sprite)
├─ Personality   trait tags (e.g. Warm, Secretive, Ambitious, Anxious) + values
├─ Needs         energy, hunger, social, hygiene, fun, money  (Sims-style drives)
├─ Role          occupation → workplace, work hours, income, skills
├─ History       generated life-events (born-here/moved-in, marriage, loss, feud, debt…)
├─ Relationships directed edges to others: type + affinity + shared history
├─ Memory        facts known + events witnessed  (← the clue substrate)
├─ Schedule      daily routine derived from role + needs + relationships
└─ Secrets       0..n hidden facts; some are clues, some are red herrings
```

### 4.2 Behavior: need-driven utility AI
Each tick, an idle agent scores candidate actions by how much they satisfy
current needs, weighted by personality, schedule, and location. It picks the
best-scoring valid action (go to work, eat at the café, visit a friend, sleep).
This is what produces *plausible* lives cheaply — no hand-authored scripts.

- **Schedules** give structure (the baker opens the bakery at 6am); **needs**
  add variation (a lonely baker detours to a friend; a broke one skips lunch).
- **Co-location triggers interactions.** When two agents share a space, a social
  interaction may fire based on their relationship + traits, nudging affinity and
  writing a **memory** on both ("argued with Mara at the market, Tuesday").

### 4.3 Relationships as a living graph
A directed, typed graph (family / friend / rival / romantic / professional / secret).
Edges carry affinity (−100..+100) and a short shared-history log. Relationships
drift over time from interactions and events — friendships cool, rivalries flare,
romances form. This graph is both the drama engine *and* the mystery's connective
tissue (who would cover for whom, who benefits, who was seen together).

## 5. Emergent stories & world events

The sim continuously writes a **Chronicle** — a log of meaningful moments
(a fight, a reconciliation, a birth, someone skipping town). The player only ever
sees the slice they witness, but the full log exists for debugging and for the
mystery to hook into.

**Event tiers**
- **Scheduled** — calendar beats: market days, festivals, seasons. Predictable rhythm.
- **Random** — accidents, arrivals, illnesses, weather, a shop closing. Injected by a
  pacing director that watches for lulls.
- **Emergent** — arise from state: two rivals hitting rock-bottom affinity brawl;
  a debt coming due; a secret romance discovered. No script — just consequences.

A lightweight **Director** keeps pace: it throttles chaos, ensures quiet stretches
and spikes, and can nudge mystery-relevant events to keep clues surfacing.

## 6. The mystery layer (the crux)

This is the highest-risk system, so the design deliberately picks the **templated**
approach: authored *skeletons* cast with procedurally chosen residents. It gives
Blade-Runner replay variety while staying solvable and shippable.

### 6.1 Mystery templates
A template is a reusable structure, e.g.:
- **The Disappearance** — someone vanished; was it flight, foul play, or an accident?
- **The False Face** — a resident is not who they claim to be.
- **The Old Debt** — a past wrong is being repaid in the present.
- **The Quiet Death** — a death ruled natural wasn't.
- **The Buried Feud** — two families' shared secret resurfaces.

Each template defines:
```
MysteryTemplate
├─ Roles          culprit, victim, witnesses[], beneficiaries[], red-herrings[]
├─ CastingRules   trait/history/relationship constraints for each role
├─ ClueGraph      nodes (facts/evidence) + edges (what unlocks/implies what)
├─ Placements     how each clue is embodied: object, document, testimony, observed behavior
└─ Resolution     the conclusion(s) the player must support to "win"
```

### 6.2 Casting & clue-planting at worldgen
1. **Cast roles** onto real residents whose traits/history/relationships fit the
   constraints (the culprit needs motive; the witness needs to have been *there*).
2. **Wire clues to real history** — evidence points at facts that are genuinely
   true in this town's generated backstory, so it holds together.
3. **Embody each clue** as something discoverable: a testimony a resident will give
   (maybe unreliably), a document in a location, an object, or an observable pattern
   (X is never home on Thursdays).
4. **Validate solvability** — because it's a graph, we can prove a path exists from
   the player's starting knowledge to the resolution before the run begins. If not,
   re-roll placements. *This guarantee is why templated beats fully-procedural.*

### 6.3 Investigation verbs
- **Talk / ask about [person|place|event]** — testimony (with reliability/bias).
- **Observe / follow** — establish facts by witnessing (unimpeachable but costly in time).
- **Search a location** — find objects/documents when you have access/trust.
- **Cross-reference** — the Casebook flags when two facts contradict.

### 6.4 Deduction & the Casebook (the Obra Dinn beat)
- **Casebook**: everyone you've met, facts learned (each with source + confidence),
  and a relationship map that fills in as you discover edges.
- **Deduction board**: drag facts together to form claims ("Wren was at the mill the
  night Alde vanished"). The game marks claims as *supported*, *contradicted*, or
  *unsupported* based on the facts you actually hold — never revealing ground truth.
- **Commit**: assemble who / how / why. Grade the ending on correctness and evidence.
  Wrong-but-plausible conclusions are possible and interesting — the town reacts.

### 6.5 Unreliability = the fun
Testimony carries bias (a loyal friend shields the culprit; a rival over-accuses).
Two honest witnesses can conflict because each saw only part. The core pleasure is
reconciling partial, slanted accounts into a coherent truth.

### 6.6 Rumor propagation & misinformation (information as a living system)

Facts don't sit still — they *travel*. Knowledge spreads person-to-person along the
relationship graph, and it **mutates** as it goes.

**How a rumor moves**
- When two residents interact socially, they may **exchange knowledge** they hold. What
  passes depends on relationship (you tell friends more), trait (a gossip spreads freely; a
  secretive one hoards), and the juiciness of the fact.
- Each hop can **distort** the fact: names swapped, details dropped, certainty inflated
  ("seen near the mill" → "did it at the mill"). A fact carries a *fidelity* that degrades,
  so the town ends up holding many **variant** versions of the same underlying truth.
- The player learns things by being in the right social position — which is exactly why the
  **job (§3.1)** matters: it plugs you into particular streams of the rumor network.

**The player as a node — you can push back on the current**
You're not just a receiver. You can **inject information** into the network as intervention:
- *Plant a true warning* to save a likely victim ("the doctor should look in on Alde").
- *Seed a lie* to bait or corner a culprit, or to protect someone by misdirection.
- *Withhold or confirm* to shape who believes what.

Consequences are emergent and not always controllable — a lie can spread further than you
meant, or reach the wrong ears. That moral-grey, reap-what-you-sow quality is a feature and
fits the cozy-with-a-dark-undercurrent tone. (This is a powerful system; in the build it lands
**after** the receive-only rumor loop is solid — see `IMPLEMENTATION.md`.)

### 6.7 Anticipation & intervention (and how we keep it solvable)

Threats **mature over time** rather than firing instantly. A brewing event has a short
**precursor chain** — the culprit acquires means, opportunity, and resolve over several days —
and each precursor emits **soft foreshadowing** (a purchase, an absence, a bitter remark, a
spike of tension on a relationship edge). The player who reads these signals can act *before*
the event resolves.

**Intervention outcomes** — acting on a threat branches it:
- **Prevented** — you disrupt a precursor (warn the target, remove the means, defuse the feud).
  The event doesn't happen; the *reasons behind it persist*, so the trail is still there to follow.
- **Altered** — you change who/how/when, spawning new consequences and new clues.
- **Unnoticed / too late** — the event resolves; someone may die; the aftermath becomes evidence.

**Solving the intervention-vs-solvability tension.** If clues lived only on the *event*, letting
the player prevent it could erase the mystery. So:
> **Clues attach to causes and relationships, not just to outcomes.** Motive, means, history,
> and the social graph exist independently of whether the event fires. Prevention removes a
> *tragedy*, not the *truth* — you can still reconstruct what would have happened and who was
> behind it. The generator's `Solver` (see §6.2) validates a solution path over these persistent
> causal facts, so the case stays solvable whether or not the player stops any given event.

This makes the fantasy coherent: **you can be a good enough investigator to prevent the tragedy
*and still* fully understand it** — arguably the best ending the design can offer.

## 7. World & presentation (isometric 2.5D)

- **Iso tile grid** with Y-sort depth sorting; free-scroll + zoom camera.
- **Buildings**: enterable (scene swap into an interior) or cutaway roofs. Start with
  scene-swap interiors — simpler and reads clearly.
- **Characters**: layered sprites (body / hair / clothes / accessories) with palette
  swaps for cheap, varied procedural appearances. 4-direction to start; 8 later.
- **Readable town**: named buildings, signposted roles, day/night lighting, weather.
  Legibility is a feature — the player must be able to *read* the town to investigate it.

## 8. Scope guardrails (vertical slice first)

**Minimum lovable slice:**
- ~12–20 residents, one small town map, ~6 building types.
- Full need/schedule/relationship sim with visible emergent moments.
- **One** mystery template, end-to-end, guaranteed solvable, with the Casebook and
  a satisfying resolution.

If that slice is fun for 30 minutes, the concept is proven and everything after is
content and polish. If it isn't, no amount of extra residents will save it.

## 9. Resolved direction & remaining open questions

**Now decided (see assumptions block up top):**
- *Player model* → **embedded resident**: you have a job and a schedule; the opening arc is
  learning your role in town as the mystery seeps in.
- *Player agency* → **active participant**: you anticipate events and try to stop/help them.
- *Death & permanence* → **yes, residents can die** and have plots foiled/aided by the player.
- *Mystery spread* → **social propagation with misinformation** (see §6.6).
- *Player identity* → **blank slate**; discovering your place in the town is part of the hook.
- *Stakes* → **soft deadlines**; *tone/setting* → **cozy-but-uneasy early-1900s village**.

**Still open (the clarifying questions this pivot raises — being asked now):**
- **How you *anticipate* events** — how much does the game telegraph that something's coming?
- **What your job *does*** — pure flavor, or your information/access channel (and time cost)?
- **Life-sim depth** — do you manage needs (energy/hunger/money), or is the schedule lightweight?
- **Do you spread rumors too** — can the player weaponize misinformation as an intervention tool?

**Design tension to solve (flagged, not yet resolved):** if the player can *prevent* the very
events that generate clues, the "guaranteed solvable" property gets harder. Likely answer:
clues attach to *causes and relationships* (which persist) rather than only to the event itself,
and preventing an event becomes a branch/outcome rather than a dead end. Revisit in §6.

See `IMPLEMENTATION.md` for how to actually build this, phased for a solo dev.
