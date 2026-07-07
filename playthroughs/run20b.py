#!/usr/bin/env python3
"""Second 20-game goal-directed batch (seeds 241-260), weighted toward the
2026-07-07 fixes: slander cost, survival floor, wrongful suspicion, farm/job,
personal casting, and household-as-hostage. Emits roster2.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playthroughs import goalplay as G

# (name, goal, seed, flags, job, dials, policy, day_cap)
GAMES = [
    # --- fix checks ---
    ("q01_antagonist", "sow rumours — does standing now pay? (D)",
     241, "--mystery", "barkeep", {"templates.force_profile": "textbook"},
     G.make_life("barkeep", spread=True), 26),
    ("q02_antagonist2", "sow rumours, second seed (D)",
     242, "--mystery", "barkeep", {"templates.force_profile": "textbook"},
     G.make_life("barkeep", spread=True), 26),
    ("q03_survive_nojob", "survive with no job — the floor (E)",
     243, "", "", {}, G.subsist(), 26),
    ("q04_survive_nojob2", "survive with no job, second seed (E)",
     244, "", "", {}, G.subsist(), 26),
    ("q05_wrongly_accused", "prowl the victim, draw the eye (A)",
     245, "--mystery", "", {"templates.force_profile": "textbook"},
     G.get_suspected(), 24),
    ("q06_wrongly_accused2", "prowl the victim, second seed (A)",
     246, "--mystery", "", {"templates.force_profile": "unreliable_witness"},
     G.get_suspected(), 24),
    ("q07_cash_farmer", "farmhand + own cash crops (F + wealth)",
     247, "", "farmhand", {}, G.cash_farmer(), 26),
    ("q08_cash_farmer2", "farmhand + own cash crops, second seed (F)",
     248, "", "farmhand", {}, G.cash_farmer(), 26),
    ("q09_befriend_deeply", "weave in deep, then investigate (B: personal cast)",
     249, "--mystery", "barkeep", {}, G.befriend_deeply(), 25),
    ("q10_befriend_deeply2", "weave in deep, second seed (B)",
     250, "--mystery", "barkeep", {}, G.befriend_deeply(), 25),
    ("q11_victim_stance", "make enemies, homestead, be a target (C: household)",
     251, "", "barkeep", {}, G.victim_stance(), 45),
    ("q12_victim_stance2", "victim stance, second seed (C)",
     252, "", "barkeep", {}, G.victim_stance(), 45),
    # --- regression: the six profiles + core still work ---
    ("q13_solve_textbook", "solve textbook", 253, "--mystery", "barkeep",
     {"templates.force_profile": "textbook"}, G.investigate(), 25),
    ("q14_solve_frame", "solve a frame", 254, "--mystery", "post clerk",
     {"templates.force_profile": "frame"}, G.investigate(), 25),
    ("q15_solve_unreliable", "solve unreliable-witness", 255, "--mystery",
     "barkeep", {"templates.force_profile": "unreliable_witness"},
     G.investigate(), 25),
    ("q16_solve_confession", "solve confession", 256, "--mystery", "post clerk",
     {"templates.force_profile": "confession"}, G.investigate(), 25),
    ("q17_solve_contested", "solve contested-motive", 257, "--mystery",
     "barkeep", {"templates.force_profile": "contested_motive"},
     G.investigate(), 25),
    ("q18_prevent", "prevent a crime by warning", 258, "--mystery --prevent",
     "barkeep", {"templates.force_profile": "textbook"},
     G.investigate(warn_victim=True), 25),
    ("q19_job_master", "master a trade", 259, "", "barkeep", {},
     G.make_life("barkeep"), 26),
    ("q20_solve_hidden", "solve hidden-opportunity", 260, "--mystery",
     "barkeep", {"templates.force_profile": "hidden_opportunity"},
     G.investigate(), 25),
]


def main():
    roster = []
    for name, goal, seed, flags, job, dials, pol, cap in GAMES:
        print(f"... {name} (seed {seed})", flush=True)
        r = G.run(pol, name, goal, seed, flags=flags, job=job, dials=dials,
                  day_cap=cap)
        roster.append(r)
        print(f"    -> {r['outcome']}", flush=True)
    with open(os.path.join(G.HERE, "roster2.json"), "w") as f:
        json.dump(roster, f, indent=2)
    print("\nDONE. roster2.json written.")


if __name__ == "__main__":
    main()
