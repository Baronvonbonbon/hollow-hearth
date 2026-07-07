#!/usr/bin/env python3
"""
Hollow Hearth — player-impact validation
========================================
Runs every bot policy across N seeds and prints the outcome table. This is
the acceptance test for player mechanics: the sleuth must out-solve the
bystander, and the meddler must bend outcomes, or a verb isn't pulling its
weight.

    python3 validate.py                # 10 seeds, 7 days
    python3 validate.py --seeds 20 --days 8
    python3 validate.py --policy sleuth --seeds 5
"""

import sys

from engine.sim import Sim
from engine.tuning import Tuning, set_path
from engine import profiles
from .bots import POLICIES, run_bot, run_victim, arc_evidence_violations


def _clues_to_solve(m):
    """The minimal chain: how many distinct clues must be discovered to reach
    the convergence (identity), via the prereq graph. A difficulty proxy."""
    need, frontier = set(), ["identity"]
    while frontier:
        cid = frontier.pop()
        c = m.clues.get(cid)
        if c is None or cid in need:
            continue
        need.add(cid)
        frontier.extend(c.prereqs)
    return len([cid for cid in need if cid != "case_opened"])


def _profile_coverage(n_seeds):
    """The profile-coverage battery (1.2c): every case profile must generate a
    solvable case across seeds; alongside, a difficulty read — mean clues to
    convergence and the deepest plot-step each shape waits on."""
    print(f"\ncase-profile coverage & difficulty ({n_seeds} seeds each)")
    print(f"  {'profile':<20}{'solvable':>10}{'clues→solve':>13}"
          f"{'corrob':>8}{'frame':>7}")
    order = {"acquire": 1, "confront": 1, "scout": 2, "": 0}
    for name in profiles._HARM_MENU:
        solved, depths = 0, []
        for seed in range(1, n_seeds + 1):
            t = Tuning()
            set_path(t, "templates.force", "disappearance")
            set_path(t, "templates.force_profile", name)
            m = Sim(seed, 6, t, with_mystery=True).mystery
            if "identity" in m.discoverable:
                solved += 1
            depths.append(_clues_to_solve(m))
        p = profiles.REGISTRY[name]
        avg = sum(depths) / len(depths)
        flag = "!!" if solved < n_seeds else ""
        print(f"  {name:<20}{f'{solved}/{n_seeds}':>10}{avg:>13.1f}"
              f"{('yes' if p.corroborate else '-'):>8}"
              f"{(p.false_trail if p.false_trail != 'passive' else '-'):>7}"
              f" {flag}")


def _victim_block(n_seeds):
    """The victim battery: force the player into a menace's sights, then compare
    standing passive against DEFENDING (report / stay among folk / lock up).
    Validates the locked promise — full stakes, but always telegraphed."""
    days = 45
    passive = [run_victim(s, days, defend=False) for s in range(1, n_seeds + 1)]
    defend = [run_victim(s, days, defend=True) for s in range(1, n_seeds + 1)]
    n = n_seeds
    print(f"\nvictim battery ({n} seeds × {days} days, player targeted)")
    print(f"  {'stance':<10}{'slain':>8}{'menacer removed':>18}"
          f"{'telegraphed':>13}")
    for label, rows in (("passive", passive), ("defend", defend)):
        tele = sum(r["telegraphed_if_slain"] for r in rows)
        print(f"  {label:<10}{sum(r['slain'] for r in rows):>6}/{n}"
              f"{sum(r['removed'] for r in rows):>16}/{n}{tele:>11}/{n}")
    if any(not r["telegraphed_if_slain"] for r in passive + defend):
        print("  !! INVARIANT VIOLATED: a slaying arrived un-telegraphed")


def _threat_weather(n_seeds):
    """Emergent-run outcome mix vs the 25:40:35 landed:prevented:fizzled target,
    and the arc-reconstructability prover across the batch."""
    days, mix, viol, high = 45, {}, 0, 0
    for seed in range(1, n_seeds + 1):
        sim = Sim(seed, days, Tuning())
        sim.run()
        viol += len(arc_evidence_violations(sim))
        for r in sim.residents:
            for g in r.goals:
                if g.kind == "threat" and g.data.get("peak", 0) >= 5:
                    high += 1
        for k, v in sim.__dict__.get("_drama", {}).get("outcomes", {}).items():
            mix[k] = mix.get(k, 0) + v
    tot = sum(mix.values()) or 1
    landed = mix.get("struck", 0)
    prevented = mix.get("prevented", 0) + mix.get("removed", 0)
    fizzled = mix.get("vented", 0) + mix.get("cooled", 0)
    print(f"\nthreat weather ({n_seeds} seeds × {days} days)")
    print(f"  arcs reaching tier ≥5: {high}   "
          f"reconstructability violations: {viol}")
    print(f"  outcome mix  landed {100*landed//tot}% : "
          f"prevented {100*prevented//tot}% : fizzled {100*fizzled//tot}%  "
          f"(target ~25:40:35)")
    print(f"    raw: {', '.join(f'{k} {v}' for k, v in sorted(mix.items()))}")


def main():
    args = sys.argv[1:]
    n_seeds = int(args[args.index("--seeds") + 1]) if "--seeds" in args else 10
    days = int(args[args.index("--days") + 1]) if "--days" in args else 7
    only = args[args.index("--policy") + 1] if "--policy" in args else None
    policies = [only] if only else list(POLICIES)

    header = (f"{'policy':<11}{'crimes':>8}{'prevented':>11}{'accused':>9}"
              f"{'correct':>9}{'pre-event':>11}{'clues':>7}{'facts':>7}"
              f"{'standing':>10}")
    print(f"{n_seeds} seeds × {days} days\n{header}\n" + "-" * len(header))
    for name in policies:
        rows = [run_bot(seed, days, name) for seed in range(1, n_seeds + 1)]
        n = len(rows)
        print(f"{name:<11}"
              f"{sum(r['crime'] for r in rows):>6}/{n}"
              f"{sum(r['prevented'] for r in rows):>9}/{n}"
              f"{sum(r['accused'] for r in rows):>7}/{n}"
              f"{sum(r['accused_correct'] for r in rows):>7}/{n}"
              f"{sum(r['accused_pre'] for r in rows):>9}/{n}"
              f"{sum(r['clues_found'] for r in rows) / n:>7.1f}"
              f"{sum(r['facts_held'] for r in rows) / n:>7.1f}"
              f"{sum(r['standing'] for r in rows) / n:>10.1f}")
    if "--policy" not in args:
        _profile_coverage(max(n_seeds, 12))
        _victim_block(n_seeds)
        _threat_weather(n_seeds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
