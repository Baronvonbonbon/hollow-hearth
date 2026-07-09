"""
hobbies.py — expressive hobbies & performance (phase 1.14)
==========================================================
An expressive life beyond work. Four hobbies — the fiddle, a song, a told tale,
the whittling knife — that improve with practice like any skill (they ride 1.8's
skill curve, kept in sim.player_skills under their own keys) and, unlike a trade,
can be PERFORMED to a room.

A performance draws and moves a crowd: it lifts the spirits of everyone present,
warms them a little to you, may spark a courtship under the eyes of the room, and
earns standing that scales with your skill and the size of the audience — most of
all at a venue that suits the turn (a fiddle at the dance, a song at the choir) or
amid a festival. A known performer becomes a face the valley is glad to see.
Whittling is the quiet one: performed, it also leaves a little carving in hand.

PLAYER-ONLY: practising and performing live in the REPL; the crowd effects are
laid only when the player performs (no player → never), so the headless NPC
stream is byte-identical. XP lives in sim.player_skills (snapshotted with 1.8).
"""
from .core import first, clamp, clampi


# key -> (name, the doing, past tense for the chronicle, venue activity it shines at)
HOBBIES = {
    "fiddle":    ("the fiddle", "play a reel", "played a reel", "dance"),
    "song":      ("singing", "raise a song", "raised a song", "choir"),
    "tale":      ("tale-telling", "tell a tale", "told a tale", "club"),
    "whittling": ("whittling", "whittle a while", "whittled and yarned", "market"),
}


def is_hobby(key):
    return key in HOBBIES


def match(q):
    q = (q or "").strip().lower()
    if not q:
        return None
    for k, (name, *_r) in HOBBIES.items():
        if q in k or q in name.lower():
            return k
    return None


def practice(sim, player, hobby):
    """Train a hobby by doing; announce a level-up in its own voice."""
    from . import skills
    st = sim.tuning.skills
    before = skills.level(sim, hobby)
    sim.player_skills[hobby] = sim.player_skills.get(hobby, 0.0) + st.xp_per_use
    after = skills.level(sim, hobby)
    if after > before and len(sim.player_notices) < 12:
        name = HOBBIES[hobby][0]
        sim.player_notices.append(
            f"✦ your hand at {name} is now level {after} — the room feels it.")
    return after


# ---- performing to a room ------------------------------------------------
def _audience(sim, player):
    return [o for o in sim.residents
            if o.alive and not o.is_player and not sim._is_child(o)
            and o.location == player.location and sim.tick >= o.travel_until
            and o.action != "sleep"]


def _setting_bonus(sim, player, hobby):
    """A turn lands harder in the right room — its matching venue, or a festival."""
    from . import venues, civic
    ht = sim.tuning.hobbies
    if civic.festival_now(sim) and player.location == "the Market Square":
        return ht.festival_bonus, "amid the festival"
    av = venues.active(sim)
    if av and av["place"] == player.location:
        if av["activity"] == HOBBIES[hobby][3]:
            return ht.venue_match_bonus, f"at {av['name']}"
        return ht.venue_bonus, f"at {av['name']}"
    return 0.0, ""


def perform(sim, player, hobby):
    """Perform a hobby to whoever's in the room. Returns (message, ticks)."""
    from . import skills, moods
    ht = sim.tuning.hobbies
    name, doing, past, _act = HOBBIES[hobby]
    crowd = _audience(sim, player)
    setting, where = _setting_bonus(sim, player, hobby)
    lvl = skills.level(sim, hobby)
    practice(sim, player, hobby)              # performing is practice too

    if not crowd:
        player.needs["fun"] = clamp(player.needs["fun"] + 0.1)
        return (f"you {doing} to an empty room — good practice, at least; the "
                f"playing comes easier for it.", ht.perform_hours * _TPH())

    # the room is moved in proportion to your skill and the setting
    lift = clamp(ht.base_lift + ht.lift_per_level * (lvl - 1) + setting)
    warmed = 0
    for o in crowd:
        moods.remember(sim, o, "cheer", lift, f"{first(player)}'s {name}")
        r = o.rel(player.rid)
        r.affinity = clampi(r.affinity + ht.affinity)
        warmed += 1
    # standing for a turn well taken — more for a bigger, warmer room and skill.
    # But a room soon tires of an encore: perform again too quickly and the
    # STANDING earns little (the spirits-lift still lands — folk still enjoy it).
    from .core import hour_of
    gain = (ht.standing_base + ht.standing_per_head * min(len(crowd), ht.head_cap)) \
        * skills.mult(sim, hobby) * (1.0 + setting)
    since = sim.tick - sim.__dict__.get("_perform_cd", -10 ** 9)
    if since < ht.encore_cooldown_hours * _TPH():
        gain *= ht.encore_floor
    else:
        sim.__dict__["_perform_cd"] = sim.tick
    player.reputation = clampi(player.reputation + gain, -50, 50)
    player.needs["fun"] = clamp(player.needs["fun"] + 0.2)
    player.needs["social"] = clamp(player.needs["social"] + 0.2)

    sim.__dict__["_performed"] = True         # for the entertainer aspiration
    spark = _spark(sim, player, crowd)
    carve = ""
    if hobby == "whittling" and lvl >= ht.carve_level:
        from . import keepsakes
        keepsakes.bestow(sim, player, "carving", from_rid=-1, handmade=True)
        carve = " You pocket the little carving it made."

    if setting:
        sim.chron("event", f"{first(player)} {past} {where} — the room "
                           f"warmed to it.")
    place = f" {where}" if where else ""
    return (f"you {doing}{place}, and the room turns to listen — "
            f"{warmed} soul{'s' if warmed != 1 else ''} the gladder for it, and "
            f"they think the kindlier of you.{spark}{carve}",
            ht.perform_hours * _TPH())


def _spark(sim, player, crowd):
    """A performance under the eyes of the room may kindle a courtship."""
    rt = sim.tuning.romance
    admirers = [o for o in crowd if not sim._partnered(o)
                and o.rel(player.rid).affinity >= rt.court_min_affinity]
    if not admirers:
        return ""
    who = max(admirers, key=lambda o: o.rel(player.rid).affinity)
    who.rel(player.rid).affinity = clampi(
        who.rel(player.rid).affinity + rt.court_attraction_gain)
    return f" {first(who)} watches you with a new warmth."


# ---- readout -------------------------------------------------------------
def hobbies_lines(sim):
    from . import skills
    st = sim.tuning.skills
    lines = ["HOBBIES  (practise, then 'perform' to a room)"]
    for k, (name, doing, past, act) in HOBBIES.items():
        lv = skills.level(sim, k)
        xp = sim.player_skills.get(k, 0.0)
        into = int(xp % st.xp_per_level)
        bar = "▰" * lv + "▱" * (st.max_level - lv)
        tail = f"  {into}/{st.xp_per_level} to next" if lv < st.max_level \
            else "  (a known hand)"
        lines.append(f"  {name:<13} {bar} lvl {lv}{tail}  — shines at {act}")
    return lines


def known_performer(sim):
    """A face the valley knows for a turn — level >= 4 in any hobby."""
    from . import skills
    return any(skills.level(sim, k) >= 4 for k in HOBBIES)


def _TPH():
    from .core import TICKS_PER_HOUR
    return TICKS_PER_HOUR
