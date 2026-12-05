#!/usr/bin/env python3
"""
Hollow Hearth — the playable investigator (headless)
====================================================
You are a newcomer lodging at the Tavern — with a trade to keep, rent falling
due, and a body that tires and hungers. Live in the town, listen, ask, follow,
search — fill a casebook, work the board, and accuse. There is no clock on
the town: it keeps living whether or not you solve anything. But the town
watches you exactly as you watch it: what you do leaves sightings, traces,
and talk — and enough evidence puts YOU in the lock-up.

    python3 sim.py 42 --mystery --play            # endless
    python3 sim.py 42 7 --mystery --play          # a bounded week

Every command is a plain function `(sim, player, args) -> (text, ticks)`, so
bot players (bots.py) drive exactly the same interface a human does.

Commands:
  look                       who and what is here — and who passes on the lanes
  map                        the town, the lanes, and everyone you can see
  go <place>                 travel (try: go tavern / go mill / go square)
  wait <hours>               let time pass (recovers nothing)
  sleep [hours]              sleep — in your room, or rough if you've lost it
  eat                        a meal at the Tavern (costs coin; scraps if broke)
  work                       work your shift (earn the wage; your job is a lens)
  pay rent                   settle arrears and win your room back
  talk <name>                pass the time; they may share what they've heard
  chat <name> about <topic>  life, work, family, friends, enemies, the past,
                             or another name — learn who people really are
  treat <name>               stand them a drink at the Tavern (warms them to you)
  console <name>             comfort someone low, grieving, or afraid
  tend <name>                sit with the ill — a kindness, sometimes a mend
  apologize to <name>        own your part; drain a grievance, repair a bond
  reconcile <name> and <name>  broker peace between two who are at odds
  invite <name>              draw them to a gathering or home — a shared evening
  share [dish] with <name>   give them a meal of your own cooking
  praise <name>              a good word about town lifts their standing
  defend <name>              stand up for them against the talk
  ask <name> about <name>    pull what they know about someone (they can lie)
  ask <name> about case      press them on the disappearance
  follow <name>              shadow someone for a few hours (they may notice)
  search [place]             look for documents/objects where you stand
  routine <name>             what YOUR sightings say about someone's habits
  home [rent|buy]            the dwelling ladder: room -> cottage -> your own
  furnish                    make the cottage yours (sleep better)
  decorate                   charm beyond comfort — a homely place lifts the heart
  furniture / place <name>   the catalogue of named pieces; set one in its room
                             (styles — a room all of a piece reads handsome)
  rooms                      your home room by room, its character & how it reads
  host                       friends round for the evening (warmth & standing
                             scale with how handsome your home is)
  family                     your household — spouse, children, how they're raised
  child                      you and your spouse welcome a child
  teach <child> <subject>    raise a child in a virtue (shapes who they become)
  play [child]               play with a child — a happy childhood, a lasting bond
  legacy                     your family line — its name, renown, and generations
  garden                     plant and tend your patch (free meals, quiet head)
  give <name> a <thing>      press a token on someone dear (suit it to their nature)
  treasures                  what you hold dear (and what a night-thief could take)
  forage                     gather wild plants & mushrooms (open ground, in season)
  fish                       cast a line at the millpond or the old bridge
  catalogue                  what you've found of the valley — flora, fauna, relics
  donate <name>              give a specimen to the town's cabinet
  folklore                   the valley's legends — tales heard, and cold cases
  hear                       hear a legend from an elder (or sense one on haunted
                             ground) — some are old crimes half-forgotten
  lay <legend>               lay a cold case to rest (know it, hold its token,
                             stand where it lies)
  projects                   the town's works — what's afoot, and how far along
  contribute <name>          lead a civic work (who helps you IS the town's regard;
                             a finished work heals the valley's darker weather)
  compete                    join the seasonal contest while a festival's on
  plant <crop> / harvest     work seasonal rows (turnips, herbs, flax, pumpkins…)
  coop <hen|goat> / feed     keep beasts that give if fed daily
  adopt <dog|cat> [name]     take in a companion (feed / walk it; a dog guards,
                             a cat brings home odd finds)
  walk / companion           walk your companion, or see how it fares
  letters / reply <name>     read friendly post; write back (a slow, warm bond)
  send <name> <thing>        post a care package — your cooking or a keepsake
  hobbies / perform <hobby>  the fiddle, a song, a tale, whittling — play them to
                             a room to move it and earn standing (best at a
                             fitting gathering, or a festival)
  travel [place]             a day's journey beyond the valley — a market town,
                             the autumn fair, the coast. Sell your wares dearer,
                             and hear the wider world (a fled culprit, sighted)
  cook <dish> / craft <good> the larder into meals & goods (some giftable)
  sell <item> [n]            sell produce & wares at market (a living of your own)
  larder                     your holding: larder, rows, coop
  apply <trade>              take up different work (deputy needs trust)
  court <name> / propose     a courtship, and maybe a household — court a soul
                             already spoken for (or court while wed) and it is
                             no courtship but an AFFAIR, with all its danger
  leave <name>               end your own marriage (they keep the home if it's
                             theirs; you take a room back at the Tavern)
  confront <name>            have it out with a straying spouse or their lover —
                             a public scene that may shatter the affair
  forgive <name>             let go of the jealousy, and warm back toward them
  favors                     what the town has asked of you
  lend <name>                make good on a neighbour's asked-for loan
  deliver <name>             hand over a parcel you were trusted with
  whereabouts <name>         take a statement about the crime night (alibi)
  report <name>              lay your evidence before the constable
  warn <name>                tell someone you fear for them (they must trust you)
  spread <name>              plant an ugly rumor about someone (you become a liar)
  rummage <name>             go through their midden and yard (risky)
  mail                       open letters at the Post Office (risky — unless
                             it is your counter)
  breakin <name>             enter their cottage uninvited (very risky)
  skills                     your practised skills — they grow with the doing
  aspirations                your journal of soft goals — the arcs of a life
  aspire <name>              set your heart on one (roots, trade, beloved, …)
  memoir / note <text>       your memory book — moments of a life, kept & jotted
  bonds                      your circle by friendship tier (acquaintance→bosom)
  match <name> and <name>    introduce two unattached souls — spark a courtship
  casebook                   everything you hold, with sources & contradictions
  board                      claims per suspect: motive / means / opportunity
  accuse <name>              stake your name on it — before or after the crime
  status | help | quit
"""

import sys

from engine.core import (first, tidy, clamp, clampi, contradicts, drama, stamp, is_night,
                  day_of, phase_of, hour_of, TICKS_PER_HOUR, TICKS_PER_DAY)
from engine import rumor
from engine import justice

JOBS = {
    "barkeep":    {"place": "the Tavern", "start": 17, "end": 22,
                   "blurb": "evenings at the taps — the whole room talks"},
    "post clerk": {"place": "the Post Office", "start": 8, "end": 12,
                   "blurb": "mornings at the counter — letters cross it"},
    "farmhand":   {"place": "the Fields", "start": 7, "end": 12,
                   "blurb": "mornings in the open — you see the lanes"},
    "baker's help": {"place": "the Bakery", "start": 5, "end": 11,
                     "blurb": "the dawn queue — half the town, half awake"},
    "gravedigger's help": {"place": "the Churchyard", "start": 8, "end": 14,
                           "blurb": "old ground — and old stories"},
    "deputy":     {"place": "the Watch House", "start": 9, "end": 15,
                   "blurb": "the constable's right hand (must be trusted)"},
}
RANK_NAMES = {1: "", 2: "trusted", 3: "master"}


# ------------------------------------------------------------------ plumbing
def make_player(sim, name="Rue Vessel", job=""):
    from engine.core import Resident
    rid = max(r.rid for r in sim.residents) + 1
    p = Resident(rid, name, "?", 30, ["curious"], "newcomer", "", 0, 0,
                 home="the Tavern")
    p.is_player = True
    p.short = name.split()[0]
    p.faction = "newcomer"
    p.wealth = 20.0
    p.needs = {"energy": 0.95, "hunger": 0.9, "social": 0.8, "fun": 0.8}
    p.location = "the Tavern"
    p.action = "idle"
    p.job = job if job in JOBS else ""
    sim.residents.append(p)
    return p


def advance(sim, ticks, player=None):
    lt = sim.tuning.life
    for _ in range(max(0, ticks)):
        sim.step()
        if sim.player_jailed or sim.player_slain:
            return
        if (player is not None and player.alive and player.action != "sleep"
                and player.needs["energy"] <= lt.collapse_floor):
            _collapse(sim, player)


def _collapse(sim, player):
    lt = sim.tuning.life
    player.action = "sleep"
    for _ in range(lt.collapse_hours * TICKS_PER_HOUR):
        sim.step()
        if sim.player_jailed or sim.player_slain:
            break
    player.action = "idle"
    sim.player_notices.append(
        f"Exhaustion took you — you dropped where you stood and lost "
        f"{lt.collapse_hours} hours. ({stamp(sim.tick)})")


def _find(sim, query, exclude_player=True):
    q = query.strip().lower()
    if not q:
        return None
    for r in sim.residents:
        if exclude_player and r.is_player:
            continue
        names = {r.name.lower(), first(r).lower(), r.name.split()[0].lower()}
        if q in names or any(n.startswith(q) for n in names):
            return r
    return None


def _find_place(sim, query):
    q = query.strip().lower()
    if not q:
        return None
    for name in sim.town.places:
        n = name.lower()
        if q == n or q in n.replace("the ", "").split() or q in n:
            return name
    return None


def _pos(sim, r):
    return sim.town.position(r, sim.tick)


def _dist(a, b):
    if a is None or b is None:
        return 999.0
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def _present(sim, player):
    return [o for o in sim.residents
            if o.alive and not o.is_player and o.location == player.location
            and sim.tick >= o.travel_until and o.action != "sleep"]


def _passersby(sim, player):
    """People walking the lanes within sight of where you stand."""
    st = sim.tuning.spatial
    me = _pos(sim, player)
    out = []
    for o in sim.residents:
        if not o.alive or o.is_player or sim.tick >= o.travel_until:
            continue
        if _dist(_pos(sim, o), me) <= st.sight_radius:
            out.append(o)
    return out


def _reachable(sim, player, o):
    """Here, or close enough on the lane to hail — kills the churn where
    someone listed by `look` is 'not here' one command later."""
    if o is None or not o.alive or o.action == "sleep":
        return False
    if o.location == player.location and sim.tick >= o.travel_until:
        return True
    st = sim.tuning.spatial
    if _dist(_pos(sim, o), _pos(sim, player)) <= st.hail_radius:
        o.travel_until += st.hail_pause_ticks     # they pause for you
        o.busy_until = max(o.busy_until, o.travel_until)
        return True
    return False


def _trust_tier(sim, player, o):
    lt = sim.tuning.life
    t = o.rel(player.rid).trust
    if t >= lt.confidant_trust:
        return "confidant"
    if t >= lt.friend_trust:
        return "friend"
    return "acquaintance"


# ------------------------------------------------------------------ commands
def cmd_look(sim, player, args):
    from engine import venues
    p = sim.town.places[player.location]
    lines = [f"{p.name} ({p.privacy}{', ' + ', '.join(p.tags) if p.tags else ''})"]
    av = venues.active(sim)
    if av and av["place"] == player.location:
        lines.append(f"  ✦ {av['name']} is in full swing here — 'join' to take part")
    folk = _present(sim, player)
    if folk:
        for o in folk:
            lines.append(f"  {first(o)} the {o.role} — {o.action}")
    else:
        lines.append("  no one about")
    for o in _passersby(sim, player):
        player.observe(sim.tick, o.rid, "the lanes", "passing")
        frm = f" from {o.travel_from}" if o.travel_from else ""
        lines.append(f"  ~ {first(o)} passes on the lane{frm}, "
                     f"bound for {o.location}")
    if p.memories:
        t, txt = p.memories[-1]
        lines.append(f"  (you recall: “{txt}”)")
    return "\n".join(lines), 1


def cmd_map(sim, player, args):
    town = sim.town
    xs = [p.x for p in town.places.values()]
    ys = [p.y for p in town.places.values()]
    x0, x1 = min(xs) - 1, max(xs) + 1
    y0, y1 = min(ys) - 1, max(ys) + 1
    W, H = 64, 24
    grid = [[" "] * W for _ in range(H)]

    def cell(x, y):
        cx = int((x - x0) / (x1 - x0) * (W - 1))
        cy = int((y1 - y) / (y1 - y0) * (H - 1))
        return max(0, min(W - 1, cx)), max(0, min(H - 1, cy))

    for a, nbrs in town.roads.items():
        for b in nbrs:
            pa, pb = town.places[a], town.places[b]
            steps = max(2, int(town.dist(a, b) * 3))
            for i in range(steps + 1):
                t = i / steps
                cx, cy = cell(pa.x + (pb.x - pa.x) * t,
                              pa.y + (pb.y - pa.y) * t)
                if grid[cy][cx] == " ":
                    grid[cy][cx] = "·"
    legend = []
    marks = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    i = 0
    for name, p in town.places.items():
        cx, cy = cell(p.x, p.y)
        if p.kind == "home":
            if grid[cy][cx] in " ·":
                grid[cy][cx] = "+"
        else:
            grid[cy][cx] = marks[i % len(marks)]
            legend.append(f"{marks[i % len(marks)]} {name}")
            i += 1
    seen = []
    for o in sim.residents:
        if o.is_player or not o.alive:
            continue
        po = _pos(sim, o)
        if po is None:
            continue
        if (o.location == player.location and sim.tick >= o.travel_until) \
                or _dist(po, _pos(sim, player)) <= sim.tuning.spatial.sight_radius:
            cx, cy = cell(*po)
            if grid[cy][cx] in " ·+":
                grid[cy][cx] = "*"
            seen.append(first(o))
    me = _pos(sim, player)
    if me:
        cx, cy = cell(*me)
        grid[cy][cx] = "@"
    lines = ["".join(row).rstrip() for row in grid]
    cols, colw = 3, 24
    leg_lines = []
    for j in range(0, len(legend), cols):
        leg_lines.append("  " + "".join(f"{s:<{colw}}" for s in legend[j:j + cols]).rstrip())
    out = ["THE TOWN  (@ you, * someone you can see, + a cottage, · a lane)"]
    out += lines + leg_lines
    if seen:
        out.append("  in sight: " + ", ".join(seen))
    return "\n".join(out), 1


def cmd_go(sim, player, args):
    q = args.strip().lower()
    if q in ("home", "my home", "my cottage", "my room", "back home",
             "cottage", "the cottage", "room", "the room",
             "house", "the house", "my house") \
            and player.home:
        dest = player.home
    else:
        dest = _find_place(sim, args)
    if not dest:
        opts = [n for n, p in sim.town.places.items() if p.kind != "home"]
        if player.home and player.home not in opts:
            opts = [player.home] + opts   # your own door is always a place
        return f"nowhere called '{args}' (try: " + ", ".join(opts) + ")", 0
    p = sim.town.places[dest]
    outside = False
    if not p.can_admit(player, sim.town):
        if p.kind == "home":
            outside = True                # you can stand in anyone's yard
        else:
            return f"you are not welcome in {dest}.", 1
    ticks = sim.town.travel_ticks(player.location, dest)
    if dest != player.location:
        player.travel_from = player.location
        player.travel_started = sim.tick
    player.location = dest
    player.travel_until = sim.tick + ticks
    if outside:
        return f"you make your way to {dest} and loiter by the fence — " \
               f"you are not welcome inside.", max(1, ticks)
    return f"you make your way to {dest}.", max(1, ticks)


def cmd_wait(sim, player, args):
    try:
        hours = max(1, min(24, int(args or "1")))
    except ValueError:
        hours = 1
    # time among folk lifts the spirits; time alone does not. This is the
    # standing lever against the "worn down" slump — a drink and the room.
    lively = player.location in ("the Tavern", "the Market Square")
    festival = sim.tick < getattr(sim, "festival_until", -1) or \
        (getattr(sim, "gathering", None) is not None)
    if lively or festival:
        player.needs["fun"] = clamp(player.needs["fun"] + 0.05 * hours)
        player.needs["social"] = clamp(player.needs["social"] + 0.04 * hours)
        where = "amid the festival" if festival and not lively \
            else "among folk — a drink, the mood of the room lifts you"
        return f"you let {hours} hour(s) pass {where}.", hours * TICKS_PER_HOUR
    return f"you let {hours} hour(s) pass, watching the town move.", \
        hours * TICKS_PER_HOUR


def cmd_sleep(sim, player, args):
    try:
        hours = max(1, min(14, int(args)))
    except (ValueError, TypeError):
        # a bare `sleep` aims for a normal night, waking near 07:00 — but a
        # daytime lie-down is a capped rest, not a plunge into the small hours.
        to_dawn = (7 - hour_of(sim.tick)) % 24
        hours = to_dawn if 0 < to_dawn <= 10 else 8
        # and it shouldn't run hunger to nothing while you're unconscious —
        # wake early enough to still have a sliver left to go eat.
        lt = sim.tuning.life
        hunger_decay_hr = sim.tuning.needs.hunger_decay \
            * lt.hunger_decay_mult * TICKS_PER_HOUR
        if hunger_decay_hr > 0:
            floor_hours = int(player.needs["hunger"] / hunger_decay_hr)
            hours = max(1, min(hours, floor_hours))
    # the shift bell: a working soul does not sleep through their own
    # shift — sleep is capped to wake at the hour work begins, unless
    # that day's shift is already worked.
    bell = ""
    if player.job and not player.job_fired:
        job = JOBS[player.job]
        to_shift = (job["start"] - hour_of(sim.tick)) % 24
        if 0 < to_shift < hours:
            wake_tick = sim.tick + to_shift * TICKS_PER_HOUR
            if day_of(wake_tick) not in sim.player_worked:
                hours = to_shift
                bell = f"\n  the habit of the {player.job}'s bell wakes " \
                       f"you — your shift is starting."
    rough = player.homeless or player.location != player.home
    player.action = "sleep"
    advance(sim, hours * TICKS_PER_HOUR, player)
    player.action = "idle"
    e = player.needs["energy"]
    if rough:
        where = f"rough, at {player.location}" + (" (no room to your name)"
                                                  if player.homeless else "")
    elif player.home == "the Tavern":
        where = "in your room at the Tavern"
    else:
        where = f"in your own bed at {player.home}"
    nudge = "\n  you wake hungry — best eat before the day runs you down." \
        if player.needs["hunger"] < 0.2 else ""
    return f"you sleep {hours} hour(s) {where}. " \
           f"Energy {e:.0%}, hunger {player.needs['hunger']:.0%}." \
           f"{bell}{nudge}", 0


def cmd_eat(sim, player, args):
    lt = sim.tuning.life
    from engine import farm
    # your own cooking, if you have any put by — the best meal there is
    dish = next((d for d in sorted(farm.COOK, key=lambda x: -farm.COOK[x][1])
                 if farm.have(sim, d)), None)
    if dish and (not args or args.strip().lower() in ("larder", dish, "cooking")):
        from engine import skills
        farm.take_item(sim, dish)
        player.needs["hunger"] = clamp(player.needs["hunger"]
                                       + farm.dish_recovery(dish)
                                       * skills.mult(sim, "cooking"))
        player.needs["fun"] = clamp(player.needs["fun"] + 0.08)
        player.action = "eat"; advance(sim, 3, player); player.action = "idle"
        return f"you sit to your own {dish} — nothing store-bought tastes so " \
               f"good. Hunger {player.needs['hunger']:.0%}.", 0
    g = sim.player_garden
    if (player.location == player.home and player.home != "the Tavern"
            and g and g.get("mature") and not g.get("withered")):
        player.needs["hunger"] = clamp(player.needs["hunger"]
                                       + lt.meal_recovery)
        player.needs["fun"] = clamp(player.needs["fun"] + 0.05)
        player.action = "eat"
        advance(sim, 3, player)
        player.action = "idle"
        return f"a meal from your own garden — costs nothing, tastes " \
               f"better for it. Hunger {player.needs['hunger']:.0%}.", 0
    if player.location == "the Market Square" \
            and sim.tick < getattr(sim, "festival_until", -1):
        player.needs["hunger"] = clamp(player.needs["hunger"]
                                       + lt.meal_recovery)
        player.needs["fun"] = clamp(player.needs["fun"] + 0.08)
        player.action = "eat"
        advance(sim, 2, player)
        player.action = "idle"
        return f"festival fare — sweet cakes and cider, free for the " \
               f"asking. Hunger {player.needs['hunger']:.0%}.", 0
    if player.location != "the Tavern":
        return "meals are had at the Tavern — or from a garden of your own.", 1
    keeper = next((r for r in sim.residents
                   if r.role == "tavern keeper" and r.alive), None)
    if player.wealth >= lt.meal_price:
        player.wealth -= lt.meal_price
        if keeper:
            keeper.wealth += lt.meal_price
        player.needs["hunger"] = clamp(player.needs["hunger"]
                                       + lt.meal_recovery)
        player.needs["social"] = clamp(player.needs["social"] + 0.1)
        player.action = "eat"
        advance(sim, 3, player)
        player.action = "idle"
        return f"a hot meal (£{lt.meal_price:g}). Hunger " \
               f"{player.needs['hunger']:.0%}; £{player.wealth:.1f} left.", 0
    player.needs["hunger"] = clamp(player.needs["hunger"]
                                   + lt.scraps_recovery)
    player.action = "eat"
    advance(sim, 3, player)
    player.action = "idle"
    return "no coin — you make do with scraps and charity. " \
           f"Hunger {player.needs['hunger']:.0%}.", 0


def cmd_labor(sim, player, args):
    """Day-labour: odd work for a pittance, always there for the jobless — the
    survival floor. No post to be dismissed from, but poor pay, and only a
    stint a day."""
    lt = sim.tuning.life
    if player.job and not player.job_fired:
        return f"you have a trade — {player.job}'s work pays better than odd " \
               f"jobs. (work)", 0
    if day_of(sim.tick) in sim.player_labored:
        return "you've done your day's labouring already — hands need a rest.", 0
    h = hour_of(sim.tick)
    if not (6 <= h < 19):
        return "no one hires day-hands after dark — come back in the light.", 1
    hours = lt.day_labor_hours
    player.action = "work"
    advance(sim, hours * TICKS_PER_HOUR, player)
    player.action = "idle"
    pay = round(lt.day_labor_wage * hours, 1)
    player.wealth += pay
    sim.player_labored.add(day_of(sim.tick))
    return f"you take what work there is — hauling, mending, fetching — for " \
           f"£{pay:g}. Honest, if meagre. £{player.wealth:.1f} in hand.", 0


def cmd_work(sim, player, args):
    lt = sim.tuning.life
    if not player.job:
        return "you have no trade — but there is always day-labour for the " \
               "willing. (labor)", 0
    if player.job_fired:
        return f"you were dismissed from the {player.job}'s post. That door " \
               f"is closed.", 0
    job = JOBS[player.job]
    if player.location != job["place"]:
        return f"your work is at {job['place']} " \
               f"({job['start']:02d}:00–{job['end']:02d}:00).", 1
    h = hour_of(sim.tick)
    if not (job["start"] <= h < job["end"]):
        early = (job["start"] - h) % 24
        if 0 < early <= 2:               # close enough: wait for the bell
            advance(sim, early * TICKS_PER_HOUR
                    - sim.tick % TICKS_PER_HOUR, player)
        else:
            return f"no work now — your shift runs " \
                   f"{job['start']:02d}:00–{job['end']:02d}:00.", 1
    lines = []
    hours = 0
    while hour_of(sim.tick) < job["end"] and player.alive \
            and not sim.player_jailed:
        player.action = "work"
        _job_perk(sim, player, lines)
        advance(sim, TICKS_PER_HOUR, player)
        hours += 1
        if hours >= 10:
            break
    player.action = "idle"
    mt = sim.tuning.mastery
    mult = 1.0 + mt.rank_wage_mult * (player.job_rank - 1)
    pay = round(lt.wage_per_hour * hours * mult, 1)
    player.wealth += pay
    sim.player_worked.add(day_of(sim.tick))
    player.missed_shifts = 0
    player.job_shifts += 1
    head = f"you work the {player.job}'s shift ({hours}h) and earn £{pay:g}. " \
           f"£{player.wealth:.1f} in your pocket."
    if player.job_rank == 1 and player.job_shifts >= mt.rank2_shifts:
        player.job_rank = 2
        lines.append(f"  you are TRUSTED at the {player.job}'s work now — "
                     f"better wages, and doors open a little wider.")
    elif player.job_rank == 2 and player.job_shifts >= mt.rank3_shifts:
        player.job_rank = 3
        lines.append(f"  you have MASTERED the {player.job}'s trade — the "
                     f"wage of it, and everything the work lets you see.")
    return "\n".join([head] + lines), 0


def _job_perk(sim, player, lines):
    """Each job is a lens: an hour worked can yield intel of its own kind.
    Rank sharpens the lens; rank 3 opens the trade's inner books."""
    lt, mt = sim.tuning.life, sim.tuning.mastery
    boost = 1.0 + mt.rank_perk_mult * (player.job_rank - 1)
    if player.job in ("barkeep", "baker's help"):
        patrons = _present(sim, player)
        sim.rng.shuffle(patrons)
        for o in patrons[:2]:
            if sim.rng.random() < lt.barkeep_overhear * boost:
                before = set(player.knows)
                rumor.maybe_share(sim, o, player)
                for lin in set(player.knows) - before:
                    lines.append(f"  overheard, from {first(o)}: "
                                 f"“{player.knows[lin].text()}”")
        if player.job == "barkeep" and player.job_rank >= 3 \
                and sim.rng.random() < mt.books_fact_chance:
            debts = [(i, e) for i, e in enumerate(sim.ledger)
                     if e.kind == "debt" and e.active and e.b >= 0
                     and ("books", i) not in sim.player_chats
                     and sim.byid(e.a) and sim.byid(e.b)]
            if debts:
                i, e = sim.rng.choice(debts)
                sim.player_chats[("books", i)] = sim.tick
                a = sim.byid(e.a)
                f = rumor.inject(sim, a.name, "was seen talking with",
                                 first(sim.byid(e.b)), "the Tavern",
                                 "over the slate", [player], juiciness=0.55,
                                 subject_rid=e.a, object_rid=e.b,
                                 note=f"The tavern's books know: {e.text}")
                lines.append(f"  the slate never lies: “{f.text()}”")
    elif player.job == "gravedigger's help":
        if sim.rng.random() < lt.clerk_letter_chance * boost:
            evs = [(i, e) for i, e in enumerate(sim.ledger)
                   if e.tick < 0 and e.text
                   and ("graves", i) not in sim.player_chats]
            if evs:
                i, e = sim.rng.choice(evs)
                sim.player_chats[("graves", i)] = sim.tick
                lines.append(f"  old ground gives up an old story: "
                             f"“{e.text}”")
                who = sim.byid(e.a)
                if who:
                    rumor.inject(sim, who.name, "was seen talking with",
                                 "the past", "the Churchyard", "long ago",
                                 [player], juiciness=0.45,
                                 subject_rid=e.a, object_rid=e.b,
                                 note=f"Grave-talk: {e.text}")
    elif player.job == "deputy":
        constable = next((r for r in sim.residents
                          if r.role == "constable" and r.alive), None)
        if constable and sim.rng.random() < lt.clerk_letter_chance * boost:
            unknown = [f for f in constable.knows.values()
                       if f.lineage not in player.knows
                       and f.juiciness >= 0.5]
            if unknown:
                f = sim.rng.choice(unknown).copy()
                f.heard_from = constable.rid
                rumor.receive(sim, player, f)
                lines.append(f"  {first(constable)} thinks aloud over the "
                             f"day-book: “{f.text()}”")
    elif player.job == "post clerk":
        if sim.rng.random() < lt.clerk_letter_chance:
            evs = [(i, e) for i, e in enumerate(sim.ledger)
                   if e.b >= 0 and ("letters", i) not in sim.player_chats
                   and ("lettertext", e.text) not in sim.player_chats
                   and sim.byid(e.a) and sim.byid(e.b)]
            if evs:
                i, e = sim.rng.choice(evs)
                sim.player_chats[("letters", i)] = sim.tick
                sim.player_chats[("lettertext", e.text)] = sim.tick
                a = sim.byid(e.a)
                f = rumor.inject(sim, a.name, "was seen talking with",
                                 first(sim.byid(e.b)), "the Post Office",
                                 "by letter", [player], juiciness=0.55,
                                 subject_rid=e.a, object_rid=e.b,
                                 note=f"A letter across the counter hints: "
                                      f"{e.text}")
                lines.append(f"  a letter crosses the counter: “{f.text()}”")
        if sim.mystery and sim.rng.random() < lt.clerk_case_mail_chance:
            c = sim.mystery.search(sim, player, "the Post Office")
            if c:
                lines.append(f"  among the post, it is THERE: “{c.text}”")
    elif player.job == "farmhand":
        me = _pos(sim, player)
        named = []
        for o in sim.residents:
            if o.is_player or not o.alive or sim.tick >= o.travel_until:
                continue
            if _dist(_pos(sim, o), me) <= lt.farmhand_sight_radius:
                player.observe(sim.tick, o.rid, "the lanes", "passing")
                named.append(f"{first(o)} (for {o.location})")
        if named:
            lines.append("  from the field you mark: " + ", ".join(named[:4]))


def cmd_pay(sim, player, args):
    lt = sim.tuning.life
    if "rent" not in (args or "rent"):
        return "pay rent — that is the only bill you carry.", 0
    if sim.player_arrears <= 0:
        return "you owe nothing at present. Rent falls due weekly.", 0
    if player.wealth <= 0:
        return f"you owe £{sim.player_arrears:g} and haven't a penny to put "\
               f"against it. (earn with 'work' or day-'labor'; the parish helps "\
               f"the destitute)", 0
    # pay down what you can — a debt need never be all-or-nothing, so a hard-up
    # lodger can chip away at the arrears rather than being trapped by them.
    keeper = next((r for r in sim.residents
                   if r.role == "tavern keeper" and r.alive), None)
    owed = sim.player_arrears
    paid = min(player.wealth, owed)
    player.wealth -= paid
    sim.player_arrears = round(owed - paid, 2)
    if keeper:
        keeper.wealth += paid
        keeper.rel(player.rid).affinity = clampi(
            keeper.rel(player.rid).affinity + (6 if sim.player_arrears <= 0 else 3))
    if sim.player_arrears <= 0:
        sim.player_arrears = 0.0
        player.homeless = False
        return f"you settle the last of it — £{paid:g}. Your room is yours " \
               f"again.", 2
    return f"you put £{paid:g} toward the £{owed:g} you owed; £" \
           f"{sim.player_arrears:g} still to find, but the keeper nods — you're " \
           f"trying. (keep at it)", 2


def cmd_talk(sim, player, args):
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to talk to.", 1
    before = set(player.knows)
    rumor.maybe_share(sim, o, player)
    rumor.maybe_share(sim, o, player)
    sim._adj(player, o, aff=2, trust=1)
    sim._adj(o, player, aff=2, trust=1)
    player.needs["social"] = clamp(player.needs["social"] + 0.12)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.05)
    new = [player.knows[l] for l in set(player.knows) - before]
    if new:
        return f"{first(o)} leans in: “{new[0].text()}”", \
            sim.tuning.player.talk_ticks
    return f"you pass the time with {first(o)}; nothing new surfaces.", \
        sim.tuning.player.talk_ticks


TOPICS = ("life", "work", "family", "friends", "enemies", "past")


def cmd_chat(sim, player, args):
    if " about " not in args:
        return "chat <name> about <life|work|family|friends|enemies|past|a name>", 0
    who, _, topic = args.partition(" about ")
    o = _find(sim, who)
    if not _reachable(sim, player, o):
        return "they are not here to chat with.", 1
    lt = sim.tuning.life
    topic = topic.strip().lower().replace("the ", "")
    key = (o.rid, topic)
    fresh = sim.tick - sim.player_chats.get(key, -9999) \
        >= lt.chat_cooldown_hours * TICKS_PER_HOUR
    tier = _trust_tier(sim, player, o)
    text, sore = _chat_topic(sim, player, o, topic, tier)
    if sore:
        o.rel(player.rid).affinity = clampi(
            o.rel(player.rid).affinity - lt.sore_topic_hit)
        return text, sim.tuning.player.talk_ticks
    if fresh:
        from engine import skills
        skills.grant(sim, "social", player)
        sim.player_chats[key] = sim.tick
        sim._adj(player, o, aff=lt.chat_affinity, trust=lt.chat_trust)
        sim._adj(o, player, aff=lt.chat_affinity, trust=lt.chat_trust)
    player.needs["social"] = clamp(player.needs["social"] + 0.12)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.05)
    return text, sim.tuning.player.talk_ticks


def _chat_topic(sim, player, o, topic, tier):
    """(text, sore) — what they'll say, or how they stiffen if you pry."""
    lt = sim.tuning.life
    name = first(o)
    if topic == "life":
        from engine import aspire
        bits = [f"{o.name}, {o.age}, {o.faction.replace('_', ' ')}"]
        bits.append("by nature " + ", ".join(o.traits))
        if o.institutions:
            bits.append("keeps with the " + " and the ".join(o.institutions))
        dream = aspire.ambition_blurb(o)
        tail = f" What they want, if you ask: {dream}." if dream else ""
        return f"{name} talks easily of themselves: " + "; ".join(bits) \
               + f".{tail}", False
    if topic == "work":
        if not o.workplace:
            return f"{name} is {o.role} — the days keep themselves.", False
        return f"{name} is {o.role} at {o.workplace}, " \
               f"{o.work_start:02d}:00–{o.work_end:02d}:00 most days.", False
    if topic == "family":
        kin = [f"{rel.bond.replace('_', ' ')} — {first(sim.byid(rid))}"
               for rid, rel in o.rels.items()
               if rel.bond in ("family", "partner") and sim.byid(rid)]
        if not kin:
            return f"{name} has no kin in the valley to speak of.", False
        return f"{name} speaks of their own: " + "; ".join(kin) + ".", False
    if topic == "friends":
        fr = [first(sim.byid(rid)) for rid, rel in o.rels.items()
              if rel.bond in ("friend", "close_friend") and sim.byid(rid)]
        if not fr:
            return f"{name} keeps mostly to themselves.", False
        return f"{name} counts as friends: " + ", ".join(fr) + ".", False
    if topic == "enemies":
        if tier == "acquaintance":
            return f"{name}'s face closes. “And what business is that of " \
                   f"yours?”", True
        foes = [f"{first(sim.byid(rid))} ({(rel.log[-1] if rel.log else rel.bond)})"
                for rid, rel in o.rels.items()
                if rel.bond in ("rival", "enemy") and sim.byid(rid)]
        if not foes:
            return f"{name} claims no enemies — and seems to mean it.", False
        return f"{name} lowers their voice about old grievances: " \
               + "; ".join(foes) + ".", False
    if topic == "past":
        if tier == "acquaintance":
            return f"{name} waves it away. “Old stories, for old friends.”", True
        ptr = sim.player_chats.get((o.rid, "past#"), 0)
        evs = [sim.ledger[i] for i in o.events if i < len(sim.ledger)]
        evs = [e for e in evs if e.text]
        if ptr < len(evs):
            sim.player_chats[(o.rid, "past#")] = ptr + 1
            return f"{name} tells it slowly: “{evs[ptr].text}”", False
        if tier == "confidant" and (o.has_shame or o.covert_business()):
            return f"there is something {name} will not speak of — the talk " \
                   f"circles it and lands elsewhere.", False
        return f"{name} has told you what there is to tell.", False
    # a name: their relationship to that person
    subject = _find(sim, topic)
    if subject is None:
        return f"chat about what? (life, work, family, friends, enemies, " \
               f"past, or a name)", False
    rel = o.rels.get(subject.rid)
    if rel is None or (rel.bond == "acquaintance" and abs(rel.affinity) < 20):
        return f"{name} shrugs: {first(subject)} is just another face in " \
               f"the lanes to them.", False
    feel = "warmly" if rel.affinity > 25 else \
        "coldly" if rel.affinity < -25 else "evenly"
    line = f"{name} speaks {feel} of {first(subject)} — " \
           f"{rel.bond.replace('_', ' ')}"
    shared = [e.text for i in o.events
              for e in [sim.ledger[i]] if i < len(sim.ledger)
              and subject.rid in (e.a, e.b) and e.text]
    if shared and tier != "acquaintance":
        line += f". “{shared[0]}”"
    return line + ".", False


def cmd_treat(sim, player, args):
    lt = sim.tuning.life
    if player.location != "the Tavern":
        return "the standing of drinks is done at the Tavern.", 1
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to treat.", 1
    if player.wealth < lt.treat_price:
        return f"a round costs £{lt.treat_price:g} — you haven't got it.", 0
    keeper = next((r for r in sim.residents
                   if r.role == "tavern keeper" and r.alive), None)
    player.wealth -= lt.treat_price
    if keeper:
        keeper.wealth += lt.treat_price
    # the twentieth drink means less than the first — spacing them out matters;
    # a practised social hand makes each round land the warmer (1.8)
    from engine import skills
    skills.grant(sim, "social", player)
    f = _freshness(sim, "treat", o.rid) * skills.mult(sim, "social")
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + lt.treat_affinity * f)
    o.rel(player.rid).trust = clampi(
        o.rel(player.rid).trust + lt.treat_trust * f)
    sim._adj(player, o, aff=2)
    o.needs["fun"] = clamp(o.needs["fun"] + 0.1)
    o.needs["social"] = clamp(o.needs["social"] + 0.1)
    rel = o.rel(player.rid)
    warmth = "warm to you" if rel.trust < sim.tuning.life.friend_trust \
        else "are glad of your company"
    player.needs["social"] = clamp(player.needs["social"] + 0.15)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.1)
    return f"you stand {first(o)} a drink; they {warmth}. " \
           f"(£{player.wealth:.1f} left)", 2


def cmd_ask(sim, player, args):
    if " about " not in args:
        return "ask <name> about <name|case>", 0
    who, _, what = args.partition(" about ")
    teller = _find(sim, who)
    if not _reachable(sim, player, teller):
        return "they are not here to ask.", 1
    pt = sim.tuning.player
    if what.strip().lower() in ("case", "the case", "it"):
        if not sim.mystery:
            return "there is no case that you know of.", pt.ask_ticks
        c = sim.mystery.elicit(sim, player, teller)
        if c:
            return f"{first(teller)} lowers their voice: “{c.text}”", \
                pt.ask_ticks
        return f"{first(teller)} has nothing more for you — or knows " \
               f"nothing yet.", pt.ask_ticks
    subject = _find(sim, what)
    if not subject:
        return f"nobody called '{what}' here.", 0
    f = rumor.ask_about(sim, player, teller, subject.rid)
    if f:
        return f"{first(teller)}, of {first(subject)}: “{f.text()}”", \
            pt.ask_ticks
    return f"{first(teller)} shrugs: nothing they care to say about " \
           f"{first(subject)}.", pt.ask_ticks


def cmd_follow(sim, player, args):
    target = _find(sim, args)
    if not target or not target.alive:
        return "you cannot find them to follow.", 1
    pt = sim.tuning.player
    seen = []
    for _ in range(pt.follow_hours):
        if not target.alive or sim.player_jailed:
            break
        if player.location != target.location:
            player.travel_from = player.location
            player.travel_started = sim.tick
        player.location = target.location
        player.travel_until = sim.tick
        place = sim.town.places.get(target.location)
        vantage = " (from outside)" if place and place.privacy == "private" \
            and not place.can_admit(player, sim.town) else ""
        seen.append(f"  {stamp(sim.tick)[6:]}: {first(target)} — "
                    f"{target.action} at {target.location}{vantage}")
        if sim.mystery and is_night(sim.tick) \
                and target.action in ("pursue", "watch"):
            c = sim.mystery.observe_anomaly(sim, player, target.rid)
            if c:
                seen.append(f"  ...noted: “{c.text}”")
        advance(sim, TICKS_PER_HOUR, player)
    return f"you shadow {first(target)}:\n" + "\n".join(seen), 0


def _maybe_relic(sim, player, place):
    """Searching old ground may turn up a relic for the catalogue — and some
    relics carry a scrap of folklore that is really a cold lead (1.7)."""
    from engine import collect
    if place not in collect.RELIC_PLACES \
            or sim.rng.random() >= sim.tuning.collect.search_relic_chance:
        return None
    key, new, lore = collect.unearth_relic(sim)
    tag = " — new for the catalogue!" if new else " (you have one already)"
    line = f"in the old ground, you turn up {key}{tag}"
    if lore:
        line += f"\n  an old story clings to it: {lore}"
        from engine import folklore                # the relic is a legend's token
        lg = folklore.legend_for_token(key)        # — you come to know the tale
        if lg and folklore.learn(sim, lg["key"]):
            line += f"\n  (you now know the legend: {lg['name']} — see 'folklore')"
    return line


def cmd_search(sim, player, args):
    place = _find_place(sim, args) if args else player.location
    if place != player.location:
        return "you must be there to search it.", 0
    st = sim.tuning.player.search_ticks
    if sim.mystery:
        c = sim.mystery.search(sim, player, place)
        if c:
            return f"tucked away, you find it: “{c.text}”", st
    relic = _maybe_relic(sim, player, place)
    if relic:
        return relic, st
    return ("you poke around and find nothing of note." if sim.mystery
            else "you poke around and find dust."), st


def cmd_routine(sim, player, args):
    target = _find(sim, args)
    if not target:
        return "routine <name> — whom?", 0
    mine = [s for s in player.sightings if s.who == target.rid]
    if len(mine) < 3:
        return f"you haven't seen enough of {first(target)}'s comings and " \
               f"goings to say.", 0
    by_phase = {}
    for s in mine:
        by_phase.setdefault(phase_of(s.tick), {}) \
            .setdefault(s.where, 0)
        by_phase[phase_of(s.tick)][s.where] += 1
    lines = [f"{first(target)}'s habits, as far as YOUR eyes go "
             f"({len(mine)} sightings):"]
    for ph in ("morning", "midday", "evening", "night"):
        if ph in by_phase:
            top = sorted(by_phase[ph].items(), key=lambda kv: -kv[1])
            lines.append(f"  {ph:<8} " + ", ".join(
                f"{w} ({n}×)" for w, n in top[:2]))
    return "\n".join(lines), 1


def cmd_warn(sim, player, args):
    target = _find(sim, args)
    if not _reachable(sim, player, target):
        return "they are not here to warn.", 1
    pt = sim.tuning.player
    trusts = target.rel(player.rid).trust >= pt.warn_trust_min \
        or player.standing() >= pt.warn_standing_min
    if trusts:
        target.warned = True
        target.warned_by = player.rid
        sim.chron("suspicion", f"{first(player)} quietly warns "
                               f"{first(target)}: stay among folk after dark.")
        return f"{first(target)} hears you out, pale, and nods.", 2
    return f"{first(target)} laughs it off — who are you, again?", 2


def cmd_spread(sim, player, args):
    target = _find(sim, args)
    if not target:
        return "spread <name> — whom?", 0
    present = _present(sim, player)
    # never to the face of the one it's about — nor naming yourself
    listeners = [o for o in present if o is not target]
    if not listeners:
        if present:
            return f"the only ear here belongs to {first(target)} — not " \
                   f"the one to whisper it to.", 0
        return "no one here to whisper to.", 1
    victim_name = first(sim.rng.choice(
        [o for o in sim.residents
         if o.alive and o is not target and not o.is_player]))
    lie = rumor.inject(
        sim, target.name, "was heard threatening", victim_name,
        sim.rng.choice(["the mill", "the crossroads"]), "late one evening",
        listeners[:2], juiciness=0.7, subject_rid=target.rid, truth=False,
        deliberate=True, liar=player.rid)
    sim.lies_told.append((sim.tick, player.rid, "player", lie))
    from engine import notoriety
    notoriety.heat(sim, sim.tuning.notoriety.spread_heat,
                   "a lie you started", wrong=True)
    return f"you murmur something ugly about {first(target)} to " \
           f"{first(listeners[0])}. It will travel — but a lie has a way " \
           f"of finding its way home to the one who started it.", 2


# ------------------------------------------------------- the risky verbs
def _witnesses_here(sim, player, place, include_sleepers=False):
    out = [o for o in sim.residents
           if o.alive and not o.is_player and o.location == place
           and sim.tick >= o.travel_until
           and (include_sleepers or o.action != "sleep")]
    out += [o for o in _passersby(sim, player) if o not in out]
    return out


def cmd_rummage(sim, player, args):
    jt = sim.tuning.justice
    target = _find(sim, args)
    if not target:
        return "rummage <name> — whose midden?", 0
    if player.location != target.home:
        return f"you'd need to be at {target.home} for that " \
               f"(try: go {target.home}).", 0
    watchers = _witnesses_here(sim, player, target.home)
    crime = justice.record_crime(sim, player, "rummage", target,
                                 target.home, watchers)
    from engine import notoriety
    notoriety.heat(sim, sim.tuning.notoriety.rummage_heat
                   * (2.0 if crime["seen"] else 1.0),
                   "rifling a midden", wrong=True)
    if crime["seen"]:
        return f"{first(watchers[0])} catches you elbow-deep in " \
               f"{first(target)}'s midden. There is no explaining this.", \
            jt.rummage_ticks
    if sim.rng.random() > jt.rummage_find_chance:
        return "ash, bones, and peelings. Nothing worth the smell.", \
            jt.rummage_ticks
    if target.means_held:
        means = target.means_held[0]
        f = rumor.inject(sim, target.name, "was seen buying", means,
                         "the store", "this week", [player], juiciness=0.65,
                         subject_rid=target.rid,
                         note=f"In {first(target)}'s midden: torn wrapping "
                              f"that once held {means}.")
        return f"under the peelings: “{f.text()}”", jt.rummage_ticks
    evs = [sim.ledger[i] for i in target.events
           if i < len(sim.ledger) and sim.ledger[i].text]
    if evs:
        e = sim.rng.choice(evs)
        f = rumor.inject(sim, target.name, "was seen talking with",
                         first(sim.byid(e.b)) if e.b >= 0 else "someone",
                         target.home, "some while ago", [player],
                         juiciness=0.5, subject_rid=target.rid,
                         object_rid=e.b,
                         note=f"A torn letter in {first(target)}'s midden "
                              f"hints: {e.text}")
        return f"a torn letter, pieced together: “{f.text()}”", \
            jt.rummage_ticks
    return "nothing but a plain life's leavings.", jt.rummage_ticks


def cmd_mail(sim, player, args):
    jt, lt = sim.tuning.justice, sim.tuning.life
    if player.location != "the Post Office":
        return "the letters are at the Post Office.", 0
    job = JOBS.get(player.job)
    # The assigned (non-fired) clerk minds the counter lawfully through their
    # shift and while closing up just after it; a master minds it any hour.
    # Reading the post at other times — or by anyone but the clerk — is
    # rifling mail that isn't yours, and the law may come for it.
    h = hour_of(sim.tick)
    on_counter = (player.job == "post clerk" and not player.job_fired
                  and (player.job_rank >= 3
                       or job["start"] <= h <= job["end"] + jt.mail_grace_hours))
    postman = next((r for r in sim.residents
                    if r.role == "postman" and r.alive), None)
    warn = ""
    if not on_counter:
        watchers = _witnesses_here(sim, player, "the Post Office")
        crime = justice.record_crime(sim, player, "mail", postman,
                                     "the Post Office", watchers)
        from engine import notoriety
        notoriety.heat(sim, sim.tuning.notoriety.mail_heat
                       * (2.0 if crime["seen"] else 1.0),
                       "reading another's post", wrong=True)
        if crime["seen"]:
            return f"{first(watchers[0])} finds you with a letter open in " \
                   f"your hands. There is no explaining this.", jt.mail_ticks
        # unseen, but you still broke a seal that wasn't yours to break — say
        # so plainly, so the deed is never silent before it comes back on you.
        warn = ("you break the seal on letters that aren't yours to open now"
                " — if it's traced back, the law will come.\n  ")
    if sim.rng.random() > jt.mail_find_chance:
        return warn + "bills, sermons, and seed catalogues.", jt.mail_ticks
    if sim.mystery and sim.rng.random() < 0.5:
        c = sim.mystery.search(sim, player, "the Post Office")
        if c:
            return warn + f"one letter stops you cold: “{c.text}”", jt.mail_ticks
    evs = [(i, e) for i, e in enumerate(sim.ledger)
           if e.b >= 0 and e.text and ("letters", i) not in sim.player_chats
           and sim.byid(e.a) and sim.byid(e.b)]
    if not evs:
        return warn + "nothing today but small, dull news.", jt.mail_ticks
    i, e = sim.rng.choice(evs)
    sim.player_chats[("letters", i)] = sim.tick
    a = sim.byid(e.a)
    f = rumor.inject(sim, a.name, "was seen talking with",
                     first(sim.byid(e.b)), "the Post Office", "by letter",
                     [player], juiciness=0.55, subject_rid=e.a,
                     object_rid=e.b,
                     note=f"A letter{'' if on_counter else ', unsealed,'} "
                          f"hints: {e.text}")
    return warn + f"you read: “{f.text()}”", jt.mail_ticks


def cmd_breakin(sim, player, args):
    jt = sim.tuning.justice
    target = _find(sim, args.replace("into ", "").replace("in ", "", 1)
                   if args.startswith(("into ", "in ")) else args)
    if not target:
        return "breakin <name> — whose cottage?", 0
    if player.location != target.home:
        return f"you'd need to be at {target.home} for that " \
               f"(try: go {target.home}).", 0
    occupants = [o for o in sim.residents
                 if o.alive and not o.is_player and o.location == target.home
                 and sim.tick >= o.travel_until]
    awake = [o for o in occupants if o.action != "sleep"]
    asleep = [o for o in occupants if o.action == "sleep"]
    watchers = list(awake) + [o for o in _passersby(sim, player)]
    if not watchers and asleep and sim.rng.random() < jt.breakin_wake_chance:
        watchers = [sim.rng.choice(asleep)]
    crime = justice.record_crime(sim, player, "break_in", target,
                                 target.home, watchers)
    from engine import notoriety
    notoriety.heat(sim, sim.tuning.notoriety.breakin_heat
                   * (2.0 if crime["seen"] else 1.0),
                   "breaking into a home", wrong=True)
    if crime["seen"]:
        return f"a floorboard betrays you — {first(watchers[0])} is awake, " \
               f"and screaming the house down.", jt.breakin_ticks
    loot = []
    if target.means_held:
        means = target.means_held[0]
        f = rumor.inject(sim, target.name, "was seen buying", means,
                         "the store", "this week", [player], juiciness=0.75,
                         subject_rid=target.rid,
                         note=f"Hidden beneath {first(target)}'s floorboards: "
                              f"{means}.")
        loot.append(f"beneath the boards: “{f.text()}”")
    dark = next((g for g in target.goals
                 if g.state == "active" and g.covert), None)
    if dark and dark.target >= 0:
        gt = sim.byid(dark.target)
        verb = "was seen walking with" if dark.kind == "tryst" \
            else "was heard threatening"
        f = rumor.inject(sim, target.name, verb, first(gt), target.home,
                         "in their own hand", [player], juiciness=0.8,
                         subject_rid=target.rid, object_rid=dark.target,
                         note=f"{first(target)}'s diary circles "
                              f"{first(gt)} — something is meant for them.")
        loot.append(f"a diary, and in it: “{f.text()}”")
    if not loot:
        for lin, subj in sim.secret_lineages.items():
            if subj == target.rid and lin in target.knows:
                rumor.receive(sim, player, target.knows[lin].copy())
                loot.append(f"letters kept where no letters should be: "
                            f"“{target.knows[lin].text()}”")
                break
    if not loot:
        loot.append("a plain life: mended clothes, a bible, small savings. "
                    "You feel small for having looked.")
    return "inside, quick and quiet:\n  " + "\n  ".join(loot), \
        jt.breakin_ticks


# ---------------------------------------------------- home, trade & heart
def cmd_home(sim, player, args):
    """The dwelling ladder: tavern room -> rented cottage -> owned home."""
    ht = sim.tuning.homes
    a = (args or "").strip().lower()
    if a == "rent":
        if sim.player_dwelling in ("rented", "owned"):
            return "you already have a cottage of your own.", 0
        if sim.player_arrears > 0:
            return (f"the tavern keeper won't hear of a new lease while you owe "
                    f"them £{sim.player_arrears:g}. Pay it down first ('pay rent' "
                    f"— a little at a time is fine), or earn it with 'work' / "
                    f"'labor'.", 0)
        name = f"{player.name}'s cottage"
        if name not in sim.town.places:
            import math
            from engine.core import Place
            ang = sim.rng.uniform(0, 2 * math.pi)
            rad = sim.rng.uniform(4.5, 7.0)
            sim.town.add(Place(name, "home", round(math.cos(ang) * rad, 1),
                               round(math.sin(ang) * rad, 1),
                               owner=player.rid, privacy="private",
                               capacity=6, tags=["quiet"]))
            sim.town.build_roads()
        player.home = name
        player.homeless = False
        sim.player_dwelling = "rented"
        sim.chron("event", f"{first(player)} has taken the little cottage "
                           f"— a newcomer no longer, maybe.")
        return f"the cottage is yours to rent (£{ht.cottage_rent:g}/week). " \
               f"Four walls, a fence, and a patch for a garden.", 2
    if a == "buy":
        if sim.player_dwelling == "owned":
            return "you own your home already.", 0
        if sim.player_dwelling != "rented":
            return "rent the cottage first (home rent) — the landlord "\
                   "won't sell to a stranger.", 0
        if player.wealth < ht.cottage_price:
            return f"the cottage would cost £{ht.cottage_price:g}; you "\
                   f"hold £{player.wealth:.1f}.", 0
        player.wealth -= ht.cottage_price
        player.home_owned = True
        sim.player_dwelling = "owned"
        sim.chron("event", f"{first(player)} has BOUGHT their cottage — "
                           f"roots, put down in front of everyone.")
        return f"the deed is yours. No rent again, ever. " \
               f"(£{player.wealth:.1f} left)", 2
    d = {"tavern": "a lodger's room at the Tavern",
         "rented": f"a rented cottage (£{ht.cottage_rent:g}/week)",
         "owned": "your own cottage, owned outright",
         "spouse": "your spouse's home"}[sim.player_dwelling]
    lines = [f"you live in {d}."
             + (f" Comfort {sim.player_comfort}/{ht.furnish_max}."
                if sim.player_dwelling in ("rented", "owned") else "")]
    if sim.player_dwelling == "tavern":
        lines.append(f"  home rent — take the empty cottage "
                     f"(£{ht.cottage_rent:g}/week)")
    if sim.player_dwelling == "rented":
        lines.append(f"  home buy — buy it outright "
                     f"(£{ht.cottage_price:g})")
    return "\n".join(lines), 0


def cmd_furnish(sim, player, args):
    ht = sim.tuning.homes
    if sim.player_dwelling not in ("rented", "owned"):
        return "you have no rooms of your own to furnish.", 0
    if player.location != player.home:
        return f"you'd want to be home for that (go {player.home}).", 0
    if sim.player_comfort >= ht.furnish_max:
        return "the cottage is as snug as it will get.", 0
    if player.wealth < ht.furnish_price:
        return f"good furnishings cost £{ht.furnish_price:g}.", 0
    player.wealth -= ht.furnish_price
    sim.player_comfort += 1
    player.needs["fun"] = clamp(player.needs["fun"] + 0.15)
    return f"a proper bed, a rug, a chair by the window — comfort " \
           f"{sim.player_comfort}/{ht.furnish_max}. You sleep better " \
           f"here now. (£{player.wealth:.1f} left)", 3


def cmd_garden(sim, player, args):
    ht = sim.tuning.homes
    if sim.player_dwelling not in ("rented", "owned"):
        return "no ground of your own to dig.", 0
    if player.location != player.home:
        return f"the garden is at home (go {player.home}).", 0
    g = sim.player_garden
    d = day_of(sim.tick)
    if g is None or g.get("withered"):
        if player.wealth < ht.garden_plant_price:
            return f"seed costs £{ht.garden_plant_price:g}.", 0
        player.wealth -= ht.garden_plant_price
        sim.player_garden = {"planted": d, "tended": d,
                             "mature": False, "withered": False}
        return f"you turn the ground and set the rows. Tend it every day "\
               f"or two; in {ht.garden_grow_days} days it feeds you.", 4
    g["tended"] = d
    sim.player_farmed.add(d)
    from engine import skills
    skills.grant(sim, "farming", player)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.1)
    state = "in full bearing" if g["mature"] else "coming along"
    return f"an hour on your knees in your own dirt — the garden is " \
           f"{state}, and your head is quieter for it.", 6


def cmd_give(sim, player, args):
    """Press a small token on someone dear. A well-judged gift — one that suits
    their nature — warms them hard and is treasured; a thoughtless one is merely
    polite. Usage: give <name> [a] <posy|preserve|ribbon|carving|book|icon|trinket>."""
    from engine import keepsakes
    kt = sim.tuning.keepsakes
    words = (args or "").split()
    kind = next((w for w in reversed(words) if w.lower() in keepsakes.KINDS), None)
    if kind is None:
        return "give <name> a <" + "|".join(keepsakes.GIFTABLE) + ">", 0
    who = " ".join(w for w in words if w.lower() != kind
                   and w.lower() not in ("a", "an", "the")).strip()
    o = _find(sim, who)
    if not _reachable(sim, player, o):
        return "they are not here to give it to.", 1
    from engine import farm
    handmade = farm.have(sim, kind)         # made it yourself? give that, for free
    if handmade:
        farm.take_item(sim, kind)
        cost_line = "of your own making"
    else:
        if player.wealth < kt.give_price:
            return f"a decent {keepsakes.blurb(kind)} would cost you " \
                   f"£{kt.give_price:g} — you haven't got it. (or make one: " \
                   f"craft/cook)", 0
        player.wealth -= kt.give_price
        cost_line = f"£{player.wealth:.1f} left"
    k, d = keepsakes.give(sim, player, o, kind, handmade=handmade)
    if d >= 0.6:
        warmth = f"{first(o)}'s face lights up — it is just the thing. " \
                 f"They will keep it."
    elif d >= 0.4:
        warmth = f"{first(o)} is touched, and thanks you kindly."
    else:
        hint_kind = keepsakes.best_gift_kind(o)
        hint = f" You sense {keepsakes.blurb(hint_kind)} would sit better " \
               f"with them." if hint_kind != kind else ""
        warmth = f"{first(o)} thanks you politely; it is not quite to " \
                 f"their taste.{hint}"
    made = " — made by your own hand" if handmade else ""
    return f"you give {first(o)} {k['name']}{made}. {warmth} ({cost_line})", 2


def cmd_decorate(sim, player, args):
    """Make a home yours beyond bare comfort — a picture, a good chair, a shelf of
    small things. Charm, not just comfort: a decorated home lifts the spirits."""
    from engine import keepsakes
    kt = sim.tuning.keepsakes
    if sim.player_dwelling not in ("rented", "owned"):
        return "you've no place of your own to make homely.", 0
    if player.location != player.home:
        return f"you'd want to be home for that (go {player.home}).", 0
    if keepsakes.home_charm(sim) >= kt.decor_max:
        return "your home is as homely as it will get — every corner has its thing.", 0
    if player.wealth < kt.decor_price:
        return f"a fine piece for the home costs £{kt.decor_price:g}.", 0
    player.wealth -= kt.decor_price
    sim.player_decor.append({"tick": sim.tick})
    n = keepsakes.home_charm(sim)
    return f"you set it just so — charm {n}/{kt.decor_max}. The place feels " \
           f"more like yours every day. (£{player.wealth:.1f} left)", 3


def cmd_place(sim, player, args):
    """Buy a named piece of furniture or decor and set it in its room. Each has
    a STYLE — furnish a room all of a piece and it reads handsome. Usage:
    place <name>  (see 'furniture' for the catalogue)."""
    from engine import decor
    if sim.player_dwelling not in ("rented", "owned"):
        return "you've no rooms of your own to furnish.", 0
    if player.location != player.home:
        return f"you'd want to be home to set it (go {player.home}).", 0
    q = (args or "").strip()
    if not q:
        return "place what? (see 'furniture')", 0
    key = decor.match(q)
    if key is None:
        return f"no such piece as '{args}' — see 'furniture'.", 0
    p = decor.piece(key)
    if decor.has(sim, key):
        return f"you've already a {p['name']} in {p['room']}.", 0
    if player.wealth < p["price"]:
        return f"{p['name']} would cost £{p['price']:g} — you haven't got it.", 0
    player.wealth -= p["price"]
    decor.place(sim, key)
    room_items = decor.by_room(sim).get(p["room"], [])
    room_styles = {decor.PIECES[it["key"]][2] for it in room_items}
    tail = f" {p['room'].capitalize()} is all of a piece now." \
        if len(room_items) >= 2 and len(room_styles) == 1 else ""
    return (f"you set {p['name']} in {p['room']} — {p['style']}. The home is "
            f"{decor.tier(sim)} now (aesthetic {decor.aesthetic(sim):.0f})."
            f"{tail} (£{player.wealth:.1f} left)", 2)


def cmd_furniture(sim, player, args):
    """The catalogue of pieces to be had for the home, by room and style."""
    from engine import decor
    return "\n".join(decor.catalogue_lines(sim)), 0


def cmd_rooms(sim, player, args):
    """Your home, room by room — what's in each, its character, and how handsome
    the whole reads."""
    from engine import decor
    if sim.player_dwelling not in ("rented", "owned"):
        return "you lodge at the Tavern — no rooms of your own yet.", 0
    return "\n".join(decor.rooms_lines(sim)), 0


def cmd_host(sim, player, args):
    """Have friends round for the evening. The warmth of it — and the standing
    you earn — scales with how handsome your home is."""
    from engine import decor
    return decor.host(sim, player)


def cmd_family(sim, player, args):
    """Your household — spouse, children, how you're raising them."""
    from engine import legacy
    return "\n".join(legacy.household_lines(sim, player)), 0


def cmd_child(sim, player, args):
    """You and your spouse welcome a child into the household."""
    from engine import legacy
    ok, why = legacy.can_bear(sim, player)
    if not ok:
        return why, 0
    child, msg = legacy.bear_child(sim, player)
    return msg, 4


def _find_child(sim, player, q):
    from engine import legacy
    kids = legacy.player_children(sim, player)
    q = (q or "").strip().lower()
    if not kids:
        return None, "you've no children to raise yet (see 'family')."
    if not q:
        if len(kids) == 1:
            return kids[0], None
        return None, "which child? " + ", ".join(first(c) for c in kids)
    match = next((c for c in kids if q in c.name.lower()
                  or q in first(c).lower()), None)
    if match is None:
        return None, f"you've no child called '{q}'."
    return match, None


def cmd_teach(sim, player, args):
    """Teach one of your children a virtue. Usage: teach <child> <letters|kindness|
    work|craft|cooking|honesty|faith>."""
    from engine import legacy
    words = (args or "").split()
    subj = next((w.lower() for w in reversed(words)
                 if w.lower() in legacy.SUBJECTS), None)
    who = " ".join(w for w in words if w.lower() != subj)
    child, err = _find_child(sim, player, who)
    if err:
        return err, 0
    if not sim._is_child(child):
        return f"{first(child)} is grown now — past lessons at the hearth.", 0
    if subj is None:
        return "teach them what? (" + ", ".join(legacy.SUBJECTS) + ")", 0
    return legacy.teach(sim, player, child, subj), 2


def cmd_play(sim, player, args):
    """Play with one of your children — a happy childhood, a lasting bond.
    Usage: play [child]."""
    from engine import legacy
    child, err = _find_child(sim, player, args)
    if err:
        return err, 0
    if not sim._is_child(child):
        return f"{first(child)} is grown now — those days are past.", 0
    return legacy.play(sim, player, child), 3


def cmd_legacy(sim, player, args):
    """Your family line — its name, renown, titles, and how many generations
    have carried it."""
    from engine import legacy
    return "\n".join(legacy.legacy_lines(sim, player)), 0


def cmd_treasures(sim, player, args):
    """What you hold dear — and, once you're targeted, what a night-thief could take."""
    from engine import keepsakes
    ks = getattr(player, "keepsakes", [])
    if not ks:
        return "you keep nothing you'd call a treasure — yet. (folk give tokens " \
               "to those they're fond of; try 'give' in turn)", 0
    dear = keepsakes.treasured(player)
    lines = ["What you treasure:"]
    for k in sorted(ks, key=lambda x: -x["attachment"]):
        giver = sim.byid(k["from"]) if k["from"] >= 0 else None
        src = f" from {first(giver)}" if giver else ""
        mark = "  ♥" if k is dear else "   "
        lines.append(f"{mark} {k['name']}{src}")
    nd = keepsakes.home_charm(sim)
    if nd:
        lines.append(f"  ({nd} decorative piece{'s' if nd != 1 else ''} "
                     f"about the home)")
    return "\n".join(lines), 0


# ------------------------------------------------------- farm & craft (1f)
def _has_ground(sim, player):
    """True if the player has ground of their own to work; else a refusal string."""
    if sim.player_dwelling not in ("rented", "owned"):
        return "you've no ground of your own to work — a home first (home rent)."
    if player.location != player.home:
        return f"your rows and hearth are at home (go {player.home})."
    return True


def cmd_plant(sim, player, args):
    """Sow a seasonal crop in a fresh row. Wrong season won't take; winter,
    nothing. Usage: plant <turnips|flowers|herbs|barley|flax|pumpkins>."""
    from engine import farm
    ground = _has_ground(sim, player)
    if ground is not True:
        return ground, 0
    crop = (args or "").strip().lower().rstrip("s")
    match = next((c for c in farm.CROPS if c.startswith(crop)), None) if crop \
        else None
    if match is None:
        insea = [c for c in farm.CROPS
                 if farm.CROPS[c][0] == farm.season_now(sim)]
        return (f"plant what? in season now ({farm.season_now(sim)}): "
                + (", ".join(insea) if insea else "nothing — it is winter"), 0)
    season, grow, seed, _v, _y = farm.CROPS[match]
    if player.wealth < seed:
        return f"seed for {match} costs £{seed:g}.", 0
    ok, why = farm.plant(sim, match)
    if not ok and why == "full":
        return "every row is already worked — harvest before you sow more.", 0
    if not ok:
        return f"{match} won't take now — that's a {season} crop, and it is " \
               f"{farm.season_now(sim)}.", 0
    player.wealth -= seed
    from engine import skills
    skills.grant(sim, "farming", player)
    return f"you turn a row and sow {match} — {grow} days to ripen if the " \
           f"season holds. (£{player.wealth:.1f} left)", 4


def cmd_harvest(sim, player, args):
    """Gather every ripe row into the larder."""
    from engine import farm
    ground = _has_ground(sim, player)
    if ground is not True:
        return ground, 0
    from engine import skills
    got = farm.harvest(sim)
    if not got:
        rows = len(farm._plots(sim))
        if rows:
            return "nothing is ripe yet — give the rows time.", 1
        return "no rows are planted. (plant <crop>)", 0
    skills.grant(sim, "farming", player)
    m = skills.mult(sim, "farming")
    bonus_line = ""
    if m > 1.0:
        crop = max(got, key=got.get)
        bonus = int(sum(got.values()) * (m - 1.0) + 0.5)
        if bonus > 0:
            sim.player_larder[crop] = sim.player_larder.get(crop, 0) + bonus
            got[crop] += bonus
            bonus_line = f"  A skilled hand brings in {bonus} extra {crop}."
    yield_str = ", ".join(f"{q} {c}" for c, q in got.items())
    return f"you bring in the harvest: {yield_str}. It goes to the larder." \
           f"{bonus_line}", 5


def cmd_coop(sim, player, args):
    """Buy a beast for the coop — a hen or a goat — that gives daily if fed.
    Done at the market. Usage: coop <hen|goat>."""
    from engine import farm
    if player.location != "the Market Square":
        return "livestock is bought at the market (go the Market Square).", 1
    if sim.player_dwelling not in ("rented", "owned"):
        return "you'd need a home to keep a beast at first.", 0
    kind = (args or "").strip().lower()
    match = next((a for a in farm.ANIMALS if a.startswith(kind)), None) if kind \
        else None
    if match is None:
        opts = ", ".join(f"{a} (£{farm.ANIMALS[a][1]:g}, gives {farm.ANIMALS[a][0]})"
                         for a in farm.ANIMALS)
        return f"coop <beast>: {opts}", 0
    price = farm.ANIMALS[match][1]
    if player.wealth < price:
        return f"a {match} costs £{price:g}.", 0
    player.wealth -= price
    farm.buy_animal(sim, match)
    return f"you buy a {match} for the coop — feed it daily and it will give " \
           f"you {farm.ANIMALS[match][0]}. (£{player.wealth:.1f} left)", 3


def cmd_feed(sim, player, args):
    """Feed the coop, and your companion if you keep one."""
    from engine import farm, companions
    parts = []
    pet_msg = companions.feed(sim, player)          # the dog/cat, anywhere
    if pet_msg:
        parts.append(pet_msg)
    ground = _has_ground(sim, player)
    if ground is True and farm._animals(sim):
        n = farm.feed_animals(sim)
        parts.append(f"you feed the coop — {n} beast{'s' if n != 1 else ''} "
                     f"see to. They'll give tomorrow.")
    if not parts:
        if companions.pet(sim) is None and not farm._animals(sim):
            return ("you keep nothing to feed. (a coop beast: coop <hen|goat>; "
                    "a companion: adopt <dog|cat>)", 0)
        return (ground if ground is not True
                else "nothing to feed just now.", 0)
    return " ".join(parts), 2


def cmd_cook(sim, player, args):
    """Turn larder ingredients into a dish — a better meal, some giftable.
    Usage: cook <bread|omelette|cheese|preserve|pie>."""
    from engine import farm
    ground = _has_ground(sim, player)
    if ground is not True:
        return ground, 0
    dish = (args or "").strip().lower()
    match = next((c for c in farm.COOK if c.startswith(dish)), None) if dish \
        else None
    if match is None:
        opts = ", ".join(f"{c} ({'+'.join(farm.COOK[c][0])})" for c in farm.COOK)
        return f"cook what? {opts}", 0
    ok, why = farm.cook(sim, match)
    if not ok:
        need = ", ".join(f"{q} {i}" for i, q in farm.COOK[match][0].items())
        return f"you haven't the makings for {match} (needs {need}).", 0
    from engine import skills
    skills.grant(sim, "cooking", player)
    extra = " — a jar to keep or to give" if farm.keepsake_kind(match) else ""
    return f"you cook up {match}{extra}. It's in the larder.", 4


def cmd_craft(sim, player, args):
    """Turn materials into a good — cloth, a ribbon, a posy. Usage: craft <good>."""
    from engine import farm
    ground = _has_ground(sim, player)
    if ground is not True:
        return ground, 0
    good = (args or "").strip().lower()
    match = next((c for c in farm.CRAFT if c.startswith(good)), None) if good \
        else None
    if match is None:
        opts = ", ".join(f"{c} ({'+'.join(farm.CRAFT[c][0])})" for c in farm.CRAFT)
        return f"craft what? {opts}", 0
    ok, why = farm.craft(sim, match)
    if not ok:
        need = ", ".join(f"{q} {i}" for i, q in farm.CRAFT[match][0].items())
        return f"you haven't the makings for {match} (needs {need}).", 0
    from engine import skills
    skills.grant(sim, "crafting", player)
    fine = ""
    if sim.rng.random() < skills.mult(sim, "crafting") - 1.0:
        sim.player_larder[match] = sim.player_larder.get(match, 0) + 1
        fine = "  Your practised hand turns out a second, finer piece."
    extra = " — something to give" if farm.keepsake_kind(match) else ""
    return f"you make {match}{extra}. It's in the larder.{fine}", 4


def cmd_sell(sim, player, args):
    """Sell produce or goods at the market for coin. Usage: sell <item> [n]."""
    from engine import farm
    if player.location != "the Market Square":
        return "wares are sold at the market (go the Market Square).", 1
    words = (args or "").split()
    qty = 1
    if words and words[-1].isdigit():
        qty = int(words[-1]); words = words[:-1]
    item = " ".join(words).strip().lower()
    match = next((s for s in farm.SELLABLE if s.startswith(item)), None) if item \
        else None
    if match is None:
        return "sell what? (see your larder)", 0
    ok, coin = farm.sell(sim, match, qty)
    if not ok:
        return f"you haven't {qty} {match} to sell.", 0
    player.wealth += coin
    return f"you sell {qty} {match} at market for £{coin:g}. " \
           f"(£{player.wealth:.1f} in hand)", 3


def cmd_larder(sim, player, args):
    """What you've put by — crops, produce, dishes, goods — and the rows and coop."""
    from engine import farm
    lines = [f"Your holding ({farm.season_now(sim)}):"]
    ld = farm.larder(sim)
    if ld:
        lines.append("  larder: " + ", ".join(f"{q}× {i}"
                                               for i, q in sorted(ld.items())))
    else:
        lines.append("  larder: bare")
    plots = farm._plots(sim)
    if plots:
        d = day_of(sim.tick)
        for p in plots:
            if p["dead"]:
                st = "spoiled in the ground"
            elif d >= p["ready_day"]:
                st = "RIPE — harvest it"
            else:
                st = f"{p['ready_day'] - d}d to ripen"
            lines.append(f"  row: {p['crop']} ({st})")
    animals = farm._animals(sim)
    if animals:
        kinds = {}
        for a in animals:
            kinds[a["kind"]] = kinds.get(a["kind"], 0) + 1
        lines.append("  coop: " + ", ".join(f"{n} {k}" for k, n in kinds.items()))
    return "\n".join(lines), 0


# --------------------------------------------------- the collection pillar (1.7)
def cmd_forage(sim, player, args):
    """Gather a wild thing — plants, berries, mushrooms — from open ground, in
    season. It goes to your catalogue."""
    from engine import collect, skills
    ct = sim.tuning.collect
    p = sim.town.places[player.location]
    got, res = collect.forage(sim, p.kind,
                              prefer_new=skills.prefer_new_chance(sim, "foraging"))
    if got is None:
        return res, 0
    skills.grant(sim, "foraging", player)
    tail = " — a new find for the catalogue!" if res \
        else " (you've one of those already)"
    return f"you work the hedgerows and the wild ground: {got}{tail}", \
        ct.forage_hours * TICKS_PER_HOUR


def cmd_fish(sim, player, args):
    """Cast a line where there's water — the millpond or the old bridge."""
    from engine import collect, skills
    ct = sim.tuning.collect
    if player.location not in collect.WATER:
        return "you'd want water for that — the millpond, or the old bridge.", 1
    got, new = collect.fish(sim, prefer_new=skills.prefer_new_chance(sim, "fishing"))
    skills.grant(sim, "fishing", player)
    tail = " — new for the catalogue!" if new else " (you've one already)"
    art = "an" if got[:1].lower() in "aeiou" else "a"
    return f"you cast a line, and after a while land {art} {got}{tail}", \
        ct.fish_hours * TICKS_PER_HOUR


def cmd_catalogue(sim, player, args):
    """What you've found of the valley — flora, fauna, and old relics."""
    from engine import collect
    return "\n".join(collect.catalogue_lines(sim)), 0


def cmd_donate(sim, player, args):
    """Give a specimen from your catalogue to the town's cabinet. Usage:
    donate <name>."""
    from engine import collect
    ct = sim.tuning.collect
    q = (args or "").strip().lower()
    if not q:
        return "donate what? (see your 'catalogue')", 0
    found = set().union(*sim.player_collection.values())
    match = next((k for k in sorted(found) if q in k.lower()), None)
    if match is None:
        return f"you've nothing like '{args}' in your catalogue to give.", 0
    if match in sim.town_collection:
        return f"the town's cabinet already has {match}.", 0
    collect.donate(sim, match)
    player.reputation = clampi(player.reputation + ct.donate_standing, -50, 50)
    return f"you give {match} to the town's cabinet — folk will come to see " \
           f"it, and think the better of you for it.", 2


def cmd_adopt(sim, player, args):
    """Take in an animal companion — a dog or a cat. Usage: adopt <dog|cat> [name]."""
    from engine import companions
    words = (args or "").split()
    kind = next((w.lower() for w in words if w.lower() in companions.KINDS), None)
    if kind is None:
        return "adopt <dog|cat> [name] — which will you take in?", 0
    name = " ".join(w for w in words if w.lower() != kind).strip() or None
    p, msg = companions.adopt(sim, player, kind, name)
    return msg, 3 if p else 0


def cmd_walk(sim, player, args):
    """Walk your companion — it clears your head and wins its heart (and a dog
    may catch a scent of trouble)."""
    from engine import companions
    return companions.walk(sim, player)


def cmd_companion(sim, player, args):
    """How your companion fares."""
    from engine import companions
    return companions.status_line(sim), 0


def cmd_letters(sim, player, args):
    """Read the friendly post — letters folk have written to you. Reply with
    'reply <name>'; send a care package with 'send <name> <dish|keepsake>'."""
    from engine import letters
    if not letters.unread(sim):
        return "\n".join(letters.letters_lines(sim, player)), 0
    return letters.read_all(sim, player), 1


def cmd_reply(sim, player, args):
    """Write back to someone who's written to you. Usage: reply <name>."""
    from engine import letters
    o = _find(sim, args)
    if o is None:
        who = [sim.byid(m["from"]) for m in letters.mailbox(sim)]
        names = ", ".join(sorted({first(x) for x in who if x}))
        return f"reply to whom? ({names})" if names else "no letters to answer.", 0
    return letters.reply(sim, player, o), 2


def cmd_send(sim, player, args):
    """Send a care package by post — your cooking or a keepsake. Usage:
    send <name> <dish|keepsake>."""
    from engine import letters, keepsakes, farm
    words = (args or "").split()
    item = next((w.lower() for w in reversed(words)
                 if w.lower() in keepsakes.KINDS or farm.have(sim, w.lower())), None)
    who = " ".join(w for w in words if w.lower() != item).strip()
    o = _find(sim, who)
    if o is None:
        return "send <name> <dish|keepsake> — to whom?", 0
    if item is None:
        return "send them what? (something from your larder, or a keepsake)", 0
    msg, ok = letters.send_package(sim, player, o, item)
    return msg, 2 if ok else 0


def cmd_folklore(sim, player, args):
    """The valley's legends — the tales you've heard, and which are old cold
    cases you might lay to rest."""
    from engine import folklore
    return "\n".join(folklore.folklore_lines(sim)), 0


def cmd_hear(sim, player, args):
    """Hear a local legend from an elder on hand (the Tavern, the churchyard
    bench). Standing on haunted ground, you may sense one unaided."""
    from engine import folklore
    # on haunted ground, the place itself may tell you
    sensed = folklore.sense(sim, player) if not args else None
    if sensed is not None:
        return (f"Standing here, you feel the story that clings to the place: "
                f"{sensed['name']}. \"{sensed['tell']}\"", 2)
    return folklore.hear(sim, player)


def cmd_lay(sim, player, args):
    """Lay a cold legend to rest — you must know it, hold the token the ground
    kept of it, and stand where it lies. Usage: lay <legend>."""
    from engine import folklore
    q = (args or "").strip()
    if not q:
        cold = [lg for lg in folklore.LEGENDS if lg["cold"]
                and lg["key"] in folklore.known(sim)
                and lg["key"] not in folklore.laid(sim)]
        if not cold:
            return "no cold case you know is ready to be laid to rest.", 0
        return "lay which? " + ", ".join(lg["name"] for lg in cold), 0
    lg = folklore.match(sim, q)
    if lg is None:
        return f"no legend like '{args}' (see 'folklore').", 0
    return folklore.lay(sim, player, lg["key"])


def cmd_projects(sim, player, args):
    """The town's works — what's afoot, and how far along. Lead one with
    'contribute <name>'."""
    from engine import civic
    return "\n".join(civic.journal_lines(sim, player)), 0


def cmd_contribute(sim, player, args):
    """Put a shift into a civic project — green the square, mend the bridge,
    endow the cabinet, revive the revel, raise the watch. Who lends a hand is
    the town's feeling toward you. Usage: contribute <name>."""
    from engine import civic
    q = (args or "").strip().lower()
    if not q:
        return "contribute to what? (see 'projects')", 0
    match = next((p["key"] for p in civic.PROJECTS
                  if q in p["key"] or q in p["name"].lower()), None)
    if match is None:
        return f"no town work like '{args}' — see 'projects'.", 0
    return civic.contribute(sim, player, match)


def cmd_compete(sim, player, args):
    """Join the seasonal contest while a festival is on in the square — for
    standing, and maybe a spark under the lanterns."""
    from engine import civic
    return civic.compete(sim, player)


def cmd_apply(sim, player, args):
    mt = sim.tuning.mastery
    name = (args or "").strip().lower()
    match = next((n for n in JOBS if n.startswith(name)), None) if name \
        else None
    if match is None:
        return "apply <trade>: " + ", ".join(JOBS), 0
    if match == player.job and not player.job_fired:
        return f"you already work the {match}'s post.", 0
    rehired = ""
    if match in player.fired_from:
        lt = sim.tuning.life
        since = day_of(sim.tick) - sim.player_fired_days.get(match, -10**9)
        if since < lt.rehire_days:
            return f"the {match}'s door is closed to you — you were " \
                   f"dismissed. Come back humbler in " \
                   f"{lt.rehire_days - since} day(s).", 0
        player.fired_from.remove(match)
        sim.player_fired_days.pop(match, None)
        rehired = " Hat in hand, you are taken back — at the bottom, " \
                  "and watched."
    if match == "deputy":
        constable = next((r for r in sim.residents
                          if r.role == "constable" and r.alive), None)
        if constable is None:
            return "there is no constable to deputise you.", 0
        if constable.rel(player.rid).trust < mt.deputy_trust_min \
                and player.standing() < mt.deputy_standing_min:
            return f"{first(constable)} looks you over: “Earn some trust "\
                   f"first.” (the constable must think well of you)", 1
    if player.job and player.job_fired and player.job != match \
            and player.job not in player.fired_from:
        player.fired_from.append(player.job)
        sim.player_fired_days.setdefault(player.job, day_of(sim.tick))
    player.job = match
    player.job_fired = False
    player.job_rank = 1
    player.job_shifts = 0
    player.missed_shifts = 0
    sim.player_job_day = day_of(sim.tick)
    j = JOBS[match]
    return f"taken on: {match}, {j['start']:02d}:00–{j['end']:02d}:00 at " \
           f"{j['place']}. {j['blurb']}.{rehired}", 2


def cmd_court(sim, player, args):
    rt = sim.tuning.romance
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to court.", 1
    rel_o = o.rel(player.rid)
    if rel_o.bond in ("family",):
        return "that would not do, and you know it.", 0
    # courting the spoken-for (or courting another while you yourself are wed)
    # is no courtship at all — it is the start of an affair (phase 1.3).
    theirs = sim._partnered(o) and player.rel(o.rid).bond != "partner"
    yours = sim._partnered(player) and player.rel(o.rid).bond != "partner"
    if theirs or yours:
        return _court_affair(sim, player, o)
    if rel_o.affinity < rt.court_min_affinity:
        return f"{first(o)} deflects it kindly — they hardly know you. "\
               f"(warm them up first)", 2
    key = (o.rid, "court")
    fresh = sim.tick - sim.player_chats.get(key, -9999) \
        >= sim.tuning.life.chat_cooldown_hours * TICKS_PER_HOUR
    if fresh:
        sim.player_chats[key] = sim.tick
        sim._adj(player, o, attr=rt.court_attraction_gain, aff=3)
        sim._adj(o, player, attr=rt.court_attraction_gain - 1, aff=3)
    ro = o.rel(player.rid)
    if ro.attraction >= rt.propose_attraction \
            and ro.affinity >= rt.propose_affinity:
        return f"{first(o)}'s eyes stay on you a moment too long. " \
               f"(they would say yes — propose {first(o).lower()})", 3
    suffix = "" if fresh else " (you've said your piece for now — " \
             "give it a little time before courting them again)"
    return f"a walk, a word, a look held — {first(o)} smiles despite " \
           f"themselves.{suffix}", 3


def _court_affair(sim, player, o):
    """An affair, from the player's side: build a forbidden attraction, and once
    it kindles, start it as a real affair arc that hearts.py will carry to
    discovery and — if you both dare — an elopement."""
    from engine import hearts
    rt, ht = sim.tuning.romance, sim.tuning.hearts
    if o.rel(player.rid).affinity < rt.court_min_affinity:
        return f"{first(o)} keeps a careful distance — there's not enough " \
               f"between you to risk so much.", 2
    key = (o.rid, "court")
    fresh = sim.tick - sim.player_chats.get(key, -9999) \
        >= sim.tuning.life.chat_cooldown_hours * TICKS_PER_HOUR
    if fresh:
        sim.player_chats[key] = sim.tick
        sim._adj(player, o, attr=rt.court_attraction_gain, aff=2)
        sim._adj(o, player, attr=rt.court_attraction_gain - 1, aff=2)
    pull = min(player.rel(o.rid).attraction, o.rel(player.rid).attraction)
    if pull >= ht.form_attraction_min and not hearts._in_affair(sim, player, o):
        hearts.start_affair(sim, player, o)
        who = "you both are spoken for" if sim._partnered(player) \
            and sim._partnered(o) else "one of you is spoken for"
        return f"something kindles between you and {first(o)} that should not " \
               f"have — {who}, and you both know the danger of it now.", 3
    suffix = "" if fresh else " (give it time before you press again)"
    return f"a look held too long with {first(o)}; whatever this is, it is " \
           f"not nothing.{suffix}", 3


def cmd_leave(sim, player, args):
    """End your own marriage (phase 1.3). The owner keeps the home; if you
    married into theirs, you move back to a room at the Tavern."""
    o = _find(sim, args)
    if not o:
        return "leave whom?", 0
    if player.rel(o.rid).bond != "partner":
        return f"{first(o)} is not yours to leave.", 0
    sim.dissolve_partnership(player, o, reason="left by the player")
    moved = ""
    if sim.player_dwelling == "spouse":
        player.home = "the Tavern"
        player.homeless = False
        sim.player_dwelling = "tavern"
        sim.player_arrears = 0.0
        moved = " You take a room back at the Tavern, and the quiet of it " \
                "is its own kind of loud."
    return f"you tell {first(o)} it is over between you. They go still, then " \
           f"cold.{moved}", 4


def cmd_confront(sim, player, args):
    """Have it out — with a straying spouse or the rival who took them. A public
    scene; it may shatter the affair, or only the peace (phase 1.3)."""
    from engine import hearts
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to confront.", 1
    ht = sim.tuning.hearts
    spouse = hearts._partner_of(sim, player)
    af = None
    for a in sim.affairs:
        if a["resolved"]:
            continue
        ids = {a["a"], a["b"]}
        if spouse and spouse.rid in ids and (o.rid in ids or o is spouse):
            af = a
            break
    p = sim.town.places[player.location]
    sim.v_insult(player, o, p)                 # hard words, before the room
    if af and sim.stream("hearts").random() < ht.confront_chance:
        hearts._bustup(sim, af)
        return f"you have it out with {first(o)} where the whole room can " \
               f"hear. Something breaks in the telling — the affair cannot " \
               f"survive the daylight you've thrown on it.", 3
    return f"you confront {first(o)} — hard words, and every head turns. " \
           f"Nothing is mended; but nothing is hidden now, either.", 3


def cmd_forgive(sim, player, args):
    """Choose to forgive — drain the jealousy, and warm back toward them."""
    o = _find(sim, args)
    if not o:
        return "forgive whom?", 0
    ht = sim.tuning.hearts
    ds = sim.drives.get(player.rid, {}).get(o.rid)
    relief = ""
    if ds and ds.get("grievance", 0) > 0:
        ds["grievance"] = clamp(ds["grievance"] - ht.forgive_relief, 0, 1)
        relief = " The knot of it in your chest loosens."
    sim._adj(player, o, aff=8, trust=4)
    sim._adj(o, player, aff=4, trust=2)
    return f"you choose to forgive {first(o)}.{relief}", 2


# --------------------------------------------------- warmth: the kindnesses (1.5)
def _freshness(sim, verb, rid):
    """Diminishing returns for repeated kindness (and drinks): the same gesture
    to the same person, too soon, lands softer — recovering fully over
    warmth.repeat_recover_hours. Returns a multiplier in [repeat_floor, 1]."""
    wt = sim.tuning.warmth
    key = (rid, "fresh:" + verb)
    last = sim.player_chats.get(key, -10 ** 9)
    sim.player_chats[key] = sim.tick
    span = max(1, wt.repeat_recover_hours * TICKS_PER_HOUR)
    frac = min(1.0, max(0.0, (sim.tick - last) / span))
    return wt.repeat_floor + (1.0 - wt.repeat_floor) * frac


def _warm_cd(sim, o, verb, hours):
    key = (o.rid, "warm:" + verb)
    if sim.tick - sim.player_chats.get(key, -9999) < hours * TICKS_PER_HOUR:
        return False
    sim.player_chats[key] = sim.tick
    return True


def cmd_console(sim, player, args):
    """Comfort someone low, grieving, or frightened — sit with them, let them
    talk it out. Eases their darkest moods and binds them to you (cluster A)."""
    from engine import moods
    wt = sim.tuning.warmth
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to comfort.", 1
    moods.ensure(o)
    f = _freshness(sim, "console", o.rid)
    distress = max(o.mood.get("gloom", 0), o.mood.get("fear", 0),
                   o.mood.get("anger", 0))
    moods.soothe(sim, o, ("gloom", "fear", "anger"),
                 1.0 - (1.0 - wt.console_soothe) * f)
    moods.remember(sim, o, "cheer", (wt.cheer_memory + distress * 0.4) * f,
                   f"{first(player)}'s kindness in a low hour", [player.rid])
    scale = (1.0 + distress) * f
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + wt.console_affinity * scale)
    o.rel(player.rid).trust = clampi(
        o.rel(player.rid).trust + wt.console_trust * scale)
    sim._adj(player, o, aff=3)
    o.needs["social"] = clamp(o.needs["social"] + 0.15)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.05)
    moods.remember(sim, player, "cheer", 0.2, f"you sat a while with {first(o)}")
    if distress > 0.3:
        return f"you sit with {first(o)} and let them talk it out. The weight " \
               f"on them eases; they will not forget the kindness.", \
            2 * TICKS_PER_HOUR
    return f"you pass a gentle word with {first(o)} — a small warmth between " \
           f"you.", TICKS_PER_HOUR


def cmd_tend(sim, player, args):
    """Sit with the ill — broth, a cool cloth, a voice in the room. No cure, but
    a real kindness, and sometimes the fever breaks (cluster A)."""
    from engine import moods
    wt = sim.tuning.warmth
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to tend.", 1
    if not o.ill:
        return f"{first(o)} is hale enough — no tending needed.", 1
    f = _freshness(sim, "tend", o.rid)
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + wt.tend_affinity * f)
    o.rel(player.rid).trust = clampi(o.rel(player.rid).trust + wt.tend_trust * f)
    sim._adj(player, o, aff=3)
    moods.soothe(sim, o, ("fear", "gloom"), 0.5)
    recovered = sim.rng.random() < wt.tend_recover_chance
    if recovered:
        o.ill = False
    sim.record("care", player, o,
               f"{first(player)} sat with {first(o)} through their sickness.")
    tail = f" By evening the fever breaks — {first(o)} is on the mend." \
        if recovered else \
        f" It is no cure, but {first(o)} is the easier for the company."
    return f"you tend {first(o)}, ill abed.{tail}", 3 * TICKS_PER_HOUR


def cmd_apologize(sim, player, args):
    """Own your part and ask their pardon — the amends that drains a grievance
    you earned and mends a bond you damaged (cluster B)."""
    from engine import moods
    wt = sim.tuning.warmth
    a = args.strip()
    if a.startswith("to "):
        a = a[3:]
    o = _find(sim, a)
    if not _reachable(sim, player, o):
        return "they are not here to make amends with.", 1
    if not _warm_cd(sim, o, "apologize", wt.cooldown_hours):
        return f"you have made your peace with {first(o)} for now — give it " \
               f"time.", 1
    f = _freshness(sim, "apologize", o.rid)
    ds = sim.drives.get(o.rid, {}).get(player.rid)
    wronged = (ds and ds.get("grievance", 0) > 0) \
        or o.rel(player.rid).affinity < 0
    if ds:
        ds["grievance"] = clamp(
            ds["grievance"] - wt.apologize_grievance_drain * f, 0, 1)
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + wt.apologize_affinity * f)
    o.rel(player.rid).trust = clampi(
        o.rel(player.rid).trust + wt.apologize_trust * f)
    ro = o.rel(player.rid)
    if ro.bond in ("rival", "enemy") \
            and ro.affinity > sim.tuning.bonds.rival_affinity:
        ro.bond = "acquaintance"
        player.rel(o.rid).bond = "acquaintance"
    moods.soothe(sim, o, ("anger",), 0.5)
    if wronged:
        return f"you own your part to {first(o)} plainly, and ask their " \
               f"pardon. Something in them unclenches.", 2 * TICKS_PER_HOUR
    return f"you offer {first(o)} a kind word; there was little to forgive, " \
           f"but it is warmly taken.", TICKS_PER_HOUR


def cmd_reconcile(sim, player, args):
    """Broker peace between two who are at odds. Usage: reconcile <name> and
    <name>. Success turns on your standing and their trust in you (cluster B)."""
    from engine import drives
    wt = sim.tuning.warmth
    if " and " not in args:
        return "reconcile <name> and <name> — bring two at odds together.", 0
    na, nb = args.split(" and ", 1)
    a, b = _find(sim, na), _find(sim, nb)
    if not a or not b or a is b:
        return "you need two different people to reconcile.", 0
    if not _reachable(sim, player, a) and not _reachable(sim, player, b):
        return "neither is here to broker peace between.", 1
    ra, rb = a.rel(b.rid), b.rel(a.rid)
    at_odds = ra.bond in ("rival", "enemy") or ra.affinity < -15 \
        or rb.affinity < -15
    if not at_odds:
        return f"{first(a)} and {first(b)} bear each other no grudge to mend.", 1
    trust = (a.rel(player.rid).trust + b.rel(player.rid).trust) / 2
    chance = wt.reconcile_chance + trust / 200 + (player.standing() - 40) / 200
    if sim.rng.random() > chance:
        return f"you try to bring {first(a)} and {first(b)} together, but old " \
               f"wounds don't close so easily. Not today.", 2 * TICKS_PER_HOUR
    f = _freshness(sim, "reconcile", min(a.rid, b.rid) * 1000 + max(a.rid, b.rid))
    for x, y in ((a, b), (b, a)):
        r = x.rel(y.rid)
        r.affinity = clampi(r.affinity + wt.reconcile_affinity * f)
        # a brokered peace de-escalates the bond a step (enemy -> rival ->
        # acquaintance), even if the old hurt still shows in the numbers
        if r.bond == "enemy":
            r.bond = "rival"
        elif r.bond == "rival":
            r.bond = "acquaintance"
        d = drives._ds(sim, x.rid, y.rid)
        d["grievance"] = clamp(
            d["grievance"] - wt.reconcile_grievance_drain * f, 0, 1)
    sim.record("reconcile", a, b,
               f"{first(a)} and {first(b)} have made their peace — "
               f"{first(player)} between them.")
    player.reputation = clampi(player.reputation + 3, -50, 50)
    return f"patient words, a hand on each shoulder — {first(a)} and " \
           f"{first(b)} shake on it at last. The valley thinks the better of " \
           f"you for it.", 3 * TICKS_PER_HOUR


def cmd_bonds(sim, player, args):
    """Your circle — who stands where on your friendship ladder (acquaintance →
    friend → confidant → bosom friend), and the matches you've sparked."""
    from engine import social
    social.observe(sim, player)
    return "\n".join(social.circle_lines(sim, player)), 0


def cmd_match(sim, player, args):
    """Introduce two unattached souls and see if it kindles. Usage: match <name>
    and <name>. Your standing, your social hand, and their trust decide it."""
    from engine import social
    if " and " not in args:
        return "match <name> and <name> — put two hearts in each other's way.", 0
    na, nb = args.split(" and ", 1)
    a, b = _find(sim, na), _find(sim, nb)
    if a is None or b is None:
        return "match whom and whom? (two names, joined by 'and')", 0
    return social.make_match(sim, player, a, b)


def cmd_invite(sim, player, args):
    """Draw someone along to a gathering, or home for the evening — a shared
    good time that warms you both (cluster C)."""
    from engine import moods, venues
    wt = sim.tuning.warmth
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to invite.", 1
    av = venues.active(sim)
    where = av["name"] if av else \
        ("your home" if sim.player_dwelling in ("rented", "owned", "spouse")
         else "a turn about the square")
    f = _freshness(sim, "invite", o.rid)
    warm = wt.invite_affinity * (1.3 if o.has("sociable") else 1.0) * f
    o.rel(player.rid).affinity = clampi(o.rel(player.rid).affinity + warm)
    o.rel(player.rid).trust = clampi(o.rel(player.rid).trust + 3 * f)
    sim._adj(player, o, aff=3, trust=1)
    for r in (o, player):
        r.needs["fun"] = clamp(r.needs["fun"] + wt.invite_fun)
        r.needs["social"] = clamp(r.needs["social"] + wt.invite_fun)
    moods.remember(sim, o, "cheer", wt.cheer_memory,
                   f"a good evening with {first(player)}", [player.rid])
    moods.remember(sim, player, "cheer", 0.3,
                   f"a good evening with {first(o)}", [o.rid])
    return f"you draw {first(o)} along to {where}; the hours pass easy, and " \
           f"you're the warmer to each other for them.", 3 * TICKS_PER_HOUR


def cmd_share(sim, player, args):
    """Break out your own cooking and share it. Usage: share [dish] with <name>.
    Nothing warms folk like a meal made by hand (cluster C)."""
    from engine import farm, moods
    wt = sim.tuning.warmth
    who, dish = args, None
    if " with " in args:
        dish, who = args.split(" with ", 1)
        dish = dish.strip() or None
    o = _find(sim, who)
    if not _reachable(sim, player, o):
        return "they are not here to share a meal with.", 1
    have = [d for d in farm.COOK if farm.have(sim, d)]
    if not have:
        return "you've nothing cooked to share — try 'cook' first.", 0
    pick = next((d for d in have if dish and d.startswith(dish.lower())), have[0])
    farm.take_item(sim, pick)
    f = _freshness(sim, "share", o.rid)
    o.needs["hunger"] = clamp(o.needs["hunger"] + farm.dish_recovery(pick))
    o.needs["social"] = clamp(o.needs["social"] + 0.1)
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + wt.share_affinity * f)
    o.rel(player.rid).trust = clampi(o.rel(player.rid).trust + 5 * f)
    sim._adj(player, o, aff=3)
    moods.remember(sim, o, "cheer", wt.cheer_memory + 0.1,
                   f"{first(player)}'s own {pick}, shared", [player.rid])
    return f"you break out your own {pick} and share it with {first(o)} — " \
           f"a meal made by hand is worth ten bought ones.", 3 * TICKS_PER_HOUR


def cmd_praise(sim, player, args):
    """Put in a good word for someone where it will be heard — their standing
    rises, and they know whom to thank (cluster D)."""
    from engine import moods
    wt = sim.tuning.warmth
    o = _find(sim, args)
    if not o:
        return "praise whom?", 0
    if not _present(sim, player) and not _reachable(sim, player, o):
        return "no one here to praise them to.", 1
    f = _freshness(sim, "praise", o.rid)
    o.reputation = clampi(o.reputation + wt.praise_reputation * f, -50, 50)
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + wt.praise_affinity * f)
    o.rel(player.rid).trust = clampi(o.rel(player.rid).trust + 3 * f)
    moods.remember(sim, o, "cheer", wt.cheer_memory * f,
                   f"{first(player)} spoke well of them", [player.rid])
    sim.chron("care", f"{first(player)} speaks warmly of {first(o)} about "
                      f"the town.")
    return f"you put in a good word for {first(o)} where it will be heard. " \
           f"Their standing rises, and they know whom to thank.", \
        2 * TICKS_PER_HOUR


def cmd_defend(sim, player, args):
    """Stand up for someone against the talk — rebut an ugly rumour, lift them
    out from under the cloud, and earn a friend for life (cluster D)."""
    from engine import moods
    wt = sim.tuning.warmth
    o = _find(sim, args)
    if not o:
        return "defend whom?", 0
    lies = [f for f in player.knows.values() if f.subject_rid == o.rid
            and (drama(f) >= 3 or f.juiciness >= 0.6)]
    under_cloud = bool(lies) or o.rumor_rep < 0 or o.reputation < 0
    if not under_cloud:
        return f"there's no talk against {first(o)} that needs answering " \
               f"just now.", 1
    if not _present(sim, player):
        return "no one here to set right.", 1
    for lf in lies[:1]:
        lf.juiciness = max(0.0, lf.juiciness - 0.4)
    fr = _freshness(sim, "defend", o.rid)
    o.reputation = clampi(o.reputation + wt.defend_reputation * fr, -50, 50)
    o.rel(player.rid).affinity = clampi(
        o.rel(player.rid).affinity + wt.defend_affinity * fr)
    o.rel(player.rid).trust = clampi(o.rel(player.rid).trust + 6 * fr)
    moods.remember(sim, o, "cheer", wt.cheer_memory + 0.1,
                   f"{first(player)} stood up for them", [player.rid])
    sim.chron("care", f"{first(player)} spoke up for {first(o)} against the "
                      f"talk going round.")
    return f"you stand up for {first(o)} and put the whisperers in their " \
           f"place. They won't forget who took their side.", 2 * TICKS_PER_HOUR


def cmd_propose(sim, player, args):
    rt = sim.tuning.romance
    o = _find(sim, args)
    if not _reachable(sim, player, o):
        return "they are not here to ask.", 1
    if sim._partnered(player):
        return "you are married already.", 0
    if sim._partnered(o):
        return f"{first(o)} is spoken for.", 1
    ro = o.rel(player.rid)
    if ro.attraction < rt.propose_attraction \
            or ro.affinity < rt.propose_affinity:
        return f"{first(o)} goes still, and gently says not yet. "\
               f"(court them further)", 3
    ra = player.rel(o.rid)
    ra.bond = ro.bond = "partner"
    ra.locked = ro.locked = True
    # marriage is exclusive: clear any courtship the two were in with others,
    # so no jilted suitor's stale 'courting' bond ripens into a rival wedding
    # to the very person you just married.
    sim._break_courtships(player, o.rid)
    sim._break_courtships(o, player.rid)
    if sim.player_dwelling in ("rented", "owned"):
        sim.prev_homes.setdefault(o.rid, o.home)   # so a parting sends them back
        o.home = player.home
    else:
        player.home = o.home
        player.homeless = False
        sim.player_dwelling = "spouse"
    sim.record("marriage", player, o,
               f"{first(player)} and {first(o)} are to be married! The "
               f"whole valley will drink to it.")
    return f"{first(o)} says yes. The banns will be read; the town has "\
           f"its happy scandal — and you have a home with " \
           f"{first(o)} in it.", 4


# ------------------------------------------------------------ favors & law
def cmd_favors(sim, player, args):
    open_fv = [fv for fv in sim.favors
               if not fv["done"] and not fv.get("lapsed")]
    if not open_fv:
        return "no one is waiting on your kindness just now.", 0
    lines = ["ASKED OF YOU"]
    for fv in open_fv:
        asker = sim.byid(fv["asker"])
        if fv["kind"] == "loan":
            lines.append(f"  lend {first(asker)} £{fv['amount']:g} "
                         f"(by day {fv['deadline']})")
        else:
            target = sim.byid(fv["target"])
            lines.append(f"  carry {first(asker)}'s parcel to "
                         f"{first(target)} (by day {fv['deadline']})")
    return "\n".join(lines), 0


def _fulfil_favor(sim, player, fv):
    ft = sim.tuning.favors
    asker = sim.byid(fv["asker"])
    fv["done"] = True
    asker.rel(player.rid).affinity = clampi(
        asker.rel(player.rid).affinity + ft.fulfil_affinity)
    asker.rel(player.rid).trust = clampi(
        asker.rel(player.rid).trust + ft.fulfil_trust)
    sim._adj(player, asker, aff=4)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.1)


def _complete_loan(sim, player, target, fv):
    player.wealth -= fv["amount"]
    target.wealth += fv["amount"]
    _fulfil_favor(sim, player, fv)
    from engine.core import Goal, Step, LifeEvent
    sim.ledger.append(LifeEvent(sim.tick, "debt", target.rid, player.rid,
                                f"{first(target)} owes {first(player)} "
                                f"£{fv['amount']:g}, lent in a hard week.",
                                {"amount": fv["amount"]}))
    target.events.append(len(sim.ledger) - 1)
    target.goals.append(Goal(
        "repay_debt", target.rid, player.rid,
        urgency=sim.tuning.goals.start_urgency,
        steps=[Step("repay", target=player.rid, wealth_min=fv["amount"])],
        data={"amount": fv["amount"], "ledger": len(sim.ledger) - 1}))
    sim.record("debt", player, target,
               f"{first(player)} lent {first(target)} £{fv['amount']:g} "
               f"in a hard week.", amount=fv["amount"])


def cmd_lend(sim, player, args):
    target = _find(sim, args)
    if not target:
        return "lend <name> — to whom?", 0
    fv = next((fv for fv in sim.favors
               if fv["kind"] == "loan" and fv["asker"] == target.rid
               and not fv["done"] and not fv.get("lapsed")), None)
    if fv is None:
        return f"{first(target)} hasn't asked you for money.", 0
    if player.wealth < fv["amount"]:
        return f"you'd need £{fv['amount']:g} and hold " \
               f"£{player.wealth:.1f}.", 0
    if _reachable(sim, player, target):
        _complete_loan(sim, player, target, fv)
        return f"you count out £{fv['amount']:g} into {first(target)}'s " \
               f"hands. They will not forget it. " \
               f"(£{player.wealth:.1f} left)", 2
    # they roam — but coin can always be left safe at their own door.
    if player.location == target.home:
        _complete_loan(sim, player, target, fv)
        return f"{first(target)} is out, so you leave £{fv['amount']:g} " \
               f"wrapped safe at their door. They will not forget it. " \
               f"(£{player.wealth:.1f} left)", 2
    return f"they are not here — hand it over in person, or leave it at " \
           f"their home ({target.home}).", 1


def cmd_deliver(sim, player, args):
    target = _find(sim, args)
    if not target:
        return "deliver <name> — to whom?", 0
    fv = next((fv for fv in sim.favors
               if fv["kind"] == "delivery" and fv["target"] == target.rid
               and not fv["done"] and not fv.get("lapsed")), None)
    if fv is None:
        return f"you carry nothing for {first(target)}.", 0
    ft = sim.tuning.favors
    asker = sim.byid(fv["asker"])
    if _reachable(sim, player, target):
        _fulfil_favor(sim, player, fv)
        target.rel(player.rid).affinity = clampi(
            target.rel(player.rid).affinity + ft.deliver_target_affinity)
        return f"{first(target)} takes the parcel, pleased — and thinks a " \
               f"little better of you and of {first(asker)} both.", 2
    # they roam — but a parcel can always be left at their own door.
    if player.location == target.home:
        _fulfil_favor(sim, player, fv)
        return f"{first(target)} is out, so you leave the parcel at their " \
               f"door. The kindness to {first(asker)} still counts.", 2
    return f"{first(target)} isn't here to take it — hand it over in " \
           f"person, or leave it at their home ({target.home}).", 1


def cmd_whereabouts(sim, player, args):
    """Take a statement about the crime night — it becomes an alibi fact
    that can mechanically contradict what witnesses actually saw."""
    if not sim.mystery or not sim.mystery.event_fired:
        return "whereabouts on what night? Nothing has happened — yet.", 0
    target = _find(sim, args)
    if not _reachable(sim, player, target):
        return "they are not here to ask.", 1
    day = sim.mystery.event_day
    C = sim.mystery.cast.get("culprit")
    if target is C:
        f = rumor.fabricate_alibi(sim, target, [player], day=day)
        return f"{first(target)} is very sure: “{f.text()}”", 3
    f = rumor.inject(sim, target.name, "was seen talking with",
                     "their own hearth", target.home, "all that night",
                     [player], juiciness=0.4, subject_rid=target.rid,
                     kind="alibi", day=day, phase="night")
    return f"{first(target)} thinks back: “{f.text()}”", 3


def cmd_report(sim, player, args):
    """Hand what you hold to the Watch — the honest lever between doing
    nothing and a public accusation."""
    target = _find(sim, args)
    if not target:
        return "report <name> — whom?", 0
    constable = next((r for r in sim.residents
                      if r.role == "constable" and r.alive), None)
    if constable is None:
        return "the town has no constable to hear you.", 0
    if constable is target:
        return "reporting the constable to the constable would be a short "\
               "conversation.", 0
    in_person = _reachable(sim, player, constable)
    at_watch = player.location == "the Watch House"
    if not in_person and not at_watch:
        return f"the constable is not here — find {first(constable)}, or " \
               f"leave your account at the Watch House.", 1
    facts = [f for f in player.knows.values()
             if f.subject_rid == target.rid
             and (f.kind in ("clue", "crime") or f.juiciness >= 0.55
                  or drama(f) >= 3)]
    if not facts:
        return f"you have nothing on {first(target)} worth the "\
               f"constable's time.", 1
    new = 0
    for f in facts:
        if f.lineage not in constable.knows:
            constable.knows[f.lineage] = f.copy()
            new += 1
    constable.rel(player.rid).trust = clampi(
        constable.rel(player.rid).trust + 4)
    from engine import suspicion as susp
    alarming = susp._alarming_facts(sim, constable, target.rid)
    if in_person:
        lines = [f"you lay it out for {first(constable)}: {len(facts)} "
                 f"thing(s), {new} of them news to the law."]
    else:
        lines = [f"{first(constable)} is out, so you set down a written "
                 f"account at the Watch House: {len(facts)} thing(s), "
                 f"{new} of them news to the law."]
    # phase 1.1a: your word is worth your name. A player of standing — or one
    # a present friend will vouch for — gets the law to act on less. The
    # newcomer with nothing behind them must bring more than talk.
    pt = sim.tuning.player
    voucher = next((o for o in _present(sim, player)
                    if o is not constable and o is not target
                    and o.rel(player.rid).trust >= sim.tuning.life.friend_trust
                    and o.standing() >= pt.vouch_standing_min), None)
    weighty = player.standing() >= pt.vouch_standing_min or voucher is not None
    threshold = sim.tuning.suspicion.watch_facts_min
    if weighty:
        threshold = max(1, threshold - 1)
        if voucher is not None:
            lines.append(f"{first(voucher)} speaks up beside you — the "
                         f"constable weighs your word the heavier for it.")
        else:
            lines.append("Your word carries weight in this town; the "
                         "constable takes it seriously.")
    elif player.standing() < pt.warn_standing_min and not alarming:
        lines.append("(A newcomer's say-so only goes so far — bring a "
                     "sighting, a note, a witness.)")
    if len(alarming) >= threshold:
        constable.vigil = (target.rid, sim.tick + 2 * TICKS_PER_DAY)
        if new:
            # the law asking around puts wind up the named: covert plans
            # get postponed while the feeling of being watched lasts
            target.suspicion = clamp(
                target.suspicion
                + sim.tuning.player.report_suspicion_nudge)
        sim.chron("suspicion",
                  f"{first(player)} lays their case before "
                  f"{first(constable)}, who starts watching "
                  f"{first(target)}.")
        lines.append(f"{first(constable)} " + ("hears you out"
                     if in_person else "will find it")
                     + f" — and will be keeping an eye on {first(target)}.")
    else:
        lines.append(f"{first(constable)} " + ("notes it down"
                     if in_person else "will read it") +
                     ". “Bring me more than talk.”")
    return "\n".join(lines), 3


# ------------------------------------------------------- casebook & justice
def _fact_weight(f):
    """Salience: case clues outrank crimes outrank menace outrank chatter."""
    if f.kind == "clue":
        return 3.0 + f.juiciness
    if f.kind == "crime":
        return 2.0 + f.juiciness
    return drama(f) / 4.0 + f.juiciness


def cmd_casebook(sim, player, args):
    if not player.knows:
        return "your casebook is empty.", 0
    lines = ["CASEBOOK"]
    case = [f for f in player.knows.values() if f.kind == "clue"]
    if case:
        lines.append("★ THE CASE:")
        for f in sorted(case, key=lambda f: f.day):
            src = "witnessed" if f.heard_from < 0 else \
                f"per {first(sim.byid(f.heard_from))}" \
                if sim.byid(f.heard_from) else "heard"
            lines.append(f"    “{f.text()}” ({src})")
    by_subject = {}
    for f in player.knows.values():
        if f.kind == "clue":
            continue
        by_subject.setdefault(f.subject_rid, []).append(f)
    ordered = sorted(by_subject.items(),
                     key=lambda kv: -max(_fact_weight(f) for f in kv[1]))
    for rid, facts in ordered:
        o = sim.byid(rid)
        lines.append(f"— {o.name if o else '(unclear)'}:")
        for f in sorted(facts, key=_fact_weight, reverse=True):
            src = "witnessed" if f.heard_from < 0 else \
                f"per {first(sim.byid(f.heard_from))}" \
                if sim.byid(f.heard_from) else "heard"
            when = f" [{f.phase} of day {f.day}]" if f.day >= 0 else ""
            lines.append(f"    “{f.text()}” ({src}){when}")
        for i, a in enumerate(facts):
            for b in facts[i + 1:]:
                if contradicts(a, b):
                    lines.append(f"    ✗ CONTRADICTION: “{a.text()}” "
                                 f"vs “{b.text()}”")
    return "\n".join(lines), 0


_PROFILE_HINT = {
    "textbook": "Build motive, means and opportunity against one name.",
    "hidden_opportunity": "Motive and means may come easy — it is "
                          "OPPORTUNITY (where they were that night) that will "
                          "be the wall here.",
    "frame": "Careful: someone may have been SET UP. A name that looks guilty "
             "at a glance can be cleared by a letter or a witness — find it "
             "before you accuse.",
    "unreliable_witness": "One witness will not be enough. OPPORTUNITY needs "
                          "CORROBORATION — a second, independent sighting — "
                          "before it will hold.",
    "confession": "The physical evidence is thin. Build the MOTIVE, then press "
                  "the weak link — a CONFESSION is what will name them here.",
    "contested_motive": "Two people had reason enough. Motive alone won't part "
                        "them — it is the physical TRACE at the scene that "
                        "settles who.",
}


def cmd_board(sim, player, args):
    if not sim.mystery:
        return "no case on the board.", 0
    m = sim.mystery
    suspects = {f.subject_rid for f in player.knows.values()
                if f.subject_rid >= 0}
    lines = ["THE BOARD"]
    # phase 1.2b: the board names what THIS case turns on, so the player knows
    # the shape of the win before gathering the evidence for it.
    claims = list(getattr(m.profile, "claims", ("motive", "means",
                                                "opportunity")))
    hint = _PROFILE_HINT.get(getattr(m.profile, "name", ""), "")
    lines.append("  This case turns on: " + ", ".join(claims) + ".")
    if hint:
        lines.append(f"  {hint}")
    any_row = False
    for rid in suspects:
        o = sim.byid(rid)
        if not o or o.is_player:
            continue
        marks = {cl: m.claim_support(sim, player, cl, rid) for cl in claims}
        if all(v == "none" for v in marks.values()):
            continue
        any_row = True
        mark = {"supported": "✔", "disputed": "≠", "none": "·"}
        row = "   ".join(f"{cl} {mark[marks[cl]]}" for cl in claims)
        lines.append(f"  {first(o):<14} {row}")
    if not any_row:
        lines.append("  (nothing points anywhere yet)")
    if "identity" in m.player_found:
        lines.append("  → the case converges. You could name them.")
    return "\n".join(lines), 0


def cmd_accuse(sim, player, args):
    target = _find(sim, args)
    if not target:
        return "accuse <name> — whom?", 0
    if not sim.mystery:
        # no cast case: accuse is a PUBLIC SPEECH ACT that shifts town belief
        from engine import belief
        r = belief.public_accuse(sim, player, target)
        if r["grounded"]:
            lines = [f"You stand up and name {first(target)} before the town. "
                     f"There's enough already whispered that it takes hold — "
                     f"eyes turn, and the constable's among them.",
                     f"Town belief against them: {r['belief']:.0%}; "
                     f"{r['conviction']} now count themselves convinced."]
        else:
            lines = [f"You name {first(target)} before the town — but you've "
                     f"nothing to show for it. The muttering turns on YOU, not "
                     f"them. Your standing takes the blow, and {first(target)} "
                     f"will remember the insult.",
                     "Bring something real next time — a sighting, a note, a "
                     "witness — or hold your tongue."]
        return "\n".join(lines), 2
    v = sim.mystery.accuse(sim, player, target)
    outcome = v.get("outcome")
    lines = []
    if outcome == "prevented":
        lines.append(f"You name {first(target)} before it happens. "
                     f"The watch is set; the intended victim is warned.")
    elif outcome == "convicted":
        lines.append(f"VERDICT: you named {first(target)} — RIGHT.")
    elif outcome == "wrong":
        if v["pre_event"]:
            lines.append(f"You accuse {first(target)} — wrongly. They will "
                         f"not forget it, the village doubts you now, and "
                         f"whoever is really moving in the dark just got "
                         f"more careful.")
        else:
            lines.append(f"VERDICT: you named {first(target)} — WRONG.")
    else:   # unproven — right name, not enough behind it
        lines.append(f"You point at {first(target)}. You may even be right — "
                     f"but a bare name is not proof, and the village will not "
                     f"move on it.")
    lines.append(f"Evidential support: {v['n_supported']}/3 "
                 f"({', '.join(k + ':' + s for k, s in v['support'].items())})")
    if outcome == "convicted" and v["n_supported"] >= 3:
        lines.append("Airtight: the truth, proven. The town will sleep again.")
    elif outcome == "convicted":
        lines.append("Enough to convict — the case holds.")
    elif outcome == "unproven":
        lines.append("Gather more — motive, means, or opportunity — before "
                     "you stake your name again.")
    elif outcome == "wrong" and v["n_supported"] >= 2:
        lines.append("Wrong — but honestly argued. The evidence misled you.")
    return "\n".join(lines), 2


def cmd_skills(sim, player, args):
    """Your skills — they grow with the doing, and higher levels pay off."""
    from engine import skills
    return "\n".join(skills.skills_lines(sim)), 0


def cmd_hobbies(sim, player, args):
    """Your hobbies — the fiddle, a song, a tale, the whittling knife. They grow
    with practice, and can be 'perform'ed to a room."""
    from engine import hobbies
    return "\n".join(hobbies.hobbies_lines(sim)), 0


def cmd_perform(sim, player, args):
    """Perform a hobby to whoever's in the room — it lifts spirits, warms folk to
    you, and earns standing (most at the venue that suits it, or a festival).
    Usage: perform <fiddle|song|tale|whittling>."""
    from engine import hobbies
    q = (args or "").strip()
    if not q:
        return ("perform what? " + ", ".join(hobbies.HOBBIES) +
                "  (see 'hobbies')", 0)
    key = hobbies.match(q)
    if key is None:
        return f"you don't take up '{args}'. (fiddle, song, tale, whittling)", 0
    return hobbies.perform(sim, player, key)


def cmd_travel(sim, player, args):
    """Take a day's journey to a neighbouring place — a market town, the autumn
    fair, the coast. Carry your wares to a wider market, and bring home the news
    of the world (a fled culprit may be sighted elsewhere). Usage: travel
    <place>. (No arg = where you can go.)"""
    from engine import travel
    q = (args or "").strip()
    if not q:
        return "\n".join(travel.where_lines(sim)), 0
    key = travel.match(q)
    if key is None:
        names = ", ".join(pl["name"] for pl in travel.PLACES.values())
        return f"there's no '{args}' within a day's reach. ({names})", 0
    return travel.trip(sim, player, key)


def cmd_memoir(sim, player, args):
    """Your memory book — the moments of a life kept for their own sake (a
    wedding, a case seen through, the first frost). Jot your own with 'note'."""
    from engine import memoir
    memoir.observe(sim, player)
    return "\n".join(memoir.memoir_lines(sim)), 0


def cmd_note(sim, player, args):
    """Jot a moment of your own into the memory book. Usage: note <something>."""
    from engine import memoir
    text = (args or "").strip()
    if not text:
        return "note what? (a line for the memory book — 'note ...')", 0
    memoir.capture(sim, f"“{text}”")
    return "You set it down in the memory book.", 0


def cmd_aspirations(sim, player, args):
    """Your journal of aspirations — the soft goals that give a life its shape."""
    from engine import aspire
    return "\n".join(aspire.journal_lines(sim, player)), 0


def cmd_aspire(sim, player, args):
    """Set your heart on an aspiration. Usage: aspire <name>. (No arg = journal.)"""
    from engine import aspire
    a = (args or "").strip().lower()
    if not a:
        return "\n".join(aspire.journal_lines(sim, player)), 0
    match = next((asp for asp in aspire.ASPIRATIONS
                  if asp["key"].startswith(a) or a in asp["title"].lower()), None)
    if match is None:
        return "no aspiration by that name. (type 'aspirations' to see them)", 0
    aspire.adopt(sim, player, match["key"])
    return f"you set your heart on it — {match['title']}: {match['blurb']}", 0


def cmd_status(sim, player, args):
    from engine.core import season_of
    lt, ht = sim.tuning.life, sim.tuning.homes
    n = player.needs
    d = day_of(sim.tick)
    until_rent = (lt.rent_period_days - ((d - 1) % lt.rent_period_days)) \
        % lt.rent_period_days or lt.rent_period_days
    rank = RANK_NAMES.get(player.job_rank, "")
    job = f"{rank + ' ' if rank else ''}{player.job} " \
          f"({JOBS[player.job]['start']:02d}–" \
          f"{JOBS[player.job]['end']:02d} at {JOBS[player.job]['place']})" \
        if player.job else "none"
    if player.job_fired:
        job += " — DISMISSED"
    worn = "  (worn down — your memory for detail suffers)" \
        if n["fun"] < 0.15 else ""
    dwelling = {"tavern": "a room at the Tavern",
                "rented": f"your rented cottage",
                "owned": "your own cottage",
                "spouse": f"home, with your spouse"}[sim.player_dwelling]
    rent_amt = lt.rent if sim.player_dwelling == "tavern" \
        else ht.cottage_rent
    rent_line = "  no rent — the roof is yours" \
        if sim.player_dwelling in ("owned", "spouse") else \
        f"  rent £{rent_amt:g} due in {until_rent} day(s)" \
        + (f"; ARREARS £{sim.player_arrears:g} — you sleep rough"
           if player.homeless else "")
    spouse = next((first(sim.byid(oid)) for oid, rel in player.rels.items()
                   if rel.bond == "partner" and sim.byid(oid)), None)
    lines = [
        f"{stamp(sim.tick)} ({season_of(sim.tick, sim.tuning.calendar.season_days)}) "
        f"— {player.location}",
        f"  energy {n['energy']:.0%}  hunger {n['hunger']:.0%}  "
        f"spirits {n['fun']:.0%}{worn}",
        f"  £{player.wealth:.1f}; standing {player.standing():.0f}; "
        f"trade: {job}",
        f"  living in {dwelling}"
        + (f"; married to {spouse}" if spouse else ""),
        rent_line,
    ]
    if sim.player_titles:
        lines.append("  known as: " + ", ".join(sim.player_titles))
    from engine import background
    bl = background.background_line(sim)
    if bl:
        lines.append(bl)
    from engine import notoriety
    nl = notoriety.status_line(sim)
    if nl:
        lines.append(nl)
    return "\n".join(lines), 0


def cmd_join(sim, player, args):
    """Take part in whatever gathering is on — a good night out, and a good
    place to read the town."""
    from engine import venues, moods
    av = venues.active(sim)
    if not av:
        return "nothing is gathering just now. (cards, choir, a dance, the " \
               "grange supper — each keeps its own night)", 0
    if player.location != av["place"]:
        return f"{av['name']} is at {av['place']} — go there to join in.", 1
    vt = sim.tuning.venues
    player.needs["fun"] = clamp(player.needs["fun"] + vt.player_join_fun)
    player.needs["social"] = clamp(player.needs["social"] + vt.player_join_fun)
    moods.remember(sim, player, "cheer", vt.cheer_memory,
                   f"a good evening at {av['name']}")
    here = _present(sim, player)
    line = f"you throw yourself into {av['name']}."
    if here:
        o = here[0]
        venues.flavour(sim, player, o, av["place"])
        line += f" You fall in with {first(o)}."
    return "\n".join([line] + _read_the_room(sim, player, here)), \
        3 * TICKS_PER_HOUR


def _read_the_room(sim, player, here):
    """Phase 1.1c: a gathering is an investigative surface. Being among folk,
    the player marks who came (fresh first-hand sightings), who is
    conspicuously absent among the faces they're already watching, and who in
    the room cannot stand near whom — the town's tensions, read in one glance."""
    lines = []
    # first-hand sightings — worth more than any second-hand tale
    for o in here:
        player.observe(sim.tick, o.rid, player.location, "at the gathering")
    # the faces already in your casebook: who is here, who is markedly not
    watched = {f.subject_rid for f in player.knows.values()
               if f.subject_rid >= 0}
    if watched:
        present_ids = {o.rid for o in here}
        absent = [sim.byid(rid) for rid in watched
                  if sim.byid(rid) and sim.byid(rid).alive
                  and rid not in present_ids and rid != player.rid]
        absent = [o for o in absent if o.location != player.location]
        if absent and len(here) >= 4:
            names = ", ".join(first(o) for o in absent[:2])
            lines.append(f"  half the valley is here — but not {names}. "
                         f"You note the absence.")
    # tension you can see: two in the room who are enemies or rivals
    for i, a in enumerate(here):
        for b in here[i + 1:]:
            rel = a.rel(b.rid)
            if rel.bond in ("enemy", "rival") or rel.affinity < -25:
                lines.append(f"  {first(a)} keeps to the far side of the "
                             f"room from {first(b)} — old bad blood, plain "
                             f"to see.")
                return lines                 # one telling rift is enough
    return lines


COMMANDS = {
    "join": cmd_join,
    "look": cmd_look, "map": cmd_map, "go": cmd_go, "wait": cmd_wait,
    "sleep": cmd_sleep, "eat": cmd_eat, "work": cmd_work, "pay": cmd_pay,
    "talk": cmd_talk, "chat": cmd_chat, "treat": cmd_treat, "ask": cmd_ask,
    "follow": cmd_follow, "search": cmd_search, "routine": cmd_routine,
    "warn": cmd_warn, "spread": cmd_spread, "rummage": cmd_rummage,
    "mail": cmd_mail, "breakin": cmd_breakin, "break": cmd_breakin,
    "favors": cmd_favors, "lend": cmd_lend, "deliver": cmd_deliver,
    "whereabouts": cmd_whereabouts, "report": cmd_report,
    "home": cmd_home, "furnish": cmd_furnish, "garden": cmd_garden,
    "give": cmd_give, "decorate": cmd_decorate, "treasures": cmd_treasures,
    "place": cmd_place, "furniture": cmd_furniture, "rooms": cmd_rooms,
    "host": cmd_host,
    "family": cmd_family, "child": cmd_child, "teach": cmd_teach,
    "play": cmd_play, "legacy": cmd_legacy,
    "plant": cmd_plant, "harvest": cmd_harvest, "coop": cmd_coop,
    "feed": cmd_feed, "cook": cmd_cook, "craft": cmd_craft, "sell": cmd_sell,
    "larder": cmd_larder,
    "forage": cmd_forage, "fish": cmd_fish, "donate": cmd_donate,
    "catalogue": cmd_catalogue, "catalog": cmd_catalogue,
    "collection": cmd_catalogue,
    "projects": cmd_projects, "project": cmd_projects,
    "contribute": cmd_contribute, "compete": cmd_compete,
    "folklore": cmd_folklore, "legends": cmd_folklore, "hear": cmd_hear,
    "lay": cmd_lay,
    "adopt": cmd_adopt, "walk": cmd_walk, "companion": cmd_companion,
    "pet": cmd_companion, "letters": cmd_letters, "reply": cmd_reply,
    "send": cmd_send,
    "apply": cmd_apply, "labor": cmd_labor, "labour": cmd_labor,
    "court": cmd_court, "propose": cmd_propose,
    "leave": cmd_leave, "confront": cmd_confront, "forgive": cmd_forgive,
    "console": cmd_console, "tend": cmd_tend, "apologize": cmd_apologize,
    "apologise": cmd_apologize, "reconcile": cmd_reconcile, "invite": cmd_invite,
    "share": cmd_share, "praise": cmd_praise, "defend": cmd_defend,
    "casebook": cmd_casebook, "board": cmd_board, "accuse": cmd_accuse,
    "aspirations": cmd_aspirations, "aspire": cmd_aspire,
    "journal": cmd_aspirations, "goals": cmd_aspirations, "skills": cmd_skills,
    "hobbies": cmd_hobbies, "hobby": cmd_hobbies, "perform": cmd_perform,
    "travel": cmd_travel, "trip": cmd_travel, "journey": cmd_travel,
    "memoir": cmd_memoir, "diary": cmd_memoir, "note": cmd_note,
    "bonds": cmd_bonds, "circle": cmd_bonds, "match": cmd_match,
    "status": cmd_status,
}


def execute(sim, player, line):
    """Run one command line; advance time by its cost. Returns output text."""
    line = line.strip()
    if not line:
        return ""
    verb, _, args = line.partition(" ")
    verb = verb.lower()
    if verb == "help":
        return __doc__.split("Commands:")[1]
    fn = COMMANDS.get(verb)
    if fn is None:
        return f"unknown command '{verb}' (try: help)"
    text, ticks = fn(sim, player, args.strip())
    advance(sim, ticks, player)
    from engine import aspire            # soft-goals: reflect what you just did
    aspire.check(sim, player)            # player-only → headless untouched
    from engine import memoir            # ...and keep the moments worth keeping
    memoir.observe(sim, player)          # player-only → headless untouched
    from engine import social            # ...and mark who's climbed your ladder
    social.observe(sim, player)          # player-only → headless untouched
    return tidy(text)


def choose_background(sim, player):
    """At the start, shape who the newcomer is and why they came (1.16). The
    background seeds a real thread into the town — a secret, a sought soul, an
    old flame. Skipped as a 'drifter' leaves the classic blank-slate player."""
    from engine import background
    print("\n".join(background.creation_lines()))
    while True:
        try:
            line = input("your past> ").strip().lower()
        except EOFError:
            line = ""
        if line in ("", "drifter", "none", "blank"):
            print("A drifter, then — no past worth the telling.\n")
            return
        key = background.match(line)
        if key:
            print(background.create(sim, player, key) + "\n")
            return
        print("  (a past by name, or 'drifter' for a blank slate)")


def choose_job(sim, player):
    print("A newcomer needs a trade — the rent will not pay itself.")
    for name, j in JOBS.items():
        print(f"  {name:<11} {j['start']:02d}:00–{j['end']:02d}:00 at "
              f"{j['place']} — {j['blurb']}")
    print("  none        live on your savings, and your wits")
    while True:
        try:
            line = input("your trade> ").strip().lower()
        except EOFError:
            line = ""
        if line in ("", "none"):
            player.job = ""
            print("No trade, then. Your purse had better be deep.\n")
            return
        match = next((n for n in JOBS if n.startswith(line)), None)
        if match:
            player.job = match
            j = JOBS[match]
            print(f"You are the new {match}: {j['start']:02d}:00–"
                  f"{j['end']:02d}:00 at {j['place']}.\n")
            return
        print("(barkeep, post clerk, farmhand, or none)")


def _drain_notices(sim):
    for note in sim.player_notices:
        print(f"  ! {tidy(note)}")
    sim.player_notices.clear()


def _choose_heir(sim, player, successors):
    """Offer to continue the campaign through a grown child. Returns the chosen
    heir, or None to end the run."""
    from engine.core import first
    print("\nBut the line need not end here. Grown, and of your blood:")
    for i, h in enumerate(successors, 1):
        job = f", {h.job}" if h.job else ""
        print(f"  {i}. {h.name} ({h.age}{job})")
    print("  0. let the story end here")
    while True:
        try:
            pick = input("Continue through whom? > ").strip()
        except (EOFError, KeyboardInterrupt):
            return None
        if pick in ("0", "", "no", "end"):
            return None
        if pick.isdigit() and 1 <= int(pick) <= len(successors):
            return successors[int(pick) - 1]
        match = next((h for h in successors
                      if pick.lower() in h.name.lower()), None)
        if match:
            return match
        print("  (a number, a name, or 0 to end)")


def repl(sim, player):
    print(f"\nYou are {player.name}, newly lodged at the Tavern.")
    print("Something in this town is wrong. Type 'help' for commands.\n")
    if sim.player_background is None and sim.tick == 0:
        choose_background(sim, player)
    if not player.job:
        choose_job(sim, player)
    total = sim.days * TICKS_PER_DAY if sim.days > 0 else None
    while True:
        if sim.player_slain:
            print("\n" + "=" * 74)
            print(sim.player_slain["text"])
            # the Dynast's continuation: die full of years with a grown child,
            # and the line may go on through them (1.11)
            from engine import legacy
            successors = legacy.heirs(sim, player) \
                if sim.player_slain.get("old_age") else []
            if successors:
                heir = _choose_heir(sim, player, successors)
                if heir is not None:
                    player = legacy.hand_off(sim, player, heir)
                    print("=" * 74)
                    continue
            print("A LONG LIFE, WELL LIVED — THE END"
                  if sim.player_slain.get("old_age")
                  else "A LIFE CUT SHORT — GAME OVER")
            print("=" * 74)
            print("\n".join(sim.report_lines()))
            return
        if sim.player_jailed:
            v = sim.player_jailed
            print("\n" + "=" * 74)
            print(v["text"])
            if v["wrongful"]:
                print("You are innocent of what they say. It does not "
                      "matter tonight.")
            print("THE LOCK-UP — GAME OVER")
            print("=" * 74)
            print("\n".join(sim.report_lines()))
            return
        if total and sim.tick >= total:
            print("\n— The days you gave yourself are spent. —")
            print("\n".join(sim.report_lines()))
            return
        _drain_notices(sim)
        try:
            line = input(f"[{stamp(sim.tick)} | {player.location}] > ")
        except EOFError:
            print()
            return
        if line.strip().lower() in ("quit", "exit"):
            print("\n".join(sim.report_lines()))
            return
        out = execute(sim, player, line)
        if out:
            print(out)
