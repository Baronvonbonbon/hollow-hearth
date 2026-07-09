"""
letters.py — friendly correspondence (phase 1.13)
=================================================
The warm, slow counterpart to `mail` (which is the post-clerk's lens and the
snoop's risk). Here folk WRITE TO YOU — a word of thanks for a kindness, a note
of condolence, small news, an invitation, or a confession they could never say
to your face. You read them, write back, and send CARE PACKAGES (your cooking or
a keepsake by post) — an async bond for the folk you rarely cross, and for
distant kin once travel exists.

The social hook: a letter can carry a LEAD — a confession names what its writer
knows, and on reading it that fact passes to you. The correspondence net is a
second, slower rumour net the sleuth can read.

PLAYER-ONLY: letters are written to the player and read by the player; daily()
reads NPC state to decide who writes, but only ever appends to the player's
mailbox — so the headless NPC stream is byte-identical. State on the sim,
snapshotted:
  sim.mailbox = [{"from","kind","text","tick","read","lead_lineage"}]
"""
from .core import first, clamp, clampi, day_of


def mailbox(sim):
    d = getattr(sim, "mailbox", None)
    if d is None:
        d = sim.mailbox = []
    return d


def unread(sim):
    return [m for m in mailbox(sim) if not m["read"]]


# ---- who writes, and why -------------------------------------------------
def _recent_kindness(sim, player):
    """A soul you lately helped or warmed — likely to send thanks."""
    ft = sim.tuning.life.friend_trust
    best = None
    for o in sim.residents:
        if not o.alive or o.is_player or sim._is_child(o):
            continue
        r = o.rel(player.rid)
        if r.trust >= ft and r.affinity >= 20:
            if best is None or r.affinity > best.rel(player.rid).affinity:
                best = o
    return best


def _confider(sim, player):
    """A trusting friend who holds an alarming or case-relevant fact — the source
    of a confession that carries a lead."""
    ft = sim.tuning.life.friend_trust
    for o in sim.residents:
        if not o.alive or o.is_player or sim._is_child(o):
            continue
        if o.rel(player.rid).trust < ft:
            continue
        for f in o.knows.values():
            if f.kind in ("clue", "sighting") and f.note and f.subject_rid >= 0:
                return o, f
    return None, None


def _compose(sim, player, o, kind, lead=None):
    lt = sim.tuning.letters
    fn = first(o)
    text = {
        "thanks": f"{fn} writes to thank you — a kindness of yours has stayed "
                  f"with them, and they wanted you to know it.",
        "condolence": f"{fn} sends their condolences, gently; grief is lighter "
                      f"shared, they write.",
        "news": f"{fn} writes with small news of the valley — a birth, a fair "
                f"day, the price of wheat — just to keep in touch.",
        "invitation": f"{fn} writes to ask you round — they would be glad of "
                      f"your company soon.",
        "confession": f"{fn} writes what they could not say aloud: "
                      f"“{lead.text() if lead else 'there is something you should know.'}”",
    }[kind]
    m = {"from": o.rid, "kind": kind, "text": text, "tick": sim.tick,
         "read": False, "lead_lineage": lead.lineage if lead else None}
    mailbox(sim).append(m)
    if len(sim.player_notices) < 12:
        sim.player_notices.append(f"A letter comes for you, from {fn}. (letters)")


def daily(sim):
    """Once in a while a well-disposed soul writes to you. Player-only — only the
    mailbox is touched, so the NPC stream is untouched."""
    player = next((r for r in sim.residents if r.is_player), None)
    if player is None or not player.alive or sim.player_jailed:
        return
    lt = sim.tuning.letters
    d = day_of(sim.tick)
    if d - getattr(sim, "_last_letter_day", -999) < lt.letter_spacing_days:
        return
    if len(unread(sim)) >= lt.inbox_cap:
        return
    rng = sim.stream("letters")
    if rng.random() >= lt.letter_chance:
        return
    # a rare confession carries a lead; else a warm note from a friend
    if rng.random() < lt.confession_chance:
        o, lead = _confider(sim, player)
        if o is not None:
            sim._last_letter_day = d
            _compose(sim, player, o, "confession", lead)
            return
    o = _recent_kindness(sim, player)
    if o is None:
        return
    sim._last_letter_day = d
    kind = rng.choice(["thanks", "news", "invitation"])
    _compose(sim, player, o, kind)


# ---- reading, replying, sending ------------------------------------------
def read_all(sim, player):
    """Read your unread post. A confession's lead passes into what you know."""
    box = unread(sim)
    if not box:
        return "no new letters. (folk write to those they're fond of)"
    from . import rumor
    lines = ["YOUR LETTERS"]
    for m in box:
        m["read"] = True
        o = sim.byid(m["from"])
        lines.append(f"  — {m['text']}")
        if m["lead_lineage"] and o is not None:
            f = o.knows.get(m["lead_lineage"])
            if f is not None and m["lead_lineage"] not in player.knows:
                rumor.receive(sim, player, f.copy())
                lines.append("    (you note what they've told you — it may bear "
                             "on the case.)")
    return "\n".join(lines)


def reply(sim, player, o):
    """Write back — an async warmth that deepens a bond without a meeting."""
    lt = sim.tuning.letters
    r = o.rel(player.rid)
    r.affinity = clampi(r.affinity + lt.reply_affinity)
    r.trust = clampi(r.trust + lt.reply_trust)
    from . import moods
    moods.remember(sim, o, "cheer", 0.3, f"a letter from {first(player)}")
    return f"you write back to {first(o)} — a page of your news and your regard."


def send_package(sim, player, o, item):
    """Send a care package — your cooking or a keepsake, by post. Warms a friend
    you needn't even see. Returns (msg, ok)."""
    from . import farm, keepsakes
    lt = sim.tuning.letters
    homemade = farm.have(sim, item)
    if homemade:
        farm.take_item(sim, item, 1)
        made, kind = f"{item} of your own making", "preserve"
    elif item in keepsakes.KINDS:
        if player.wealth < lt.package_price:
            return (f"a {item} to send would cost £{lt.package_price:g} — you "
                    f"haven't got it.", False)
        player.wealth -= lt.package_price
        made, kind = f"a {item}", item
    else:
        return (f"you've no '{item}' to send. (cook/craft something, or a "
                f"keepsake: " + "/".join(sorted(keepsakes.KINDS)) + ")", False)
    r = o.rel(player.rid)
    r.affinity = clampi(r.affinity + lt.package_affinity)
    r.trust = clampi(r.trust + lt.package_trust)
    keepsakes.bestow(sim, o, kind, from_rid=player.rid, handmade=homemade)
    return (f"you post {made} to {first(o)}. It will be a bright thing on their "
            f"doorstep — and they'll not forget who sent it.", True)


# ---- readout -------------------------------------------------------------
def letters_lines(sim, player):
    box = mailbox(sim)
    if not box:
        return ["No letters yet. Folk write to those they've come to trust."]
    lines = [f"YOUR CORRESPONDENCE  ({len(unread(sim))} unread of {len(box)})"]
    for m in box[-8:]:
        o = sim.byid(m["from"])
        mark = "•" if not m["read"] else " "
        lines.append(f" {mark} from {first(o) if o else 'someone'}: {m['text']}")
    return lines
