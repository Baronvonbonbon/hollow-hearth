"""
aspire.py — aspirations, the soft-goal spine (phase 1.6)
========================================================
The connective tissue that turns Hollow Hearth's loose systems into legible
ARCS. An aspiration is a small track of milestones with a warm payoff and a
title — never a fail. The town keeps living whether or not you chase them; they
just give a life its shape (and the eventual UI its spine).

Milestones are plain predicates over sim/player state, checked after each player
action — so the framework reflects and rewards what you already do (put down
roots, master a trade, win the valley's heart, see a case through) rather than
sending you on fetch-quests. Each track's milestones are independent checkboxes
(any order); the track completes when all are ticked, earning a title.

PLAYER-ONLY: `check()` is invoked from the REPL, never from the headless engine,
so the NPC stream stays byte-identical. (NPC aspirations that drive behaviour
are a later milestone.) State lives on the sim and is snapshotted:
  sim.aspire_progress = {key: [milestone_keys_ticked]}
  sim.aspire_done     = [keys]
  sim.aspire_focus    = key | None    (the one you've 'set your heart on')
  player.titles       = [earned titles]
"""
from .core import first, clamp, clampi


# ---- milestone predicates (sim, player) -> bool --------------------------
def _friends(sim, p):
    ft = sim.tuning.life.friend_trust
    return sum(1 for o in sim.residents if o.alive and not o.is_player
               and o.rel(p.rid).trust >= ft)


def _has_clue(sim, p):
    return any(f.kind == "clue" for f in p.knows.values())


def _clues(sim, p):
    return sum(1 for f in p.knows.values() if f.kind == "clue")


def _courting_or_wed(sim, p):
    return any(o.alive and o.rel(p.rid).bond in ("courting", "partner")
               for o in sim.residents if not o.is_player)


def _larder_has(sim, kinds):
    from . import farm
    ld = farm.larder(sim)
    return any(ld.get(k, 0) > 0 for k in kinds)


def _raw_crop(sim, p):
    from . import farm
    return _larder_has(sim, farm.CROPS) \
        or any(farm.have(sim, c) for c in ("turnips", "barley", "pumpkins",
                                           "herbs", "flax", "flowers"))


def _cooked_dish(sim, p):
    from . import farm
    return any(farm.have(sim, c) for c in farm.COOK)


def _col_has(sim, cat):
    return len(sim.player_collection.get(cat, ())) >= 1


def _season_foraged(sim, p):
    from . import collect
    return collect.season_complete(sim)


def _skills_at(sim, lvl, n):
    from . import skills
    return sum(1 for s in skills.SKILLS if skills.level(sim, s) >= lvl) >= n


def _civic_started(sim, p):
    return bool(sim.civic_done) or any(v > 0 for v in sim.civic_progress.values())


def _civic_done(sim, n):
    return len(sim.civic_done) >= n


def _home_tier_at(sim, name):
    from . import decor
    order = ["bare", "snug", "handsome", "a showpiece"]
    return order.index(decor.tier(sim)) >= order.index(name)


def _coherent_room(sim):
    from . import decor
    return decor.coherent_rooms(sim) >= 1


def _has_hosted(sim):
    return sim.__dict__.get("_host_cd", None) is not None


def _has_child(sim, p):
    from . import legacy
    return bool(legacy.player_children(sim, p))


def _taught_child(sim, p):
    return any(u.get("lessons") or u.get("play")
               for u in (getattr(sim, "upbringing", {}) or {}).values())


def _child_grown(sim, p):
    from . import legacy
    return bool(legacy.heirs(sim, p))


def _hobby_at(sim, lvl):
    from . import skills, hobbies
    return any(skills.level(sim, k) >= lvl for k in hobbies.HOBBIES)


def _has_companion(sim):
    from . import companions
    return companions.has_pet(sim)


def _companion_devoted(sim):
    from . import companions
    p = companions.pet(sim)
    return p is not None and p.get("alive", True) and p.get("affection", 0) >= 0.8


def _got_letter(sim):
    return bool(getattr(sim, "mailbox", None))


def _legends_known(sim, n):
    from . import folklore
    return len(folklore.known(sim)) >= n


def _ghost_laid(sim):
    return bool(getattr(sim, "legends_laid", None))


def _travelled(sim, n):
    from . import travel
    return len(travel.visited(sim)) >= n


def _traded_abroad(sim):
    return bool(getattr(sim, "traded_abroad", False))


def _confidants(sim, player, n):
    from . import social
    return len(social.confidants(sim, player)) >= n


def _made_match(sim, n):
    from . import social
    return len(social.matches(sim)) >= n


def _did_wrong(sim):
    return bool(getattr(sim, "did_wrong", False))


def _heat_clean(sim):
    from . import notoriety
    return _did_wrong(sim) and notoriety.level(sim) <= sim.tuning.notoriety.clean_band


def _has_background(sim):
    from . import background
    return background.of(sim) is not None


def _memoir_entries(sim, n):
    return len(getattr(sim, "memoir", []) or []) >= n


# ---- the tracks ----------------------------------------------------------
# Each: key, title, blurb, [(milestone_key, description, predicate), ...]
ASPIRATIONS = [
    {"key": "roots", "title": "A Roof of My Own",
     "blurb": "Stop being a lodger; put down roots in the valley.",
     "milestones": [
         ("rent", "take a cottage of your own",
          lambda s, p: s.player_dwelling in ("rented", "owned", "spouse")),
         ("snug", "make it snug — a fire, a garden",
          lambda s, p: s.player_comfort >= 1 or s.player_garden is not None),
         ("own", "own it outright, no rent again",
          lambda s, p: s.player_dwelling == "owned"),
     ]},
    {"key": "trade", "title": "Master of the Trade",
     "blurb": "Learn a craft until the work has no more to teach you.",
     "milestones": [
         ("take", "take up a trade",
          lambda s, p: bool(p.job) and not p.job_fired),
         ("trusted", "be trusted at it",
          lambda s, p: p.job_rank >= 2),
         ("master", "master it",
          lambda s, p: p.job_rank >= 3),
     ]},
    {"key": "beloved", "title": "Beloved of the Valley",
     "blurb": "Become the soul the whole town is fond of.",
     "milestones": [
         ("friend", "make a true friend",
          lambda s, p: _friends(s, p) >= 1),
         ("liked", "be counted a friend by three",
          lambda s, p: _friends(s, p) >= 3),
         ("heart", "become the heart of the town",
          lambda s, p: p.standing() >= 55 and _friends(s, p) >= 4),
     ]},
    {"key": "heart", "title": "A Heart to Come Home To",
     "blurb": "Find someone to share the hearth with.",
     "milestones": [
         ("court", "win someone's affection",
          lambda s, p: _courting_or_wed(s, p)),
         ("wed", "be betrothed",
          lambda s, p: s._partnered(p)),
     ]},
    {"key": "land", "title": "A Living off the Land",
     "blurb": "Coax a living out of your own dirt.",
     "milestones": [
         ("soil", "turn your first soil",
          lambda s, p: s.player_garden is not None or bool(s.player_plots)),
         ("harvest", "bring in a harvest",
          lambda s, p: _raw_crop(s, p)),
         ("table", "set a table from your own larder",
          lambda s, p: _cooked_dish(s, p)),
         ("beast", "keep a beast in the coop",
          lambda s, p: bool(s.player_animals)),
     ]},
    {"key": "handy", "title": "A Practised Hand",
     "blurb": "Grow skilled at the work of a life.",
     "milestones": [
         ("first", "reach level 2 in a skill",
          lambda s, p: _skills_at(s, 2, 1)),
         ("broad", "reach level 3 in three skills",
          lambda s, p: _skills_at(s, 3, 3)),
         ("master", "master a skill (level 5)",
          lambda s, p: _skills_at(s, 5, 1)),
     ]},
    {"key": "cabinet", "title": "The Full Cabinet",
     "blurb": "Know the valley completely — every wild thing, fish, and relic.",
     "milestones": [
         ("wild", "spot your first wild thing",
          lambda s, p: _col_has(s, "forage")),
         ("fish", "land a fish",
          lambda s, p: _col_has(s, "fish")),
         ("relic", "unearth a relic from the old ground",
          lambda s, p: _col_has(s, "relic")),
         ("season", "forage a whole season through",
          _season_foraged),
         ("give", "give a specimen to the town's cabinet",
          lambda s, p: bool(s.town_collection)),
     ]},
    {"key": "entertainer", "title": "The Village Entertainer",
     "blurb": "Take up a turn — the fiddle, a song, a tale — and move a room.",
     "milestones": [
         ("take", "grow skilled at a hobby (level 2)",
          lambda s, p: _hobby_at(s, 2)),
         ("perform", "perform to a room",
          lambda s, p: bool(s.__dict__.get("_performed"))),
         ("known", "become a known performer (level 4)",
          lambda s, p: _hobby_at(s, 4)),
     ]},
    {"key": "kinship", "title": "A Bond Beyond Words",
     "blurb": "Gather the quiet companionships — a faithful beast, warm letters.",
     "milestones": [
         ("adopt", "take in an animal companion",
          lambda s, p: _has_companion(s)),
         ("devoted", "win its whole heart",
          lambda s, p: _companion_devoted(s)),
         ("letter", "become someone folk write to",
          lambda s, p: _got_letter(s)),
     ]},
    {"key": "wider", "title": "Seen the Wider World",
     "blurb": "There's a world beyond the valley — a market town, a fair, the "
              "sea. Go and see it, and carry the valley's trade to it.",
     "milestones": [
         ("go", "journey beyond the valley",
          lambda s, p: _travelled(s, 1)),
         ("trade", "carry your wares to a wider market",
          lambda s, p: _traded_abroad(s)),
         ("world", "see all the neighbouring places",
          lambda s, p: _travelled(s, 3)),
     ]},
    {"key": "unsuspected", "title": "The One They Never Suspected",
     "blurb": "There is a darker way to be remembered — or rather, not. Do a "
              "wrong the valley would damn, cool the talk to nothing, and stand a "
              "pillar all the while.",
     "milestones": [
         ("deed", "do a wrong the valley would damn you for",
          lambda s, p: _did_wrong(s)),
         ("cool", "let the talk of it die back to nothing",
          lambda s, p: _heat_clean(s)),
         ("pillar", "and stand respected all the while — the last soul they'd suspect",
          lambda s, p: _heat_clean(s) and p.standing() >= s.tuning.notoriety.respect_min
          and not s.player_jailed),
     ]},
    {"key": "matchmaker", "title": "The Heart of the Town",
     "blurb": "Be the one the valley confides in — and the one who brings hearts "
              "together.",
     "milestones": [
         ("confide", "become someone's confidant",
          lambda s, p: _confidants(s, p, 1)),
         ("match", "spark a courtship between two souls",
          lambda s, p: _made_match(s, 1)),
         ("pillar", "hold three confidants at once",
          lambda s, p: _confidants(s, p, 3)),
     ]},
    {"key": "self", "title": "A Life Worth Remembering",
     "blurb": "Know who you are and why you came — and keep the moments that "
              "make a life more than the wrongs done in it.",
     "milestones": [
         ("who", "come to the valley with a past of your own",
          lambda s, p: _has_background(s)),
         ("keep", "keep the memory book (record a moment)",
          lambda s, p: _memoir_entries(s, 1)),
         ("full", "fill it with a life's moments",
          lambda s, p: _memoir_entries(s, 8)),
     ]},
    {"key": "memory", "title": "Keeper of the Valley's Memory",
     "blurb": "Learn the old tales — and lay to rest the griefs beneath them.",
     "milestones": [
         ("heard", "hear a legend of the valley",
          lambda s, p: _legends_known(s, 1)),
         ("versed", "come to know half its tales",
          lambda s, p: _legends_known(s, 3)),
         ("laid", "lay an old grief to rest",
          lambda s, p: _ghost_laid(s)),
     ]},
    {"key": "line", "title": "A Family Line",
     "blurb": "Raise up children, and a name the valley will remember.",
     "milestones": [
         ("child", "welcome a child into your household",
          _has_child),
         ("raise", "raise them — teach, and play",
          _taught_child),
         ("grown", "see a child come of age",
          _child_grown),
     ]},
    {"key": "showpiece", "title": "A Home to Be Proud Of",
     "blurb": "Make a place that is handsomely, unmistakably yours.",
     "milestones": [
         ("piece", "set your first proper piece",
          lambda s, p: bool(s.home_items)),
         ("room", "furnish a room all of a piece",
          lambda s, p: _coherent_room(s)),
         ("handsome", "make the whole home handsome",
          lambda s, p: _home_tier_at(s, "handsome")),
         ("host", "have friends round to see it",
          lambda s, p: _has_hosted(s)),
     ]},
    {"key": "civic", "title": "Pillar of the Community",
     "blurb": "Leave the valley better than you found it — build, mend, endow.",
     "milestones": [
         ("start", "take up a town work",
          _civic_started),
         ("one", "see a civic project through",
          lambda s, p: _civic_done(s, 1)),
         ("three", "finish three — reshape the town",
          lambda s, p: _civic_done(s, 3)),
     ]},
    {"key": "case", "title": "The Case That Haunts Me",
     "blurb": "There is something wrong in the valley. See it through.",
     "milestones": [
         ("touched", "a case touches you",
          lambda s, p: s.mystery is not None
          and (_has_clue(s, p) or getattr(s.mystery, "event_fired", False))),
         ("gather", "gather what you can (three clues)",
          lambda s, p: _clues(s, p) >= 3),
         ("through", "see it through — name them, or stop it",
          lambda s, p: s.mystery is not None
          and (s.mystery.resolved
               or getattr(s.mystery, "prevention_claimed", False))),
     ]},
]

_BY_KEY = {a["key"]: a for a in ASPIRATIONS}


def by_key(key):
    return _BY_KEY.get(key)


# ---- NPC ambitions (1.6b) ------------------------------------------------
# Every soul carries a private dream. Derived from character (deterministic,
# O(1)-ish) — never stored — used for bio/chat flavour AND to gently amplify the
# fitting social urge in pick_verb. label + the verbs it leans on.
AMBITION = {
    "trade":   ("to make a name at their craft", ("serve",)),
    "heart":   ("a family of their own", ("flirt",)),
    "beloved": ("to be loved by the whole valley", ("chat", "help")),
    "roots":   ("a quiet corner to call their own", ("help",)),
}


def ambition(r):
    """The life-dream this resident carries, as an AMBITION key. Pure function
    of character + situation, so it never perturbs an RNG stream."""
    partnered = any(rel.bond == "partner" for rel in r.rels.values())
    if not partnered and r.age < 34:
        return "heart"                          # the young & unattached
    if r.has("ambitious") or r.has("proud") or r.has("greedy"):
        return "trade" if r.workplace else "beloved"
    if r.has("solitary") or r.age >= 68:
        return "roots"                          # the private, the old
    if r.workplace and not (r.has("sociable") or r.has("gossipy")):
        return "trade"                          # quiet pride in one's craft
    return "beloved"                            # the warm & the sociable


def ambition_blurb(r):
    return AMBITION.get(ambition(r), ("", ()))[0]


# ---- the engine ----------------------------------------------------------
def check(sim, player):
    """Tick every track against current state; fire a notice + payoff for each
    newly-ticked milestone and a title for each newly-completed track. Called
    from the REPL after each player action (player-only → headless untouched)."""
    if player is None or not player.alive:
        return
    at = sim.tuning.aspire
    prog = sim.aspire_progress
    for a in ASPIRATIONS:
        done_ms = prog.setdefault(a["key"], [])
        newly = []
        for mk, desc, pred in a["milestones"]:
            if mk in done_ms:
                continue
            try:
                ok = pred(sim, player)
            except Exception:
                ok = False
            if ok:
                done_ms.append(mk)
                newly.append((mk, desc))
        for mk, desc in newly:
            player.reputation = clampi(
                player.reputation + at.milestone_reputation, -50, 50)
            _cheer(sim, player, at.milestone_cheer,
                   f"a step toward '{a['title']}': {desc}")
            _notice(sim, f"✦ '{a['title']}' — you {desc}.")
        # a whole track fulfilled → a title, and a warm reward
        if len(done_ms) >= len(a["milestones"]) and a["key"] not in sim.aspire_done:
            sim.aspire_done.append(a["key"])
            if a["title"] not in sim.player_titles:
                sim.player_titles.append(a["title"])
            from . import legacy          # a title is the family's forever (1.11)
            legacy.note_title(sim, player, a["title"])
            player.reputation = clampi(
                player.reputation + at.complete_reputation, -50, 50)
            _cheer(sim, player, at.complete_cheer,
                   f"you have become {a['title']}")
            sim.chron("event",
                      f"{first(player)} is spoken of now as {a['title']}.")
            _notice(sim, f"★ ASPIRATION FULFILLED — you are {a['title']}. "
                         f"The valley will remember it.")
            if sim.aspire_focus == a["key"]:
                sim.aspire_focus = None
    _offer(sim, player)


def _offer(sim, player):
    """The town notices where you're drifting and nudges you to commit (1.6b) —
    an aspiration you've stumbled a step into, voiced (once) by a friendly face,
    ideally one who shares the dream. Makes aspirations discoverable and social."""
    for a in ASPIRATIONS:
        k = a["key"]
        if k in sim.aspire_done or k in sim.aspire_offered \
                or k == sim.aspire_focus:
            continue
        prog = sim.aspire_progress.get(k, [])
        if 1 <= len(prog) < len(a["milestones"]):
            sim.aspire_offered.append(k)
            voice = _friendly_face(sim, player, k)
            who = f"{first(voice)} reckons" if voice else "Folk are saying"
            _notice(sim, f"✦ {who} you've the makings of it — '{a['title']}'. "
                         f"Set your heart on it? (aspire {k})")
            return


def _friendly_face(sim, player, key):
    """A present, well-disposed soul to voice an offer — one who shares the
    dream first, else any friend on hand."""
    ft = sim.tuning.life.friend_trust
    here = [o for o in sim.residents if o.alive and not o.is_player
            and o.location == player.location and sim.tick >= o.travel_until
            and o.action != "sleep" and o.rel(player.rid).trust >= ft // 2]
    if not here:
        return None
    here.sort(key=lambda o: (ambition(o) == key, o.rel(player.rid).trust),
              reverse=True)
    return here[0]


def adopt(sim, player, key):
    """Set your heart on a track (focus). Not required for progress — the point
    is intent, and it sorts the journal."""
    a = by_key(key)
    if a is None:
        return None
    sim.aspire_focus = key
    return a


def _cheer(sim, player, intensity, text):
    from . import moods
    moods.remember(sim, player, "cheer", intensity, text)


def _notice(sim, text):
    if len(sim.player_notices) < 12:
        sim.player_notices.append(text)


# ---- readout for the journal --------------------------------------------
def journal_lines(sim, player):
    prog = sim.aspire_progress
    lines = []
    if sim.player_titles:
        lines.append("TITLES EARNED: " + ", ".join(sim.player_titles))
        lines.append("")
    lines.append("ASPIRATIONS  (✦ set your heart with 'aspire <name>')")
    order = sorted(ASPIRATIONS,
                   key=lambda a: (a["key"] in sim.aspire_done,
                                  a["key"] != sim.aspire_focus))
    for a in order:
        done_ms = prog.get(a["key"], [])
        n, tot = len(done_ms), len(a["milestones"])
        star = "★" if a["key"] in sim.aspire_done \
            else ("✦" if a["key"] == sim.aspire_focus else " ")
        lines.append(f" {star} {a['title']}  ({n}/{tot})  — {a['blurb']}")
        for mk, desc, _pred in a["milestones"]:
            mark = "✔" if mk in done_ms else "·"
            lines.append(f"      {mark} {desc}")
    return lines
