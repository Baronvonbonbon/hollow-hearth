#!/usr/bin/env python3
"""
A CASUAL 100-day life in Hollow Hearth (2026-07-07).
Not goal-directed — just a rounded soul living in the valley: keep the taps,
make friends, put down roots (cottage -> garden -> furnish -> buy), court and
maybe marry, go to the gatherings, and pay half a mind to whatever the town is
whispering about. React to the mystery as an ordinary neighbour would — ask
around, warn a friend, report to the watch when it's plain — but don't obsess.

The point is to see what STORIES emerge over a long life, not to win.

Run:  python3 -m playthroughs.casual100      (from repo root)
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.sim import Sim
from engine.tuning import Tuning
from engine.core import first, day_of, hour_of, stamp, TICKS_PER_HOUR
from clients import repl

HERE = os.path.dirname(os.path.abspath(__file__))
SAFE_TOPICS = ("life", "work", "family", "friends")


def _present(sim, p):
    return repl._present(sim, p)


def _partnered(sim, p):
    return any(r.bond == "partner" for r in p.rels.values())


def _best_court(sim, p):
    """The single soul we're warmest to and who's warm back — a courtship
    candidate, if any. Prefers someone already fond of us and unattached."""
    best, score = None, 15.0          # court_min_affinity floor
    for o in sim.residents:
        if o.is_player or not o.alive or sim._partnered(o):
            continue
        if o.rel(p.rid).bond in ("family",):
            continue
        a_to = o.rel(p.rid).affinity          # how they feel about us
        a_fr = p.rel(o.rid).affinity          # how we feel about them
        s = a_to + a_fr
        if a_to >= 15.0 and s > score:
            best, score = o, s
    return best


def casual():
    """One rounded life, priority-ordered: keep body & purse, then live."""
    from engine import venues, farm, keepsakes

    def policy(sim, p, st, i):
        if day_of(sim.tick) >= 100:
            return None
        h = hour_of(sim.tick)
        d = day_of(sim.tick)
        m = sim.mystery
        j = repl.JOBS.get(p.job)
        ht, kt, rt = sim.tuning.homes, sim.tuning.keepsakes, sim.tuning.romance
        home = p.home
        settled = sim.player_dwelling in ("rented", "owned")
        at_home = settled and p.location == home

        # -- settle arrears the moment we can; never sleep rough for want of trying
        if sim.player_arrears > 0 and p.wealth >= sim.player_arrears:
            return "pay rent"

        # -- the night is for sleeping
        if h >= 23 or h < 6:
            return "sleep"

        # -- keep fed
        if p.needs["hunger"] < 0.4:
            if p.location == "the Tavern" or at_home:
                return "eat"
            return "go tavern"

        # -- keep the trade (barkeep evenings) — income, and the room's talk
        if j and not p.job_fired and j["start"] <= h < j["end"] \
                and d not in sim.player_worked:
            return "work" if p.location == j["place"] \
                else "go " + j["place"].split()[-1]

        # -- worn out in the daytime: a short lie-down
        if p.needs["energy"] < 0.3:
            return "sleep"

        # -- whatever is gathering tonight, go be part of it (once a day)
        av = venues.active(sim)
        if av and st.get("joined") != d:
            if p.location == av["place"]:
                st["joined"] = d
                return "join"
            if 8 <= h < 22:
                return "go " + av["place"].split()[-1]

        # -- PUT DOWN ROOTS ---------------------------------------------------
        # take the little cottage once we've a week's rent behind us
        if sim.player_dwelling == "tavern" and sim.player_arrears == 0 \
                and p.wealth >= ht.cottage_rent + 18 and d >= 5:
            return "home rent"
        if settled:
            # buy it outright once we're truly flush (a life goal)
            if sim.player_dwelling == "rented" \
                    and p.wealth >= ht.cottage_price + 20:
                return "home buy"
            if at_home:
                # a garden for free meals & a quiet head
                if sim.player_garden is None:
                    return "garden"
                # harvest cash rows when ripe
                if farm.ripe_plots(sim):
                    return "harvest"
                # feed the beasts daily
                if farm._animals(sim) and st.get("fed") != d:
                    st["fed"] = d
                    return "feed"
                # keep a row or two of a seasonal cash crop going
                insea = [c for c in farm.CROPS
                         if farm.CROPS[c][0] == farm.season_now(sim)]
                if insea and len(farm._plots(sim)) < sim.tuning.farm.plot_cap \
                        and st.get("planted_day") != d and p.wealth >= 8:
                    st["planted_day"] = d
                    return f"plant {insea[0]}"
                # cook a dish from the larder — to eat well, and to share
                if st.get("cook_cd", 0) <= d \
                        and not any(farm.have(sim, c) for c in farm.COOK):
                    ld = farm.larder(sim)
                    dish = next((c for c in farm.COOK
                                 if all(ld.get(ing, 0) >= q
                                        for ing, q in farm.COOK[c][0].items())),
                                None)
                    if dish:
                        st["cook_cd"] = d + 1
                        return f"cook {dish}"
                # make the place snug, then homely
                if sim.player_comfort < ht.furnish_max \
                        and p.wealth >= ht.furnish_price + 20 \
                        and st.get("furnish_cd", 0) <= d:
                    st["furnish_cd"] = d + 6
                    return "furnish"
                if keepsakes.home_charm(sim) < kt.decor_max \
                        and p.wealth >= kt.decor_price + 25 \
                        and st.get("decor_cd", 0) <= d:
                    st["decor_cd"] = d + 5
                    return "decorate"
                # tend the garden now and then for the peace of it
                if st.get("tend") != d and h < 12:
                    st["tend"] = d
                    return "garden"
            # sell produce at market when we're carrying some & passing through
            sellable = next((c for c in ("pumpkins", "barley", "turnips",
                                         "herbs", "flax")
                             if farm.have(sim, c)), None)
            if sellable and st.get("sell_cd", 0) <= d:
                if p.location == "the Market Square":
                    st["sell_cd"] = d + 2
                    return f"sell {sellable} 9"

        # -- A HEART ----------------------------------------------------------
        if not _partnered(sim, p) and st.get("court_cd", 0) <= d:
            cand = _best_court(sim, p)
            if cand is not None:
                if cand.location == p.location and sim.tick >= cand.travel_until:
                    st["court_cd"] = d + 2
                    ro = cand.rel(p.rid)
                    if ro.attraction >= rt.propose_attraction \
                            and ro.affinity >= rt.propose_affinity:
                        return f"propose {first(cand).lower()}"
                    return f"court {first(cand).lower()}"
                st["seek"] = cand.rid

        # -- MIND THE TOWN'S TROUBLE (as a neighbour, not a bloodhound) --------
        if m and not m.resolved and not m.prevention_claimed \
                and not sim.player_jailed:
            V = m.cast.get("victim")
            # a friend we fear for? tell them plainly, once
            if V and V.alive and not st.get("warned") \
                    and V.rel(p.rid).trust >= sim.tuning.life.friend_trust:
                if V.location == p.location and sim.tick >= V.travel_until:
                    st["warned"] = True
                    return f"warn {first(V).lower()}"
            # once the board points hard at one name, do the right thing
            if st.get("board_cd", 0) <= d:
                st["board_cd"] = d + 1
                rows = _suspects(sim, p)
                if rows and rows[0][0] >= 2:
                    who = first(sim.byid(rows[0][1])).lower()
                    if not st.get("reported"):
                        st["reported"] = True
                        return f"report {who}"
                    if not st.get("accused"):
                        st["accused"] = True
                        return f"accuse {who}"
            # a little casual sleuthing a few times a week
            if st.get("sleuth_cd", 0) <= d and 12 <= h < 22:
                st["sleuth_cd"] = d + 2
                if p.location in ("the General Store", "the Post Office"):
                    return "search"
                here = _present(sim, p)
                if here:
                    return f"ask {first(here[0]).lower()} about case"

        # -- WARMTH: be the town's balm (react to folk's troubles) ------------
        from engine import farm as _farm
        fr_min = sim.tuning.life.friend_trust
        here = _present(sim, p)
        # seek out the ill and sit with them — they keep to bed, so go to them
        ill = [o for o in sim.residents if o.alive and not o.is_player
               and o.ill and o.location == o.home]
        if ill and st.get("tend_day") != d:
            sick = ill[0]
            if p.location == sick.home:
                st["tend_day"] = d
                return f"tend {first(sick).lower()}"
            if 7 <= h < 20:
                return "go " + sick.home
        if here:
            # broker peace between two present folk who are at odds (high value)
            if st.get("reconcile_cd", 0) <= d:
                for a in here:
                    for b in here:
                        if a.rid < b.rid \
                                and a.rel(b.rid).bond in ("enemy", "rival"):
                            st["reconcile_cd"] = d + 2
                            return f"reconcile {first(a).lower()} and " \
                                   f"{first(b).lower()}"
            # make amends with anyone nursing a grievance against us
            for o in here:
                ds = sim.drives.get(o.rid, {}).get(p.rid)
                if ((ds and ds.get("grievance", 0) > 0.2)
                        or o.rel(p.rid).affinity < -10) \
                        and st.get(("sorry", o.rid), -9) <= d - 3:
                    st[("sorry", o.rid)] = d
                    return f"apologize to {first(o).lower()}"
            # stand up for a friend under a cloud of talk
            for o in here:
                if o.rel(p.rid).trust >= fr_min and o.rumor_rep < 0 \
                        and st.get(("defend", o.rid), -9) <= d - 2:
                    st[("defend", o.rid)] = d
                    return f"defend {first(o).lower()}"
            # share your own cooking with a friend
            if any(_farm.have(sim, dd) for dd in _farm.COOK) \
                    and st.get("share_cd", 0) <= d:
                pal = next((o for o in here if o.rel(p.rid).trust >= 15), None)
                if pal:
                    st["share_cd"] = d + 2
                    return f"share with {first(pal).lower()}"
            # draw a friend to a gathering
            if av and st.get("invited") != d:
                pal = next((o for o in here if o.rel(p.rid).trust >= 15), None)
                if pal:
                    st["invited"] = d
                    return f"invite {first(pal).lower()}"
            # a kind word for a friend, now and then
            if st.get("praise_cd", 0) <= d:
                pal = next((o for o in here if o.rel(p.rid).trust >= fr_min), None)
                if pal:
                    st["praise_cd"] = d + 3
                    return f"praise {first(pal).lower()}"
            # comfort the distressed — capped so it doesn't crowd everything out
            if st.get("console_day") != d:
                st["console_day"] = d
                for o in here:
                    md = o.mood or {}
                    if max(md.get("gloom", 0), md.get("fear", 0),
                           md.get("anger", 0)) > 0.45:
                        return f"console {first(o).lower()}"

        # -- BE AMONG FOLK ----------------------------------------------------
        here = _present(sim, p)
        if here:
            o = here[i % len(here)]
            # stand a friend a drink now and then
            if p.location == "the Tavern" and p.wealth >= 8 and i % 5 == 0:
                return f"treat {first(o).lower()}"
            # a small gift for someone we've grown close to
            if p.wealth >= kt.give_price + 20 and o.rel(p.rid).trust >= 20 \
                    and st.get("gift_cd", 0) <= d:
                st["gift_cd"] = d + 4
                kind = keepsakes.best_gift_kind(o)
                return f"give {first(o).lower()} a {kind}"
            topic = SAFE_TOPICS[i % len(SAFE_TOPICS)]
            return f"chat {first(o).lower()} about {topic}"

        # -- otherwise, go where the people are -------------------------------
        seek = st.get("seek")
        if seek is not None:
            o = sim.byid(seek)
            if o and o.alive and o.location != p.location:
                st["seek"] = None
                return "go " + o.location.split()[-1]
        spots = ["tavern", "square", "mill", "store", "tavern", "post"]
        dest = spots[i % len(spots)]
        cur = p.location.split()[-1].lower()
        if dest == cur:
            return "wait 2"
        return "go " + dest
    return policy


def _suspects(sim, p):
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
        if n:
            rows.append((n, rid))
    rows.sort(reverse=True)
    return rows


# --------------------------------------------------------------------- runner
def run(seed, job, flags="--mystery", max_turns=9000):
    t = Tuning()
    t.pacing.acts_enabled = True
    with_mystery = "--mystery" in flags
    sim = Sim(seed, 0, t, with_mystery=with_mystery, prevent=False)
    p = repl.make_player(sim, job=job)
    policy = casual()

    lines = [f"# A CASUAL 100-DAY LIFE — seed {seed}, {job or 'no trade'}", ""]
    if sim.mystery:
        C = sim.mystery.cast["culprit"]; V = sim.mystery.cast["victim"]
        lines.append(f"## seed {seed} | template={sim.mystery.template} "
                     f"profile={sim.mystery.profile.name}")
        lines.append(f"## (hidden truth) victim={first(V)} culprit={first(C)}")
    lines.append("")

    chron_seen = 0
    day_marks = {}          # day -> list of chronicle lines that landed that day
    milestones = []
    st, stall = {}, 0
    last_day = -1

    for i in range(max_turns):
        d = day_of(sim.tick)
        if d >= 100:
            break
        if d != last_day:
            lines.append(f"\n===== DAY {d} =====")
            last_day = d
        cmd = policy(sim, p, st, i)
        if cmd is None:
            break
        if stall >= 4:
            cmd = "sleep" if (hour_of(sim.tick) >= 21
                              or hour_of(sim.tick) < 5) else "wait 6"
            stall = 0
        before = sim.tick
        try:
            out = repl.execute(sim, p, cmd)
        except Exception as e:
            out = f"(error: {e})"
        stall = stall + 1 if sim.tick == before else 0
        lines.append(f"[D{day_of(sim.tick):02d} {hour_of(sim.tick):02d}h] > {cmd}")
        for ln in out.splitlines():
            lines.append(f"    {ln}")
        for n in sim.player_notices:
            lines.append(f"    ! {n}")
        sim.player_notices.clear()

        # capture the town's own chronicle as it grows
        while chron_seen < len(sim.log):
            tk, cat, text = sim.log[chron_seen]
            chron_seen += 1
            day_marks.setdefault(day_of(tk), []).append((cat, text))

        if sim.player_jailed:
            milestones.append((d, "JAILED " + ("(wrongful)" if
                              sim.player_jailed.get("wrongful") else "(guilty)")))
            lines.append("    ## GAME OVER — jailed")
            break
        if sim.player_slain:
            milestones.append((d, "SLAIN"))
            lines.append("    ## GAME OVER — slain")
            break

    # ---- gather the shape of the life lived
    end_day = day_of(sim.tick)
    spouse = next((first(sim.byid(oid)) for oid, r in p.rels.items()
                   if r.bond == "partner" and sim.byid(oid)), None)
    friends = sum(1 for o in sim.residents if not o.is_player and o.alive
                  and o.rel(p.rid).trust >= sim.tuning.life.friend_trust)
    m = sim.mystery
    myst = "no mystery"
    if m:
        if m.resolved:
            myst = "SOLVED"
        elif m.prevention_claimed:
            myst = "PREVENTED (player-named)"
        elif getattr(m, "event_fired", False):
            myst = "crime happened, unsolved"
        elif m.goal.state == "failed":
            myst = "plot collapsed / false alarm"
        else:
            myst = "unresolved"

    summary = {
        "seed": seed, "job": p.job, "rank": p.job_rank,
        "days": end_day, "wealth": round(p.wealth, 1),
        "standing": round(p.standing(), 1),
        "dwelling": sim.player_dwelling, "comfort": sim.player_comfort,
        "spouse": spouse, "friends": friends,
        "keepsakes": len(getattr(p, "keepsakes", [])),
        "mystery": myst,
        "jailed": bool(sim.player_jailed), "slain": bool(sim.player_slain),
        "deaths": sum(1 for r in sim.residents if not r.alive),
    }

    # ---- write the transcript
    open(os.path.join(HERE, "casual100.log"), "w").write("\n".join(lines) + "\n")

    # ---- write a clean day-by-day chronicle of what happened in town
    ch = [f"# THE CHRONICLE OF THE VALLEY — casual 100-day life (seed {seed})",
          ""]
    if m:
        C = m.cast["culprit"]; V = m.cast["victim"]
        ch.append(f"_Hidden at the start: the trouble circled **{first(V)}**, "
                  f"and the one moving in the dark was **{first(C)}** "
                  f"(template {m.template} / profile {m.profile.name})._")
        ch.append("")
    for day in sorted(day_marks):
        ch.append(f"### Day {day}")
        for cat, text in day_marks[day]:
            ch.append(f"- _{cat}_ — {text}")
        ch.append("")
    open(os.path.join(HERE, "casual100_chronicle.md"), "w").write(
        "\n".join(ch) + "\n")

    # ---- final town report
    open(os.path.join(HERE, "casual100_report.txt"), "w").write(
        "\n".join(sim.report_lines()) + "\n")

    json.dump(summary, open(os.path.join(HERE, "casual100_summary.json"), "w"),
              indent=2)
    return summary, day_marks


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 360
    job = sys.argv[2] if len(sys.argv) > 2 else "barkeep"
    summary, _ = run(seed, job)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
