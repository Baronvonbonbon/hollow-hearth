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

from .bots import POLICIES, run_bot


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
    return 0


if __name__ == "__main__":
    sys.exit(main())
