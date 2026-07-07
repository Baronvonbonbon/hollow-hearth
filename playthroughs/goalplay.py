#!/usr/bin/env python3
"""
Goal-directed playtest driver (2026-07-06, post PHASE 1.1 + 1.2).
Plays each game toward a distinct goal via the real REPL verbs
(clients.repl.execute), logging the full transcript AND the player_notices
where the new systems surface (discovery signals, friend tips, personal
casting, household ravage, corroboration/frame board hints). Endless mode,
acts enabled — a played run, not a headless batch.

Run:  python3 -m playthroughs.goalplay          (from repo root)
"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.sim import Sim
from engine.tuning import Tuning, set_path
from engine.core import first, day_of, hour_of, TICKS_PER_DAY
from clients import repl

HERE = os.path.dirname(os.path.abspath(__file__))


# ----------------------------------------------------------------- helpers
def _present_names(sim, p):
    return [o for o in sim.residents if o.alive and not o.is_player
            and o.location == p.location and o.action != "sleep"
            and sim.tick >= o.travel_until]


def _suspects_on_board(sim, p):
    if not sim.mystery:
        return []
    m = sim.mystery
    claims = m.profile.claims
    rows = []
    for rid in {f.subject_rid for f in p.knows.values() if f.subject_rid >= 0}:
        o = sim.byid(rid)
        if not o or o.is_player:
            continue
        n = sum(1 for cl in claims
                if m.claim_support(sim, p, cl, rid) == "supported")
        rows.append((n, rid))
    rows.sort(reverse=True)
    return rows


class Log:
    def __init__(self, name, goal):
        self.lines = [f"# {name} — GOAL: {goal}", ""]
        self.notices = 0

    def turn(self, sim, p, cmd, out):
        d = day_of(sim.tick)
        h = hour_of(sim.tick)
        self.lines.append(f"[D{d:02d} {h:02d}h] > {cmd}")
        for ln in out.splitlines():
            self.lines.append(f"    {ln}")
        for n in sim.player_notices:
            self.lines.append(f"    ! {n}")
            self.notices += 1
        sim.player_notices.clear()

    def note(self, text):
        self.lines.append(f"    ## {text}")

    def save(self, path):
        open(path, "w").write("\n".join(self.lines) + "\n")


def run(cmds_fn, name, goal, seed, flags="", job="", dials=None,
        max_turns=1200, day_cap=26):
    t = Tuning()
    t.pacing.acts_enabled = True
    for k, v in (dials or {}).items():
        set_path(t, k, v)
    with_mystery = "--mystery" in flags or "--prevent" in flags
    prevent = "--prevent" in flags
    sim = Sim(seed, 0, t, with_mystery=with_mystery, prevent=prevent)
    p = repl.make_player(sim, job=job)
    lg = Log(name, goal)
    prof = sim.mystery.profile.name if sim.mystery else "-"
    tmpl = sim.mystery.template if sim.mystery else "-"
    if sim.mystery:
        C = sim.mystery.cast["culprit"]; V = sim.mystery.cast["victim"]
        lg.note(f"seed {seed} | template={tmpl} profile={prof} | "
                f"victim={first(V)} culprit={first(C)}")
    else:
        lg.note(f"seed {seed} | no mystery")
    state = {}
    stall = 0
    for i in range(max_turns):
        if day_of(sim.tick) >= day_cap:
            lg.note(f"reached day cap ({day_cap})")
            break
        cmd = cmds_fn(sim, p, state, i)
        if cmd is None:
            break
        # anti-stall: if nothing has advanced the clock, force real time so a
        # game can't churn on 0-tick commands and never reach the mystery
        if stall >= 4:
            cmd = "sleep" if (hour_of(sim.tick) >= 21
                              or hour_of(sim.tick) < 5) else "wait 6"
            stall = 0
        before = sim.tick
        out, _ = _exec(sim, p, cmd)
        stall = stall + 1 if sim.tick == before else 0
        lg.turn(sim, p, cmd, out)
        if sim.player_jailed:
            lg.note("GAME OVER — jailed (" +
                    ("wrongful" if sim.player_jailed.get("wrongful")
                     else "guilty") + ")")
            break
        if sim.player_slain:
            lg.note("GAME OVER — slain")
            break
    outcome = summarize_outcome(sim, p, state)
    lg.note("OUTCOME: " + outcome)
    lg.save(os.path.join(HERE, f"{name}.log"))
    return {"name": name, "goal": goal, "seed": seed, "template": tmpl,
            "profile": prof, "days": day_of(sim.tick), "outcome": outcome,
            "notices": lg.notices,
            "jailed": bool(sim.player_jailed), "slain": bool(sim.player_slain),
            "solved": bool(sim.mystery and sim.mystery.resolved),
            "prevented": bool(sim.mystery and
                              sim.mystery.prevention_claimed),
            "wealth": round(p.wealth, 1), "standing": p.standing(),
            "job": p.job, "rank": p.job_rank,
            "married": any(r.bond == "partner" for r in p.rels.values())}


def _exec(sim, p, cmd):
    try:
        return repl.execute(sim, p, cmd), 0
    except Exception as e:
        return f"(error: {e})", 0


def summarize_outcome(sim, p, state):
    bits = []
    if sim.player_jailed:
        bits.append("JAILED " + ("(wrongful)" if
                    sim.player_jailed.get("wrongful") else "(guilty)"))
    if sim.player_slain:
        bits.append("SLAIN")
    if sim.mystery:
        m = sim.mystery
        if m.resolved:
            bits.append("case SOLVED")
        elif m.prevention_claimed:
            bits.append("crime PREVENTED (player-named)")
        elif m.event_fired:
            bits.append("crime HAPPENED, unsolved")
        elif m.goal.state == "failed":
            bits.append("plot COLLAPSED")
        else:
            bits.append("case OPEN, unresolved")
        bits.append(f"clues={len(m.player_found)}")
    if any(r.bond == "partner" for r in p.rels.values()):
        bits.append("MARRIED")
    bits.append(f"£{p.wealth:.1f}, standing {p.standing():.0f}, "
                f"{p.job or 'no job'}"
                + (f" (rank {p.job_rank})" if p.job else ""))
    return "; ".join(bits)


# ============================================================= policies
def investigate(befriend=True, warn_victim=False, accuse=True):
    """A rounded, day-structured investigator: sleep the night (big time
    step), keep fed, build a couple of friendships early for tips+standing,
    then work the case each day — ask everyone about it, search the store &
    the post, and accuse when the board fully supports one name."""
    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 25:
            return None
        m = sim.mystery
        h = hour_of(sim.tick)
        j = repl.JOBS.get(p.job)
        # work the shift — income, standing, and (barkeep) overheard clues
        if j and not p.job_fired and j["start"] <= h < j["end"]:
            return "work" if p.location == j["place"] \
                else "go " + j["place"].split()[-1]
        if h >= 22 or h < 6:
            return "sleep"                    # advances to morning
        if p.needs["hunger"] < 0.4:
            return "eat"
        # accuse when the board points hard enough at one name: two supported
        # claims convict after the deed, or set the watch (prevention) before
        if accuse and m:
            rows = _suspects_on_board(sim, p)
            if rows and rows[0][0] >= 2 and not st.get("accused"):
                st["accused"] = True
                return f"accuse {first(sim.byid(rows[0][1])).lower()}"
            if rows and rows[0][0] >= 1 and day_of(sim.tick) >= 15 \
                    and not st.get("reported"):
                st["reported"] = True
                return f"report {first(sim.byid(rows[0][1])).lower()}"
        # prevention: get to the victim and warn them, then keep at it
        if warn_victim and m and not st.get("warned"):
            V = m.cast["victim"]
            if V.alive:
                if V.location == p.location:
                    st["warned"] = True
                    return f"warn {first(V).lower()}"
                return "go " + V.location.split()[-1]
        # first days: befriend for 1.1a tips and the standing to be believed
        if befriend and day_of(sim.tick) <= 5:
            here = _present_names(sim, p)
            if here:
                o = here[i % len(here)]
                return f"treat {first(o).lower()}" if i % 3 == 0 \
                    else f"chat {first(o).lower()}"
        # standing at a searchable place? always search it (documents/objects)
        if p.location in ("the General Store", "the Post Office"):
            return "search"
        here = _present_names(sim, p)
        susp = _suspects_on_board(sim, p)
        # ask a present neighbour about the case (or the top suspect)
        if here and i % 2 == 0:
            if susp and i % 4 == 0:
                return f"ask {first(here[0]).lower()} about " \
                       f"{first(sim.byid(susp[0][1])).lower()}"
            return f"ask {first(here[0]).lower()} about case"
        # otherwise circulate — the store and post for documents, the tavern
        # and mill to meet the gossip and the miller who hold testimony
        return "go " + ["store", "post", "tavern", "mill"][i % 4]
    return policy


def befriend_deeply():
    """Weave deep into the town first — treat and chat many folk to close-friend
    warmth — THEN investigate. The point: give the act-3 recast enough loved
    faces that the case lands on someone you care about (1.1b personal casting),
    and see the telegraph fire in real play (playtest finding B)."""
    inv = investigate(befriend=False)

    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 25:
            return None
        h = hour_of(sim.tick)
        j = repl.JOBS.get(p.job)
        # work the shift for income (treats cost coin) even while befriending
        if j and not p.job_fired and j["start"] <= h < j["end"]:
            return "work" if p.location == j["place"] \
                else "go " + j["place"].split()[-1]
        if h >= 22 or h < 6:
            return "sleep"
        if p.needs["hunger"] < 0.4:
            return "eat"
        # first ~14 days: build DEEP warmth with just TWO people (enough treats
        # to reach friend-tier, so the act-3 recast can land on someone you
        # love). Chase them where they are; treat when there's coin.
        if day_of(sim.tick) <= 14:
            circle = st.setdefault("circle", [])
            if len(circle) < 2:
                here = _present_names(sim, p)
                if here and first(here[0]) not in circle:
                    circle.append(first(here[0]))
            if circle:
                tgt = _find_named(sim, circle[i % len(circle)])
                if tgt and tgt.alive:
                    if tgt.location != p.location:
                        return "go " + tgt.location.split()[-1]
                    if p.wealth >= 4:
                        return f"treat {first(tgt).lower()}"
                    return f"chat {first(tgt).lower()}"
            return "go " + ["tavern", "square"][i % 2]
        return inv(sim, p, st, i)
    return policy


def get_suspected():
    """Behave suspiciously toward the threatened victim during a live plot —
    prowl and rummage their home so the constable's eye turns on you (finding
    A / M3 wrongful suspicion)."""
    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 24:
            return None
        m = sim.mystery
        h = hour_of(sim.tick)
        if h >= 22 or h < 6:
            return "sleep"
        if p.needs["hunger"] < 0.4:
            return "eat"
        # once the plot is live (act 3, pre-crime), prowl the VICTIM'S home
        if m and sim.story_act >= 3 and not m.event_fired \
                and m.goal.state == "active":
            V = m.cast["victim"]
            if V.alive:
                if p.location != V.home:
                    return "go " + V.home
                if st.get("rummaged", 0) < 4:
                    st["rummaged"] = st.get("rummaged", 0) + 1
                    return f"rummage {first(V).lower()}"
                return "wait 4"
        # before act 3: keep among folk, and lurk the site at night
        site = m.site if m else "the millpond"
        if (h >= 20 or h < 4) and m:
            return "go " + site.split()[-1] if p.location != site else "wait 3"
        return "wait 4"
    return policy


def make_life(job, farm=False, court=None, social=False, spread=False):
    """A domestic routine: work the shift (with the sleep-bell), eat, rent,
    optionally farm / court / socialize / spread rumors."""
    def policy(sim, p, st, i):
        if sim.tick > 32 * TICKS_PER_DAY:
            return None
        j = repl.JOBS.get(p.job)
        # take/re-take a job if we have none (tests dismissal→rehire)
        if not p.job or p.job_fired:
            if st.get("reapply_wait", 0) > 0:
                st["reapply_wait"] -= 1
            else:
                return f"apply {job}"
        if p.needs["hunger"] < 0.4:
            return "eat"
        # work during the shift window
        if j and not p.job_fired:
            h = hour_of(sim.tick)
            if j["start"] <= h < j["end"]:
                return "work" if p.location == j["place"] \
                    else "go " + j["place"].split()[-1]
        if farm and i % 4 == 0:
            if not sim.player_garden:
                return "garden"
            return "garden"
        if court and st.get("cd", 0) <= 0:
            tgt = _find_named(sim, court)
            if tgt and tgt.location == p.location:
                st["cd"] = 3
                r = p.rel(tgt.rid)
                if r.attraction >= 55 and r.affinity >= 40:
                    return f"propose {court.lower()}"
                return f"court {court.lower()}"
            if tgt:
                st["seek"] = tgt
        if court:
            st["cd"] = st.get("cd", 0) - 1
        if social and i % 2 == 0:
            here = _present_names(sim, p)
            if here:
                o = here[i % len(here)]
                return f"treat {first(o).lower()}" if i % 5 == 0 \
                    else f"chat {first(o).lower()}"
        if spread and i % 3 == 0:
            here = _present_names(sim, p)
            if here:
                return f"spread {first(here[0]).lower()}"
        if p.needs["energy"] < 0.35:
            return "sleep"
        # pay rent opportunistically
        if i % 10 == 5:
            return "pay rent"
        # move toward the tavern/work to be among folk
        if court and st.get("seek"):
            tgt = st["seek"]
            if tgt.alive and p.location != tgt.location:
                return "go " + tgt.location.split()[-1]
        return "go tavern" if p.location != "the Tavern" else "wait 2"
    return policy


def subsist():
    """Survive with NO job: plant and live off the garden, eat cheap, pay
    rent when you can — the S2 survival-floor probe."""
    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 26:
            return None
        h = hour_of(sim.tick)
        if h >= 22 or h < 6:
            return "sleep"
        if not sim.player_garden or day_of(sim.tick) - \
                (sim.player_garden or {}).get("tended", 0) >= 1:
            if i % 5 == 0:
                return "garden"
        # day-labour for a pittance when there's light — the survival floor
        if 6 <= hour_of(sim.tick) < 19 \
                and day_of(sim.tick) not in sim.player_labored:
            return "labor"
        if p.needs["hunger"] < 0.45:
            return "eat"
        if i % 12 == 6:
            return "pay rent"
        if p.needs["energy"] < 0.4:
            return "sleep"
        return "wait 6"
    return policy


def cash_farmer():
    """A farmhand who ALSO works their own land — plant/harvest/sell cash crops
    while holding the estate post. Tests finding F: the farm work counts as the
    trade (no demotion), and the crop loop actually pays."""
    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 26:
            return None
        h = hour_of(sim.tick)
        j = repl.JOBS.get(p.job)
        if j and not p.job_fired and j["start"] <= h < j["end"]:
            return "work" if p.location == j["place"] \
                else "go " + j["place"].split()[-1]
        if h >= 22 or h < 6:
            return "sleep"
        if p.needs["hunger"] < 0.4:
            return "eat"
        # get ground to farm as soon as we can afford it
        if sim.player_dwelling == "tavern":
            if p.wealth >= 15:
                return "home rent"
            return "wait 4"
        from engine import farm
        # sell stored produce at market
        if any(farm.have(sim, c) for c in ("turnips", "barley", "pumpkins",
                                           "herbs", "flax")):
            if p.location != "the Market Square":
                return "go square"
            sellable = next(c for c in ("turnips", "barley", "pumpkins",
                                        "herbs", "flax") if farm.have(sim, c))
            return f"sell {sellable} 9"
        # at home: harvest ripe rows, then keep rows planted
        if p.location != p.home:
            return "go " + p.home.split()[-1]
        if farm.ripe_plots(sim):
            return "harvest"
        insea = [c for c in farm.CROPS
                 if farm.CROPS[c][0] == farm.season_now(sim)]
        if insea and len(farm._plots(sim)) < sim.tuning.farm.plot_cap:
            return f"plant {insea[0]}"
        return "garden"
    return policy


def victim_stance():
    """Make enemies, then live quietly as a homesteader — inviting a threat arc
    onto yourself to test household-as-hostage (finding C) through the REPL.
    Run long (45 days) so an arc has time to climb the ladder."""
    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 44:
            return None
        h = hour_of(sim.tick)
        # first: earn some grudges by crying wolf at a few neighbours
        if st.get("accused", 0) < 3:
            here = _present_names(sim, p)
            if here:
                st["accused"] = st.get("accused", 0) + 1
                return f"accuse {first(here[0]).lower()}"
        # establish a home + garden + coop worth ravaging
        if sim.player_dwelling == "tavern" and p.wealth >= 15:
            return "home rent"
        if sim.player_dwelling in ("rented", "owned"):
            if not sim.player_garden and p.location == p.home:
                return "garden"
            if not sim.player_animals and p.wealth >= 25 \
                    and p.location == "the Market Square":
                return "coop hen"
        if h >= 22 or h < 6:
            return "sleep"
        if p.needs["hunger"] < 0.4:
            return "eat"
        # otherwise just live among folk (stay a visible, static target)
        return "go tavern" if p.location != "the Tavern" else "wait 6"
    return policy


def _find_named(sim, name):
    return next((o for o in sim.residents if not o.is_player and o.alive
                 and first(o).lower() == name.lower()), None)
