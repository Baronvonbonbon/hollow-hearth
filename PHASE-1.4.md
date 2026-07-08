# PHASE 1.4–1.5 — The Living Valley: consequences, inheritance, rivalry, children, aging & warmth

*Design of record. The direct continuation of Hearts (`PHASE-1.3.md`). Prompted
by asking "what other soap-drama features?" after 1.3, then a run of playtests
that steered each choice. Ratified by the user via AskUserQuestion across the
build: **build the whole soap menu** (consequences + inheritance + children +
rivalry), **seed more people** (→ a market-town default), **slow aging with an
ongoing mortality curve and a player who can die of old age**, and finally a
**warmth pack** so the player can heal what all this breaks. Committed
c5606aa→5053197, on `origin/main`; 197 tests green.*

## The through-line

1.3 gave the town a dozen new ways for relationships to **sour** — affairs,
jealousy, partings, jilting. 1.4–1.5 turns that drama into **consequences that
feed the crime engine**, widens the cast into **families that are born, age, and
die**, grows the town large enough for all of it to breathe, and — last — hands
the player the tools to **mend** what the valley fractures. Every piece routes
into machinery that already exists (drives→threat ladder, rumor, moods,
inheritance, succession), and every piece is player-safe: the headless NPC
stream stays deterministic and, wherever a dial is off, byte-identical.

## The build

### 1.4a — Hearts consequences that feed the crime engine (`0e44d99`)
Turn the soap into *motive*. Three wirings, all reusing existing systems:
- **Affair → blackmail.** A privately-glimpsed tryst (`goals._do_tryst`) now
  registers as a `secret_lineage` held by the witness, so
  `plots.check_escalations` picks it up — a cunning/grasping witness can extort
  the strayer instead of exposing them.
- **Spurned → obsession.** A jilted suitor fixates on the beloved who wed
  another, and a strong affair snuffed in a bust-up can curdle into fixation —
  both seed the `obsession` drive that already climbs toward stalking.
- **Scandal → standing.** A discovered strayer's `reputation` takes a hit (the
  lover a smaller one), symmetric with how slander docks a name.
New dials: `hearts.scandal_rep_hit/scandal_rival_hit/jilt_obsession/`
`bustup_obsession/affair_is_leverage`.

### 1.4b — Contested inheritance as a motive spring (`6c481b2`)
A sizable estate can curdle into a grievance the mystery engine can cast on.
`sim._contest_estate()` (hooked from `_die` after the estate is split): whoever
got the lion's share — the in-married spouse, or a favoured co-heir — draws the
resentment of those cheated of it: an **estranged ex** cut out entirely, or a
grasping (greedy/proud) intimate left out of/galled to share the will. The
aggrieved gain a grievance toward the primary heir. A ready spring for the next
dark deed. Dials: `hearts.inherit_grudge_estate_min/inherit_grudge`.

### 1.4c — Courtship rivalry (`2013bfb`)
The pre-marriage counterpart to the affair. Courtship used to suppress *all*
triangles; now up to `bonds.suitor_max` (=2) hearts may openly vie for one
unattached soul (`_n_courting` relaxes the guard in `_romance_progress`).
Whoever they wed, the loser is jilted — and the jilt already carries a wound
plus a grudge toward the rival and a fixation on the beloved (1.4a), so a losing
suitor can curdle into the stalker of the one who won.

### The bigger town (1.4e, 1.4f, and the default flip)
The soap wanted a larger cast. Getting there was a two-part lesson.

- **1.4e — density scaling (`239888d`).** Adding bodies alone did nothing: the
  relationship seeds were *fixed counts*, so a bigger town was relationally
  *sparser* and the drama barely moved. Now `world._dens()` scales the seed
  counts (rivalries/friendships/debts/feuds/breakups) by population, `family_max`
  links a whole surname-clan as kin (more heirs, more sides to take), and
  `hearts._affair_cap()` scales with population. Dials: `world.density/`
  `density_baseline/family_max`. Byte-identical at the baseline size.
- **1.4f — victim-wariness scaling (`e2512ed`).** The **map hypothesis was
  disproven** — spreading homes wider changed nothing. The crime-suppressor at
  scale isn't crowding, it's the **rumour net**: a chattier town saturates the
  victim with alarming rumours (`goals.victim_wary_facts`) so plots collapse
  before they can fire. Fix: `_victim_wary` scales its threshold with
  population, restoring a bigger town's crime-firing to near-parity with the
  classic one. Byte-identical at the baseline size.
- **Default flip to a market town (`b1b5783`).** With both scalings in place, the
  default became ~26 souls (`n_working=18/n_idle=8/family_max=3`). The mystery
  stays *calibrated in the classic town*: the `classic()` test helper and the
  theft/poisoning crime-mechanics tests pin `n_working=12/n_idle=4/family_max=2`
  (`n_families=0`). Cost: the suite runs ~2× slower, and the town is livelier
  (more threat arcs, a passive victim dies more — always telegraphed).

### 1.4d — Children & paternity (`c99e13f`)
Marriages (and, quietly, affairs) bear children — real residents, kin to both
parents and their siblings, sharing the family home and surname, so a clan swells
the will (1.4b) and the parting drama (1.3). `engine/family.py` runs births on a
dedicated `stream("family")`, capped per couple and by a town-wide child:adult
ratio; `world._make_child`/`_seed_families` start the town with a few established
young families so there *is* a next generation and marriages that can still bear.
A child conceived while the mother strayed may be the **lover's**: a paternity
secret registered as leverage + a shame that detonates if her affair surfaces.
Children are **out of adult life** (`sim._is_child`): they don't court, scheme,
hold a trade, or get cast in a mystery (guarded in `_romance_progress`,
`mystery.cast_roles/_neutral`, and succession-by-role). New `FamilyTuning`;
byte-identical when `n_families=0`.

### 1.4g — Full aging (`e335840`)
Ages were static; natural death was one scripted illness. Now the valley lives
through time. `family.age_tick` runs once a season (a year = 14 days, the user's
"slow" choice): everyone — **the player included** — grows a year older; children
who reach `adult_age` come of age into adult life; the old sicken on an
age-scaled curve (a telegraphed decline the doctor can still turn), feeding the
existing frail-death check → an **ongoing mortality curve**. The player can die
of old age — a telegraphed decline, then a gentle end. **Immigration** refills a
town thinned by its elders passing, so population settles rather than dwindles.
An active case **shields its principals** from sickening of age, so an old-age
death can't orphan the evidence chain. Fires only at season boundaries → every
run under a season (the whole suite's short runs) is byte-identical.

### 1.5 — Warmth: the kindnesses (`b9438b9`, `3ff4105`)
The town could sour a dozen ways but the player had almost no tools to heal it —
and the mood/drives/rumour state the drama writes was going unread. Eight new
player verbs, in four clusters, each reading that state:
- **Comfort & care.** `console <name>` eases a soul's gloom/fear/anger
  (`moods.soothe`) and scales with their distress; `tend <name>` sits with the
  ill — a chance the fever breaks, softening the new mortality.
- **Repair & reconciliation.** `apologize to <name>` (inverse of `forgive`):
  own your part, drain a grievance held against you, mend the bond; `reconcile
  <A> and <B>` brokers peace between two at odds (success on your standing +
  their trust; de-escalates their bond a step).
- **Hospitality & sharing.** `invite <name>` to a gathering or home; `share
  [dish] with <name>` gives a meal of your own cooking.
- **Public affirmation.** `praise <name>` lifts their standing; `defend <name>`
  rebuts an ugly rumour you hold about them.
`moods.soothe()` eases painful memories. All player-only → headless
byte-identical.

Two playtest findings, then fixed (`3ff4105`):
- **Diminishing returns.** `repl._freshness()` (recovering over
  `warmth.repeat_recover_hours`) scales the gains of every warmth verb *and*
  `treat`, so spamming one gesture — or the "buy twenty drinks" grind — can't
  stand in for rounded, spaced-out warmth.
- **A findable illness.** The ill keep to bed, so `family.notify_illness()` now
  sends a player who knows them an actionable "X has taken ill, keeps to bed at
  &lt;home&gt;, (tend)" notice from both the aging and opening illnesses.

## Invariants & guards
- **Player-only stays byte-identical.** Every player verb (1.4a-C consequences
  are NPC-side, but 1.5 and all the REPL work) leaves the headless NPC stream
  untouched — verified by same-seed stream-hash tests.
- **Dial-off is byte-identical.** `world.density=1.0/family_max=2/n_families=0`
  reproduces the classic town exactly; aging fires only at season boundaries, so
  all short runs are unchanged. The classic-calibrated mystery lives on in tests
  pinned to the classic town.
- **Dedicated streams.** `stream("hearts"/"family"/"aging")` keep the new
  subsystems from perturbing the town's day-to-day for a given seed.
- **The story protects its principals.** An active case's culprit/victim are
  shielded from aging-illness (reconstructability stays 0) and from the act-3
  recast rules already in place.
- **New snapshot state:** `sim.affairs`, `sim.prev_homes`, children (residents),
  ages; `estranged`/`child` ride the generic serialization.
- **Determinism note:** default (bigger town + all systems on) shifts headless
  baselines from 1.3; run-to-run and cross-process determinism hold, and
  `--classic-clues` + the classic-town test pins are the frozen regression.

## Milestones (as committed)
- **1.4a** consequences (affair→blackmail / spurned→obsession / scandal→standing)
- **1.4b** contested inheritance
- **1.4c** courtship rivalry
- **1.4e** density scaling · **1.4f** victim-wariness scaling · market-town flip
  (+ the snapshot-determinism fix `ff2d747` and town-size test hardening
  `9027bde`)
- **1.4d** children & paternity
- **1.4g** full aging
- **1.5** warmth pack + diminishing-returns / findable-illness fixes

## Deferred / next candidates
- Aging is slow by design, so children rarely reach adulthood in a single
  campaign; a faster or campaign-carried lifecycle is a knob away.
- The market-town mystery mix drifted preventive/fizzle-heavy (aging churns the
  cast) — a threat re-tune could lift the landed-crime rate if wanted.
- Warmth could extend to occasion-aware kindness (name-days now exist via aging)
  and mentorship of a youth who's come of age.
