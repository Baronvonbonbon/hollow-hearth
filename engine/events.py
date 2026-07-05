#!/usr/bin/env python3
"""
Hollow Hearth — the typed event stream
======================================
Phase 1a: every observable phenomenon in the engine is (progressively) emitted
as a typed Event on the sim's bus. Clients — the REPL, bots, telemetry, and
later a Godot frontend — subscribe and render; the engine itself never prints.

An Event is a plain, serializable record. `visibility` states who could in
principle perceive it; *what any given observer actually comes to believe*
stays the job of the rumor pipeline (perception filtering, garble, lies) —
the bus is ground truth, not gossip.

Wired so far: chronicle entries (sim.chron) and life-event records
(sim.record). Subsequent 1a commits route actions, sightings, speech, and
need changes through here, then strip the engine's remaining prints.
"""
from dataclasses import dataclass, field


# visibility: who could in principle have perceived the happening
PUBLIC = "public"        # anyone in town hears of it by nightfall
LOCAL = "local"          # those present at the place
PRIVATE = "private"      # those inside the room / party to it
COVERT = "covert"        # the actor alone — exists only as ground truth


@dataclass
class Event:
    tick: int
    kind: str                       # e.g. "chron.event", "life.betrayal"
    text: str = ""                  # human-readable line (client may re-render)
    actor: int = -1                 # rid, -1 = the town / no one
    target: int = -1                # rid, -1 = none
    place: str = ""                 # location name, "" = townwide
    visibility: str = PUBLIC
    data: dict = field(default_factory=dict)


class EventBus:
    """Synchronous fan-out. Subscribers are transient (not snapshotted):
    a loaded sim starts with a fresh bus and clients re-attach."""

    def __init__(self, keep_log=True):
        self._subs = []              # (kinds_prefixes | None, fn)
        self.log = [] if keep_log else None

    def subscribe(self, fn, kinds=None):
        """fn(Event). `kinds` = iterable of kind-prefixes to filter on
        (e.g. ["chron.", "life.debt"]); None = everything."""
        self._subs.append((tuple(kinds) if kinds else None, fn))
        return fn

    def unsubscribe(self, fn):
        self._subs = [(k, f) for k, f in self._subs if f is not fn]

    def emit(self, ev: Event):
        if self.log is not None:
            self.log.append(ev)
        for kinds, fn in self._subs:
            if kinds is None or any(ev.kind.startswith(k) for k in kinds):
                fn(ev)
        return ev

    # ---------------------------------------------------------- determinism
    def stream_hash(self):
        """Order-sensitive digest of the emitted stream — the determinism
        invariant: same seed, same code → same hash."""
        import hashlib
        h = hashlib.sha256()
        for ev in (self.log or []):
            h.update(f"{ev.tick}|{ev.kind}|{ev.actor}|{ev.target}|"
                     f"{ev.place}|{ev.text}".encode())
        return h.hexdigest()
