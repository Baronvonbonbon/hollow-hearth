#!/usr/bin/env python3
"""
Hollow Hearth — moods & memories (Phase 1c)
===========================================
The emotional life the rest of the sim feeds on. Two coupled ideas:

  MEMORY   an episodic imprint of something that happened to a resident — a
           betrayal, a death, a fright, a wedding, the night the smithy burned.
           Each carries an emotional valence and an intensity that DECAYS day by
           day, so wounds fade (slowly) and joys cool.

  MOOD     cheer / gloom / fear / anger, in [0..1]. A resident's mood is largely
           a *readout* of their live memories (summed by valence, decayed) plus
           the pressure of unmet needs and the weather. Memories are the
           substrate; mood is the surface.

Moods are not decoration: they bend behaviour. anger DISINHIBITS and fear
RESTRAINS the threat drives (drives.py); cheer draws people out while gloom
withdraws them, and fear keeps them off the lonely lanes (sim.choose_action).
So a betrayal today can, weeks later, still be the anger that tips someone onto
the threat ladder — the psychology and the menace are one system.

State per Resident: r.mood {cheer,gloom,fear,anger}; r.memories [dict,...] each
{tick, val, intensity, text, about:[rids]}. All plain/serializable.
"""
from .core import clamp, first, day_of

MOODS = ("cheer", "gloom", "fear", "anger")

# how a life-event (by kind) lands emotionally on the people it touches:
#   kind -> (valence, intensity, who)   who: "a" | "b" | "both" | "party"
# valence is the mood it feeds; "party" = both a and b, "b" = the recipient.
EVENT_VALENCE = {
    "betrayal":     ("anger", 0.7, "a"),      # a was betrayed by b
    "slight":       ("anger", 0.5, "b"),      # b was slighted
    "feud":         ("anger", 0.5, "both"),
    "sabotage":     ("anger", 0.8, "a"),      # a was ruined
    "theft":        ("fear", 0.6, "a"),
    "poisoning":    ("fear", 0.9, "a"),
    "disappearance": ("fear", 0.9, "a"),
    "blackmail":    ("fear", 0.7, "b"),
    "death":        ("gloom", 0.8, "witness"),
    "grief":        ("gloom", 0.9, "a"),
    "debt":         ("gloom", 0.3, "a"),      # owing weighs on you
    "repayment":    ("cheer", 0.4, "both"),
    "reconcile":    ("cheer", 0.6, "both"),
    "care":         ("cheer", 0.5, "b"),      # b was tended
    "romance":      ("cheer", 0.7, "both"),
    "marriage":     ("cheer", 0.9, "both"),
    "arrival":      ("cheer", 0.3, "a"),
}


def ensure(r):
    if not r.mood:
        r.mood = {m: 0.0 for m in MOODS}
        r.mood["cheer"] = 0.3


def remember(sim, r, valence, intensity, text, about=()):
    """Lay down an episodic memory on r. Same-tick duplicates are merged so a
    repeated blow deepens rather than spams."""
    ensure(r)
    intensity = clamp(intensity)
    if intensity <= 0:
        return
    r.memories.append({"tick": sim.tick, "val": valence,
                       "intensity": round(intensity, 3), "text": text,
                       "about": sorted(set(about))})
    cap = sim.tuning.mood.memory_cap
    if len(r.memories) > cap:
        # drop the faintest, not the oldest — salience beats recency
        r.memories.sort(key=lambda m: m["intensity"])
        del r.memories[0]


def soothe(sim, r, vals=("gloom", "fear"), factor=0.5):
    """Ease r's painful memories of the given valences — the balm of comfort or
    tending. Their mood recomputes the lower for the soothed substrate; the live
    mood is eased at once, too, for same-day feedback."""
    ensure(r)
    for m in r.memories:
        if m["val"] in vals:
            m["intensity"] = round(m["intensity"] * factor, 3)
    for v in vals:
        if v in r.mood:
            r.mood[v] = clamp(r.mood[v] * factor)


def on_record(sim, ev):
    """Called from sim.record(): turn a life-event into memories for the
    people it touched (and witnesses to a death)."""
    spec = EVENT_VALENCE.get(ev.kind)
    if not spec:
        return
    val, intensity, who = spec
    a, b = sim.byid(ev.a), sim.byid(ev.b) if ev.b >= 0 else None
    text = ev.text
    if who == "witness":
        # everyone who shares the place remembers the death they saw
        here = sim.byid(ev.a)
        for r in sim.residents:
            if r.alive and here and r.location == here.location:
                remember(sim, r, val, intensity, text, [ev.a])
        return
    targets = []
    if who in ("a", "both", "party"):
        targets.append((a, b))
    if who in ("b", "both", "party"):
        targets.append((b, a))
    for subj, other in targets:
        if subj and subj.alive:
            about = [other.rid] if other else []
            remember(sim, subj, val, intensity, text, about)


# --------------------------------------------------------------- daily update
def daily(sim):
    """Decay every memory, drop the faded, and recompute each mood as the sum
    of its surviving memories plus the pressure of needs and weather."""
    mt = sim.tuning.mood
    storm = sim.tick < getattr(sim, "_storm_until", -1)
    for r in sim.residents:
        if not r.alive:
            continue
        ensure(r)
        # 1) decay & prune memories
        kept = []
        for m in r.memories:
            m["intensity"] = round(m["intensity"] * mt.memory_decay, 3)
            if m["intensity"] >= mt.memory_forget:
                kept.append(m)
        r.memories = kept
        # 2) recompute mood from memories + needs + weather
        acc = {m: 0.0 for m in MOODS}
        for m in r.memories:
            if m["val"] in acc:
                acc[m["val"]] += m["intensity"]
        cheer = mt.baseline_cheer + acc["cheer"] - 0.4 * acc["gloom"]
        social = r.needs.get("social", 0.6)
        fun = r.needs.get("fun", 0.6)
        gloom = acc["gloom"] + (1 - fun) * mt.need_gloom \
            + (1 - social) * mt.lonely_gloom
        fear = acc["fear"] + r.suspicion * mt.fear_from_suspicion
        anger = acc["anger"]
        if storm:
            gloom += mt.storm_gloom
        r.mood = {"cheer": clamp(cheer - 0.5 * gloom),
                  "gloom": clamp(gloom), "fear": clamp(fear),
                  "anger": clamp(anger)}


# --------------------------------------------------------------- readers
def dominant(r):
    """The mood word that best describes r right now (or 'even')."""
    if not r.mood:
        return "even"
    m, v = max(r.mood.items(), key=lambda kv: kv[1])
    return m if v >= 0.35 else "even"


def recall_lines(sim, r, limit=4):
    """The memories that still weigh on r, most salient first — for the bio."""
    if not r.memories:
        return []
    top = sorted(r.memories, key=lambda m: -m["intensity"])[:limit]
    out = [f"  carries with them ({dominant(r)}):"]
    for m in top:
        out.append(f"    · {m['text']}  [{m['val']} {m['intensity']:.2f}]")
    return out
