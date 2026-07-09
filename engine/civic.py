"""
civic.py — civic projects & festival depth (phase 1.9)
======================================================
The Civic Builder pillar (Stardew's community centre, Animal Crossing's town
development) and the Drifter's festival texture. The player LEADS community
undertakings — green the square, mend the old bridge, endow the cabinet, revive
a lost revel, raise a neighbours' watch — and *who pitches in versus who drags
their feet IS the social graph*: a soul that likes you lends a hand, a feud
holds back. A finished work reshapes the town AND heals the threat weather — a
cared-for valley breeds fewer fixations (see threat.daily reading sim.civic_calm).

Festivals gain depth too: while the square is full you can join the seasonal
contest (compete) for standing and a chance to spark a courtship, and reviving
the revel makes the feast-days pull harder.

PLAYER-ONLY: every verb lives in the REPL and every effect flows from player
action, so the headless NPC stream is byte-identical — sim.civic_calm stays 0.0
when no one is playing, and the threat ladder is untouched. State on the sim,
snapshotted:
  sim.civic_progress = {key: effort_so_far}
  sim.civic_done     = [keys]
  sim.civic_calm     = 0.0   (threat-weather cooling; player-only)
  sim.revel_revived  = False (festival-depth unlock)
"""
from .core import first, clamp, clampi


# ---- completion effects (sim, player, project) ---------------------------
def _done_green(sim, player, proj):
    # a greened square lifts the spirits of everyone who passes through it
    from . import moods
    sq = "the Market Square"
    for o in sim.residents:
        if o.alive and not o.is_player and o.location == sq:
            moods.remember(sim, o, "cheer", 0.4, "the new village green")
    sim.town.remember(sq, sim.tick, "the village green was laid out here")
    return "The square is greened — turf, a bench, a young lime tree. Folk " \
           "linger where they used to hurry through."


def _done_bridge(sim, player, proj):
    sim.town.remember("the old bridge", sim.tick, "the old bridge was mended")
    return "The old bridge is sound again. The far lanes — the mill, the " \
           "crossroads — are an easy walk now, and folk fear them less."


def _done_cabinet(sim, player, proj):
    sim.town.remember("the Market Square", sim.tick,
                      "the town cabinet was endowed")
    n = len(sim.town_collection)
    return f"The cabinet is endowed — {n} specimens under glass for the whole " \
           f"valley to wonder at. They'll come from the next parish to see it."


def _done_revel(sim, player, proj):
    sim.revel_revived = True
    sim.town.remember("the Market Square", sim.tick, "the lost revel was revived")
    return "The Lost Revel lives again — a feast-day the grandparents half " \
           "remembered. The square will fill the fuller for it now."


def _done_watch(sim, player, proj):
    sim.town.remember("the Market Square", sim.tick,
                      "the neighbours' watch was raised")
    return "The neighbours' watch is raised — lamps lit, doors looked-in-on, " \
           "a word passed along the lane. Ill intent finds fewer dark corners."


# ---- the projects --------------------------------------------------------
# key, name, blurb, effort (units to finish), calm (raw threat-cooling on
# completion), title, unit ("labour"|"specimen"|"goods"), skill (boosts a
# labour contribution | None), on_done.
PROJECTS = [
    {"key": "green", "name": "The Village Green", "unit": "labour",
     "blurb": "Turf and plant the bare square into a green folk will gather on.",
     "effort": 12, "calm": 0.02, "skill": "farming",
     "title": "Warden of the Green", "on_done": _done_green},
    {"key": "bridge", "name": "Mend the Old Bridge", "unit": "labour",
     "blurb": "Rebuild the crossing to the far ground — the mill, the crossroads.",
     "effort": 16, "calm": 0.03, "skill": "crafting",
     "title": "the Bridge-Mender", "on_done": _done_bridge},
    {"key": "cabinet", "name": "Endow the Cabinet", "unit": "specimen",
     "blurb": "Give the town a real cabinet — specimens under glass for all.",
     "effort": 5, "calm": 0.02, "skill": None,
     "title": "Keeper of the Cabinet", "on_done": _done_cabinet},
    {"key": "revel", "name": "Revive the Lost Revel", "unit": "goods",
     "blurb": "Cater a forgotten feast-day back to life from your own larder.",
     "effort": 6, "calm": 0.02, "skill": None,
     "title": "Master of the Revels", "on_done": _done_revel},
    {"key": "watch", "name": "The Neighbours' Watch", "unit": "labour",
     "blurb": "Rally the town to look out for one another after dark.",
     "effort": 18, "calm": 0.06, "skill": "social",
     "title": "Keeper of the Peace", "on_done": _done_watch},
]
_BY_KEY = {p["key"]: p for p in PROJECTS}


def by_key(key):
    return _BY_KEY.get(key)


# ---- the social graph doing the work -------------------------------------
def disposition(sim, player):
    """Who would lend a hand to your works, and who would drag their feet —
    read straight off the town's feeling toward you (helpers, blockers)."""
    ft = sim.tuning.life.friend_trust
    helpers, blockers = [], []
    for o in sim.residents:
        if not o.alive or o.is_player or sim._is_child(o):
            continue
        r = o.rel(player.rid)
        if r.bond in ("rival", "enemy") or r.affinity <= -25:
            blockers.append(o)
        elif r.trust >= ft or r.affinity >= 15 or r.bond in ("friend", "partner"):
            helpers.append(o)
    return helpers, blockers


def _gate(sim, player, proj):
    """Can a contribution be made now? Returns (ok, reason|payload)."""
    from . import farm, collect
    if proj["unit"] == "specimen":
        found = set().union(*sim.player_collection.values())
        give = sorted(k for k in found if k not in sim.town_collection)
        if not give:
            return False, "the cabinet wants a specimen you've not yet given — " \
                          "forage, fish, or unearth something new first."
        return True, give[0]
    if proj["unit"] == "goods":
        ld = farm.larder(sim)
        have = sorted(k for k, n in ld.items() if n > 0)
        if not have:
            return False, "a feast wants fare — cook or harvest something for " \
                          "your larder first."
        return True, have[0]
    if proj["key"] == "watch":
        need = sim.tuning.civic.watch_friends_needed
        if sim.player_friend_count() < need:
            return False, f"a watch takes trust — you'd want {need} true " \
                          f"friends before folk will keep vigil with you."
    return True, None


def contribute(sim, player, key):
    """Put a shift into a project. Returns (message, ticks)."""
    cv = sim.tuning.civic
    proj = by_key(key)
    if proj is None:
        return ("no such project — see 'projects' for what the town needs.", 0)
    if key in sim.civic_done:
        return (f"{proj['name']} is finished — the town has it by heart now.", 0)
    ok, payload = _gate(sim, player, proj)
    if not ok:
        return (payload, 0)

    helpers, blockers = disposition(sim, player)
    prog = sim.civic_progress
    started = prog.get(key, 0) > 0 or key in sim.civic_done

    if proj["unit"] in ("specimen", "goods"):
        # one tangible offering per shift, consumed from your holding
        from . import farm, collect
        if proj["unit"] == "specimen":
            collect.donate(sim, payload)
            brought = f"you set {payload} under the cabinet glass"
        else:
            farm.take_item(sim, payload, 1)
            brought = f"you bring {payload} to the feast-board"
        gain = 1.0 + 0.15 * len(helpers)
    else:
        from . import skills
        mult = skills.mult(sim, proj["skill"]) if proj["skill"] else 1.0
        gain = cv.contribute_base * mult \
            + cv.helper_effort * len(helpers) - cv.blocker_drag * len(blockers)
        gain = max(cv.min_gain, gain)
        if proj["skill"]:
            skills.grant(sim, proj["skill"], player)
        brought = "you put your back into it"

    prog[key] = min(proj["effort"], prog.get(key, 0.0) + gain)
    player.reputation = clampi(player.reputation + cv.contribute_reputation,
                               -50, 50)

    if not started:
        sim.chron("event", f"{first(player)} has taken up a town work — "
                           f"{proj['name']}.")

    hands = ""
    if helpers:
        who = first(sorted(helpers, key=lambda o: o.rel(player.rid).affinity,
                           reverse=True)[0])
        more = f" and {len(helpers) - 1} others" if len(helpers) > 1 else ""
        hands = f" {who}{more} lend a hand."
    if blockers:
        hands += f" {len(blockers)} hang back, arms folded."

    if prog[key] >= proj["effort"]:
        return (_complete(sim, player, proj) + hands, cv.contribute_hours * _TPH(sim))

    left = proj["effort"] - prog[key]
    bar = _bar(prog[key], proj["effort"])
    return (f"{brought}. {proj['name']}: {bar}  (about {left:.0f} more to go)."
            f"{hands}", cv.contribute_hours * _TPH(sim))


def _complete(sim, player, proj):
    cv = sim.tuning.civic
    sim.civic_done.append(proj["key"])
    sim.civic_calm = getattr(sim, "civic_calm", 0.0) + proj["calm"] * cv.calm_mult
    player.reputation = clampi(player.reputation + cv.complete_reputation, -50, 50)
    if proj["title"] not in sim.player_titles:
        sim.player_titles.append(proj["title"])
    from . import legacy                     # the line remembers a civic honour
    legacy.note_title(sim, player, proj["title"])
    from . import moods
    moods.remember(sim, player, "pride", 0.8, f"seeing {proj['name']} finished")
    tail = proj["on_done"](sim, player, proj)
    sim.chron("event", f"{proj['name']} is finished — the town owes "
                       f"{first(player)} for it.")
    return f"★ CIVIC WORK DONE — {proj['name']}. {tail} You are named " \
           f"{proj['title']}, and the valley breathes a little easier."


# ---- festival depth ------------------------------------------------------
def festival_now(sim):
    return sim.tick < getattr(sim, "festival_until", -1)


# seasonal contest: name, and the skill that gives an edge
CONTESTS = {
    "spring": ("the maypole dance", "social"),
    "summer": ("the produce show", "farming"),
    "autumn": ("the harvest-home contest", "cooking"),
    "winter": ("the wassail-song", "social"),
}


def compete(sim, player):
    """Enter the season's festival contest. Returns (message, ticks). One go per
    feast-day; skill gives the edge; a win may spark a courtship."""
    cv = sim.tuning.civic
    if not festival_now(sim):
        return ("there's no festival on just now — the contest wants a "
                "feast-day and the square full.", 0)
    if player.location != "the Market Square":
        return ("the contest is in the square, where the whole town is.", 0)
    if getattr(sim, "_civic_last_compete", -1) == sim.festival_until:
        return ("you've had your turn at today's contest — enjoy the revel.", 0)
    sim._civic_last_compete = sim.festival_until

    from . import skills, moods
    from .farm import season_now
    name, skill = CONTESTS.get(season_now(sim), ("the games", "social"))
    edge = skills.mult(sim, skill) - 1.0            # 0.0 .. ~0.6
    revel = 0.15 if getattr(sim, "revel_revived", False) else 0.0
    roll = sim.stream("civic").random() + edge + revel
    won = roll >= 0.75

    if won:
        prize = cv.compete_reputation * (1.0 + revel)
        player.reputation = clampi(player.reputation + prize, -50, 50)
        moods.remember(sim, player, "pride", 0.7, f"winning {name}")
        sim.chron("event", f"{first(player)} carried the day at {name}.")
        spark = _spark_courtship(sim, player)
        return (f"You throw yourself into {name} — and win! The square cheers; "
                f"folk think the better of you.{spark}",
                cv.compete_hours * _TPH(sim))
    moods.remember(sim, player, "cheer", 0.4, f"the fun of {name}")
    return (f"You take your turn at {name}. No prize today, but the doing of "
            f"it was its own reward — and folk saw you try.",
            cv.compete_hours * _TPH(sim))


def _spark_courtship(sim, player):
    """A festival win under the lanterns may warm a present admirer to you."""
    rt = sim.tuning.romance
    here = [o for o in sim.residents
            if o.alive and not o.is_player and not sim._is_child(o)
            and o.location == "the Market Square" and sim.tick >= o.travel_until
            and not sim._partnered(o)
            and o.rel(player.rid).affinity >= rt.court_min_affinity]
    if not here:
        return ""
    who = max(here, key=lambda o: o.rel(player.rid).affinity)
    r = who.rel(player.rid)
    r.affinity = clampi(r.affinity + rt.court_attraction_gain)
    return f" And {first(who)}, watching, catches your eye across the square."


# ---- helpers -------------------------------------------------------------
def _bar(done, total, width=10):
    n = int(round(width * done / total)) if total else 0
    return "[" + "#" * n + "·" * (width - n) + f"] {done:.0f}/{total}"


def _TPH(sim):
    from .core import TICKS_PER_HOUR
    return TICKS_PER_HOUR


def journal_lines(sim, player):
    lines = ["CIVIC PROJECTS  (lead a work with 'contribute <name>')"]
    for p in PROJECTS:
        done = p["key"] in sim.civic_done
        prog = sim.civic_progress.get(p["key"], 0.0)
        star = "★" if done else ("·" if prog <= 0 else "…")
        state = "finished" if done else _bar(prog, p["effort"])
        lines.append(f" {star} {p['name']}  {state}")
        lines.append(f"      {p['blurb']}")
    if festival_now(sim):
        lines.append("")
        lines.append("  ✦ A festival is on — join the contest with 'compete'.")
    return lines
