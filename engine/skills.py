"""
skills.py — practice-based skills (phase 1.8)
=============================================
Beyond the per-job rank (mastery.py), the player builds SKILLS by doing: every
crop tended, fish landed, dish cooked, and kindness done trains the hand a
little, and higher levels pay off — fuller harvests, tastier food, rarer catches,
warmth that lands harder. Six skills span the cozy pillars and the social spine.

PLAYER-ONLY (XP is granted from REPL verbs, perks read in REPL verbs), so the
headless NPC stream is untouched. State on the sim, snapshotted:
  sim.player_skills = {skill: xp}      (xp -> level via the curve)
"""
SKILLS = ("farming", "cooking", "crafting", "fishing", "foraging", "social")

PERK = {
    "farming":  "fuller harvests, and your garden feeds you better",
    "cooking":  "your cooking nourishes more",
    "crafting": "a chance of a finer piece",
    "fishing":  "a better eye for a rare fish",
    "foraging": "a better eye for what's new in the hedgerows",
    "social":   "your warmth lands the harder",
}


def level(sim, skill):
    st = sim.tuning.skills
    xp = sim.player_skills.get(skill, 0.0)
    return min(st.max_level, 1 + int(xp // st.xp_per_level))


def mult(sim, skill):
    """The perk multiplier for a skill — 1.0 at level 1, rising with level."""
    return 1.0 + sim.tuning.skills.perk_per_level * (level(sim, skill) - 1)


def prefer_new_chance(sim, skill):
    """How likely a higher-skill forage/fish turns up something UNFOUND — so
    levelling speeds the catalogue toward completion."""
    return min(0.9, (level(sim, skill) - 1) * sim.tuning.skills.new_bias)


def grant(sim, skill, player):
    """Train a skill by use; announce a level-up. Returns the new level."""
    st = sim.tuning.skills
    before = level(sim, skill)
    sim.player_skills[skill] = sim.player_skills.get(skill, 0.0) + st.xp_per_use
    after = level(sim, skill)
    if after > before and len(sim.player_notices) < 12:
        sim.player_notices.append(
            f"✦ your {skill} is now level {after} — {PERK[skill]}.")
    return after


def skills_lines(sim):
    st = sim.tuning.skills
    lines = ["SKILLS  (they grow with the doing)"]
    for s in SKILLS:
        lv = level(sim, s)
        xp = sim.player_skills.get(s, 0.0)
        into = int(xp % st.xp_per_level)
        bar = "▰" * lv + "▱" * (st.max_level - lv)
        tail = f"  {into}/{st.xp_per_level} to next" if lv < st.max_level \
            else "  (mastered)"
        lines.append(f"  {s:<9} {bar} lvl {lv}{tail}")
    return lines
