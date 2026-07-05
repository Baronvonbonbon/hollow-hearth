#!/usr/bin/env python3
"""
Hollow Hearth — dial sweep harness
==================================
Run one dial across several values × several seeds and report what it does to
the town, so balancing is measurement instead of guesswork.

    python3 sweep.py rumor.mutation_chance 0.1,0.5,0.9
    python3 sweep.py suspicion.base_vigilance 0.05,0.15,0.4 --seeds 12 --mystery
    python3 sweep.py goals.victim_wary_facts 1,2,4 --mystery --days 7
    python3 sweep.py baseline --mystery          # no dial: just the metrics

Metrics per run:
  spread   how many residents the headline rumor reached
  versions distinct tellings of it in circulation
  lies     deliberate distortions told
  feuds    feuds hardened during play
  deaths   residents dead by the end (any cause)
  crime/prevented/fizzled   mystery outcome (with --mystery)
  watch    runs where someone felt followed (wary_of nonempty)
"""

import sys

from engine.core import TICKS_PER_DAY
from engine.sim import Sim
from engine.tuning import Tuning, set_path


def metrics(sim):
    m = {}
    m["spread"] = sim.seed_holders()
    m["versions"] = len({r.knows[sim.seed_fact.lineage].text()
                         for r in sim.residents
                         if sim.seed_fact
                         and sim.seed_fact.lineage in r.knows}) \
        if sim.seed_fact else 0
    m["lies"] = len(sim.lies_told)
    m["feuds"] = sum(1 for e in sim.ledger if e.kind == "feud" and e.tick >= 0)
    m["deaths"] = sum(1 for r in sim.residents if not r.alive)
    m["watched"] = int(any(r.wary_of for r in sim.residents))
    if sim.mystery:
        g = sim.mystery.goal
        if sim.mystery.event_fired:
            m["outcome"] = "crime"
        elif g.state == "failed" and any(s.done for s in g.steps):
            m["outcome"] = "prevented"
        else:
            m["outcome"] = "fizzled"
    return m


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    dial = args[0]
    values = args[1].split(",") if len(args) > 1 and not args[1].startswith("--") \
        else [None]
    if dial == "baseline":
        values = [None]
    n_seeds = 8
    days = 6
    mystery = "--mystery" in args
    if "--seeds" in args:
        n_seeds = int(args[args.index("--seeds") + 1])
    if "--days" in args:
        days = int(args[args.index("--days") + 1])

    num_keys = ["spread", "versions", "lies", "feuds", "deaths"]
    header = f"{dial:<28}" + "".join(f"{k:>10}" for k in num_keys) \
        + f"{'watched':>10}" + (f"{'crime/prev/fizz':>18}" if mystery else "")
    print(header)
    print("-" * len(header))

    for val in values:
        rows = []
        outcomes = {"crime": 0, "prevented": 0, "fizzled": 0}
        for seed in range(1, n_seeds + 1):
            t = Tuning()
            if val is not None:
                set_path(t, dial, val)
            sim = Sim(seed, days, t, with_mystery=mystery)
            sim.run()
            m = metrics(sim)
            rows.append(m)
            if mystery:
                outcomes[m["outcome"]] += 1
        label = str(val) if val is not None else "(default)"
        line = f"{label:<28}"
        for k in num_keys:
            avg = sum(r[k] for r in rows) / len(rows)
            line += f"{avg:>10.1f}"
        watched = sum(r["watched"] for r in rows)
        line += f"{watched:>7}/{n_seeds}"
        if mystery:
            line += f"{outcomes['crime']:>8}/{outcomes['prevented']}/{outcomes['fizzled']:<7}"
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
