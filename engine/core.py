#!/usr/bin/env python3
"""
Hollow Hearth — core model
==========================
Pure data + primitives shared by every other module. No behaviour that reaches
across systems lives here — just the schema (Resident, Rel, LifeEvent, Place,
Fact, Sighting, Goal/Step), the clock helpers, and small utilities. Everything
else imports from here, so this file must not import from world/sim/rumor/
goals/suspicion/mystery (keeps the graph acyclic).
"""

import re
from dataclasses import dataclass, field

# ----------------------------------------------------------------------------
# Time
# ----------------------------------------------------------------------------
TICKS_PER_HOUR = 6                     # one tick = 10 minutes
TICKS_PER_DAY = 24 * TICKS_PER_HOUR
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def day_of(t):     return t // TICKS_PER_DAY + 1
def weekday_of(t): return WEEKDAYS[(t // TICKS_PER_DAY) % 7]
def hour_of(t):    return (t % TICKS_PER_DAY) // TICKS_PER_HOUR
def minute_of(t):  return (t % TICKS_PER_HOUR) * (60 // TICKS_PER_HOUR)
def is_night(t):   h = hour_of(t); return h >= 22 or h < 6
def stamp(t):
    return f"Day {day_of(t)} {weekday_of(t)} {hour_of(t):02d}:{minute_of(t):02d}"
SEASONS = ["spring", "summer", "autumn", "winter"]
def season_of(t, season_days=14):
    return SEASONS[((day_of(t) - 1) // season_days) % 4]
FESTIVALS = {"spring": "the Sowing Fair", "summer": "the Midsummer revels",
             "autumn": "the Harvest Feast", "winter": "the Midwinter fire"}
PHASES = ["morning", "midday", "evening", "night"]
def phase_of(t):
    h = hour_of(t)
    if 6 <= h < 11:  return "morning"
    if 11 <= h < 17: return "midday"
    if 17 <= h < 22: return "evening"
    return "night"


# ----------------------------------------------------------------------------
# Small utilities
# ----------------------------------------------------------------------------
def clamp(x, lo=0.0, hi=1.0): return max(lo, min(hi, x))
def clampi(x, lo=-100, hi=100): return max(lo, min(hi, x))
def first(r):  return r.short or r.name.split()[0]


# a short name like "Jasper W." ending a sentence leaves "Jasper W.." — keep one
# stop (but never touch a real ellipsis). Applied where text reaches the player.
_DOUBLE_STOP = re.compile(r"(?<=\b[A-Z])\.\.(?!\.)")


def tidy(text):
    return _DOUBLE_STOP.sub(".", text) if text else text


# ----------------------------------------------------------------------------
# Traits — each carries a "warmth" (baseline pleasantness) and tag flags used by
# the interaction matrix. Kept here because it is schema the whole sim reads.
# ----------------------------------------------------------------------------
TRAITS = {
    "warm": 2, "cheerful": 1, "generous": 1, "sociable": 1, "honest": 1,
    "devout": 0, "curious": 0, "diligent": 0, "timid": 0, "gossipy": 0,
    "proud": -1, "greedy": -1, "cunning": -1, "secretive": -1, "gloomy": -1,
    "lazy": -1, "solitary": -1, "hot_tempered": -1,
}


# ----------------------------------------------------------------------------
# Rumor / knowledge — the unit that travels the social graph and mutates.
# The verb ladder is ordered by drama; distortion moves along it.
# ----------------------------------------------------------------------------
RUMOR_VERBS = ["was seen talking with", "was seen walking with",
               "was seen arguing with", "had a bitter quarrel with",
               "was heard threatening", "came to blows with"]
RUMOR_PLACES = ["the mill", "the millpond", "the churchyard", "the old bridge",
                "the tavern's back room", "the crossroads"]
RUMOR_WHENS = ["Sunday night", "Monday night", "late one evening", "after dark",
               "at first light", "on market day"]


@dataclass
class Fact:
    lineage: int              # all variants of one truth share this
    subject: str              # display name of who it's about
    verb: str
    obj: str
    place: str
    when: str
    fidelity: float = 1.0     # 1.0 = intact; degrades per hop
    juiciness: float = 0.5
    is_truth: bool = True     # ground truth (hidden from any future player)
    subject_rid: int = -1     # who it's ABOUT (for "is this about me?" checks)
    object_rid: int = -1
    deliberate: bool = False  # someone chose to distort this
    liar_rid: int = -1        # ...and this is who (hidden ground truth)
    kind: str = "sighting"    # sighting | alibi | clue — what shape of knowledge
    day: int = -1             # comparable time (for contradiction checks)
    phase: str = ""           # morning | day | evening | night
    heard_from: int = -1      # provenance: who told this holder (-1 = witnessed)
    note: str = ""            # freeform display override (clue facts)

    def text(self):
        if self.note:
            return self.note
        return f"{self.subject} {self.verb} {self.obj} near {self.place}, {self.when}"

    def copy(self):
        return Fact(self.lineage, self.subject, self.verb, self.obj, self.place,
                    self.when, self.fidelity, self.juiciness, self.is_truth,
                    self.subject_rid, self.object_rid, self.deliberate,
                    self.liar_rid, self.kind, self.day, self.phase,
                    self.heard_from, self.note)


def drama(f):
    """Position on the verb ladder — how sensational this version is.
    A crime fact (someone caught or traced red-handed) is top-rung news:
    it presses on standing, travels urgently, and alarms watchers."""
    if f.kind == "crime":
        return len(RUMOR_VERBS) - 1
    return RUMOR_VERBS.index(f.verb) if f.verb in RUMOR_VERBS else 2


def contradicts(a, b):
    """Two located accounts of the same person at the same time, in different
    places, cannot both be true. (Garbled rumors can create FALSE
    contradictions — reconciling them is the game.)"""
    if a.subject_rid < 0 or a.subject_rid != b.subject_rid:
        return False
    if a.lineage == b.lineage:
        return False
    if a.kind not in ("sighting", "alibi") or b.kind not in ("sighting", "alibi"):
        return False
    if a.day < 0 or a.day != b.day or a.phase != b.phase:
        return False
    return bool(a.place and b.place and a.place != b.place)


# ----------------------------------------------------------------------------
# Sighting — one agent noticed another somewhere. The substrate for alibis,
# testimony, pattern observations, and (crucially) tail detection.
# ----------------------------------------------------------------------------
@dataclass
class Sighting:
    tick: int
    who: int                  # rid of the person seen
    where: str
    doing: str                # their visible action at the time


# ----------------------------------------------------------------------------
# Relationships — multi-dimensional, with a typed bond
# ----------------------------------------------------------------------------
BONDS = ("stranger", "acquaintance", "friend", "close_friend",
         "rival", "enemy", "colleague", "mentor", "apprentice",
         "family", "courting", "partner")


@dataclass
class Rel:
    affinity: float = 0.0     # like  <-> dislike     (-100..100)
    trust: float = 0.0        # rely on / confide in  (-100..100)
    respect: float = 0.0      # esteem / deference    (-100..100)
    attraction: float = 0.0   # romantic pull         (0..100)
    bond: str = "stranger"
    locked: bool = False      # family/colleague bonds are assigned, not emergent
    log: list = field(default_factory=list)   # short shared-history notes

    def warmth(self):         # overall closeness, for quick comparisons
        return (self.affinity + self.trust + self.respect) / 3.0


# ----------------------------------------------------------------------------
# Life events — the living history ledger (written DURING the sim, not just gen)
# ----------------------------------------------------------------------------
@dataclass
class LifeEvent:
    tick: int
    kind: str                 # debt|favor|grudge|romance|breakup|betrayal|death|birth|feud|reconcile|slight|arrival|marriage|care|repayment|disappearance
    a: int                    # primary resident id
    b: int = -1               # other party (or -1)
    text: str = ""
    data: dict = field(default_factory=dict)   # e.g. {"amount": 12} for a debt
    active: bool = True       # a debt/grudge can later be resolved


# ----------------------------------------------------------------------------
# Goals — long-horizon intent, benign or dark, decomposed into steps
# ----------------------------------------------------------------------------
@dataclass
class Step:
    kind: str                 # acquire|confront|scout|strike|repay|court|humiliate|tryst
    place: str = ""           # fixed place, or "" = wherever the target is
    target: int = -1          # rid, or -1
    covert: bool = False      # wants no witnesses
    need_dark: bool = False
    wealth_min: float = 0.0
    done: bool = False
    attempts: int = 0
    successes: int = 0        # for repeatable steps (courting, trysts)


@dataclass
class Goal:
    kind: str                 # repay_debt|win_back|humiliate|tryst|harm
    owner: int
    target: int = -1
    covert: bool = False
    urgency: float = 0.5
    deadline: int = -1        # tick; -1 = none
    steps: list = field(default_factory=list)
    state: str = "active"     # active|done|failed
    log: list = field(default_factory=list)   # (tick, text) — the plan's own diary
    data: dict = field(default_factory=dict)  # e.g. {"means": "...", "site": "..."}

    def next_step(self):
        for s in self.steps:
            if not s.done:
                return s
        return None


# ----------------------------------------------------------------------------
# Places — first-class, with ownership, privacy, atmosphere, memory, geography
# ----------------------------------------------------------------------------
@dataclass
class Place:
    name: str
    kind: str                 # home|work|social|civic|outdoor
    x: float = 0.0
    y: float = 0.0
    owner: int = -1           # resident id, or -1 for common ground
    privacy: str = "public"   # public | semi | private
    capacity: int = 99
    tags: list = field(default_factory=list)     # e.g. ["drink","loud"], ["quiet","sacred"]
    memories: list = field(default_factory=list) # (tick, text) — what happened here

    def can_admit(self, resident, town):
        """Private places only admit the owner, family, and trusted intimates."""
        if self.privacy == "public" or self.owner < 0:
            return True
        if resident.rid == self.owner:
            return True
        rel = resident.rels.get(self.owner)
        if self.privacy == "semi":
            if self.kind == "work":     # a shop serves anyone not an open enemy
                return rel is None or rel.affinity > -40
            return rel is not None and (rel.affinity > 0 or rel.bond in
                                        ("friend", "close_friend", "family", "partner", "colleague"))
        # private
        return rel is not None and rel.bond in ("family", "partner", "close_friend")


# ----------------------------------------------------------------------------
# Resident — data + only trivial self-contained helpers
# ----------------------------------------------------------------------------
@dataclass(eq=False)   # identity-based: hashable, compared by object
class Resident:
    rid: int
    name: str
    sex: str
    age: int
    traits: list
    role: str
    workplace: str
    work_start: int
    work_end: int
    home: str
    home_owned: bool = True
    wealth: float = 0.0
    base_status: float = 40.0
    reputation: float = 0.0           # shifts with deeds
    rumor_rep: float = 0.0            # shifts with what the town believes about you
    faction: str = ""                 # "old_family" | "newcomer" | ...
    institutions: list = field(default_factory=list)
    rels: dict = field(default_factory=dict)      # rid -> Rel
    knows: dict = field(default_factory=dict)     # lineage -> Fact
    events: list = field(default_factory=list)    # indices into the global ledger
    needs: dict = field(default_factory=dict)
    location: str = ""
    action: str = "idle"
    busy_until: int = 0
    travel_until: int = 0
    travel_from: str = ""             # where this walk began (spatial position)
    travel_started: int = 0
    alive: bool = True
    ill: bool = False
    short: str = ""
    # --- phase 0.5: perception, intent, suspicion ---
    sightings: list = field(default_factory=list) # Sighting ring buffer
    goals: list = field(default_factory=list)     # Goal
    pursuing: tuple = None                        # (Goal, Step) while acting on one
    watching: int = -1                            # rid being shadowed, or -1
    suspicion: float = 0.0                        # 0..1 — "I am being watched"
    wary_of: set = field(default_factory=set)     # rids suspected of following me
    warned: bool = False                          # tipped off about a threat
    warned_by: int = -1                           # rid whose warning it was
    vigil: tuple = None                           # (suspect rid, until tick) — committed watching
    has_shame: bool = False                       # confided a guilty secret
    means_held: list = field(default_factory=list)
    reacted: set = field(default_factory=set)     # rumor lineages already reacted to
    is_player: bool = False                       # driven by commands, not the AI
    # --- phase 0.9: a life in the town (player only) ---
    job: str = ""                                 # chosen trade ("" = none)
    job_fired: bool = False
    missed_shifts: int = 0                        # consecutive missed workdays
    homeless: bool = False                        # lost the tavern room
    # --- phase 0.95 W7-W10 ---
    job_rank: int = 1                             # tenure: 1..3
    job_shifts: int = 0                           # shifts worked at this trade
    fired_from: list = field(default_factory=list)  # trades that won't rehire
    # --- phase 1c: moods & memories ---
    mood: dict = field(default_factory=dict)      # cheer/gloom/fear/anger 0..1
    memories: list = field(default_factory=list)  # episodic imprints (see moods.py)
    # --- phase 1e: keepsakes (attachment made holdable, and stealable) ---
    keepsakes: list = field(default_factory=list) # treasured objects (see keepsakes.py)

    # --- trivial helpers (no cross-system behaviour) ---
    def has(self, trait):  return trait in self.traits
    def warmth(self):      return sum(TRAITS[t] for t in self.traits)
    def standing(self):
        return clampi(self.base_status + self.reputation + self.rumor_rep, 0, 100)

    def works_now(self, tick):
        if self.work_start == self.work_end:
            return False
        h = hour_of(tick)
        return self.work_start <= h < self.work_end

    def rel(self, other_rid):
        """Get-or-create the relationship record toward another resident."""
        r = self.rels.get(other_rid)
        if r is None:
            r = self.rels[other_rid] = Rel()
        return r

    def observe(self, tick, who, where, doing, cap=80, dedupe_ticks=6):
        """Record a sighting (deduped: same person+place within the window)."""
        for s in reversed(self.sightings):
            if s.who == who and s.where == where:
                if tick - s.tick < dedupe_ticks:
                    return
                break
        self.sightings.append(Sighting(tick, who, where, doing))
        if len(self.sightings) > cap:
            del self.sightings[:len(self.sightings) - cap]

    def covert_business(self):
        """Anything to hide? (drives whether suspicion is even tracked)"""
        return self.has_shame or any(
            g.covert and g.state == "active" for g in self.goals)
