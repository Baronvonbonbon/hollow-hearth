#!/usr/bin/env python3
"""
Hollow Hearth — the pacing director (Phase 1b)
==============================================
Pure emergence runs flat: a town of small resentments where nothing ever quite
happens (our 10-game batch: zero completed crimes). The director is the light
hand that keeps a slice-of-life town from being *only* slice-of-life — without
ever authoring a culprit or a motive.

It reads the live tension graph (drives.py) and, when the valley is too quiet —
no fixation trending toward the visible thriller range — it *amplifies the
single most-loaded existing grudge*, nudging that actor's grievance up so their
arc climbs. It only ever leans on a pair that is ALREADY antagonistic (above a
floor), and it backs off once enough is happening, so the town neither stalls
nor boils over. Everything it touches was already true; it just turns up a dial
the world had already set.

It also keeps drama telemetry (sim._drama) for the validation harness: how many
arcs, how high they climbed, how each ended — so pacing can be tuned against a
target mix of landed / prevented / fizzled rather than by feel.
"""
from .core import clamp, day_of
from . import drives, events as events_mod


def _telemetry(sim):
    # all-serializable so it survives snapshot/resume bit-for-bit
    return sim.__dict__.setdefault("_drama", {
        "amplified": 0, "spotlight_days": 0, "onsets": 0,
        "ended_peaks": [], "outcomes": {},
    })


def note_onset(sim, a_rid, b_rid):
    _telemetry(sim)["onsets"] += 1


def note_outcome(sim, arc, how):
    """Called by threat.py when an arc ends: 'vented' | 'cooled' | 'struck'."""
    tel = _telemetry(sim)
    tel["outcomes"][how] = tel["outcomes"].get(how, 0) + 1
    tel["ended_peaks"].append(arc.data.get("peak", 0))


# ------------------------------------------------------------------- daily
def daily(sim):
    tt = sim.tuning.threat
    if not tt.director_enabled or not tt.enabled:
        return
    tel = _telemetry(sim)

    # what is the town's threat weather right now?
    active = [(g, r) for r in sim.residents if r.alive
              for g in r.goals if g.kind == "threat" and g.state == "active"]
    hot = [g for g, _ in active if g.data.get("tier", 0) >= tt.spotlight_min_tier]
    if hot:
        tel["spotlight_days"] += 1
    if len(hot) >= tt.max_hot_arcs:
        return                            # enough is afoot; let it breathe

    # the valley is quiet — lean on the single most-loaded existing grudge
    tops = drives.top_pressures(sim, min_pressure=tt.amplify_floor)
    tops = [(a, b, p) for a, b, p in tops
            if sim.byid(a) and sim.byid(a).alive
            and sim.byid(b) and sim.byid(b).alive and not sim.byid(a).is_player]
    if not tops:
        return
    a_rid, b_rid, _ = tops[0]
    st = sim.drives.setdefault(a_rid, {}).setdefault(
        b_rid, {"grievance": 0.0, "obsession": 0.0})
    before = st["grievance"]
    st["grievance"] = clamp(st["grievance"] + tt.amplify_nudge)
    if st["grievance"] > before:
        tel["amplified"] += 1
        sim.events.emit(events_mod.Event(
            tick=sim.tick, kind="director.amplify", actor=a_rid, target=b_rid,
            visibility=events_mod.COVERT,
            text="something is drawing tight between two of the townsfolk.",
            data={"grievance": round(st["grievance"], 3)}))


def summary_lines(sim):
    """Human-readable drama telemetry for the end-of-run report / harness."""
    tel = sim.__dict__.get("_drama")
    peaks = list(tel["ended_peaks"]) if tel else []
    # fold in arcs still open at run's end
    for r in sim.residents:
        for g in r.goals:
            if g.kind == "threat":
                peaks.append(g.data.get("peak", 0))
    if not peaks and not tel:
        return []
    n = len(peaks)
    reached = lambda k: sum(1 for p in peaks if p >= k)
    out = ["", "THREAT WEATHER — the valley's tensions" + " " + "-" * 30]
    out.append(f"  fixations formed : {n}"
               + (f"   (director amplified {tel['amplified']}×)" if tel else ""))
    if n:
        out.append(f"  reached tier >=4 : {reached(4)}    >=6 : {reached(6)}"
                   f"    >=8 : {reached(8)}    struck (9): {reached(9)}")
    if tel and tel["outcomes"]:
        mix = ", ".join(f"{k}: {v}" for k, v in sorted(tel["outcomes"].items()))
        out.append(f"  how they ended   : {mix}")
    return out
