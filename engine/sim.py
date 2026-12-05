#!/usr/bin/env python3
"""
Hollow Hearth — Phase 0.5 simulation engine
===========================================
The living village. Residents pursue needs AND long-horizon goals on a spatial
map; when they meet, the INTERACTION MATRIX picks what happens from their
relationship, traits, the PLACE, and their ROLES. Information moves through
the rumor net and rots — organically, and now *on purpose* (motivated lying).
People hear what's said about them and react; people with something to hide
notice being watched and break their routines, but their goals keep pressing.

Run:  python3 sim.py [seed] [days] [--mystery] [--prevent]
                     [--set group.dial=value ...] [--dials]
                     [--bio NAME | --bio all] [--save FILE] [--load FILE]
"""

import sys

from .core import (Fact, Rel, LifeEvent, TRAITS, first, tidy, clamp, clampi, drama,
                  day_of, weekday_of, hour_of, minute_of, is_night, stamp,
                  TICKS_PER_DAY, TICKS_PER_HOUR)
from .tuning import Tuning, parse_overrides, describe
from .world import generate_world, SOCIAL_PLACES, open_vacancy
from . import rumor
from . import goals
from . import suspicion
from . import events as events_mod


class Sim:
    def __init__(self, seed, days, tuning=None, with_mystery=False,
                 prevent=False, skip_gen=False):
        import random
        self.seed = seed
        self.rng = random.Random(seed)     # the core stream: all pre-1b systems
        # named RNG streams (Phase 1a). A subsystem that draws from its own
        # stream cannot perturb another's sequence for a given seed — so new
        # systems (threat, director, belief…) are reproducibility-isolated
        # from the town's daily life. Derivation is stable across processes
        # (str-seeded Random uses sha512, not PYTHONHASHSEED).
        self._streams = {}
        self.days = days
        self.tuning = tuning or Tuning()
        self.with_mystery = with_mystery
        self.prevent = prevent
        self.tick = 0
        self.log = []
        self.next_lineage = 1
        self.told = set()                # (speaker, listener, lineage) fast lookup
        self.told_log = []               # same triples, ordered (for attribution)
        self.pair_cd = {}
        self.logged_quarrels = set()
        self.seed_milestones = set()
        self.secret_lineages = {}        # lineage -> subject rid (confided secrets)
        self.lies_told = []              # (tick, liar_rid, mode, variant)
        self.aborted_today = set()       # (goal kind, day) — one spooked log per day
        self.day_stats = {"chats": 0, "quarrels": 0, "events": 0}
        self.seed_fact = None
        self.seed_witness = None
        self.mystery = None
        # the typed event stream (Phase 1a). Transient: not snapshotted;
        # clients re-subscribe after a load.
        self.events = events_mod.EventBus()
        # --- phase 0.9: the player's life and the town's ledger against them
        self.player_crimes = []          # ground truth of what the player did
        self.crime_lineages = {}         # fact lineage -> player_crimes index
        self.player_framed = False
        self.slander_exposed = set()     # lineages of player lies already caught
        self.player_arrears = 0.0
        self.player_worked = set()       # days on which the player worked
        self.player_job_day = 1          # day the current trade was taken on
        self.player_fired_days = {}      # trade -> day dismissed (rehire clock)
        self.player_labored = set()      # days the player did day-labour
        self.player_relief_day = -99     # last day the parish helped them
        self.player_farmed = set()       # days the player did real farm work
        self.player_jailed = None        # verdict dict once the town convicts
        self.player_slain = None         # set if a threat arc reaches the player
        # --- phase 1b: emergent threat ---
        self.drives = {}                 # a_rid -> {b_rid -> {grievance,obsession}}
        self.desperation = {}            # a_rid -> float
        self._drives_mark = 0            # ledger index processed for wound-spikes
        self.affairs = []                # phase 1.3: live affair arcs (hearts.py)
        self.prev_homes = {}             # rid -> home held before marrying in
        self.aspire_progress = {}        # phase 1.6: asp key -> [milestones ticked]
        self.aspire_done = []            # fulfilled aspiration keys
        self.aspire_focus = None         # the track you've set your heart on
        self.aspire_offered = []         # keys the town has already suggested
        self.player_titles = []          # titles earned from fulfilled aspirations
        self.player_collection = {"forage": set(), "fish": set(),
                                  "relic": set()}   # phase 1.7: what you've found
        self.town_collection = set()     # specimens given to the town's cabinet
        self.player_skills = {}          # phase 1.8: skill -> xp (grows with use)
        self.civic_progress = {}         # phase 1.9: project key -> effort so far
        self.civic_done = []             # finished civic projects
        self.civic_calm = 0.0            # threat-weather cooling (player-only)
        self.revel_revived = False       # phase 1.9: festival-depth unlock
        self.player_notices = []         # queued messages for the REPL
        self.player_chats = {}           # (rid, topic) bookkeeping for chat
        self.gathering = None            # (tick, place, text): funeral etc.
        self.active_venue = None         # phase 1d: the gathering that's on now
        self.story_act = 1                   # the cozy door: 1 life, 2 tension, 3 mystery
        self.favors = []                 # open requests for the player's help
        # --- phase 0.95 W7-W13 ---
        self.player_dwelling = "tavern"  # tavern | rented | owned | spouse
        self.player_comfort = 0          # furnishings in your own place
        self.player_decor = []           # phase 1e: decorative pieces (home charm)
        self.home_items = []             # phase 1.10: named furniture, styled & placed
        self.pet = None                  # phase 1.13: the player's animal companion
        self.mailbox = []                # phase 1.13: friendly letters to the player
        self._last_letter_day = -999
        self.legends_known = set()       # phase 1.12: folklore the player has heard
        self.legends_laid = set()        # cold legends the player has laid to rest
        self.travel_log = []             # phase 1.15: neighbouring places visited, in order
        self.traded_abroad = False       # phase 1.15: carried wares to a wider market
        self._last_trip_day = -999       # spacing between journeys
        self.player_background = None    # phase 1.16: who you are & why you came
        self.memoir = []                 # phase 1.16: the memory book (player moments)
        self.memoir_marks = set()        # moments already kept (dedup tags)
        self.friend_milestones = {}      # phase 1.17: rid -> highest friendship rung announced
        self.matches_made = []           # phase 1.17: pairs the player sparked
        self._last_overture_day = -999   # spacing between NPC overtures to the player
        self.notoriety = 0.0             # phase 1.18: the town's darkening regard for you
        self.did_wrong = False           # phase 1.18: you've done a genuine covert wrong
        self.notoriety_marks = set()     # heat-band notices already given
        self.upbringing = {}             # phase 1.11: child_rid -> how you raised them
        self.family_legacy = None        # phase 1.11: the family line's name & renown
        self._last_child_day = -999      # spacing between the player's children
        self.player_garden = None        # {"planted","tended","mature","withered"}
        self.player_plots = []           # phase 1f: growing crop rows
        self.player_animals = []         # phase 1f: the coop
        self.player_larder = {}          # phase 1f: item -> qty put by
        self.case_count = 1              # which case this town is on
        self.cold_cases = []             # unsolved windows, kept for the report
        self.newcomer_queue = []         # [(tick, role, workplace), ...] after vacancies
        self.festival_until = -1
        if skip_gen:
            return                       # snapshot loading fills the rest in
        generate_world(self)
        goals.assign_goals(self)
        from . import plots
        plots.assign_plots(self)
        if with_mystery:
            from .mystery import Mystery
            self.mystery = Mystery(self)
        else:
            self.seed_secret()

    # ================================================================ helpers
    def byid(self, rid):
        for r in self.residents:
            if r.rid == rid:
                return r
        return None

    def present_at(self, place, exclude=None):
        """Everyone awake and arrived at a place (watchers and lurkers count)."""
        return [o for o in self.residents
                if o.alive and o is not exclude and o.location == place
                and self.tick >= o.travel_until and o.action != "sleep"]

    # ================================================================= ledger
    def stream(self, name):
        """A named, isolated RNG stream, created on first use and seeded
        deterministically from the run seed. Use for any NEW subsystem so its
        draws never shift the core town simulation for a given seed."""
        import random
        s = self._streams.get(name)
        if s is None:
            s = random.Random(f"{self.seed}\x00{name}")
            self._streams[name] = s
        return s

    def record(self, kind, a, b=None, text="", **data):
        ev = LifeEvent(self.tick, kind, a.rid, b.rid if b else -1, text, data)
        self.ledger.append(ev)
        idx = len(self.ledger) - 1
        a.events.append(idx)
        if b:
            b.events.append(idx)
        self.day_stats["events"] += 1
        self.events.emit(events_mod.Event(
            tick=self.tick, kind=f"life.{kind}", text=text, actor=a.rid,
            target=b.rid if b else -1, place=a.location,
            visibility=events_mod.LOCAL, data=dict(data)))
        if kind in ("romance", "marriage", "feud", "betrayal", "death",
                    "debt", "reconcile", "repayment", "slight",
                    "disappearance", "blackmail", "sabotage", "theft",
                    "poisoning", "flight", "arrival", "succession", "birth"):
            self.chron(kind, text)
        from . import moods
        moods.on_record(self, ev)        # the event lands as memory & mood
        return ev

    def chron(self, cat, text):
        self.log.append((self.tick, cat, text))
        self.events.emit(events_mod.Event(
            tick=self.tick, kind=f"chron.{cat}", text=text,
            visibility=events_mod.PUBLIC))
        # the town is legible: public happenings reach the player as talk
        if cat in self.tuning.pacing.notice_kinds.split(","):
            player = next((r for r in self.residents if r.is_player), None)
            if player is not None and player.alive and not self.player_jailed \
                    and len(self.player_notices) < 12:
                self.player_notices.append(f"word about town: {text}")

    # =============================================================== the acts
    def player_friend_count(self):
        player = next((r for r in self.residents if r.is_player), None)
        if player is None:
            return 0
        thr = self.tuning.life.friend_trust
        return sum(1 for r in self.residents
                   if r.alive and not r.is_player
                   and (r.rel(player.rid).trust >= thr
                        or r.rel(player.rid).bond in ("friend", "close_friend")))

    def advance_acts(self):
        """The cozy door: acts open on attachment, with fallback days."""
        pt = self.tuning.pacing
        if not pt.acts_enabled or self.story_act >= 3:
            return
        d, friends = day_of(self.tick), self.player_friend_count()
        if self.story_act == 1 and ((d >= pt.act2_day_min
                               and friends >= pt.act2_friends_min)
                              or d >= pt.act2_day_max):
            self.story_act = 2
            self.chron("event", "Talk in the tavern has an edge to it "
                                "lately; old grudges are finding their "
                                "voices again.")
        elif self.story_act == 2 and ((d >= pt.act3_day_min
                                 and friends >= pt.act3_friends_min)
                                or d >= pt.act3_day_max):
            self.story_act = 3
            self.chron("event", "Something has curdled in the valley — you "
                                "can feel it in how doors close at dusk.")
            if self.mystery:
                self.mystery.open_act3(self)

    # ============================================================ non-mystery
    def seed_secret(self):
        pool = [r for r in self.residents if r.alive]
        a, b = self.rng.sample(pool, 2)
        f = rumor.inject(self, a.name, "was seen arguing with", b.name,
                         "the mill", "Sunday night", [], juiciness=0.95,
                         subject_rid=a.rid, object_rid=b.rid)
        w = self.rng.choice([r for r in pool if r not in (a, b)])
        w.knows[f.lineage] = f
        self.seed_fact, self.seed_witness = f, w

    def seed_holders(self):
        if not self.seed_fact:
            return 0
        return sum(1 for r in self.residents if self.seed_fact.lineage in r.knows)

    # ============================================================ needs & act
    def update_needs(self, r):
        n, tn = r.needs, self.tuning.needs
        n["energy"] = clamp(n["energy"] - tn.energy_decay
                            + (tn.sleep_recovery if r.action == "sleep" else 0))
        n["hunger"] = clamp(n["hunger"] - tn.hunger_decay
                            + (tn.eat_recovery if r.action == "eat" else 0))
        n["fun"] = clamp(n["fun"] - tn.fun_decay
                         + (tn.relax_recovery if r.action == "relax" else 0))
        n["social"] = clamp(n["social"] - tn.social_decay)
        if r.ill:
            n["energy"] = clamp(n["energy"] - tn.illness_energy_drain)

    def update_player_needs(self, r):
        """The player's survival-lite pressure: decay always; recovery only
        through the explicit sleep/eat verbs (player.py sets the action).
        A furnished home sleeps better; a spouse's company sustains — and
        so, more modestly, does anyone else's ("time among folk lifts the
        spirits" — the same idea behind the `wait` command's venue bonus)."""
        n, tn, lt = r.needs, self.tuning.needs, self.tuning.life
        rec = 0.0
        if r.action == "sleep":
            rec = lt.sleep_recovery
            if r.homeless or r.location != r.home:
                rec *= lt.rough_sleep_mult
            elif self.player_dwelling in ("rented", "owned"):
                rec += self.player_comfort \
                    * self.tuning.homes.furnish_sleep_bonus
                from . import decor        # a handsome home rests you better
                rec += decor.rest_bonus(self)
        n["energy"] = clamp(n["energy"]
                            - tn.energy_decay * lt.energy_decay_mult + rec)
        n["hunger"] = clamp(n["hunger"]
                            - tn.hunger_decay * lt.hunger_decay_mult)
        company = 0.0
        for oid, rel in r.rels.items():
            if rel.bond == "partner":
                o = self.byid(oid)
                if o and o.alive and o.location == r.location:
                    company = self.tuning.romance.spouse_company
                break
        if company == 0.0 and r.action != "sleep" and any(
                o.alive and o.location == r.location for o in self.residents
                if o is not r):
            company = lt.crowd_company
        n["fun"] = clamp(n["fun"] - tn.fun_decay * 0.5 + company)
        n["social"] = clamp(n["social"] - tn.social_decay * 0.5 + company)

    def choose_action(self, r):
        n, t, tn = r.needs, self.tick, self.tuning.ai
        cands = []
        cur = r.location
        r.pursuing = None
        r.watching = -1
        # superstition (1.12) colours behaviour ONLY when dialled up; the guard
        # short-circuits to False by default, so a classic town is byte-identical
        ut = self.tuning.uncanny
        superstitious = ut.superstition > 0

        def add(score, action, place):
            if place not in self.town.places:
                return
            p = self.town.places[place]
            if not p.can_admit(r, self.town):
                return
            # the warned and the wary shun lonely spots after dark
            if (r.warned and is_night(t) and "isolated" in p.tags
                    and action in ("socialize", "relax")):
                return
            # ...and, at the dark of the moon, so do the timid and devout
            if superstitious:
                from . import folklore
                if folklore.superstitious_avoidance(self, r, place, action):
                    return
            score -= tn.travel_cost * self.town.travel_ticks(cur, place)
            cands.append((score, action, place))

        add((1 - n["energy"]) * tn.sleep_weight
            + (tn.sleep_night_bonus if is_night(t) else -tn.sleep_day_penalty),
            "sleep", r.home)
        meal = tn.mealtime_bonus if hour_of(t) in (7, 8, 12, 13, 18, 19) else 0
        add((1 - n["hunger"]) * tn.eat_weight + meal, "eat", r.home)
        add((1 - n["hunger"]) * tn.eat_weight + meal - tn.tavern_meal_penalty,
            "eat", "the Tavern")

        if r.works_now(t) and not r.ill:
            w = tn.work_weight + (tn.diligent_bonus if r.has("diligent") else 0) \
                - (tn.lazy_penalty if r.has("lazy") else 0)
            w -= max(0, 0.4 - n["energy"]) * 2 + max(0, 0.3 - n["hunger"]) * 2
            add(w, "work", r.workplace)

        mood = r.mood or {}
        mtint = (mood.get("cheer", 0.0) - mood.get("gloom", 0.0)
                 - mood.get("fear", 0.0)) * self.tuning.mood.social_tint
        sc = (1 - n["social"]) * tn.social_weight \
            + (tn.sociable_bonus if r.has("sociable") else 0) \
            - (tn.solitary_penalty if r.has("solitary") else 0) \
            + (tn.gossipy_bonus if r.has("gossipy") else 0) \
            + mtint                       # cheer draws out; gloom/fear withdraw
        if r.has("devout") and weekday_of(t) == "Sun" and 8 <= hour_of(t) < 12:
            add(sc + tn.worship_bonus, "worship", "the Church")
        for place in SOCIAL_PLACES:
            add(sc + self.rng.uniform(-0.3, 0.3), "socialize", place)
        if self.tick < self.festival_until:      # the whole town turns out
            # a revived revel (1.9, player-only → False headless) pulls harder
            revel = self.tuning.calendar.revel_pull_bonus \
                if getattr(self, "revel_revived", False) else 0.0
            add(sc + self.tuning.calendar.festival_social_pull + revel,
                "socialize", "the Market Square")
        from . import venues                      # a gathering pulls its folk
        vp = venues.attendance_pull(self, r)
        if vp:
            add(sc + vp[0], "socialize", vp[1])

        add((1 - n["fun"]) * tn.relax_weight
            + (tn.lazy_relax_bonus if r.has("lazy") else 0), "relax",
            self.rng.choice(["the Tavern", r.home, "the Market Square"]))
        if mood.get("fear", 0.0) > 0.3:   # the frightened keep to their own hearth
            add(mood["fear"] * self.tuning.mood.fear_home_pull, "rest", r.home)
        if r.ill:
            add(tn.rest_ill_weight, "rest", r.home)

        # --- long-horizon intent competes with the needs ---
        gc = goals.candidate(self, r)
        if gc:
            score, place, g, s = gc
            score -= tn.travel_cost * self.town.travel_ticks(cur, place)
            cands.append((score, ("pursue", g, s), place))

        wc = suspicion.watch_candidate(self, r)
        if wc:
            score, place, target_rid = wc
            score -= tn.travel_cost * self.town.travel_ticks(cur, place)
            cands.append((score, ("watch", target_rid), place))

        if not cands:
            return "relax", r.home
        best = max(cands, key=lambda c: c[0] + self.rng.uniform(
            -tn.decision_noise, tn.decision_noise))
        return best[1], best[2]

    def act(self, r):
        if self.tick < r.busy_until:
            return
        action, place = self.choose_action(r)
        travel = self.town.travel_ticks(r.location, place)
        if place != r.location:
            r.travel_from = r.location
            r.travel_started = self.tick
        r.location = place
        r.travel_until = self.tick + travel
        if isinstance(action, tuple):
            if action[0] == "pursue":
                r.action = "pursue"
                r.pursuing = (action[1], action[2])
                dur = self.tuning.goals.step_patience_ticks
            else:
                r.action = "watch"
                r.watching = action[1]
                dur = 4
        else:
            r.action = action
            dur = 6 if action == "sleep" else self.rng.choice([3, 4, 4, 5])
        r.busy_until = r.travel_until + dur

    # ============================================================= perception
    def record_sightings(self):
        it = self.tuning.interaction
        by_place = {}
        for r in self.residents:
            if r.alive and self.tick >= r.travel_until and r.action != "sleep":
                by_place.setdefault(r.location, []).append(r)
        for place, people in by_place.items():
            if len(people) < 2:
                continue
            for r in people:
                for o in people:
                    if o is not r:
                        r.observe(self.tick, o.rid, place, o.action,
                                  cap=it.sighting_cap,
                                  dedupe_ticks=it.sighting_dedupe_hours
                                  * TICKS_PER_HOUR)

    # ===================================================== interaction matrix
    def available(self, r):
        return (r.alive and not r.is_player and self.tick >= r.travel_until
                and r.action in ("work", "socialize", "relax", "eat", "worship"))

    def resolve_interactions(self, storm):
        it = self.tuning.interaction
        by_place = {}
        for r in self.residents:
            if self.available(r):
                by_place.setdefault(r.location, []).append(r)
        for place, people in by_place.items():
            if len(people) < 2:
                continue
            self.rng.shuffle(people)
            for i in range(0, len(people) - 1, 2):
                a, b = people[i], people[i + 1]
                key = frozenset((a.rid, b.rid))
                if self.tick - self.pair_cd.get(key, -99) \
                        < TICKS_PER_HOUR * it.pair_cooldown_hours:
                    continue
                chance = it.base_chance \
                    + (it.sociable_bonus if a.has("sociable") or b.has("sociable") else 0) \
                    - (it.solitary_penalty if a.has("solitary") or b.has("solitary") else 0) \
                    - (it.storm_penalty if storm else 0)
                if self.rng.random() < chance:
                    self.pair_cd[key] = self.tick
                    self.interact(a, b, place)

    def interact(self, a, b, place):
        boost = self.tuning.needs.meet_social_boost
        a.needs["social"] = clamp(a.needs["social"] + boost)
        b.needs["social"] = clamp(b.needs["social"] + boost)
        p = self.town.places[place]
        verb = self.pick_verb(a, b, p)
        getattr(self, "v_" + verb)(a, b, p)
        self.bond_update(a, b)
        self.bond_update(b, a)
        # rumor still flows on most meetings
        rumor.maybe_share(self, a, b)
        rumor.maybe_share(self, b, a)
        from . import venues                  # ...and a gathering colours it
        venues.flavour(self, a, b, place)
        from . import keepsakes               # ...and fond folk press tokens
        keepsakes.maybe_gift(self, a, b)
        keepsakes.maybe_gift(self, b, a)

    def pick_verb(self, a, b, p):
        vt = self.tuning.verbs
        ra = a.rel(b.rid)
        w = {"chat": 1.0}
        # --- relationship-driven ---
        if ra.bond in ("rival", "enemy") or ra.affinity < -25:
            w["insult"] = vt.insult_hostile \
                + (vt.insult_hot_tempered if a.has("hot_tempered") else 0)
            if ra.affinity < -10:
                w["reconcile"] = vt.reconcile_base
        if ra.attraction > 40 and ra.bond not in ("family", "colleague"):
            w["flirt"] = vt.flirt_attracted if ra.bond != "partner" \
                else vt.flirt_partnered
        # bootstrap: fondness between two unattached people can kindle attraction
        if (ra.affinity > vt.kindle_affinity_min
                and ra.bond in ("acquaintance", "friend", "close_friend")
                and not self._partnered(a) and not self._partnered(b)):
            w["flirt"] = w.get("flirt", 0) + vt.flirt_kindle
        if ra.trust > vt.confide_trust_min and ra.affinity > vt.confide_affinity_min:
            w["confide"] = vt.confide_base
        if a.has("gossipy") and any(f.juiciness > 0.5 for f in a.knows.values()):
            w["gossip"] = vt.gossip_base
        if ra.affinity > vt.fond_affinity_min:
            w["chat"] += vt.chat_fond_bonus
        # --- role / place driven ---
        if p.owner == a.rid and p.kind == "work" and ra.bond not in ("partner", "family"):
            w["serve"] = vt.serve_base            # a is working their own trade
        if a.role == "doctor" and b.ill:
            w["treat"] = vt.treat_base
        if ra.bond == "mentor":
            w["teach"] = vt.teach_base
        if a.wealth > 55 and b.wealth < 30 and ra.affinity > 10:
            w["help"] = vt.help_base
        # public places amplify conflict; private/quiet ones enable intimacy
        if "loud" in p.tags or "busy" in p.tags:
            w["insult"] = w.get("insult", 0) * vt.loud_insult_mult
        if p.privacy != "public" or "quiet" in p.tags:
            for k in ("confide", "flirt"):
                if k in w:
                    w[k] *= vt.private_intimacy_mult
        # phase 1.6b: an NPC's life-ambition gently amplifies its fitting urge —
        # the lonely-hearted flirt more, the sociable seek company. Only bumps
        # verbs already in play, so it colours tendencies without inventing them.
        nudge = self.tuning.aspire.npc_nudge
        if nudge:
            from . import aspire
            for v in aspire.AMBITION.get(aspire.ambition(a), ("", ()))[1]:
                if v in w:
                    w[v] *= 1.0 + nudge
        verbs, weights = zip(*w.items())
        return self.rng.choices(verbs, weights=weights)[0]

    # ---- verbs: each moves specific dials and may write living history ----
    def _adj(self, a, b, aff=0, trust=0, resp=0, attr=0):
        r = a.rel(b.rid)
        r.affinity = clampi(r.affinity + aff)
        r.trust = clampi(r.trust + trust)
        r.respect = clampi(r.respect + resp)
        r.attraction = clampi(r.attraction + attr, 0, 100)

    def _defer(self, a, b):
        """Standing gap: the lower-status party tends to gain/lose respect faster."""
        return (b.standing() - a.standing()) / 40.0

    def _partnered(self, r):
        return any(rel.bond == "partner" for rel in r.rels.values())

    def _courting(self, r):
        return any(rel.bond == "courting" for rel in r.rels.values())

    def _n_courting(self, r):
        return sum(1 for rel in r.rels.values() if rel.bond == "courting")

    def _is_child(self, r):
        """A child (phase 1.4d) — out of adult life: no courting, scheming,
        trade, or a role in a mystery."""
        return r.role == "child" or r.age < self.tuning.family.adult_age

    def v_chat(self, a, b, p):
        d = self.rng.randint(2, 5)
        self._adj(a, b, aff=d, trust=1); self._adj(b, a, aff=d, trust=1)
        self.day_stats["chats"] += 1

    def v_gossip(self, a, b, p):
        self._adj(a, b, aff=2); self._adj(b, a, aff=2)
        self.day_stats["chats"] += 1
        # (actual fact transfer handled in rumor.maybe_share after the verb)

    def v_serve(self, a, b, p):
        self._adj(a, b, aff=2, resp=1); self._adj(b, a, aff=2, resp=2 + int(self._defer(b, a)))
        if b.wealth > 5:
            b.wealth -= self.rng.uniform(1, 4); a.wealth += self.rng.uniform(1, 4)
        self.day_stats["chats"] += 1

    def v_teach(self, a, b, p):
        self._adj(a, b, aff=3, resp=2); self._adj(b, a, aff=3, trust=3, resp=5)
        self.day_stats["chats"] += 1

    def v_treat(self, a, b, p):
        b.ill = False
        self._adj(b, a, aff=8, trust=10, resp=6); self._adj(a, b, aff=4)
        a.reputation = clampi(a.reputation + 2, -50, 50)
        self.record("care", a, b, f"{first(a)} the doctor tended {first(b)} back to health.")

    def v_flirt(self, a, b, p):
        mutual = min(a.rel(b.rid).attraction, b.rel(a.rid).attraction)
        d = 6 + mutual // 15
        self._adj(a, b, attr=d, aff=3); self._adj(b, a, attr=d - 1, aff=2)
        self.day_stats["chats"] += 1

    def v_confide(self, a, b, p):
        self._adj(a, b, trust=8, aff=4); self._adj(b, a, trust=6, aff=3)
        # occasionally a entrusts b with a real secret about themselves — now b holds it
        if self.rng.random() < self.tuning.verbs.confide_secret_chance:
            f = rumor.inject(self, a.name, "has a secret:", "a private shame",
                             p.name, "once", [b], juiciness=0.99,
                             subject_rid=a.rid)
            self.secret_lineages[f.lineage] = a.rid
            a.has_shame = True
        self.day_stats["chats"] += 1

    def v_help(self, a, b, p):
        self._adj(b, a, aff=6, trust=8, resp=4); self._adj(a, b, aff=3)
        a.reputation = clampi(a.reputation + 1, -50, 50)
        amt = round(self.rng.uniform(8, 25), 1)
        a.wealth -= amt; b.wealth += amt
        self.record("debt", b, a, f"{first(a)} lent {first(b)} £{amt:g} in a hard week.",
                    amount=amt)

    def v_insult(self, a, b, p):
        vt = self.tuning.verbs
        d = self.rng.randint(3, 7)
        self._adj(a, b, aff=-d, resp=-d); self._adj(b, a, aff=-d - 1, resp=-d, trust=-3)
        self.day_stats["quarrels"] += 1
        self._maybe_feud(a, b, p)
        if self.rng.random() < (vt.quarrel_escalate_hot
                                if a.has("hot_tempered") or b.has("hot_tempered")
                                else vt.quarrel_escalate_base):
            self.v_quarrel(a, b, p)

    def v_quarrel(self, a, b, p):
        d = self.rng.randint(4, 9)
        self._adj(a, b, aff=-d, trust=-d); self._adj(b, a, aff=-d, trust=-d)
        self.day_stats["quarrels"] += 1
        key = frozenset((a.rid, b.rid))
        if key not in self.logged_quarrels or a.rel(b.rid).affinity <= -55:
            self.logged_quarrels.add(key)
            self.chron("quarrel", f"{first(a)} and {first(b)} quarrelled at {p.name}.")
        self.town.remember(p.name, self.tick, f"{first(a)} and {first(b)} quarrelled here")
        self._witness_fact(a, b, p)
        self._maybe_feud(a, b, p)

    def v_reconcile(self, a, b, p):
        if self.rng.random() < 0.5:
            d = self.rng.randint(6, 12)
            self._adj(a, b, aff=d, trust=d // 2); self._adj(b, a, aff=d, trust=d // 2)
            ra = a.rel(b.rid)
            if ra.bond in ("rival", "enemy") and ra.affinity > -10:
                self.record("reconcile", a, b,
                            f"{first(a)} and {first(b)} have made their peace at last.")

    # ---- living-history helpers ----
    def _maybe_feud(self, a, b, p):
        ra = a.rel(b.rid)
        if ra.affinity <= self.tuning.bonds.feud_threshold \
                and ra.bond not in ("enemy",) and not ra.locked:
            ra.bond = "enemy"; b.rel(a.rid).bond = "enemy"
            self.record("feud", a, b,
                        f"Bad blood hardens: {first(a)} and {first(b)} are enemies now.")

    def _break_courtships(self, r, keep_rid):
        """End every courtship r is in with anyone but keep_rid, both ways —
        called when r weds, so no stale 'courting' bond lingers to fire a
        second marriage and leave someone partnered to two people at once.
        The jilted suitor does not take it well (phase 1.3): a wound toward
        both the one who wed and the rival who won them, and a seed of grudge."""
        from . import drives
        ht = self.tuning.hearts
        winner = self.byid(keep_rid)
        for oid, rel in list(r.rels.items()):
            if oid == keep_rid or rel.bond != "courting":
                continue
            rel.bond = "friend"
            jilted = self.byid(oid)
            if jilted is None:
                continue
            jro = jilted.rel(r.rid)
            if jro.bond == "courting":
                jro.bond = "friend"
            # the sting: cool on r, and resent the rival who took them
            jro.affinity = clampi(jro.affinity - ht.jilt_affinity_hit)
            # "if I can't have you" — a fixation on the one who wed another
            # (obsession feeds the drives/threat ladder toward stalking)
            dso = drives._ds(self, jilted.rid, r.rid)
            dso["obsession"] = clamp(dso["obsession"] + ht.jilt_obsession)
            if winner is not None and winner is not jilted:
                jilted.rel(winner.rid).affinity = clampi(
                    jilted.rel(winner.rid).affinity - ht.jilt_affinity_hit)
                ds = drives._ds(self, jilted.rid, winner.rid)
                ds["grievance"] = clamp(ds["grievance"] + ht.jilt_grievance)

    def _wed(self, a, b):
        """Seal a marriage: exclusive partner bonds, the in-marrier moves in
        (their old home stashed so a future parting can send them back)."""
        ra, rb = a.rel(b.rid), b.rel(a.rid)
        ra.bond = rb.bond = "partner"
        ra.locked = rb.locked = True
        ra.attraction = clampi(ra.attraction, 0, 100)
        if b.home != a.home:
            self.prev_homes.setdefault(b.rid, b.home)
            b.home = a.home
        self._break_courtships(a, b.rid)     # marriage is exclusive:
        self._break_courtships(b, a.rid)     # no other suitors left waiting

    def dissolve_partnership(self, a, b, reason="parting"):
        """End a living marriage (phase 1.3). Owner keeps the home; the one who
        moved in goes back to their old door, or lodges rough. Both land
        estranged and free to love again. Divorce, elopement, the player's
        'leave' all route here."""
        from . import moods
        ra, rb = a.rel(b.rid), b.rel(a.rid)
        if ra.bond != "partner":
            return False
        ht = self.tuning.hearts
        for x, y, rxy in ((a, b, ra), (b, a, rb)):
            rxy.bond = "estranged"
            rxy.locked = False
            rxy.attraction = 0.0
            rxy.affinity = clampi(min(rxy.affinity, ht.part_affinity_floor))
            rxy.trust = clampi(rxy.trust - 20)
        # the one who moved in (has a stashed prior home) is the one who leaves
        for leaver, stayer in ((a, b), (b, a)):
            if leaver.rid in self.prev_homes and leaver.home == stayer.home \
                    and not leaver.is_player:
                old = self.prev_homes.pop(leaver.rid)
                leaver.home = old if old in self.town.places else stayer.home
                if leaver.home == stayer.home:      # nowhere to go — lodges rough
                    leaver.homeless = True
                break
        for x in (a, b):
            moods.remember(self, x, "gloom", 0.7,
                           f"the parting with {first(b if x is a else a)}")
        self.record("betrayal", a, b,
                    f"{first(a)} and {first(b)} have parted — the marriage is "
                    f"over, and the valley will talk of nothing else.")
        return True

    def _jealousy(self, wronged, strayer, rival):
        """Route a discovered betrayal into grievance + wound + mood (phase 1.3).
        The grievance toward the rival feeds the drives/threat ladder — a
        betrayed spouse can already turn dangerous."""
        from . import drives, moods
        ht = self.tuning.hearts
        ds = drives._ds(self, wronged.rid, rival.rid)
        ds["grievance"] = clamp(ds["grievance"] + ht.jealousy_grievance)
        wronged.rel(rival.rid).affinity = clampi(
            wronged.rel(rival.rid).affinity - ht.jealousy_affinity_hit)
        wronged.rel(strayer.rid).affinity = clampi(
            wronged.rel(strayer.rid).affinity - ht.jealousy_affinity_hit)
        wronged.rel(strayer.rid).trust = clampi(
            wronged.rel(strayer.rid).trust - ht.jealousy_affinity_hit)
        moods.remember(self, wronged, "anger", 0.8,
                       f"the sight of {first(strayer)} and {first(rival)}")
        # 1.4a(C): a public scandal costs the strayer standing (the lover, less)
        strayer.reputation = clampi(strayer.reputation - ht.scandal_rep_hit,
                                    -50, 50)
        rival.reputation = clampi(rival.reputation - ht.scandal_rival_hit,
                                  -50, 50)
        # a wronged spouse's kin cool on the strayer, too (full soap: kin sides)
        for oid, rel in wronged.rels.items():
            if rel.bond == "family":
                kin = self.byid(oid)
                if kin and kin.alive:
                    kin.rel(strayer.rid).affinity = clampi(
                        kin.rel(strayer.rid).affinity - ht.kin_affinity_hit)

    def _romance_progress(self, a, b):
        bt = self.tuning.bonds
        if self._is_child(a) or self._is_child(b):
            return                               # children do not court (1.4d)
        ra, rb = a.rel(b.rid), b.rel(a.rid)
        # a courtship whose member has since wed another is over — dissolve it,
        # so it can never ripen into a second, bigamous marriage.
        if ra.bond == "courting" and (self._partnered(a) or self._partnered(b)):
            self._break_courtships(a, b.rid)
            self._break_courtships(b, a.rid)
            return
        both = min(ra.attraction, rb.attraction), min(ra.affinity, rb.affinity)
        if ra.bond not in ("partner", "family", "colleague") \
                and both[0] > bt.courting_attraction and both[1] > bt.courting_affinity:
            if ra.bond != "courting":
                # partnered folk don't court (that path is an affair, hearts.py);
                # otherwise up to `suitor_max` hearts may vie for one person —
                # a courtship rivalry (1.4f). At suitor_max=1 this is the classic
                # no-triangles rule.
                sm = self.tuning.bonds.suitor_max
                if self._partnered(a) or self._partnered(b) \
                        or self._n_courting(a) >= sm or self._n_courting(b) >= sm:
                    return
                rivalled = self._courting(a) or self._courting(b)
                ra.bond = rb.bond = "courting"
                self.record("romance", a, b,
                            f"{first(a)} and {first(b)} have started courting"
                            + (" — and they are not the only ones interested."
                               if rivalled else "."))
            elif both[1] > bt.marriage_affinity \
                    and min(ra.trust, rb.trust) > bt.marriage_trust \
                    and not self._partnered(a) and not self._partnered(b) \
                    and self.rng.random() < bt.marriage_chance:
                self._wed(a, b)
                self.record("marriage", a, b,
                            f"{first(a)} and {first(b)} are to be married!")

    def bond_update(self, a, b):
        bt = self.tuning.bonds
        r = a.rel(b.rid)
        self._romance_progress(a, b)
        if r.locked or r.bond in ("family", "partner", "colleague", "mentor",
                                  "apprentice", "courting", "enemy", "estranged"):
            return
        aff, tr = r.affinity, r.trust
        if aff > bt.close_friend_affinity and tr > bt.close_friend_trust:
            r.bond = "close_friend"
        elif aff > bt.friend_affinity:
            r.bond = "friend"
        elif aff < bt.enemy_affinity:
            r.bond = "enemy"
        elif aff < bt.rival_affinity:
            r.bond = "rival"
        else:
            r.bond = "acquaintance"

    def _witness_fact(self, a, b, p):
        witnesses = [w for w in self.residents
                     if (self.available(w)
                         or (w.is_player and w.alive
                             and self.tick >= w.travel_until))
                     and w.location == p.name]
        rumor.inject(self, a.name, "quarrelled with", b.name,
                     p.name.replace("the ", ""),
                     weekday_of(self.tick)
                     + (" evening" if hour_of(self.tick) >= 17 else " day"),
                     witnesses, juiciness=0.7,
                     subject_rid=a.rid, object_rid=b.rid)

    def is_market_day(self, d):
        """Weekly in an open-ended game; once, midway, in a set-length one."""
        return (d % 7 == 3) if self.days == 0 else (d == max(3, self.days // 2))

    # ================================================================ director
    def director(self):
        dt, ct = self.tuning.director, self.tuning.calendar
        from .core import season_of, FESTIVALS
        h, m, d = hour_of(self.tick), minute_of(self.tick), day_of(self.tick)
        market = self.is_market_day(d)
        if market and h == 9 and m == 0:
            self.chron("event", "Market day! The square fills with stalls and gossip.")
        # feast days: every so often the whole village turns out together
        if (d % ct.festival_period_days == 0
                and h == ct.festival_start_hour and m == 0):
            name = FESTIVALS[season_of(self.tick, ct.season_days)]
            self.festival_until = self.tick \
                + ct.festival_hours * TICKS_PER_HOUR
            self.chron("event", f"{name[0].upper()}{name[1:]}! The square "
                                f"fills with the whole village — music, "
                                f"drink, and every tongue wagging.")
            self.town.remember("the Market Square", self.tick,
                               f"{name} was held here")
        if self.gathering and self.tick >= self.gathering[0]:
            _, place, text = self.gathering
            self.gathering = None
            self.chron("event", text)
            self.town.remember(place, self.tick, text)
        storm_chance = dt.storm_chance \
            + (ct.winter_storm_bonus
               if season_of(self.tick, ct.season_days) == "winter" else 0)
        if h == 10 and m == 0 and self.rng.random() < storm_chance:
            self.chron("event", "A grey storm rolls off the fells; folk keep indoors.")
            self._storm_until = self.tick + TICKS_PER_HOUR * dt.storm_hours
        storm = self.tick < getattr(self, "_storm_until", -1)
        # the poisoned fail without help; a settled newcomer arrives
        if h == 7 and m == 0:
            if self.mystery:
                self.mystery.poison_tick(self)
            while self.newcomer_queue and self.tick >= self.newcomer_queue[0][0]:
                from .world import spawn_newcomer
                _, role, workplace = self.newcomer_queue.pop(0)
                spawn_newcomer(self, role, workplace)
        if not getattr(self, "_illness_done", False) \
                and d == dt.illness_day and h == 8 and m == 0:
            self._illness_done = True
            v = max((r for r in self.residents if r.alive), key=lambda r: r.age)
            v.ill = True
            self.chron("event", f"{v.name} has taken ill and keeps to bed.")
            from . import family
            family.notify_illness(self, v)
        # a year turns each season: everyone ages, children come of age, the old
        # sicken (fires only on season boundaries → short runs byte-identical)
        ft = self.tuning.family
        if h == 6 and m == 0 and d > 1 and (d - 1) % ft.aging_period_days == 0:
            from . import family
            family.age_tick(self)
        # death of the frail — reshapes inheritances and opens a role. Aging
        # steadily feeds it: more elders, more sicken, more slip away.
        if h == 4 and m == 0:
            for r in list(self.residents):
                if r.alive and r.ill and r.age >= dt.frail_age \
                        and self.rng.random() < dt.frail_death_chance:
                    if r.is_player:
                        self.player_slain = {
                            "wrongful": False, "old_age": True,
                            "text": f"{first(r)} slips away in the night, "
                            f"{r.age} years old — a long life, gently ended. "
                            f"The whole valley will come to the churchyard."}
                    else:
                        self._die(r)
        return storm

    def _die(self, r):
        r.alive = False
        r.location = "— gone —"
        self.record("death", r, None, f"{r.name} has died in the night.")
        from . import folklore                # fresh ground for the haunting layer
        folklore.mark_unquiet(self, r.home)   # (a harmless note unless dialled on)
        heirs = [o for o in self.residents if o.alive
                 and o.rel(r.rid).bond in ("partner", "family")]
        if heirs and r.wealth > 0:
            share = r.wealth / len(heirs)
            for h in heirs:
                h.wealth += share
            self.chron("death", tidy(
                f"  {r.name}'s estate (£{round(r.wealth, 1):g}) passes to "
                f"{', '.join(first(h) for h in heirs)}."))
        self._contest_estate(r, heirs)       # 1.4b: a will can set kin against kin
        for o in self.residents:
            if o.alive and o.rel(r.rid).affinity > 30:
                o.needs["fun"] = clamp(o.needs["fun"] - 0.2)
        open_vacancy(self, r)                # a working role, if any, wants filling

    def _contest_estate(self, r, heirs):
        """A sizable estate can curdle into a motive (1.4b). Whoever got the
        lion's share — the in-married spouse, or the co-heir the will favoured —
        draws the resentment of those who feel cheated of it: an estranged
        former partner cut out entirely, or blood kin galled to see the family's
        money go to (or be shared with) another. A ready spring for the next
        dark deed."""
        ht = self.tuning.hearts
        if not heirs or r.wealth < ht.inherit_grudge_estate_min:
            return
        from . import drives
        partner = next((h for h in heirs
                        if r.rel(h.rid).bond == "partner"), None)
        primary = partner or heirs[0]
        heir_ids = {h.rid for h in heirs}

        aggrieved = []
        for o in self.residents:
            if not o.alive or o.is_player or o is primary or o is r:
                continue
            rel = o.rel(r.rid)
            grasping = o.has("greedy") or o.has("proud")
            # an estranged ex is cut out entirely — no temperament needed to
            # feel it; a grasping intimate left out of the will, or galled to
            # merely share it, feels the "that should have been mine" sting.
            estranged = rel.bond == "estranged"
            left_out = o.rid not in heir_ids and rel.affinity > 25 \
                and rel.bond in ("close_friend", "family")
            co_heir = o.rid in heir_ids and rel.bond == "family"
            if estranged or ((left_out or co_heir) and grasping):
                aggrieved.append((rel.affinity, o))
        seeded = []
        for _aff, o in sorted(aggrieved, key=lambda t: -t[0]):
            ds = drives._ds(self, o.rid, primary.rid)
            ds["grievance"] = clamp(ds["grievance"] + ht.inherit_grudge)
            o.rel(primary.rid).affinity = clampi(
                o.rel(primary.rid).affinity - 15)
            seeded.append(o)
        if seeded:
            self.chron("feud",
                       f"{r.short}'s estate has set kin against kin — "
                       f"{first(seeded[0])} will not soon forgive "
                       f"{first(primary)} for what the will left them.")
            if primary.is_player and len(self.player_notices) < 12:
                self.player_notices.append(
                    f"{first(seeded[0])} blames YOU for how {r.short}'s estate "
                    f"was divided. There is a coldness there now.")

    # ==================================================================== run
    def step(self):
        """Advance the whole town by one tick."""
        storm = self.director()
        from . import venues
        venues.tick(self)                # open/close the day's gatherings
        for r in self.residents:
            if not r.alive:
                continue
            if r.is_player:
                self.update_player_needs(r)
            else:
                self.update_needs(r)
                self.act(r)
        for r in self.residents:
            if r.alive and r.action == "pursue" \
                    and self.tick >= r.travel_until:
                goals.try_execute(self, r)
        self.record_sightings()
        self.resolve_interactions(storm)
        # a vigilant investigator (--prevent) checks in hourly, not daily
        if self.prevent and self.tick % TICKS_PER_HOUR == 0:
            suspicion.maybe_warn(self)
        self.tick += 1
        if self.tick % TICKS_PER_DAY == 0:
                # close out the day's summary BEFORE the midnight hooks, so
                # their chronicle entries land under the new day's header
                s = self.day_stats
                lies = sum(1 for (t, *_x) in self.lies_told
                           if t >= self.tick - TICKS_PER_DAY)
                rumor_line = (f"the rumor reaches {self.seed_holders()}"
                              if self.seed_fact else "no rumor yet stirs")
                self.log.append((self.tick - 1, "summary",
                                 f"— {s['chats']} chats, {s['quarrels']} quarrels, "
                                 f"{s['events']} life-events, {lies} deliberate "
                                 f"distortions; {rumor_line}. —"))
                self.day_stats = {"chats": 0, "quarrels": 0, "events": 0}
                goals.daily(self)
                suspicion.daily(self)
                rumor.daily_reputation(self)
                from . import plots
                plots.check_escalations(self)
                from . import moods, drives, threat, belief, director
                moods.daily(self)        # emotional weather (memories decay) first
                drives.daily(self)       # ...then psychological pressure reads it
                threat.daily(self)       # ...then the ladder spawns/climbs
                belief.daily(self)       # ...the town reads the traces & acts
                director.daily(self)     # ...and the pacing hand keeps it lively
                from . import hearts      # ...and the heart's own turmoil: affairs,
                hearts.daily(self)        # jealousy, partings, the odd reconciliation
                from . import family      # ...and the next generation: births,
                family.daily(self)        # paternity secrets, a clan to fight over
                from . import keepsakes   # ...a home of your own lifts the spirits
                keepsakes.daily(self)
                from . import decor        # ...and a handsome, well-made one more
                decor.daily(self)
                from . import folklore     # ...and the valley's unquiet ground,
                folklore.uncanny_daily(self)  # if the uncanny is dialled on (else off)
                from . import companions   # ...a companion's day (player-only), and
                companions.daily(self)     # the slow warmth of the post
                from . import letters
                letters.daily(self)
                from . import social       # ...and the town reaches out to you
                social.daily(self)         # (player-only: no player → returns at once)
                from . import notoriety    # ...and a quiet day cools the talk of you
                notoriety.daily(self)      # (player-only, byte-identical headless)
                from . import farm        # ...crops ripen, the coop lays
                farm.daily(self)
                from . import justice
                justice.daily(self)
                self.advance_acts()
                self.aborted_today.clear()

    def run(self):
        total = self.days * TICKS_PER_DAY
        while self.tick < total:
            self.step()

    # ================================================================= report
    def _bond_summary(self, r):
        notes = []
        for oid, rel in r.rels.items():
            if rel.bond in ("partner", "family", "enemy", "close_friend",
                            "courting", "mentor", "apprentice", "rival"):
                o = self.byid(oid)
                if o:
                    notes.append(f"{rel.bond.replace('_', ' ')} of {first(o)}")
        return "; ".join(notes[:3])

    def report_lines(self):
        _out = []
        _o = _out.append
        L = "=" * 74
        _o(L); _o("  HOLLOW HEARTH — Phase 0.9 village simulation")
        span = f"{self.days} days" if self.days > 0 \
            else f"endless (day {day_of(self.tick)})"
        _o(f"  {len(self.residents)} residents, {span}, seed {self.seed}")
        _o(L)

        _o("\nTHE VILLAGE\n" + "-" * 74)
        for r in sorted(self.residents, key=lambda r: r.name):
            role = r.role + (f" at {r.workplace}" if r.workplace else "")
            dead = "  †" if not r.alive else ""
            _o(f"  {r.name:<22}{r.age:>3}  {role}  "
                  f"[standing {r.standing():.0f}, {r.faction}]{dead}")
            _o(f"    {', '.join(r.traits)}")
            bs = self._bond_summary(r)
            if bs:
                _o(f"    ties: {bs}")

        _o("\nFACTIONS & INSTITUTIONS\n" + "-" * 74)
        oldf = sum(1 for r in self.residents if r.faction == "old_family")
        _o(f"  Factions: {oldf} old families vs {len(self.residents) - oldf} newcomers")
        for inst, ids in self.institutions.items():
            if ids:
                names = ", ".join(first(self.byid(i)) for i in ids if self.byid(i))
                _o(f"  {inst:<8}: {names}")

        _o("\nTHE MAP — public places & neighbourhoods\n" + "-" * 74)
        for name, p in self.town.places.items():
            if p.kind != "home":
                own = f" (kept by {first(self.byid(p.owner))})" if p.owner >= 0 else ""
                tags = f"  {p.tags}" if p.tags else ""
                _o(f"  {name:<20} {p.privacy:<7}{own}{tags}")
        for r in self.residents:
            nb = self.town.neighbors(r.home)
            if nb:
                who = ", ".join(first(self.byid(self.town.places[n].owner)) for n in nb)
                _o(f"  · {first(r)}'s nearest neighbours: {who}")
                break

        if self.mystery:
            _out.extend(self.mystery.report_lines())

        if self.seed_fact:
            label = ("THE HEADLINE RUMOR (a real clue — watch it rot)"
                     if self.mystery else "A JUICY SECRET WAS PLANTED")
            _o(f"\n{label}\n" + "-" * 74)
            _o(f"  TRUTH: “{self.seed_fact.text()}”")
            if self.seed_witness:
                _o(f"  First known to {first(self.seed_witness)}.")

        _o("\nTHE CHRONICLE\n" + "-" * 74)
        last = None
        icons = {"quarrel": "⚔", "romance": "❀", "marriage": "⚭", "feud": "☒",
                 "betrayal": "🗡", "death": "†", "debt": "£", "reconcile": "☮",
                 "rumor": "🗣", "event": "✦", "care": "✚", "slight": "☍",
                 "suspicion": "👁", "repayment": "£", "disappearance": "†",
                 "blackmail": "✉", "sabotage": "⚒", "theft": "☠",
                 "poisoning": "☠", "flight": "🏃", "arrival": "✦",
                 "succession": "⚙"}
        for tick, cat, text in self.log:
            d = day_of(tick)
            if d != last:
                last = d
                _o(f"\n  ── Day {d} ({weekday_of(tick)}) " + "─" * 40)
            if cat == "summary":
                _o(f"       {text}"); continue
            _o(f"    {icons.get(cat, '·')} {stamp(tick)[6:]:<14} {text}")

        # the living history ledger
        live = [e for e in self.ledger if e.tick >= 0]
        _o("\nTHE LIVING HISTORY — life-events written during the run\n" + "-" * 74)
        if not live:
            _o("  (a quiet stretch — no new history was made)")
        for e in live:
            _o(f"    {stamp(e.tick):<20} [{e.kind:^13}] {e.text}")

        # goals & deeds
        _o("\nGOALS & DEEDS — what people were really up to\n" + "-" * 74)
        any_goal = False
        for r in self.residents:
            for g in r.goals:
                any_goal = True
                t = self.byid(g.target)
                tgt = f" → {first(t)}" if t else ""
                covert = " (covert)" if g.covert else ""
                _o(f"  {first(r)}: {g.kind}{tgt}{covert}  [{g.state}]")
                for tick, line in g.log[:6]:
                    _o(f"      {stamp(tick)[6:]:<14} {line}")
        if not any_goal:
            _o("  (no one had designs beyond the day-to-day)")

        # the lies
        _o("\nDELIBERATE DISTORTIONS — who poisoned the well\n" + "-" * 74)
        if not self.lies_told:
            _o("  (all the rot this run was honest error)")
        else:
            by_liar = {}
            for (t, liar, mode, v) in self.lies_told:
                by_liar.setdefault(liar, []).append((t, mode, v))
            for liar, entries in sorted(by_liar.items(),
                                        key=lambda kv: -len(kv[1])):
                lr = self.byid(liar)
                t, mode, v = entries[0]
                _o(f"  {first(lr):<12} {len(entries)} lie(s) — e.g. "
                      f"[{mode}] “{v.text()}”")
            organic = sum(1 for r in self.residents for f in r.knows.values()
                          if not f.is_truth and not f.deliberate)
            _o(f"  ...plus {organic} garbled-in-good-faith variants "
                  f"held around town.")

        # suspicion arc
        _o("\nSUSPICION — who felt watched, and what it did to them\n" + "-" * 74)
        any_susp = False
        for r in self.residents:
            if r.wary_of or r.suspicion > 0.25 or r.warned:
                any_susp = True
                bits = []
                if r.wary_of:
                    bits.append("wary of " + ", ".join(
                        first(self.byid(w)) for w in sorted(r.wary_of)
                        if self.byid(w)))
                if r.suspicion > 0.25:
                    bits.append(f"suspicion {r.suspicion:.0%}")
                if r.warned:
                    bits.append("was warned of danger")
                _o(f"  {first(r):<12} {'; '.join(bits)}")
        if not any_susp:
            _o("  (no one felt eyes on their back this run)")

        # relationship spotlight (full dimensions)
        _o("\nRELATIONSHIP SPOTLIGHT\n" + "-" * 74)
        pairs = []
        for a in self.residents:
            for b in self.residents:
                if a.rid < b.rid:
                    r = a.rel(b.rid)
                    pairs.append((abs(r.warmth()) + r.attraction / 2, a, b, r))
        pairs.sort(key=lambda x: -x[0])
        for _, a, b, r in pairs[:4]:
            _o(f"  {first(a)} → {first(b)}: {r.bond.replace('_',' ')}")
            _o(f"    affinity {r.affinity:+.0f}  trust {r.trust:+.0f}  "
                  f"respect {r.respect:+.0f}  attraction {r.attraction:.0f}")
            if r.log:
                _o(f"    history: {r.log[-1]}")

        # places remember
        _o("\nPLACES REMEMBER\n" + "-" * 74)
        any_mem = False
        for name, p in self.town.places.items():
            if p.memories:
                any_mem = True
                t, txt = p.memories[-1]
                _o(f"  {name}: “{txt}” ({stamp(t)[:11]})")
        if not any_mem:
            _o("  (nothing memorable happened in public this run)")

        from . import director
        for ln in director.summary_lines(self):
            _o(ln)

        _o("\n" + L)
        _o("  Phase 0.5: intent, deception, reaction, and the feeling of being watched.")
        _o(L)

    # ================================================================== bios
        return _out
    def bio_lines(self, query):
        _out = []
        _o = _out.append
        matches = [r for r in self.residents
                   if query.lower() in r.name.lower()
                   or query.lower() == first(r).lower()] \
            if query != "all" else list(self.residents)
        if not matches:
            _o(f"  (no resident matching {query!r})")
            return _out
        for r in matches:
            L = "=" * 74
            dead = " †" if not r.alive else ""
            _o(f"\n{L}\n  LIFE OF {r.name}{dead} — {r.role}, {r.age}\n{L}")
            _o(f"  traits: {', '.join(r.traits)};  faction: {r.faction};  "
                  f"standing {r.standing():.0f}  (rumor-tarnish "
                  f"{r.rumor_rep:+.0f});  wealth £{r.wealth:.0f}")
            if r.institutions:
                _o(f"  institutions: {', '.join(r.institutions)}")
            from . import aspire
            dream = aspire.ambition_blurb(r)
            if dream and r.alive:
                _o(f"  dreams of: {dream}")
            from . import moods
            for ln in moods.recall_lines(self, r):
                _o(ln)
            bonds = [(rel.warmth(), oid, rel) for oid, rel in r.rels.items()
                     if rel.bond != "acquaintance" or abs(rel.warmth()) > 25]
            bonds.sort(key=lambda x: -abs(x[0]))
            if bonds:
                _o("  ties:")
                for _, oid, rel in bonds[:8]:
                    o = self.byid(oid)
                    if o:
                        _o(f"    {rel.bond.replace('_',' '):<13} {first(o):<12}"
                              f" aff {rel.affinity:+.0f} trust {rel.trust:+.0f}"
                              f" resp {rel.respect:+.0f} attr {rel.attraction:.0f}")
            evs = [self.ledger[i] for i in r.events if i < len(self.ledger)]
            if evs:
                _o("  life so far:")
                for e in evs[:12]:
                    when = "long ago" if e.tick < 0 else stamp(e.tick)
                    _o(f"    {when:<20} [{e.kind:^13}] {e.text}")
            if r.goals:
                _o("  designs:")
                for g in r.goals:
                    t = self.byid(g.target)
                    tgt = f" → {first(t)}" if t else ""
                    _o(f"    {g.kind}{tgt} [{g.state}]"
                          f"{' (covert)' if g.covert else ''}")
                    for tick, line in g.log[:5]:
                        _o(f"        {stamp(tick)[6:]:<14} {line}")
            beliefs = sorted(r.knows.values(), key=lambda f: -f.juiciness)[:5]
            if beliefs:
                _o("  believes:")
                for f in beliefs:
                    tag = " [deliberate lie]" if f.deliberate else \
                        ("" if f.is_truth else " [garbled]")
                    _o(f"    “{f.text()}”{tag}")
            about = [f for o in self.residents if o is not r
                     for f in o.knows.values() if f.subject_rid == r.rid]
            if about:
                variants = {}
                for f in about:
                    variants[f.text()] = variants.get(f.text(), 0) + 1
                _o("  the town says of them:")
                for txt, cnt in sorted(variants.items(), key=lambda kv: -kv[1])[:4]:
                    _o(f"    ({cnt}×) “{txt}”")
            if r.suspicion > 0.05 or r.wary_of:
                wary = ", ".join(first(self.byid(w)) for w in sorted(r.wary_of)
                                 if self.byid(w)) or "no one in particular"
                _o(f"  disquiet: suspicion {r.suspicion:.0%}; wary of {wary}")
            if r.sightings:
                seen = {}
                for s in r.sightings:
                    seen[s.who] = seen.get(s.who, 0) + 1
                tops = sorted(seen.items(), key=lambda kv: -kv[1])[:3]
                names = ", ".join(f"{first(self.byid(w))} ({c}×)"
                                  for w, c in tops if self.byid(w))
                _o(f"  crosses paths most with: {names}")
        return _out
