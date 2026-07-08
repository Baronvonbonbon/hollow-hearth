# Hollow Hearth — Systems, Arcs & Playstyles Roadmap

*The design roadmap toward a complete life-sim in the vein of The Sims, Animal
Crossing, and Stardew Valley — while keeping Hollow Hearth's own spine. Ratified
scope (2026-07-08): **the emergent social-drama + mystery engine stays at the
center; the cozy pillars weave around it and feed it. Arcs complete through soft
goals and aspirations — the town keeps living, no cozy game-over. This is the
full vision plus a prioritized near-term sequence.***

Companion to the phase docs (`PHASE-*.md`), which record what is *built*. This
records what a *complete* game needs, organized as: the North Star, the
**playstyles** (the arcs a player can live), the **systems** each leans on (with
a Have / Expand / New gap analysis), and a near-term build sequence.

---

## 0. North Star

A living valley you can inhabit any way you like, where **everything social is
load-bearing**. You can farm, decorate, collect, court, and raise a family — but
every one of those loops also grows the relationship graph, the reputation, and
the knowledge that the mystery/threat engine reads. Baking a pie for a neighbour
isn't just a cozy beat; it's how you earn the trust that makes them tell you what
they saw. The cozy game and the dark game are **one system seen from two
moods**.

Three commitments shape every expansion:
1. **Social gravity.** New pillars must produce social consequences — bonds,
   standing, rumours, knowledge, grudges — not sit in a sealed minigame.
2. **Soft completion.** Arcs finish through aspirations, collections, and
   milestones, not a win screen. The only hard endings are the *full-stakes
   mystery* outcomes already built (jailed / slain / old age) — opt-in danger.
3. **Emergence over authoring.** Prefer systems that generate their own stories
   (the director, drives, rumour rot) over scripted content.

---

## 1. The Playstyles (the arcs)

Each is a complete way to play, with an early → mid → late shape of *soft goals*.
None locks the others out; a single life braids several. For each: the fantasy,
the arc, the systems it leans on, and **what's missing** to make the arc feel
complete.

### 1.1 The Investigator (the spine)
*Fantasy: read the town, feel the wrongness, and stop it — or name it.*
- **Arc:** a curious newcomer → a trusted ear → the constable's confidant/deputy
  → cracking a hard case (frame, confession, contested motive) → riding a
  *campaign* of cases that reshape the town.
- **Leans on:** `mystery`, `threat`, `drives`, `belief`, `justice`, `suspicion`,
  `rumor`, the casebook/board, the profiles.
- **Missing:** a **case journal / deduction UI** richer than the casebook (a
  suspect wall the player arranges, hypotheses they commit to); **deputy career**
  as a real progression (evidence powers, warrants, stakeouts); **cold-case /
  campaign meta** (a season-long serial arc, recurring antagonist, town-memory of
  past cases beyond the current chronicle).

### 1.2 The Heart of the Town (socialite / peacemaker)
*Fantasy: be the person the whole valley loves — matchmaker, confidant, healer
of feuds.*
- **Arc:** stranger → friend to a few → confidant/matchmaker/peacemaker → the
  beloved pillar everyone turns to. Late: your warmth actively *cools* the
  threat engine (fewer crimes because you keep the town whole).
- **Leans on:** `hearts`, the warmth verbs (console/tend/apologize/reconcile/…),
  `moods`, `keepsakes`, `venues`, reputation/standing.
- **Missing:** **matchmaking as a verb** (introduce two NPCs → a courtship you
  sparked); **relationship tiers with named milestones** (acquaintance → friend →
  confidant → best-friend, each unlocking things); **group/among-folk dynamics**
  (host a gathering, not just attend); **standing that unlocks civic roles**
  (town elder, festival organiser).

### 1.3 The Homesteader (farmer / Stardew)
*Fantasy: turn a rented patch into a living of your own.*
- **Arc:** rent a cottage → a working garden → crops + coop + craft → a
  self-sufficient homestead → a market trade with a reputation for quality.
- **Leans on:** `farm` (seasons/crops/animals/cook/craft/sell), `homes`,
  `mastery`.
- **Missing:** **skill progression** (farming/cooking/craft levels, not just job
  rank); **quality tiers & specialities** (a known cheesemaker); **more of the
  chain** — orchard/preserves/brewing, bigger livestock, hired help; **weather &
  seasons that bite** (droughts, frosts, bumper years); the **market as social**
  (regulars, a stall at the fair, supplying the tavern feeds those bonds).

### 1.4 The Homemaker / Dynast (Sims)
*Fantasy: build a family that outlives you.*
- **Arc:** court → marry → a household → children → their coming-of-age →
  grandchildren → a family line remembered in the chronicle. Play can *continue
  through the heir* after old age.
- **Leans on:** `hearts`, `family` (births/paternity/aging), `moods`, `keepsakes`,
  inheritance (`_contest_estate`).
- **Missing:** **child lifecycle depth** (childhood activities, schooling,
  personality forming, a bond with parents that shapes them); **parenting verbs**
  (teach, play, discipline); **heir hand-off** (continue as your grown child when
  you die — the campaign already flirts with continuity); **family identity**
  (a homestead/name that accrues standing across generations).

### 1.5 The Collector / Curator (Animal Crossing) — *largely NEW*
*Fantasy: know the valley completely — every flower, fish, bird, and old story.*
- **Arc:** stumble on the first specimen → deliberate collecting by season/place
  → completing sets → endowing a **cabinet/museum** the town visits → becoming
  the valley's memory.
- **Leans on:** a **new collection/discovery system**; ties into `venues`
  (a museum place), `world` (seasonal/place-gated spawns), reputation.
- **Missing (this pillar barely exists):** collectible **flora/fauna/relics/
  recipes/folklore**; gathering loops (**foraging, fishing**) to find them;
  a **catalogue** with completion milestones; a **museum/cabinet** venue;
  the social hook — **relics and folklore double as clues and gossip seeds**, so
  the collector naturally feeds the mystery.

### 1.6 The Homebody / Decorator (AC / Sims)
*Fantasy: make a place — and a town — beautiful and yours.*
- **Arc:** a lodger's room → a snug cottage → a showpiece home → a hand in the
  town's public spaces (fund the green, plant the square, restore the mill).
- **Leans on:** `homes` (furnish/decorate/comfort/charm), `keepsakes`, `venues`.
- **Missing:** **item-level furnishing** (a catalogue of furniture/decor with
  styles, not just comfort/charm counters); **rooms & layout**; **aesthetics that
  read socially** (a fine home lifts visitors' mood, raises standing, hosts
  better gatherings); **town beautification / civic projects** (the community
  arc — see 1.7).

### 1.7 The Civic Builder (Stardew community centre / AC town dev) — *NEW*
*Fantasy: leave the town better than you found it.*
- **Arc:** notice what's broken/missing → rally neighbours and coin → **community
  projects** (repair the bridge, revive a lapsed festival, endow the museum,
  build a bathhouse) → a town visibly reshaped by your hand.
- **Leans on:** a **new projects system**; `venues`, economy, standing,
  role-succession.
- **Missing:** the whole system — pledged goods/coin/labour over time,
  neighbours contributing, a completed project adding a place/venue/event. Deeply
  social (who helps, who blocks) and it can *heal* the threat weather.

### 1.8 The Schemer (the dark playstyle)
*Fantasy: be the wrongness — and get away with it.*
- **Arc:** a grudge → rumour campaign → blackmail → sabotage → the crime — while
  managing suspicion, alibis, and co-conspirators.
- **Leans on:** `plots`, `goals`, `threat`, `rumor` (motivated lying), `justice`
  (getting caught), the risky verbs (spread/rummage/mail/breakin).
- **Missing:** **more antagonist tradecraft** (framing others, buying silence,
  turning the constable); a **heat/notoriety meter**; a clean **"villain win"**
  (the town never learns) as a real soft-goal; consequence depth so social
  misconduct bites as hard as physical crime (a standing gap noted since G7).

### 1.9 The Drifter (cozy, low-goal — AC's true mode)
*Fantasy: just live here — seasons, festivals, small kindnesses, no pressure.*
- **Arc:** none imposed. The pleasure is the loop: the weekly venues, the
  festivals, tending a garden, a drink with friends, watching the town's stories
  unfold around you.
- **Leans on:** everything, lightly; needs/moods, venues, seasons, warmth.
- **Missing:** enough **ambient texture** that doing "nothing" is rich —
  seasonal activities, small daily surprises, the chronicle surfaced as a
  readable town newspaper/diary, letters and visits.

*Cross-cutting enrichments (§2.12–2.17) deepen several arcs at once: folklore &
the uncanny (Investigator + Collector), pets (Homemaker + anyone lonely),
correspondence (Heart of the Town), travel (all), hobbies & performance
(Socialite), and character background (a hook for every arc).*

---

## 2. The Systems (Have / Expand / New)

Each engine system, its current state, and what completing the arcs above
demands. Every "Expand/New" notes its **social hook** — how it feeds the spine.

### 2.1 Relationships & the social graph — `hearts`, `drives`, `rumor`, `moods`
- **Have:** multi-dimensional bonds (affinity/trust/respect/attraction), the full
  romance lifecycle (courtship, rivalry, marriage, affairs, jealousy, partings,
  remarriage), kin, jilting, grievance/obsession drives, gossip with motivated
  lying, moods from decaying memories, the warmth verbs.
- **Expand:** named **friendship tiers with milestones**; **matchmaking**;
  group/party dynamics; relationship *history* the player can review; NPC-driven
  overtures toward the player (they invite, gift, confide first).
- **New:** an **aspirations/relationship-goals** surface (see 2.10).

### 2.2 Mystery / threat / justice (the spine) — `mystery`, `threat`, `belief`, `justice`, `suspicion`, `profiles`
- **Have:** 6 case profiles, a 9-rung threat ladder off live drives, social
  belief/accusation, the casebook/board, campaign of cases, reconstructability
  prover, telegraphed full stakes.
- **Expand:** a **deduction UI** (arrange a suspect wall, commit hypotheses);
  **deputy career**; **serial/recurring antagonist** and cross-case memory; more
  profiles/means/sites; social-misconduct consequences to match physical crime.
- **New:** **cold-case archive** and a season-arc meta that spans many cases.

### 2.3 Economy & livelihoods — `farm`, jobs (`repl.JOBS`), `mastery`
- **Have:** 6 trades with rank 1–3 mastery + per-job intel perks; the full
  farm→cook/craft→sell chain; day-labour and parish relief floors; rent/homes
  economy.
- **Expand:** **broad skills** (farming/fishing/foraging/cooking/craft/social),
  each leveling with perks; **career arcs** (promotions, workplace stories,
  owning a trade); quality tiers & specialities; a richer market (regulars,
  contracts, the fair).
- **New:** **foraging / fishing / (non-combat) gathering** loops; **town economy
  events** (a good harvest, a shortage) that ripple into mood and rumour.

### 2.4 Home & place — `homes`, `keepsakes`, `world` (the map)
- **Have:** the dwelling ladder (tavern → rented → owned → spouse's), furnish
  (comfort) and decorate (charm) counters, gardens, the keepsake/home-charm tie
  to mood; a fixed public map; homes scale outward with population.
- **Expand:** **item-level furnishing** (a decor catalogue, styles, rooms,
  layout); aesthetics that read socially (visitors, gatherings, standing);
  **more/typed public places** that scale with the town; neighbourhoods with
  character.
- **New:** **town spaces the player shapes** (civic projects, 2.7).

### 2.5 World, time & weather — `world`, `venues`, seasons, `family.age_tick`
- **Have:** seasons (14-day), seasonal crops, weekly venue rota, seasonal
  festivals, storms, a living calendar, full aging on season boundaries.
- **Expand:** **festival depth** (participation, competitions, prizes, courtship
  set-pieces, once-a-year specials); **weather that matters** (affects work,
  mood, events); **name-days/birthdays** (aging gives everyone one) as occasions;
  day/season rhythms of NPC behaviour.
- **New:** a **town almanac / newspaper** surfacing the chronicle as readable
  weekly news (the Drifter's texture, and a discovery surface for the sleuth).

### 2.6 Progression & mastery — `mastery`, and *the missing meta*
- **Have:** per-job rank 1–3 with wage and perk scaling; implicit goals
  (master a trade, marry, solve a case).
- **Expand:** the job ranks into the broad **skill system** (2.3).
- **New (keystone):** a **soft-goal / aspiration framework** (2.10) — the thing
  that turns loose systems into *arcs*.

### 2.7 Collection & discovery — *NEW pillar*
- **Have:** essentially nothing (the casebook is the only "collection").
- **New:** collectible **flora, fauna, relics, recipes, folklore**, spawned by
  season/place/weather; **foraging & fishing** to find them; a **catalogue** with
  set-completion milestones; a **museum/cabinet** venue the town visits.
- **Social hook (essential):** **relics and folklore are also clues and gossip
  seeds** — completing a collection surfaces the town's buried history, some of
  which is *evidence*. The collector and the sleuth are the same walk.

### 2.8 Needs, moods & self-direction — `needs`, `moods`
- **Have:** energy/hunger/social/fun needs; moods (cheer/gloom/fear/anger) as a
  readout of decaying memories, feeding behaviour and the threat drives.
- **Expand:** a couple more needs where they'd earn their keep (comfort/hygiene
  only if they add decisions, not chores); **mood-driven ambient player prompts**
  ("you feel restless — a festival's on"); NPC autonomy already strong.
- **Keep lean:** resist Sims-style need micromanagement; needs exist to create
  gentle pressure and legibility, not chores.

### 2.9 Player agency & expression — `repl` verbs, casebook
- **Have:** a broad verb set (talk/chat/ask/follow/search, work/farm/craft,
  home/decorate, court/marry/leave, the warmth pack, the risky verbs, accuse).
- **Expand:** a **journal/aspirations screen**; **matchmaking, hosting,
  parenting, project-pledging** verbs; a **town map/almanac** the player reads;
  quality-of-life (schedules, reminders, favourites).
- **Frontend:** all of this is where the **Godot client** turns the headless
  event stream into a place you see and touch (parallel track, §3).

### 2.10 Aspirations & soft goals — *NEW keystone meta-system*
The connective tissue the chosen "soft completion" model needs. A per-resident
(and player) **book of aspirations**: some self-set, some offered by the town
(an NPC asks, a season prompts). Each is a small arc with milestones and a warm
payoff (standing, a keepsake, a title, a memory), **never a fail**. Playstyles
become legible as aspiration tracks — *Beloved of the Valley*, *Master of the
Soil*, *The Full Cabinet*, *A Line That Endures*, *The Case That Haunts Me*.
Aspirations are the AC/Stardew/Sims "why keep playing" made emergent: the
director can *offer* them off the live social graph, so they're never a static
checklist. **This is the highest-leverage new system** — it gives every other
pillar a shape.

### 2.11 Emergent narrative & legacy — `director`, chronicle, campaign
- **Have:** the pacing director (amplifies real tensions), the chronicle log,
  campaign continuity across cases, grief/kin-grudge residue.
- **Expand:** the chronicle as **readable town history / newspaper**; **legacy**
  (families, projects, solved cases, a curated cabinet all persist and are
  *remembered* — the town references its own past); **heir hand-off** for
  generational play.

### 2.12 Folklore & the uncanny — *NEW* (ratified 2026-07-08)
*The gothic side of a "Hollow Hearth" — legends, superstition, and maybe a
ghost.* The valley remembers its dead and half-believes its stories.
- **Have:** nothing explicit (the chronicle holds the literal past).
- **New:** a body of **folklore/legends** (the drowned girl of the millpond, the
  curse on the old family), **superstitions** that colour behaviour (folk avoid
  the crossroads at the dark of the moon), and — dialable — an **uncanny layer**:
  hauntings, omens, a death that "won't lie quiet." Kept ambiguous (is it a
  ghost, or a guilty conscience and a rumour?).
- **Social hook (essential):** folklore and hauntings **double as clues and
  gossip** — a legend is often a real old crime half-forgotten, and a "haunting"
  is a lead. This is the collector's folklore set *and* the sleuth's cold case,
  fused. Most on-brand expansion in the whole roadmap.

### 2.13 Companions — *NEW*
*A dog, a cat, a familiar — a bond that isn't a person.*
- **New:** an adoptable **animal companion** with its own light needs (feed,
  walk) and affection; part of the household, mourned when it goes.
- **Social hook:** the companion **feeds the spine** — a dog that growls at a
  loiterer near your door (a threat tell), a cat that drags home an odd token
  (a found clue), a pet that draws neighbours into conversation. Pets are also
  a gentle bond for the lonely and the child (§1.4).

### 2.14 Correspondence — `mail`, *expanded*
*Letters as a warm, slow social channel.*
- **Have:** `mail` exists as the post-clerk's lens and a risky snooping verb.
- **New:** **friendly correspondence** — NPCs write to you (thanks, condolences,
  news, an invitation, a confession they couldn't say aloud); you write back or
  send **care packages** (your cooking/keepsakes by post). An async bond for
  folk you rarely see, and for distant kin once **travel** (§2.15) exists.
- **Social hook:** letters carry **leads and secrets** (a letter names a witness,
  or confesses); the correspondence net is a second, slower rumour net the
  sleuth can read.

### 2.15 Travel & neighbouring places — *NEW* (bigger scope)
*A fair over the hill, a market town, seasonal trips.*
- **New:** a few **neighbouring locations** reachable by a day's travel — a
  larger market town, a seasonal fair, a coastal village — each with its own
  faces, goods, and gatherings; **seasonal trips** as events.
- **Social hook:** travel brings **newcomers and outside news** (immigration and
  rumour), lets a fled culprit be *pursued* or *sighted elsewhere*, and gives kin
  who moved away a place to be. **Guard the identity:** the home valley stays the
  intimate centre — other places are visited, not lived; keep them thin enough
  that the single-village closeness isn't diluted.

### 2.16 Hobbies & performance — *NEW*
*Music, storytelling, choir — an expressive life beyond work.*
- **New:** non-work **hobbies/skills** (fiddle, song, tale-telling, whittling)
  that improve with practice and can be **performed** at the tavern, festivals,
  and the choir.
- **Social hook:** a performance **draws and moves a crowd** — lifts moods,
  sparks courtships, and gathers everyone in one room where the player can read
  the town; a known performer earns standing. Folds into venues (§2.5) and
  skills (§2.3).

### 2.17 Identity & memory — *NEW* (creation, background, appearance, the memory book)
*Who you are, and what you keep of it.*
- **Character creation & background:** at the start, shape your newcomer —
  temperament, a **past and a reason for coming** (fleeing something? seeking
  someone?). **Social hook:** the background is a **hook the mystery casting and
  drives can pull on** (your buried reason becomes a motive web, a secret, or a
  target), and it seeds replayability.
- **Appearance & self-expression:** clothing/style for player and NPCs — social
  signalling and identity. *Mostly cosmetic until the Godot frontend, so low
  engine value now; specced, deferred to the client track.*
- **The memory book:** capture **moments** (a wedding, a solved case, the first
  frost) into a keepsake diary. **Social hook:** it's the chronicle made
  personal and readable — the Drifter's reason to look closely, and a warm
  counterweight to the casebook.

### Deliberately out of scope (identity guardrails)
- **Monster combat / dungeons.** Hollow Hearth's danger is *social* (the threat
  ladder), not a mine full of slimes. Keep it that way; "danger" = the mystery.
- **Multiplayer / island visiting.** Single-player, headless-first.
- **Hard cozy fail states.** No starving-to-death or bankruptcy game-over for the
  cozy tracks; the floors (day-labour, parish relief) exist so poverty is a
  *story*, not a loss screen.

---

## 3. Near-term build sequence

Ordered by leverage, given the mystery-centred, soft-goal vision. Each phase is
player-facing-safe where possible (headless byte-identical) and ends with tests
+ a playtest, per the house method.

1. **Phase 1.6 — Aspirations & soft goals (§2.10).** The keystone. A book of
   self-set and town-offered aspirations with milestones and warm payoffs, and a
   journal to read them. Retrofit the existing implicit goals (master a trade,
   marry, solve a case, put down roots) as tracks. *Unlocks legible arcs for
   every playstyle at once — build this first.*
2. **Phase 1.7 — The Collection pillar (§2.7).** Foraging + fishing gathering
   loops, seasonal/place-gated specimens, a catalogue, and a museum venue —
   **with relics/folklore doubling as clues/gossip** so it feeds the spine.
   Delivers the entire missing Animal-Crossing dimension.
3. **Phase 1.8 — Skills & career depth (§2.3, §2.6).** Broaden job-rank mastery
   into farming/cooking/craft/fishing/foraging/social skills with perks; career
   arcs and the deputy path. Deepens the Homesteader and Investigator.
4. **Phase 1.9 — Civic projects & festival depth (§2.7 civic, §2.5).** Community
   projects that reshape the map and heal the threat weather; richer festivals as
   social set-pieces. Delivers the Civic Builder and the Drifter's texture.
5. **Phase 1.10 — Home & decoration depth (§2.4).** Item-level furnishing,
   rooms, aesthetics that read socially and host better gatherings.
6. **Phase 1.11 — Generational legacy (§2.11, §1.4).** Child-lifecycle depth,
   parenting verbs, heir hand-off, family/town memory — the Dynast arc and the
   chronicle-as-history.
7. **Phase 1.12 — Folklore & the uncanny (§2.12).** The valley's legends,
   superstitions, and a dialable haunting layer — folklore as cold cases and
   collectibles. *Highest on-brand payoff; a natural companion to 1.7's
   collection pillar (folklore is a set) and the Investigator's cold cases —
   consider merging the two phases.*
8. **Phase 1.13 — Companions & correspondence (§2.13, §2.14).** Pets that bond
   and feed the spine (a dog's growl, a cat's found token); friendly letters and
   care packages as a slow social/lead channel. Two small, warm adds.
9. **Phase 1.14 — Hobbies & performance (§2.16).** Expressive skills performed at
   venues/festivals — draw and move a crowd, earn standing. Folds into 1.8
   skills and 1.9 festivals.
10. **Phase 1.15 — Travel & neighbouring places (§2.15).** A fair, a market town,
    seasonal trips — outside news, pursued culprits, distant kin. Bigger scope;
    schedule after the home valley is deep, and keep the neighbours thin.
11. **Phase 1.16 — Identity & the memory book (§2.17).** Character creation &
    background (a hook for the mystery casting), and the memory book (the
    chronicle made personal). Appearance/self-expression rides the Godot track.
12. **Matchmaking & socialite depth (§1.2)** and **antagonist/notoriety depth
    (§1.8)** fold in alongside the above as smaller adds.

**Parallel track — the Godot frontend.** Everything above is engine systems on
the deterministic event stream. The client that renders the valley, the
casebook, the almanac, the aspiration journal, the memory book, and character
appearance is the other half of a "complete game" and can proceed in parallel
once the aspiration surface (1.6) gives the UI its spine.

---

## 4. How the cozy pillars feed the spine (the load-bearing check)

A one-line reminder for every future feature — *what social consequence does this
produce?*

| Pillar | Cozy loop | Feeds the spine by… |
|---|---|---|
| Farming | grow, cook, sell | gifts & shared meals → trust → witnesses talk to you |
| Collecting | forage, fish, curate | relics/folklore *are* clues; the museum draws the town |
| Decorating | furnish, beautify | a fine home lifts visitors' mood, raises standing, hosts gatherings where you read the room |
| Civic projects | build, restore | who helps vs. blocks *is* the social graph; a healed town cools the threat weather |
| Festivals | attend, compete | set-pieces where courtships spark, feuds flare, and everyone's in one place to observe |
| Family | court, raise, inherit | the will is a motive; kin take sides; a beloved's death is grief the whole town carries |
| Aspirations | pursue soft goals | the director offers them off live tensions, turning play into story |
| Folklore | learn legends, lay ghosts | a legend is a half-forgotten crime; a haunting is a lead |
| Pets | adopt, feed, walk | a dog growls at a prowler; a cat drags home a clue; a bond for the lonely |
| Letters | write, send parcels | a second, slower rumour net — letters carry leads and confessions |
| Travel | visit the fair & market town | outside news & newcomers; a fled culprit sighted or pursued elsewhere |
| Hobbies | play, sing, tell tales | a performance gathers the town in one room for you to read |
| Background | who you are & why you came | your buried reason is a hook the mystery casting pulls on |

If a proposed feature can't fill the right-hand column, it belongs in a different
game.
