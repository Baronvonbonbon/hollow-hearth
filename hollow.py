#!/usr/bin/env python3
"""Hollow Hearth — command-line entry point.

Usage:
  python3 hollow.py [seed] [days] [--mystery] [--prevent] [--play] [--classic]
                    [--job NAME] [--save PATH] [--load PATH]
                    [--set dial=value ...] [--dials] [--bio [NAME]]

The engine/ package is a pure headless simulation; this script (and everything
under clients/) is a consumer of it. `--play` hands the sim to the REPL client.
"""
import sys

from engine.tuning import Tuning, parse_overrides, describe
from engine.sim import Sim
from engine import snapshot


def main():
    args = sys.argv[1:]
    tuning = Tuning()
    try:
        args = parse_overrides(tuning, args)
    except (KeyError, ValueError) as e:
        print(f"error: {e}")
        return 2
    if "--dials" in args:
        for line in describe(tuning):
            print(line)
        return 0
    bio = None
    if "--bio" in args:
        i = args.index("--bio")
        bio = args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith("--") else "all"
        del args[i:i + (2 if bio != "all" or (i + 1 < len(args) and args[i + 1] == "all") else 1)]
    save_path = None
    if "--save" in args:
        i = args.index("--save")
        save_path = args[i + 1]
        del args[i:i + 2]
    load_path = None
    if "--load" in args:
        i = args.index("--load")
        load_path = args[i + 1]
        del args[i:i + 2]
    job = ""
    if "--job" in args:
        i = args.index("--job")
        if i + 1 < len(args) and not args[i + 1].startswith("--"):
            job = args[i + 1]
            del args[i:i + 2]
        else:
            del args[i:i + 1]
    flags = {a for a in args if a.startswith("--")}
    nums = [a for a in args if not a.startswith("--")]
    with_mystery = "--mystery" in flags or "--prevent" in flags
    prevent = "--prevent" in flags
    play = "--play" in flags
    # the cozy door: played runs get the three-act arc unless --classic
    if play and "--classic" not in flags:
        tuning.pacing.acts_enabled = True
    # --classic-casting: reproduce the pre-1.1b warmth-blind mystery cast
    if "--classic-casting" in flags:
        tuning.pacing.classic_casting = True
    # --classic-clues: pin the textbook clue graph (phase 1.2 regression)
    if "--classic-clues" in flags:
        tuning.templates.classic_clues = True

    if load_path:
        sim = snapshot.load(load_path, tuning)
        extra = int(nums[0]) if nums else 2
        sim.days += extra            # run this many MORE days
    else:
        seed = int(nums[0]) if nums else 42
        # --play with no day count = ENDLESS: the town has no clock on it
        days = int(nums[1]) if len(nums) > 1 else \
            (0 if play else (6 if with_mystery else 5))
        if with_mystery and days != 0:
            days = max(days, 5)
        if days == 0 and not play:
            days = 5                 # headless runs need a horizon
        sim = Sim(seed, days, tuning, with_mystery=with_mystery, prevent=prevent)

    if play:
        from clients import repl as player_mod
        p = player_mod.make_player(sim, job=job)
        player_mod.repl(sim, p)
        return 0

    sim.run()
    if save_path:
        snapshot.save(sim, save_path)
        print(f"(state saved to {save_path})")
    print("\n".join(sim.report_lines()))
    if bio:
        print("\n".join(sim.bio_lines(bio)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
