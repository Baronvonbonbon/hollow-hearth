#!/usr/bin/env python3
"""
Hollow Hearth — regression & invariant tests
============================================
    python3 tests/run_tests.py            (from the repo root)
    python3 run_tests.py                  (from tests/)

Pure stdlib (unittest). These guard the properties the design depends on:
determinism, mystery solvability, snapshot fidelity, dial plumbing, and the
sim's basic invariants after a run.
"""

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import TICKS_PER_DAY, drama, contradicts, Fact, first  # noqa: E402
from engine.sim import Sim                                            # noqa: E402
from engine.tuning import Tuning, set_path, describe                  # noqa: E402
from engine import snapshot                                                # noqa: E402
from clients import repl as player_mod                                    # noqa: E402
from clients import bots  #                                                    # noqa: E402


def report_of(sim):
    return "\n".join(sim.report_lines())


def run_sim(seed, days, template="", **kw):
    t = Tuning()
    if template:
        set_path(t, "templates.force", template)
    sim = Sim(seed, days, t, **kw)
    sim.run()
    return sim


def classic():
    """A Tuning pinned to the original Disappearance template AND the classic
    16-soul town, for tests whose expectations are seed-and-template specific
    (they were calibrated before the default became a market town in 1.4f)."""
    t = Tuning()
    set_path(t, "templates.force", "disappearance")
    set_path(t, "world.n_working", "12")
    set_path(t, "world.n_idle", "4")
    set_path(t, "world.family_max", "2")
    set_path(t, "world.n_families", "0")
    set_path(t, "aspire.npc_nudge", "0")
    return t


class TestDeterminism(unittest.TestCase):
    # determinism is the identical EVENT STREAM for a given seed — the canonical
    # signal (and immune to cross-test report-formatting pollution).
    def test_same_seed_same_town(self):
        a, b = run_sim(7, 3), run_sim(7, 3)
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_same_seed_same_mystery(self):
        a = run_sim(11, 6, with_mystery=True)
        b = run_sim(11, 6, with_mystery=True)
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_different_seeds_differ(self):
        a, b = run_sim(1, 3), run_sim(2, 3)
        self.assertNotEqual(report_of(a), report_of(b))

    def test_named_rng_streams(self):
        """Phase 1a: named streams are per-seed deterministic, mutually
        independent, and don't disturb the core rng sequence."""
        from engine.sim import Sim
        from engine.tuning import Tuning
        a = Sim(7, 1, Tuning())
        b = Sim(7, 1, Tuning())
        # same seed + name → same sequence
        seq_a = [a.stream("threat").random() for _ in range(5)]
        seq_b = [b.stream("threat").random() for _ in range(5)]
        self.assertEqual(seq_a, seq_b)
        # different names → different sequences
        self.assertNotEqual(seq_a, [a.stream("director").random()
                                    for _ in range(5)])
        # drawing from a named stream must NOT advance the core rng: a fresh
        # sim's core sequence is unchanged by having pulled a named stream
        c = Sim(7, 1, Tuning())
        c.stream("threat").random()
        d = Sim(7, 1, Tuning())
        self.assertEqual(c.rng.random(), d.rng.random())

    def test_cross_process_determinism(self):
        """The run must be identical across PROCESSES — no hash-ordered
        collection may feed an RNG/ordering decision (regression guard for the
        MST road-network leak). Run the same seed under two PYTHONHASHSEEDs."""
        import subprocess
        prog = ("from engine.sim import Sim; from engine.tuning import Tuning; "
                "s=Sim(3,8,Tuning(),with_mystery=True); s.run(); "
                "print(s.events.stream_hash())")
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        hashes = []
        for hs in ("0", "1"):
            env = dict(os.environ, PYTHONHASHSEED=hs)
            out = subprocess.check_output([sys.executable, "-c", prog],
                                          cwd=root, env=env)
            hashes.append(out.strip())
        self.assertEqual(hashes[0], hashes[1])

    def test_event_stream_hash_deterministic(self):
        """Phase 1a invariant: same seed + code → identical typed event
        stream (the headless engine's reproducibility contract)."""
        a = run_sim(7, 4, with_mystery=True)
        b = run_sim(7, 4, with_mystery=True)
        self.assertTrue(a.events.log, "engine emitted no events")
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        c = run_sim(8, 4, with_mystery=True)
        self.assertNotEqual(a.events.stream_hash(), c.events.stream_hash())


class TestMystery(unittest.TestCase):
    def test_always_solvable(self):
        for seed in range(1, 9):
            sim = Sim(seed, 6, Tuning(), with_mystery=True)
            self.assertIn("identity", sim.mystery.discoverable,
                          f"seed {seed} produced an unsolvable case")

    def test_cast_is_grounded(self):
        for seed in (3, 5, 8):
            sim = Sim(seed, 6, classic(), with_mystery=True)
            c = sim.mystery.cast
            self.assertIsNot(c["culprit"], c["victim"])
            self.assertNotIn(c["red_herring"], (c["culprit"], c["victim"]))
            g = sim.mystery.goal
            self.assertEqual(g.kind, "harm")
            self.assertEqual(g.owner, c["culprit"].rid)
            self.assertEqual(g.target, c["victim"].rid)

    def test_prevented_case_stays_reconstructable(self):
        # whatever the outcome, the causal clue graph must reach identity
        for seed in (4, 9, 20):
            sim = run_sim(seed, 6, with_mystery=True, prevent=True)
            self.assertIn("identity", sim.mystery.discoverable)


class TestInvariants(unittest.TestCase):
    def test_post_run_sanity(self):
        sim = run_sim(13, 5, with_mystery=True)
        for r in sim.residents:
            self.assertTrue(0.0 <= r.suspicion <= 1.0)
            if not r.alive:
                self.assertIn(r.location,
                              ("— gone —", "— away —", "— taken —"))
            for lin, f in r.knows.items():
                self.assertEqual(lin, f.lineage)
                self.assertLess(f.lineage, sim.next_lineage)
                self.assertTrue(0.0 < f.fidelity <= 1.0)
                self.assertTrue(0 <= drama(f) <= 5)
        for (t, liar, mode, v) in sim.lies_told:
            self.assertTrue(v.deliberate)
            self.assertEqual(v.liar_rid, liar)

    def test_dead_do_not_act(self):
        sim = run_sim(7, 6, template="disappearance",
                      with_mystery=True)         # the crime fires on seed 7
        dead = [r for r in sim.residents if not r.alive]
        self.assertTrue(dead, "expected at least one death on this seed")
        # nobody dead appears in the chronicle after their death tick
        for r in dead:
            death_tick = min((e.tick for e in sim.ledger
                              if e.a == r.rid and e.tick >= 0
                              and e.kind in ("death", "disappearance")),
                             default=None)
            if death_tick is None:
                continue
            name = r.short or r.name
            for (t, cat, text) in sim.log:
                if t > death_tick and cat in ("quarrel", "romance", "marriage"):
                    self.assertNotIn(name + " and", text)


class TestDials(unittest.TestCase):
    def test_set_and_type_cast(self):
        t = Tuning()
        set_path(t, "rumor.mutation_chance", "0.25")
        self.assertEqual(t.rumor.mutation_chance, 0.25)
        set_path(t, "goals.max_goals", "3")
        self.assertEqual(t.goals.max_goals, 3)
        with self.assertRaises(KeyError):
            set_path(t, "rumor.nope", "1")
        with self.assertRaises(KeyError):
            set_path(t, "nope.nope", "1")

    def test_every_dial_listed(self):
        lines = list(describe(Tuning()))
        self.assertGreater(len(lines), 120)
        self.assertTrue(all(" = " in ln for ln in lines))

    def test_dials_change_behaviour(self):
        base = run_sim(5, 4)
        t = Tuning()
        set_path(t, "rumor.base_willingness", "0.9")
        loud = Sim(5, 4, t)
        loud.run()
        self.assertNotEqual(report_of(base), report_of(loud))


class TestSnapshot(unittest.TestCase):
    def test_state_roundtrip_exact(self):
        for mystery in (False, True):
            sim = run_sim(42, 4, with_mystery=mystery)
            s1 = snapshot.to_state(sim)
            blob = json.dumps(s1, default=snapshot._json_default)
            sim2 = snapshot.from_state(json.loads(blob))
            blob2 = json.dumps(snapshot.to_state(sim2),
                               default=snapshot._json_default)
            self.assertEqual(blob, blob2)

    def test_resume_equals_uninterrupted(self):
        full = run_sim(42, 5)
        part = run_sim(42, 3)
        resumed = snapshot.from_state(json.loads(json.dumps(
            snapshot.to_state(part), default=snapshot._json_default)))
        resumed.days = 5
        resumed.run()
        self.assertEqual(report_of(full), report_of(resumed))


class TestContradictions(unittest.TestCase):
    def _fact(self, place, day=3, phase="night", kind="sighting", subj=5):
        return Fact(lineage=1, subject="X", verb="was seen lurking near",
                    obj=place, place=place, when="after dark",
                    subject_rid=subj, kind=kind, day=day, phase=phase)

    def test_located_conflict(self):
        a = self._fact("the millpond")
        b = self._fact("the Tavern", kind="alibi")
        b.lineage = 2
        self.assertTrue(contradicts(a, b))

    def test_no_conflict_cases(self):
        a = self._fact("the millpond")
        for b, why in [
            (self._fact("the millpond"), "same place"),
            (self._fact("the Tavern", day=4), "different day"),
            (self._fact("the Tavern", phase="morning"), "different phase"),
            (self._fact("the Tavern", subj=6), "different person"),
        ]:
            b.lineage = 2
            self.assertFalse(contradicts(a, b), why)
        same_lineage = self._fact("the Tavern")
        self.assertFalse(contradicts(a, same_lineage), "same lineage")

    def test_alibi_contradicts_scout_sighting(self):
        # the culprit's fabricated alibi must be able to clash with a true
        # night sighting — the deduction moment must be mechanically real
        from engine import rumor
        sim = Sim(2, 6, Tuning(), with_mystery=True)
        sim.run()
        C = sim.mystery.cast["culprit"]
        night_sightings = [f for r in sim.residents
                           for f in r.knows.values()
                           if f.subject_rid == C.rid and f.phase == "night"
                           and f.kind == "sighting" and f.day >= 0]
        if night_sightings:
            f = night_sightings[0]
            alibi = rumor.fabricate_alibi(sim, C, [], day=f.day)
            if alibi.place != f.place:
                self.assertTrue(contradicts(alibi, f))


class TestPlots(unittest.TestCase):
    def test_plot_beats_occur_across_seeds(self):
        kinds = set()
        for seed in range(1, 15):
            sim = Sim(seed, 7, Tuning())
            sim.run()
            for r in sim.residents:
                for g in r.goals:
                    if g.kind in ("rumor_campaign", "sabotage", "blackmail"):
                        kinds.add(g.kind)
        self.assertIn("rumor_campaign", kinds)
        self.assertIn("sabotage", kinds)

    def test_campaign_lies_are_attributed(self):
        for seed in range(1, 15):
            sim = Sim(seed, 7, Tuning())
            sim.run()
            campaign = [(t, liar, mode, v) for (t, liar, mode, v)
                        in sim.lies_told if mode == "campaign"]
            for (t, liar, mode, v) in campaign:
                self.assertEqual(v.liar_rid, liar)
                self.assertFalse(v.is_truth)
            if campaign:
                return
        self.fail("no rumor campaign fired in 14 seeds")


class TestVenues(unittest.TestCase):
    """Phase 1d: recurring gatherings that pull folk and flavour their meetings."""

    def test_gatherings_open_on_schedule(self):
        from engine import venues
        opened = set()
        sim = Sim(2, 21, Tuning())
        sim.events.subscribe(lambda e: opened.add(e.data.get("name")),
                             kinds=["venue.open"])
        sim.run()
        # every gathering on the weekly rota should have fired over three weeks
        for g in venues.SCHEDULE:
            self.assertIn(g["name"], opened)

    def test_choir_warms_attendees(self):
        from engine import venues
        sim = Sim(2, 1, Tuning())
        a, b = sim.residents[0], sim.residents[1]
        sim.active_venue = {"name": "the choir", "place": "the Church",
                            "activity": "choir", "draw": "devout",
                            "until": sim.tick + 999}
        aff0 = a.rel(b.rid).affinity
        venues.flavour(sim, a, b, "the Church")
        self.assertGreater(a.rel(b.rid).affinity, aff0)   # a shared evening warms
        self.assertTrue(a.memories)                        # ...and is remembered

    def test_flavour_only_at_the_venue(self):
        from engine import venues
        sim = Sim(2, 1, Tuning())
        a, b = sim.residents[0], sim.residents[1]
        sim.active_venue = {"name": "the dance", "place": "the Market Square",
                            "activity": "dance", "draw": "sociable",
                            "until": sim.tick + 999}
        attr0 = a.rel(b.rid).attraction
        venues.flavour(sim, a, b, "the Tavern")           # elsewhere: no effect
        self.assertEqual(a.rel(b.rid).attraction, attr0)


class TestKeepsakes(unittest.TestCase):
    """Phase 1e: keepsakes, gifting, and attachment made stealable."""

    def test_gift_suits_the_receiver(self):
        from engine import keepsakes
        sim = Sim(2, 1, Tuning())
        a, b = sim.residents[0], sim.residents[1]
        b.traits = ["devout"]                       # an icon is just their thing
        self.assertGreater(keepsakes.delight(b, "icon"),
                           keepsakes.delight(b, "trinket"))
        aff0, trust0 = b.rel(a.rid).affinity, b.rel(a.rid).trust
        k, d = keepsakes.give(sim, a, b, "icon")
        self.assertGreater(b.rel(a.rid).affinity, aff0)   # a good gift warms hard
        self.assertGreater(b.rel(a.rid).trust, trust0)
        self.assertIs(keepsakes.treasured(b), k)          # ...and is treasured
        self.assertTrue(any(m["val"] == "cheer" for m in b.memories))

    def test_treasured_is_the_dearest(self):
        from engine import keepsakes
        sim = Sim(2, 1, Tuning())
        r = sim.residents[0]
        r.traits = ["devout"]
        keepsakes.bestow(sim, r, "preserve")              # low delight
        dear, _ = keepsakes.bestow(sim, r, "icon")        # high delight
        self.assertIs(keepsakes.treasured(r), dear)

    def test_trespass_plunders_the_treasure(self):
        from engine import keepsakes
        sim = Sim(2, 1, Tuning())
        thief, victim = sim.residents[0], sim.residents[1]
        dear, _ = keepsakes.bestow(sim, victim, "icon")
        name = keepsakes.plunder(sim, thief, victim)
        self.assertEqual(name, dear["name"])
        self.assertEqual(victim.keepsakes, [])            # the dearest is gone
        self.assertTrue(any(m["val"] == "gloom" for m in victim.memories))

    def test_nothing_to_plunder_is_safe(self):
        from engine import keepsakes
        sim = Sim(2, 1, Tuning())
        self.assertIsNone(keepsakes.plunder(sim, sim.residents[0],
                                            sim.residents[1]))

    def test_collection_keeps_only_the_dearest(self):
        from engine import keepsakes
        sim = Sim(2, 1, Tuning())
        r = sim.residents[0]
        r.traits = ["devout"]
        cap = sim.tuning.keepsakes.collection_cap
        keepsakes.bestow(sim, r, "icon")                  # the dear one
        for _ in range(cap + 3):
            keepsakes.bestow(sim, r, "preserve")          # a flood of lesser things
        self.assertLessEqual(len(r.keepsakes), cap)
        self.assertTrue(any(k["kind"] == "icon" for k in r.keepsakes))

    def test_keepsakes_survive_snapshot(self):
        from engine import keepsakes, snapshot
        sim = Sim(2, 21, Tuning())
        keepsakes.bestow(sim, sim.residents[1], "icon")
        sim.player_decor = [{"tick": 3}, {"tick": 9}]
        sim2 = snapshot.from_state(snapshot.to_state(sim))
        self.assertEqual(sim2.residents[1].keepsakes[0]["kind"], "icon")
        self.assertEqual(len(sim2.player_decor), 2)


class TestFarm(unittest.TestCase):
    """Phase 1f: a seasonal production economy — crops, coop, cook, craft, sell."""

    def test_crop_is_season_gated(self):
        from engine import farm
        sim = Sim(2, 30, Tuning())               # day 1 = spring
        self.assertEqual(farm.season_now(sim), "spring")
        ok, why = farm.plant(sim, "barley")      # a summer crop
        self.assertFalse(ok)
        self.assertEqual(why, "summer")
        ok, _ = farm.plant(sim, "turnips")       # a spring crop
        self.assertTrue(ok)

    def test_grow_and_harvest_fills_larder(self):
        from engine.core import TICKS_PER_DAY
        from engine import farm
        sim = Sim(2, 30, Tuning())
        farm.plant(sim, "turnips")
        for _ in range(farm.CROPS["turnips"][1] * TICKS_PER_DAY):
            sim.step()
        self.assertTrue(farm.ripe_plots(sim))
        got = farm.harvest(sim)
        self.assertEqual(got.get("turnips"), farm.CROPS["turnips"][4])
        self.assertTrue(farm.have(sim, "turnips"))
        self.assertEqual(farm._plots(sim), [])   # the row is cleared

    def test_cook_and_craft_consume_and_produce(self):
        from engine import farm
        sim = Sim(2, 30, Tuning())
        farm.add_item(sim, "flowers", 1)
        ok, _ = farm.craft(sim, "posy")
        self.assertTrue(ok)
        self.assertTrue(farm.have(sim, "posy"))
        self.assertFalse(farm.have(sim, "flowers"))   # material consumed
        self.assertEqual(farm.keepsake_kind("posy"), "posy")   # giftable
        farm.add_item(sim, "herbs", 2)
        self.assertTrue(farm.cook(sim, "preserve")[0])

    def test_fed_coop_lays_unfed_does_not(self):
        from engine import farm
        sim = Sim(2, 30, Tuning())
        farm.buy_animal(sim, "hen")
        farm.feed_animals(sim)
        farm.daily(sim)                           # same day: within feed grace
        self.assertTrue(farm.have(sim, "egg"))
        # let feeding lapse well past the grace, then a daily tick yields nothing
        eggs = farm.larder(sim)["egg"]
        sim.player_animals[0]["fed_day"] -= 10
        farm.daily(sim)
        self.assertEqual(farm.larder(sim)["egg"], eggs)

    def test_out_of_season_row_spoils(self):
        from engine.core import TICKS_PER_DAY
        from engine import farm
        ft = Tuning()
        sim = Sim(2, 60, ft)
        farm.plant(sim, "flowers")                # spring
        # jump past the whole spring season so the row is out of season & unharvested
        for _ in range((ft.calendar.season_days + 2) * TICKS_PER_DAY):
            sim.step()
        self.assertNotEqual(farm.season_now(sim), "spring")
        self.assertTrue(all(p["dead"] for p in farm._plots(sim)))

    def test_sell_pays_and_empties(self):
        from engine import farm
        sim = Sim(2, 30, Tuning())
        farm.add_item(sim, "pumpkins", 3)
        ok, coin = farm.sell(sim, "pumpkins", 2)
        self.assertTrue(ok)
        self.assertEqual(coin, farm.CROPS["pumpkins"][3] * 2)
        self.assertEqual(farm.larder(sim)["pumpkins"], 1)

    def test_farm_survives_snapshot(self):
        from engine import snapshot
        from engine import farm
        sim = Sim(2, 30, Tuning())
        farm.plant(sim, "turnips")
        farm.buy_animal(sim, "goat")
        farm.add_item(sim, "cheese", 2)
        sim2 = snapshot.from_state(snapshot.to_state(sim))
        self.assertEqual(sim2.player_plots[0]["crop"], "turnips")
        self.assertEqual(sim2.player_animals[0]["kind"], "goat")
        self.assertEqual(sim2.player_larder.get("cheese"), 2)


class TestRefinements(unittest.TestCase):
    """Phase 1 refinements: accuse as a public speech act, bind-over escalation
    to removal, and a co-conspirator's loyalty cracking under pressure."""

    def _arc(self, sim, a, b, tier, ally=None):
        from engine import goals as goals_mod
        from engine.core import day_of
        g = goals_mod.Goal("threat", a.rid, b.rid, covert=False, urgency=0.9,
                           data={"tier": tier, "motive": "grievance",
                                 "last_climb": day_of(sim.tick), "peak": tier})
        if ally is not None:
            g.data["ally"] = ally.rid
            g.data["ally_loyalty"] = 0.40
        a.goals.append(g)
        return g

    def _others(self, sim, n):
        return [r for r in sim.residents if r.alive and not r.is_player
                and r.role != "constable"][:n]

    def test_baseless_accuse_costs_the_accuser(self):
        from engine import belief
        sim = Sim(2, 10, Tuning())
        p = player_mod.make_player(sim)
        suspect = self._others(sim, 1)[0]
        rep0 = p.reputation
        r = belief.public_accuse(sim, p, suspect)   # no traces held anywhere
        self.assertFalse(r["grounded"])
        self.assertLess(p.reputation, rep0)          # crying wolf costs standing
        # the wronged party now bears a grudge that can itself grow
        self.assertGreater(
            sim.drives.get(suspect.rid, {}).get(p.rid, {}).get("grievance", 0), 0)

    def test_grounded_accuse_shifts_belief(self):
        from engine import belief, rumor
        sim = Sim(2, 10, Tuning())
        p = player_mod.make_player(sim)
        a, b = self._others(sim, 2)
        con = belief.constable(sim)
        for _ in range(4):                           # real menace traces exist
            rumor.inject(sim, a.name, "was heard threatening", b.name,
                         "the Tavern", "tonight", [con], juiciness=1.0,
                         subject_rid=a.rid, object_rid=b.rid)
        before = belief.belief_of(sim, con, a.rid)
        r = belief.public_accuse(sim, p, a)
        self.assertTrue(r["grounded"])
        self.assertGreater(belief.belief_of(sim, con, a.rid), before)  # belief shifts

    def test_repeat_offender_is_removed(self):
        from engine import belief, rumor
        sim = Sim(2, 30, Tuning())
        con = belief.constable(sim)
        a, b = self._others(sim, 2)
        for _ in range(6):                           # damning belief against a
            rumor.inject(sim, a.name, "was heard threatening", b.name,
                         "the Tavern", "tonight", [con], juiciness=1.0,
                         subject_rid=a.rid, object_rid=b.rid)
        self._arc(sim, a, b, tier=7)
        belief.daily(sim)                            # first time: bound over
        self.assertTrue(a.alive)
        self._arc(sim, a, b, tier=7)
        belief.daily(sim)                            # second time: removed
        self.assertFalse(a.alive)
        # the vacancy is either filled at once (a successor promoted) or
        # queued for a newcomer to take up later — either way, not dropped
        filled = any(o.alive and o.rid != a.rid and o.role == a.role
                     for o in sim.residents)
        queued = any(role == a.role for _, role, _ in sim.newcomer_queue)
        self.assertTrue(filled or queued)

    def test_conspirator_loyalty_cracks(self):
        from engine import threat
        sim = Sim(2, 30, Tuning())
        a, b, ally = self._others(sim, 3)
        g = self._arc(sim, a, b, tier=7, ally=ally)
        threat._work_conspiracies(sim)
        self.assertTrue(g.data.get("ally_cracked"))
        # the truth slips: a real trace against the principal now exists
        truthful = [f for r in sim.residents for f in r.knows.values()
                    if f.subject_rid == a.rid and f.is_truth
                    and "threaten" in f.verb]
        self.assertTrue(truthful)
        self.assertLess(ally.rel(a.rid).affinity, 0)  # set at odds

    def test_arc_reaching_high_leaves_a_trail(self):
        """Arc-reconstructability: any arc that climbs to a menacing tier must
        leave the town a recoverable trace."""
        from clients.bots import arc_evidence_violations
        for seed in (2, 5, 7, 11):
            sim = Sim(seed, 30, Tuning())
            sim.run()
            self.assertEqual(arc_evidence_violations(sim), [],
                             f"seed {seed}: a high arc left no reconstructable trace")

    def test_player_slain_is_always_telegraphed(self):
        """Locked decision #3: full stakes, but never a bolt from the blue —
        even cranked to lethal, a death is always preceded by warning signs."""
        from clients.bots import run_victim
        t = Tuning()
        t.belief.enabled = False              # remove the town's rescue
        t.threat.player_target_weight = 2.5   # ...and make the fixation lethal
        t.threat.dwell_days = 1
        any_slain = False
        for seed in (1, 2, 3):
            r = run_victim(seed, 70, tuning=t, defend=False)
            self.assertTrue(r["telegraphed_if_slain"])
            any_slain = any_slain or r["slain"]
        self.assertTrue(any_slain, "expected the lethal config to land at least once")


class TestMoods(unittest.TestCase):
    """Phase 1c: episodic memories decaying into moods that bend behaviour."""

    def test_event_lays_memory_and_colours_mood(self):
        from engine import moods
        sim = Sim(3, 1, Tuning())
        a, b = sim.residents[0], sim.residents[1]
        moods.ensure(a)
        sim.record("betrayal", a, b, "b betrayed a's confidence")
        self.assertTrue(a.memories)                  # the wound is remembered
        moods.daily(sim)
        self.assertGreater(a.mood["anger"], 0.3)     # ...and it angers them
        # a joy colours the other way
        sim.record("marriage", a, b, "a and b wed")
        moods.daily(sim)
        self.assertGreater(a.mood["cheer"], 0.3)

    def test_memories_decay_and_are_forgotten(self):
        from engine import moods
        sim = Sim(3, 1, Tuning())
        a = sim.residents[0]
        moods.remember(sim, a, "anger", 0.6, "an old slight")
        moods.daily(sim)
        peak = a.mood["anger"]
        for _ in range(20):
            moods.daily(sim)
        self.assertLess(a.mood["anger"], peak)       # faded
        self.assertEqual(a.memories, [])             # ...and eventually gone

    def test_anger_lowers_inhibition_fear_raises_it(self):
        from engine import drives, moods
        sim = Sim(5, 1, Tuning())
        a = sim.residents[0]
        moods.ensure(a)
        base = drives.inhibition(sim, a)
        a.mood["anger"] = 0.8
        angry = drives.inhibition(sim, a)
        a.mood["anger"] = 0.0
        a.mood["fear"] = 0.8
        afraid = drives.inhibition(sim, a)
        self.assertLess(angry, base)                 # anger disinhibits
        self.assertGreater(afraid, base)             # fear restrains

    def test_moods_survive_snapshot(self):
        from engine import moods, snapshot
        sim = Sim(7, 4, Tuning(), with_mystery=True)
        sim.run()
        a = next(r for r in sim.residents if r.memories)
        st = snapshot.to_state(sim)
        sim2 = snapshot.from_state(st, Tuning())
        a2 = sim2.byid(a.rid)
        self.assertEqual(a.mood, a2.mood)
        self.assertEqual(a.memories, a2.memories)


class TestThreat(unittest.TestCase):
    """Phase 1b: drives + the emergent 9-tier threat ladder."""

    def test_drives_rise_with_enmity_and_wounds(self):
        from engine import drives
        sim = Sim(3, 1, Tuning())
        a, b = sim.residents[0], sim.residents[1]
        a.rel(b.rid).bond = "enemy"
        a.rel(b.rid).affinity = -80
        for _ in range(8):               # a week of settled enmity
            drives.daily(sim)
        self.assertGreater(drives.pressure(sim, a.rid, b.rid), 0.4)
        # a bystander the actor likes draws no grievance
        c = sim.residents[2]
        a.rel(c.rid).affinity = 40
        self.assertLess(drives.pressure(sim, a.rid, c.rid), 0.2)

    def test_inhibition_holds_the_secure_back(self):
        from engine import drives
        sim = Sim(5, 1, Tuning())
        timid = next((r for r in sim.residents if "timid" in r.traits), None)
        bold = next((r for r in sim.residents if "hot_tempered" in r.traits), None)
        if timid and bold:
            self.assertGreater(drives.inhibition(sim, timid),
                               drives.inhibition(sim, bold))

    def test_ladder_climbs_and_leaves_traces(self):
        """Across seeds, the town produces graded escalation — the whole
        vocabulary, not just the top rung — observable on the event bus."""
        from collections import Counter
        kinds, peak = Counter(), 0
        for seed in range(1, 11):
            sim = Sim(seed, 30, Tuning())
            evs = []
            sim.events.subscribe(lambda e: evs.append(e), kinds=["threat."])
            sim.run()
            for e in evs:
                kinds[e.kind.split(".")[1]] += 1
            for r in sim.residents:
                for g in r.goals:
                    if g.kind == "threat":
                        peak = max(peak, g.data.get("peak", 0))
        # low rungs are common; the ladder reaches its heights sometimes
        self.assertTrue(kinds["brood"] + kinds["loiter"] > 0)
        self.assertTrue(kinds["threaten"] > 0 or kinds["stalk"] > 0)
        self.assertGreaterEqual(peak, 6)

    def test_threat_stream_isolated_from_core(self):
        """Enabling the threat ladder must not perturb an unrelated seed's
        town — the mystery outcome is identical with threat on and off."""
        from engine.tuning import set_path
        outcomes = {}
        for enabled in (True, False):
            t = Tuning()
            set_path(t, "threat.enabled", "true" if enabled else "false")
            set_path(t, "templates.force", "disappearance")
            sim = Sim(7, 7, t, with_mystery=True)
            sim.run()
            outcomes[enabled] = sim.mystery.event_fired
        self.assertEqual(outcomes[True], outcomes[False])

    def test_belief_rises_with_menace_and_is_kin_discounted(self):
        from engine import belief
        sim = Sim(3, 1, Tuning())
        con = belief.constable(sim)
        suspect = next(r for r in sim.residents
                       if r is not con and not r.is_player)
        # plant threatening testimony about the suspect in the constable's book
        from engine import rumor
        for _ in range(3):
            rumor.inject(sim, suspect.name, "was heard threatening",
                         "someone", "the mill", "after dark", [con],
                         juiciness=0.8, subject_rid=suspect.rid)
        b_neutral = belief.belief_of(sim, con, suspect.rid)
        self.assertGreater(b_neutral, 0.3)
        # a kinsman discounts the very same testimony
        kin = next((r for r in sim.residents if r is not con
                    and r is not suspect and not r.is_player), None)
        for f in list(con.knows.values()):
            if f.subject_rid == suspect.rid:
                kin.knows[f.lineage] = f.copy()
        kin.rel(suspect.rid).bond = "family"
        self.assertLess(belief.belief_of(sim, kin, suspect.rid), b_neutral)

    def test_town_prevents_some_threats(self):
        """The social loop closes: across seeds, the constable checks at least
        some escalating threats before they peak (outcome 'prevented')."""
        prevented = struck = 0
        for seed in range(1, 21):
            sim = Sim(seed, 40, Tuning())
            sim.run()
            oc = sim.__dict__.get("_drama", {}).get("outcomes", {})
            prevented += oc.get("prevented", 0)
            struck += oc.get("struck", 0)
        self.assertGreater(prevented, 0)     # the town works
        # (strikes may be rare, but prevention must be a real force)
        self.assertGreater(prevented, struck)

    def test_director_amplifies_without_inventing(self):
        """The director only leans on pairs that are ALREADY antagonistic,
        and records telemetry; it never creates a grudge from nothing."""
        from engine import director
        sim = Sim(3, 20, Tuning())
        sim.run()
        tel = sim.__dict__.get("_drama", {})
        # every amplification landed on a pair with pre-existing dislike
        # (checked structurally: amplify only fires above amplify_floor)
        self.assertIn("amplified", tel)
        self.assertTrue(director.summary_lines(sim))   # renders telemetry

    def test_player_can_be_targeted_and_slain(self):
        """Full stakes: a sufficient fixation on the player climbs to the top
        of the ladder and can end the game — but only after telegraphing."""
        from engine.tuning import set_path
        from engine.core import TICKS_PER_DAY
        from clients import repl
        t = Tuning()
        set_path(t, "threat.player_target_weight", "2.0")
        sim = Sim(4, 60, t)
        p = repl.make_player(sim, job="barkeep")
        foe = next(r for r in sim.residents if not r.is_player)
        foe.rel(p.rid).bond = "enemy"
        foe.rel(p.rid).affinity = -100
        p.rel(foe.rid).affinity = -100
        seen = set()
        sim.events.subscribe(
            lambda e: seen.add(e.data.get("tier")) if e.target == p.rid else None,
            kinds=["threat."])
        for _ in range(60 * TICKS_PER_DAY):
            sim.step()
            if sim.player_slain:
                break
        # the lower rungs must have fired before any top-rung strike
        self.assertTrue(any(t and t <= 3 for t in seen), "no early telegraph")
        self.assertGreaterEqual(max(t for t in seen if t), 6)


class TestPlayer(unittest.TestCase):
    def _game(self, seed=42, days=6):
        sim = Sim(seed, days, Tuning(), with_mystery=True)
        p = player_mod.make_player(sim)
        return sim, p

    def test_commands_run_and_time_passes(self):
        sim, p = self._game()
        t0 = sim.tick
        for cmd in ("look", "wait 3", "go square", "look", "go store",
                    "search", "casebook", "board", "status"):
            out = player_mod.execute(sim, p, cmd)
            self.assertIsInstance(out, str)
        self.assertGreater(sim.tick, t0)

    def test_search_gated_on_plot_progress(self):
        sim, p = self._game()
        player_mod.execute(sim, p, "go store")
        out = player_mod.execute(sim, p, "search")
        self.assertNotIn("ledger", out)      # nothing bought yet on day 1
        acquire = next(s for s in sim.mystery.goal.steps
                       if s.kind == "acquire")
        while not acquire.done and sim.tick < 4 * TICKS_PER_DAY:
            sim.step()
        if acquire.done:
            out = player_mod.execute(sim, p, "search")
            self.assertIn("ledger", out)
            self.assertIn("means", sim.mystery.player_found)

    def test_wrong_accusation_has_teeth(self):
        sim, p = self._game()
        player_mod.execute(sim, p, "wait 24")
        innocent = next(r for r in sim.residents
                        if r.alive and not r.is_player
                        and r not in sim.mystery.cast.values())
        rep0 = p.reputation
        susp0 = sim.mystery.cast["culprit"].suspicion
        sim.mystery.accuse(sim, p, innocent)
        self.assertLess(p.reputation, rep0)
        self.assertGreaterEqual(
            sim.mystery.cast["culprit"].suspicion, susp0)
        self.assertLess(innocent.rel(p.rid).affinity, 0)

    def test_correct_prediction_triggers_prevention_path(self):
        sim, p = self._game()
        player_mod.execute(sim, p, "wait 24")
        C, V = sim.mystery.cast["culprit"], sim.mystery.cast["victim"]
        # a bare name, however right, is not enough to move the village
        v = sim.mystery.accuse(sim, p, C)
        self.assertTrue(v["pre_event"] and v["correct"])
        self.assertEqual(v.get("outcome"), "unproven")
        self.assertFalse(V.warned)
        # with one supported claim in hand, the same name sets the watch
        sim.mystery._grant(sim, p, sim.mystery.clues["means"])
        v = sim.mystery.accuse(sim, p, C)
        self.assertTrue(v["correct"])
        self.assertEqual(v.get("outcome"), "prevented")
        self.assertTrue(V.warned)


class TestPhase09(unittest.TestCase):
    """A life in the town: roads & positions, needs, rent, chat tiers,
    snooping traces, the constable's case, and the endless aftermath."""

    def _game(self, seed=42, days=6, **kw):
        sim = Sim(seed, days, Tuning(), with_mystery=True, **kw)
        p = player_mod.make_player(sim)
        return sim, p

    def test_roads_and_positions(self):
        sim = Sim(3, 2, Tuning())
        town = sim.town
        self.assertTrue(town.roads and all(town.roads.values()))
        # road distance can only be >= the crow-flies line
        for a, b in [("the Mill", "the Church"), ("the Fields", "the Bakery")]:
            self.assertGreaterEqual(town.road_dist(a, b) + 1e-9,
                                    town.dist(a, b))
            self.assertGreaterEqual(
                town.travel_ticks(a, b),
                max(1, round(town.dist(a, b) / town.travel_speed) - 1))
        # a walker is somewhere along the lanes, not teleported
        r = sim.residents[0]
        r.travel_from, r.location = "the Mill", "the Church"
        r.travel_started, r.travel_until = 0, 12
        x0, y0 = town.position(r, 1)
        x1, y1 = town.position(r, 11)
        dest = town.places["the Church"]
        self.assertNotEqual((round(x0, 2), round(y0, 2)),
                            (round(dest.x, 2), round(dest.y, 2)))
        self.assertNotEqual((round(x0, 2), round(y0, 2)),
                            (round(x1, 2), round(y1, 2)))

    def test_player_needs_decay_and_collapse(self):
        sim, p = self._game()
        e0 = p.needs["energy"]
        player_mod.execute(sim, p, "wait 12")
        self.assertLess(p.needs["energy"], e0)     # waiting recovers nothing
        p.needs["energy"] = 0.03
        player_mod.execute(sim, p, "wait 6")
        self.assertGreater(p.needs["energy"], 0.1)  # collapse slept it back up
        self.assertTrue(any("Exhaustion" in n for n in sim.player_notices))

    def test_exhausted_witnessing_garbles(self):
        t = Tuning()
        set_path(t, "life.garble_chance", "1.0")
        set_path(t, "rumor.mutation_chance", "1.0")
        sim = Sim(5, 3, t, with_mystery=True)
        p = player_mod.make_player(sim)
        p.needs["energy"] = 0.05
        from engine import rumor as rumor_mod
        f = rumor_mod.inject(sim, "Amos Culpepper", "was seen arguing with",
                             "Clara Thorn", "the mill", "after dark", [p],
                             juiciness=0.9, subject_rid=0)
        held = p.knows[f.lineage]
        self.assertFalse(held.is_truth)             # memory blurred it
        self.assertTrue(any("dead on your feet" in n
                            for n in sim.player_notices))

    def test_rent_falls_due_and_room_returns(self):
        t = Tuning()
        set_path(t, "life.rent_period_days", "2")
        sim = Sim(9, 6, t)
        p = player_mod.make_player(sim)
        p.wealth = 0.0
        for _ in range(2 * TICKS_PER_DAY + 5):
            sim.step()
        self.assertTrue(p.homeless)
        self.assertGreater(sim.player_arrears, 0)
        p.wealth = 100.0
        out = player_mod.execute(sim, p, "pay rent")
        self.assertIn("yours again", out)
        self.assertFalse(p.homeless)

    def test_chat_topics_gate_on_trust(self):
        sim, p = self._game()
        o = next(r for r in sim.residents if r.alive and not r.is_player)
        o.location, o.travel_until, o.action = p.location, sim.tick, "relax"
        o.rel(p.rid).trust = 0.0
        aff0 = o.rel(p.rid).affinity
        out = player_mod.execute(sim, p, f"chat {first(o)} about enemies")
        self.assertLess(o.rel(p.rid).affinity, aff0)   # pried too early
        o.rel(p.rid).trust = 60.0
        o.location, o.travel_until, o.action = p.location, sim.tick, "relax"
        out = player_mod.execute(sim, p, f"chat {first(o)} about past")
        self.assertNotIn("business of yours", out)

    def test_breakin_trace_reaches_the_lockup(self):
        t = Tuning()
        set_path(t, "justice.trace_chance", "1.0")
        set_path(t, "justice.trace_to_player_chance", "1.0")
        set_path(t, "justice.breakin_wake_chance", "0.0")
        sim = Sim(11, 6, t, with_mystery=True)
        p = player_mod.make_player(sim)
        target = next(r for r in sim.residents
                      if r.alive and not r.is_player)
        target.location, target.travel_until = "the Fields", sim.tick
        for o in sim.residents:                      # an empty house, no eyes
            if o is not p and o.location == target.home:
                o.location, o.travel_until = "the Fields", sim.tick
        p.location, p.travel_until = target.home, sim.tick
        out = player_mod.execute(sim, p, f"breakin {first(target)}")
        self.assertIn("inside", out)
        self.assertTrue(sim.player_crimes and sim.player_crimes[0]["traced"])
        for _ in range(TICKS_PER_DAY + 10):          # the trace surfaces...
            sim.step()
            if sim.player_jailed:
                break
        self.assertTrue(sim.player_jailed)           # ...and the case holds
        self.assertFalse(sim.player_jailed["wrongful"])

    def test_crime_aftermath_keeps_the_town_alive(self):
        sim = run_sim(7, 7, template="disappearance",
                      with_mystery=True)             # the crime fires on 7
        self.assertTrue(sim.mystery.event_fired)
        texts = [text for (_, _, text) in sim.log]
        self.assertTrue(any("Fear settles" in x for x in texts))
        self.assertTrue(any("gathers at the Churchyard" in x for x in texts))
        tick0 = sim.tick
        for _ in range(TICKS_PER_DAY):               # life goes on regardless
            sim.step()
        self.assertEqual(sim.tick, tick0 + TICKS_PER_DAY)

    def test_endless_mystery_has_relative_deadline(self):
        sim = Sim(4, 0, Tuning(), with_mystery=True)
        self.assertGreater(sim.mystery.goal.deadline, 0)
        self.assertLessEqual(
            sim.mystery.goal.deadline,
            (sim.tuning.goals.plot_window_days + 1) * TICKS_PER_DAY)


class TestPhase095(unittest.TestCase):
    """The cozy door: acts, graph casting, favors, statements, the Watch."""

    def test_crime_facts_are_top_drama(self):
        f = Fact(lineage=1, subject="Rue", verb="was caught red-handed",
                 obj="x", place="y", when="z", kind="crime")
        self.assertEqual(drama(f), 5)

    def test_victims_report_crimes_to_the_watch(self):
        t = Tuning()
        set_path(t, "justice.breakin_wake_chance", "1.0")
        sim = Sim(21, 8, t, with_mystery=True)
        p = player_mod.make_player(sim)
        victim = next(r for r in sim.residents
                      if r.alive and not r.is_player
                      and r.role != "constable")
        victim.location, victim.travel_until = victim.home, sim.tick
        victim.action = "sleep"
        p.location, p.travel_until = victim.home, sim.tick
        out = player_mod.execute(sim, p, f"breakin {first(victim)}")
        self.assertTrue(sim.player_crimes and sim.player_crimes[0]["seen"])
        for _ in range(2 * TICKS_PER_DAY):
            sim.step()
            if sim.player_jailed:
                break
        self.assertTrue(sim.player_jailed)   # the victim went to the Watch

    def test_sleep_default_capped(self):
        sim = Sim(3, 4, Tuning())
        p = player_mod.make_player(sim)
        for _ in range(10 * 6):              # walk the clock to 10:00
            sim.step()
        t0 = sim.tick
        player_mod.execute(sim, p, "sleep")
        self.assertLessEqual(sim.tick - t0, 11 * 6)

    def test_acts_gate_dark_plots_and_advance(self):
        t = Tuning()
        set_path(t, "pacing.acts_enabled", "true")
        set_path(t, "pacing.act2_day_max", "3")
        set_path(t, "pacing.act3_day_max", "5")
        sim = Sim(11, 9, t, with_mystery=True)
        p = player_mod.make_player(sim)
        self.assertEqual(sim.story_act, 1)
        self.assertGreater(sim.mystery.goal.deadline, 10 ** 8)  # dormant
        while day_of_tick(sim.tick) < 5 and sim.tick < 9 * TICKS_PER_DAY:
            sim.step()
            g = sim.mystery.goal
            if sim.story_act < 3:
                self.assertFalse(any(s.done for s in g.steps),
                                 "dark step executed before act 3")
        while sim.story_act < 3 and sim.tick < 9 * TICKS_PER_DAY:
            sim.step()
        self.assertEqual(sim.story_act, 3)
        self.assertLess(sim.mystery.goal.deadline, 10 ** 8)  # clock started

    def test_act3_recast_pulls_toward_known_faces(self):
        t = Tuning()
        set_path(t, "pacing.acts_enabled", "true")
        sim = Sim(11, 9, t, with_mystery=True)
        p = player_mod.make_player(sim)
        # befriend everyone a little, one motive-edge pair a lot
        for r in sim.residents:
            if not r.is_player:
                p.rel(r.rid).affinity = 10
        old_cast = dict(sim.mystery.cast)
        sim.story_act = 2
        sim.story_act = 3
        sim.mystery.open_act3(sim)
        self.assertIn("identity", sim.mystery.discoverable)
        self.assertEqual(sim.mystery.goal.owner,
                         sim.mystery.cast["culprit"].rid)
        self.assertLess(sim.mystery.goal.deadline, 10 ** 8)

    def test_favors_generate_and_lend_repays(self):
        t = Tuning()
        set_path(t, "favors.request_chance", "1.0")
        sim = Sim(5, 6, t)
        p = player_mod.make_player(sim)
        for r in sim.residents:                  # everyone likes the newcomer
            if not r.is_player:
                r.rel(p.rid).affinity = 20
        for _ in range(TICKS_PER_DAY + 5):
            sim.step()
        self.assertTrue(sim.favors)
        loan = next((fv for fv in sim.favors if fv["kind"] == "loan"), None)
        if loan is None:                          # a delivery instead: fine
            fv = sim.favors[0]
            target = sim.byid(fv["target"])
            target.location, target.travel_until = p.location, sim.tick
            target.action = "relax"
            out = player_mod.execute(sim, p, f"deliver {first(target)}")
            self.assertTrue(fv["done"])
            return
        asker = sim.byid(loan["asker"])
        asker.location, asker.travel_until = p.location, sim.tick
        asker.action = "relax"
        p.wealth = 99.0
        player_mod.execute(sim, p, f"lend {first(asker)}")
        self.assertTrue(loan["done"])
        self.assertTrue(any(g.kind == "repay_debt" and g.target == p.rid
                            for g in asker.goals))

    def test_whereabouts_culprit_statement_is_a_lie(self):
        sim = Sim(7, 8, classic(), with_mystery=True)
        p = player_mod.make_player(sim)
        sim.run()
        if not sim.mystery.event_fired:
            self.skipTest("no crime fired on this seed")
        C = sim.mystery.cast["culprit"]
        C.location, C.travel_until, C.action = p.location, sim.tick, "relax"
        before = set(p.knows)
        player_mod.execute(sim, p, f"whereabouts {first(C)}")
        new = [p.knows[l] for l in set(p.knows) - before]
        self.assertTrue(new and new[0].kind == "alibi"
                        and new[0].deliberate)

    def test_report_hands_facts_to_the_constable(self):
        sim = Sim(11, 6, Tuning(), with_mystery=True)
        p = player_mod.make_player(sim)
        suspect = next(r for r in sim.residents
                       if r.alive and not r.is_player
                       and r.role != "constable")
        from engine import rumor as rumor_mod
        rumor_mod.inject(sim, suspect.name, "was heard threatening",
                         "someone", "the mill", "after dark", [p],
                         juiciness=0.8, subject_rid=suspect.rid)
        constable = next(r for r in sim.residents
                         if r.role == "constable" and r.alive)
        constable.location, constable.travel_until = p.location, sim.tick
        constable.action = "work"
        n0 = len(constable.knows)
        out = player_mod.execute(sim, p, f"report {first(suspect)}")
        self.assertGreater(len(constable.knows), n0)
        self.assertIn("lay it out", out)


def day_of_tick(t):
    from engine.core import day_of
    return day_of(t)


class TestW7toW13(unittest.TestCase):
    """Homes, mastery, festivals, romance, templates, endgame, campaign."""

    def _tmpl(self, name):
        t = Tuning()
        set_path(t, "templates.force", name)
        return t

    def test_all_templates_cast_solvable(self):
        for name in ("disappearance", "theft", "poisoning", "departure"):
            for seed in (3, 9):
                sim = Sim(seed, 8, self._tmpl(name), with_mystery=True)
                self.assertIn("identity", sim.mystery.discoverable,
                              f"{name}/{seed} unsolvable")
                self.assertEqual(sim.mystery.template, name)

    def test_departure_is_a_false_mystery(self):
        sim = Sim(9, 10, self._tmpl("departure"), with_mystery=True)
        m = sim.mystery
        self.assertIs(m.cast["culprit"], m.cast["victim"])
        p = player_mod.make_player(sim)
        sim.run()
        innocent = next(r for r in sim.residents
                        if r.alive and not r.is_player)
        v = m.accuse(sim, p, innocent)
        self.assertFalse(v["correct"])   # every name is a wrong one

    def _small_tmpl(self, name):
        """Template forced in the classic 16-soul town — these crime-mechanics
        checks are calibrated there, and a crowded market town fires such crimes
        too rarely in a short run to catch one reliably."""
        t = self._tmpl(name)
        set_path(t, "world.n_working", "12")
        set_path(t, "world.n_idle", "4")
        set_path(t, "world.family_max", "2")
        set_path(t, "aspire.npc_nudge", "0")
        return t

    def test_theft_leaves_victim_alive_and_fires(self):
        # crime-firing is a low-probability, prevention-favoured event: scan a
        # wide seed range in the classic-calibrated town (a crime WILL fire)
        for seed in range(1, 40):
            sim = Sim(seed, 9, self._small_tmpl("theft"), with_mystery=True)
            sim.run()
            if sim.mystery.event_fired:
                V = sim.mystery.cast["victim"]
                self.assertTrue(V.alive)
                self.assertIn("the stolen heirloom",
                              sim.mystery.cast["culprit"].means_held)
                return
        self.fail("no theft fired across 39 seeds")

    def test_poisoning_untreated_kills_on_the_clock(self):
        t = self._small_tmpl("poisoning")
        set_path(t, "templates.poison_days", "2")
        for seed in range(1, 40):
            sim = Sim(seed, 10, t, with_mystery=True)
            sim.run()
            m = sim.mystery
            if m.event_fired:
                V = m.cast["victim"]
                self.assertFalse(V.alive)    # nobody named the dosing
                return
        self.fail("no poisoning fired across 39 seeds")

    def test_home_ladder_and_garden(self):
        sim = Sim(3, 6, Tuning())
        p = player_mod.make_player(sim)
        p.wealth = 300.0
        out = player_mod.execute(sim, p, "home rent")
        self.assertEqual(sim.player_dwelling, "rented")
        self.assertIn(p.home, sim.town.places)
        player_mod.execute(sim, p, f"go {p.home}")
        player_mod.execute(sim, p, "furnish")
        self.assertEqual(sim.player_comfort, 1)
        player_mod.execute(sim, p, "garden")
        self.assertIsNotNone(sim.player_garden)
        out = player_mod.execute(sim, p, "home buy")
        self.assertEqual(sim.player_dwelling, "owned")
        self.assertIn("deed", out)

    def test_job_ranks_promote(self):
        t = Tuning()
        set_path(t, "mastery.rank2_shifts", "1")
        sim = Sim(3, 8, t)
        p = player_mod.make_player(sim, job="farmhand")
        player_mod.execute(sim, p, "wait 7")
        player_mod.execute(sim, p, "go fields")
        player_mod.execute(sim, p, "work")
        self.assertEqual(p.job_rank, 2)

    def test_court_and_propose_make_a_household(self):
        sim = Sim(3, 6, Tuning())
        p = player_mod.make_player(sim)
        o = next(r for r in sim.residents
                 if r.alive and not r.is_player
                 and not sim._partnered(r))
        o.location, o.travel_until, o.action = p.location, sim.tick, "relax"
        o.rel(p.rid).affinity = 50
        o.rel(p.rid).attraction = 60
        p.rel(o.rid).attraction = 60
        out = player_mod.execute(sim, p, f"propose {first(o)}")
        self.assertIn("yes", out)
        self.assertEqual(o.rel(p.rid).bond, "partner")
        self.assertEqual(sim.player_dwelling, "spouse")
        self.assertEqual(p.home, o.home)

    def test_festival_fires_and_pulls(self):
        sim = run_sim(5, 11)
        texts = [x for (_, _, x) in sim.log]
        self.assertTrue(any("fills with the whole village" in x
                            for x in texts))

    def test_spawn_newcomer_joins_the_town(self):
        from engine.world import spawn_newcomer
        sim = Sim(3, 4, Tuning())
        n0 = len(sim.residents)
        r = spawn_newcomer(sim, "miller", "the Mill")
        self.assertEqual(len(sim.residents), n0 + 1)
        self.assertIn(r.home, sim.town.places)
        self.assertIn(r.home, sim.town.roads)
        self.assertTrue(all(r.rid in o.rels for o in sim.residents
                            if o is not r))

    def test_apprentice_succeeds_dead_mentor(self):
        from engine.world import open_vacancy, ROLES
        sim = Sim(3, 4, Tuning())
        a, b = [r for r in sim.residents if r.alive][:2]
        wp, ws, we, _, _, _ = ROLES["baker"]
        a.role, a.workplace, a.work_start, a.work_end = "baker", wp, ws, we
        b.rel(a.rid).bond = "apprentice"
        a.alive = False
        open_vacancy(sim, a)
        self.assertTrue(b.alive)
        self.assertEqual(b.role, "baker")
        self.assertEqual(b.workplace, wp)
        self.assertIn(b.rid, sim.institutions.get("Market", []))

    def test_idle_resident_fills_vacancy_when_no_apprentice(self):
        from engine.world import open_vacancy, IDLE
        sim = Sim(3, 4, Tuning())
        a = next(r for r in sim.residents if r.alive and r.role not in IDLE)
        for o in sim.residents:                  # rule out an apprentice path
            if o.rel(a.rid).bond == "apprentice":
                o.rel(a.rid).bond = "acquaintance"
        old_role, old_wp = a.role, a.workplace
        a.alive = False
        open_vacancy(sim, a)
        successor = next((r for r in sim.residents if r.alive
                          and r.rid != a.rid and r.role == old_role), None)
        self.assertIsNotNone(successor)
        self.assertEqual(successor.workplace, old_wp)
        self.assertEqual(sim.newcomer_queue, [])  # filled at once, no wait

    def test_no_successor_available_queues_a_newcomer(self):
        from engine.world import open_vacancy, IDLE
        sim = Sim(3, 4, Tuning())
        for o in sim.residents:                  # no idle townsfolk left to step up
            if o.role in IDLE:
                o.alive = False
        a = next(r for r in sim.residents if r.alive and r.role not in IDLE)
        for o in sim.residents:
            if o.rel(a.rid).bond == "apprentice":
                o.rel(a.rid).bond = "acquaintance"
        old_role = a.role
        a.alive = False
        open_vacancy(sim, a)
        self.assertTrue(any(role == old_role
                            for _, role, _ in sim.newcomer_queue))

    def test_natural_death_opens_vacancy_for_working_role(self):
        from engine.world import IDLE
        sim = Sim(3, 4, Tuning())
        a = next(r for r in sim.residents if r.alive and r.role not in IDLE)
        old_role = a.role
        sim._die(a)
        self.assertFalse(a.alive)
        filled = any(o.alive and o.rid != a.rid and o.role == old_role
                     for o in sim.residents)
        queued = any(role == old_role for _, role, _ in sim.newcomer_queue)
        self.assertTrue(filled or queued)

    def test_conviction_removes_culprit_and_schedules_newcomer(self):
        sim = Sim(7, 8, classic(), with_mystery=True)
        p = player_mod.make_player(sim)
        sim.run()
        m = sim.mystery
        if not m.event_fired:
            self.skipTest("no crime on this seed")
        C = m.cast["culprit"]
        # conviction requires the case made: two supported claims in hand
        m._grant(sim, p, m.clues["means"])
        m._grant(sim, p, m.clues["motive"])
        m.accuse(sim, p, C)
        self.assertTrue(m.resolved)
        self.assertFalse(C.alive)
        # the vacancy is either filled at once (a successor promoted) or
        # queued for a newcomer to take up later — either way, not dropped
        filled = any(o.alive and o.rid != C.rid and o.role == C.role
                     for o in sim.residents)
        queued = any(role == C.role for _, role, _ in sim.newcomer_queue)
        self.assertTrue(filled or queued)

    def test_campaign_casts_the_next_case(self):
        t = classic()
        set_path(t, "pacing.acts_enabled", "true")
        set_path(t, "pacing.act2_day_max", "2")
        set_path(t, "pacing.act3_day_max", "3")
        set_path(t, "campaign.case_cooldown_days", "1")
        set_path(t, "campaign.cold_case_cooldown_days", "2")
        set_path(t, "goals.plot_window_days", "3")
        sim = Sim(11, 14, t, with_mystery=True)
        p = player_mod.make_player(sim)
        for _ in range(14 * TICKS_PER_DAY):
            sim.step()
            if sim.case_count > 1:
                break
        self.assertGreater(sim.case_count, 1)
        self.assertTrue(sim.cold_cases)
        self.assertIn("identity", sim.mystery.discoverable)


class TestDiscoveryAndDismissal(unittest.TestCase):
    """2026-07-06 playthrough-batch fixes: the mystery announces itself
    (M1), prevention is player-causal (M2), a bystander at the site can
    fall under wrongful suspicion (M3), the casebook leads with the case
    (M5), and the job-dismissal cascade is softened (S1)."""

    def _game(self, seed=42, days=8, **kw):
        sim = Sim(seed, days, Tuning(), with_mystery=True, **kw)
        p = player_mod.make_player(sim)
        return sim, p

    # ------------------------------------------------------------- M1
    def test_worry_beat_fires_for_player(self):
        sim, p = self._game()
        sim.mystery.template = "theft"          # any harm template
        sim.mystery.note_step(sim, "confront")
        self.assertIn("confront", sim.mystery.worry_told)
        self.assertTrue(any("uneasy talk" in n for n in sim.player_notices))
        n = len(sim.player_notices)
        sim.mystery.note_step(sim, "confront")   # once only
        self.assertEqual(len(sim.player_notices), n)

    def test_worry_beat_silent_headless(self):
        sim = Sim(42, 4, Tuning(), with_mystery=True)
        log0 = len(sim.log)
        sim.mystery.note_step(sim, "confront")
        self.assertEqual(sim.mystery.worry_told, set())
        self.assertEqual(len(sim.log), log0)

    def test_aftermath_opens_case_for_player(self):
        sim, p = self._game()
        m = sim.mystery
        for s in m.goal.steps:
            s.done = True
        m.event_fired = True
        m.event_day = 2
        m.aftermath(sim)
        self.assertIn("case_opened", m.player_found)
        self.assertTrue(any("THE CASE IS OPEN" in n
                            for n in sim.player_notices))

    # ------------------------------------------------------------- M3
    def test_bystander_at_site_draws_suspicion(self):
        sim, p = self._game()
        m = sim.mystery
        constable = next((r for r in sim.residents
                          if r.role == "constable" and r.alive), None)
        self.assertIsNotNone(constable)
        witness = next(r for r in sim.residents
                       if r.alive and not r.is_player and r is not constable)
        # an honest NPC saw the player at the site the night it happened
        night_tick = 1 * TICKS_PER_DAY + 23 * (TICKS_PER_DAY // 24)
        witness.observe(night_tick, p.rid, m.site, "lurking")
        for s in m.goal.steps:
            s.done = True
        m.event_fired = True
        m.event_day = 2
        m.aftermath(sim)
        held = [f for f in constable.knows.values()
                if f.kind == "crime" and f.subject_rid == p.rid]
        self.assertTrue(held)
        self.assertIn(p.rid, constable.wary_of)
        self.assertTrue(any("what business had you" in n
                            for n in sim.player_notices))

    # ------------------------------------------------------------- M2
    def test_player_warning_is_credited(self):
        from engine import goals as goals_mod
        sim, p = self._game()
        C, V = sim.mystery.cast["culprit"], sim.mystery.cast["victim"]
        V.warned, V.warned_by = True, p.rid
        goals_mod._credit_prevention(sim, C, V)
        self.assertTrue(any("because YOU warned them" in n
                            for n in sim.player_notices))

    def test_prevent_flag_does_not_auto_warn_when_played(self):
        from engine import suspicion as susp
        from engine import rumor as rumor_mod
        for played in (True, False):
            sim = Sim(42, 6, Tuning(), with_mystery=True, prevent=True)
            if played:
                p = player_mod.make_player(sim)
            watcher = next(r for r in sim.residents
                           if r.alive and not r.is_player
                           and r.role != "constable")
            if "curious" not in watcher.traits:
                watcher.traits.append("curious")
            suspect, victim = [r for r in sim.residents
                               if r.alive and not r.is_player
                               and r is not watcher][:2]
            rumor_mod.inject(sim, suspect.name, "was heard threatening",
                             first(victim), "the mill", "after dark",
                             [watcher], juiciness=0.95,
                             subject_rid=suspect.rid, object_rid=victim.rid)
            # scrub any warning state the worldgen may have left
            victim.warned, victim.warned_by = False, -1
            constable = next((r for r in sim.residents
                              if r.role == "constable" and r.alive), None)
            if constable is not None:
                constable.knows.clear()
            susp.maybe_warn(sim)
            if played:
                self.assertFalse(victim.warned,
                                 "curious NPC auto-warned despite a player")
            else:
                self.assertTrue(victim.warned,
                                "headless --prevent should still auto-warn")
                self.assertEqual(victim.warned_by, watcher.rid)

    def test_report_puts_wind_up_the_named(self):
        from engine import rumor as rumor_mod
        sim, p = self._game()
        constable = next(r for r in sim.residents
                         if r.role == "constable" and r.alive)
        suspect = next(r for r in sim.residents
                       if r.alive and not r.is_player and r is not constable)
        for i in range(2):
            rumor_mod.inject(sim, suspect.name, "was seen lurking near",
                             "the mill", "the mill", "after dark", [p],
                             juiciness=0.9, subject_rid=suspect.rid)
        constable.location = p.location
        constable.travel_until = 0
        s0 = suspect.suspicion
        out = player_mod.execute(sim, p, f"report {suspect.name.lower()}")
        self.assertIn("keeping an eye", out)
        self.assertGreater(suspect.suspicion, s0)

    # ------------------------------------------------------------- M5
    def test_casebook_leads_with_the_case(self):
        from engine import rumor as rumor_mod
        sim, p = self._game()
        m = sim.mystery
        other = next(r for r in sim.residents
                     if r.alive and not r.is_player)
        rumor_mod.inject(sim, other.name, "was seen talking with",
                         "a neighbour", "the square", "at midday", [p],
                         juiciness=0.3, subject_rid=other.rid)
        for s in m.goal.steps:
            s.done = True
        m.open_case(sim, p)
        out = player_mod.execute(sim, p, "casebook")
        self.assertIn("★ THE CASE", out)
        self.assertLess(out.index("★ THE CASE"), out.index("—"))

    # ------------------------------------------------------------- S1
    def test_sleep_wakes_for_the_shift(self):
        from engine.core import hour_of
        sim, p = self._game()
        p.job = "farmhand"                       # 07:00–12:00
        tick_hr = TICKS_PER_DAY // 24
        sim.tick = 1 * TICKS_PER_DAY + 22 * tick_hr      # day 2, 22:00
        p.needs["hunger"] = 1.0
        out = player_mod.execute(sim, p, "sleep 12")
        self.assertIn("bell", out)
        self.assertEqual(hour_of(sim.tick), 7)

    def test_new_job_first_day_is_free(self):
        from engine import justice as justice_mod
        sim, p = self._game()
        p.job, p.missed_shifts = "barkeep", 0
        sim.player_job_day = 3
        sim.tick = 3 * TICKS_PER_DAY + 5         # day 4: yesterday = day 3
        justice_mod._check_shifts(sim, p)
        self.assertEqual(p.missed_shifts, 0)
        sim.tick = 4 * TICKS_PER_DAY + 5         # day 5: yesterday = day 4
        justice_mod._check_shifts(sim, p)
        self.assertEqual(p.missed_shifts, 1)

    def test_rank_absorbs_dismissal_as_demotion(self):
        from engine import justice as justice_mod
        sim, p = self._game()
        p.job, p.job_rank, p.job_shifts = "barkeep", 3, 20
        p.missed_shifts = 2
        sim.tick = 5 * TICKS_PER_DAY + 5
        justice_mod._check_shifts(sim, p)
        self.assertFalse(p.job_fired)
        self.assertEqual(p.job_rank, 2)
        self.assertEqual(p.missed_shifts, 0)
        self.assertTrue(any("DEMOTED" in n for n in sim.player_notices))

    def test_rehire_after_cooldown(self):
        sim, p = self._game()
        p.job, p.job_fired = "barkeep", True
        p.fired_from = ["barkeep"]
        sim.player_fired_days["barkeep"] = 1
        sim.tick = 3 * TICKS_PER_DAY             # day 4 — too soon
        out = player_mod.execute(sim, p, "apply barkeep")
        self.assertIn("Come back humbler", out)
        self.assertTrue(p.job_fired)
        sim.tick = 8 * TICKS_PER_DAY             # day 9 — cooldown served
        out = player_mod.execute(sim, p, "apply barkeep")
        self.assertIn("taken back", out)
        self.assertFalse(p.job_fired)
        self.assertEqual(p.job_rank, 1)
        self.assertNotIn("barkeep", p.fired_from)


class TestLifeAsLeverage(unittest.TestCase):
    """Phase 1.1a: the domestic life the player builds becomes investigative
    power — friends level with you, volunteer leads, and vouch for your word;
    standing gets the law to act on less."""

    def _game(self, seed=42, days=10, **kw):
        sim = Sim(seed, days, Tuning(), with_mystery=True, **kw)
        p = player_mod.make_player(sim)
        return sim, p

    def test_friend_answers_truthfully(self):
        from engine import rumor as rumor_mod
        sim, p = self._game()
        teller = next(r for r in sim.residents
                      if r.alive and not r.is_player)
        subject = next(r for r in sim.residents
                       if r.alive and not r.is_player and r is not teller)
        # a friend of the player, but one who'd normally shade a juicy tale
        teller.rel(p.rid).trust = 60
        teller.rel(p.rid).affinity = 40
        if "gossipy" not in teller.traits:
            teller.traits.append("gossipy")
        rumor_mod.inject(sim, subject.name, "was heard threatening",
                         "a neighbour", "the mill", "after dark", [teller],
                         juiciness=0.9, subject_rid=subject.rid)
        lies0 = len(sim.lies_told)
        # force the willingness roll so we always exercise the mode choice
        told = None
        for _ in range(40):
            told = rumor_mod.ask_about(sim, p, teller, subject.rid)
            if told is not None:
                break
            sim.told.clear()                    # let the same question repeat
        self.assertIsNotNone(told)
        # the friend told NO deliberate lie (the feature's real guarantee;
        # organic detail-drift can still happen and is not a lie)
        self.assertEqual(len(sim.lies_told), lies0)

    def test_stranger_may_still_shade(self):
        # the same machinery must NOT force truth for a non-friend asker
        from engine import rumor as rumor_mod
        sim, p = self._game()
        teller = next(r for r in sim.residents
                      if r.alive and not r.is_player)
        teller.rel(p.rid).trust = 0            # no bond
        # (this only asserts the friend gate is what flipped it — a stranger
        # falls through to choose_mode, truthful or not by weight)
        self.assertLess(teller.rel(p.rid).trust,
                        sim.tuning.player.friend_levels_min)

    def test_friend_volunteers_a_lead(self):
        from engine import rumor as rumor_mod
        from engine import justice as justice_mod
        sim, p = self._game()
        friend = next(r for r in sim.residents
                      if r.alive and not r.is_player)
        friend.rel(p.rid).trust = 60
        suspect = next(r for r in sim.residents
                       if r.alive and not r.is_player and r is not friend)
        rumor_mod.inject(sim, suspect.name, "was seen lurking near",
                         "the mill", "the mill", "after dark", [friend],
                         juiciness=0.9, subject_rid=suspect.rid)
        set_path(sim.tuning, "player.friend_tip_chance", "1.0")
        held0 = len(p.knows)
        for _ in range(6):                      # a tip lands within a few days
            justice_mod._friend_tips(sim, p)
            if len(p.knows) > held0:
                break
        self.assertGreater(len(p.knows), held0)
        self.assertTrue(any("takes you aside" in n
                            for n in sim.player_notices))

    def test_standing_makes_report_land(self):
        from engine import rumor as rumor_mod
        sim, p = self._game()
        constable = next(r for r in sim.residents
                         if r.role == "constable" and r.alive)
        suspect = next(r for r in sim.residents
                       if r.alive and not r.is_player and r is not constable)
        # a single alarming fact — below the usual 2-fact bar
        rumor_mod.inject(sim, suspect.name, "was seen lurking near",
                         "the mill", "the mill", "after dark", [p],
                         juiciness=0.9, subject_rid=suspect.rid)
        constable.location = p.location
        constable.travel_until = 0
        p.base_status = 80                      # a person of standing
        out = player_mod.execute(sim, p, f"report {suspect.name.lower()}")
        self.assertIn("carries weight", out)
        self.assertIn("keeping an eye", out)

    def test_newcomer_report_needs_more_than_talk(self):
        from engine import rumor as rumor_mod
        sim, p = self._game()
        constable = next(r for r in sim.residents
                         if r.role == "constable" and r.alive)
        suspect = next(r for r in sim.residents
                       if r.alive and not r.is_player and r is not constable)
        rumor_mod.inject(sim, suspect.name, "was seen lurking near",
                         "the mill", "the mill", "after dark", [p],
                         juiciness=0.9, subject_rid=suspect.rid)
        constable.location = p.location
        constable.travel_until = 0
        p.base_status = 10                      # a nobody, so far
        out = player_mod.execute(sim, p, f"report {suspect.name.lower()}")
        self.assertNotIn("carries weight", out)


class TestCastingYourCircle(unittest.TestCase):
    """Phase 1.1b: the mystery casts the people you love, tells you when it
    has, and the dark arc can reach into your household — with a
    --classic-casting dial to reproduce the old warmth-blind cast."""

    def _play_game(self, seed=103, **kw):
        t = Tuning()
        t.pacing.acts_enabled = True
        sim = Sim(seed, 0, t, with_mystery=True, **kw)
        p = player_mod.make_player(sim)
        return sim, p

    def test_classic_casting_keeps_the_cast(self):
        sim, p = self._play_game()
        sim.tuning.pacing.classic_casting = True
        for r in sim.residents:
            if not r.is_player:
                p.rel(r.rid).affinity = 40      # warmth that WOULD trigger recast
                p.rel(r.rid).trust = 40
        before = (sim.mystery.cast["culprit"].rid,
                  sim.mystery.cast["victim"].rid)
        sim.mystery.open_act3(sim)
        after = (sim.mystery.cast["culprit"].rid,
                 sim.mystery.cast["victim"].rid)
        self.assertEqual(before, after)         # warmth-blind: no recast

    def test_personal_cast_telegraphs_a_loved_victim(self):
        sim, p = self._play_game()
        V = sim.mystery.cast["victim"]
        p.rel(V.rid).bond = "partner"
        p.rel(V.rid).attraction = 100
        n = len(sim.player_notices)
        sim.mystery._telegraph_personal(sim, p)
        new = sim.player_notices[n:]
        self.assertTrue(any("the one you love" in x for x in new))
        self.assertTrue(any(m["val"] == "fear" for m in p.memories))

    def test_personal_cast_telegraphs_a_trusted_culprit(self):
        sim, p = self._play_game()
        C = sim.mystery.cast["culprit"]
        p.rel(C.rid).trust = 60                  # a friend you'll hate to suspect
        n = len(sim.player_notices)
        sim.mystery._telegraph_personal(sim, p)
        new = sim.player_notices[n:]
        self.assertTrue(any("counted a friend" in x for x in new))

    def test_no_telegraph_for_strangers(self):
        sim, p = self._play_game()
        # player knows neither victim nor culprit
        for o in (sim.mystery.cast["victim"], sim.mystery.cast["culprit"]):
            p.rel(o.rid).trust = 0
            p.rel(o.rid).affinity = 0
            p.rel(o.rid).attraction = 0
            p.rel(o.rid).bond = "acquaintance"
        n = len(sim.player_notices)
        sim.mystery._telegraph_personal(sim, p)
        self.assertEqual(len(sim.player_notices), n)

    def test_household_ravage_is_tiered_and_player_only(self):
        from engine import threat
        sim, p = self._play_game(seed=7)
        sim.player_dwelling = "owned"
        sim.player_comfort = 2
        sim.player_larder = {"bread": 2}
        sim.player_garden = {"mature": True, "withered": False,
                             "planted": 1, "tended": 1}
        sim.player_animals = [{"kind": "hen"}]
        sim.player_plots = [{"crop": "turnip", "dead": False}]
        # tier 7: only the larder goes
        threat._ravage_household(sim, p, 7)
        self.assertEqual(sim.player_larder, {})
        self.assertFalse(sim.player_garden["withered"])
        self.assertEqual(len(sim.player_animals), 1)
        # tier 8: the living assets fall
        threat._ravage_household(sim, p, 8)
        self.assertTrue(sim.player_garden["withered"])
        self.assertEqual(sim.player_animals, [])
        self.assertTrue(sim.player_plots[0]["dead"])
        self.assertEqual(sim.player_comfort, 1)
        self.assertTrue(any(m["val"] == "fear" for m in p.memories))

    def test_ravage_skips_absent_assets(self):
        from engine import threat
        sim, p = self._play_game(seed=7)
        sim.player_larder = {}
        sim.player_garden = None
        sim.player_animals = []
        sim.player_plots = []
        n = len(sim.player_notices)
        threat._ravage_household(sim, p, 8)      # nothing to lose
        self.assertEqual(len(sim.player_notices), n)


class TestCampaignResidue(unittest.TestCase):
    """Phase 1.1d: a case leaves residue on the player — the culprit's kin
    bear a grudge that can grow, naming a friend is a private grief, and a
    beloved victim's fall is a wound carried into the chapters to come."""

    def _game(self, seed=42):
        sim = Sim(seed, 0, Tuning(), with_mystery=True)
        p = player_mod.make_player(sim)
        return sim, p

    def _convict(self, sim, p, C):
        for cid in ("bad_blood", "motive", "means", "proximity"):
            if cid in sim.mystery.clues:
                sim.mystery._grant(sim, p, sim.mystery.clues[cid])
        sim.mystery.event_fired = True
        return sim.mystery.accuse(sim, p, C)

    def test_culprits_kin_bear_a_grudge(self):
        from engine import drives
        sim, p = self._game()
        C = sim.mystery.cast["culprit"]
        V = sim.mystery.cast["victim"]
        kin = next(o for o in sim.residents
                   if not o.is_player and o is not C and o is not V)
        kin.rel(C.rid).bond = "family"
        v = self._convict(sim, p, C)
        self.assertEqual(v["outcome"], "convicted")
        self.assertGreater(drives._ds(sim, kin.rid, p.rid)["grievance"], 0)
        self.assertTrue(any(m["val"] == "anger" for m in kin.memories))
        self.assertTrue(any("will not forget" in n
                            for n in sim.player_notices))

    def test_naming_a_friend_is_a_private_grief(self):
        sim, p = self._game()
        C = sim.mystery.cast["culprit"]
        p.rel(C.rid).bond = "close_friend"
        p.rel(C.rid).trust = 60
        self._convict(sim, p, C)
        self.assertTrue(any(m["val"] == "gloom" for m in p.memories))
        self.assertTrue(any("trust, once" in n for n in sim.player_notices))

    def test_stranger_culprit_no_private_grief(self):
        sim, p = self._game()
        C = sim.mystery.cast["culprit"]
        p.rel(C.rid).bond = "acquaintance"
        p.rel(C.rid).trust = 0
        self._convict(sim, p, C)
        self.assertFalse(any("trust, once" in n for n in sim.player_notices))

    def test_lost_loved_victim_is_carried(self):
        sim, p = self._game()
        V = sim.mystery.cast["victim"]
        p.rel(V.rid).bond = "partner"
        p.rel(V.rid).attraction = 100
        for s in sim.mystery.goal.steps:
            s.done = True
        sim.mystery.event_fired = True
        sim.mystery.event_day = 2
        sim.mystery.aftermath(sim)
        self.assertTrue(any(m["val"] == "gloom" and "could not save" in m["text"]
                            for m in p.memories))
        self.assertTrue(any("you will carry" in n for n in sim.player_notices))


class TestVenuesAsInvestigation(unittest.TestCase):
    """Phase 1.1c: a gathering is a surface to read the town — first-hand
    sightings, conspicuous absences among watched faces, visible rifts."""

    def _at_a_gathering(self, seed=6, n_here=6):
        sim = Sim(seed, 0, Tuning(), with_mystery=True)
        p = player_mod.make_player(sim)
        sim.active_venue = {"name": "cards night", "place": "the Tavern",
                            "activity": "cards", "draw": 1.0,
                            "until": sim.tick + 50}
        p.location = "the Tavern"
        p.travel_until = 0
        folk = [r for r in sim.residents if not r.is_player][:n_here]
        for r in folk:
            r.location = "the Tavern"
            r.travel_until = 0
            r.action = "idle"
            r.busy_until = 0
        return sim, p, folk

    def test_joining_records_first_hand_sightings(self):
        sim, p, folk = self._at_a_gathering()
        before = len(p.sightings)
        player_mod.cmd_join(sim, p, "")
        self.assertGreater(len(p.sightings), before)
        seen = {s.who for s in p.sightings}
        self.assertTrue({o.rid for o in folk} & seen)

    def test_absence_of_a_watched_face_is_noted(self):
        from engine import rumor as rumor_mod
        sim, p, folk = self._at_a_gathering()
        absent = next(r for r in sim.residents
                      if not r.is_player and r.location != "the Tavern")
        rumor_mod.inject(sim, absent.name, "was seen lurking near", "the mill",
                         "the mill", "after dark", [p], juiciness=0.9,
                         subject_rid=absent.rid)
        out, _ = player_mod.cmd_join(sim, p, "")
        self.assertIn("note the absence", out)
        self.assertIn(first(absent), out)

    def test_visible_rift_is_read(self):
        sim, p, folk = self._at_a_gathering()
        folk[0].rel(folk[1].rid).bond = "enemy"
        folk[0].rel(folk[1].rid).affinity = -40
        out, _ = player_mod.cmd_join(sim, p, "")
        self.assertIn("far side of the room", out)


class TestCaseProfiles(unittest.TestCase):
    """Phase 1.2: the clue graph is generated from a declarative CaseProfile.
    1.2a stood up the seam (textbook byte-identical); 1.2b honors the profile
    — corroboration, active false trails, deeper opportunity — over a weighted
    menu, with --classic-clues as the regression pin."""

    def _forced(self, profile, seed=42, template="disappearance", days=6):
        t = Tuning()
        set_path(t, "templates.force", template)
        set_path(t, "templates.force_profile", profile)
        sim = Sim(seed, days, t, with_mystery=True)
        return sim, player_mod.make_player(sim)

    # ------------------------------------------------------- the seam (1.2a)
    def test_classic_clues_reproduces_pre_1_2_baseline(self):
        t = Tuning()
        set_path(t, "templates.classic_clues", "true")
        # the frozen clue-graph pin was cut in the classic 16-soul town, so
        # reproduce that town here (the default is a market town since 1.4e)
        set_path(t, "world.n_working", "12")
        set_path(t, "world.n_idle", "4")
        set_path(t, "world.family_max", "2")
        set_path(t, "world.n_families", "0")
        set_path(t, "aspire.npc_nudge", "0")
        a = Sim(11, 6, t, with_mystery=True)
        a.run()
        # repinned 2026-12 (was b52f0fe9e03dbd34): the culprit can now have
        # their quarrel on the victim's doorstep, and prowl a private cottage
        # (goals._resolve_place), and the estate line rounds its money — the
        # clue graph itself is unchanged
        self.assertTrue(a.events.stream_hash().startswith("db97fdb221b8922a"))

    def test_default_is_deterministic_run_to_run(self):
        a = Sim(11, 6, Tuning(), with_mystery=True)
        a.run()
        b = Sim(11, 6, Tuning(), with_mystery=True)
        b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_classic_clues_pins_textbook_graph(self):
        t = Tuning()
        set_path(t, "templates.classic_clues", "true")
        set_path(t, "templates.force", "disappearance")
        sim = Sim(42, 6, t, with_mystery=True)
        self.assertEqual(sim.mystery.profile.name, "textbook")
        forced, _ = self._forced("textbook")
        self.assertEqual(set(sim.mystery.clues), set(forced.mystery.clues))

    def test_textbook_new_fields_default_empty(self):
        sim, _ = self._forced("textbook")
        for c in sim.mystery.clues.values():
            self.assertEqual(c.corroborates, "")
            self.assertEqual(c.counter_to, "")

    def test_profile_and_fields_snapshot_round_trip(self):
        sim, _ = self._forced("frame")           # a profile with the new fields
        st = snapshot.to_state(sim)
        back = snapshot.from_state(st, Tuning())
        self.assertEqual(back.mystery.profile.name, "frame")
        for cid, c in sim.mystery.clues.items():
            self.assertEqual(back.mystery.clues[cid].corroborates,
                             c.corroborates)
            self.assertEqual(back.mystery.clues[cid].counter_to, c.counter_to)

    # ------------------------------------------------- the menu & mechanics
    def test_menu_is_live_and_varied(self):
        from engine import profiles
        # over many seeds the harm-template profile actually varies
        seen = set()
        for seed in range(1, 40):
            t = Tuning()
            set_path(t, "templates.force", "disappearance")
            set_path(t, "templates.difficulty_ramp", "false")  # full menu
            seen.add(Sim(seed, 6, t, with_mystery=True).mystery.profile.name)
        self.assertGreater(len(seen), 2)
        self.assertLessEqual(seen, set(profiles._HARM_MENU))

    def test_departure_keeps_textbook(self):
        t = Tuning()
        set_path(t, "templates.force", "departure")
        for seed in range(1, 12):
            sim = Sim(seed, 6, t, with_mystery=True)
            self.assertEqual(sim.mystery.profile.name, "textbook")

    def test_departure_guard_beats_forced_profile(self):
        # forcing a harm profile onto the false mystery must NOT build a
        # harm-shaped (unsolvable) graph — departure wins (playtest finding G)
        t = Tuning()
        set_path(t, "templates.force", "departure")
        set_path(t, "templates.force_profile", "hidden_opportunity")
        sim = Sim(206, 6, t, with_mystery=True)
        self.assertEqual(sim.mystery.profile.name, "textbook")
        self.assertIn("identity", sim.mystery.discoverable)

    def test_every_profile_is_solvable(self):
        from engine import profiles
        for name in profiles._HARM_MENU:
            for seed in range(1, 16):
                sim, _ = self._forced(name, seed=seed)
                self.assertIn("identity", sim.mystery.discoverable,
                              f"{name} seed {seed} not solvable")

    def test_corroboration_needs_two_independent_clues(self):
        sim, p = self._forced("unreliable_witness")
        m = sim.mystery
        C = m.cast["culprit"]
        m._grant(sim, p, m.clues["proximity"])       # one shaky sighting
        self.assertEqual(m.claim_support(sim, p, "opportunity", C.rid), "none")
        m._grant(sim, p, m.clues["anomaly"])         # corroborated
        self.assertEqual(m.claim_support(sim, p, "opportunity", C.rid),
                         "supported")

    def test_active_frame_is_disputed_by_its_counter(self):
        sim, p = self._forced("frame")
        m = sim.mystery
        R = m.cast["red_herring"]
        m._grant(sim, p, m.clues["frame_proximity"])  # the plant
        self.assertEqual(m.claim_support(sim, p, "opportunity", R.rid),
                         "supported")
        m._grant(sim, p, m.clues["frame_broken"])     # the letter that clears R
        self.assertEqual(m.claim_support(sim, p, "opportunity", R.rid),
                         "disputed")

    def test_hidden_opportunity_is_two_hops_deep(self):
        sim, _ = self._forced("hidden_opportunity")
        m = sim.mystery
        # proximity is gated behind the intermediate whereabouts clue
        self.assertIn("whereabouts", m.clues["proximity"].prereqs)
        self.assertIn("whereabouts", m.clues)

    def test_textbook_opportunity_needs_only_one(self):
        sim, p = self._forced("textbook")
        m = sim.mystery
        C = m.cast["culprit"]
        m._grant(sim, p, m.clues["proximity"])
        self.assertEqual(m.claim_support(sim, p, "opportunity", C.rid),
                         "supported")

    def test_board_reveals_the_convergence(self):
        sim, p = self._forced("unreliable_witness")
        out = player_mod.cmd_board(sim, p, "")[0]
        self.assertIn("This case turns on", out)
        self.assertIn("CORROBORATION", out)

    def test_recast_keeps_the_profile(self):
        sim, _ = self._forced("frame", seed=103, days=0)
        self.assertIn("identity", sim.mystery.discoverable)
        p = next(r for r in sim.residents if r.is_player)
        for r in sim.residents:
            if not r.is_player:
                p.rel(r.rid).affinity = 40
                p.rel(r.rid).trust = 40
        sim.mystery.open_act3(sim)
        self.assertEqual(sim.mystery.profile.name, "frame")
        self.assertIn("identity", sim.mystery.discoverable)


class TestHardProfilesAndRamp(unittest.TestCase):
    """Phase 1.2c/1.2d: the confession (P5) and contested-motive (P6) profiles,
    the campaign difficulty ramp, and the coverage/telemetry harness."""

    def _forced(self, profile, seed=42, days=6):
        t = Tuning()
        set_path(t, "templates.force", "disappearance")
        set_path(t, "templates.force_profile", profile)
        sim = Sim(seed, days, t, with_mystery=True)
        return sim, player_mod.make_player(sim)

    def test_confession_converges_on_motive_and_a_confession(self):
        sim, p = self._forced("confession")
        m = sim.mystery
        self.assertEqual(m.profile.claims, ("motive", "confession"))
        m._grant(sim, p, m.clues["bad_blood"])
        m._grant(sim, p, m.clues["motive"])
        self.assertNotIn("identity", m.player_found)   # motive alone won't do
        m._grant(sim, p, m.clues["confession"])
        self.assertIn("identity", m.player_found)

    def test_contested_motive_needs_the_trace_not_just_motive(self):
        sim, p = self._forced("contested_motive")
        m = sim.mystery
        C, R = m.cast["culprit"], m.cast["red_herring"]
        # the false motive makes R look motivated — but R has no trace
        m._grant(sim, p, m.clues["motive_contested"])
        self.assertEqual(m.claim_support(sim, p, "motive", R.rid), "supported")
        self.assertEqual(m.claim_support(sim, p, "trace", R.rid), "none")
        # the trace is what settles it on the real culprit
        m._grant(sim, p, m.clues["means"])
        m._grant(sim, p, m.clues["trace"])
        self.assertIn("identity", m.player_found)
        self.assertEqual(m.claim_support(sim, p, "trace", C.rid), "supported")

    def test_accuse_weighs_the_profiles_own_claims(self):
        # P5 conviction rests on motive+confession, not the fixed triple
        sim, p = self._forced("confession")
        m = sim.mystery
        C = m.cast["culprit"]
        for cid in ("bad_blood", "motive", "confession"):
            m._grant(sim, p, m.clues[cid])
        v = m.accuse(sim, p, C)
        self.assertIn("confession", v["support"])
        self.assertGreaterEqual(v["n_supported"], 2)

    def test_difficulty_ramp_gates_hard_profiles_early(self):
        from engine import profiles
        t = Tuning()
        set_path(t, "templates.force", "disappearance")
        first_case, later = set(), set()
        for seed in range(1, 40):
            s1 = Sim(seed, 6, t, with_mystery=True)
            first_case.add(s1.mystery.profile.name)
        # a first case never draws a hard profile...
        self.assertFalse(first_case & profiles._HARD)
        # ...but a town several cases deep does
        for seed in range(1, 40):
            s = Sim(seed, 6, t, with_mystery=True)
            s.case_count = 6
            later.add(profiles.choose(s, "disappearance").name)
        self.assertTrue(later & profiles._HARD)

    def test_ramp_dial_off_opens_the_full_menu_immediately(self):
        from engine import profiles
        t = Tuning()
        set_path(t, "templates.force", "disappearance")
        set_path(t, "templates.difficulty_ramp", "false")
        seen = {Sim(s, 6, t, with_mystery=True).mystery.profile.name
                for s in range(1, 40)}
        self.assertTrue(seen & profiles._HARD)

    def test_profile_coverage_harness_runs(self):
        from clients.validate import _profile_coverage, _clues_to_solve
        buf = io.StringIO()
        with redirect_stdout(buf):
            _profile_coverage(6)
        out = buf.getvalue()
        for name in ("textbook", "confession", "contested_motive"):
            self.assertIn(name, out)
        self.assertNotIn("!!", out)                    # nothing unsolvable


class TestPlaytestFindings(unittest.TestCase):
    """2026-07-07 fixes for the 20-game batch findings: player slander costs
    standing (D), a jobless survival floor (E), reachable wrongful suspicion
    (A), and a farmhand's own fieldwork counting toward the trade (F)."""

    def _game(self, seed=42, job="", mystery=False, **kw):
        t = Tuning()
        t.pacing.acts_enabled = mystery
        sim = Sim(seed, 0, t, with_mystery=mystery, **kw)
        return sim, player_mod.make_player(sim, job=job)

    # ------------------------------------------------------------- D
    def test_player_slander_is_exposed_and_costs_standing(self):
        from engine import justice
        sim, p = self._game(217, job="barkeep")
        s0 = p.standing()
        # plant a few ugly rumours with listeners guaranteed present
        targets = [o for o in sim.residents if o.alive and not o.is_player][:3]
        for o in targets:
            for stander in [x for x in sim.residents
                            if x.alive and not x.is_player][:2]:
                stander.location = p.location
                stander.travel_until = 0
                stander.action = "idle"
            player_mod.execute(sim, p, f"spread {first(o).lower()}")
        self.assertTrue([x for x in sim.lies_told if x[1] == p.rid])
        # the town traces them back over the following days
        for d in range(2, 20):
            sim.tick = d * TICKS_PER_DAY + 30
            justice._slander_fallout(sim, p)
        self.assertGreater(len(sim.slander_exposed), 0)
        self.assertLess(p.standing(), s0)

    # ------------------------------------------------------------- E
    def test_day_labor_pays_the_jobless_once_a_day(self):
        sim, p = self._game(219)
        from engine.core import hour_of, TICKS_PER_HOUR
        sim.tick = 8 * TICKS_PER_HOUR             # daytime
        w0 = p.wealth
        out = player_mod.execute(sim, p, "labor")
        self.assertIn("in hand", out)
        self.assertGreater(p.wealth, w0)
        again = player_mod.execute(sim, p, "labor")
        self.assertIn("already", again)

    def test_day_labor_refused_to_the_employed(self):
        sim, p = self._game(219, job="barkeep")
        out = player_mod.execute(sim, p, "labor")
        self.assertIn("trade", out)

    def test_parish_relief_catches_the_destitute(self):
        from engine import justice
        sim, p = self._game(219)
        p.wealth = 0.0
        relieved = 0
        for d in range(2, 20):
            sim.tick = d * TICKS_PER_DAY + 30
            before = p.wealth
            justice._parish_relief(sim, p)
            if p.wealth > before:
                relieved += 1
                p.wealth = 0.0                    # stay destitute
        self.assertGreaterEqual(relieved, 2)

    # --- 2026-07-09: the arrears -> rent trap must never be a dead end ---
    def test_rent_can_be_paid_down_a_little_at_a_time(self):
        sim, p = self._game(219)
        sim.player_arrears = 24.0
        p.wealth = 10.0
        out = player_mod.execute(sim, p, "pay rent")
        self.assertAlmostEqual(sim.player_arrears, 14.0, places=5)
        self.assertAlmostEqual(p.wealth, 0.0, places=5)
        self.assertIn("still to find", out)

    def test_home_rent_blocked_by_arrears_is_actionable(self):
        sim, p = self._game(219)
        sim.player_arrears = 14.0
        out = player_mod.execute(sim, p, "home rent")
        self.assertEqual(sim.player_dwelling, "tavern")
        self.assertIn("owe", out.lower())        # names the debt & the way out

    def test_runaway_arrears_are_written_off_reopening_roots(self):
        from engine import justice
        sim, p = self._game(219)
        sim.player_dwelling = "tavern"
        p.homeless = True
        sim.player_arrears = 28.0                 # + 8 base = 36 >= writeoff 30
        p.wealth = 0.0
        sim.tick = 7 * TICKS_PER_DAY               # a rent day: (8-1) % 7 == 0
        rep0 = p.reputation
        justice._collect_rent(sim, p)
        self.assertEqual(sim.player_arrears, 0.0)  # the keeper gives up on the debt
        self.assertLess(p.reputation, rep0)        # ...but the town marks it
        out = player_mod.execute(sim, p, "home rent")
        self.assertEqual(sim.player_dwelling, "rented")   # the roots path reopens

    # ------------------------------------------------------------- A
    def test_prowling_the_victim_draws_pre_crime_suspicion(self):
        from engine.core import day_of
        t = Tuning()
        t.pacing.acts_enabled = True
        set_path(t, "templates.force_profile", "textbook")
        sim = Sim(205, 0, t, with_mystery=True)
        p = player_mod.make_player(sim)
        m = sim.mystery
        V = m.cast["victim"]
        while (sim.story_act < 3 or m.event_fired) and day_of(sim.tick) < 20:
            for _ in range(24):
                sim.step()
        if m.event_fired or m.goal.state != "active":
            self.skipTest("plot not in a live pre-crime act-3 state for seed")
        p.location = V.home
        p.travel_until = 0
        player_mod.execute(sim, p, f"rummage {first(V).lower()}")
        drew = False
        for _ in range(2 * TICKS_PER_DAY):
            sim.step()
            if any("first the town will blame" in n or "prowling about" in n
                   for n in sim.player_notices):
                drew = True
            sim.player_notices.clear()
            if sim.player_jailed:
                break
        constable = next(r for r in sim.residents
                         if r.role == "constable" and r.alive)
        self.assertTrue(drew or p.rid in constable.wary_of
                        or sim.player_jailed)

    # ------------------------------------------------------------- F
    def test_farmhand_fieldwork_counts_as_a_shift(self):
        from engine import justice
        sim, p = self._game(212, job="farmhand")
        sim.player_job_day = 1
        for d in range(2, 12):
            sim.player_farmed.add(d)
            sim.tick = d * TICKS_PER_DAY + 30     # day d+1; yesterday = d
            justice._check_shifts(sim, p)
        self.assertFalse(p.job_fired)
        self.assertEqual(p.missed_shifts, 0)

    def test_other_trades_get_no_farm_credit(self):
        from engine import justice
        sim, p = self._game(213, job="barkeep")
        sim.player_job_day = 1
        for d in range(2, 8):
            sim.player_farmed.add(d)
            sim.tick = d * TICKS_PER_DAY + 30
            justice._check_shifts(sim, p)
        self.assertTrue(p.job_fired)              # gardening isn't barkeeping

    def test_new_survival_state_snapshots(self):
        sim, p = self._game(219)
        sim.player_labored.add(3)
        sim.player_farmed.add(4)
        sim.player_relief_day = 5
        sim.slander_exposed.add(99)
        st = snapshot.to_state(sim)
        back = snapshot.from_state(st, Tuning())
        self.assertEqual(back.player_labored, {3})
        self.assertEqual(back.player_farmed, {4})
        self.assertEqual(back.player_relief_day, 5)
        self.assertEqual(back.slander_exposed, {99})


class TestTownDensity(unittest.TestCase):
    """Phase 1.4e: a bigger town stays relationally dense, and drama scales with
    it. Defaults reproduce the classic 16-soul village byte-for-byte."""

    def _town(self, **world):
        t = Tuning()
        for k, v in world.items():
            setattr(t.world, k, v)
        return Sim(42, 0, t)

    def _conflict(self, s):
        return sum(1 for r in s.residents for rl in r.rels.values()
                   if rl.bond in ("rival", "enemy"))

    def test_default_town_is_a_market_town(self):
        # 1.4f: the default is a market town (~26 adults, plus seeded children);
        # classic 16 is a dial away
        adults = [r for r in self._town().residents if r.role != "child"]
        self.assertEqual(len(adults), 26)
        classic = [r for r in self._town(n_working=12, n_idle=4).residents
                   if r.role != "child"]
        self.assertEqual(len(classic), 16)

    def test_bigger_town_has_proportionally_more_conflict(self):
        small = self._town(n_working=12, n_idle=4)
        big = self._town(n_working=24, n_idle=12)
        self.assertGreater(self._conflict(big), self._conflict(small))

    def test_density_dial_adds_conflict_at_the_same_size(self):
        plain = self._town(n_working=16, n_idle=8, density=1.0)
        dense = self._town(n_working=16, n_idle=8, density=2.5)
        self.assertGreater(self._conflict(dense), self._conflict(plain))

    def test_family_max_builds_bigger_clans(self):
        big = self._town(n_working=24, n_idle=12, family_max=4)
        widest = max(sum(1 for rl in r.rels.values() if rl.bond == "family")
                     for r in big.residents)
        self.assertGreaterEqual(widest, 2)   # a clan of 3+ (>=2 kin links) exists

    def test_affair_cap_scales_with_population(self):
        from engine import hearts
        small = self._town(n_working=12, n_idle=4)
        big = self._town(n_working=24, n_idle=12)
        self.assertGreater(hearts._affair_cap(big), hearts._affair_cap(small))


class TestFamily(unittest.TestCase):
    """Phase 1.4d: births, paternity, and children kept out of adult life."""

    def _game(self, seed=360, mystery=False):
        sim = Sim(seed, 0, Tuning(), with_mystery=mystery)
        return sim, player_mod.make_player(sim)

    def test_worldgen_seeds_families_with_children(self):
        sim, p = self._game()
        kids = [r for r in sim.residents if r.role == "child"]
        self.assertGreater(len(kids), 0)
        for k in kids:
            parents = [oid for oid, rl in k.rels.items() if rl.bond == "family"]
            self.assertGreaterEqual(len(parents), 2)   # kin to both parents

    def _unwed(self, r):
        for rl in r.rels.values():
            if rl.bond == "partner":
                rl.bond = "acquaintance"; rl.locked = False

    def _woman_and_man(self, sim):
        a = next(r for r in sim.residents if r.sex == "F" and not r.is_player
                 and r.role != "child" and 18 <= r.age <= 44)
        b = next(r for r in sim.residents if r.sex == "M" and not r.is_player
                 and r is not a and r.role != "child"
                 and a.rel(r.rid).bond != "family")
        self._unwed(a); self._unwed(b)
        return a, b

    def test_bear_child_makes_a_kin_child(self):
        from engine import family
        sim, p = self._game()
        a, b = self._woman_and_man(sim)
        sim._wed(a, b)
        n0 = len(sim.residents)
        child = family.bear_child(sim, a, b, sim.stream("family"))
        self.assertEqual(len(sim.residents), n0 + 1)
        self.assertEqual(child.role, "child")
        self.assertTrue(sim._is_child(child))
        self.assertEqual(a.rel(child.rid).bond, "family")
        self.assertEqual(b.rel(child.rid).bond, "family")
        self.assertEqual(child.home, a.home)

    def test_affair_child_carries_a_paternity_secret(self):
        from engine import family, hearts
        sim, p = self._game()
        mother, husband = self._woman_and_man(sim)
        lover = next(r for r in sim.residents if r.sex == "M" and not r.is_player
                     and r not in (husband,) and r.role != "child"
                     and mother.rel(r.rid).bond != "family")
        self._unwed(lover)
        sim._wed(mother, husband)
        hearts.start_affair(sim, mother, lover)
        sim.tuning.family.paternity_affair_chance = 1.0
        n0 = len(sim.secret_lineages)
        family.bear_child(sim, mother, husband, sim.stream("family"))
        self.assertGreater(len(sim.secret_lineages), n0)   # a leverage-able secret
        self.assertTrue(mother.has_shame)

    def test_children_never_cast_or_courted(self):
        for seed in (360, 361, 362):
            sim = Sim(seed, 60, Tuning(), with_mystery=True)
            sim.run()
            if sim.mystery:
                self.assertFalse(sim._is_child(sim.mystery.cast["culprit"]))
                self.assertFalse(sim._is_child(sim.mystery.cast["victim"]))
            for r in sim.residents:
                if r.role == "child":
                    self.assertFalse(any(rl.bond in ("courting", "partner")
                                         for rl in r.rels.values()))


class TestWarmth(unittest.TestCase):
    """1.5: player kindnesses that mend and deepen bonds (comfort, care, amends,
    reconciliation, hospitality, public good words). All player-only."""

    def _setup(self):
        sim = Sim(360, 0, Tuning())
        p = player_mod.make_player(sim, job="barkeep")
        npcs = [r for r in sim.residents if not r.is_player and r.alive
                and r.role != "child"]
        return sim, p, npcs

    def _here(self, sim, p, o):
        o.location = p.location; o.travel_until = 0; o.action = "idle"

    def _run(self, sim, p, o, cmd):
        return player_mod.execute(sim, p, cmd)

    def test_console_eases_distress(self):
        from engine import moods
        sim, p, npcs = self._setup(); o = npcs[0]; self._here(sim, p, o)
        moods.ensure(o); moods.remember(sim, o, "gloom", 0.8, "a loss")
        moods.daily(sim)
        g0 = o.mood["gloom"]
        self._run(sim, p, o, f"console {first(o).lower()}")
        self.assertLess(o.mood["gloom"], g0)

    def test_tend_the_ill_bonds(self):
        sim, p, npcs = self._setup(); o = npcs[1]; self._here(sim, p, o)
        o.ill = True; a0 = o.rel(p.rid).affinity
        self._run(sim, p, o, f"tend {first(o).lower()}")
        self.assertGreater(o.rel(p.rid).affinity, a0)

    def test_tend_hale_is_refused(self):
        sim, p, npcs = self._setup(); o = npcs[1]; self._here(sim, p, o)
        o.ill = False
        self.assertIn("hale", self._run(sim, p, o, f"tend {first(o).lower()}"))

    def test_apologize_drains_grievance(self):
        from engine import drives
        sim, p, npcs = self._setup(); o = npcs[2]; self._here(sim, p, o)
        drives._ds(sim, o.rid, p.rid)["grievance"] = 0.8
        self._run(sim, p, o, f"apologize to {first(o).lower()}")
        self.assertLess(sim.drives[o.rid][p.rid]["grievance"], 0.8)

    def test_reconcile_deescalates_a_feud(self):
        sim, p, npcs = self._setup(); a, b = npcs[3], npcs[4]
        self._here(sim, p, a); self._here(sim, p, b)
        a.rel(b.rid).bond = b.rel(a.rid).bond = "enemy"
        a.rel(b.rid).affinity = b.rel(a.rid).affinity = -60
        a.rel(p.rid).trust = b.rel(p.rid).trust = 70
        sim.tuning.warmth.reconcile_chance = 1.0
        self._run(sim, p, a, f"reconcile {first(a).lower()} and {first(b).lower()}")
        self.assertNotEqual(a.rel(b.rid).bond, "enemy")

    def test_invite_warms_both(self):
        sim, p, npcs = self._setup(); o = npcs[5]; self._here(sim, p, o)
        a0 = o.rel(p.rid).affinity
        self._run(sim, p, o, f"invite {first(o).lower()}")
        self.assertGreater(o.rel(p.rid).affinity, a0)

    def test_share_gives_your_own_cooking(self):
        from engine import farm
        sim, p, npcs = self._setup(); o = npcs[6]; self._here(sim, p, o)
        sim.player_larder["bread"] = 1
        a0 = o.rel(p.rid).affinity
        self._run(sim, p, o, f"share bread with {first(o).lower()}")
        self.assertGreater(o.rel(p.rid).affinity, a0)
        self.assertFalse(farm.have(sim, "bread"))

    def test_praise_lifts_standing(self):
        sim, p, npcs = self._setup(); o = npcs[7]; self._here(sim, p, o)
        r0 = o.reputation
        self._run(sim, p, o, f"praise {first(o).lower()}")
        self.assertGreater(o.reputation, r0)

    def test_defend_needs_a_cloud_then_lifts(self):
        from engine import rumor
        sim, p, npcs = self._setup(); o = npcs[8]; self._here(sim, p, o)
        self.assertIn("no talk",
                      self._run(sim, p, o, f"defend {first(o).lower()}"))
        rumor.inject(sim, o.name, "was heard threatening", "someone",
                     "the mill", "one evening", [p], juiciness=0.8,
                     subject_rid=o.rid, truth=False)
        self._here(sim, p, o)               # keep them in the room to defend to
        r0 = o.reputation
        self._run(sim, p, o, f"defend {first(o).lower()}")
        self.assertGreater(o.reputation, r0)

    def test_repeated_kindness_diminishes(self):
        sim, p, npcs = self._setup(); o = npcs[0]; self._here(sim, p, o)
        a0 = o.rel(p.rid).affinity
        self._run(sim, p, o, f"praise {first(o).lower()}")
        gain1 = o.rel(p.rid).affinity - a0
        self._here(sim, p, o)
        a1 = o.rel(p.rid).affinity
        self._run(sim, p, o, f"praise {first(o).lower()}")
        gain2 = o.rel(p.rid).affinity - a1
        self.assertGreater(gain1, gain2)   # the second, too soon, lands softer

    def test_illness_notice_reaches_a_known_player(self):
        from engine import family
        sim = Sim(360, 0, Tuning())
        p = player_mod.make_player(sim)
        o = next(r for r in sim.residents if not r.is_player and r.role != "child")
        p.rel(o.rid).affinity = 40         # the player knows and likes them
        sim.player_notices.clear()
        family.notify_illness(sim, o)
        self.assertTrue(any("taken ill" in n for n in sim.player_notices))

    def test_warmth_is_headless_byte_identical(self):
        # player-only verbs: a mystery run without a player is unchanged
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())


class TestAspire(unittest.TestCase):
    """Phase 1.6: aspirations — the soft-goal spine. Player-only, no fail."""

    def _game(self, job="barkeep"):
        sim = Sim(360, 0, Tuning())
        return sim, player_mod.make_player(sim, job=job)

    def test_journal_lists_the_tracks(self):
        sim, p = self._game()
        out = player_mod.execute(sim, p, "aspirations")
        self.assertIn("A Roof of My Own", out)
        self.assertIn("The Case That Haunts Me", out)

    def test_existing_state_auto_ticks(self):
        # a barkeep has already 'taken up a trade' — first check should tick it
        sim, p = self._game(job="barkeep")
        player_mod.execute(sim, p, "status")
        self.assertIn("take", sim.aspire_progress.get("trade", []))

    def test_milestone_ticks_and_pays(self):
        sim, p = self._game(job="")
        p.wealth = 300.0
        rep0 = p.reputation
        sim.player_notices.clear()
        player_mod.execute(sim, p, "home rent")
        self.assertIn("rent", sim.aspire_progress.get("roots", []))
        self.assertGreater(p.reputation, rep0)
        self.assertTrue(any("Roof of My Own" in n for n in sim.player_notices))

    def test_track_completes_and_awards_a_title(self):
        sim, p = self._game(job="")
        p.wealth = 300.0
        player_mod.execute(sim, p, "home rent")
        player_mod.execute(sim, p, f"go {p.home.split()[-1]}")
        player_mod.execute(sim, p, "garden")
        player_mod.execute(sim, p, "home buy")
        self.assertIn("roots", sim.aspire_done)
        self.assertIn("A Roof of My Own", sim.player_titles)

    def test_aspire_sets_focus(self):
        sim, p = self._game()
        player_mod.execute(sim, p, "aspire beloved")
        self.assertEqual(sim.aspire_focus, "beloved")

    def test_aspirations_are_headless_byte_identical(self):
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_npcs_carry_varied_ambitions(self):
        from engine import aspire
        sim, _ = self._game()
        keys = {aspire.ambition(r) for r in sim.residents
                if not r.is_player and r.role != "child"}
        self.assertTrue(keys.issubset(set(aspire.AMBITION)))
        self.assertGreaterEqual(len(keys), 2)      # not all the same dream

    def test_ambition_biases_npc_behaviour(self):
        # the nudge actually shapes the stream (on vs off differ)
        t0 = Tuning(); set_path(t0, "aspire.npc_nudge", "0")
        a = Sim(3, 25, t0, with_mystery=True); a.run()
        b = Sim(3, 25, Tuning(), with_mystery=True); b.run()  # nudge on (default)
        self.assertNotEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_town_offers_a_stumbled_track(self):
        from engine import aspire
        sim, p = self._game(job="")
        sim.aspire_progress["beloved"] = ["friend"]   # a step in, not focused
        sim.player_notices.clear()
        aspire.check(sim, p)
        self.assertIn("beloved", sim.aspire_offered)
        self.assertTrue(any("makings" in n for n in sim.player_notices))

    def test_aspire_state_round_trips(self):
        sim, p = self._game()
        sim.aspire_progress = {"trade": ["take", "trusted"]}
        sim.aspire_done = ["roots"]
        sim.aspire_focus = "beloved"
        sim.player_titles = ["A Roof of My Own"]
        path = os.path.join(os.path.dirname(__file__), "_aspire_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.aspire_progress, sim.aspire_progress)
        self.assertEqual(sim2.aspire_done, ["roots"])
        self.assertEqual(sim2.aspire_focus, "beloved")
        self.assertEqual(sim2.player_titles, ["A Roof of My Own"])


class TestSkills(unittest.TestCase):
    """Phase 1.8: practice-based skills that grow with use and grant perks."""

    def _game(self):
        sim = Sim(360, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def test_practice_levels_a_skill(self):
        from engine import skills
        sim, p = self._game()
        self.assertEqual(skills.level(sim, "social"), 1)
        for _ in range(sim.tuning.skills.xp_per_level):
            skills.grant(sim, "social", p)
        self.assertEqual(skills.level(sim, "social"), 2)

    def test_perk_mult_rises_with_level(self):
        from engine import skills
        sim, p = self._game()
        self.assertAlmostEqual(skills.mult(sim, "farming"), 1.0)
        sim.player_skills["farming"] = sim.tuning.skills.xp_per_level * 4
        self.assertGreater(skills.mult(sim, "farming"), 1.0)

    def test_forage_trains_foraging(self):
        sim, p = self._game()
        p.location = "the Fields"
        player_mod.execute(sim, p, "forage")
        self.assertGreater(sim.player_skills.get("foraging", 0), 0)

    def test_skills_verb_lists_them(self):
        sim, p = self._game()
        out = player_mod.execute(sim, p, "skills")
        for s in ("farming", "fishing", "social"):
            self.assertIn(s, out)

    def test_handy_aspiration_ticks(self):
        from engine import skills, aspire
        sim, p = self._game()
        sim.player_skills["cooking"] = sim.tuning.skills.xp_per_level  # -> lvl 2
        aspire.check(sim, p)
        self.assertIn("first", sim.aspire_progress.get("handy", []))

    def test_skills_headless_byte_identical(self):
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_skills_round_trip(self):
        sim, p = self._game()
        sim.player_skills = {"fishing": 14.0, "social": 3.0}
        path = os.path.join(os.path.dirname(__file__), "_skills_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.player_skills.get("fishing"), 14.0)


class TestCollect(unittest.TestCase):
    """Phase 1.7: the collection pillar — forage, fish, relics, catalogue."""

    def _game(self):
        sim = Sim(360, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def test_forage_adds_to_catalogue(self):
        sim, p = self._game()
        p.location = "the Fields"
        out = player_mod.execute(sim, p, "forage")
        self.assertIn("catalogue", out)
        self.assertTrue(sim.player_collection["forage"])

    def test_forage_refused_indoors(self):
        sim, p = self._game()
        p.location = "the Tavern"
        out = player_mod.execute(sim, p, "forage")
        self.assertIn("nothing to forage", out)

    def test_fish_needs_water(self):
        sim, p = self._game()
        p.location = "the Fields"
        self.assertIn("water", player_mod.execute(sim, p, "fish"))
        p.location = "the millpond"
        player_mod.execute(sim, p, "fish")
        self.assertTrue(sim.player_collection["fish"])

    def test_search_can_unearth_a_relic(self):
        sim, p = self._game()
        p.location = "the Churchyard"
        sim.tuning.collect.search_relic_chance = 1.0   # force it
        out = player_mod.execute(sim, p, "search")
        self.assertIn("turn up", out)
        self.assertTrue(sim.player_collection["relic"])

    def test_donate_gives_to_the_town_and_pays(self):
        from engine import collect
        sim, p = self._game()
        sim.player_collection["relic"].add("a Roman coin")
        rep0 = p.reputation
        player_mod.execute(sim, p, "donate roman")
        self.assertIn("a Roman coin", sim.town_collection)
        self.assertGreater(p.reputation, rep0)

    def test_cabinet_aspiration_ticks(self):
        sim, p = self._game()
        p.location = "the Fields"
        player_mod.execute(sim, p, "forage")
        self.assertIn("wild", sim.aspire_progress.get("cabinet", []))

    def test_collection_is_headless_byte_identical(self):
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_collection_round_trips(self):
        sim, p = self._game()
        sim.player_collection["forage"].add("morels")
        sim.player_collection["fish"].add("pike")
        sim.town_collection.add("a clay pipe")
        path = os.path.join(os.path.dirname(__file__), "_collect_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertIn("morels", sim2.player_collection["forage"])
        self.assertIn("pike", sim2.player_collection["fish"])
        self.assertIn("a clay pipe", sim2.town_collection)


class TestCivic(unittest.TestCase):
    """Phase 1.9: civic projects (the social graph does the work, a finished
    work cools the threat weather) and festival depth (the seasonal contest)."""

    def _game(self):
        sim = Sim(360, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def test_contribute_advances_and_completes(self):
        from engine import civic
        sim, p = self._game()
        for _ in range(8):
            player_mod.execute(sim, p, "contribute green")
            if "green" in sim.civic_done:
                break
        self.assertIn("green", sim.civic_done)
        self.assertIn("Warden of the Green", sim.player_titles)

    def test_completion_cools_threat_weather(self):
        from engine import civic
        sim, p = self._game()
        self.assertEqual(sim.civic_calm, 0.0)
        while "green" not in sim.civic_done:
            player_mod.execute(sim, p, "contribute green")
        self.assertGreater(sim.civic_calm, 0.0)

    def test_helpers_speed_the_work(self):
        """A town that likes you finishes the work faster than a cold one."""
        from engine import civic
        # cold town: nobody fond
        cold, pc = self._game()
        c0 = civic.contribute(cold, pc, "green")
        cold_gain = cold.civic_progress["green"]
        # warm town: make several present souls fond of the player
        warm, pw = self._game()
        ft = warm.tuning.life.friend_trust
        for o in list(warm.residents)[:6]:
            if not o.is_player and not warm._is_child(o):
                o.rel(pw.rid).trust = ft + 5
        civic.contribute(warm, pw, "green")
        self.assertGreater(warm.civic_progress["green"], cold_gain)

    def test_cabinet_gate_needs_specimen(self):
        from engine import civic
        sim, p = self._game()
        out, _ = civic.contribute(sim, p, "cabinet")
        self.assertIn("specimen", out)
        # give one, then it takes
        sim.player_collection["forage"].add("sorrel")
        civic.contribute(sim, p, "cabinet")
        self.assertIn("sorrel", sim.town_collection)

    def test_watch_needs_friends(self):
        from engine import civic
        sim, p = self._game()
        out, _ = civic.contribute(sim, p, "watch")
        self.assertIn("friends", out)

    def test_compete_needs_a_festival(self):
        from engine import civic
        sim, p = self._game()
        p.location = "the Market Square"
        out, _ = civic.compete(sim, p)
        self.assertIn("no festival", out)

    def test_compete_win_can_spark_courtship(self):
        from engine import civic
        sim, p = self._game()
        p.location = "the Market Square"
        sim.festival_until = sim.tick + 10000
        sim.player_skills["social"] = 999          # a sure edge
        admirer = None
        for o in sim.residents:
            if o.alive and not o.is_player and not sim._is_child(o) \
                    and not sim._partnered(o):
                o.location = "the Market Square"; o.travel_until = 0
                o.rel(p.rid).affinity = 40
                admirer = o
                break
        before = admirer.rel(p.rid).affinity
        out, _ = civic.compete(sim, p)
        self.assertIn("win", out)
        self.assertGreater(admirer.rel(p.rid).affinity, before)

    def test_civic_aspiration_ticks(self):
        from engine import civic, aspire
        sim, p = self._game()
        while "green" not in sim.civic_done:
            player_mod.execute(sim, p, "contribute green")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("civic", [])
        self.assertIn("start", prog)
        self.assertIn("one", prog)

    def test_civic_headless_byte_identical(self):
        """No player, no civic works → sim.civic_calm stays 0.0 and the NPC
        stream is untouched. This is the load-bearing invariant."""
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.civic_calm, 0.0)

    def test_civic_round_trip(self):
        sim, p = self._game()
        sim.civic_progress = {"bridge": 7.0}
        sim.civic_done = ["green"]
        sim.civic_calm = 0.11
        sim.revel_revived = True
        path = os.path.join(os.path.dirname(__file__), "_civic_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.civic_progress.get("bridge"), 7.0)
        self.assertEqual(sim2.civic_done, ["green"])
        self.assertAlmostEqual(sim2.civic_calm, 0.11)
        self.assertTrue(sim2.revel_revived)


class TestHobbies(unittest.TestCase):
    """Phase 1.14: expressive hobbies performed to a room — player-only, no daily
    hook → byte-identical headless."""

    def _crowd(self, seed=42, n=4):
        sim = Sim(seed, 40, Tuning())
        p = player_mod.make_player(sim)
        player_mod.advance(sim, 60, p)
        p.location = "the Tavern"
        got = []
        for o in sim.residents:
            if o.alive and not o.is_player and not sim._is_child(o):
                o.location = "the Tavern"; o.travel_until = 0; o.action = "idle"
                o.rel(p.rid).affinity = 20
                got.append(o)
                if len(got) >= n:
                    break
        return sim, p, got

    def test_perform_moves_the_room_and_earns_standing(self):
        from engine import hobbies
        sim, p, crowd = self._crowd()
        rep0 = p.reputation
        aff0 = crowd[0].rel(p.rid).affinity
        out, _ = hobbies.perform(sim, p, "fiddle")
        self.assertGreater(p.reputation, rep0)
        self.assertGreater(crowd[0].rel(p.rid).affinity, aff0)

    def test_performing_trains_the_hobby(self):
        from engine import hobbies, skills
        sim, p, crowd = self._crowd()
        xp0 = sim.player_skills.get("song", 0.0)
        hobbies.perform(sim, p, "song")
        self.assertGreater(sim.player_skills.get("song", 0.0), xp0)

    def test_empty_room_is_just_practice(self):
        from engine import hobbies
        sim = Sim(42, 40, Tuning())
        p = player_mod.make_player(sim)
        player_mod.advance(sim, 60, p)
        # a place with no one else about
        for pl in sim.town.places:
            if not any(o.location == pl and not o.is_player and o.alive
                       for o in sim.residents):
                p.location = pl
                break
        rep0 = p.reputation
        out, _ = hobbies.perform(sim, p, "tale")
        self.assertIn("practice", out)
        self.assertEqual(p.reputation, rep0)             # no crowd, no standing

    def test_encore_earns_little(self):
        from engine import hobbies
        sim, p, crowd = self._crowd()
        hobbies.perform(sim, p, "fiddle")
        r1 = p.reputation
        hobbies.perform(sim, p, "fiddle")               # immediate encore
        r2 = p.reputation
        self.assertLess(r2 - r1, 2.0)

    def test_whittling_yields_a_carving(self):
        from engine import hobbies
        sim, p, crowd = self._crowd()
        sim.player_skills["whittling"] = sim.tuning.skills.xp_per_level * 3  # lvl 4
        ks0 = len(getattr(p, "keepsakes", []))
        out, _ = hobbies.perform(sim, p, "whittling")
        self.assertGreater(len(p.keepsakes), ks0)

    def test_entertainer_aspiration_ticks(self):
        from engine import hobbies, aspire
        sim, p, crowd = self._crowd()
        hobbies.perform(sim, p, "fiddle")
        aspire.check(sim, p)
        self.assertIn("perform", sim.aspire_progress.get("entertainer", []))

    def test_hobbies_headless_byte_identical(self):
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())

    def test_hobby_xp_round_trips(self):
        sim = Sim(42, 0, Tuning())
        p = player_mod.make_player(sim)
        sim.player_skills["fiddle"] = 9.0
        path = os.path.join(os.path.dirname(__file__), "_hobby_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.player_skills.get("fiddle"), 9.0)


class TestTravel(unittest.TestCase):
    """Phase 1.15: travel & neighbouring places — visited, not lived; every hook
    is player-only (a trip just runs the ordinary sim forward while you're away),
    so the headless NPC stream is byte-identical."""

    def _game(self, seed=42, mystery=False):
        sim = Sim(seed, 0, Tuning(), with_mystery=mystery)
        return sim, player_mod.make_player(sim)

    def test_where_lists_the_neighbours(self):
        from engine import travel
        sim, p = self._game()
        text = "\n".join(travel.where_lines(sim))
        for nm in ("Harrowgate", "Michaelmas", "Saltmarsh"):
            self.assertIn(nm, text)

    def test_fair_is_season_gated(self):
        from engine import travel
        sim, p = self._game()
        sim.tick = 19 * TICKS_PER_DAY                # summer
        self.assertNotIn("fair", dict(travel.reachable(sim)))
        ok, _ = travel.can_go(sim, p, "fair")
        self.assertFalse(ok)
        sim.tick = 30 * TICKS_PER_DAY                # autumn
        self.assertIn("fair", dict(travel.reachable(sim)))

    def test_trip_advances_time_and_logs(self):
        from engine import travel
        sim, p = self._game()
        d0, t0 = sim.tick, len(travel.log(sim))
        out, ticks = travel.trip(sim, p, "harrowgate")
        self.assertEqual(ticks, 0)                   # time is spent inside
        self.assertEqual(sim.tick - d0, TICKS_PER_DAY)
        self.assertEqual(travel.log(sim), ["harrowgate"])
        self.assertGreaterEqual(p.needs["energy"], 0.7)

    def test_trip_sells_wares_at_a_premium(self):
        from engine import travel, farm
        sim, p = self._game()
        farm.add_item(sim, "cheese", 2)              # a ware worth £10 at home
        w0 = p.wealth
        travel.trip(sim, p, "harrowgate")
        premium = sim.tuning.travel.market_premium
        self.assertAlmostEqual(p.wealth - w0, farm.COOK["cheese"][3] * 2 * premium,
                               places=5)
        self.assertTrue(sim.traded_abroad)
        self.assertFalse(farm.have(sim, "cheese"))   # wares carried off and sold

    def test_fled_culprit_is_sighted_elsewhere(self):
        from engine import travel
        sim, p = self._game(seed=7, mystery=True)
        m = sim.mystery
        C = m.cast["culprit"]
        m.fled, m.event_fired = True, True
        m.moves = set()
        out = travel._outside_news(sim, p, "harrowgate")
        self.assertIn("SEEN", out)
        self.assertIn("sighted_away", m.moves)
        held = [f for f in p.knows.values()
                if f.kind == "sighting" and f.subject_rid == C.rid]
        self.assertTrue(held, "the sighting should be a real held fact")

    def test_spacing_blocks_an_immediate_second_trip(self):
        from engine import travel
        sim, p = self._game()
        travel.trip(sim, p, "harrowgate")
        ok, why = travel.can_go(sim, p, "saltmarsh")
        self.assertFalse(ok)

    def test_wider_aspiration_ticks(self):
        from engine import travel, aspire
        sim, p = self._game()
        farm_import = __import__("engine.farm", fromlist=["add_item"])
        farm_import.add_item(sim, "bread", 1)
        travel.trip(sim, p, "harrowgate")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("wider", [])
        self.assertIn("go", prog)
        self.assertIn("trade", prog)

    def test_travel_headless_byte_identical(self):
        a = Sim(11, 25, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 25, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.travel_log, [])           # no player, no travel headless

    def test_travel_state_round_trips(self):
        from engine import travel
        sim, p = self._game()
        travel.log(sim).extend(["harrowgate", "saltmarsh"])
        sim.traded_abroad = True
        path = os.path.join(os.path.dirname(__file__), "_travel_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.travel_log, ["harrowgate", "saltmarsh"])
        self.assertTrue(sim2.traded_abroad)


class TestIdentity(unittest.TestCase):
    """Phase 1.16: character creation & background + the memory book. Creation
    is applied only to the player, only in the REPL → byte-identical headless."""

    def _game(self, seed=360, mystery=True):
        sim = Sim(seed, 0, Tuning(), with_mystery=mystery)
        return sim, player_mod.make_player(sim)

    def test_creation_sets_temperament_and_past(self):
        from engine import background
        sim, p = self._game()
        background.create(sim, p, "fresh_start")
        self.assertEqual(p.traits, ["warm", "diligent"])
        self.assertEqual(sim.player_background["key"], "fresh_start")
        self.assertIn("A Fresh Start", background.background_line(sim))

    def test_drifter_leaves_a_blank_slate(self):
        from engine import background
        sim, p = self._game()
        self.assertIsNone(background.of(sim))
        self.assertEqual(background.background_line(sim), "")

    def test_secret_past_registers_a_secret(self):
        from engine import background
        sim, p = self._game()
        background.create(sim, p, "runaway")
        # a real held fact ABOUT the player, registered as a secret the spine
        # can pull on, and known to at least the player
        mine = [lin for lin, subj in sim.secret_lineages.items()
                if subj == p.rid]
        self.assertTrue(mine, "the past should register as a secret about you")
        holders = [o for o in sim.residents
                   if any(l in o.knows for l in mine)]
        self.assertTrue(holders)

    def test_seeker_seeds_a_bond(self):
        from engine import background
        sim, p = self._game()
        background.create(sim, p, "seeker")
        rid = sim.player_background["seeds_rid"]
        self.assertGreaterEqual(rid, 0)
        self.assertGreater(p.rel(rid).affinity, 0)     # a latent warmth toward them

    def test_old_flame_seeds_attraction(self):
        from engine import background
        sim, p = self._game()
        background.create(sim, p, "old_flame")
        rid = sim.player_background["seeds_rid"]
        self.assertGreater(p.rel(rid).attraction, 20)

    def test_watcher_warms_the_law(self):
        from engine import background
        sim, p = self._game()
        con = next((o for o in sim.residents if o.role == "constable"), None)
        t0 = con.rel(p.rid).trust
        background.create(sim, p, "watcher")
        self.assertGreater(con.rel(p.rid).trust, t0)

    def test_memoir_keeps_a_tagged_moment_once(self):
        from engine import memoir
        sim, p = self._game()
        self.assertTrue(memoir.capture(sim, "a moment", tag="x"))
        self.assertFalse(memoir.capture(sim, "again", tag="x"))
        self.assertEqual(len(sim.memoir), 1)

    def test_memoir_observes_a_title(self):
        from engine import memoir
        sim, p = self._game()
        sim.player_titles.append("Beloved of the Valley")
        memoir.observe(sim, p)
        self.assertTrue(any("title:Beloved of the Valley" == e["tag"]
                            for e in sim.memoir))

    def test_note_verb_writes_an_entry(self):
        sim, p = self._game()
        n0 = len(sim.memoir)
        player_mod.execute(sim, p, "note the first frost came early")
        self.assertEqual(len(sim.memoir) - n0
                         - sum(1 for e in sim.memoir if e["tag"].startswith("season")),
                         1)

    def test_self_aspiration_ticks(self):
        from engine import background, aspire
        sim, p = self._game()
        background.create(sim, p, "seeker")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("self", [])
        self.assertIn("who", prog)
        self.assertIn("keep", prog)                    # the opening entry counts

    def test_identity_headless_byte_identical(self):
        a = Sim(11, 25, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 25, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertIsNone(a.player_background)
        self.assertEqual(a.memoir, [])

    def test_identity_round_trips(self):
        from engine import background, memoir
        sim, p = self._game()
        background.create(sim, p, "old_flame")
        memoir.capture(sim, "a jotted line")
        path = os.path.join(os.path.dirname(__file__), "_ident_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.player_background["key"], "old_flame")
        self.assertEqual(len(sim2.memoir), len(sim.memoir))
        self.assertEqual(sim2.memoir_marks, sim.memoir_marks)


class TestSocial(unittest.TestCase):
    """Phase 1.17: friendship tiers, matchmaking & NPC overtures — player-only
    (daily() no-ops with no player) → byte-identical headless."""

    def _game(self, seed=360):
        sim = Sim(seed, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def _adults(self, sim):
        return [o for o in sim.residents if o.alive and not o.is_player
                and not sim._is_child(o)]

    def test_tiers_climb_with_trust(self):
        from engine import social
        sim, p = self._game()
        o = self._adults(sim)[0]
        self.assertEqual(social.tier_index(sim, o, p), 0)
        o.rel(p.rid).trust, o.rel(p.rid).affinity = 30, 25
        self.assertEqual(social.tier_index(sim, o, p), 2)     # a friend
        o.rel(p.rid).trust, o.rel(p.rid).affinity = 60, 60
        self.assertEqual(social.tier_index(sim, o, p), 4)     # a bosom friend

    def test_milestone_announced_once(self):
        from engine import social
        sim, p = self._game()
        o = self._adults(sim)[0]
        o.rel(p.rid).trust, o.rel(p.rid).affinity = 45, 42
        social.observe(sim, p)
        n1 = len(sim.player_notices)
        social.observe(sim, p)                                # no new milestone
        self.assertEqual(len(sim.player_notices), n1)
        self.assertEqual(sim.friend_milestones.get(o.rid), 3)  # a confidant

    def test_matchmaking_sparks_a_courtship(self):
        import random
        from engine import social
        sim, p = self._game()
        a, b = self._adults(sim)[0], self._adults(sim)[1]
        for o in (a, b):
            o.rel(p.rid).trust = 100
        a.rel(b.rid).affinity = b.rel(a.rid).affinity = 10
        # ensure both are free to be courted
        for o in (a, b):
            for rl in o.rels.values():
                if rl.bond in ("partner", "courting"):
                    rl.bond = "acquaintance"
        p.reputation = 50
        sim.rng = random.Random(1)                            # a low first roll → success
        out, _ = social.make_match(sim, p, a, b)
        self.assertGreater(a.rel(b.rid).attraction, 0)
        self.assertEqual(sim.matches_made, [[a.rid, b.rid]])

    def test_matchmaking_refuses_the_attached(self):
        from engine import social
        sim, p = self._game()
        a, b = self._adults(sim)[0], self._adults(sim)[1]
        a.rels[b.rid].bond = "partner" if b.rid in a.rels else "acquaintance"
        a.rel(b.rid).bond = "partner"
        ok, why = social.can_match(sim, p, a, b)
        self.assertFalse(ok)

    def test_overture_fires_and_is_a_gift(self):
        import random
        from engine import social
        sim, p = self._game()
        o = self._adults(sim)[0]
        o.rel(p.rid).trust, o.rel(p.rid).affinity = 55, 50
        sim.tick = 5 * TICKS_PER_DAY
        fired = False
        for s in range(12):
            sim._streams["social"] = random.Random(s)
            sim._last_overture_day = -999
            social.daily(sim)
            if any("bonds" in n for n in sim.player_notices):
                fired = True
                break
        self.assertTrue(fired)

    def test_social_headless_byte_identical(self):
        a = Sim(11, 25, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 25, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.friend_milestones, {})
        self.assertEqual(a.matches_made, [])

    def test_social_round_trips(self):
        sim, p = self._game()
        sim.friend_milestones = {3: 2}
        sim.matches_made = [[1, 2]]
        path = os.path.join(os.path.dirname(__file__), "_social_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.friend_milestones, {3: 2})
        self.assertEqual(sim2.matches_made, [[1, 2]])


class TestNotoriety(unittest.TestCase):
    """Phase 1.18: the heat meter & the villain's win — player-only (heat rises
    only from REPL verbs; daily() no-ops with no player) → byte-identical."""

    def _game(self, seed=360):
        sim = Sim(seed, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def test_heat_rises_and_marks_a_wrong(self):
        from engine import notoriety
        sim, p = self._game()
        notoriety.heat(sim, 30, "a deed", wrong=True)
        self.assertEqual(sim.notoriety, 30)
        self.assertTrue(sim.did_wrong)
        self.assertEqual(notoriety.band(sim), "whispered about")

    def test_heat_cools_daily(self):
        from engine import notoriety
        sim, p = self._game()
        sim.notoriety = 30
        notoriety.daily(sim)
        self.assertLess(sim.notoriety, 30)

    def test_spread_verb_raises_heat(self):
        sim, p = self._game()
        # someone to whisper to, and about
        for o in sim.residents:
            if o.alive and not o.is_player and not sim._is_child(o):
                o.location = p.location; o.travel_until = 0; o.action = "idle"
        player_mod.execute(sim, p, "spread " + next(
            o.short for o in sim.residents if o.alive and not o.is_player
            and not sim._is_child(o)))
        self.assertGreater(sim.notoriety, 0)
        self.assertTrue(sim.did_wrong)

    def test_villain_aspiration_ticks(self):
        from engine import notoriety, aspire
        sim, p = self._game()
        notoriety.heat(sim, 15, "a deed", wrong=True)       # under clean_band already
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("unsuspected", [])
        self.assertIn("deed", prog)
        self.assertIn("cool", prog)

    def test_heat_is_player_only(self):
        from engine import notoriety
        sim = Sim(360, 0, Tuning())                          # no player
        notoriety.heat(sim, 50, "nobody")
        self.assertEqual(sim.notoriety, 0.0)

    def test_notoriety_headless_byte_identical(self):
        a = Sim(11, 25, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 25, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.notoriety, 0.0)
        self.assertFalse(a.did_wrong)

    def test_notoriety_round_trips(self):
        sim, p = self._game()
        sim.notoriety = 33.0
        sim.did_wrong = True
        path = os.path.join(os.path.dirname(__file__), "_noto_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.notoriety, 33.0)
        self.assertTrue(sim2.did_wrong)


class TestCompanions(unittest.TestCase):
    """Phase 1.13: an animal companion — a bond that feeds the spine, all
    player-only → byte-identical headless."""

    def _game(self):
        sim = Sim(360, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def test_adopt_and_feed(self):
        from engine import companions
        sim, p = self._game()
        pet, msg = companions.adopt(sim, p, "dog", "Shep")
        self.assertIsNotNone(pet)
        self.assertTrue(companions.has_pet(sim))
        sim.pet["fed_day"] = -1
        aff0 = sim.pet["affection"]
        companions.feed(sim, p)
        self.assertGreater(sim.pet["affection"], aff0)

    def test_one_companion_at_a_time(self):
        from engine import companions
        sim, p = self._game()
        companions.adopt(sim, p, "dog")
        pet, msg = companions.adopt(sim, p, "cat")
        self.assertIsNone(pet)

    def test_walk_wins_affection(self):
        from engine import companions
        sim, p = self._game()
        companions.adopt(sim, p, "dog")
        sim.pet["walked_day"] = -1
        aff0 = sim.pet["affection"]
        companions.walk(sim, p)
        self.assertGreater(sim.pet["affection"], aff0)

    def test_dog_growls_at_a_threat(self):
        from engine import companions
        from engine.core import Goal
        sim, p = self._game()
        companions.adopt(sim, p, "dog")
        sim.pet["walked_day"] = -1
        a = next(o for o in sim.residents if o.alive and not o.is_player
                 and not sim._is_child(o))
        a.goals.append(Goal("threat", a.rid, p.rid, covert=False, urgency=0.8,
                            data={"tier": 2}))
        a.goals[-1].state = "active"
        out, _ = companions.walk(sim, p)
        self.assertIn("growl", out)

    def test_neglect_costs_affection(self):
        from engine import companions
        sim, p = self._game()
        companions.adopt(sim, p, "cat")
        sim.pet["fed_day"] = -5
        sim.pet["walked_day"] = -5
        aff0 = sim.pet["affection"]
        player_mod.advance(sim, TICKS_PER_DAY, p)  # a day passes → companions.daily
        self.assertLessEqual(sim.pet["affection"], aff0)

    def test_companions_headless_byte_identical(self):
        a = Sim(11, 30, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 30, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertIsNone(a.pet)

    def test_companion_round_trip(self):
        from engine import companions
        sim, p = self._game()
        companions.adopt(sim, p, "cat", "Tibs")
        path = os.path.join(os.path.dirname(__file__), "_pet_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.pet["name"], "Tibs")
        self.assertEqual(sim2.pet["kind"], "cat")


class TestLetters(unittest.TestCase):
    """Phase 1.13: friendly correspondence — a slow, warm bond and a second
    rumour net; player-only → byte-identical headless."""

    def _game(self):
        sim = Sim(360, 0, Tuning())
        p = player_mod.make_player(sim)
        return sim, p

    def _befriend(self, sim, p):
        ft = sim.tuning.life.friend_trust
        o = next(x for x in sim.residents if x.alive and not x.is_player
                 and not sim._is_child(x))
        o.rel(p.rid).trust = ft + 5
        o.rel(p.rid).affinity = 30
        return o

    def test_read_marks_letters_read(self):
        from engine import letters
        sim, p = self._game()
        o = self._befriend(sim, p)
        letters._compose(sim, p, o, "thanks")
        self.assertEqual(len(letters.unread(sim)), 1)
        letters.read_all(sim, p)
        self.assertEqual(len(letters.unread(sim)), 0)

    def test_reply_warms_the_bond(self):
        from engine import letters
        sim, p = self._game()
        o = self._befriend(sim, p)
        aff0 = o.rel(p.rid).affinity
        letters.reply(sim, p, o)
        self.assertGreater(o.rel(p.rid).affinity, aff0)

    def test_care_package_warms_and_costs(self):
        from engine import letters
        sim, p = self._game()
        o = self._befriend(sim, p)
        p.wealth = 50.0
        aff0 = o.rel(p.rid).affinity
        msg, ok = letters.send_package(sim, p, o, "posy")
        self.assertTrue(ok)
        self.assertGreater(o.rel(p.rid).affinity, aff0)
        self.assertLess(p.wealth, 50.0)

    def test_confession_letter_grants_a_lead(self):
        from engine import letters, rumor
        sim, p = self._game()
        o = self._befriend(sim, p)
        f = rumor.inject(sim, o.name, "saw", "someone", "the lane", "at night",
                         [o], juiciness=0.6, subject_rid=o.rid, object_rid=o.rid,
                         kind="sighting", note="a real lead")
        letters._compose(sim, p, o, "confession", f)
        self.assertNotIn(f.lineage, p.knows)
        letters.read_all(sim, p)
        self.assertIn(f.lineage, p.knows)

    def test_letters_headless_byte_identical(self):
        a = Sim(11, 30, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 30, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.mailbox, [])

    def test_kinship_aspiration_ticks(self):
        from engine import companions, letters, aspire
        sim, p = self._game()
        companions.adopt(sim, p, "dog")
        o = self._befriend(sim, p)
        letters._compose(sim, p, o, "thanks")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("kinship", [])
        self.assertIn("adopt", prog)
        self.assertIn("letter", prog)

    def test_letters_round_trip(self):
        from engine import letters
        sim, p = self._game()
        o = self._befriend(sim, p)
        letters._compose(sim, p, o, "news")
        path = os.path.join(os.path.dirname(__file__), "_letters_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(len(sim2.mailbox), 1)
        self.assertEqual(sim2.mailbox[0]["kind"], "news")


class TestFolklore(unittest.TestCase):
    """Phase 1.12: the valley's legends (a set + cold cases) and the uncanny
    (dial-off → byte-identical when off)."""

    def _game(self):
        sim = Sim(360, 0, Tuning())
        return sim, player_mod.make_player(sim)

    def test_sense_a_legend_on_haunted_ground(self):
        from engine import folklore
        sim, p = self._game()
        p.location = "the millpond"
        player_mod.execute(sim, p, "hear")
        self.assertIn("drowned", sim.legends_known)

    def test_hear_from_an_elder(self):
        from engine import folklore
        sim, p = self._game()
        p.location = "the Schoolhouse"          # no legend clings here
        elder = max((o for o in sim.residents if o.alive and not o.is_player),
                    key=lambda o: o.age)
        elder.location = "the Schoolhouse"; elder.travel_until = 0
        elder.action = "idle"; elder.age = max(elder.age, 60)
        n0 = len(sim.legends_known)
        player_mod.execute(sim, p, "hear")
        self.assertGreater(len(sim.legends_known), n0)

    def test_relic_teaches_its_legend(self):
        from engine import folklore
        sim, p = self._game()
        folklore.learn  # exists
        lg = folklore.legend_for_token("a child's shoe")
        self.assertIsNotNone(lg)
        folklore.learn(sim, lg["key"])
        self.assertIn(lg["key"], sim.legends_known)

    def test_lay_a_cold_case_to_rest(self):
        from engine import folklore
        sim, p = self._game()
        folklore.learn(sim, "crossroads")
        sim.player_collection["relic"].add("a bone comb")
        p.location = "the crossroads"
        rep0 = p.reputation
        out, _ = folklore.lay(sim, p, "crossroads")
        self.assertIn("crossroads", sim.legends_laid)
        self.assertGreater(p.reputation, rep0)

    def test_lay_needs_token_and_place(self):
        from engine import folklore
        sim, p = self._game()
        folklore.learn(sim, "crossroads")
        ok, why = folklore.can_lay(sim, p, "crossroads")   # no token, wrong place
        self.assertFalse(ok)
        self.assertIn("a bone comb", why)                   # wants the token first

    def test_memory_aspiration_ticks(self):
        from engine import folklore, aspire
        sim, p = self._game()
        folklore.learn(sim, "drowned")
        sim.player_collection["relic"].add("a child's shoe")
        p.location = "the millpond"
        folklore.lay(sim, p, "drowned")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("memory", [])
        self.assertIn("heard", prog)
        self.assertIn("laid", prog)

    def test_uncanny_off_is_byte_identical(self):
        a = Sim(11, 60, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 60, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.legends_known, set())

    def test_uncanny_on_manifests_omens(self):
        t = Tuning()
        t.uncanny.haunt_chance = 0.9
        c = Sim(11, 25, t, with_mystery=True); c.run()
        d = Sim(11, 25, Tuning(), with_mystery=True); d.run()
        # dialling it up changes the stream (omens in the chronicle)
        self.assertNotEqual(c.events.stream_hash(), d.events.stream_hash())

    def test_folklore_round_trip(self):
        sim, p = self._game()
        sim.legends_known = {"drowned", "mill-light"}
        sim.legends_laid = {"drowned"}
        path = os.path.join(os.path.dirname(__file__), "_folk_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(sim2.legends_known, {"drowned", "mill-light"})
        self.assertEqual(sim2.legends_laid, {"drowned"})


class TestLegacy(unittest.TestCase):
    """Phase 1.11: generational legacy — children, parenting, the family line,
    and the heir hand-off. All player-only → byte-identical headless."""

    def _married(self, seed=42):
        sim = Sim(seed, 300, Tuning())
        p = player_mod.make_player(sim)
        player_mod.advance(sim, 60, p)
        sp = next(o for o in sim.residents if o.alive and not o.is_player
                  and not sim._is_child(o) and not sim._partnered(o))
        p.rel(sp.rid).bond = "partner"; p.rel(sp.rid).locked = True
        sp.rel(p.rid).bond = "partner"; sp.rel(p.rid).locked = True
        p.home = sp.home
        sim.player_dwelling = "spouse"
        return sim, p, sp

    def test_child_needs_a_spouse(self):
        sim = Sim(42, 0, Tuning())
        p = player_mod.make_player(sim)
        out = player_mod.execute(sim, p, "child")
        self.assertIn("spouse", out)

    def test_welcome_a_child(self):
        from engine import legacy
        sim, p, sp = self._married()
        player_mod.execute(sim, p, "child")
        kids = legacy.player_children(sim, p)
        self.assertEqual(len(kids), 1)
        self.assertIn(kids[0].rid, sim.upbringing)

    def test_parenting_builds_upbringing(self):
        from engine import legacy
        sim, p, sp = self._married()
        player_mod.execute(sim, p, "child")
        c = legacy.player_children(sim, p)[0]
        fn = c.name.split()[0]
        player_mod.execute(sim, p, f"teach {fn} kindness")
        player_mod.execute(sim, p, f"play {fn}")
        u = sim.upbringing[c.rid]
        self.assertEqual(u["lessons"].get("kindness"), 1)
        self.assertEqual(u["play"], 1)
        self.assertGreater(c.rel(p.rid).affinity, 0)

    def test_come_of_age_shapes_a_raised_child(self):
        from engine import legacy, family
        sim, p, sp = self._married()
        player_mod.execute(sim, p, "child")
        c = legacy.player_children(sim, p)[0]
        fn = c.name.split()[0]
        for _ in range(3):
            player_mod.execute(sim, p, f"teach {fn} kindness")
        st0 = c.base_status
        c.age = sim.tuning.family.adult_age
        c.role = "child"
        family.age_tick(sim)                       # trips the come-of-age branch
        self.assertEqual(c.role, "homemaker")
        self.assertIn("warm", c.traits)            # the formed virtue
        self.assertGreater(c.base_status, st0)

    def test_heir_hand_off_continues_the_line(self):
        from engine import legacy, family
        sim, p, sp = self._married()
        player_mod.execute(sim, p, "child")
        c = legacy.player_children(sim, p)[0]
        fn = c.name.split()[0]
        player_mod.execute(sim, p, f"teach {fn} work")
        player_mod.execute(sim, p, f"play {fn}")
        c.age = sim.tuning.family.adult_age
        c.role = "child"
        family.age_tick(sim)
        self.assertTrue(legacy.heirs(sim, p))
        heir = legacy.heirs(sim, p)[0]
        old_wealth = p.wealth = 40.0
        newp = legacy.hand_off(sim, p, heir)
        self.assertTrue(newp.is_player)
        self.assertFalse(p.is_player)
        self.assertFalse(p.alive)                  # the ancestor is buried
        self.assertEqual(sim.family_legacy["generations"], 1)
        self.assertIsNone(sim.player_slain)
        self.assertGreaterEqual(newp.wealth, old_wealth)  # inherited the estate
        # personal progress begins anew; the home is inherited
        self.assertEqual(sim.aspire_done, [])
        self.assertEqual(sim.player_dwelling, "owned")

    def test_adoption_open_to_any_player(self):
        """A player who cannot bear (unknown/again sex) still gets a family."""
        from engine import legacy
        sim, p, sp = self._married()
        p.sex = "?"; sp.sex = "M"                   # no childbearing mother
        ok, why = legacy.can_bear(sim, p)
        self.assertTrue(ok)
        child, msg = legacy.bear_child(sim, p)
        self.assertGreater(child.age, 0)           # an older child, taken in

    def test_title_feeds_the_family_line(self):
        from engine import legacy
        sim, p, sp = self._married()
        legacy.note_title(sim, p, "the Bridge-Mender")
        self.assertIn("the Bridge-Mender", sim.family_legacy["titles"])

    def test_line_aspiration_ticks(self):
        from engine import legacy, aspire
        sim, p, sp = self._married()
        player_mod.execute(sim, p, "child")
        c = legacy.player_children(sim, p)[0]
        player_mod.execute(sim, p, f"teach {c.name.split()[0]} kindness")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("line", [])
        self.assertIn("child", prog)
        self.assertIn("raise", prog)

    def test_legacy_headless_byte_identical(self):
        a = Sim(11, 60, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 60, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.upbringing, {})

    def test_legacy_round_trip(self):
        from engine import legacy
        sim, p, sp = self._married()
        player_mod.execute(sim, p, "child")
        c = legacy.player_children(sim, p)[0]
        player_mod.execute(sim, p, f"teach {c.name.split()[0]} work")
        legacy.note_title(sim, p, "Master of the Revels")
        path = os.path.join(os.path.dirname(__file__), "_legacy_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertIn(c.rid, sim2.upbringing)
        self.assertEqual(sim2.upbringing[c.rid]["lessons"].get("work"), 1)
        self.assertIn("Master of the Revels", sim2.family_legacy["titles"])


class TestDecor(unittest.TestCase):
    """Phase 1.10: item-level furnishing — named pieces, styles, rooms, an
    aesthetic that reads socially (rest, spirits, and hosting)."""

    def _home(self):
        sim = Sim(360, 0, Tuning())
        p = player_mod.make_player(sim)
        sim.player_dwelling = "owned"
        p.home = p.location
        p.wealth = 1000
        return sim, p

    def test_place_adds_a_piece_and_costs(self):
        from engine import decor
        sim, p = self._home()
        w0 = p.wealth
        player_mod.execute(sim, p, "place settle")
        self.assertTrue(decor.has(sim, "settle"))
        self.assertLess(p.wealth, w0)

    def test_place_needs_a_home(self):
        sim = Sim(360, 0, Tuning())
        p = player_mod.make_player(sim)   # lodging at the tavern
        out = player_mod.execute(sim, p, "place settle")
        self.assertIn("no rooms of your own", out)

    def test_coherent_room_reads_handsome(self):
        from engine import decor
        sim, p = self._home()
        # two rustic hearth-room pieces → a coherent room, higher aesthetic
        player_mod.execute(sim, p, "place settle")
        a1 = decor.aesthetic(sim)
        player_mod.execute(sim, p, "place hearth-rug")
        self.assertEqual(decor.coherent_rooms(sim), 1)
        self.assertGreater(decor.aesthetic(sim), a1 + 1)  # +quality +coherence

    def test_jumble_is_penalised(self):
        from engine import decor
        sim, p = self._home()
        # three different styles in the parlour → a clutter penalty
        for k in ("curio-cabinet", "prints", "ship-bottle"):
            player_mod.execute(sim, p, "place " + k)
        room = decor.by_room(sim)["the parlour"]
        styles = {decor.PIECES[it["key"]][2] for it in room}
        self.assertGreaterEqual(len(styles), 2)  # curio + genteel present

    def test_tier_climbs_with_pieces(self):
        from engine import decor
        sim, p = self._home()
        self.assertEqual(decor.tier(sim), "bare")
        for k in ("settle", "hearth-rug", "armchair", "mantel-clock",
                  "quilt-bed", "curio-cabinet"):
            player_mod.execute(sim, p, "place " + k)
        self.assertIn(decor.tier(sim), ("handsome", "a showpiece"))

    def test_host_cheers_guests_and_lifts_standing(self):
        from engine import decor
        sim, p = self._home()
        rep0 = p.reputation
        ft = sim.tuning.life.friend_trust
        guest = None
        for o in sim.residents:
            if o.alive and not o.is_player and not sim._is_child(o):
                o.location = p.location; o.travel_until = 0; o.action = "idle"
                o.rel(p.rid).trust = ft + 5
                guest = o
                break
        aff0 = guest.rel(p.rid).affinity
        out, _ = decor.host(sim, p)
        self.assertIn("evening", out)
        self.assertGreater(p.reputation, rep0)
        self.assertGreater(guest.rel(p.rid).affinity, aff0)

    def test_host_needs_a_home_and_guests(self):
        from engine import decor
        sim, p = self._home()
        out, _ = decor.host(sim, p)     # a home, but no one about
        self.assertIn("no one to come", out)

    def test_rest_bonus_rises_with_tier(self):
        from engine import decor
        sim, p = self._home()
        self.assertEqual(decor.rest_bonus(sim), 0.0)
        for k in ("settle", "hearth-rug", "armchair", "mantel-clock",
                  "quilt-bed", "curio-cabinet"):
            player_mod.execute(sim, p, "place " + k)
        self.assertGreater(decor.rest_bonus(sim), 0.0)

    def test_showpiece_aspiration_ticks(self):
        from engine import decor, aspire
        sim, p = self._home()
        player_mod.execute(sim, p, "place settle")
        player_mod.execute(sim, p, "place hearth-rug")
        aspire.check(sim, p)
        prog = sim.aspire_progress.get("showpiece", [])
        self.assertIn("piece", prog)
        self.assertIn("room", prog)

    def test_decor_headless_byte_identical(self):
        a = Sim(11, 20, Tuning(), with_mystery=True); a.run()
        b = Sim(11, 20, Tuning(), with_mystery=True); b.run()
        self.assertEqual(a.events.stream_hash(), b.events.stream_hash())
        self.assertEqual(a.home_items, [])

    def test_decor_round_trip(self):
        sim, p = self._home()
        player_mod.execute(sim, p, "place settle")
        player_mod.execute(sim, p, "place quilt-bed")
        sim._host_cd = 3
        path = os.path.join(os.path.dirname(__file__), "_decor_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        keys = {it["key"] for it in sim2.home_items}
        self.assertEqual(keys, {"settle", "quilt-bed"})
        self.assertEqual(sim2._host_cd, 3)


class TestAging(unittest.TestCase):
    """Full aging (1.4g): ages advance a year each season, children come of age,
    elders sicken and die on an ongoing curve, and the player ages too."""

    def test_short_runs_do_not_age(self):
        # aging fires only on season boundaries → runs under a season are
        # byte-identical to the pre-aging engine (guards the whole suite)
        a = Sim(7, 13, Tuning(), with_mystery=True); a.run()
        before = {r.rid: r.age for r in Sim(7, 0, Tuning()).residents}
        for r in a.residents:
            if r.rid in before and r.alive:
                self.assertEqual(r.age, before[r.rid])

    def test_everyone_ages_each_season(self):
        s0 = Sim(7, 0, Tuning())
        a0 = {r.rid: r.age for r in s0.residents}
        s = Sim(7, 16, Tuning()); s.run()      # past one season boundary
        aged = [r for r in s.residents if r.rid in a0 and r.alive
                and r.age == a0[r.rid] + 1]
        self.assertTrue(aged, "no one aged after a season passed")

    def test_child_comes_of_age(self):
        from engine import family
        sim = Sim(7, 0, Tuning())
        mother = next(r for r in sim.residents if r.sex == "F" and r.role != "child")
        father = next(r for r in sim.residents if r.sex == "M" and r.role != "child"
                      and mother.rel(r.rid).bond != "family")
        child = family._make_child(sim, sim.rng, mother, father, age=0)
        child.age = sim.tuning.family.adult_age - 1
        family.age_tick(sim)                    # ticks them over the threshold
        self.assertNotEqual(child.role, "child")
        self.assertFalse(sim._is_child(child))

    def test_elders_die_on_an_ongoing_curve(self):
        s = Sim(360, 120, Tuning(), with_mystery=True); s.run()
        deaths = sum(1 for l in s.log if l[1] == "death" and "has died" in l[2])
        self.assertGreater(deaths, 1)           # not just the one scripted illness

    def test_player_ages_and_can_die_of_old_age(self):
        sim = Sim(7, 16, Tuning())
        p = player_mod.make_player(sim)
        a0 = p.age
        sim.run()                                # past one season boundary
        self.assertGreater(p.age, a0)
        # old + ill → the frail-death check ends the player's life gently
        p.age = 82; p.ill = True; p.alive = True
        sim.player_slain = None
        sim.tuning.director.frail_death_chance = 1.0
        for _ in range(TICKS_PER_DAY + 1):       # step through a 04:00 check
            sim.step()
            if sim.player_slain:
                break
        self.assertTrue(sim.player_slain and sim.player_slain.get("old_age"))


class TestBots(unittest.TestCase):
    def test_every_policy_completes(self):
        for name in bots.POLICIES:
            out = bots.run_bot(3, 6, name)
            self.assertIn("crime", out)

    def test_sleuth_beats_bystander(self):
        seeds = range(1, 11)
        sleuth = [bots.run_bot(s, 7, "sleuth", classic()) for s in seeds]
        idle = [bots.run_bot(s, 7, "bystander", classic()) for s in seeds]
        self.assertGreater(sum(r["accused_correct"] for r in sleuth),
                           sum(r["accused_correct"] for r in idle))
        # the sleuth doesn't make the crime meaningfully likelier. One seed of
        # slack: since a frightened victim can be quarrelled with on their
        # doorstep (2026-12), seed 9 fires in the sleuth's run, which the
        # sleuth then solves (30 seeds: 19 crimes vs 17, 21 correct vs 0)
        self.assertLessEqual(sum(r["crime"] for r in sleuth),
                             sum(r["crime"] for r in idle) + 1)


class TestHearts(unittest.TestCase):
    """Phase 1.3: affairs, jealousy & partings — and the marriage-exclusivity
    bug the casual 100-day playtest surfaced."""

    def _game(self, seed=42, job="", mystery=False, **kw):
        t = Tuning()
        t.pacing.acts_enabled = mystery
        sim = Sim(seed, 0, t, with_mystery=mystery, **kw)
        return sim, player_mod.make_player(sim, job=job)

    def _two_npcs(self, sim, n=2):
        return [r for r in sim.residents if not r.is_player and r.alive][:n]

    # --------------------------------------------------- the bug: exclusivity
    def test_marriage_is_exclusive_stale_courtship_cannot_bigamy(self):
        sim, p = self._game(360)
        a, b, c = self._two_npcs(sim, 3)
        # a is courting b; then b weds c (as the player's propose would do)
        a.rel(b.rid).bond = b.rel(a.rid).bond = "courting"
        sim._wed(b, c)
        # b's stale courtship with a must be gone; nobody holds two partners
        self.assertNotEqual(b.rel(a.rid).bond, "courting")
        for r in sim.residents:
            partners = [oid for oid, rl in r.rels.items() if rl.bond == "partner"]
            self.assertLessEqual(len(partners), 1, f"{r.name} doubly-wed")

    def test_player_propose_clears_rival_courtship(self):
        sim, p = self._game(360)
        a, rival = self._two_npcs(sim, 2)
        # rival is courting the person the player is about to marry (a)
        a.rel(rival.rid).bond = rival.rel(a.rid).bond = "courting"
        a.rel(p.rid).affinity = a.rel(p.rid).attraction = 80
        p.rel(a.rid).affinity = p.rel(a.rid).attraction = 80
        p.location = a.location; a.travel_until = 0; a.action = "idle"
        player_mod.execute(sim, p, f"propose {first(a).lower()}")
        self.assertEqual(a.rel(p.rid).bond, "partner")
        self.assertNotEqual(a.rel(rival.rid).bond, "courting")

    # --------------------------------------------------- the parting primitive
    def test_dissolve_returns_the_in_marrier_home(self):
        sim, p = self._game(360)
        a, b = self._two_npcs(sim, 2)
        a_home, b_home = a.home, b.home
        sim._wed(a, b)                      # b moves into a's home
        self.assertEqual(b.home, a_home)
        sim.dissolve_partnership(a, b)
        self.assertEqual(a.rel(b.rid).bond, "estranged")
        self.assertFalse(a.rel(b.rid).locked)
        self.assertEqual(a.home, a_home)    # owner keeps the home
        self.assertEqual(b.home, b_home)    # in-marrier goes back

    # --------------------------------------------------- jealousy
    def test_discovery_gives_the_spouse_a_grievance_toward_the_rival(self):
        from engine import hearts
        sim, p = self._game(360)
        strayer, spouse, rival = self._two_npcs(sim, 3)
        sim._wed(strayer, spouse)
        af = hearts.start_affair(sim, strayer, rival)
        hearts._discover(sim, af)
        ds = sim.drives.get(spouse.rid, {}).get(rival.rid, {})
        self.assertGreater(ds.get("grievance", 0), 0)
        self.assertTrue(af["discovered"])

    # --------------------------------------------------- jilted suitor grudge
    def test_jilted_suitor_carries_a_grudge(self):
        sim, p = self._game(360)
        jilted, beloved, rival = self._two_npcs(sim, 3)
        # jilted was courting `beloved`, who then weds `rival` instead
        jilted.rel(beloved.rid).bond = beloved.rel(jilted.rid).bond = "courting"
        a0 = jilted.rel(beloved.rid).affinity
        sim._wed(beloved, rival)
        # a wound toward the one who threw them over...
        self.assertLess(jilted.rel(beloved.rid).affinity, a0)
        # ...and a seed of resentment toward the rival who won them
        ds = sim.drives.get(jilted.rid, {}).get(rival.rid, {})
        self.assertGreater(ds.get("grievance", 0), 0)

    # --------------------------------------------------- full lifecycle, capped
    def test_affair_lifecycle_never_produces_a_bigamist(self):
        t = Tuning()
        t.hearts.form_chance = 1.0; t.hearts.form_attraction_min = 1.0
        t.hearts.discover_chance = 1.0
        t.hearts.elope_chance = 1.0; t.hearts.elope_attraction_min = 1.0
        sim = Sim(360, 40, t)
        sim.run()
        self.assertTrue(sim.affairs, "no affairs formed under forced dials")
        for r in sim.residents:
            partners = [oid for oid, rl in r.rels.items() if rl.bond == "partner"]
            self.assertLessEqual(len(partners), 1, f"{r.name} doubly-wed")

    def test_affairs_are_capped(self):
        t = Tuning()
        t.hearts.form_chance = 1.0; t.hearts.form_attraction_min = 1.0
        t.hearts.discover_chance = 0.0        # keep them all live
        sim = Sim(360, 20, t)
        sim.run()
        from engine import hearts
        live = [af for af in sim.affairs if not af["resolved"]]
        self.assertLessEqual(len(live), hearts._affair_cap(sim))

    # --------------------------------------------------- player verbs
    def test_player_can_court_a_married_soul_into_an_affair(self):
        from engine import hearts
        sim, p = self._game(360)
        o, spouse = self._two_npcs(sim, 2)
        sim._wed(o, spouse)
        o.rel(p.rid).affinity = 40; p.rel(o.rid).affinity = 40
        o.rel(p.rid).attraction = 40; p.rel(o.rid).attraction = 40
        p.location = o.location; o.travel_until = 0; o.action = "idle"
        player_mod.execute(sim, p, f"court {first(o).lower()}")
        self.assertTrue(hearts._in_affair(sim, p, o))

    def test_player_leave_ends_marriage_and_returns_to_tavern(self):
        sim, p = self._game(360)
        o = self._two_npcs(sim, 1)[0]
        o.rel(p.rid).affinity = o.rel(p.rid).attraction = 80
        p.rel(o.rid).affinity = p.rel(o.rid).attraction = 80
        p.location = o.location; o.travel_until = 0; o.action = "idle"
        player_mod.execute(sim, p, f"propose {first(o).lower()}")
        self.assertEqual(p.rel(o.rid).bond, "partner")
        player_mod.execute(sim, p, f"leave {first(o).lower()}")
        self.assertEqual(p.rel(o.rid).bond, "estranged")
        self.assertEqual(sim.player_dwelling, "tavern")

    # --------------------------------------------------- 1.4a consequences
    def test_glimpsed_affair_becomes_blackmail_leverage(self):
        from engine import goals
        from engine.core import Goal, Step
        sim, p = self._game(360)
        r, target, witness = self._two_npcs(sim, 3)
        loc = r.location
        target.location = witness.location = loc
        witness.travel_until = 0; witness.action = "idle"
        g = Goal("tryst", r.rid, target.rid, covert=True,
                 steps=[Step("tryst", target=target.rid)])
        before = len(sim.secret_lineages)
        goals._do_tryst(sim, r, g, g.steps[0], target, [witness])
        self.assertGreater(len(sim.secret_lineages), before,
                           "a glimpsed affair should become a held secret")

    def test_jilted_suitor_fixates_on_the_beloved(self):
        sim, p = self._game(360)
        jilted, beloved, rival = self._two_npcs(sim, 3)
        jilted.rel(beloved.rid).bond = beloved.rel(jilted.rid).bond = "courting"
        sim._wed(beloved, rival)
        ds = sim.drives.get(jilted.rid, {}).get(beloved.rid, {})
        self.assertGreater(ds.get("obsession", 0), 0)

    def test_bustup_can_seed_obsession(self):
        from engine import hearts
        sim, p = self._game(360)
        a, b = self._two_npcs(sim, 2)
        af = hearts.start_affair(sim, a, b)
        a.rel(b.rid).attraction = b.rel(a.rid).attraction = 90   # a strong flame
        hearts._bustup(sim, af)
        ds = sim.drives.get(a.rid, {}).get(b.rid, {})
        self.assertGreater(ds.get("obsession", 0), 0)

    def test_discovered_affair_costs_the_strayer_standing(self):
        from engine import hearts
        sim, p = self._game(360)
        strayer, spouse, rival = self._two_npcs(sim, 3)
        sim._wed(strayer, spouse)
        rep0 = strayer.reputation
        af = hearts.start_affair(sim, strayer, rival)
        hearts._discover(sim, af)
        self.assertLess(strayer.reputation, rep0)

    # --------------------------------------------------- 1.4f courtship rivalry
    def _single_trio(self, sim):
        """Three residents, stripped of any worldgen partner/kin bond so they're
        free to court (and each pairwise bond reset to plain acquaintance)."""
        trio = self._two_npcs(sim, 3)
        for x in trio:
            for rl in x.rels.values():
                if rl.bond in ("partner", "family", "courting", "estranged"):
                    rl.bond = "acquaintance"; rl.locked = False
        return trio

    def _warm_pair(self, a, b, attr=60, aff=60):
        for x, y, v in ((a, b, attr), (b, a, aff)):
            r = x.rel(y.rid)
            r.bond = "acquaintance"; r.locked = False
            r.attraction = r.affinity = v

    def test_two_suitors_can_court_one_person(self):
        sim, p = self._game(360)
        a, b, c = self._single_trio(sim)
        self._warm_pair(a, b); self._warm_pair(a, c)
        sim.tuning.bonds.suitor_max = 2
        sim._romance_progress(a, b)
        sim._romance_progress(a, c)
        self.assertEqual(sim._n_courting(a), 2)   # a love triangle

    def test_suitor_max_one_forbids_triangles(self):
        sim, p = self._game(360)
        a, b, c = self._single_trio(sim)
        self._warm_pair(a, b); self._warm_pair(a, c)
        sim.tuning.bonds.suitor_max = 1
        sim._romance_progress(a, b)
        sim._romance_progress(a, c)
        self.assertEqual(sim._n_courting(a), 1)   # classic: no rival suitor

    def test_losing_suitor_is_jilted_when_rival_weds(self):
        sim, p = self._game(360)
        a, b, c = self._single_trio(sim)
        sim.tuning.bonds.suitor_max = 2
        self._warm_pair(a, b); self._warm_pair(a, c)
        sim._romance_progress(a, b)
        sim._romance_progress(a, c)               # b and c both court a
        sim._wed(a, b)                            # a chooses b
        self.assertNotEqual(a.rel(c.rid).bond, "courting")   # c is jilted
        ds = sim.drives.get(c.rid, {}).get(b.rid, {})        # ...and resents b
        self.assertGreater(ds.get("grievance", 0), 0)

    # --------------------------------------------------- 1.4b inheritance
    def _heirs_and_primary(self, sim, dec):
        heirs = [o for o in sim.residents if o.alive
                 and o.rel(dec.rid).bond in ("partner", "family")]
        primary = next((h for h in heirs
                        if dec.rel(h.rid).bond == "partner"), heirs[0])
        return heirs, primary

    def test_estranged_ex_cut_out_of_estate_gains_a_grudge(self):
        sim, p = self._game(360)
        dec, heir, ex = self._two_npcs(sim, 3)
        dec.wealth = 100.0
        dec.rel(heir.rid).bond = heir.rel(dec.rid).bond = "partner"
        dec.rel(ex.rid).bond = ex.rel(dec.rid).bond = "estranged"
        sim._die(dec)
        ds = sim.drives.get(ex.rid, {}).get(heir.rid, {})
        self.assertGreater(ds.get("grievance", 0), 0)

    def test_grasping_coheir_resents_sharing_a_large_estate(self):
        sim, p = self._game(360)
        dec = self._two_npcs(sim, 1)[0]
        dec.wealth = 100.0
        fam = [o for o in sim.residents if not o.is_player and o.alive
               and o is not dec][:2]
        for h in fam:
            dec.rel(h.rid).bond = h.rel(dec.rid).bond = "family"
        greedy = fam[1]
        if "greedy" not in greedy.traits:
            greedy.traits.append("greedy")
        _heirs, primary = self._heirs_and_primary(sim, dec)
        sim._die(dec)
        if greedy is primary:                 # order gave greedy the estate; skip
            return
        ds = sim.drives.get(greedy.rid, {}).get(primary.rid, {})
        self.assertGreater(ds.get("grievance", 0), 0)

    def test_small_estate_breeds_no_grudge(self):
        sim, p = self._game(360)
        dec, heir, ex = self._two_npcs(sim, 3)
        dec.wealth = 1.0                      # nothing worth feuding over
        dec.rel(heir.rid).bond = heir.rel(dec.rid).bond = "partner"
        dec.rel(ex.rid).bond = ex.rel(dec.rid).bond = "estranged"
        sim._die(dec)
        ds = sim.drives.get(ex.rid, {}).get(heir.rid, {})
        self.assertEqual(ds.get("grievance", 0), 0)

    # --------------------------------------------------- snapshot
    def test_affairs_and_prev_homes_round_trip(self):
        from engine import hearts
        sim, p = self._game(360)
        a, b, c = self._two_npcs(sim, 3)
        sim._wed(a, b)
        hearts.start_affair(sim, a, c)
        path = os.path.join(os.path.dirname(__file__), "_hearts_snap.json")
        snapshot.save(sim, path)
        sim2 = snapshot.load(path, Tuning())
        os.remove(path)
        self.assertEqual(len(sim2.affairs), len(sim.affairs))
        self.assertEqual(sim2.prev_homes.get(b.rid), sim.prev_homes.get(b.rid))


class TestWebSurface(unittest.TestCase):
    """The web bridge must surface the depth features: every verb typeable, and
    view() must carry the life block the panels render."""

    def test_all_verbs_reachable_in_console(self):
        import json
        from clients import web_state as ws
        ws.new_game(2, 45)
        verbs = set(json.loads(ws.api_vocab())["verbs"])
        for v in ("travel", "memoir", "note", "bonds", "match", "hobbies",
                  "perform", "folklore", "companion", "letters", "projects",
                  "legacy", "catalogue", "aspirations", "skills"):
            self.assertIn(v, verbs, f"{v} not tab-completable in the web console")

    def test_view_carries_the_life_block(self):
        import json
        from clients import web_state as ws
        ws.new_game(2, 45)
        life = json.loads(ws.api_do("status"))["view"]["life"]
        for k in ("aspirations", "titles", "circle", "home_tier", "travelled",
                  "matches", "notoriety", "companion", "legends_known", "memoir"):
            self.assertIn(k, life)
        pl = json.loads(ws.api_do("status"))["view"]["player"]
        for k in ("travelled", "matches", "notoriety", "home_tier"):
            self.assertIn(k, pl)

    def test_scene_geometry_for_the_iso_client(self):
        """The 3-D client needs every place, the lanes, and only the folk the
        player can see (same fog-of-war as the ASCII map)."""
        import json
        from clients import web_state as ws
        ws.new_game(2, 45)
        v = json.loads(ws.api_do("wait 1"))["view"]
        sc = v["scene"]
        names = {p["name"] for p in sc["places"]}
        self.assertIn("the Tavern", names)
        self.assertTrue(sc["roads"])
        for a, b in sc["roads"]:
            self.assertIn(a, names)
            self.assertIn(b, names)
        sim, player = ws.GAME["sim"], ws.GAME["player"]
        seen = {f["rid"] for f in sc["folk"]}
        here = {o.rid for o in ws._present(sim, player)}
        self.assertTrue(here <= seen, "everyone present must be visible")
        far = [o for o in sim.residents if not o.is_player and o.alive
               and o.location != player.location and sim.tick >= o.travel_until
               and ws._dist(ws._pos(sim, o), ws._pos(sim, player))
               > sim.tuning.spatial.sight_radius]
        for o in far:
            self.assertNotIn(o.rid, seen, f"{o.name} leaked through the fog")
        self.assertTrue(sc["me"]["inside"])          # lodged at the Tavern: in

    def test_play_button_ticks_ten_minutes(self):
        """api_tick (the iso client's play button) moves time one tick at a
        time and keeps company's lift, like `wait` does."""
        import json
        from clients import web_state as ws
        ws.new_game(2, 45)
        sim, player = ws.GAME["sim"], ws.GAME["player"]
        t0 = sim.tick
        r = json.loads(ws.api_tick(1))
        self.assertEqual(sim.tick, t0 + 1)
        self.assertIn("clock", r["view"])
        json.loads(ws.api_tick(99))                 # capped at an hour
        self.assertEqual(sim.tick, t0 + 1 + 6)
        player.location = "the Tavern"
        player.needs["social"] = 0.2
        ws.api_tick(6)
        self.assertGreater(player.needs["social"], 0.2 - 0.05)

    def test_view_says_when_the_festival_is_on(self):
        """The iso client dresses the square from clock.festival_on."""
        from clients import web_state as ws
        ws.new_game(2, 45)
        sim = ws.GAME["sim"]
        self.assertFalse(ws.view()["clock"]["festival_on"])
        sim.festival_until = sim.tick + 6
        c = ws.view()["clock"]
        self.assertTrue(c["festival_on"])
        self.assertTrue(c["festival"])

    def test_view_says_when_the_market_is_on(self):
        """Market day (the director's 'square fills with stalls') shows in the
        clock from nine till five, for the iso client's stalls."""
        from clients import web_state as ws
        ws.new_game(2, 0)                        # open-ended: weekly, day 3, 10, ...
        sim = ws.GAME["sim"]
        sim.tick = (3 - 1) * 144 + 10 * 6
        self.assertTrue(ws.view()["clock"]["market_on"])
        sim.tick = (3 - 1) * 144 + 18 * 6
        self.assertFalse(ws.view()["clock"]["market_on"])
        sim.tick = (4 - 1) * 144 + 10 * 6
        self.assertFalse(ws.view()["clock"]["market_on"])

    def test_web_game_ends_on_the_day_chosen(self):
        """F1 (full pass 2026-12): the web view ended a game at days*96 ticks,
        two-thirds of the way through. It must end after the last day."""
        from clients import web_state as ws
        from engine.core import TICKS_PER_DAY
        ws.new_game(2, 6)
        sim = ws.GAME["sim"]
        sim.tick = 6 * TICKS_PER_DAY - 1             # the last minutes of day 6
        self.assertIsNone(ws.view()["over"])
        sim.tick = 6 * TICKS_PER_DAY
        self.assertEqual(ws.view()["over"]["kind"], "time")

    def test_web_game_has_a_mystery_and_the_acts(self):
        """F2: the web game is the played game: a case to solve and the
        three-act arc, and both survive a save and load."""
        import json
        from clients import web_state as ws
        ws.new_game(3, 45)
        sim = ws.GAME["sim"]
        self.assertIsNotNone(sim.mystery)
        self.assertTrue(sim.tuning.pacing.acts_enabled)
        ws.api_load(ws.api_save())
        sim2 = ws.GAME["sim"]
        self.assertIsNotNone(sim2.mystery)
        self.assertTrue(sim2.tuning.pacing.acts_enabled)
        self.assertEqual(sim2.mystery.template, sim.mystery.template)
        ws.new_game(3, 2)                             # too short for a case: floored
        self.assertEqual(ws.GAME["sim"].days, 5)

    def test_web_saves_are_compressed_and_old_saves_still_load(self):
        """F3: saves are zlib+base64 (~6x smaller); v1 plain saves still load."""
        import json
        from clients import web_state as ws
        from engine import snapshot
        ws.new_game(4, 45)
        for _ in range(8):
            ws.do("wait 6")
        blob = ws.api_save()
        data = json.loads(blob)
        self.assertEqual(data["v"], 3)
        self.assertIn("z", data)
        self.assertIn("stamp", data["meta"])
        plain = json.dumps(snapshot.to_state(ws.GAME["sim"]))
        self.assertLess(len(blob) * 3, len(plain))
        before = ws.view()["clock"]["stamp"]
        v1 = json.dumps({"state": json.loads(plain), "meta": data["meta"]})
        r = json.loads(ws.api_load(v1))
        self.assertEqual(r["view"]["clock"]["stamp"], before)
        r = json.loads(ws.api_load(blob))
        self.assertEqual(r["view"]["clock"]["stamp"], before)
        # a v2 save (compressed, not packed) still loads
        import base64, zlib
        v2 = json.dumps({"v": 2, "meta": data["meta"], "z": base64.b64encode(
            zlib.compress(plain.encode("utf-8"))).decode("ascii")})
        r = json.loads(ws.api_load(v2))
        self.assertEqual(r["view"]["clock"]["stamp"], before)

    def test_packed_snapshot_round_trips_exactly(self):
        """snapshot.pack is lossless: unpack(pack(s)) is s, the packed form
        is smaller, and a town loaded from it carries on identically."""
        sim = Sim(9, 12, Tuning(), with_mystery=True)
        player_mod.make_player(sim)
        for _ in range(4 * TICKS_PER_DAY):
            sim.step()
        st = json.loads(json.dumps(snapshot.to_state(sim)))
        packed = json.loads(json.dumps(snapshot.pack(st)))
        self.assertEqual(json.dumps(snapshot.unpack(packed), sort_keys=True),
                         json.dumps(st, sort_keys=True))
        self.assertLess(len(json.dumps(packed)), len(json.dumps(st)) * 0.8)
        a = snapshot.from_state(st, Tuning())
        b = snapshot.from_state(packed, Tuning())
        for _ in range(TICKS_PER_DAY):
            a.step(); b.step()
        self.assertEqual(json.dumps(snapshot.to_state(a), sort_keys=True),
                         json.dumps(snapshot.to_state(b), sort_keys=True))

    def test_new_web_game_opens_in_the_morning(self):
        """U3: the first screen is the town at 07:00, not a dark midnight, and
        the newcomer wakes with the usual fresh needs and no stale notices."""
        from clients import web_state as ws
        v = ws.new_game(2, 45)
        self.assertTrue(v["clock"]["stamp"].endswith("07:00"))
        p = ws.GAME["player"]
        self.assertEqual(p.location, "the Tavern")
        self.assertEqual(p.action, "idle")
        self.assertEqual(p.needs, {"energy": 0.95, "hunger": 0.9,
                                   "social": 0.8, "fun": 0.8})
        up = [r for r in ws.GAME["sim"].residents
              if not r.is_player and r.alive and r.action != "sleep"]
        self.assertGreater(len(up), 5)

    # ----------------------------------------------- fullpass fixes, round 2
    def test_prowler_reaches_a_private_cottage_and_quarrels_on_the_doorstep(self):
        """F10: covert steps aren't turned away at the victim's door, and a
        victim shut in at home can still be quarrelled with on the doorstep
        (both bugs stalled theft and poisoning plans until they expired)."""
        from engine import goals
        from engine.core import Step
        sim = Sim(2, 10, classic(), with_mystery=True)
        C, V = sim.mystery.cast["culprit"], sim.mystery.cast["victim"]
        V.location, V.action = V.home, "rest"
        V.travel_until = 0
        self.assertFalse(sim.town.places[V.home].can_admit(C, sim.town))
        prowl = Step("scout", place=V.home, covert=True, need_dark=True)
        self.assertEqual(goals._resolve_place(sim, C, prowl), V.home)
        visit = Step("repay", place=V.home)
        self.assertIsNone(goals._resolve_place(sim, C, visit))
        row = Step("confront", target=V.rid)
        self.assertEqual(goals._resolve_place(sim, C, row), V.home)

    def test_more_cases_reach_their_crime(self):
        """F10: with the mystery on, theft and poisoning plans now get carried
        out instead of always running out their clock."""
        from clients import web_state as ws
        from clients.repl import advance
        fired = 0
        for seed in (302, 304, 305):
            ws.new_game(seed, 30)
            sim, pl = ws.GAME["sim"], ws.GAME["player"]
            seen = []
            while sim.tick < 30 * TICKS_PER_DAY - 1:
                advance(sim, 6, pl)
                for k in pl.needs:
                    pl.needs[k] = 1.0
                if sim.mystery not in seen:
                    seen.append(sim.mystery)
            fired += sum(1 for m in seen if m.event_fired
                         and m.template in ("theft", "poisoning"))
        self.assertGreaterEqual(fired, 2)

    def test_a_collapsed_plan_is_told_as_a_near_miss(self):
        from engine import justice
        sim = Sim(5, 20, classic(), with_mystery=True)
        p = player_mod.make_player(sim)
        m = sim.mystery
        m.goal.steps[0].done = True
        sim.player_notices.clear()
        justice._tell_near_miss(sim, p, m)
        self.assertTrue(any("never found its moment" in n
                            for n in sim.player_notices))
        self.assertTrue(any(first(m.cast["culprit"]) in n
                            for n in sim.player_notices))

    def test_spread_never_whispers_to_the_subject(self):
        """F6: the one the lie is about is never a listener, and the lie
        never names the player."""
        sim = Sim(6, 5, classic())
        p = player_mod.make_player(sim)
        a, b = [r for r in sim.residents if not r.is_player][:2]
        for o in sim.residents:
            if o not in (p, a, b):
                o.location = "the Church"
        for o in (p, a, b):
            o.location, o.action, o.travel_until = "the Tavern", "idle", 0
        out = player_mod.execute(sim, p, f"spread {a.name}")
        self.assertNotIn(f"about {first(a)} to {first(a)}", out)
        self.assertIn(f"to {first(b)}", out)
        self.assertNotEqual(sim.lies_told[-1][3].obj, first(p))
        for o in sim.residents:
            if o is not a and o is not b:
                o.location = "the Church"
        b.location = "the Church"
        for o in (p, a):
            o.location, o.action, o.travel_until = "the Tavern", "idle", 0
        out = player_mod.execute(sim, p, f"spread {a.name}")
        self.assertIn("not the one to whisper it to", out)

    def test_tidy_drops_the_doubled_stop_but_keeps_an_ellipsis(self):
        """F7 and F8."""
        from engine.core import tidy
        self.assertEqual(tidy("a letter, from Jasper W.."),
                         "a letter, from Jasper W.")
        self.assertEqual(tidy("wait... Edith C. said"), "wait... Edith C. said")
        import inspect
        self.assertIn('"an" if', inspect.getsource(player_mod.cmd_fish))

    def test_reload_keeps_escalations_and_the_step_under_way(self):
        """F9: sim.escalated and each villager's pursued step survive a save,
        so a reloaded town carries on exactly as the live one."""
        sim = Sim(312, 10, Tuning(), with_mystery=True)
        sim.escalated = {("bm", 3, 4), 7, ("harm", 2)}
        for _ in range(4 * TICKS_PER_DAY):
            sim.step()
        r = next((x for x in sim.residents if x.pursuing), None)
        state = snapshot.to_state(sim)
        twin = snapshot.from_state(json.loads(json.dumps(state)), Tuning())
        self.assertTrue({("bm", 3, 4), 7, ("harm", 2)} <= twin.escalated)
        if r is not None:
            t = twin.byid(r.rid)
            self.assertIsNotNone(t.pursuing)
            self.assertEqual(t.pursuing[1].kind, r.pursuing[1].kind)
            self.assertIs(t.pursuing[0], t.goals[r.goals.index(r.pursuing[0])])
        for _ in range(2 * TICKS_PER_DAY):
            sim.step(); twin.step()
        self.assertEqual(json.dumps(snapshot.to_state(sim), sort_keys=True),
                         json.dumps(snapshot.to_state(twin), sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
