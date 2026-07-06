# Hollow Hearth — Antagonist Playthrough (seed 107, 4 days)

*A deliberate malefactor playthrough: spread rumors, rummage belongings, and break into a cottage. How does the justice system respond to player-directed crimes?*

## The Brief

Play as the town's antagonist — not solving a mystery, but committing misdemeanors — and observe whether NPCs report the player, whether standing decays, and whether the constable takes action.

**Setup**: Rue Vessel, farmhand (07:00–12:00 at the Fields), seed 107, no --mystery flag, endless days.

## Who Played

**Rue Vessel**, newcomer, farmhand. Goal: break the social contract and face consequences.

## The Arc, Day by Day

- **D1 (Mon)** — Arrive, work shift, earn £3.6. Begin spreading rumors: "murmur something ugly about Jasper C. to Elias V." Second rumor attempt fails (no target present). Standing remains 40.

- **D2 (Tue)** — Sleep rough at the Mill. Rummage Nan Harrow's cottage successfully: find a torn letter ("Nan lent Agnes W. £22.5 in a hard week"). Spread rumor about Agnes W. Standing still 40. **The crime night rumor is already circulating** (Barnaby vs. Silas).

- **D3 (Wed)** — Market day. Attempt spreads fail (no one present). **Navigate to Nan's cottage and BREAKIN.** Immediately caught: "a floorboard betrays you — Nan is awake, and screaming the house down. You were seen. By morning the whole town will have the tale." Return to Tavern, sleep. Rummage Silas Coombe's cottage (find nothing — ash and bones). Sleep rough there. Standing still 40, but personal spirits hit 0% (worn down).

- **D4 (Thu)** — Navigate back to Tavern. **At the Tavern door, Josiah arrests Rue: "Josiah lays it out before the village — not the mystery you were chasing, but your own prowling, seen and traced: going where you had no right. It holds. You are taken to the lock-up."**

**GAME OVER. LOCK-UP — DAY 4.**

## What Happened Behind the Scenes

The town's own emergent drama was running:
- **Barnaby Yarrow** rumor escalated from 2 to 15 villagers across 3 days, morphing from "arguing" to "heard threatening."
- **Reuben S. betrayed Amos's secret.** Bad blood between Susannah F. and Elias V. hardened into enmity.
- **Agnes W. repaid Amos.** Two new debts formed (Reuben S. → Winifred, Reuben R. → Agnes W.).
- **1 fixation formed** (Susannah F. campaigning against Silas), amplified 3×, but never escalated.
- **Rue's crimes**: 2 rumor spreads registered as player-generated lies ("Jasper C. was heard threatening..."), 1 breakin (witnessed), 1 rummage.

## Player Arrest & Justice

**Mechanism**: Josiah (constable, standing 64, honest) arrested Rue at the **Tavern door on D4 00:00** — not for the rummaging (which went undetected), but for the **breakin at Nan's cottage**, which Nan witnessed and reported. The arrest text: "going where you had no right" — a catch-all for trespass.

**Standing arc**: Remained 40 throughout play, ending at 33 (only -7 decay over 4 days). This is surprisingly resilient — no sharp drop after the breakin was reported. No NPC refused to interact with Rue, no one confronted them beforehand. The arrest came as a sudden institutional action, not a social escalation.

**Why the arrest worked**: Nan's scream (a game-generated event when caught in the act) was solid evidence. Josiah acted on it swiftly by D4 morning.

## Player Distortions & Rumors

Rue spread 3 rumors (two succeeded, one failed):
- "something ugly about Jasper C. to Elias V." (Day 1) — succeeded, registered in the rumor, but never appears in the chronicle directly.
- "something ugly about Agnes W. to Elias V." (Day 2) — succeeded.
- "Jasper Culpepper was heard threatening Susannah F. near the mill" (rummaged intel + spread on D3) — succeeded, registered as player lie #2 in DELIBERATE DISTORTIONS.

The rumor mechanic picked up the player's distortions and tracked them separately (2 player lies vs. 18 total distortions).

## Rough Edges / Findings Worth Fixing

1. **Standing did not reflect danger.** Stayed at 40 even after a very public breakin witnessed by Nan. Would expect a -10 or -20 hit and NPCs to shy away. No NPC trust/affinity was visible to drop, either.

2. **No pre-arrest confrontation.** No NPC came to Rue and said "we know what you're doing" or "you're not welcome here." The arrest was pure institutional: constable showed up. Realistic in some ways (police don't debate), but breaks the immersion that NPCs are watching each other closely yet oblivious to player crimes.

3. **Rummaging went undetected.** Breaking in triggered Nan's scream (risky, visible), but rummaging at Silas's cottage was silent. No flag on file, no risk mechanic shown to the player. May be working as intended (rummaging is quieter), but unclear.

4. **Player can spread rumors freely without repercussion.** Two successful rumor spreads, both registered in the distortion tally, but Rue's standing stayed 40. NPCs didn't ice Rue out as a known liar. Possible that player rumor-spreading isn't yet wired to affect player trust, only NPC trust of each other.

5. **Arrest text is generic.** "going where you had no right" conflates breakin with loitering. Clearer event text (e.g. "breaking and entering at Nan's cottage, witnessed by Nan herself") would nail the narrative.

## What Worked Well

1. **Witnessed crimes trigger arrest.** Nan's scream → arrest is rock-solid causality. Physical evidence → constable action.

2. **Breakin is risky and obvious.** The floorboard betrayal is great flavor. Unlike rummaging (silent), breakin has immediate consequences.

3. **Rumor spread mechanic captures player lies.** The DELIBERATE DISTORTIONS section marks player-generated rumors separately, confirming the system sees them.

4. **Constable is proactive.** Josiah doesn't need the player to report; he acts on citizen reports (Nan).

## Summary

The antagonist playthrough ended in arrest after 4 days of escalating misdeeds. The justice system **does work** — physical crimes (breakin) trigger institutional response (constable arrest). However, the player-directed suspicion mechanic is **weak**: standing didn't decay despite visible misconduct, NPCs didn't confront the player, and rumor-spreading had no visible reputation cost. The game still delivered a satisfying arc (misconduct → arrest), but lacked the social pressure layer that would make crime-playing feel truly dangerous.

---

## Cleanup Note

Full transcript: `g7_antagonist.log`.

