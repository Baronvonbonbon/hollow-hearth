#!/usr/bin/env python3
"""Drive 20 goal-directed games and emit a machine-readable roster."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playthroughs import goalplay as G

# force_profile guarantees each 1.2 profile actually appears for its game
GAMES = [
    # (name, goal, seed, flags, job, dials, policy)
    ("p01_solve_textbook", "solve a textbook mystery (befriend for tips)",
     201, "--mystery", "barkeep", {"templates.force_profile": "textbook"},
     G.investigate()),
    ("p02_solve_frame", "solve a FRAME case — disprove the setup",
     202, "--mystery", "post clerk", {"templates.force_profile": "frame"},
     G.investigate()),
    ("p03_solve_unreliable", "solve an UNRELIABLE-WITNESS case (corroborate)",
     203, "--mystery", "barkeep",
     {"templates.force_profile": "unreliable_witness"}, G.investigate()),
    ("p04_solve_confession", "solve a CONFESSION case",
     204, "--mystery", "post clerk",
     {"templates.force_profile": "confession"}, G.investigate()),
    ("p05_solve_contested", "solve a CONTESTED-MOTIVE case (the trace)",
     205, "--mystery", "barkeep",
     {"templates.force_profile": "contested_motive"}, G.investigate()),
    ("p06_solve_hidden", "solve a HIDDEN-OPPORTUNITY case",
     206, "--mystery", "barkeep",
     {"templates.force_profile": "hidden_opportunity"}, G.investigate()),
    ("p07_prevent", "PREVENT the crime by warning the victim",
     207, "--mystery --prevent", "barkeep",
     {"templates.force_profile": "textbook"},
     G.investigate(warn_victim=True)),
    ("p08_wrongly_accused", "get wrongly accused, then survive it",
     208, "--mystery", "", {"templates.force_profile": "textbook"},
     G.get_suspected()),
    ("p09_personal_case", "solve a case cast onto people you love (1.1b)",
     209, "--mystery", "barkeep", {"templates.force_profile": "frame"},
     G.investigate()),
    ("p10_theft_case", "solve a THEFT-template unreliable case",
     210, "--mystery", "barkeep",
     {"templates.force": "theft",
      "templates.force_profile": "unreliable_witness"}, G.investigate()),
    ("p11_poison_prevent", "prevent a POISONING (warn the victim)",
     211, "--mystery --prevent", "barkeep",
     {"templates.force": "poisoning",
      "templates.force_profile": "textbook"},
     G.investigate(warn_victim=True)),
    ("p12_rich_farmer", "get rich by farming (sleep-bell, economy)",
     212, "", "farmhand", {}, G.make_life("farmhand", farm=True)),
    ("p13_job_master", "master a trade (shift-bell, promotion)",
     213, "", "barkeep", {}, G.make_life("barkeep")),
    ("p14_dismissal_recover", "survive dismissal via demotion/rehire (S1)",
     214, "", "barkeep", {"life.missed_shift_limit": "3"},
     G.make_life("barkeep")),
    ("p15_marriage", "marry someone (courtship under personal stakes)",
     215, "", "barkeep", {}, G.make_life("barkeep", court="Hattie",
                                         social=True)),
    ("p16_social_butterfly", "build many friendships (1.1a)",
     216, "--mystery", "barkeep", {"templates.force_profile": "textbook"},
     G.make_life("barkeep", social=True)),
    ("p17_antagonist", "sow rumors and prowl (social misconduct)",
     217, "--mystery", "", {"templates.force_profile": "textbook"},
     G.make_life("barkeep", spread=True)),
    ("p18_home_builder", "build up a home and larder (economy)",
     218, "", "barkeep", {}, G.make_life("barkeep", farm=True)),
    ("p19_survive_nojob", "survive without a job (garden only, S2 gap)",
     219, "", "", {}, G.subsist()),
    ("p20_campaign", "live through more than one case (ramp + continuity)",
     220, "--mystery", "barkeep", {}, G.investigate()),
]


def main():
    roster = []
    for name, goal, seed, flags, job, dials, pol in GAMES:
        print(f"... {name} (seed {seed})", flush=True)
        r = G.run(pol, name, goal, seed, flags=flags, job=job, dials=dials)
        roster.append(r)
        print(f"    -> {r['outcome']}", flush=True)
    with open(os.path.join(G.HERE, "roster.json"), "w") as f:
        json.dump(roster, f, indent=2)
    print("\nDONE. roster.json written.")


if __name__ == "__main__":
    main()
