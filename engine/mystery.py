#!/usr/bin/env python3
"""
Hollow Hearth — Phase 0.5 mystery layer
=======================================
Casts an authored mystery *template* ("The Disappearance") onto the generated
residents, wiring the clues to their real histories and relationships:

  1. CASTS roles (victim, culprit, red herring) by fit — the culprit's motive
     comes from the LIVING-HISTORY LEDGER (a debt, a soured courtship, a feud).
  2. Builds a CLUE GRAPH over PERSISTENT CAUSAL FACTS (motive/means/opportunity),
     so the case survives whether or not the crime is ever committed.
  3. PLACES each clue on a job-holder — the player's future "lens".
  4. Runs a SOLVER that proves an investigator can reach WHO/HOW/WHY from a
     cold start; re-casts if a run isn't solvable.
  5. Hands the culprit a real, covert DARK GOAL (see goals.py): they truly buy
     the means, quarrel, scout the site after dark, and strike — every step
     physically performed, witnessable, and disruptable. All foreshadowing is
     emergent: whatever bystanders saw leaks into the rumor net and mutates.

Prevention is systemic, not scripted: warn the victim (or crowd the site with
watchers) and the strike's preconditions keep failing until the plan collapses
— while motive, means, and the public quarrel all still happened, so the plot
stays fully reconstructable. `--prevent` simply makes the town's natural
watchers (the constable, the curious) vigilant enough to do this reliably.
"""

from .core import (first, drama, stamp, day_of, phase_of, clamp, clampi,
                  TICKS_PER_DAY, TICKS_PER_HOUR)
from . import goals as goals_mod
from . import moods
from . import profiles as profiles_mod

MEANS = ["a coil of rope", "a vial of laudanum", "a heavy iron cudgel",
         "a length of chain", "a bottle of spirits and a locked door"]
SITES = ["the millpond", "the old bridge", "the churchyard", "the crossroads"]
MOTIVES = {
    "debt":        "to escape a crushing debt owed to {v}",
    "spurned":     "over a courtship with {v} that had ended in bitterness",
    "feud":        "to settle a feud with {v} that had festered for years",
    "inheritance": "to seize the contested plot that would pass to {v}",
}

# W11 — the template book. 'departure' is the FALSE mystery: the vanished
# left of their own will; every suspect is innocent; the resolution is a
# letter, not a name.
TEMPLATES = ("disappearance", "theft", "poisoning", "departure")
EVENT_STEP = {"disappearance": "strike", "theft": "steal",
              "poisoning": "dose", "departure": "depart"}
TEMPLATE_MEANS = {
    "disappearance": MEANS,
    "theft": ["a pry-bar", "a set of skeleton keys"],
    "poisoning": ["a vial of laudanum", "a paper of rat-bane"],
    "departure": [""],
}
CASE_OPENED = {
    "disappearance": "{v} has not been seen for days; the village is uneasy.",
    "theft": "{v}'s cottage was entered in the night — their dearest "
             "possession is gone.",
    "poisoning": "{v} lies grey and failing, and the doctor mislikes the "
                 "look of it.",
    "departure": "{v} has not been seen for days; the village is uneasy.",
}


class Clue:
    def __init__(self, cid, claim, text, prereqs, source_kind,
                 source_rid=-1, reliability=0.8, supports=True,
                 about_rid=-1, unlocked_by="", corroborates="", counter_to=""):
        self.cid = cid
        self.claim = claim            # lead | motive | means | opportunity | identity
        self.text = text
        self.prereqs = prereqs        # clue ids that must be discovered first
        self.source_kind = source_kind  # public | testimony | document | object | observation
        self.source_rid = source_rid
        self.reliability = reliability
        self.supports = supports      # False = red herring
        self.about_rid = about_rid    # whom the clue points at (board bookkeeping)
        self.unlocked_by = unlocked_by  # plot step that must have HAPPENED first
        # phase 1.2: which claim this clue independently supports (for
        # corroboration counting), and which cid it disproves (for active
        # false trails). Both inert until 1.2b honors them; "" = pre-1.2.
        self.corroborates = corroborates
        self.counter_to = counter_to


class Mystery:
    def __init__(self, sim):
        self.sim = sim
        self.rng = sim.rng
        self.cast = {}
        self.clues = {}
        self.start = "case_opened"
        self.event_fired = False
        self.event_day = -1
        self.goal = None
        self.player_found = set()      # cids the player has discovered
        self.clue_facts = {}           # cid -> fact lineage, once elicited
        self.template = "disappearance"
        self.resolved = False          # the truth was reached (any route)
        self.prevention_claimed = False
        self.closed_tick = None        # campaign: when this case's story ended
        self.cold = False
        self.moves = set()             # W12: culprit countermeasures used
        self.fled = False
        self.worry_told = set()        # pre-crime worry beats already voiced
        self.profile = profiles_mod.TEXTBOOK   # the case's shape (phase 1.2)
        self.setup()

    # ------------------------------------------------------------------ setup
    def setup(self):
        tt = self.sim.tuning.templates
        weights = [tt.w_disappearance, tt.w_theft, tt.w_poisoning,
                   tt.w_departure]
        self.template = tt.force if tt.force in TEMPLATES else \
            self.rng.choices(TEMPLATES, weights=weights)[0]
        self.profile = profiles_mod.choose(self.sim, self.template)
        for _ in range(8):                     # re-cast until provably solvable
            self.cast_roles()
            self.build_clues()
            ok, path = self.solve()
            if ok:
                self.solution_path = path
                break
        else:
            raise RuntimeError("could not generate a solvable case")
        # the crime as a real plan: the culprit will act it out, step by step.
        # In endless runs the plan gets a shelf life of its own instead of the
        # run horizon — the town's story does not end with it either way.
        # Under the three-act arc the plan lies dormant until act 3 opens
        # (open_act3 sets the true clock, and may re-cast toward the player's
        # own circle).
        if self.sim.tuning.pacing.acts_enabled:
            deadline = 10 ** 9
        else:
            horizon = self.sim.days if self.sim.days > 0 \
                else self.sim.tuning.goals.plot_window_days + 1
            deadline = (horizon - 1) * TICKS_PER_DAY + 23 * TICKS_PER_HOUR
        self.goal = goals_mod.make_dark_goal(
            self.sim, self.cast["culprit"], self.cast["victim"],
            self.means, self.site, deadline, template=self.template)

    def open_act3(self, sim):
        """Act 3 begins: start the plan's real clock — and, if the player
        has woven themselves into the town, re-cast the mystery over the
        same motive edges WEIGHTED toward the faces they know. Attachment
        turns the same mechanics from puzzle into betrayal."""
        player = next((r for r in sim.residents
                       if r.is_player and r.alive), None)
        weight = sim.tuning.pacing.cast_player_weight
        deadline = sim.tick + sim.tuning.goals.plot_window_days \
            * TICKS_PER_DAY
        knows_anyone = player is not None and any(
            rel.warmth() > 5 for rel in player.rels.values())
        # --classic-casting reproduces the pre-1.1b warmth-blind cast for
        # regression: keep whatever was cast at worldgen, never recast.
        if (sim.tuning.pacing.classic_casting
                or not knows_anyone or weight <= 0):
            self.goal.deadline = deadline
            return
        old_goal, old_culprit = self.goal, self.cast.get("culprit")
        for _ in range(8):
            self.cast_roles(player=player, player_weight=weight)
            self.build_clues()
            ok, path = self.solve()
            if ok:
                self.solution_path = path
                break
        else:                            # no solvable weighted cast: keep old
            self.goal.deadline = deadline
            return
        if old_culprit is not None and old_goal in old_culprit.goals:
            old_culprit.goals.remove(old_goal)
        self.player_found = set()
        self.clue_facts = {}
        self.event_fired = False
        self.goal = goals_mod.make_dark_goal(
            sim, self.cast["culprit"], self.cast["victim"],
            self.means, self.site, deadline, template=self.template)
        self._telegraph_personal(sim, player)

    def _telegraph_personal(self, sim, player):
        """Phase 1.1b: when the recast lands the crime on someone the player
        holds dear — or a face they trust as the culprit — the town's dark
        arc stops being a puzzle and becomes personal. The player feels it
        (a mood memory, a plain notice) so attachment reads as dread."""
        V, C = self.cast["victim"], self.cast["culprit"]

        def tie(o):
            rel = player.rel(o.rid)
            if rel.bond == "partner":
                return "partner"
            if rel.bond in ("family", "close_friend"):
                return rel.bond
            if rel.attraction >= sim.tuning.romance.propose_attraction * 0.6:
                return "sweetheart"        # a courtship in progress
            if rel.trust >= sim.tuning.life.friend_trust:
                return "friend"
            return ""

        vt, ct = tie(V), tie(C)
        if not vt and not ct:
            return
        if vt in ("partner", "sweetheart"):
            moods.remember(sim, player, "fear", 0.85,
                           f"a shadow has fallen over {first(V)}", [V.rid])
            sim.player_notices.append(
                f"A cold certainty: whatever is moving in the valley has "
                f"turned toward {first(V)} — the one you love. This is not a "
                f"case now. It is theirs.")
        elif vt:
            moods.remember(sim, player, "fear", 0.7,
                           f"{first(V)} is in someone's sights", [V.rid])
            sim.player_notices.append(
                f"It is {first(V)} — {vt.replace('_', ' ')} of yours — that "
                f"the danger has settled on. You cannot sit this one out.")
        elif ct == "partner":
            moods.remember(sim, player, "fear", 0.8,
                           f"something is wrong with {first(C)}", [C.rid])
            sim.player_notices.append(
                f"Something in {first(C)} has curdled — the person nearest "
                f"you in all the world. You would be the last to want to see "
                f"it, and the first who could.")
        elif ct:
            moods.remember(sim, player, "gloom", 0.6,
                           f"you trusted {first(C)}", [C.rid])
            sim.player_notices.append(
                f"The trail, if you follow it, leads somewhere you will hate: "
                f"toward {first(C)}, whom you counted a {ct.replace('_', ' ')}.")

    def _aff(self, a, b):
        r = a.rels.get(b.rid)
        return r.affinity if r else 0

    def cast_roles(self, player=None, player_weight=0.0):
        res = [r for r in self.sim.residents if r.alive and not r.is_player
               and not self.sim._is_child(r)]      # children keep out of it (1.4d)

        # 1) Prefer a real motive-bearing tie from the LIVING-HISTORY LEDGER — a
        #    debt, a soured courtship, a feud. The culprit holds the grievance.
        LEDGER_MOTIVE = {"debt": "debt", "breakup": "spurned",
                         "feud": "feud", "betrayal": "feud"}
        edges = []
        for e in self.sim.ledger:
            if e.b < 0 or e.kind not in LEDGER_MOTIVE:
                continue
            c, v = self.sim.byid(e.a), self.sim.byid(e.b)
            if c and v and c.alive and v.alive and c is not v:
                edges.append((c, v, LEDGER_MOTIVE[e.kind]))

        if edges:
            hostile = [(c, v, m) for (c, v, m) in edges
                       if min(self._aff(c, v), self._aff(v, c)) < -5] or edges
            if player is not None and player_weight > 0:
                # pull the case toward the player's own circle: the victim
                # they'd grieve, or the culprit they'd vouch for
                def pull(edge):
                    c, v, _ = edge
                    total = 0.0
                    for x in (c, v):
                        rel = player.rels.get(x.rid)
                        if rel:
                            total += max(0.0, min(rel.warmth(),
                                                  player_weight))
                    return total + self.rng.uniform(0, 5)
                culprit, victim, motive = max(hostile, key=pull)
            else:
                culprit, victim, motive = self.rng.choice(hostile)
        else:                                        # 2) fallback: the deepest rift
            victim = self.rng.choice(res)
            antags = sorted((o for o in res if o is not victim),
                            key=lambda o: min(self._aff(o, victim),
                                              self._aff(victim, o)))
            culprit, motive = antags[0], "feud"

        rherr = next((o for o in res if o not in (victim, culprit)
                      and (self._aff(o, victim) < -10 or self._aff(victim, o) < -10)), None) \
            or self.rng.choice([r for r in res if r not in (victim, culprit)])

        if self.template == "departure":
            # the FALSE mystery: the grievance-holder slips away by night.
            # The town will suspect exactly whom you'd expect — the other
            # end of the feud, entirely innocent.
            victim, rherr = culprit, victim
            culprit = victim               # no culprit but themselves
        self.cast = {"victim": victim, "culprit": culprit,
                     "beneficiary": culprit, "red_herring": rherr}
        self.motive = motive
        self.means = self.rng.choice(TEMPLATE_MEANS[self.template])
        if self.template in ("theft", "poisoning"):
            self.site = victim.home        # the deed happens at their door
        else:
            self.site = self.rng.choice(SITES)

    # ---- placement helpers: put each clue in the hands of a fitting job ----
    def _role_holder(self, role, exclude):
        cands = [r for r in self.sim.residents if r.role == role
                 and r not in exclude and not r.is_player]
        return self.rng.choice(cands) if cands else None

    def _neutral(self, exclude, prefer_traits=()):
        cands = [r for r in self.sim.residents
                 if r not in exclude and r.alive and not r.is_player
                 and not self.sim._is_child(r)]
        for t in prefer_traits:
            pref = [r for r in cands if r.has(t)]
            if pref:
                return self.rng.choice(pref)
        return self.rng.choice(cands)

    def build_clues(self):
        """Generate this case's clue graph from its profile (phase 1.2). The
        profile's builder owns and populates self.clues."""
        self.profile.build(self)

    def _build_textbook_clues(self):
        C, V = self.cast["culprit"], self.cast["victim"]
        R = self.cast["red_herring"]
        ex = {C, V}
        postman = self._role_holder("postman", ex) or self._neutral(ex)
        shopman = self._role_holder("shopkeeper", ex) or self._neutral(ex)
        miller = self._role_holder("miller", ex) or self._neutral(ex, ("curious",))
        gossip = self._neutral(ex, ("gossipy", "sociable"))

        self.clues = {}
        add = lambda **k: self.clues.__setitem__(k["cid"], Clue(**k))
        event = EVENT_STEP[self.template]

        if self.template == "departure":
            # a different shape entirely: the trail leads to a letter, and
            # the letter says there was never a crime.
            add(cid="case_opened", claim="lead", prereqs=[],
                source_kind="public", reliability=1.0, about_rid=V.rid,
                unlocked_by=event,
                text=CASE_OPENED[self.template].format(v=first(V)))
            add(cid="rh_grudge", claim="motive", prereqs=["case_opened"],
                source_kind="testimony", source_rid=gossip.rid,
                reliability=0.5, supports=False, about_rid=R.rid,
                unlocked_by=event,
                text=f"{first(R)} and {first(V)} had old bad blood — an "
                     f"easy suspect.")
            add(cid="settled_up", claim="lead", prereqs=["case_opened"],
                source_kind="document", source_rid=shopman.rid,
                reliability=0.9, about_rid=V.rid, unlocked_by="settle",
                text=f"The store's book shows {first(V)} quietly settled "
                     f"every account they had, the week before.")
            add(cid="identity", claim="identity", prereqs=["settled_up"],
                source_kind="document", source_rid=postman.rid,
                reliability=1.0, about_rid=V.rid, unlocked_by="letter",
                text=f"A sealed letter in {first(V)}'s own hand: they left "
                     f"the valley of their own free will, "
                     f"{MOTIVES[self.motive].format(v=first(R))}. There "
                     f"was no crime at all.")
            return

        add(cid="case_opened", claim="lead", prereqs=[], source_kind="public",
            reliability=1.0, about_rid=V.rid, unlocked_by=event,
            text=CASE_OPENED[self.template].format(v=first(V)))

        # NOTE: the feud/motive trail is deliberately NOT gated behind
        # case_opened (the crime). Once the culprit's public quarrel has
        # happened, a diligent investigator can build motive+means (2/3) and
        # move to PREVENT — before anyone is hurt. Only the opportunity/scout
        # clue (below) needs the deed to be imminent.
        add(cid="bad_blood", claim="lead", prereqs=[],
            source_kind="testimony", source_rid=gossip.rid, reliability=0.7,
            about_rid=C.rid, unlocked_by="confront",
            text=f"Gossip at the tavern: {first(C)} and {first(V)} had bad blood between them.")

        add(cid="motive", claim="motive", prereqs=["bad_blood"],
            source_kind="document", source_rid=postman.rid, reliability=0.9,
            about_rid=C.rid, unlocked_by="confront",
            text=f"A letter in the post reveals {first(C)}'s reason to act "
                 f"{MOTIVES[self.motive].format(v=first(V))}.")

        # the means lives in the store LEDGER — physically at the General
        # Store — so its keeper must actually WORK there. If the culprit is
        # themselves the shopkeeper, the ledger still records their purchase
        # (the old code excluded the culprit and fell back to a homemaker with
        # no counter to search — the means went unreachable). Towns with no
        # shopkeeper at all keep the neutral fallback; there the public "odd
        # purchase" gossip is the emergent means route instead.
        store_worker = next((r for r in self.sim.residents
                             if r.workplace == "the General Store"
                             and not r.is_player), None)
        ledger_keeper = store_worker or shopman
        add(cid="means", claim="means", prereqs=["case_opened"],
            source_kind="object", source_rid=ledger_keeper.rid, reliability=0.9,
            about_rid=C.rid, unlocked_by="acquire",
            text=f"The store ledger shows {first(C)} bought {self.means} shortly before.")

        near = f"{first(V)}'s cottage" \
            if self.template in ("theft", "poisoning") else self.site
        add(cid="proximity", claim="opportunity", prereqs=["bad_blood"],
            source_kind="testimony", source_rid=miller.rid, reliability=0.75,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(miller)} saw {first(C)} near {near} that last "
                 f"night, where they had no business.")

        add(cid="anomaly", claim="opportunity", prereqs=["bad_blood"],
            source_kind="observation", reliability=0.8,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(C)}, normally home by dark, kept no such routine that night.")

        # the convergence: WHO. Requires the full true causal chain in hand.
        add(cid="identity", claim="identity",
            prereqs=["motive", "means", "proximity"],
            source_kind="observation", reliability=1.0, about_rid=C.rid,
            text=f"Motive, means, and opportunity all converge on {first(C)}.")

        # --- red herrings & misdirection (supports=False) ---
        add(cid="rh_grudge", claim="motive", prereqs=[],
            source_kind="testimony", source_rid=R.rid, reliability=0.5,
            supports=False, about_rid=R.rid, unlocked_by="confront",
            text=f"{first(R)} also bore {first(V)} a grudge — an easy suspect.")
        add(cid="alibi", claim="lead", prereqs=["bad_blood"],
            source_kind="testimony", source_rid=C.rid, reliability=0.3,
            supports=False, about_rid=C.rid, unlocked_by="scout",
            text=f"{first(C)} swears they never left home that night.")

    # ------------------------------------------------ phase 1.2b builders
    def _case_actors(self):
        """The job-holders a case's clues live on (the player's lenses)."""
        C, V = self.cast["culprit"], self.cast["victim"]
        R = self.cast["red_herring"]
        ex = {C, V}
        postman = self._role_holder("postman", ex) or self._neutral(ex)
        shopman = self._role_holder("shopkeeper", ex) or self._neutral(ex)
        miller = self._role_holder("miller", ex) or self._neutral(ex, ("curious",))
        gossip = self._neutral(ex, ("gossipy", "sociable"))
        store_worker = next((r for r in self.sim.residents
                             if r.workplace == "the General Store"
                             and not r.is_player), None)
        ledger_keeper = store_worker or shopman
        near = f"{first(V)}'s cottage" \
            if self.template in ("theft", "poisoning") else self.site
        return C, V, R, postman, shopman, miller, gossip, ledger_keeper, near

    def _spine(self, add, C, V, R, gossip, postman, ledger_keeper, near):
        """The clues common to every harm-template profile: the public lead,
        the feud/motive thread, the store means. Opportunity and the false
        trail are what the profiles vary, so they are minted by each builder."""
        add(cid="case_opened", claim="lead", prereqs=[], source_kind="public",
            reliability=1.0, about_rid=V.rid, unlocked_by=EVENT_STEP[self.template],
            text=CASE_OPENED[self.template].format(v=first(V)))
        add(cid="bad_blood", claim="lead", prereqs=[],
            source_kind="testimony", source_rid=gossip.rid, reliability=0.7,
            about_rid=C.rid, unlocked_by="confront",
            text=f"Gossip at the tavern: {first(C)} and {first(V)} had bad blood between them.")
        add(cid="motive", claim="motive", prereqs=["bad_blood"],
            source_kind="document", source_rid=postman.rid, reliability=0.9,
            about_rid=C.rid, unlocked_by="confront",
            text=f"A letter in the post reveals {first(C)}'s reason to act "
                 f"{MOTIVES[self.motive].format(v=first(V))}.")
        add(cid="means", claim="means", prereqs=["case_opened"],
            source_kind="object", source_rid=ledger_keeper.rid, reliability=0.9,
            about_rid=C.rid, unlocked_by="acquire",
            text=f"The store ledger shows {first(C)} bought {self.means} shortly before.")

    def _build_hidden_opportunity_clues(self):
        """P2: motive and means are shallow and public; OPPORTUNITY is the
        bottleneck — gated two hops deep behind the night scout. Everyone can
        see why and how; you must prove when and where."""
        actors = self._case_actors()
        C, V, R, postman, shopman, miller, gossip, ledger_keeper, near = actors
        self.clues = {}
        add = lambda **k: self.clues.__setitem__(k["cid"], Clue(**k))
        self._spine(add, C, V, R, gossip, postman, ledger_keeper, near)
        # the extra hop: you must first learn C keeps odd hours at all
        add(cid="whereabouts", claim="lead", prereqs=["bad_blood"],
            source_kind="testimony", source_rid=miller.rid, reliability=0.6,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(miller)} has noticed {first(C)} abroad at odd hours "
                 f"of late — going where, they couldn't say.")
        add(cid="proximity", claim="opportunity", prereqs=["whereabouts"],
            source_kind="testimony", source_rid=miller.rid, reliability=0.75,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(miller)} saw {first(C)} near {near} that last "
                 f"night, where they had no business.")
        add(cid="anomaly", claim="opportunity", prereqs=["whereabouts"],
            source_kind="observation", reliability=0.8,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(C)}, normally home by dark, kept no such routine that night.")
        add(cid="identity", claim="identity",
            prereqs=["motive", "means", "proximity"],
            source_kind="observation", reliability=1.0, about_rid=C.rid,
            text=f"Motive, means, and opportunity all converge on {first(C)}.")
        self._herrings(add, C, R, V)

    def _build_frame_clues(self):
        """P3: an ACTIVE false trail. The red herring has been set up — planted
        means and a planted sighting make them look guilty on the board — until
        you find the letter that proves they were elsewhere. The real culprit's
        motive is the subtler thread. Clear the innocent; find who framed them."""
        actors = self._case_actors()
        C, V, R, postman, shopman, miller, gossip, ledger_keeper, near = actors
        self.clues = {}
        add = lambda **k: self.clues.__setitem__(k["cid"], Clue(**k))
        self._spine(add, C, V, R, gossip, postman, ledger_keeper, near)
        add(cid="proximity", claim="opportunity", prereqs=["bad_blood"],
            source_kind="testimony", source_rid=miller.rid, reliability=0.75,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(miller)} saw {first(C)} near {near} that last "
                 f"night, where they had no business.")
        add(cid="anomaly", claim="opportunity", prereqs=["bad_blood"],
            source_kind="observation", reliability=0.8,
            about_rid=C.rid, unlocked_by="scout",
            text=f"{first(C)}, normally home by dark, kept no such routine that night.")
        add(cid="identity", claim="identity",
            prereqs=["motive", "means", "proximity"],
            source_kind="observation", reliability=1.0, about_rid=C.rid,
            text=f"Motive, means, and opportunity all converge on {first(C)}.")
        # the frame: planted evidence that makes R look guilty
        add(cid="frame_means", claim="means", prereqs=["case_opened"],
            source_kind="object", source_rid=ledger_keeper.rid, reliability=0.7,
            supports=False, about_rid=R.rid, unlocked_by="acquire",
            text=f"The store ledger seems to show {first(R)}, too, bought "
                 f"{self.means} — damning, at a glance.")
        add(cid="frame_proximity", claim="opportunity", prereqs=[],
            source_kind="testimony", source_rid=gossip.rid, reliability=0.6,
            supports=False, about_rid=R.rid, unlocked_by="confront",
            text=f"Someone puts it about that {first(R)} was seen near {near} "
                 f"that night. It is on everyone's lips.")
        # the counter: the letter that breaks the frame
        add(cid="frame_broken", claim="lead", prereqs=[],
            source_kind="document", source_rid=postman.rid, reliability=0.95,
            about_rid=R.rid, unlocked_by="confront", counter_to="frame_proximity",
            text=f"A letter proves {first(R)} was far from {near} that night — "
                 f"they could not have done it. Someone wanted them blamed.")
        add(cid="rh_grudge", claim="motive", prereqs=[],
            source_kind="testimony", source_rid=R.rid, reliability=0.5,
            supports=False, about_rid=R.rid, unlocked_by="confront",
            text=f"{first(R)} also bore {first(V)} a grudge — an easy suspect.")

    def _build_unreliable_clues(self):
        """P4: opportunity rests on a single shaky witness. One sighting is
        not enough — you must CORROBORATE it with a second, independent tell
        before the town (or you) can stand on it."""
        actors = self._case_actors()
        C, V, R, postman, shopman, miller, gossip, ledger_keeper, near = actors
        self.clues = {}
        add = lambda **k: self.clues.__setitem__(k["cid"], Clue(**k))
        self._spine(add, C, V, R, gossip, postman, ledger_keeper, near)
        add(cid="proximity", claim="opportunity", prereqs=["bad_blood"],
            source_kind="testimony", source_rid=miller.rid, reliability=0.4,
            about_rid=C.rid, unlocked_by="scout", corroborates="opportunity",
            text=f"{first(miller)} thinks they saw {first(C)} near {near} "
                 f"that night — but the light was poor, and they won't swear to it.")
        add(cid="anomaly", claim="opportunity", prereqs=["bad_blood"],
            source_kind="observation", reliability=0.5,
            about_rid=C.rid, unlocked_by="scout", corroborates="opportunity",
            text=f"{first(C)}, normally home by dark, kept no such routine that night.")
        add(cid="identity", claim="identity",
            prereqs=["motive", "means", "proximity", "anomaly"],
            source_kind="observation", reliability=1.0, about_rid=C.rid,
            text=f"Motive, means, and two independent sightings converge on "
                 f"{first(C)}.")
        self._herrings(add, C, R, V)

    def _build_confession_clues(self):
        """P5: the physical evidence is thin — this case turns on a CONFESSION.
        Build the motive, and it opens the way to the thing that names them
        outright: a co-conspirator's account, or the culprit's own incautious
        words, set down and lodged where they can be found. Work the story,
        not the ledger."""
        actors = self._case_actors()
        C, V, R, postman, shopman, miller, gossip, ledger_keeper, near = actors
        self.clues = {}
        add = lambda **k: self.clues.__setitem__(k["cid"], Clue(**k))
        self._spine(add, C, V, R, gossip, postman, ledger_keeper, near)
        accomplice = self._neutral({C, V, R}, ("timid", "meek"))
        # the weak link talked — and it was set down in a statement carried by
        # the post, so a diligent search of the mails turns it up.
        add(cid="confession", claim="confession", prereqs=["motive"],
            source_kind="document", source_rid=postman.rid, reliability=0.95,
            about_rid=C.rid, unlocked_by="confront",
            text=f"A statement in the post, in {first(accomplice)}'s shaking "
                 f"hand: it was {first(C)} — and here is how they know. As "
                 f"good as a confession.")
        add(cid="identity", claim="identity",
            prereqs=["motive", "confession"],
            source_kind="document", reliability=1.0, about_rid=C.rid,
            text=f"Motive, and a confession that names {first(C)}: it is done.")
        self._herrings(add, C, R, V)

    def _build_contested_motive_clues(self):
        """P6: the MEANS is plain and the deed certain — but two people had
        reason to want it, and the town cannot say which. The physical TRACE
        left at the scene is what parts the guilty from the merely bitter."""
        actors = self._case_actors()
        C, V, R, postman, shopman, miller, gossip, ledger_keeper, near = actors
        self.clues = {}
        add = lambda **k: self.clues.__setitem__(k["cid"], Clue(**k))
        self._spine(add, C, V, R, gossip, postman, ledger_keeper, near)
        # a SECOND, equally plausible motive — pointing the wrong way
        add(cid="motive_contested", claim="motive", prereqs=[],
            source_kind="testimony", source_rid=gossip.rid, reliability=0.7,
            supports=False, about_rid=R.rid, unlocked_by="confront",
            text=f"{first(R)} had every bit as much reason as anyone to wish "
                 f"{first(V)} ill — the town is split on which of them it was.")
        # the physical trace that settles it — tied to the real culprit
        add(cid="trace", claim="trace", prereqs=["case_opened"],
            source_kind="object", source_rid=miller.rid, reliability=0.9,
            about_rid=C.rid, unlocked_by="scout",
            text=f"Left at the scene, a thing that could only be {first(C)}'s — "
                 f"the trace that no bitter word can explain away.")
        add(cid="identity", claim="identity",
            prereqs=["means", "trace"],
            source_kind="observation", reliability=1.0, about_rid=C.rid,
            text=f"The means, and a trace that is {first(C)}'s alone: it "
                 f"could have been no one else.")
        add(cid="alibi", claim="lead", prereqs=[],
            source_kind="testimony", source_rid=C.rid, reliability=0.3,
            supports=False, about_rid=C.rid, unlocked_by="scout",
            text=f"{first(C)} swears they never left home that night.")

    def _herrings(self, add, C, R, V):
        """The passive red herrings shared by textbook/hidden/unreliable."""
        add(cid="rh_grudge", claim="motive", prereqs=[],
            source_kind="testimony", source_rid=R.rid, reliability=0.5,
            supports=False, about_rid=R.rid, unlocked_by="confront",
            text=f"{first(R)} also bore {first(V)} a grudge — an easy suspect.")
        add(cid="alibi", claim="lead", prereqs=["bad_blood"],
            source_kind="testimony", source_rid=C.rid, reliability=0.3,
            supports=False, about_rid=C.rid, unlocked_by="scout",
            text=f"{first(C)} swears they never left home that night.")

    # --------------------------------------------- pre-crime worry beats
    def note_step(self, sim, kind):
        """A dark step just completed: the town FEELS it, even before it
        knows what it is. These beats are the player's way in — the case
        announcing that it exists — and they name the one in danger, never
        the one moving. The FALSE mystery (departure) gets the same worried
        talk, so a signal is a lead, not an answer. Played sessions only:
        a headless town has no one to tell."""
        player = next((r for r in sim.residents
                       if r.is_player and r.alive), None)
        if player is None or sim.player_jailed or kind in self.worry_told:
            return
        V = self.cast["victim"]
        line = ""
        if self.template == "departure":
            if kind == "settle":
                line = (f"{first(V)} has been quietly settling every account "
                        f"they have in town. Folk wonder what it means.")
        elif kind == "confront":
            line = (f"There is worried talk about {first(V)}: hard words "
                    f"thrown in public, and those who wish them well are "
                    f"uneasy.")
        elif kind == "scout":
            line = (f"{first(V)} has felt watched of late — something moved "
                    f"by their fence after dark, where nothing should. "
                    f"Their friends are afraid for them.")
        if not line:
            return
        self.worry_told.add(kind)
        sim.chron("suspicion", line)
        sim.player_notices.append(f"uneasy talk: {line}")

    # ------------------------------------------------------------ aftermath
    def aftermath(self, sim):
        """The event happened un-stopped: the town reacts by template, and
        life goes on — fear, grief, a gathering, an inquiry; never an
        ending."""
        from .core import clamp
        V = self.cast["victim"]
        heavy = self.template in ("disappearance", "departure")
        for o in sim.residents:
            if not o.alive:
                continue
            o.needs["fun"] = clamp(o.needs["fun"] - (0.12 if heavy else 0.06))
            rel = o.rels.get(V.rid)
            if rel and rel.bond in ("family", "partner", "close_friend"):
                o.needs["fun"] = clamp(o.needs["fun"] - 0.3)
                o.needs["social"] = clamp(o.needs["social"] - 0.25)
                if heavy:
                    sim.record("grief", o, None,
                               f"{first(o)} is inconsolable over {first(V)}.")
        if heavy:
            sim.chron("event", "Fear settles over the village: doors are "
                               "barred early, and no one walks alone after "
                               "dark.")
            next_ten = day_of(sim.tick) * TICKS_PER_DAY + 10 * TICKS_PER_HOUR
            sim.gathering = (next_ten, "the Churchyard",
                             f"The village gathers at the Churchyard to "
                             f"grieve for {first(V)}, and to trade fearful "
                             f"whispers.")
        elif self.template == "theft":
            sim.chron("event", f"Word of the theft runs the lanes: locks "
                               f"are oiled, dogs let loose, and every "
                               f"stranger looked at twice.")
        elif self.template == "poisoning":
            sim.chron("event", f"The doctor does not leave {first(V)}'s "
                               f"side — and will not say the word everyone "
                               f"is thinking.")
        # the constable opens an inquiry on whoever the talk points at
        constable = next((r for r in sim.residents
                          if r.role == "constable" and r.alive), None)
        if constable:
            from . import suspicion as susp
            best = None
            for o in sim.residents:
                if o is constable or not o.alive:
                    continue
                n = len(susp._alarming_facts(sim, constable, o.rid))
                if n and (best is None or n > best[0]):
                    best = (n, o.rid)
            if best:
                constable.vigil = (best[1], sim.tick + 3 * TICKS_PER_DAY)
                o = sim.byid(best[1])
                sim.chron("suspicion",
                          f"{first(constable)} has opened an inquiry, and is "
                          f"watching {first(o)} closely.")
        # the case announces itself to the player: the lead lands in the
        # casebook unbidden, flagged as THE CASE — investigation has a
        # doorway even for a player who missed every whisper before it.
        player = next((r for r in sim.residents
                       if r.is_player and r.alive), None)
        if player is not None and not sim.player_jailed:
            c = self.open_case(sim, player)
            if c is not None:
                sim.player_notices.append(
                    f"THE CASE IS OPEN — {c.text} The town wants answers. "
                    f"(casebook, board, ask <name> about <name>, "
                    f"search <place>)")
            self._suspect_bystander(sim, player, constable)
            # phase 1.1d: if the fallen was dear to the player, the grief is
            # not a clue to be filed — it is a wound that persists (a gloom
            # memory carried into the chapters to come).
            V = self.cast["victim"]
            prel = player.rel(V.rid)
            if prel.bond in ("family", "partner", "close_friend") \
                    or prel.attraction >= sim.tuning.romance.propose_attraction \
                    * 0.6:
                moods.remember(sim, player, "gloom",
                               sim.tuning.campaign.lost_love_grief,
                               f"you could not save {first(V)}", [V.rid])
                sim.player_notices.append(
                    f"{first(V)} is gone, and the case in your hands is cold "
                    f"comfort. This one you will carry.")

    def _suspect_bystander(self, sim, player, constable):
        """Full stakes, telegraphed: a player whom honest folk saw at the
        site around the deed becomes a real suspect. The fact is FALSE as a
        charge (the player did nothing), so justice's alibi test decides it
        — but a snoop who truly was there after dark has no 'elsewhere'
        to be seen at, and the town wants someone to blame."""
        if constable is None or not player.alive:
            return
        near = {self.site}
        seen_by = None
        for o in sim.residents:
            if o.is_player or not o.alive:
                continue
            for s in o.sightings:
                if (s.who == player.rid and s.where in near
                        and self.event_day - 1 <= day_of(s.tick)
                        <= self.event_day
                        and phase_of(s.tick) == "night"):
                    seen_by = o
                    break
            if seen_by:
                break
        if seen_by is None:
            return
        from . import rumor
        rumor.inject(
            sim, player.name, "was seen lurking near", self.site, self.site,
            "the night it happened", [constable, seen_by], juiciness=0.85,
            subject_rid=player.rid, kind="crime",
            day=self.event_day, phase="night",
            note=f"{first(player)} was at {self.site} that very night — "
                 f"{first(seen_by)} will say so plainly.")
        constable.wary_of.add(player.rid)
        constable.vigil = (player.rid, sim.tick + 2 * TICKS_PER_DAY)
        sim.chron("suspicion",
                  f"{first(seen_by)} recalls seeing {first(player)} near "
                  f"{self.site} that night — and {first(constable)}'s eye "
                  f"turns on the newcomer.")
        sim.player_notices.append(
            f"{first(constable)} asks, not gently: what business had you "
            f"near {self.site} that night? Best hope honest folk saw you "
            f"elsewhere — the town wants someone to blame.")

    # ------------------------------------------------- the player's way in
    def step_done(self, kind):
        if kind == "":
            return True
        return any(s.kind == kind and s.done for s in self.goal.steps)

    def _grant(self, sim, player, c):
        """Hand a clue to the player as a held Fact (kind='clue')."""
        from . import rumor
        self.player_found.add(c.cid)
        if c.cid not in self.clue_facts:
            f = rumor.inject(sim, "", "", "", "", "", [player],
                             juiciness=0.5, subject_rid=c.about_rid,
                             kind="clue", note=c.text)
            f.heard_from = c.source_rid
            self.clue_facts[c.cid] = f.lineage
        else:
            pass                        # already minted (shouldn't recur)
        # convergence is automatic once the profile's true chain is in hand
        if self.profile.convergence <= self.player_found:
            self.player_found.add("identity")
        # the false mystery resolves the moment the letter is read
        if self.template == "departure" and c.cid == "identity":
            self.resolved = True
            V = self.cast["victim"]
            sim.chron("event", f"The truth is out: {first(V)} left the "
                               f"valley of their own free will. There was "
                               f"never a crime — only an empty chair.")
        return c

    def open_case(self, sim, player):
        """The public lead: free once the disappearance has happened."""
        c = self.clues["case_opened"]
        if self.step_done(c.unlocked_by) and c.cid not in self.player_found:
            return self._grant(sim, player, c)
        return None

    def elicit(self, sim, player, teller):
        """Ask a specific person about the case. Yields their next clue if
        (a) the plot step that creates it has actually happened, and
        (b) the player knows enough to ask the right question (prereqs)."""
        self.open_case(sim, player)
        for c in self.clues.values():
            if c.source_rid != teller.rid or c.cid in self.player_found:
                continue
            if c.source_kind not in ("testimony",):
                continue
            if not self.step_done(c.unlocked_by):
                continue
            if not all(p in self.player_found for p in c.prereqs):
                continue
            return self._grant(sim, player, c)
        return None

    def search(self, sim, player, place_name):
        """Documents and objects live where their keeper works."""
        self.open_case(sim, player)
        for c in self.clues.values():
            if c.cid in self.player_found or c.source_rid < 0:
                continue
            if c.source_kind not in ("document", "object"):
                continue
            keeper = sim.byid(c.source_rid)
            if not keeper or keeper.workplace != place_name:
                continue
            if not self.step_done(c.unlocked_by):
                continue
            return self._grant(sim, player, c)
        return None

    def observe_anomaly(self, sim, player, watched_rid):
        """Following the culprit abroad at night IS the opportunity evidence:
        you personally see them out where they have no business, near the
        site. A stakeout that lands grants BOTH opportunity clues (anomaly +
        proximity) — the watcher is the witness, so it need not be self-
        defeating."""
        granted = None
        for cid in ("anomaly", "proximity"):
            c = self.clues.get(cid)
            if (c and watched_rid == c.about_rid
                    and self.step_done(c.unlocked_by)
                    and c.cid not in self.player_found):
                granted = self._grant(sim, player, c)
        return granted

    # ------------------------------------------------------- board & verdicts
    def claim_support(self, sim, player, claim, suspect_rid):
        """supported / disputed / none — strictly from what the player holds.

        Phase 1.2b generalizes this over the case profile: a claim a clue
        `corroborates` counts toward it; a claim in the profile's
        `corroborate` set needs TWO independent clues (or one of high
        reliability); and a found clue that is `counter_to` a supporting one
        disputes it (the frame, broken)."""
        pt = sim.tuning.player
        supporting = [c for c in self.clues.values()
                      if c.cid in self.player_found
                      and c.about_rid == suspect_rid
                      and (c.claim == claim or c.corroborates == claim)]
        # active disproof: a found counter-clue kills the clue it targets
        countered = {c.counter_to for c in self.clues.values()
                     if c.cid in self.player_found and c.counter_to}
        live = [c for c in supporting if c.cid not in countered]
        need = pt.corroboration_min if claim in self.profile.corroborate else 1
        strong = any(c.reliability >= pt.high_reliability for c in live)
        found_clue = len(live) >= need or (bool(live) and strong)
        # the frame stands until you break it: some support, but none of it live
        broken_frame = bool(supporting) and not live

        held = [f for f in player.knows.values()
                if f.subject_rid == suspect_rid]
        emergent = False
        V = self.cast["victim"]
        if claim == "motive":
            emergent = any(f.object_rid == V.rid and drama(f) >= 2
                           for f in held)
        elif claim == "means":
            emergent = any("buying" in f.verb for f in held)
        elif claim == "opportunity":
            emergent = any("lurking" in f.verb or
                           (f.place == self.site and f.phase == "night")
                           for f in held)
        if found_clue or emergent:
            status = "supported"
        elif broken_frame:
            status = "disputed"
        else:
            status = "none"
        if claim == "opportunity" and status == "supported":
            from .core import contradicts
            opp = [f for f in held
                   if "lurking" in f.verb or f.place == self.site]
            if any(contradicts(a, b) for a in held if a.kind == "alibi"
                   for b in opp):
                status = "disputed"
        return status

    def accuse(self, sim, player, suspect):
        """Public accusation. Before the strike = a prediction with teeth;
        after = the resolution. Returns a verdict dict for the UI."""
        from . import rumor
        from .core import clampi, clamp
        pt = sim.tuning.player
        C, V = self.cast["culprit"], self.cast["victim"]
        pre_event = not self.event_fired and self.goal.state == "active"
        # in the false mystery there is no culprit: every name is a wrong one
        correct = suspect is C and self.template != "departure"
        # phase 1.2b: weigh the claims THIS case turns on (the profile's set —
        # motive/means/opportunity for the classic shapes, but e.g.
        # motive/confession for P5). Textbook is unchanged.
        support = {cl: self.claim_support(sim, player, cl, suspect.rid)
                   for cl in self.profile.claims}
        n_supported = sum(1 for v in support.values() if v == "supported")

        # a name alone does not carry the day: prevention needs at least one
        # supported claim, a conviction at least two. A right hunch with
        # nothing behind it leaves the culprit warier, not undone.
        convict_min = getattr(pt, "accuse_convict_min", 2)
        prevent_min = getattr(pt, "accuse_prevent_min", 1)

        if not correct:
            player.reputation = clampi(
                player.reputation - pt.slander_rep_hit, -50, 50)
            suspect.rel(player.rid).affinity = clampi(
                suspect.rel(player.rid).affinity - pt.slander_affinity_hit)
            suspect.rel(player.rid).trust = clampi(
                suspect.rel(player.rid).trust - pt.slander_affinity_hit)
            rumor.inject(sim, suspect.name, "was heard threatening",
                         first(V), self.site, "so the newcomer claims",
                         [r for r in sim.residents if r.alive][:4],
                         juiciness=0.8, subject_rid=suspect.rid, truth=False,
                         deliberate=True, liar=player.rid)
            C.suspicion = clamp(C.suspicion + pt.alerted_suspicion)
            sim.record("slight", suspect, player,
                       f"{first(player)} publicly accused {first(suspect)} — "
                       f"and the village is not convinced.")
            outcome = "wrong"
        elif pre_event and n_supported >= prevent_min:
            self.prevention_claimed = True
            V.warned = True
            V.warned_by = player.rid
            constable = next((r for r in sim.residents
                              if r.role == "constable" and r.alive), None)
            if constable:
                constable.vigil = (C.rid, sim.tick + 3 * TICKS_PER_DAY)
            C.suspicion = clamp(C.suspicion + pt.alerted_suspicion)
            player.reputation = clampi(player.reputation + 5, -50, 50)
            sim.chron("suspicion",
                      f"{first(player)} lays it out plainly: {first(C)} means "
                      f"harm to {first(V)}. The village stirs; watch is set.")
            outcome = "prevented"
        elif not pre_event and n_supported >= convict_min:
            sim.chron("event", f"{first(player)} names {first(C)} before the "
                               f"village, and the pieces hold together.")
            # W13: a conviction removes the culprit and opens a vacancy
            self.resolved = True
            C.alive = False
            C.location = "— taken —"
            sim.chron("event", f"{first(C)} is taken to the assizes; the "
                               f"valley breathes again.")
            from .world import open_vacancy
            open_vacancy(sim, C)
            self._solve_fallout(sim, player, C)
            outcome = "convicted"
        else:
            # the right name, but too little to make it stick
            C.suspicion = clamp(C.suspicion + pt.alerted_suspicion)
            sim.chron("suspicion",
                      f"{first(player)} points at {first(C)} — but with too "
                      f"little to show, the village will not move on a "
                      f"newcomer's word.")
            outcome = "unproven"
        return {"correct": correct, "pre_event": pre_event,
                "support": support, "n_supported": n_supported,
                "outcome": outcome}

    # ------------------------------------------- phase 1.1d: the residue
    def _solve_fallout(self, sim, player, culprit):
        """Naming a culprit is never free. Those who loved them do not thank
        the newcomer who took them to the assizes — the grief curdles into a
        grudge, seeded straight into the drives that can climb into a fresh
        arc aimed at the player. When the culprit was the player's OWN friend
        or kin, the wound cuts both ways: the town's next case inherits it."""
        from . import drives, moods
        if player is None or not player.alive:
            return
        ct = sim.tuning.campaign
        mourners = [o for o in sim.residents
                    if o.alive and not o.is_player and o is not culprit
                    and o.rel(culprit.rid).bond in ("family", "partner",
                                                    "close_friend")]
        for o in mourners:
            ds = drives._ds(sim, o.rid, player.rid)
            ds["grievance"] = clamp(ds["grievance"] + ct.solve_kin_grudge)
            moods.remember(sim, o, "anger", 0.6,
                           f"{first(player)} took {first(culprit)} from them",
                           [player.rid])
        if mourners:
            sim.player_notices.append(
                f"It is done — but {first(culprit)}'s people watched you name "
                f"them, and they will not forget whose word it was. Their "
                f"grief has your face on it now.")
        # was the culprit dear to YOU? then the win is a private grief too
        prel = player.rel(culprit.rid)
        if prel.bond in ("family", "partner", "close_friend") \
                or prel.trust >= sim.tuning.life.friend_trust:
            moods.remember(sim, player, "gloom", 0.7,
                           f"you gave up {first(culprit)}, once a friend",
                           [culprit.rid])
            sim.player_notices.append(
                f"You did what was right, and it feels like nothing of the "
                f"kind. {first(culprit)} was yours to trust, once.")

    def poison_tick(self, sim):
        """Each morning, the poisoning presses: unresolved, the victim
        fails; resolved (the dosing named and stopped), they mend."""
        if self.template != "poisoning" or not self.event_fired:
            return
        V = self.cast["victim"]
        if not V.alive:
            return
        if self.resolved or V.warned:
            if V.ill:
                V.ill = False
                sim.chron("event", f"With the dosing stopped, colour is "
                                   f"coming back to {first(V)}'s face. They "
                                   f"will live.")
            return
        V.ill = True
        tt = sim.tuning.templates
        if day_of(sim.tick) - self.event_day >= tt.poison_days:
            sim._die(V)
            sim.chron("death", f"The poison finished its work: {first(V)} "
                               f"is gone, and now everyone knows what it "
                               f"was.")

    # ---------------------------------------------- W12: the culprit endgame
    def culprit_moves(self, sim):
        """A cornered culprit does not sit still: evidence burns, witnesses
        go quiet, the investigator gains a new friend — or a cold trail."""
        from . import rumor
        et = sim.tuning.endgame
        if self.template == "departure":
            return
        C = self.cast["culprit"]
        player = next((r for r in sim.residents
                       if r.is_player and r.alive), None)
        if not C.alive or self.fled or self.resolved \
                or C.suspicion < et.move_suspicion:
            return
        if ("destroy" not in self.moves and self.event_fired
                and C.means_held and sim.rng.random() < et.destroy_chance):
            self.moves.add("destroy")
            C.means_held.clear()
            self.goal.log.append((sim.tick, "burned what could burn, sank "
                                            "what could sink"))
            sim.chron("suspicion", f"Smoke rose late from {first(C)}'s "
                                   f"chimney — a strange hour for a fire.")
            return
        if ("intimidate" not in self.moves
                and "proximity" in self.player_found
                and sim.rng.random() < et.intimidate_chance):
            self.moves.add("intimidate")
            witness = sim.byid(self.clues["proximity"].source_rid)
            if witness and witness.alive:
                witness.needs["fun"] = max(0.0, witness.needs["fun"] - 0.3)
                f = rumor.fabricate_alibi(sim, C, [witness],
                                          day=self.event_day
                                          if self.event_day > 0 else None)
                sim.lies_told.append((sim.tick, C.rid, "intimidate", f))
                sim.chron("suspicion",
                          f"{first(C)} and {first(witness)} spoke low and "
                          f"briefly; {first(witness)} has been pale and "
                          f"sure of nothing since.")
            return
        if ("befriend" not in self.moves and player is not None
                and C.has("cunning") and player.rid in C.wary_of
                and sim.rng.random() < et.befriend_chance):
            self.moves.add("befriend")
            R = self.cast["red_herring"]
            C.rel(player.rid).affinity = clampi(
                C.rel(player.rid).affinity + 20)
            lie = rumor.inject(
                sim, R.name, "was seen lurking near", self.site, self.site,
                "after dark", [player], juiciness=0.8, subject_rid=R.rid,
                truth=False, deliberate=True, liar=C.rid)
            sim.lies_told.append((sim.tick, C.rid, "befriend", lie))
            sim.player_notices.append(
                f"{first(C)} has been strangely warm to you of late — a "
                f"drink stood, a confidence shared: “{lie.text()}”")
            return
        if (self.event_fired and "flee" not in self.moves
                and C.suspicion >= et.flee_suspicion
                and sim.rng.random() < et.flee_chance):
            self.moves.add("flee")
            self.fled = True
            C.alive = False
            C.location = "— fled —"
            sim.record("flight", C, None,
                       f"{first(C)} is GONE — bed unslept-in, hearth cold. "
                       f"Flight, and as good as a confession.")
            sim.chron("event", f"{first(C)} has fled the valley in the "
                               f"night. The lanes are loud with it.")

    # ------------------------------------------------------------------ solver
    def solve(self):
        """Fixpoint over the unlock graph: what can a cold-start investigator reach?"""
        discoverable = {self.start}
        order = []
        changed = True
        while changed:
            changed = False
            for cid, c in self.clues.items():
                if cid in discoverable:
                    continue
                if all(p in discoverable for p in c.prereqs):
                    discoverable.add(cid)
                    order.append(cid)
                    changed = True
        self.discoverable = discoverable
        # the case is solvable iff the convergence node is reachable AND the
        # profile's demands are met from a cold start (phase 1.2b): every
        # corroborated claim has two independent supporting clues in reach,
        # and an active frame's counter-clue is reachable so the innocent can
        # be cleared.
        ok = "identity" in discoverable
        need = self.sim.tuning.player.corroboration_min
        for claim in self.profile.corroborate:
            n = sum(1 for c in self.clues.values()
                    if c.cid in discoverable and c.supports
                    and (c.claim == claim or c.corroborates == claim))
            if n < need:
                ok = False
        if self.profile.false_trail == "active":
            counters = [c for c in self.clues.values() if c.counter_to]
            if counters and not any(c.cid in discoverable for c in counters):
                ok = False
        return ok, [self.start] + order

    # ------------------------------------------------------------------ report
    def report_lines(self):
        _out = []
        _o = _out.append
        line = "-" * 74
        C, V = self.cast["culprit"], self.cast["victim"]
        R = self.cast["red_herring"]
        g = self.goal

        if self.sim.cold_cases:
            _o("\nPAST CASES — this town remembers\n" + line)
            for c in self.sim.cold_cases:
                _o(f"  #{c['case']}: the {c['template']} of "
                      f"{c['victim']} (culprit: {c['culprit']}) — "
                      f"{c['outcome']}")

        _o("\nTHE CASE — hidden ground truth\n" + line)
        _o(f"  Template : The {self.template.capitalize()}"
              + ("  [A FALSE MYSTERY — no crime at all]"
                 if self.template == "departure" else "")
              + (f"  (case #{self.sim.case_count})"
                 if self.sim.case_count > 1 else ""))
        motive_txt = MOTIVES[self.motive].format(v=first(V))
        _o(f"  Victim   : {V.name} ({V.role})")
        _o(f"  Culprit  : {C.name} ({C.role})")
        _o(f"  Motive   : {motive_txt[0].upper() + motive_txt[1:]}")
        _o(f"  Means    : {self.means}")
        _o(f"  Site     : {self.site}")
        _o(f"  Red herring: {R.name} — a plausible but innocent suspect")

        _o("\nTHE PLOT, AS IT ACTUALLY UNFOLDED — the culprit's own diary\n" + line)
        if not g.log:
            _o("  (the plot never got moving)")
        for tick, text in g.log:
            _o(f"    ✦ {stamp(tick)[6:]:<14} {text}")
        steps = {s.kind: s for s in g.steps}
        chain = " → ".join(f"{k}{'✓' if s.done else '✗'}"
                           for k, s in steps.items())
        _o(f"  Plan: {chain}   [{g.state}]")

        _o("\nWHERE THE EVIDENCE LIVES — clue placements (your job is your lens)\n" + line)
        for cid, c in self.clues.items():
            if cid == self.start:
                continue
            if c.source_rid >= 0:
                s = self.sim.byid(c.source_rid)
                who = f" — via {c.source_kind} from {first(s)} the {s.role}"
            else:
                who = f" — via {c.source_kind}"
            tag = "  [RED HERRING]" if not c.supports else ""
            _o(f"    ·[{c.claim:^11}] {c.text}")
            _o(f"        {who}  (reliability {c.reliability:.0%}){tag}")

        _o("\nSOLVABILITY PROOF — an ideal investigator's deduction path\n" + line)
        for step, cid in enumerate(self.solution_path):
            c = self.clues[cid]
            via = "" if not c.prereqs else f"  (unlocked by: {', '.join(c.prereqs)})"
            _o(f"    {step}. discover “{cid}” [{c.claim}]{via}")
        ok = "identity" in self.discoverable
        _o(f"\n  {'✔' if ok else '✗'} Case is {'SOLVABLE' if ok else 'NOT solvable'} "
              f"from a cold start.")
        _o(f"    WHO : {C.name}")
        _o(f"    HOW : {self.means}, near {self.site}   [means + proximity]")
        _o(f"    WHY : {MOTIVES[self.motive].format(v=first(V))}   [motive]")

        _o("\nOUTCOME\n" + line)
        acted = any(s.done for s in g.steps)
        if self.event_fired:
            _o(f"  ✝ The crime happened: {V.name} vanished near {self.site}.")
            _o(f"    The causal trail persists as evidence — the case is "
                  f"solvable in the aftermath.")
        elif g.state == "failed" and acted:
            # don't claim a warning "saved" them unless you actually set the
            # watch — a plot can collapse on its own before any warning lands.
            player = next((r for r in self.sim.residents if r.is_player),
                          None)
            if getattr(self, "prevention_claimed", False):
                how = "you named them, and the watch closed the window"
            elif (V.warned and player is not None
                    and V.warned_by == player.rid):
                how = "you warned them, and the door stayed barred"
            elif V.warned:
                how = "the town grew wary, and the moment never came"
            else:
                how = "hemmed in by watchful eyes, their nerve failed"
            _o(f"  ✔ PREVENTED. {first(V)} is safe — the plot collapsed "
                  f"({how}).")
            _o(f"    But motive, means, and the quarrel all still happened, "
                  f"so the PLOT")
            _o(f"    remains fully reconstructable: you can prove what "
                  f"{first(C)} intended.")
            _o(f"    (Best ending: the tragedy averted AND the truth understood.)")
        elif g.state == "failed":
            _o(f"  ✔ The plot came to nothing — {first(C)} never found "
                  f"their moment.")
        else:
            _o("  (the plot did not reach its conclusion in the simulated window)")
        if V.warned:
            _o(f"    {first(V)} had been quietly warned to stay among folk.")
        return _out
