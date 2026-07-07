# Playthrough Logs Index

## Batch 2: fix-verification, 20 games (2026-07-07)

Summary: [BATCH-PLAYED-20B.md](BATCH-PLAYED-20B.md) · roster: `roster2.json` ·
logs: `q01`–`q20`. Run to check the fixes for the first batch's findings (seeds
241–260). Verdict: **D/E/F strongly confirmed, A works (seed-dependent), B/C
mechanics verified but not organic.** Harness: `run20b.py`.

## Batch 1: 20 goal-directed played sessions (2026-07-06, post PHASE 1.1 + 1.2)

Summary: [BATCH-PLAYED-20.md](BATCH-PLAYED-20.md)

20 live `--play` sessions driven through the real REPL verbs
(`playthroughs/goalplay.py` + `run20.py`), each toward a distinct goal, played
in endless/three-act mode to a natural stop or a day-26 cap. Seeds 201–220.
This batch exercises the systems built since the last batch: mystery **discovery
signals** (1.1a/M1), **player-causal prevention** (1.1b/M2), the six **case
profiles** (1.2), **friend-tips/standing** (1.1a), and the **job-dismissal
softening** (S1).

| # | Goal | Seed | Template / Profile | Days | Outcome | Log |
|---|------|------|--------------------|------|---------|-----|
| p01 | solve textbook | 201 | theft / textbook | 19 | **Prevented** (named) | [log](p01_solve_textbook.log) |
| p02 | solve a frame | 202 | theft / frame | 15 | Open (2 clues) | [log](p02_solve_frame.log) |
| p03 | solve unreliable-witness | 203 | disappearance / unreliable | 19 | **Prevented** (named) | [log](p03_solve_unreliable.log) |
| p04 | solve confession | 204 | theft / confession | 15 | Open (0 clues) | [log](p04_solve_confession.log) |
| p05 | solve contested-motive | 205 | disappearance / contested | 20 | **Prevented** (named) | [log](p05_solve_contested.log) |
| p06 | solve hidden-opportunity | 206 | departure / hidden* | 19 | Collapsed (*bug: see summary) | [log](p06_solve_hidden.log) |
| p07 | prevent the crime | 207 | theft / textbook | 19 | **Prevented** (named) | [log](p07_prevent.log) |
| p08 | get wrongly accused | 208 | disappearance / textbook | 12 | Open — suspicion never drawn | [log](p08_wrongly_accused.log) |
| p09 | solve a personal case | 209 | poisoning / frame | 22 | **SOLVED 3/3** (frame broken) | [log](p09_personal_case.log) |
| p10 | solve a theft case | 210 | theft / unreliable | 22 | **Prevented** (named) | [log](p10_theft_case.log) |
| p11 | prevent a poisoning | 211 | poisoning / textbook | 20 | Collapsed | [log](p11_poison_prevent.log) |
| p12 | get rich by farming | 212 | — | 21 | **Failed** — £18, demoted then fired | [log](p12_rich_farmer.log) |
| p13 | master a trade | 213 | — | 26 | **Master, £138.7** | [log](p13_job_master.log) |
| p14 | survive dismissal | 214 | — | 26 | **Master, £138.7** (bell kept it employed) | [log](p14_dismissal_recover.log) |
| p15 | marry someone | 215 | — | 26 | Not married; master, £128.8 | [log](p15_marriage.log) |
| p16 | social butterfly | 216 | disappearance / textbook | 26 | **Crime happened, unsolved** | [log](p16_social_butterfly.log) |
| p17 | antagonist | 217 | disappearance / textbook | 26 | Standing untouched (£140.8, 38) | [log](p17_antagonist.log) |
| p18 | build a home | 218 | — | 26 | Master, £138.7 | [log](p18_home_builder.log) |
| p19 | survive with no job | 219 | — | 26 | Alive but broke (£0.5) | [log](p19_survive_nojob.log) |
| p20 | live through a campaign | 220 | theft / textbook | 21 | Collapsed | [log](p20_campaign.log) |

Harness: `goalplay.py` (driver + policies), `run20.py` (roster), `roster.json`
(machine-readable results). `drive.py` / `launch.sh` are the older fifo tooling,
kept.
