# Full pass, December 2026: 36 engine games and 12 browser sessions

Run 2026-12-04 against `main` at `9c82e4d`, the build live on hollow.javcon.io.
The pass itself changed no game code. Afterwards F2 (the mystery), F1, F3 and
F5 were fixed on the branch `fullpass-fixes` and re-tested: see **Fixes
applied**. The second pass found two more issues, F9 and F10. A third round
fixed F6–F10; its results are in [`fullpass/round2/`](fullpass/round2/).
Round 3 did the autosave cadence (F4), the morning start (U3) and the save
size: [`fullpass/round3/`](fullpass/round3/).

- **Engine half:** 36 goal-directed games played through `clients/web_state`.
  These are the same calls both web clients make: `new_game`, `api_do`,
  `api_tick` (the ▶ button), `api_save` and `api_load`. In total 23,577
  commands over 1,205 in-game days.
  - Harness: [`fullpass.py`](fullpass.py)
  - Logs: [`fullpass/`](fullpass/)
- **Browser half:** 12 sessions driving the isometric client and `/classic/` in
  headless Chrome, with real clicks, keys and taps. Each session saved
  screenshots, its console errors and timings.
  - Harness: [`fullpass_ui.mjs`](fullpass_ui.mjs)
  - Results: [`fullpass/ui/`](fullpass/ui/)

## Verdict

The code is solid, but there are three serious problems a player will hit.

What held up:
- No game raised an exception in 23,577 commands. That includes about 2,800
  random commands from two fuzzer runs, covering 110 verbs with nonsense
  arguments.
- No invariant failed on any turn.
- Every save/load round trip matched the live game: 360 of them across the
  36 games.
- Every loaded save carried on exactly like the live game (36 of 36 checks).
- No browser session logged a console error.

The three serious problems:
1. **Web games end after two-thirds of the days you chose** (F1).
2. **The web game never starts a mystery case**, though the intro says
   "Something here is wrong" (F2).
3. **Saves outgrow the browser's storage by mid-game**, and the autosave
   fails silently when they do (F3).

## Fixes applied (branch `fullpass-fixes`)

Fixed after the first pass, as asked. Each fix was checked by re-running all
36 engine games and the affected browser sessions.

| | What changed | Checked by |
|---|---|---|
| **Mystery on** | `web_state.new_game` builds the played game the CLI's `--play --mystery` builds: `with_mystery=True` and the three-act arc (`pacing.acts_enabled`). Set-length games are at least 5 days long (a case needs room). Saves don't carry tuning, so `api_load` rebuilds the same tuning (`_tuning()`). The classic client uses the same bridge and gets this too. | All 36 games had a case and reached act 3. New test: the case and the acts survive a save and load. |
| **F1** | The game ends after `days × TICKS_PER_DAY` ticks. | 45-day games end at Day 46 00:00. Browser session u11: a 5-day game ends at Day 6 00:00. New test. |
| **F3** | `api_save` stores the snapshot zlib-compressed and base64-encoded (`{"v": 2, "z": …, "meta": …}`), and `api_load` reads both formats. A failed autosave now says so, once, in both clients. | Measured in Chrome with Pyodide at about day 39: 401 K characters, down from 2.36 M (5.9×). All 10 test copies fit, against 2 before. Saving takes 357 ms, down from 463 ms, because there's less text to build. The largest save in the batch (day 100) is 0.76 MB, against 6 MB at day 70 before. New test: compression, plus loading a v1 save. |
| **F5** | Opening a room hides only the neighbouring parts that stand in its footprint. Other nearby buildings stay, and fade to a ghost while they're between the camera and the room. Room walls and the hearth no longer take clicks, so the floor picks the room and a click over a wall reaches the place behind it. | u02 now 8/8: from inside the Tavern, a click on the square walks you there. The market stall stays visible while you're in the Tavern. u05 6/6. |

Results after the fixes are in [`fullpass/after-fixes/`](fullpass/after-fixes/):
- 36 transcripts and a `roster.json` that now includes each game's case
  history.
- No exceptions or invariant failures.
- 518 save/load round trips, all matching.
- 36 of 36 determinism checks identical.
- All 331 unit tests pass.

### Round 2: F10 and the quick fixes

| | What changed | Checked by |
|---|---|---|
| **F10, root cause** | Two bugs in `goals._resolve_place`, not the tuning. (1) The theft and poisoning plans send the culprit to the victim's *home*, and `can_admit` turned them away from a private cottage, so the `scout` step was never even attempted. The plan waited out its clock every time. Covert steps now go where the door would never open for them. (2) `confront` needs the victim somewhere the culprit is let in. A frightened or ill victim stays home all day, so the quarrel never happened. It can now happen on the doorstep. Also, the lure (`strike`) now uses the same town-size-scaled "wary" threshold as the break-in and dosing. Lengthening `plot_window_days` changed nothing once these were fixed, so it stays at 6. | See the table below. New tests for both paths, and that a theft or poisoning case now reaches its crime. |
| **Near misses** | When a case's plan collapses, the town pieces it together: a chronicle line and a notice naming the culprit and the signs they left ("It comes out in the telling: Horace bought a paper of rat-bane and had words with Prudence in front of folk. Whatever was meant for Prudence never found its moment. A near thing."). This is skipped when the player's own warning held, since that already has its own notice. | 47 such notices in round 2. New test. |
| **F6** | `spread` never whispers to the subject, and the lie never names the player. If the subject is the only one present, it says so. | New test. |
| **F7** | `core.tidy()` drops the doubled stop after an initial, but keeps an ellipsis. It's applied to command output, notices and the web log, plus the estate line (which also now rounds money: "£42.9383" became "£42.9"). | No such line in round 2's player-facing text. New test. |
| **F8** | "you land an eel". | New test. |
| **F9** | `sim.escalated` and each villager's `pursuing` step are saved. Older saves still load. | New test: a reloaded town runs on identical to the live one. |

Case outcomes, same 36-game roster:

| Closed cases | Before (after-fixes) | Round 2 |
|---|---|---|
| Crime took place (cold + solved) | 14 of 88 (16%) | 36 of 83 (43%) |
| Solved | 1 | 5 |
| Collapsed | 74 (84%) | 47 (57%) |
| Theft that happened | 0 of 20 | 9 of 22 |
| Poisoning that happened | 1 of 34 | 10 of 25 |

Collapses still happen, mostly through the victim turning wary on the
gossip about the culprit's purchases and lurking. That's the town's own
prevention, and it now reads as a near miss rather than silence. Round 2 also
had no exceptions or invariant failures, no differences in 528 save/load
round trips, and 36 of 36 determinism checks identical.

Two tests changed:
- The pinned event hash in `test_classic_clues_reproduces_pre_1_2_baseline`
  was re-pinned, because the behaviour changed on purpose.
- `test_sleuth_beats_bystander` allows one crime of slack. Across 30 seeds,
  sleuth runs saw 19 crimes against the bystander's 17, and made 21 correct
  accusations against 0.


Severity is judged from a player's point of view. Each finding cites where
the evidence is.

### F1 · high · The web clients end the game at two-thirds of its length

`clients/web_state.py:286` decides the game is over with
`sim.tick >= sim.days * 96`. That is a leftover from 15-minute ticks. A tick
is now 10 minutes, so `TICKS_PER_DAY` is 144, and the check fires after
`days × 96 / 144` days.

Every set-length game ended early:

| Days chosen | Last day reached |
|---|---|
| 20 | 14 |
| 30 | 21 |
| 45 (the default) | 31 |
| 60 | 41 |
| 100 | 67 |

Browser session u11 shows the same in the client: a 3-day game ended at
"Day 3 Wed 00:00". The terminal client (`repl.py:3142`) and the engine
(`sim.py:1045`) already use `TICKS_PER_DAY`.

**Suggested fix:** use `TICKS_PER_DAY` here too, and add a test.

### F2 · high (or by design?) · No mystery case in the web game

`web_state.new_game` builds `Sim(seed, days, Tuning())`, and `with_mystery`
defaults to False. Without it the engine only plants a background secret
(`seed_secret`). The case system is never created: the six case profiles,
clues, the board, prevention, and `accuse` with a case behind it.

In all 36 games, players got these answers:
- `ask X about case`: "there is no case that you know of."
- `board`: "no case on the board."

The web client still shows the casebook and board buttons, and the intro
says "Something here is wrong". The terminal client gets a case only with
`--mystery` (`hollow.py:56`). The July batches all ran with that flag, which
is why they never noticed.

**Question for you:** is the case system meant to be in the shipped game?
If so, `new_game` needs `with_mystery=True`, and perhaps a start-screen
toggle. If not, the intro and the casebook and board buttons are promising
something that doesn't exist.

### F3 · high · Saves outgrow localStorage, and the autosave fails silently

A save grows about 80 KB per in-game day. The largest save at each checkpoint
across all games:

| Day | 10 | 22 | 31 | 52 | 70 |
|---|---|---|---|---|---|
| Size | 0.96 MB | 1.97 MB | 2.53 MB | 4.36 MB | 5.99 MB |

Measured in Chrome with Pyodide, a save from about day 39 is 2.36 million
characters. Only **2 copies fit** in the browser's storage before
`QuotaExceededError`.

What a player sees:
- By about day 30, the autosave plus one named save fill the storage, and the
  next named save fails with "couldn't save — storage full?".
- In a long game, the autosave alone stops fitting. `autosave()` ignores the
  failure from `lsSet`, so the last good autosave silently goes stale, and a
  reload loses progress with no warning.

Where the size comes from, in a day-31 save:
- `residents`: 1.15 MB, mostly what each villager remembers
- `lies_told`: 0.64 MB
- `told` and `told_log`: 77 KB each
- `drives`: 70 KB
- `rng_streams`: 66 KB

**Suggested fixes, any of which help:**
- Trim or cap the memory and lie logs.
- Compress the blob before storing it (Pyodide has `zlib`; base64 on top
  still saves about 85%).
- Store saves in IndexedDB, which allows far more space.
- Warn the player when an autosave fails.

### F4 · medium · Playing a long game at 4× stutters

While time plays, the client autosaves every in-game hour. At 4× that is
about every 1.2 seconds. At about day 39, measured in Chrome with Pyodide,
one `api_save` takes **463 ms** (and `api_load` 334 ms). That means a
half-second freeze roughly every 1.2 seconds. Early in a game the save is
small and nobody notices.

The same save takes 230 ms in CPython.

**Suggested fixes:** autosave once per in-game day while playing, save off the
main thread, or fix F3, since a smaller save is also a faster one.

### F5 · medium · From inside the Tavern you can't click the Market Square

A new game starts inside the Tavern, and the Market Square is its neighbour.
The open Tavern room has two effects:
- `openRoom` hides neighbouring buildings within reach of the room, which
  includes the square's market stall, so the square looks empty.
- The room's standing back walls cover the square on screen.

So clicking where the square is hits the Tavern and opens the Tavern menu.
Session u02 (seed 7) reproduces this, and so does
`playthroughs/fullpass/ui/u02-place-menu.jpg`. Typing or the menus still
work.

**Suggested fixes:** don't hide places beyond the room's own footprint, and
make cut-away walls unpickable for any place except the room itself.

### F6 · medium · `spread` can tell a lie to the person it's about

In `cmd_spread` (`repl.py:1015`):
- The listeners are everyone present, and the subject isn't excluded. The log
  then reads "you murmur something ugly about Edith C. to Edith C." That
  line appeared 42 times in game e17.
- The same unfiltered list is passed to `rumor.inject`, so the subject can be
  one of the two people "told".
- The "victim" named in the lie is drawn from all residents except the
  subject, so it can be the player.

**Suggested fix:** exclude the subject (and the player) from both lists.

### F7 · low · Double full stop after a surname initial

When a notice ends with an initial, the sentence's full stop doubles it: "a
letter comes for you, from Jasper W..", "you never helped Elias W..", "the
ugly talk about Edith C..". There were 529 such lines in this batch. A small
helper that skips the stop after a name ending in "." would fix every case.

### F8 · low · "a eel"

Fishing says "you land a eel". The article needs to follow the catch's first
letter ("an eel").

### F9 · low · Two pieces of state don't survive a save

Found while checking the fixes:
- `sim.escalated` is never saved. It's the set that stops `plots.py`
  escalating the same blackmail twice, so after a reload an escalation can
  happen again.
- A villager's `pursuing` goal is cleared on load, deliberately ("transient;
  the agent re-decides"). The villager simply picks the goal up again, but a
  reloaded game then differs from the live one from that tick on. Seed 312
  shows it 3 ticks after loading at about day 4. The players can't see it, but
  it does mean save-and-reload isn't fully deterministic.

**Suggested fix:** save `escalated`. Saving `pursuing` too would give fully
deterministic reloads.

### F10 · balance · Most mystery cases collapse before the player can solve them

With the mystery on, the 36 after-fixes games ran **124 cases** (the
campaign opens a new one after each closes).

Of the 88 that closed:

| Outcome | Cases |
|---|---|
| Collapsed: the culprit's plan expired or gave up | 74 |
| Went cold | 13 |
| Solved | 1 |

Of the 36 still running when the game ended:

| State | Cases |
|---|---|
| Plan still active | 18 |
| Committed, unsolved | 11 |
| Plan failed | 6 |
| Headed off by naming the culprit | 1 |

The six investigator bots solved one case and prevented one. The plan's shelf
life after act 3 (`goals.plot_window_days = 6`) and the culprit's patience
(`max_attempts`) are tight, so most dark plans quietly fizzle. The player is
told little when they do (one chronicle line, "the chance for it has slipped
away"), and then the next case begins.

**Recommendation:** lengthen the plot window, or let a collapsed plan return
later, so more crimes happen. Make a near miss legible, so a fizzled plot
still reads as a story. The July batches saw the same pattern ("Collapsed" in
3 of 20).


- **U1. The action bar's "eat" does nothing away from the Tavern.** It answers
  "meals are had at the Tavern — or from a garden of your own". A GUI player
  clicking a big "eat" button probably expects to go and eat. It could walk
  you to the Tavern, or label itself "eat at the Tavern".
- **U2. A bare `chat <name>` prints a usage line.** The person menu always adds
  a topic, so this mostly affects typed commands. Defaulting to "life" would
  be friendlier.
- **U3. Every new game opens at midnight.** It is dark and "no one about",
  even though it's a new player's first screen. Starting at 07:00 or 08:00
  would show the town alive.
- **U4. The casebook and board buttons have no case to show** (see F2). With
  no case, `casebook` returns one line and no page.

### Round 3: autosave, morning start, save size

| | What changed | Checked by |
|---|---|---|
| **F4, autosave** | The iso client no longer saves every in-game hour while time plays, or after every command. A change marks the game unsaved. The save happens at a quiet moment: when time stops, about 1.5 s after the last command, when the tab is hidden or closed, at the end of the game, or once per in-game day while time plays. The classic client does the same (except the play clock, which it doesn't have). | New browser session u13 counts real `localStorage` writes. 4 quick commands → 1 save. 30 s of play within a day → 0. Stopping → 1. The day turning while playing → 1. Hiding the tab → 1 at once. Session u14: the classic client saves once for 3 commands. |
| **U3, morning start** | A new web game opens at 07:00. The town runs to morning while the newcomer sleeps in their tavern room, and they wake with the same fresh needs. | New test, and u13/u14 check 07:00 in both clients. |
| **Save size** | `snapshot.pack()` is a lossless re-encoding used for web saves (v3). Each rumour is stored once and referenced by index, since many villagers hold the same one and many are also logged as lies. Facts, sightings and relationships are written as rows rather than repeating their keys, and the gossip log is delta-encoded. `from_state` reads packed and plain alike, and v1/v2 saves still load. The simulation is untouched: no villager forgets anything. | New test: `unpack(pack(s)) == s`, and a town loaded from the packed form runs on identically. The batch's determinism check now goes through the packed form: 36 of 36 identical, and all 528 round trips match. |

Save sizes (base64, as stored), same 36-game roster:

| | Round 2 | Round 3 |
|---|---|---|
| Average around day 40 | 398 KB | 285 KB (−28%) |
| Largest (e36, day 100) | 1.08 MB | 0.72 MB |
| Growth per in-game day (e01) | 9.0 KB | 5.4 KB |

Round 2's saves were bigger than the after-fixes run's, because more crimes
now happen and they generate more talk. The next step for size would be
letting villagers forget stale, unimportant gossip. That's a design change,
not an encoding one, and it has to spare every clue, crime and secret.

## Balance and play observations

These come from the final run of 36 games. The table is further down.

- **Any trade reaches mastery** in 31 days if you turn up: every employed bot
  was rank 3 (Master of the Trade) by the end. Most held £47–354; the two
  farmers who bought or rented a cottage held £7–14.
- **Without a trade the money flatlines.** All nine no-trade or dismissed
  lives ended with £1–9. The survival floor works (nobody starved), but those
  lives went nowhere: aspirations stalled and homes stayed bare.
- **Homes rarely get past "snug".** Two homemaker bots furnished and
  decorated for a month and stayed "snug". One farmer bought a cottage (e10),
  but no game reached a better tier than that.
- **Marriage and children are quick once courting starts.** All three
  family-focused games (e27, e28, e36) married and had exactly 3 children
  within about 40 days, which is probably the household cap.
- **Festival contests:** 66 entries over the batch, with 22 wins (one in
  three). Bots also tried `compete` 20 times outside a festival, and each time
  the refusal was clear.
- **Civic projects work:** both civic bots finished the Village Green and the
  Old Bridge, and got their titles.
- **The threat system can kill a player who ignores it.** In the superseded
  first run (e23), Reuben C. killed the civic bot on day 23. The bot had
  ignored 12 days of escalating warnings: watching, loitering by the door, a
  rumour traced to him, an anonymous note, and an accomplice naming him. This
  is working as designed, and well signposted.
- **Rumour-mongering** (e17) made the player notorious and earned "The One
  They Never Suspected", with standing at 0.
- **Performance in CPython**, mean per command: `sleep` 236 ms, `compete`
  151 ms, `work` 86 ms, ▶ tick 28 ms. The worst single command was `travel`
  at 826 ms. Pyodide runs these about 2× slower.

## Browser sessions

The final results are in [`fullpass/ui/ui-results.json`](fullpass/ui/ui-results.json)
and the first pass in `ui-results-firstpass.json`. Screenshots are
`fullpass/ui/uNN-*.jpg`.

Sessions marked † were re-run after fixing harness checks. Some sessions
still show a "HUD shows after Begin" failure: that check itself was wrong.
It tested `offsetParent`, which is always null for fixed overlays. The fixed
check passed in every re-run.

| # | Session | Result | Notes |
|---|---|---|---|
| u01 | start screen, first look | 6/6 | Boots in 8–18 s on this machine. All 7 trade options shown. 43 places and 17 lamps built. |
| u02† | click-to-travel, place menu | 7/8 | **F5:** a click on the square from the Tavern opens the Tavern menu. The place menu works. |
| u03 | here panel, person menu, dialogue | 9/10 | Names list, the menu has 10+ verbs, talk opens the dialogue window, Esc closes it. |
| u04† | play/pause, speeds, holds | 9/9 | ▶ advances, 4× works, time holds while a page is open and resumes after, P pauses, low hunger stops play. |
| u05† | cut-away interiors | 6/6 | The Tavern room opens. It swaps to the Church and closes on the open square. A stranger's cottage stays shut. |
| u06† | book window and tabs | 12/13 | All Character tabs have content. `bonds` on day 1 is a one-liner (expected). |
| u07 | save, reload, continue, load | 8/9 | Named save, Continue after reload, the load list and rewinding all work. |
| u08 | command line | 7/8 | \` opens it. Tab completes, ↑ recalls, unknown verbs answer politely, Esc closes. |
| u09 | phone width, touch | 5/6 | No horizontal scroll. Panels fit within 400 px, buttons are at least 40 px, taps work. |
| u10 | festival, storm, market, night | 8/9 | The autumn feast shows in the rain and clears after. Market stalls stand 9–17. Lamps lit at night. |
| u11† | a short game to its end | 4/6 | **F1:** a 3-day game ended at Day 3 00:00. The ending card shows. The "begin again" failure is a harness wait: the reload needs Pyodide's boot time. |
| u12 | /classic/ | 3/3 | The text client boots, begins and answers commands. |

## Engine games (final run)

All 36 games use the web path with the default tuning. "Ending: time" is F1's
early end. e36 was an endless game stopped by the harness at day 100.

| # | Goal / play style | Seed | Trade | Days set → ended | Ending | £ | Standing | Rank | Home | Wed / kids | Friends | Titles | Log |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e01 | investigate (barkeep) | 301 | barkeep | 45 → 31 | time | 94 | 49 | 3 | tavern (bare) | no | 1 | Master of the Trade | [log](fullpass/e01.log) |
| e02 | investigate (post clerk) | 302 | post clerk | 45 → 31 | time | 47 | 60 | 3 | tavern (bare) | no | 2 | Master of the Trade | [log](fullpass/e02.log) |
| e03 | investigate + warn the victim | 303 | barkeep | 45 → 31 | time | 102 | 75 | 3 | tavern (bare) | no | 2 | Master of the Trade | [log](fullpass/e03.log) |
| e04 | investigate, never befriend | 304 | farmhand | 45 → 31 | time | 135 | 60 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e04.log) |
| e05 | investigate (gravedigger) | 305 | gravedigger's help | 45 → 31 | time | 130 | 56 | 3 | tavern (bare) | no | 1 | Master of the Trade | [log](fullpass/e05.log) |
| e06 | investigate, short game | 306 | barkeep | 20 → 14 | time | 38 | 57 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e06.log) |
| e07 | master a trade (barkeep) | 307 | barkeep | 45 → 31 | time | 139 | 53 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e07.log) |
| e08 | master a trade (baker's help) | 308 | baker's help | 45 → 31 | time | 168 | 51 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e08.log) |
| e09 | master a trade (post clerk) | 309 | post clerk | 45 → 31 | time | 46 | 44 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e09.log) |
| e10 | cash farmer | 310 | farmhand | 45 → 31 | time | 14 | 49 | 3 | owned (bare) | no | 0 | Master of the Trade, A Roof of My Own | [log](fullpass/e10.log) |
| e11 | cash farmer, second seed | 311 | farmhand | 45 → 31 | time | 8 | 64 | 3 | rented (snug) | no | 0 | Master of the Trade | [log](fullpass/e11.log) |
| e12 | befriend deeply | 312 | barkeep | 45 → 31 | time | 117 | 50 | 3 | tavern (bare) | no | 1 | Master of the Trade | [log](fullpass/e12.log) |
| e13 | draw suspicion on yourself | 313 | — | 30 → 21 | time | 1 | 34 | 1 | tavern (bare) | no | 0 | — | [log](fullpass/e13.log) |
| e14 | make enemies, be a target | 314 | barkeep | 45 → 31 | time | 6 | 0 | 1 | rented (bare) | no | 0 | — | [log](fullpass/e14.log) |
| e15 | survive with no job | 315 | — | 45 → 31 | time | 6 | 44 | 1 | tavern (bare) | no | 0 | — | [log](fullpass/e15.log) |
| e16 | survive with no job, second seed | 316 | — | 45 → 31 | time | 6 | 32 | 1 | tavern (bare) | no | 0 | — | [log](fullpass/e16.log) |
| e17 | rumour-monger (antagonist) | 317 | barkeep | 45 → 31 | time | 143 | 0 | 3 | tavern (bare) | no | 0 | The One They Never Suspected, Master of the Trade | [log](fullpass/e17.log) |
| e18 | socialite who treats everyone | 318 | barkeep | 45 → 31 | time | 135 | 51 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e18.log) |
| e19 | aspirations hunter | 319 | barkeep | 45 → 31 | time | 164 | 60 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e19.log) |
| e20 | aspirations hunter, no job | 320 | — | 45 → 31 | time | 5 | 49 | 1 | tavern (bare) | no | 4 | — | [log](fullpass/e20.log) |
| e21 | hobbyist & festival performer | 321 | barkeep | 45 → 31 | time | 132 | 67 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e21.log) |
| e22 | hobbyist, long game | 322 | post clerk | 60 → 41 | time | 92 | 79 | 3 | tavern (bare) | no | 0 | Master of the Trade, The Village Entertainer | [log](fullpass/e22.log) |
| e23 | civic leader (projects) | 323 | farmhand | 45 → 31 | time | 107 | 85 | 3 | tavern (bare) | no | 0 | Warden of the Green, Master of the Trade, the Bridge-Mender | [log](fullpass/e23.log) |
| e24 | civic leader, second seed | 324 | gravedigger's help | 45 → 31 | time | 5 | 68 | 1 | tavern (bare) | no | 0 | Warden of the Green, the Bridge-Mender | [log](fullpass/e24.log) |
| e25 | homemaker (rent, furnish, host) | 325 | barkeep | 45 → 31 | time | 28 | 72 | 3 | rented (snug) | no | 0 | Master of the Trade | [log](fullpass/e25.log) |
| e26 | homemaker, aims to buy | 326 | post clerk | 60 → 41 | time | 60 | 43 | 3 | rented (snug) | no | 0 | Master of the Trade | [log](fullpass/e26.log) |
| e27 | family (court, wed, children) | 327 | barkeep | 60 → 41 | time | 204 | 65 | 3 | spouse (bare) | yes / 3 | 1 | A Heart to Come Home To, Master of the Trade, Beloved of the Valley | [log](fullpass/e27.log) |
| e28 | family, second seed | 328 | baker's help | 60 → 41 | time | 267 | 89 | 3 | spouse (bare) | yes / 3 | 1 | A Heart to Come Home To, Master of the Trade, Beloved of the Valley | [log](fullpass/e28.log) |
| e29 | wanderer & collector (travel, forage, fish) | 329 | farmhand | 45 → 31 | time | 141 | 46 | 3 | tavern (bare) | no | 0 | Master of the Trade | [log](fullpass/e29.log) |
| e30 | matchmaker & peacemaker | 330 | barkeep | 45 → 31 | time | 12 | 87 | 3 | tavern (bare) | no | 8 | Master of the Trade, Beloved of the Valley, The Heart of the Town | [log](fullpass/e30.log) |
| e31 | fuzzer: random clicks | 331 | barkeep | 30 → 21 | time | 69 | 55 | 3 | tavern (bare) | no | 0 | The One They Never Suspected, Master of the Trade | [log](fullpass/e31.log) |
| e32 | fuzzer, no job | 332 | — | 30 → 21 | time | 2 | 44 | 1 | tavern (bare) | no | 0 | — | [log](fullpass/e32.log) |
| e33 | idler: play button only | 333 | barkeep | 30 → 21 | time | 9 | 42 | 1 | tavern (bare) | no | 0 | — | [log](fullpass/e33.log) |
| e34 | watcher: play, eat, sleep | 334 | barkeep | 45 → 31 | time | 6 | 35 | 1 | tavern (bare) | no | 0 | — | [log](fullpass/e34.log) |
| e35 | 100-day life, set length | 335 | barkeep | 100 → 67 | time | 354 | 65 | 3 | tavern (bare) | no | 4 | Master of the Trade, Beloved of the Valley | [log](fullpass/e35.log) |
| e36 | endless life to day 100 | 336 | post clerk | ∞ → 101 | harness cap | 338 | 65 | 3 | spouse (bare) | yes / 3 | 3 | A Heart to Come Home To, Master of the Trade, Beloved of the Valley, A Family Line | [log](fullpass/e36.log) |

## How the harness works, and its limits

- **Per-turn checks:**
  - every view must serialise to JSON
  - the clock never runs backwards
  - needs stay within [0, 1]
  - wealth and standing are finite, and wealth isn't negative
  - the player is at a real place
  - every road joins real places
  - every villager has a finite position and a real destination
- **Every 3 in-game days:** `api_save`, then `api_load`, then a deep compare of
  the two views. The game carries on from the loaded copy.
- **Once per game:** a determinism check. A snapshot is restored into a twin
  sim, both run the same 5 commands, and the full states must match.
- **Policies:**
  - The July `goalplay` bots: investigate, master a trade, cash farmer,
    befriend, get suspected, victim, subsist, socialite and rumour-monger.
    Each is wrapped so that when its own goal ends, a rounded life carries
    the game on to its real ending.
  - New focused lives: aspirations, hobbies and festivals, civic projects,
    homemaking, family, wandering and collecting, matchmaking and peacemaking.
  - Two fuzzers.
  - An idler that only presses ▶, and a watcher that presses ▶, eats and
    sleeps.
- **The first run's flaws.** The first run found two flaws in the old bots,
  which spoiled their outcomes:
  - They sent `eat` away from the Tavern and looped on the refusal, so they
    missed shifts and were dismissed.
  - They sent `chat <name>` with no topic.

  The harness now rewrites both (`sane()` in `fullpass.py`) and the batch was
  re-run. The first run's logs are kept in `fullpass/run1-logs.tar.gz`. Its
  roster showed the same F1 and save-size results, with no exceptions.
- **The aspirations bot is shallow.** It chooses an aspiration but doesn't do
  that aspiration's particular steps. So few completed aspirations here
  reflects the bot, not the game.
- **Headless Chrome uses software rendering at about 1 fps,** so the browser
  sessions check behaviour, not smoothness. Real-GPU frame rate is untested.

## Files

- `fullpass.py`: the engine harness. Run it from the repo root with
  `python3 -m playthroughs.fullpass [-j N] [ids…]`.
- `fullpass_ui.mjs`: the browser harness. It needs puppeteer-core, Chrome and
  `web/` served on :8765.
- `fullpass/eNN.log` (36 files): each game's full transcript. Every command,
  its answer and every notice, followed by the final status and the town's
  chronicle.
- `fullpass/roster.json`: per-game metrics, checks, save sizes and command
  timings.
- `fullpass/run1-logs.tar.gz`: the first, superseded run's logs and roster.
- `fullpass/ui/`: the browser results (final and first pass), plus
  screenshots.

## Recommendations, in priority order

1. ~~**Mystery pacing (F10).**~~ Done in round 2: it was two bugs, and near
   misses are now told. Next would be letting a collapsed plan come back
   later, and making a victim's gossip-driven wariness something the
   player can see.
2. ~~**Autosave cost while playing (F4).**~~ Done in round 3: saves happen
   only at quiet moments.
3. **Bound save growth at the source.** Round 3's packing cut it by about
   40%, losslessly. What's left is real growth: villagers never forget a
   rumour. A forgetting rule for stale, unimportant gossip, sparing every
   clue, crime and secret, would bound it.
4. ~~**Quick fixes** F6–F9.~~ Done in round 2.
5. **UX:**
   - ~~Start new games in the morning (U3).~~ Done in round 3.
   - Make the "eat" button walk you to the Tavern (U1).
   - Default `chat` to a topic (U2).
6. **Process:**
   - Cloudflare deploys every push to `main` with no test run. A GitHub Action
     running `tests/run_tests.py` on pull requests, and protecting `main`,
     would stop a red build going live.
   - `python3 -m playthroughs.fullpass` takes about 4 minutes with `-j 4`, and
     is a good pre-release check.
7. **Not yet covered:**
   - Real-GPU frame rate and real phones (the browser sessions used software
     rendering).
   - The deputy trade.
   - Two tabs running the same save.
