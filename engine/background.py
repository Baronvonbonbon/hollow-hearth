"""
background.py — character creation & background (phase 1.16)
===========================================================
Who you are, and why you came. At the start you shape your newcomer: a
TEMPERAMENT (the traits that colour how the valley reads you and how you read it)
and a PAST — a reason for coming that is more than flavour. Each background is a
HOOK the spine can pull on: your buried reason seeds a real thread into the town —
a secret someone could hold over you, a soul you came to find, an old flame, a
debt with a long shadow — so the mystery casting and the drives have something of
YOURS to work with, and every new life plays differently.

PLAYER-ONLY: a background is applied only to the player, at creation, and only in
the REPL — headless has no player and never calls create(), so the frozen NPC
event stream is byte-identical. Deterministic choices draw from the isolated
stream("background") so they never shift the core town. State on the sim,
snapshotted:
  sim.player_background = None | {"key","name","reason","seeds_rid",...}
"""
from .core import first, clampi


# key -> the background. `traits` replaces the newcomer's default temperament;
# `reason` is the past you carry; `hook` names the thread it seeds into the town.
BACKGROUNDS = {
    "fresh_start": {
        "name": "A Fresh Start",
        "traits": ["warm", "diligent"],
        "reason": "You buried a life elsewhere — a loss you don't speak of — and "
                  "came to the valley to begin again, quietly.",
        "hook": "grief",
        "opening": "I came here to start over. I do not mean to look back. (But "
                   "the quiet, sometimes, is very loud.)",
    },
    "runaway": {
        "name": "One Step Ahead",
        "traits": ["secretive", "cunning"],
        "reason": "You left somewhere in a hurry, a scandal at your heels, and "
                  "the valley seemed far enough. You'd rather it stayed buried.",
        "hook": "secret",
        "opening": "No one here knows what I left behind. I mean to keep it that "
                   "way — though a valley is a small place to hide a thing.",
    },
    "seeker": {
        "name": "Looking for Someone",
        "traits": ["curious", "warm"],
        "reason": "You came seeking someone — a kin, half-remembered, that the "
                  "trail said had settled in this valley.",
        "hook": "seek",
        "opening": "I did not come for the fields or the fair. I came to find "
                   "someone — and I think they are here.",
    },
    "old_flame": {
        "name": "An Old Flame",
        "traits": ["warm", "proud"],
        "reason": "You came because a face you never got over is said to live "
                  "here now — and you could not let it lie.",
        "hook": "flame",
        "opening": "I told myself it was the work that brought me. It was not the "
                   "work.",
    },
    "debtor": {
        "name": "A Long Shadow",
        "traits": ["timid", "diligent"],
        "reason": "You are running from a debt — or the men who hold it — and the "
                  "valley is where the road ran out. You watch the crossroads.",
        "hook": "shadow",
        "opening": "I keep one eye on the road out. Old debts have long legs, and "
                   "I do not think mine are done walking.",
    },
    "watcher": {
        "name": "Sent Ahead",
        "traits": ["curious", "honest"],
        "reason": "You were sent ahead — a word in the ear of the law, a quiet "
                  "eye kept on a valley that has known trouble before.",
        "hook": "watch",
        "opening": "They asked me to keep my eyes open. I did not think there "
                   "would be so much to see.",
    },
}


def is_key(key):
    return key in BACKGROUNDS


def match(q):
    q = (q or "").strip().lower()
    if not q:
        return None
    for k, b in BACKGROUNDS.items():
        if q in k or q in b["name"].lower():
            return k
    return None


def of(sim):
    return getattr(sim, "player_background", None)


def create(sim, player, key):
    """Shape the newcomer: set their temperament, remember their past, and seed
    the thread it pulls into the town. Returns (message)."""
    b = BACKGROUNDS.get(key)
    if b is None:
        return "no such past to carry."
    player.traits = list(b["traits"])
    rec = {"key": key, "name": b["name"], "reason": b["reason"],
           "seeds_rid": -1, "sought": ""}
    sim.player_background = rec
    from . import memoir
    memoir.capture(sim, f"{b['opening']}", tag="opening", opening=True)
    _apply_hook(sim, player, b["hook"], rec)
    return (f"You are {b['name']}: {b['reason']}\n"
            f"  (your temperament: {', '.join(b['traits'])})")


def _adults(sim, player):
    return [o for o in sim.residents if o.alive and not o.is_player
            and not sim._is_child(o) and o.rid != player.rid]


def _apply_hook(sim, player, hook, rec):
    """Seed the background's thread into the town — a grief, a secret, a soul you
    came to find. Deterministic (isolated stream); player-only."""
    from . import moods
    rng = sim.stream("background")
    bt = sim.tuning.background

    if hook == "grief":
        moods.remember(sim, player, "gloom", bt.grief_intensity,
                       "the life I left behind")
        return

    if hook == "secret":
        # a past you'd rather stayed buried — a real held fact ABOUT you, that
        # one sharp soul already half-knows. The spine can pull on it: a schemer
        # who holds a secret about you may come to hold it OVER you (plots).
        from . import rumor
        note = ("there is a story about the newcomer's past — the reason they "
                "left home in such a hurry — that would not do to be told.")
        knowers = [o for o in _adults(sim, player)
                   if o.has("gossipy") or o.has("cunning") or o.has("greedy")]
        knower = rng.choice(knowers) if knowers else \
            (rng.choice(_adults(sim, player)) if _adults(sim, player) else None)
        holders = [player] + ([knower] if knower else [])
        f = rumor.inject(sim, "", "", "", "", "", holders, juiciness=0.9,
                         subject_rid=player.rid, kind="secret", note=note)
        sim.secret_lineages[f.lineage] = player.rid
        if knower is not None:
            rec["seeds_rid"] = knower.rid
            from . import memoir
            memoir.capture(sim, f"I have the feeling {first(knower)} looks at me "
                                f"a moment too long. Do they know?", tag="secret")
        return

    if hook == "seek":
        # a kin you came to find. Give them your surname (so the tie reads true)
        # and a latent warmth, one-directional — the spine reads YOUR bonds, so a
        # sought soul is a soul the case may cast as someone dear.
        pool = [o for o in _adults(sim, player) if o.age >= player.age - 5]
        o = rng.choice(pool) if pool else \
            (rng.choice(_adults(sim, player)) if _adults(sim, player) else None)
        if o is None:
            return
        r = player.rel(o.rid)
        r.affinity = clampi(r.affinity + bt.seek_affinity)
        r.trust = clampi(r.trust + bt.seek_trust)
        rec["seeds_rid"] = o.rid
        rec["sought"] = first(o)
        from . import memoir
        memoir.capture(sim, f"I think {first(o)} is the one I came to find. I "
                            f"have not said so. Not yet.", tag="seek")
        return

    if hook == "flame":
        # a face you never got over. Seed attraction (yours), toward an
        # unattached soul — a courtship primed, an affair waiting if they've wed.
        single = [o for o in _adults(sim, player)
                  if not sim._partnered(o) and 20 <= o.age <= 55]
        pool = single or [o for o in _adults(sim, player) if 20 <= o.age <= 55]
        o = rng.choice(pool) if pool else None
        if o is None:
            return
        r = player.rel(o.rid)
        r.attraction = clampi(r.attraction + bt.flame_attraction, 0, 100)
        r.affinity = clampi(r.affinity + bt.flame_affinity)
        rec["seeds_rid"] = o.rid
        rec["sought"] = first(o)
        from . import memoir
        memoir.capture(sim, f"{first(o)} is here, after all this time. My heart "
                            f"is not as done with it as I told myself.", tag="flame")
        return

    if hook == "shadow":
        moods.remember(sim, player, "fear", bt.shadow_intensity,
                       "the debt at my back")
        return

    if hook == "watch":
        # a quiet word with the law was had before you came — the constable was
        # told to expect you, and starts a little disposed to trust you.
        con = next((o for o in _adults(sim, player) if o.role == "constable"), None)
        if con is not None:
            r = con.rel(player.rid)
            r.trust = clampi(r.trust + bt.watch_trust)
            r.respect = clampi(r.respect + bt.watch_trust)
            rec["seeds_rid"] = con.rid
            rec["sought"] = first(con)
        return


# ---- readout -------------------------------------------------------------
def background_line(sim):
    """A one-line 'who you are' for status/bio. '' if none was chosen."""
    rec = of(sim)
    if not rec:
        return ""
    who = rec["name"]
    tail = ""
    if rec.get("sought"):
        k = rec["key"]
        verb = {"seeker": "seeking", "old_flame": "here for",
                "watcher": "reporting to"}.get(k, "bound to")
        tail = f"; {verb} {rec['sought']}"
    return f"  you are {who}{tail}"


def creation_lines():
    """The menu shown at character creation."""
    lines = ["WHO ARE YOU?  (a past to carry — it shapes the life to come)"]
    for k, b in BACKGROUNDS.items():
        lines.append(f"  {k:<12} {b['name']} — {b['reason']}")
    lines.append("  drifter      no past worth the telling — a blank slate")
    return lines
