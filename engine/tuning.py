#!/usr/bin/env python3
"""
Hollow Hearth — tuning dials
============================
Every behavioural constant in the simulation, named, grouped, documented.
Modules read these off `sim.tuning`; behavioural literals do not belong in
code. Override any dial from the CLI:

    python3 sim.py 42 6 --set rumor.mutation_chance=0.3 --set goals.base_weight=2.0

`--dials` prints every dial with its current value and exits.
"""

from dataclasses import dataclass, field, fields, is_dataclass


@dataclass
class NeedsTuning:
    energy_decay: float = 0.010        # per tick
    hunger_decay: float = 0.012
    fun_decay: float = 0.009
    social_decay: float = 0.008
    sleep_recovery: float = 0.075
    eat_recovery: float = 0.11
    relax_recovery: float = 0.05
    illness_energy_drain: float = 0.02
    meet_social_boost: float = 0.16    # social need gained per interaction


@dataclass
class AITuning:
    sleep_weight: float = 1.2
    sleep_night_bonus: float = 1.5
    sleep_day_penalty: float = 0.5
    eat_weight: float = 1.1
    mealtime_bonus: float = 0.5
    tavern_meal_penalty: float = 0.2
    work_weight: float = 1.6
    diligent_bonus: float = 0.5
    lazy_penalty: float = 0.6
    social_weight: float = 1.1
    sociable_bonus: float = 0.5
    solitary_penalty: float = 0.7
    gossipy_bonus: float = 0.3
    worship_bonus: float = 1.0
    relax_weight: float = 1.0
    lazy_relax_bonus: float = 0.3
    rest_ill_weight: float = 2.0
    travel_cost: float = 0.06          # score penalty per travel tick
    decision_noise: float = 0.2        # uniform jitter on the final pick


@dataclass
class InteractionTuning:
    base_chance: float = 0.5           # co-located pair actually interacts
    sociable_bonus: float = 0.15
    solitary_penalty: float = 0.2
    storm_penalty: float = 0.2
    pair_cooldown_hours: int = 2
    sighting_cap: int = 80             # per-resident sighting memory
    sighting_dedupe_hours: int = 1     # re-log same person+place only after this


@dataclass
class VerbTuning:
    insult_hostile: float = 1.6
    insult_hot_tempered: float = 1.2
    reconcile_base: float = 0.25
    flirt_attracted: float = 1.4
    flirt_partnered: float = 0.6
    flirt_kindle: float = 0.8
    kindle_affinity_min: float = 18
    confide_base: float = 0.7
    confide_trust_min: float = 35
    confide_affinity_min: float = 20
    confide_secret_chance: float = 0.5
    gossip_base: float = 1.1
    chat_fond_bonus: float = 0.8
    fond_affinity_min: float = 25
    serve_base: float = 1.3
    treat_base: float = 5.0
    teach_base: float = 1.5
    help_base: float = 0.9
    loud_insult_mult: float = 1.3
    private_intimacy_mult: float = 1.4
    quarrel_escalate_hot: float = 0.5
    quarrel_escalate_base: float = 0.2


@dataclass
class BondTuning:
    feud_threshold: float = -45        # affinity at which a bond hardens to enemy
    close_friend_affinity: float = 55
    close_friend_trust: float = 40
    friend_affinity: float = 22
    enemy_affinity: float = -40
    rival_affinity: float = -15
    courting_attraction: float = 45
    courting_affinity: float = 30
    marriage_affinity: float = 62
    marriage_trust: float = 50
    marriage_chance: float = 0.06      # per qualifying interaction
    suitor_max: int = 2                # 1.4f: concurrent courtships a heart can
                                       # hold — 2 lets two suitors vie for one
                                       # person (a triangle); 1 = classic, no rivalry


@dataclass
class RumorTuning:
    mutation_chance: float = 0.5       # organic drift per retelling
    fidelity_decay_mutated: float = 0.76
    fidelity_decay_intact: float = 0.92
    tellable_juiciness: float = 0.45
    base_willingness: float = 0.14
    juiciness_factor: float = 0.3
    gossipy_bonus: float = 0.3
    secretive_penalty: float = 0.4
    friend_bonus: float = 0.15
    friend_affinity_min: float = 30
    foe_penalty: float = 0.25
    foe_affinity_max: float = -20
    secret_guard_factor: float = 0.06  # confided secrets are this hard to leak
    secret_leak_mult: float = 4.0      # ... unless gossipy/cunning
    adopt_drama_chance: float = 0.55   # a juicier version displaces the held one
    adopt_fidelity_margin: float = 0.15
    adopt_fidelity_chance: float = 0.5
    adopt_anyway_chance: float = 0.2
    about_self_mult: float = 0.6       # willingness to tell someone a rumor about THEM
    time_garble_chance: float = 0.5    # a mutated 'when' also corrupts day/phase
    reject_trust_hit: float = 3.0      # teller trust lost when caught contradicting
    ask_willing_bonus: float = 0.25    # a direct question loosens tongues
    ask_leak_chance: float = 0.3       # ...but word gets back to the subject


@dataclass
class DeceptionTuning:
    """Motivated lying: agents distort facts on purpose at share time."""
    truthful_base: float = 1.0
    honest_bonus: float = 1.2          # honest trait: extra weight on the truth
    honest_lie_mult: float = 0.25      # honest trait: lie modes crushed by this
    cunning_lie_mult: float = 2.0
    soften_close: float = 1.5          # subject is self / kin / friend -> downplay
    soften_affinity_min: float = 40
    smear_hostile: float = 1.5         # subject is enemy/rival -> escalate
    smear_affinity_max: float = -25
    smear_hot_bonus: float = 0.4
    deflect_self: float = 2.5          # fact implicates me -> swap the subject
    deflect_drama_min: int = 3
    frame_dislike_max: float = -20     # frame-targets drawn from those disliked below
    fabricate_alibi_chance: float = 0.25  # covert-goal holders seed a false alibi/day


@dataclass
class ReactionTuning:
    """What happens when someone hears a rumor about themselves."""
    react_drama_min: int = 2           # milder talk than this is shrugged off
    distress: float = 0.25             # needs hit scaled by severity
    misattribute_chance: float = 0.35  # blame the wrong spreader
    confront_affinity_hit: float = 18
    confront_trust_hit: float = 22
    deny_chance: float = 0.6           # non-bold subjects publicly deny
    rep_pressure_factor: float = 1.2   # negative-rumor penetration -> standing loss
    rep_cap: float = 25.0
    rep_notice_threshold: float = 10.0 # chronicle when someone's name turns this sour


@dataclass
class SuspicionTuning:
    tail_places_min: int = 3           # distinct odd places = a tail detected
    tail_window_hours: int = 30
    tail_gain: float = 0.3
    rumor_spike: float = 0.2           # hearing your secret is out
    confront_spike: float = 0.25
    daily_decay: float = 0.15
    guarded_threshold: float = 0.3     # start clamming up
    guard_share_mult: float = 0.6
    perturb_threshold: float = 0.5     # start breaking routine
    abort_chance: float = 0.65         # skip a covert step tonight when watched
    urgency_override: float = 1.3      # act anyway when urgency > suspicion x this
    counter_threshold: float = 0.7     # start spreading disinformation about self
    counter_disinfo_chance: float = 0.3
    watch_facts_min: int = 2           # dramatic facts about X before someone watches X
    watch_drama_min: int = 3
    alarm_juiciness: float = 0.7       # ...or facts at least this juicy
    watch_weight: float = 1.2
    constable_watch_bonus: float = 0.8
    night_watch_bonus: float = 1.8     # a suspect abroad after dark is worth losing sleep over
    vigilant_mult: float = 2.5         # --prevent: the investigator's zeal
    warn_facts_min: int = 2            # facts linking C to V before V gets warned
    base_vigilance: float = 0.15       # chance/day an alarmed busybody commits to a vigil
    constable_vigilance: float = 0.5   # the constable is paid to be nosy


@dataclass
class GoalTuning:
    base_weight: float = 1.4           # goal score = base_weight x urgency
    start_urgency: float = 0.5
    urgency_ramp: float = 0.25         # per day
    max_goals: int = 2
    dark_start_day: int = 2            # the plot won't begin before this day
    covert_hour_start: int = 20        # covert steps want the dark
    step_patience_ticks: int = 8       # loiter this long for preconditions
    max_attempts: int = 8              # then the plan collapses
    court_successes: int = 3
    tryst_successes: int = 2
    victim_wary_facts: int = 2         # rumors that make the victim refuse the lure
    lure_attempts_notice: int = 2      # failed lures before the victim smells a rat
    tryst_chance: float = 0.5          # worldgen odds of a secret-affair pair
    winback_chance: float = 0.5
    humiliate_chance: float = 0.6
    plot_window_days: int = 6          # endless mode: a dark plan's shelf life


@dataclass
class PlotsTuning:
    """The mundane-to-lethal plot ladder and its escalations."""
    campaign_chance: float = 0.4       # worldgen odds of a tier-0 rumor campaign
    blackmail_chance: float = 0.4      # worldgen odds of a tier-1 blackmail (needs a secret)
    sabotage_chance: float = 0.3       # worldgen odds of a tier-2 sabotage plot
    smear_successes: int = 3           # lies planted before a campaign feels done
    blackmail_payment: float = 12.0    # extracted per collection
    blackmail_collections: int = 3
    sabotage_damage: float = 25.0      # wealth torn out of the victim's trade
    max_dark_per_person: int = 1
    escalate_betrayal: float = 0.5     # betrayed + fierce -> rumor campaign
    escalate_humiliation: float = 0.5  # humiliated + cunning/fierce -> sabotage
    escalate_blackmail: float = 0.6    # bled dry -> harm the blackmailer
    desperation_wealth: float = 15.0   # 'bled dry' threshold


@dataclass
class PlayerTuning:
    talk_ticks: int = 3
    ask_ticks: int = 3
    search_ticks: int = 6
    follow_hours: int = 3
    warn_trust_min: float = 10.0       # they must think something of you to listen
    warn_standing_min: float = 55.0    # ...or you must be somebody (a newcomer isn't)
    slander_rep_hit: float = 12.0      # wrong public accusation: your name suffers
    slander_affinity_hit: float = 25.0 # ...and the accused hates you
    alerted_suspicion: float = 0.35    # the real culprit hears an accusation flew
    accuse_convict_min: int = 2        # supported claims to make a conviction stick
    accuse_prevent_min: int = 1        # ...and to set a watch that prevents the deed
    report_suspicion_nudge: float = 0.12   # fresh facts to the law put wind up the named
    # --- phase 1.1a: your life is your investigative kit ---
    friend_tip_chance: float = 0.34    # chance/day a trusting friend volunteers a lead
    friend_levels_min: float = 25.0    # trust at which a friend tells you straight
    vouch_standing_min: float = 45.0   # standing (or a friend's word) that lowers
                                       # the bar for the law to act on your report
    # --- phase 1.2b: corroboration ---
    high_reliability: float = 0.85     # a single clue this solid stands alone,
                                       # even for a claim that needs corroboration
    corroboration_min: int = 2         # independent clues a soft claim needs


@dataclass
class SpatialTuning:
    """The road network and what the eye can reach."""
    sight_radius: float = 2.4          # you notice passers-by this far off
    hail_radius: float = 1.6           # close enough to stop someone for a word
    hail_pause_ticks: int = 2          # a hailed traveller pauses this long


@dataclass
class LifeTuning:
    """The player's survival-lite pressures (needs, money, lodging, work)."""
    energy_decay_mult: float = 0.7     # player decay vs the NPC baseline
    hunger_decay_mult: float = 0.55    # ~two meals a day keeps you fed
    sleep_recovery: float = 0.09       # per tick, in your own bed
    rough_sleep_mult: float = 0.5      # recovery multiplier sleeping rough
    meal_recovery: float = 0.5         # a sit-down meal restores this much hunger
    meal_price: float = 1.5
    scraps_recovery: float = 0.2       # eating on no money: scraps and charity
    garble_energy: float = 0.25        # below this, what you witness can garble
    garble_hunger: float = 0.2
    garble_chance: float = 0.5
    collapse_floor: float = 0.02       # energy at which you drop where you stand
    collapse_hours: int = 6
    rent: float = 8.0                  # due to the tavern keeper
    rent_period_days: int = 7
    # arrears must never become a permanent trap (playtest finding): rent can be
    # paid down a little at a time, and once the debt runs past this the keeper
    # writes it off and lets the room for good — you owe nothing, but the town
    # knows you skipped it, and a cottage is the only roof left to seek.
    arrears_writeoff: float = 30.0     # debt at which the keeper gives up & evicts
    arrears_standing_hit: float = 4.0  # the mark on your name for skipping the debt
    wage_per_hour: float = 1.2
    missed_shift_limit: int = 3        # consecutive missed workdays -> dismissed
                                       # (rank absorbs one round: demoted first)
    rehire_days: int = 7               # days before a dismissed trade will re-hire
    # the survival floor (playtest finding E): no one starves in the gutter for
    # want of a formal post. Day-labour is always there for a pittance, and the
    # parish keeps the destitute off the ground.
    day_labor_wage: float = 0.6        # per hour — about half a real trade
    day_labor_hours: int = 4           # a stint of odd work
    parish_relief: float = 5.0         # a charitable handout to the destitute
    parish_wealth_max: float = 4.0     # ...only when truly down to nothing
    parish_period_days: int = 4        # ...and no oftener than this
    treat_price: float = 2.0           # standing someone a drink
    treat_affinity: float = 6.0
    treat_trust: float = 4.0
    chat_affinity: float = 3.0
    chat_trust: float = 2.0
    chat_cooldown_hours: int = 20      # same person+topic: diminishing returns
    friend_trust: float = 25.0         # trust tier gating deeper chat topics
    confidant_trust: float = 55.0
    sore_topic_hit: float = 4.0        # prying past your tier costs affinity
    barkeep_overhear: float = 0.5      # chance/working hour of a rumor pull
    clerk_letter_chance: float = 0.4   # chance/working hour of a letter glimpse
    clerk_case_mail_chance: float = 0.25   # chance/shift the case letter surfaces
    farmhand_sight_radius: float = 6.0 # working the open fields, you see the lanes
    crowd_company: float = 0.002       # fun/social eased by anyone else nearby
                                        # (not just a spouse) — "among folk"


@dataclass
class PacingTuning:
    """The three-act arc: cozy life -> tension -> the mystery. Acts advance
    on ATTACHMENT (friend-tier ties), with fallback days so an unengaged
    run still progresses. Enabled for --play; --classic opts out."""
    acts_enabled: bool = False         # set by the CLI for --play runs
    act2_friends_min: int = 2          # friend-tier ties to open act 2...
    act2_day_min: int = 3              # ...but never before this day
    act2_day_max: int = 7              # ...and never later than this
    act3_friends_min: int = 3
    act3_day_min: int = 6
    act3_day_max: int = 12
    cast_player_weight: float = 30.0   # act-3 recast: pull toward known faces
    classic_casting: bool = False      # --classic-casting: warmth-blind cast
                                       # (reproduces pre-1.1b for regression)
    notice_kinds: str = "event,death,marriage,feud,sabotage,betrayal,reconcile,theft,poisoning,flight,arrival"


@dataclass
class FavorsTuning:
    """NPCs ask the player for help; helping is the trust ladder with content."""
    request_chance: float = 0.35       # per day, town-wide
    loan_min: float = 4.0
    loan_max: float = 12.0
    deadline_days: int = 3
    fulfil_affinity: float = 10.0
    fulfil_trust: float = 12.0
    lapse_affinity: float = 8.0        # asking and being ignored stings
    deliver_target_affinity: float = 5.0


@dataclass
class HomesTuning:
    """A home of your own: the dwelling ladder, comfort, the garden — and
    the risk of being burgled once you're worth robbing."""
    cottage_rent: float = 12.0
    cottage_price: float = 120.0
    furnish_price: float = 15.0
    furnish_max: int = 3
    furnish_sleep_bonus: float = 0.012  # per comfort level, per sleeping tick
    garden_plant_price: float = 2.0
    garden_grow_days: int = 4
    garden_tend_days: int = 2           # untended longer than this: withers
    burglary_chance: float = 0.08       # per day, once you're worth it
    burglary_wealth_min: float = 40.0
    burglary_loss: float = 12.0
    burglary_trace_chance: float = 0.5  # a neighbour glimpsed who did it


@dataclass
class MasteryTuning:
    """Tenure ranks per trade; rank 3 is quietly an investigation lens."""
    rank2_shifts: int = 5
    rank3_shifts: int = 12
    rank_wage_mult: float = 0.35        # wage bonus per rank above 1
    rank_perk_mult: float = 0.5         # perk-chance bonus per rank above 1
    deputy_trust_min: float = 20.0      # the constable must think well of you
    deputy_standing_min: float = 55.0   # ...or the town must
    books_fact_chance: float = 0.5      # rank-3 barkeep: the tavern's books


@dataclass
class CalendarTuning:
    season_days: int = 14
    festival_period_days: int = 10      # a feast every N days
    festival_start_hour: int = 12
    festival_hours: int = 6
    festival_social_pull: float = 2.2   # the whole town heads for the square
    revel_pull_bonus: float = 1.0       # 1.9: extra pull once the revel's revived
    winter_storm_bonus: float = 0.25


@dataclass
class RomanceTuning:
    """The player may court, and marry, and make a household."""
    court_attraction_gain: float = 7.0
    court_min_affinity: float = 15.0    # they must at least like you
    propose_attraction: float = 55.0
    propose_affinity: float = 45.0
    spouse_company: float = 0.004       # fun/social per tick together


@dataclass
class SkillsTuning:
    """Practice-based skills (phase 1.8) — grow with the doing."""
    xp_per_use: float = 1.0
    xp_per_level: int = 6               # uses to gain a level
    max_level: int = 5
    perk_per_level: float = 0.12        # +12% per level to the fitting reward
    new_bias: float = 0.18              # per level, odds a forage/fish is unfound


@dataclass
class CollectTuning:
    """The collection pillar (phase 1.7) — foraging, fishing, relics."""
    forage_hours: int = 2
    fish_hours: int = 3
    search_relic_chance: float = 0.4    # a fruitless search of old ground may
                                        # still turn up a relic
    donate_standing: float = 3.0        # giving to the cabinet earns regard


@dataclass
class HobbiesTuning:
    """Expressive hobbies & performance (phase 1.14). Player-only → byte-identical
    headless. XP rides the 1.8 skill curve (SkillsTuning)."""
    perform_hours: int = 2
    base_lift: float = 0.3             # a room's spirits-lift at level 1
    lift_per_level: float = 0.08
    affinity: float = 3.0              # how each listener warms to you
    standing_base: float = 1.0
    standing_per_head: float = 0.8     # standing per soul in the audience
    head_cap: int = 6                  # ...counted up to here
    venue_bonus: float = 0.15          # performing at any live gathering
    venue_match_bonus: float = 0.35    # ...at the gathering that suits the turn
    festival_bonus: float = 0.4        # ...amid a festival in the square
    carve_level: int = 3               # whittling yields a keepsake from here up
    encore_cooldown_hours: int = 8     # a room soon tires of an encore...
    encore_floor: float = 0.2          # ...and a too-soon repeat earns little standing


@dataclass
class NotorietyTuning:
    """Heat & the villain's win (phase 1.18). Player-only → byte-identical
    headless (heat rises only from the player's REPL verbs; daily() no-ops with
    no player)."""
    spread_heat: float = 12.0          # whisper an ugly lie
    rummage_heat: float = 6.0          # go through a midden
    mail_heat: float = 8.0             # read another's post
    breakin_heat: float = 18.0         # break into a cottage
    cool_per_day: float = 3.0          # a quiet day lets the talk die down
    clean_band: float = 20.0           # 'the talk is nothing' — under 'whispered'
    respect_min: float = 45.0          # standing to pass for a pillar while doing it


@dataclass
class SocialTuning:
    """Friendship tiers, matchmaking & overtures (phase 1.17). Player-only →
    byte-identical headless (daily() returns before RNG when no player exists)."""
    milestone_reputation: float = 2.0   # a rung earned lifts your standing a little
    milestone_cheer: float = 0.3
    # matchmaking
    match_min_affinity: float = -5.0    # below this, no spark to fan
    match_base: float = 0.35
    match_per_skill: float = 0.06       # your social hand improves the odds
    match_attraction: float = 30.0      # the spark you seed
    match_affinity: float = 10.0
    match_reputation: float = 4.0
    # overtures (the town reaches out first)
    overture_chance: float = 0.3        # daily odds a friend makes the first move
    overture_spacing_days: int = 2
    overture_affinity: float = 4.0
    overture_trust: float = 3.0
    overture_heat_floor: float = 60.0   # notoriety at which overtures dry up (1.18)


@dataclass
class BackgroundTuning:
    """Character creation & background (phase 1.16). Player-only → byte-identical
    headless (create() is never called there). Seeds the background's thread."""
    grief_intensity: float = 0.4       # 'A Fresh Start' — the loss you carry
    shadow_intensity: float = 0.35     # 'A Long Shadow' — the debt at your back
    seek_affinity: float = 18.0        # 'Looking for Someone' — the sought kin
    seek_trust: float = 12.0
    flame_attraction: float = 40.0     # 'An Old Flame' — the face you never got over
    flame_affinity: float = 15.0
    watch_trust: float = 15.0          # 'Sent Ahead' — the law's ear, warmed to you


@dataclass
class TravelTuning:
    """Travel & neighbouring places (phase 1.15). Player-only → byte-identical
    headless (no hook runs headless; a trip just advances the ordinary sim)."""
    trip_spacing_days: int = 2          # rest between journeys — trade wants minding
    market_premium: float = 1.35        # wares fetch this much of home value abroad
    rested_to: float = 0.7              # a bed on the road brings energy up to here
    fed_to: float = 0.6                 # ...and board, hunger
    trip_lift: float = 0.2              # a change of scene lifts fun/social
    fair_lift: float = 0.35             # ...the fair most of all
    fair_perform_level: int = 3         # a hand this skilled earns standing at the fair
    fair_standing_base: float = 2.0
    fair_standing_per_level: float = 1.0
    memento_comfort_chance: float = 0.3  # odds a memento is a comfort for the house
    newcomer_chance: float = 0.15       # odds a trip brings a settler home (immigration)


@dataclass
class CompanionsTuning:
    """An animal companion (phase 1.13). Player-only → byte-identical headless."""
    adopt_affection: float = 0.3
    feed_affection: float = 0.08
    walk_affection: float = 0.12
    walk_hours: int = 1
    content_affection: float = 0.5     # above this, a daily comfort at home
    company_cheer: float = 0.25
    company_social: float = 0.06
    neglect_decay: float = 0.15        # affection lost a day when neglected
    stray_days: int = 4                # days unfed at 0 affection before it drifts off
    cat_find_chance: float = 0.35      # odds a walk turns up a token
    cat_relic_chance: float = 0.4      # of those, odds it's a catalogue relic


@dataclass
class LettersTuning:
    """Friendly correspondence (phase 1.13). Player-only → byte-identical."""
    letter_chance: float = 0.25        # daily odds a friend writes
    letter_spacing_days: int = 3
    inbox_cap: int = 6                 # unread letters that pile up before folk pause
    confession_chance: float = 0.2     # of letters, odds it carries a lead
    reply_affinity: float = 5.0
    reply_trust: float = 4.0
    package_affinity: float = 9.0
    package_trust: float = 6.0
    package_price: float = 6.0


@dataclass
class UncannyTuning:
    """Folklore & the uncanny (phase 1.12). The FOLKLORE set (learning/laying
    legends) is player-only. The uncanny ENGINE layer is DEFAULT OFF — both
    superstition and haunt_chance at 0 → a classic town is byte-identical; dial
    them up for the gothic register."""
    lay_standing: float = 5.0           # regard for laying a cold case to rest
    elder_age: int = 58                 # who's old enough to tell the old tales
    # --- the uncanny engine layer (OFF by default) ---
    superstition: float = 0.0           # >0: the timid/devout shun lonely ground
    haunt_chance: float = 0.0           # >0: daily odds an omen manifests
    moon_days: int = 28                 # the lunar cycle
    dark_nights: int = 2                # nights per cycle counted as the dark moon
    unquiet_days: int = 21              # how long fresh ground stays troubled


@dataclass
class LegacyTuning:
    """Generational legacy (phase 1.11) — children, parenting, the family line,
    and the heir hand-off. All player-driven → byte-identical headless."""
    child_spacing_days: int = 10        # between welcoming the player's children
    adopt_age_min: int = 5              # a taken-in child comes already part-grown
    adopt_age_max: int = 11
    teach_bond: int = 2                 # upbringing bond a lesson builds
    teach_affinity: float = 5.0         # ...and how the child warms to you
    play_bond: int = 3
    play_affinity: float = 6.0
    bond_cap: int = 30
    status_per_upbringing: float = 0.8  # a grown child's standing per upbringing pt
    upbringing_status_cap: float = 20.0
    well_raised_min: int = 8            # upbringing quality that reads as "happy"
    # the family line
    renown_per_child: float = 2.0
    renown_per_title: float = 4.0
    renown_per_civic: float = 3.0
    carry_fraction: float = 0.6         # of a life's renown banked into the line
    status_per_renown: float = 0.25     # heir's standing bump per carried renown
    heir_status_cap: float = 25.0
    heir_skill_levels: int = 2          # head-start levels in each gifted skill


@dataclass
class DecorTuning:
    """Home & decoration depth (phase 1.10) — item-level furnishing, styles,
    rooms, and a home that reads socially. All player-driven → byte-identical
    headless (there is no NPC home to furnish)."""
    rest_per_tier: float = 0.006        # sleep recovery a handsome home adds/tier
    home_cheer: float = 0.05            # morning spirits-lift per aesthetic tier
    # hosting a gathering
    host_cooldown_days: int = 4
    host_hours: int = 3
    max_guests: int = 5
    guest_cheer_base: float = 0.3       # a guest's warm memory of the evening
    guest_cheer_per_tier: float = 0.15  # ...more in a handsomer home
    guest_affinity: float = 4.0         # and they warm to you
    host_reputation_base: float = 2.0   # standing for hosting
    host_reputation_per_tier: float = 2.0


@dataclass
class CivicTuning:
    """Civic projects & festival depth (phase 1.9). All player-driven — a
    finished work cools the threat weather (sim.civic_calm), which is 0.0
    headless, so the NPC stream is byte-identical."""
    contribute_base: float = 3.0        # effort a lone shift of labour adds
    helper_effort: float = 1.2          # ...per well-disposed soul who pitches in
    blocker_drag: float = 1.5           # ...docked per feud that drags its feet
    min_gain: float = 1.0               # a shift always moves the needle a little
    contribute_hours: int = 3
    contribute_reputation: float = 1.0  # standing for the doing
    complete_reputation: float = 6.0    # ...and more for the finishing
    calm_mult: float = 1.0              # scale on a project's threat-cooling
    watch_friends_needed: int = 3       # a neighbours' watch takes real trust
    # festival depth
    compete_reputation: float = 4.0     # winning the seasonal contest
    compete_hours: int = 2


@dataclass
class AspireTuning:
    """Aspirations — soft-goal tracks (phase 1.6). Warm payoffs, never a fail."""
    milestone_reputation: float = 2.0   # a step earns a little standing
    complete_reputation: float = 6.0    # ...a whole track, more
    milestone_cheer: float = 0.3        # and a warm memory
    complete_cheer: float = 0.7
    npc_nudge: float = 0.4              # 1.6b: how hard an NPC's life-ambition
                                       # amplifies its fitting social urge (0=off)


@dataclass
class WarmthTuning:
    """Player kindnesses that mend and deepen bonds (1.5) — comfort, care,
    amends, reconciliation, hospitality, and public good words. All player-only,
    so the headless NPC stream is untouched."""
    cooldown_hours: int = 6             # per-person, for the repair verbs
    cheer_memory: float = 0.5           # intensity of the warm memory laid down
    # diminishing returns: the same gesture to the same soul, too soon, lands
    # softer — so spamming one kindness can't stand in for a rounded warmth.
    repeat_floor: float = 0.3           # a spammed kindness keeps this fraction
    repeat_recover_hours: int = 48      # ...and fully recovers over this long
    # A — comfort & care
    console_affinity: float = 6.0
    console_trust: float = 5.0
    console_soothe: float = 0.5         # factor on their gloom/fear/anger memories
    tend_affinity: float = 9.0
    tend_trust: float = 9.0
    tend_recover_chance: float = 0.4    # a layman's care is no sure cure
    # B — repair & reconciliation
    apologize_affinity: float = 8.0
    apologize_trust: float = 5.0
    apologize_grievance_drain: float = 0.5
    reconcile_chance: float = 0.5
    reconcile_affinity: float = 14.0
    reconcile_grievance_drain: float = 0.5
    # C — hospitality & sharing
    invite_affinity: float = 6.0
    invite_fun: float = 0.15
    share_affinity: float = 10.0
    # D — public affirmation
    praise_reputation: float = 4.0
    praise_affinity: float = 6.0
    defend_reputation: float = 6.0
    defend_affinity: float = 8.0


@dataclass
class FamilyTuning:
    """Births, paternity, and the next generation (phase 1.4d/E)."""
    adult_age: int = 16                 # below this, a child — out of adult life
    fertile_min: int = 18
    fertile_max: int = 44
    birth_chance: float = 0.025         # daily, per fertile married couple
    household_cap: int = 3              # children one couple will have
    child_ratio_cap: float = 0.6        # town-wide: kids <= this * adults
    paternity_affair_chance: float = 0.5  # a child of an affair may be the lover's
    paternity_secret_juiciness: float = 0.95
    # --- aging & the ongoing mortality curve (fires only at season boundaries,
    # so short runs stay byte-identical) ---
    aging_period_days: int = 14         # everyone ages a year each season
    sicken_age: int = 60                # below this, age brings no illness
    sicken_per_year: float = 0.03       # yearly illness odds scale past sicken_age
    recover_chance: float = 0.35        # an ill soul under frail_age may mend
    immigration_chance: float = 0.8     # per season, IF the town has thinned below
                                        # its working+idle count — new folk arrive


@dataclass
class HeartsTuning:
    """Affairs, jealousy, and partings (phase 1.3). Kept 'occasional' by a
    town-wide cap and low daily chances — a rare, dramatic thread."""
    max_affairs: int = 2                # town-wide cap on live affairs
    form_chance: float = 0.06           # daily odds a new affair kindles
    form_attraction_min: float = 30.0   # ...between a pair drawn at least this
    discover_chance: float = 0.14       # daily odds a live affair is found out
    elope_chance: float = 0.10          # discovered + hot → the strayer leaves
    elope_attraction_min: float = 62.0
    bustup_chance: float = 0.22         # discovered → the affair collapses
    reconcile_chance: float = 0.05      # an estranged pair may, rarely, mend
    fizzle_days: int = 12               # an undiscovered affair cools after this
    jealousy_grievance: float = 0.5     # spouse's grievance toward the rival
    jealousy_affinity_hit: float = 30.0 # ...and the wound to the straying spouse
    jilt_affinity_hit: float = 18.0     # a jilted suitor's wound (wedded & rival)
    jilt_grievance: float = 0.25        # ...and a seed of resentment
    kin_affinity_hit: float = 12.0      # a wronged spouse's kin cool on the strayer
    part_affinity_floor: float = -25.0  # estranged partners land here
    confront_chance: float = 0.5        # player confront lands the blow / cools it
    forgive_relief: float = 0.4         # player forgive drains the jealousy grievance
    # --- 1.4a: consequences that feed the crime engine ---
    scandal_rep_hit: float = 6.0        # a discovered strayer's standing takes a hit
    scandal_rival_hit: float = 3.0      # ...and the lover shares a little of it
    jilt_obsession: float = 0.22        # a jilted suitor may fixate on the beloved
    bustup_obsession: float = 0.30      # a dumped lover may fixate on the one who left
    affair_is_leverage: bool = True     # a glimpsed affair becomes a blackmailable secret
    # --- 1.4b: contested inheritance ---
    inherit_grudge_estate_min: float = 25.0   # an estate worth feuding over
    inherit_grudge: float = 0.45              # the disinherited/short-changed's grievance


@dataclass
class TemplatesTuning:
    """Which mystery is cast. 'departure' is the false mystery: no crime
    at all — the vanished left of their own will."""
    w_disappearance: float = 1.0
    w_theft: float = 0.8
    w_poisoning: float = 0.7
    w_departure: float = 0.5
    force: str = ""                     # name a template (tests, scenarios)
    poison_days: int = 4                # untreated, the poisoned fail
    heirloom_value: float = 20.0
    classic_clues: bool = False         # --classic-clues: pin the textbook
                                        # clue graph (phase 1.2 regression)
    # phase 1.2b — profile weights (the case's SHAPE; harm templates only,
    # departure keeps its bespoke trail). Textbook stays the plurality.
    w_textbook: float = 1.0
    w_hidden: float = 0.7               # motive/means easy, opportunity gated
    w_frame: float = 0.6               # an innocent is set up; disprove it
    w_unreliable: float = 0.6          # one witness isn't enough; corroborate
    w_confession: float = 0.5          # thin evidence; crack the weak link
    w_contested: float = 0.5           # two motives, one trace to part them
    force_profile: str = ""             # name a profile (tests, scenarios)
    difficulty_ramp: bool = True        # hard profiles fade in over a campaign
    ramp_cases: int = 3                 # ...reaching full weight by ~this case


@dataclass
class EndgameTuning:
    """A cornered culprit does not sit still."""
    move_suspicion: float = 0.5         # countermeasures begin
    flee_suspicion: float = 0.85
    destroy_chance: float = 0.5         # per day, each move at most once
    intimidate_chance: float = 0.4
    befriend_chance: float = 0.3
    flee_chance: float = 0.35


@dataclass
class CampaignTuning:
    """One town, many cases: the story does not end with a verdict."""
    case_cooldown_days: int = 4         # after a resolution
    cold_case_cooldown_days: int = 7    # after an unsolved window closes
    newcomer_delay_days: int = 2
    # --- phase 1.1d: the residue a case leaves on the player ---
    solve_kin_grudge: float = 0.4       # grievance the culprit's kin bear the
                                        # player who named them (can grow to an arc)
    lost_love_grief: float = 0.9        # a beloved victim's fall marks the player
                                        # for chapters (a persistent gloom memory)


@dataclass
class JusticeTuning:
    """Snooping, evidence traces, and the town's case against the player."""
    rummage_ticks: int = 4
    mail_ticks: int = 4
    mail_grace_hours: int = 2          # clerk may mind their counter this long
                                       # after the shift ends (closing up)
    breakin_ticks: int = 6
    rummage_find_chance: float = 0.65
    mail_find_chance: float = 0.7
    breakin_wake_chance: float = 0.3   # sleeping occupants may stir
    rummage_trace_chance: float = 0.25
    trace_chance: float = 0.45         # an unseen act still leaves a trace...
    trace_to_player_chance: float = 0.3    # ...that points at you by name
    caught_juiciness: float = 0.9      # a caught-red-handed tale travels fast
    trace_juiciness: float = 0.75
    owner_fury_affinity: float = 35.0  # relationship hit when you're caught
    evidence_min: int = 2              # crime-facts before the constable acts
    alibi_sightings_min: int = 1       # honest sightings elsewhere clear a false claim
    frame_threshold: float = 0.55      # culprit suspicion before they frame you
    frame_chance: float = 0.25         # per day, once wary of you and pressed
    concealed_notice_chance: float = 0.35  # covert actor spots a lurking player
    low_spirits_garble: float = 0.1    # worn-down spirits blur memory further
    # phase: player slander has consequences. A lie the player plants can be
    # traced back — the more you tell and the lower your standing, the likelier
    # the town catches you at it (and then your own name pays).
    slander_expose_base: float = 0.16  # per-day chance, per open player lie
    slander_spread_hit: float = 6.0    # reputation lost when a lie is exposed
    slander_grudge: float = 12.0       # the wronged party's affinity hit
    slander_grievance: float = 0.3     # ...and the drive that can grow from it


@dataclass
class DirectorTuning:
    storm_chance: float = 0.3
    storm_hours: int = 4
    illness_day: int = 2
    frail_age: int = 70
    frail_death_chance: float = 0.25


@dataclass
class DrivesTuning:
    """Phase 1b: the psychological pressure behind emergent threat. Per
    (actor -> target) grievance & obsession, per-actor desperation, weighed
    against inhibition. Fed by relationship state, not ledger direction."""
    # grievance: resentment toward someone (targets from bond + dislike)
    grievance_enemy: float = 0.70
    grievance_rival: float = 0.40
    grievance_affinity: float = 0.60   # weight on max(0,-affinity)/100
    grievance_gain: float = 0.20       # EMA rate rising
    grievance_decay: float = 0.03      # EMA rate falling (grudges fade slowly)
    wound_spike: float = 0.35          # a fresh betrayal/slight/humiliation jolts it
    # obsession: fixation, romantic or possessive (rises slowest, fades slowest)
    attraction_min: float = 25.0
    obsession_attraction: float = 0.70 # weight when forbidden/unrequited
    obsession_prox: float = 0.03       # per sighting of the target
    obsession_prox_cap: float = 0.35
    obsession_gain: float = 0.12
    obsession_decay: float = 0.015
    # desperation: actor-scoped pressure that DISINHIBITS
    desperation_wealth: float = 8.0
    desperation_broke: float = 0.5
    desperation_debt: float = 0.25
    desperation_shame: float = 0.35    # low standing / public disgrace
    low_standing: float = 25.0
    desperation_gain: float = 0.25
    desperation_decay: float = 0.08
    desperation_disinhibits: float = 0.6
    # inhibition: fear of exposure & consequence that HOLDS BACK
    inhibition_base: float = 0.45      # baseline restraint (calibrated w/ threat.tier_step)
    inhibition_standing: float = 0.35  # more to lose = more restraint
    inhibition_ties: float = 0.20      # a living partner/family anchors you
    inhibition_fear: float = 0.30      # feeling watched (suspicion) → caution
    # pressure = max(grievance, obsession) + desperation*this
    desperation_pressure: float = 0.35


@dataclass
class ThreatTuning:
    """Phase 1b: the 9-tier escalation ladder. An actor climbs when
    pressure toward a target clears inhibition plus the rung's cost. Every
    rung is an observable behaviour that leaves traces via the rumor net."""
    enabled: bool = True
    tier_step: float = 0.045           # extra pressure each rung demands (lower =
    #                                    arcs climb higher; tuned for a deadlier valley)
    climb_min_pressure: float = 0.30   # nothing stirs below this
    dwell_days: int = 2                # days at a rung before the next climb
    satisfied_chance: float = 0.05     # a lower-tier act may sate the drive & end it
    max_active_per_actor: int = 1      # one obsession-arc at a time
    reonset_cooldown: int = 6          # days before a cooled arc may re-form (anti-churn)
    min_urgency: float = 0.75          # threat behaviour competes hard for the actor's time
    score_bonus: float = 0.4           # extra utility so rungs actually get performed
    player_target_weight: float = 1.0  # scales drives aimed at the player (1=normal)
    # loudness: how readily each act leaves a trace others can pick up
    trace_juiciness: float = 0.7
    # --- the pacing director (never invents motive; amplifies live tension) ---
    director_enabled: bool = True
    spotlight_min_tier: int = 6        # keep >=1 arc trending at least this high
    max_hot_arcs: int = 2              # ...but don't let the town boil over at once
    amplify_nudge: float = 0.06        # daily grievance push on the top tension
    amplify_floor: float = 0.30        # only amplify a pair already this tense
    # a recruited co-conspirator's loyalty erodes under pressure and can CRACK
    ally_crack_base: float = 0.06      # daily loyalty erosion once the heat is on
    ally_crack_conviction: float = 0.04  # ...per townsperson convinced of the principal
    ally_crack_tier: float = 0.02      # ...per rung the arc has climbed
    ally_crack_floor: float = 0.35     # below this loyalty, the weak link gives way


@dataclass
class VenuesTuning:
    """Phase 1d: recurring public gatherings (cards, choir, dance, grange
    supper) — shared rituals that pull townsfolk to a venue, flavour their
    meetings, and let relationships form and drama surface in the open."""
    enabled: bool = True
    base_pull: float = 0.4             # baseline draw of an active gathering
    draw_bonus: float = 1.3            # ...plus this for the folk it's meant for
    sociable_bonus: float = 0.3
    solitary_penalty: float = 0.5
    mood_damp: float = 0.4             # gloom/fear keep you away
    bond_affinity: float = 6.0         # choir/club: a shared evening warms people
    bond_trust: float = 4.0
    dance_attraction: float = 8.0      # a dance kindles
    cards_stake: float = 2.0           # coin swung at the card table
    cards_sour: float = 0.30           # chance a bad game sours into rivalry
    cheer_memory: float = 0.35         # a good night out, remembered
    drama_chance: float = 0.15         # chance a gathering throws a public moment
    player_join_fun: float = 0.25      # what participating gives the player


@dataclass
class KeepsakesTuning:
    """Phase 1e (Animal Crossing): keepsakes, gifting & a home of your own.
    Attachment you can hold — and, at tier 7, a thing that can be taken."""
    enabled: bool = True
    collection_cap: int = 8            # a resident keeps only their dearest few
    from_dear_bonus: float = 0.30      # a gift from someone loved is treasured more
    gift_cheer: float = 0.40           # the warm memory a received gift lays
    gift_affinity: float = 8.0         # a well-judged gift warms the bond...
    gift_trust: float = 5.0            # ...and, scaled by delight, earns trust
    loss_grief: float = 0.95           # grief at losing a treasure = this × attachment
    npc_gift_chance: float = 0.06      # per fond meeting, folk press a token
    npc_gift_min_affinity: float = 35.0
    courtship_mult: float = 2.5        # lovers give far more
    home_cheer: float = 0.06           # daily lift per decorative piece at home
    give_price: float = 4.0            # what bringing a token costs the player
    decor_price: float = 18.0          # a decorative piece for the home
    decor_max: int = 5                 # charm beyond the 1–3 comfort ladder
    handmade_bonus: float = 0.12       # a made gift is treasured over a bought one


@dataclass
class FarmTuning:
    """Phase 1f (Stardew): a production economy of your own — crops gated by
    season, a coop, cooking & crafting, sold at market or given away."""
    enabled: bool = True
    plot_cap: int = 6                  # how many rows you can keep going at once
    spoil_grace: int = 2               # days past ripe, out of season, before rot
    feed_grace: int = 1               # a beast fed within this many days still lays
    default_value: float = 1.0         # market fallback for the odd item


@dataclass
class MoodTuning:
    """Phase 1c: emotional state (cheer/gloom/fear/anger) as a readout of
    decaying episodic memories plus current needs. Moods tint action choice
    and speech, and feed the threat drives (anger disinhibits; fear restrains)."""
    memory_decay: float = 0.82         # per-day intensity multiplier on a memory
    memory_forget: float = 0.06        # below this intensity a memory fades away
    memory_cap: int = 24               # episodic memories kept per resident
    baseline_cheer: float = 0.45       # where a becalmed soul sits
    need_gloom: float = 0.5            # unmet fun/social pushes gloom this hard
    lonely_gloom: float = 0.4          # low social → gloom
    fear_from_suspicion: float = 0.5   # feeling watched colours fear
    storm_gloom: float = 0.15          # grey weather presses on everyone
    # how moods bend the threat drives (in drives.inhibition)
    anger_disinhibits: float = 0.30
    fear_inhibits: float = 0.25
    # how moods tint the daily utility AI
    social_tint: float = 0.6           # cheer draws out, gloom withdraws
    fear_home_pull: float = 0.5        # fear keeps you off the lonely lanes


@dataclass
class BeliefTuning:
    """Phase 1b: social conviction. Each resident forms a belief that someone
    is 'the menace' from the threatening traces they hold, weighted by
    reliability and coloured by relationship. The constable acts on it —
    watch, warn the quarry, then step in — so an escalating threat can be
    STOPPED by the town coming to believe, not by any verdict screen."""
    enabled: bool = True
    half_evidence: float = 3.0         # weighted-severity total at which belief = 0.5
    kin_discount: float = 0.4          # family/partner disbelieve
    foe_credulity: float = 1.4         # enemies over-believe
    watch_threshold: float = 0.35      # constable starts keeping an eye
    warn_threshold: float = 0.5        # ...and quietly warns the quarry
    act_threshold: float = 0.65        # ...and steps in, checking the menace
    believer_min: float = 0.45         # a resident this sure counts as "convinced"
    town_min: int = 3                  # this many convinced also forces action
    act_min_tier: int = 6              # ...but only once real menace has shown
    #                                    (6, not 5: the constable steps in a rung
    #                                    later, leaving room for some arcs to land)
    # repeat offenders: bind over only so many times before removal
    bindover_limit: int = 2            # bound over this many times, then taken away
    # accuse as a public speech act (phase 1 refinement)
    accusation_pull: float = 1.6       # weight an accusation adds to belief evidence
    accusation_decay: float = 0.75     # a public accusation fades day by day
    accuse_grounding_min: float = 0.4  # town menace-evidence above which it's grounded
    true_accuse_credit: float = 3.0    # standing gained for a grounded accusation
    false_accuse_penalty: float = 9.0  # ...and lost for crying wolf
    false_accuse_grievance: float = 0.25  # the wronged suspect's new grudge at you


@dataclass
class WorldTuning:
    # 1.4f: the default is a market town (~26 souls, growing past 30 over a
    # campaign) — big enough for rich families, affairs and inheritance drama,
    # with victim-wariness scaled so the mystery still fires. Classic hamlet:
    # n_working=12, n_idle=4, family_max=2.
    n_working: int = 18
    n_idle: int = 8
    newcomer_chance: float = 0.34
    travel_speed: float = 2.5          # map units per tick
    neighbor_radius: float = 2.2
    marriage_chance: float = 0.4
    n_rivalries: int = 3
    n_friendships: int = 4
    n_debts: int = 2
    n_breakups: int = 2
    n_feuds: int = 2
    n_families: int = 3                # 1.4d: young married couples seeded with
                                       # a fertile wife (some already with kids),
                                       # so the town has families from the off
    # 1.4e: keep a bigger town as RELATIONALLY dense as a small one. The seed
    # counts above are scaled by (population / density_baseline) * density, so a
    # larger town gets proportionally more rivalries/friendships/debts/etc.
    # instead of the same fixed few spread thin. `density` cranks drama at any
    # size; `family_max` sets how many kin a surname-clan links (bigger families
    # = more inheritance & kin drama). Defaults reproduce the classic town.
    density: float = 1.0
    density_baseline: int = 16         # the population the fixed counts assume
    family_max: int = 3               # kin linked per surname-clan (2 = classic)


@dataclass
class Tuning:
    needs: NeedsTuning = field(default_factory=NeedsTuning)
    ai: AITuning = field(default_factory=AITuning)
    interaction: InteractionTuning = field(default_factory=InteractionTuning)
    verbs: VerbTuning = field(default_factory=VerbTuning)
    bonds: BondTuning = field(default_factory=BondTuning)
    rumor: RumorTuning = field(default_factory=RumorTuning)
    deception: DeceptionTuning = field(default_factory=DeceptionTuning)
    reaction: ReactionTuning = field(default_factory=ReactionTuning)
    suspicion: SuspicionTuning = field(default_factory=SuspicionTuning)
    goals: GoalTuning = field(default_factory=GoalTuning)
    plots: PlotsTuning = field(default_factory=PlotsTuning)
    player: PlayerTuning = field(default_factory=PlayerTuning)
    spatial: SpatialTuning = field(default_factory=SpatialTuning)
    life: LifeTuning = field(default_factory=LifeTuning)
    justice: JusticeTuning = field(default_factory=JusticeTuning)
    pacing: PacingTuning = field(default_factory=PacingTuning)
    favors: FavorsTuning = field(default_factory=FavorsTuning)
    homes: HomesTuning = field(default_factory=HomesTuning)
    mastery: MasteryTuning = field(default_factory=MasteryTuning)
    calendar: CalendarTuning = field(default_factory=CalendarTuning)
    romance: RomanceTuning = field(default_factory=RomanceTuning)
    hearts: HeartsTuning = field(default_factory=HeartsTuning)
    family: FamilyTuning = field(default_factory=FamilyTuning)
    warmth: WarmthTuning = field(default_factory=WarmthTuning)
    aspire: AspireTuning = field(default_factory=AspireTuning)
    collect: CollectTuning = field(default_factory=CollectTuning)
    skills: SkillsTuning = field(default_factory=SkillsTuning)
    civic: CivicTuning = field(default_factory=CivicTuning)
    decor: DecorTuning = field(default_factory=DecorTuning)
    legacy: LegacyTuning = field(default_factory=LegacyTuning)
    uncanny: UncannyTuning = field(default_factory=UncannyTuning)
    companions: CompanionsTuning = field(default_factory=CompanionsTuning)
    letters: LettersTuning = field(default_factory=LettersTuning)
    hobbies: HobbiesTuning = field(default_factory=HobbiesTuning)
    travel: TravelTuning = field(default_factory=TravelTuning)
    background: BackgroundTuning = field(default_factory=BackgroundTuning)
    social: SocialTuning = field(default_factory=SocialTuning)
    notoriety: NotorietyTuning = field(default_factory=NotorietyTuning)
    templates: TemplatesTuning = field(default_factory=TemplatesTuning)
    endgame: EndgameTuning = field(default_factory=EndgameTuning)
    campaign: CampaignTuning = field(default_factory=CampaignTuning)
    director: DirectorTuning = field(default_factory=DirectorTuning)
    drives: DrivesTuning = field(default_factory=DrivesTuning)
    threat: ThreatTuning = field(default_factory=ThreatTuning)
    mood: MoodTuning = field(default_factory=MoodTuning)
    venues: VenuesTuning = field(default_factory=VenuesTuning)
    keepsakes: KeepsakesTuning = field(default_factory=KeepsakesTuning)
    farm: FarmTuning = field(default_factory=FarmTuning)
    belief: BeliefTuning = field(default_factory=BeliefTuning)
    world: WorldTuning = field(default_factory=WorldTuning)


def set_path(tuning, path, raw):
    """Set `group.name` to `raw` (string), casting to the field's type."""
    group_name, _, dial = path.partition(".")
    group = getattr(tuning, group_name, None)
    if group is None or not is_dataclass(group) or not hasattr(group, dial):
        raise KeyError(f"no such dial: {path!r} (try --dials to list them)")
    cur = getattr(group, dial)
    if isinstance(cur, bool):
        val = raw.lower() in ("1", "true", "yes", "on")
    elif isinstance(cur, int):
        val = int(raw)
    elif isinstance(cur, float):
        val = float(raw)
    else:
        val = raw
    setattr(group, dial, val)
    return val


def describe(tuning):
    """Yield 'group.name = value' for every dial."""
    for gf in fields(tuning):
        group = getattr(tuning, gf.name)
        for df in fields(group):
            yield f"{gf.name}.{df.name} = {getattr(group, df.name)}"


def parse_overrides(tuning, args):
    """Consume --set k=v pairs from an argv list; return the remaining args."""
    rest, i = [], 0
    while i < len(args):
        if args[i] == "--set" and i + 1 < len(args):
            key, _, val = args[i + 1].partition("=")
            set_path(tuning, key.strip(), val.strip())
            i += 2
        elif args[i].startswith("--set="):
            key, _, val = args[i][len("--set="):].partition("=")
            set_path(tuning, key.strip(), val.strip())
            i += 1
        else:
            rest.append(args[i])
            i += 1
    return rest
