"""Lot 16a (docs/johto-league.md): parties of the Johto classes that Crystal does not have, written by hand.

The Johto League can be challenged again once it is won (the hostess of the Indigo lobby asks which League the player wants): the second time
the Council and Peter fight with a stronger team of six, the roadmap's "chacune dans sa version revanche". The story patches name them like
Crystal's own (`loadtrainer R1CLASS_WILL, R1PARTY_WILL_REMATCH`); r1_trainers.emit writes them AFTER the Crystal parties of their class (the
numbers of Crystal's are never moved) with the same `r1_party` assertion.

Teams: each member's type theme and species are Crystal's / HGSS's, one more member and 18-22 levels higher (the first run is Crystal's own
levels, 40-50), an item and a nature each (Lot 9), the moves are the level-up ones. Levels sit between the first run and the rematch of Kanto's
Council (Lance's 78-82).
"""

# class key (r1_classes.SPEC "key") -> {ident: (comment, [asm lines of the party record])}
EXTRA = {
    "WILL": {"REMATCH": ("the Johto League again", [
        "\ttrainer_party PARTY_ITEM | PARTY_NATURE",
        "\tparty_mon 62, XATU, LEFTOVERS, TIMID",
        "\tparty_mon 62, JYNX, SCOPE_LENS, MODEST",
        "\tparty_mon 63, EXEGGUTOR, LIFE_ORB, NAIVE",
        "\tparty_mon 63, SLOWBRO, SHELL_BELL, BOLD",
        "\tparty_mon 64, ESPEON, QUICK_CLAW, TIMID",
        "\tparty_mon 66, XATU, GOLD_BERRY, CALM",
        "\tend_party"])},
    "KOGA": {"REMATCH": ("the Johto League again", [
        "\ttrainer_party PARTY_ITEM | PARTY_NATURE",
        "\tparty_mon 62, ARIADOS, LEFTOVERS, ADAMANT",
        "\tparty_mon 62, VENOMOTH, BRIGHTPOWDER, TIMID",
        "\tparty_mon 63, FORRETRESS, EXPERT_BELT, IMPISH",
        "\tparty_mon 63, MUK, SHELL_BELL, CAREFUL",
        "\tparty_mon 64, WEEZING, SCOPE_LENS, BOLD",
        "\tparty_mon 66, CROBAT, QUICK_CLAW, JOLLY",
        "\tend_party"])},
    "BRUNO": {"REMATCH": ("the Johto League again", [
        "\ttrainer_party PARTY_ITEM | PARTY_NATURE",
        "\tparty_mon 63, HITMONTOP, LEFTOVERS, ADAMANT",
        "\tparty_mon 63, HITMONLEE, SCOPE_LENS, JOLLY",
        "\tparty_mon 63, HITMONCHAN, LIFE_ORB, ADAMANT",
        "\tparty_mon 64, STEELIX, EXPERT_BELT, IMPISH",
        "\tparty_mon 65, HERACROSS, QUICK_CLAW, ADAMANT",
        "\tparty_mon 67, MACHAMP, GOLD_BERRY, ADAMANT",
        "\tend_party"])},
    "KAREN": {"REMATCH": ("the Johto League again", [
        "\ttrainer_party PARTY_ITEM | PARTY_NATURE",
        "\tparty_mon 61, MURKROW, QUICK_CLAW, JOLLY",
        "\tparty_mon 62, VILEPLUME, LEFTOVERS, MODEST",
        "\tparty_mon 63, GENGAR, LIFE_ORB, TIMID",
        "\tparty_mon 64, UMBREON, SHELL_BELL, CALM",
        "\tparty_mon 65, HOUNDOOM, SCOPE_LENS, TIMID",
        "\tparty_mon 67, TYRANITAR, GOLD_BERRY, ADAMANT",
        "\tend_party"])},
    "CHAMPION": {"REMATCH": ("the Johto League again: Peter", [
        "\ttrainer_party PARTY_ITEM | PARTY_NATURE",
        "\tparty_mon 66, CHARIZARD, BRIGHTPOWDER, TIMID",
        "\tparty_mon 67, GYARADOS, LEFTOVERS, ADAMANT",
        "\tparty_mon 68, AERODACTYL, LIFE_ORB, JOLLY",
        "\tparty_mon 68, KINGDRA, SCOPE_LENS, MODEST",
        "\tparty_mon 70, DRAGONITE, SHELL_BELL, ADAMANT",
        "\tparty_mon 72, DRAGONITE, GOLD_BERRY, ADAMANT",
        "\tend_party"])},
    # Lot 16b (docs/johto-postgame.md): GOLD at the top of Mt. Silver (the class keeps Crystal's key RED; its name and picture are Gold's).
    # The team is the manga's ("Pokemon Adventures", Gold, Silver & Crystal and after): Explotaro the Typhlosion, Polibo the Politoed, Tibo
    # the Mantine, Sudobo the Sudowoodo, Aibo the Ambipom, Togebo the Togetic grown to a Togekiss (Serebii's and Wikipedia's pages of Gold).
    # Pichu (Yellow's gift) and Sunflora are left out: six places. Levels 75-82 (Crystal's Red: 73-81), the ace last.
    "RED": {"GOLD": ("Gold, Mt. Silver (the manga's team)", [
        "\ttrainer_party PARTY_MOVES | PARTY_MOVES_HI | PARTY_ITEM | PARTY_NATURE",
        "\tparty_mon 75, SUDOWOODO, LEFTOVERS, ADAMANT, EARTHQUAKE, ROCK_SLIDE, DOUBLE_EDGE, CURSE",
        "\tparty_mon 76, AMBIPOM, QUICK_CLAW, JOLLY, DOUBLE_EDGE, THUNDERPUNCH, FIRE_PUNCH, AGILITY",
        "\tparty_mon 76, MANTINE, MYSTIC_WATER, BOLD, SURF, ICE_BEAM, CONFUSE_RAY, WING_ATTACK",
        "\tparty_mon 77, POLITOED, SHELL_BELL, CALM, SURF, BLIZZARD, HYPNOSIS, BODY_SLAM",
        "\tparty_mon 78, TOGEKISS, LIFE_ORB, TIMID, WING_ATTACK, PSYCHIC_M, SWIFT, MORNING_SUN",
        "\tparty_mon 82, TYPHLOSION, CHARCOAL, MODEST, FLAMETHROWER, FIRE_BLAST, EARTHQUAKE, SWIFT",
        "\tend_party"])},
}
