"""
travel.py — travel & neighbouring places (phase 1.15)
=====================================================
A fair over the hill, a market town, a coastal village — a few places reachable
by a day's travel that the valley-folk VISIT but do not live in. The home valley
stays the intimate centre; the neighbours are kept deliberately THIN — a name, a
few goods, and the outside world's news — so the single-village closeness is
never diluted.

What a trip is for:
  • OUTSIDE NEWS — the wider world hears of your valley's trouble, and word comes
    back the other way. Chiefly: a culprit who has FLED can be SIGHTED elsewhere,
    and that word — a real, held fact about them — comes home in your ear. A live
    case's public lead can reach you here too, if it somehow hadn't yet.
  • A WIDER MARKET — carry your wares (what you've cooked and crafted) to a bigger
    market and they fetch a better price than the village square gives.
  • A CHANGE OF SCENE — a day away lifts the spirits; the seasonal fair most of
    all, and a practised hand can earn standing performing to its crowd.
  • NEW FACES — now and then a soul follows the road back and settles in the
    valley (dialable; a thin trickle by default), the immigration hook.

PLAYER-ONLY: every verb lives in the REPL and is never called headless (no player
exists there), so the frozen NPC event stream is byte-identical — travel adds NO
hook to sim.step()/director/daily. A trip advances time by running the ordinary
simulation forward (the same thing every command does), so the town lives its day
while you are away; all outcomes are player-facing grants. State on the sim,
snapshotted:
  sim.travel_log    = [place_key, ...]   (every trip taken, in order)
  sim.traded_abroad = bool               (have you carried wares to a wider market)
  sim._last_trip_day
"""
from .core import first, clamp, clampi, day_of, season_of, TICKS_PER_DAY


# key -> the neighbouring place. `days` folds in there AND back; `season` (if set)
# gates it to one quarter of the year; `fair` marks the festive one.
PLACES = {
    "harrowgate": {
        "name": "Harrowgate",
        "days": 1, "season": None, "fair": False, "newcomers": True,
        "blurb": "a larger market town a day down the valley road — a proper "
                 "square, a corn exchange, and more faces than you can name.",
        "news": [
            "the corn exchange is loud with the price of wheat, and a hanging up "
            "at the assizes that has nothing to do with you.",
            "a railway is talked of, five valleys over — some swear it will come, "
            "some that it never shall.",
            "a Harrowgate draper shows cloth from the mills; the seamstress back "
            "home would sniff at the weave.",
        ],
    },
    "fair": {
        "name": "the Michaelmas Fair",
        "days": 1, "season": "autumn", "fair": True, "newcomers": True,
        "blurb": "the great autumn hiring-fair on the common — stalls, a fiddler, "
                 "a strong-man, and half the county come to gawp and haggle.",
        "news": [
            "a ballad-seller cries a murder-sheet — a killing three counties off, "
            "sung to a tune you can't shake.",
            "the hiring-boards are thick with lads seeking a place; a farm or two "
            "back home could use the hands.",
            "a showman's booth promises a mermaid and delivers a stitched-up "
            "monkey; the crowd boos and pays again.",
        ],
    },
    "saltmarsh": {
        "name": "Saltmarsh",
        "days": 2, "season": None, "fair": False, "newcomers": False,
        "blurb": "a coastal village two days out where the land gives up to grey "
                 "water — salt, fish, and folk who watch the tide more than the "
                 "clock.",
        "news": [
            "a boat came in short-handed; there is quiet talk of what the sea "
            "kept.",
            "the salt-house men speak of a ship's chandler ruined and vanished — "
            "debts, they reckon, and a fast horse.",
            "gulls and grey light and the long hiss of the shingle; you come back "
            "with the sea still in your ears.",
        ],
    },
}


# what you'll carry to a wider market: the things you MAKE (not raw crops you'd
# want for the pot). Populated lazily from farm's tables.
def _wares():
    from . import farm
    return set(farm.COOK) | set(farm.CRAFT) | {a[0] for a in farm.ANIMALS.values()}


def log(sim):
    d = getattr(sim, "travel_log", None)
    if d is None:
        d = sim.travel_log = []
    return d


def visited(sim):
    """Distinct neighbouring places you've been to."""
    return set(log(sim))


def match(q):
    q = (q or "").strip().lower()
    if not q:
        return None
    for k, pl in PLACES.items():
        if q in k or q in pl["name"].lower():
            return k
    return None


def season_now(sim):
    return season_of(sim.tick, sim.tuning.calendar.season_days)


def reachable(sim):
    """(key, place) for every neighbour open just now — the seasonal fair only
    stands in its own quarter of the year."""
    s = season_now(sim)
    return [(k, pl) for k, pl in PLACES.items()
            if pl["season"] is None or pl["season"] == s]


def can_go(sim, player, key):
    """(ok, why-not). A trip needs an open road and a free hand."""
    if key not in PLACES:
        return False, "there is no such place within a day's reach."
    pl = PLACES[key]
    if pl["season"] and pl["season"] != season_now(sim):
        return False, (f"{pl['name']} only stands in {pl['season']} — there's "
                       f"nothing there now.")
    if sim.player_jailed:
        return False, "you'll go no further than the lock-up just now."
    tt = sim.tuning.travel
    d = day_of(sim.tick)
    since = d - getattr(sim, "_last_trip_day", -999)
    if since < tt.trip_spacing_days:
        return False, ("you've only just got back — the trade at home wants "
                       "minding before you set off again.")
    return True, ""


# ---- the trip ------------------------------------------------------------
def trip(sim, player, key):
    """Journey to a neighbouring place and back. Advances the town by the
    trip's length (you are away; the valley lives its day without you), then
    hands you the day's takings: wares sold, news heard, a change of scene.
    Returns (message, 0) — time is spent inside, not by the caller."""
    ok, why = can_go(sim, player, key)
    if not ok:
        return why, 0
    pl = PLACES[key]
    tt = sim.tuning.travel

    # --- away you go: run the ordinary sim forward while you're gone --------
    prev_action = player.action
    player.action = "sleep"                 # abroad: out of the town's day
    ticks = pl["days"] * TICKS_PER_DAY
    for _ in range(ticks):
        sim.step()
        if sim.player_jailed or sim.player_slain:
            player.action = "idle"
            return (f"word reaches you on the road and you turn straight back — "
                    f"there is no more journeying now.", 0)
    player.action = "idle" if prev_action == "sleep" else prev_action
    sim._last_trip_day = day_of(sim.tick)
    log(sim).append(key)

    # a bed and board on the road, and the tonic of a change of scene
    player.needs["energy"] = clamp(max(player.needs["energy"], tt.rested_to))
    player.needs["hunger"] = clamp(max(player.needs["hunger"], tt.fed_to))
    lift = tt.fair_lift if pl["fair"] else tt.trip_lift
    player.needs["fun"] = clamp(player.needs["fun"] + lift)
    player.needs["social"] = clamp(player.needs["social"] + lift)

    parts = [f"You set off for {pl['name']} — {pl['blurb']}"]
    parts.append(_trade(sim, player, key))
    parts.append(_outside_news(sim, player, key))
    if pl["fair"]:
        parts.append(_fair_turn(sim, player))
    parts.append(_memento(sim, player, key))
    if pl["newcomers"]:
        parts.append(_maybe_newcomer(sim, player, key))
    homecoming = "near dark" if pl["days"] == 1 else "on the second evening"
    parts.append(f"You come home to the valley {homecoming}, glad of your own "
                 f"hearth.")
    return "\n".join(p for p in parts if p), 0


def _trade(sim, player, key):
    """Carry your wares to the wider market — dishes and craft-goods fetch a
    better price than the home square. Raw crops you keep for the pot."""
    tt = sim.tuning.travel
    from . import farm
    wares = _wares()
    ld = farm.larder(sim)
    to_sell = [(item, qty) for item, qty in sorted(ld.items())
               if item in wares and qty > 0]
    if not to_sell:
        return ("You'd brought nothing to trade — a pity, the prices were "
                "keener than home.")
    total, sold = 0.0, []
    for item, qty in to_sell:
        farm.take_item(sim, item, qty)
        coin = farm.value_of(sim, item) * qty * tt.market_premium
        total += coin
        sold.append(f"{qty} {item}")
    total = round(total, 1)
    player.wealth += total
    sim.traded_abroad = True
    return (f"You sell your wares in the great market — {', '.join(sold)} — for "
            f"£{total:g}, a better price than the valley gives.")


def _outside_news(sim, player, key):
    """The wider world's word. Chiefly: a fled culprit sighted elsewhere, come
    home to you as a real, held fact. Else a live case's public lead, if it had
    somehow passed you by. Else the flavour of far-off places."""
    pl = PLACES[key]
    m = sim.mystery
    if m is not None and not m.resolved:
        C = m.cast.get("culprit")
        # the marquee hook: they ran, and the wider country has eyes
        if getattr(m, "fled", False) and C is not None \
                and "sighted_away" not in m.moves:
            m.moves.add("sighted_away")
            _fled_word(sim, player, m, C, pl)
            return (f"And there — a face at the edge of the crowd, gone before "
                    f"you're sure. Word runs the roads faster than a guilty foot: "
                    f"{first(C)} has been SEEN, here, {pl['name']}-way. The valley "
                    f"will want to know their killer did not vanish into air.")
        # even away, folk have heard of the trouble at home
        if getattr(m, "event_fired", False):
            got = m.open_case(sim, player)
            if got is not None:
                return (f"Strangers ask after your valley — the trouble there is "
                        f"talked of even here. What you learn of it in the telling "
                        f"stays with you.")
    return "News of the wider world: " + sim.stream("travel").choice(pl["news"])


def _fled_word(sim, player, m, C, pl):
    """Mint a real sighting-fact about the fled culprit and hand it to the
    player — a lead the casebook holds, and closure on where they ran."""
    from . import rumor
    note = (f"{first(C)} was seen at {pl['name']}, a day's road off — travelling "
            f"light and quick, and asking after no one. Flight, and no mistaking "
            f"it.")
    rumor.inject(sim, "", "", "", pl["name"], "", [player],
                 juiciness=0.7, subject_rid=C.rid, kind="sighting", note=note)


def _fair_turn(sim, player):
    """The fair is a stage. A practised hand at a hobby earns standing before a
    crowd of strangers — a name that travels."""
    tt = sim.tuning.travel
    from . import skills, hobbies
    best = max(hobbies.HOBBIES, key=lambda k: skills.level(sim, k))
    lvl = skills.level(sim, best)
    if lvl < tt.fair_perform_level:
        return ("You take your fill of the fair — the fiddler, the tumblers, the "
                "smell of frying and crushed grass.")
    name = hobbies.HOBBIES[best][0]
    gain = round(tt.fair_standing_base + tt.fair_standing_per_level * (lvl - 1), 1)
    player.reputation = clampi(player.reputation + gain, -50, 50)
    return (f"You take a turn at {name} before the fair-crowd — a ring of "
            f"strangers, and they clap you off. Word of it will drift home before "
            f"you do.")


def _memento(sim, player, key):
    """A small thing carried home — a comfort for the house, or just a curio."""
    tt = sim.tuning.travel
    rng = sim.stream("travel")
    if rng.random() < tt.memento_comfort_chance \
            and sim.player_dwelling in ("rented", "owned"):
        sim.player_comfort += 1
        return ("You bring back a small handsome thing for the house — it will "
                "sit well on the shelf, and warm the room a little.")
    curio = rng.choice(["a twist of striped rock", "a printed broadside",
                        "a paper of foreign pins", "a shell from the strand",
                        "a tin whistle", "a length of good ribbon"])
    return f"You carry home {curio} — a small memento of the road."


def _maybe_newcomer(sim, player, key):
    """Now and then a soul follows the road back and settles — the immigration
    hook. A thin trickle (dialable), and never from the quiet coast; the valley
    stays small on purpose."""
    tt = sim.tuning.travel
    if tt.newcomer_chance <= 0:
        return ""
    if sim.stream("travel").random() >= tt.newcomer_chance:
        return ""
    from . import world
    before = len(sim.residents)
    r = world.spawn_newcomer(sim)
    if len(sim.residents) > before and r is not None:
        return (f"You fall in with {first(r)} on the road, bound for the valley "
                f"to try their luck — a new face come home with you.")
    return ""


# ---- readout -------------------------------------------------------------
def where_lines(sim):
    lines = ["BEYOND THE VALLEY  (a day or two's travel — 'travel <place>')"]
    open_now = dict(reachable(sim))
    for k, pl in PLACES.items():
        been = "✔ " if k in visited(sim) else "  "
        when = "" if pl["season"] is None else f" [{pl['season']} only]"
        shut = "" if k in open_now else "  — not open now"
        days = "a day there and back" if pl["days"] == 1 \
            else f"{pl['days']} days away"
        lines.append(f" {been}{pl['name']}{when} — {days}.{shut}")
        lines.append(f"      {pl['blurb']}")
    lines.append("  (carry your cooking & craft-wares to sell at a better price;"
                 " word of the wider world comes home in your ear.)")
    return lines
