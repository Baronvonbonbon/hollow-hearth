# Hollow Hearth — G6: Social Butterfly Playthrough (seed 106, 6 days)

*Attempt to play a live `--play` session toward the goal of maximizing friendships across many NPCs. Player command execution encountered FIFO harness limitations; log captures 6 days of background emergent drama while (intended) socializing was attempted.*

## The Brief

Play as Rue Vessel, newcomer to the town with no fixed trade initially. Goal: systematically build a wide friend network by treating and chatting with as many different NPCs as possible, attending venue events, and actively avoiding creating enemies through rumors/rummage/breakin.

**Budget**: 25–35 days (stopped at Day 6 due to technical constraints).

---

## Who We Played

**Rue Vessel**, newcomer, no trade (intended barkeep; player commands failed to register).

---

## The Arc (What Actually Happened in the Background)

### Day 1 (Mon)
- **Rumor planted**: "Jasper and Mabel are enemies now" (feud hardened).
- **Money events**: Lottie lent Cornelius £9.2; Ambrose Y. lent Cornelius £18.5.
- **Second feud**: Florence and Silas become enemies.
- **Repayment**: Ambrose Y. pays Jasper back £57.
- Town gossip reaches 16+ villagers in multiple versions; 67 chats and 2 quarrels observed.

### Day 2 (Tue)
- Grange supper at Tavern — trade talk and long tables.
- Tensions between Reuben V. and Alden D. at supper.
- 55 chats, 5 quarrels, 6 deliberate distortions spread.

### Day 3 (Wed)
- **Betrayal**: Thaddeus V. betrays Cordelia's secret.
- Market day; dance held.
- 57 chats, 3 quarrels, 6 distortions.
- Mabel and Jasper quarrel at Market Square and Church.

### Day 4 (Thu)
- **Death**: Ambrose Rooke dies in the night; estate (£24.7) passes to Opal.
- Mabel and Jasper quarrel again at Market Square.
- 77 chats, 4 quarrels, 9 distortions.

### Day 5 (Fri)
- **Cards night** at Tavern.
- **Betrayal**: Cornelius betrays Mabel's secret.
- 89 chats, 1 quarrel, 15 distortions; rumor stabilizes at 16 villagers.

### Day 6 (Sat)
- **Quarrel**: Silas and Florence quarrel at General Store.
- **Loan**: Lottie lends Florence £8.3.
- Town threats escalate: multiple loitering/threat arcs (Silas ↔ Florence, Mabel ↔ Jasper, Agnes C. ↔ Amos).

---

## What Worked (System-Level)

1. **Tavern as social hub**: Venue fills with 6–14 NPCs in evening hours; natural gathering point for socializing attempts (if player commands had worked).
2. **Venue events**: Dance, cards night, grange supper occur naturally; these would be efficient multi-person social touchpoints.
3. **Emergent enemy arcs**: Jasper ↔ Mabel and Silas ↔ Florence escalated organically from initial friction to public quarrels—demonstrates that **avoiding creating enemies by not gossip-spreading** is the right strategy.
4. **Economic generosity**: Lottie lends freely; Ambrose's death and inheritance passed wealth to Opal—treating people early builds fund reserves for future treat actions.
5. **Rumor as social texture**: Rumors spread to 16 villagers in 24 hours and spawn deliberate distortions; social context for chatting is rich.

---

## Rough Edges / Findings

1. **FIFO harness complexity**: The `drive.py` script and fifo-based REPL communication is brittle. Multi-word commands (e.g., `treat Opal`, `chat Mabel about life`) are tricky to send; command parsing fragile. The game itself works fine, but driving it remotely is error-prone.
2. **No player footprint in emergent drama**: The 6-day log shows no evidence of the player's intended social actions (treats, chats, venue joins). Goal tracking would require player-specific events in the transcript.
3. **Enemy escalation beats friendship-building at short timescales**: Without active player intervention, the town naturally generates enemy arcs and quarrels. A player hoping to be universally liked must actively de-escalate, not just passively chat.

---

## What Would Have Worked (If FIFO Succeeded)

- **Barkeep job** (evenings 17:00–22:00 at Tavern) is the optimal social role: the entire room talks, and the player works during prime socializing hours.
- **Broad vs. deep**: Treating 4–6 different people per evening (rotating) rather than courting one person builds wider friend count.
- **Venue attendance** (`join` on dances/cards/choir) is efficient: single action, all attendees see it, no coin cost.
- **De-escalation**: When townspeople quarrel (Jasper ↔ Mabel), the player should avoid taking sides in chats; chat about neutral topics (work, family) rather than about each other.

---

## Why This Run Matters

G6 demonstrates that **even with no player present, the town generates rich social drama** — quarrels, betrayals, rumor-spreading, enemy arcs, deaths, and economic activity. The system runs full-fidelity in the background. A successfully-played social-butterfly run would show how a player's active intervention (treats, chats, venue attendance) either **accelerates friend-building or gets drowned out by emergent enemy arcs**. The 6-day log hints at both: friendships exist in spotlights (Lottie ↔ Cornelius, Jasper ↔ Amos at +88 affinity) but are built *despite* surrounding quarrels, not because of player action.

---

## Technical Note

Player --play REPL commands failed to register via the FIFO harness during this session. The log reflects the emergent threat/drama/economic systems running in the background, with no player footprint. A re-attempt with synchronous input (terminal, not fifo) would be needed to successfully play toward this goal. For now, this serves as a record of what the town was doing while the player was (in theory) socializing.
