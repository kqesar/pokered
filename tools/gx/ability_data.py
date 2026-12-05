"""Hand-made data of the abilities of Batch 9 (docs/abilities.md, docs/batch9-plan.md "The 96 abilities by family",
docs/batch9-abilities-complete.md for the 31 abilities B9.12 adds, 127 in all):
the families, the stage of each ability, its flags, the French description and the Mega abilities.

Read by gen_abilities.py. Everything here is a decision of the plan, not something PokeAPI can tell:
  - FAMILIES: the abilities, by family, in the order of the plan; the stage is the step that builds the effect:
    1 = B9.8, 2 = B9.10, 3 = B9.13 (the 15 weather abilities), 4 = B9.14 (the other 16). The constants are numbered
    by stage, so "is it built" is one compare against ABILITY_LAST_ACTIVE.
  - DESCRIPTIONS: three lines of at most 18 tiles each (the French font: "l'", "d'", "qu'"... are one tile,
    no capital with an accent), written from the French PokeAPI flavour text (Gen 8-9, `ability_flavor_text.csv`
    language 5) and shortened by hand. They say what the ability does in GX, not in the later games: no
    weather, no Attract, no double battle. Stats are written as the game prints them (ATTAQUE, DEFENSE,
    ATQ.SPE, VITESSE, PRECISION, ESQUIVE; VIT where the line is short, as the battle messages), moves in capitals,
    types as a noun ("Feu", "Electrik"), the flinch as the battle text says it ("la trouille"), +2 as "monte à fond".
"""

# family index = bits 4-7 of the flag byte (data/abilities/flags.asm)
FAMILIES = [
    "TYPE_IMMUNITY",   # 0 Immunités de type
    "STATUS_IMMUNITY",  # 1 Immunités de statut
    "STAT_GUARD",      # 2 Gardes de stats
    "STAT_REACTION",   # 3 Réactions de stats
    "CONTACT",         # 4 Contact et coups reçus
    "PINCH",           # 5 Bonus à 1/3 PV
    "OFFENCE",         # 6 Attaque
    "DEFENCE",         # 7 Défense
    "ENTRY_EXIT",      # 8 Entrée et sortie
    "TURN_ESCAPE",     # 9 Fin de tour, vitesse, fuite
    "WEATHER",         # 10 Météo (B9.12)
    "ALLY",            # 11 Alliés (double battles only, B9.12)
]

# (identifier, family, stage) in the order of the plan table
ABILITIES = [
    # Immunités de type
    ("water-absorb", 0, 1), ("volt-absorb", 0, 1), ("flash-fire", 0, 1), ("lightning-rod", 0, 1),
    ("motor-drive", 0, 1), ("dry-skin", 0, 2), ("levitate", 0, 1), ("soundproof", 0, 1),
    ("overcoat", 0, 2), ("damp", 0, 1), ("wonder-skin", 0, 2),
    # Immunités de statut
    ("limber", 1, 1), ("insomnia", 1, 1), ("vital-spirit", 1, 1), ("immunity", 1, 1), ("water-veil", 1, 1),
    ("own-tempo", 1, 1), ("oblivious", 1, 1), ("inner-focus", 1, 1), ("shield-dust", 1, 1),
    # Gardes de stats
    ("clear-body", 2, 1), ("hyper-cutter", 2, 1), ("big-pecks", 2, 2), ("keen-eye", 2, 1), ("illuminate", 2, 1),
    # Réactions de stats
    ("defiant", 3, 2), ("competitive", 3, 1), ("anger-point", 3, 2), ("justified", 3, 2), ("rattled", 3, 1),
    ("weak-armor", 3, 2), ("steadfast", 3, 2), ("moxie", 3, 2), ("tangled-feet", 3, 2),
    # Contact et coups reçus
    ("static", 4, 1), ("poison-point", 4, 1), ("flame-body", 4, 1), ("effect-spore", 4, 1),
    ("cursed-body", 4, 1), ("aftermath", 4, 2), ("poison-touch", 4, 2), ("liquid-ooze", 4, 2), ("stench", 4, 1),
    # Bonus à 1/3 PV
    ("overgrow", 5, 1), ("blaze", 5, 1), ("torrent", 5, 1), ("swarm", 5, 1),
    # Attaque
    ("guts", 6, 1), ("technician", 6, 2), ("sheer-force", 6, 2), ("hustle", 6, 2), ("iron-fist", 6, 2),
    ("reckless", 6, 2), ("adaptability", 6, 1), ("rivalry", 6, 2), ("sniper", 6, 1), ("tinted-lens", 6, 2),
    ("analytic", 6, 2), ("pixilate", 6, 1), ("aerilate", 6, 2), ("mega-launcher", 6, 2), ("tough-claws", 6, 2),
    ("scrappy", 6, 2), ("compound-eyes", 6, 1), ("no-guard", 6, 2), ("skill-link", 6, 2),
    ("serene-grace", 6, 2), ("mold-breaker", 6, 2),
    # Défense
    ("thick-fat", 7, 1), ("filter", 7, 2), ("solid-rock", 7, 2), ("multiscale", 7, 2), ("marvel-scale", 7, 2),
    ("battle-armor", 7, 1), ("shell-armor", 7, 1), ("sturdy", 7, 1), ("magic-guard", 7, 1), ("rock-head", 7, 1),
    # Entrée et sortie
    ("intimidate", 8, 1), ("download", 8, 2), ("trace", 8, 1), ("pressure", 8, 1), ("unnerve", 8, 1),
    ("natural-cure", 8, 1), ("regenerator", 8, 1),
    # Fin de tour, vitesse, fuite
    ("shed-skin", 9, 1), ("harvest", 9, 1), ("quick-feet", 9, 2), ("unburden", 9, 2), ("early-bird", 9, 1),
    ("run-away", 9, 1), ("arena-trap", 9, 1), ("shadow-tag", 9, 2), ("magnet-pull", 9, 1),
    ("synchronize", 9, 1), ("pickup", 9, 1),
    # Stage III (B9.13): the 15 weather abilities, in the order of docs/batch9-abilities-complete.md
    ("chlorophyll", 10, 3), ("swift-swim", 10, 3), ("sand-veil", 10, 3), ("rain-dish", 10, 3), ("hydration", 10, 3),
    ("cloud-nine", 10, 3), ("leaf-guard", 10, 3), ("ice-body", 10, 3), ("solar-power", 10, 3), ("drought", 10, 3),
    ("drizzle", 10, 3), ("sand-stream", 10, 3), ("sand-force", 10, 3), ("sand-rush", 10, 3), ("snow-cloak", 10, 3),
    # Stage IV (B9.14): the other 16, AMOUR FILIAL (Mega only) last
    ("friend-guard", 11, 4), ("healer", 11, 4), ("cute-charm", 4, 4), ("sticky-hold", 7, 4), ("heavy-metal", 7, 4),
    ("light-metal", 7, 4), ("gluttony", 9, 4), ("magic-bounce", 0, 4), ("neutralizing-gas", 8, 4), ("imposter", 8, 4),
    ("forewarn", 8, 4), ("anticipation", 8, 4), ("frisk", 8, 4), ("infiltrator", 6, 4), ("unaware", 7, 4),
    ("parental-bond", 6, 4),
    # Stage V (Lot 13a data, Lot 13c effects): the 17 abilities the Johto species use that stages I-IV do not have. ABILITY_LAST_ACTIVE
    # is the last of them (144) since 13c; PLUS, TELEPATHE and CHERCHE MIEL have no trigger in a single battle (docs/abilities.md "Stage V").
    ("sap-sipper", 0, 5), ("super-luck", 6, 5), ("plus", 11, 5), ("huge-power", 6, 5), ("moody", 9, 5),
    ("speed-boost", 9, 5), ("telepathy", 11, 5), ("pickpocket", 4, 5), ("magma-armor", 1, 5), ("prankster", 6, 5),
    ("contrary", 3, 5), ("honey-gather", 9, 5), ("suction-cups", 9, 5), ("poison-heal", 9, 5), ("bulletproof", 0, 5),
    ("cud-chew", 9, 5), ("armor-tail", 7, 5),
]

# the four abilities only a Mega Evolution has among 1-96 (stage II, numbers 93-96), and the one of stage IV (127)
MEGA_ONLY = ["aerilate", "mega-launcher", "tough-claws", "shadow-tag"]
MEGA_ONLY_LAST = "parental-bond"

# French names (PokeAPI language 5, capitals, no accent, "oe" for the ligature) that are over 13 letters: the official
# short name of the Gen 3-5 games ("Ecaille Spe.", Pokepedia); Gaz Inhibiteur (14) is cut the same way (W7)
NAME_OVERRIDES = {"marvel-scale": "ECAILLE SPE.", "neutralizing-gas": "GAZ INHIBIT.", "armor-tail": "ARMURE CAUDAL"}  # Lot 13a: Armure Caudale is 14 letters

# Mold Breaker ignores these on the target ("breakable": the abilities that act on an incoming move or
# effect, the list of the Showdown and Bulbapedia data restricted to the 96)
BREAKABLE = {
    "water-absorb", "volt-absorb", "flash-fire", "lightning-rod", "motor-drive", "dry-skin", "levitate",
    "soundproof", "overcoat", "damp", "wonder-skin", "limber", "insomnia", "vital-spirit", "immunity",
    "water-veil", "own-tempo", "oblivious", "inner-focus", "shield-dust", "clear-body", "hyper-cutter",
    "big-pecks", "keen-eye", "illuminate", "tangled-feet", "thick-fat", "filter", "solid-rock", "multiscale",
    "marvel-scale", "battle-armor", "shell-armor", "sturdy",
    # B9.12: the Gen 9 list restricted to the 127
    "sand-veil", "snow-cloak", "leaf-guard", "sticky-hold", "heavy-metal", "light-metal", "magic-bounce", "unaware",
    "friend-guard",
    # Lot 13a (stage V)
    "sap-sipper", "magma-armor", "suction-cups", "bulletproof", "contrary", "armor-tail",
}
# immune to Intimidate (the Gen 8 rule of the plan), and what Calque cannot copy
NO_INTIMIDATE = {"own-tempo", "oblivious", "inner-focus", "scrappy"}
NO_TRACE = {"trace", "imposter", "neutralizing-gas"}

# Mega Evolution abilities (D12 as superseded by the addendum: the real ones), by MEGA_* constant
MEGA_ABILITIES = {
    "MEGA_VENUSAUR": "thick-fat", "MEGA_CHARIZARD_X": "tough-claws", "MEGA_CHARIZARD_Y": "drought",
    "MEGA_BLASTOISE": "mega-launcher", "MEGA_BEEDRILL": "adaptability", "MEGA_PIDGEOT": "no-guard",
    "MEGA_ALAKAZAM": "trace", "MEGA_SLOWBRO": "shell-armor", "MEGA_GENGAR": "shadow-tag",
    "MEGA_KANGASKHAN": "parental-bond", "MEGA_PINSIR": "aerilate", "MEGA_GYARADOS": "mold-breaker",
    "MEGA_AERODACTYL": "tough-claws", "MEGA_MEWTWO_X": "steadfast", "MEGA_MEWTWO_Y": "insomnia",
    "MEGA_STEELIX": "sand-force", "MEGA_SCIZOR": "technician", "MEGA_TYRANITAR": "sand-stream", "MEGA_AGGRON": "filter",
    "MEGA_SALAMENCE": "aerilate",
}

# Move flags of data/moves/flags.asm: PokeAPI move_flags identifier -> bit
MOVE_FLAG_BITS = [("contact", 0), ("sound", 1), ("punch", 2), ("pulse", 3), ("powder", 4), ("reflectable", 5)]

# French descriptions: three lines, at most 18 tiles each
DESCRIPTIONS = {
    # Immunités de type
    "water-absorb": ("L'Eau ne le blesse", "pas et lui rend", "1/4 des PV."),
    "volt-absorb": ("L'Electrik ne le", "blesse pas et lui", "rend 1/4 des PV."),
    "flash-fire": ("Immunisé contre le", "Feu, qui renforce", "ses attaques Feu."),
    "lightning-rod": ("Immunisé contre", "l'Electrik, qui", "monte son ATQ.SPE."),
    "motor-drive": ("Immunisé contre", "l'Electrik, qui", "monte sa VITESSE."),
    "dry-skin": ("Eau: +1/4 PV. Feu:", "dégâts +25%. Pluie", "+1/8, soleil -1/8."),
    "levitate": ("Il flotte: les", "attaques Sol ne le", "touchent pas."),
    "soundproof": ("Immunisé contre", "les attaques", "sonores."),
    "overcoat": ("Immunisé contre", "poudres, spores et", "tempête de sable."),
    "damp": ("Empêche d'utiliser", "EXPLOSION ou", "DESTRUCTION."),
    "wonder-skin": ("Les attaques de", "statut ne le", "touchent qu'à 50%."),
    # Immunités de statut
    "limber": ("Immunisé contre", "la paralysie."),
    "insomnia": ("Il ne dort jamais:", "REPOS échoue."),
    "vital-spirit": ("Immunisé contre", "le sommeil."),
    "immunity": ("Immunisé contre", "le poison."),
    "water-veil": ("Immunisé contre", "la brûlure."),
    "own-tempo": ("Immunisé contre", "la confusion et", "INTIMIDATION."),
    "oblivious": ("Immunisé contre", "INTIMIDATION et", "ATTRACTION."),
    "inner-focus": ("N'a jamais la", "trouille. Ignore", "INTIMIDATION."),
    "shield-dust": ("Les effets annexes", "des attaques ne le", "touchent pas."),
    # Gardes de stats
    "clear-body": ("L'ennemi ne peut", "pas baisser ses", "stats."),
    "hyper-cutter": ("Son ATTAQUE ne", "peut pas baisser."),
    "big-pecks": ("Sa DEFENSE ne", "peut pas baisser."),
    "keen-eye": ("Sa PRECISION ne", "baisse pas. Ignore", "l'ESQUIVE ennemie."),
    "illuminate": ("Sa PRECISION ne", "baisse pas. Ignore", "l'ESQUIVE ennemie."),
    # Réactions de stats
    "defiant": ("Si l'ennemi baisse", "ses stats, ATTAQUE", "monte à fond."),
    "competitive": ("Si l'ennemi baisse", "ses stats, ATQ.SPE", "monte à fond."),
    "anger-point": ("Un coup critique", "porte son ATTAQUE", "au maximum."),
    "justified": ("Touché par une", "attaque Ténèbres,", "son ATTAQUE monte."),
    "rattled": ("VIT +1 si intimidé", "ou coup Insecte,", "Spectre, Ténèbres."),
    "weak-armor": ("Attaque physique", "reçue: DEFENSE -1", "et VITESSE +2."),
    "steadfast": ("S'il a la", "trouille, sa", "VITESSE monte."),
    "moxie": ("S'il met un ennemi", "K.O., son ATTAQUE", "monte."),
    "tangled-feet": ("S'il est confus,", "l'ennemi le touche", "deux fois moins."),
    # Contact et coups reçus
    "static": ("Au contact, il", "paralyse dans", "30% des cas."),
    "poison-point": ("Au contact, il", "empoisonne dans", "30% des cas."),
    "flame-body": ("Au contact: 30% de", "brûlure. Les oeufs", "éclosent plus tôt."),
    "effect-spore": ("Au contact, 30% de", "poison, paralysie", "ou sommeil."),
    "cursed-body": ("Touché, 30% de", "chances d'entraver", "l'attaque adverse."),
    "aftermath": ("K.O. au contact:", "l'attaquant perd", "1/4 de ses PV."),
    "poison-touch": ("Au contact, ses", "coups empoisonnent", "dans 30% des cas."),
    "liquid-ooze": ("Ses PV drainés", "blessent celui qui", "les draine."),
    "stench": ("Ses attaques", "donnent parfois la", "trouille (10%)."),
    # Bonus à 1/3 PV
    "overgrow": ("Attaques Plante", "+50% à 1/3 des PV", "ou moins."),
    "blaze": ("Attaques Feu", "+50% à 1/3 des PV", "ou moins."),
    "torrent": ("Attaques Eau", "+50% à 1/3 des PV", "ou moins."),
    "swarm": ("Attaques Insecte", "+50% à 1/3 des PV", "ou moins."),
    # Attaque
    "guts": ("Avec un statut,", "ATTAQUE +50%, même", "brûlé."),
    "technician": ("Attaques de 60 ou", "moins: puissance", "x1,5."),
    "sheer-force": ("Attaques à effet", "annexe: puissance", "x1,3, effet perdu."),
    "hustle": ("ATTAQUE +50%, mais", "attaques physiques", "moins précises."),
    "iron-fist": ("Attaques de poing", "+20%."),
    "reckless": ("Attaques avec", "contrecoup: +20%."),
    "adaptability": ("Bonus de type de", "ses attaques: x2", "au lieu de x1,5."),
    "rivalry": ("Même sexe: +25%.", "Sexe opposé: -25%."),
    "sniper": ("Ses coups", "critiques font", "encore +50%."),
    "tinted-lens": ("Les attaques peu", "efficaces font des", "dégâts doublés."),
    "analytic": ("S'il attaque en", "dernier: +30%."),
    "pixilate": ("Attaques Normal", "changées en Fée,", "puissance +20%."),
    "aerilate": ("Attaques Normal", "changées en Vol,", "puissance +20%."),
    "mega-launcher": ("Attaques d'aura", "comme VIBROBSCUR:", "puissance +50%."),
    "tough-claws": ("Attaques au", "contact: +30%."),
    "scrappy": ("Normal et Combat", "touchent Spectre.", "Anti-INTIMIDATION."),
    "compound-eyes": ("PRECISION +30%.", "Plus d'objets chez", "les sauvages."),
    "no-guard": ("Ses attaques et", "celles qu'il reçoit", "touchent toujours."),
    "skill-link": ("Coups multiples:", "toujours 5 coups."),
    "serene-grace": ("Double les chances", "d'effet annexe."),
    "mold-breaker": ("Ignore les talents", "ennemis qui gênent", "ses attaques."),
    # Défense
    "thick-fat": ("Feu et Glace font", "moitié moins de", "dégâts."),
    "filter": ("Dégâts super", "efficaces -25%."),
    "solid-rock": ("Dégâts super", "efficaces -25%."),
    "multiscale": ("Subit moitié moins", "de dégâts s'il a", "tous ses PV."),
    "marvel-scale": ("Avec un statut,", "sa DEFENSE monte", "de 50%."),
    "battle-armor": ("Aucun coup", "critique ne le", "touche."),
    "shell-armor": ("Aucun coup", "critique ne le", "touche."),
    "sturdy": ("Survit à 1 PV s'il", "a tous ses PV. Pas", "de K.O. en 1 coup."),
    "magic-guard": ("Pas de dégâts", "indirects: statut,", "contrecoup, météo."),
    "rock-head": ("Aucun contrecoup,", "sauf avec LUTTE."),
    # Entrée et sortie
    "intimidate": ("En entrant, baisse", "l'ATTAQUE adverse", "d'un niveau."),
    "download": ("En entrant: +1 en", "ATTAQUE ou ATQ.SPE", "selon sa cible."),
    "trace": ("Copie le talent de", "l'adversaire en", "entrant."),
    "pressure": ("Ses adversaires", "dépensent 2 PP par", "attaque."),
    "unnerve": ("L'ennemi est tendu", "et ne peut plus", "manger de BAIE."),
    "natural-cure": ("Soigne son statut", "quand il quitte le", "combat."),
    "regenerator": ("Regagne 1/3 des PV", "quand il quitte le", "combat."),
    # Fin de tour, vitesse, fuite
    "shed-skin": ("1 chance sur 3 de", "guérir son statut", "à chaque tour."),
    "harvest": ("Une fois sur deux,", "il récupère sa", "BAIE mangée."),
    "quick-feet": ("Avec un statut,", "VITESSE +50%, même", "paralysé."),
    "unburden": ("Objet utilisé:", "sa VITESSE est", "doublée."),
    "early-bird": ("Dort deux fois", "moins longtemps."),
    "run-away": ("Fuit toujours un", "combat sauvage."),
    "arena-trap": ("Les ennemis au sol", "ne peuvent ni fuir", "ni changer."),
    "shadow-tag": ("Les ennemis ne", "peuvent ni fuir ni", "changer."),
    "magnet-pull": ("Les ennemis Acier", "ne peuvent ni fuir", "ni changer."),
    "synchronize": ("Renvoie brûlure,", "paralysie, poison", "à l'adversaire."),
    "pickup": ("Ramasse parfois un", "objet après un", "combat."),
    # Stage III: weather (B9.12 text, B9.13 effect)
    "chlorophyll": ("Sous le soleil, sa", "VITESSE double."),
    "swift-swim": ("Sous la pluie, sa", "VITESSE double."),
    "sand-veil": ("Sable: PRECISION", "ennemie -20%.", "Immunisé au sable."),
    "rain-dish": ("Sous la pluie, il", "regagne 1/16 de", "ses PV par tour."),
    "hydration": ("Sous la pluie, son", "statut guérit à", "chaque tour."),
    "cloud-nine": ("Annule les effets", "de la météo tant", "qu'il est là."),
    "leaf-guard": ("Au soleil, aucun", "statut ne l'atteint", "et REPOS échoue."),
    "ice-body": ("Sous la neige, il", "regagne 1/16 de", "ses PV par tour."),
    "solar-power": ("Soleil: ATQ.SPE", "+50%, mais perd", "1/8 des PV/tour."),
    "drought": ("Fait briller le", "soleil 5 tours à", "son entrée."),
    "drizzle": ("Fait pleuvoir 5", "tours à l'entrée."),
    "sand-stream": ("Lève une tempête", "de sable 5 tours à", "son entrée."),
    "sand-force": ("Sable: Roche, Sol,", "Acier +30%. Pas de", "dégâts de sable."),
    "sand-rush": ("Sable: VITESSE x2", "et pas de dégâts", "de sable."),
    "snow-cloak": ("Neige: PRECISION", "ennemie -20%."),
    # Stage IV (B9.14 effects)
    "friend-guard": ("Réduit les dégâts", "d'un allié. Sans", "effet en solo."),
    "healer": ("Soigne parfois le", "statut d'un allié.", "Inutile en solo."),
    "cute-charm": ("Au contact, 30% de", "chances de rendre", "l'autre amoureux."),
    "sticky-hold": ("Son objet ne peut", "pas lui être pris."),
    "heavy-metal": ("Son poids", "est doublé."),
    "light-metal": ("Son poids est", "réduit de moitié."),
    "gluttony": ("Mange les BAIES de", "1/4 des PV dès", "1/2 des PV."),
    "magic-bounce": ("Renvoie les", "attaques de statut", "reçues."),
    "neutralizing-gas": ("Annule les talents", "des autres POKéMON", "tant qu'il est là."),
    "imposter": ("Se transforme en", "l'adversaire dès", "son entrée."),
    "forewarn": ("Révèle la plus", "forte attaque de", "l'ennemi à l'entrée."),
    "anticipation": ("Frissonne face à", "une attaque", "dangereuse."),
    "frisk": ("Révèle l'objet de", "l'ennemi à l'entrée."),
    "infiltrator": ("Ignore PROTECTION,", "MUR LUMIERE, BRUME", "et CLONAGE."),
    "unaware": ("Ignore les stats", "modifiées de", "l'adversaire."),
    "parental-bond": ("Attaque deux fois,", "la 2e à 1/4 de la", "puissance."),
    # Stage V (Lot 13a: data only, the effects are not built)
    "sap-sipper": ("Immunisé contre la", "Plante, qui monte", "son ATTAQUE."),
    "super-luck": ("Taux de coups", "critiques plus", "élevé."),
    "plus": ("Sans effet en", "combat simple."),
    "huge-power": ("Son ATTAQUE", "est doublée."),
    "moody": ("Chaque tour, une", "stat monte de 2 et", "une autre baisse."),
    "speed-boost": ("Sa VITESSE monte", "d'un niveau à", "chaque tour."),
    "telepathy": ("Sans effet en", "combat simple."),
    "pickpocket": ("Vole l'objet de", "l'attaquant qui le", "touche au contact."),
    "magma-armor": ("Immunisé contre", "le gel."),
    "prankster": ("Ses attaques de", "statut passent en", "premier."),
    "contrary": ("Les changements de", "stats sont", "inversés."),
    "honey-gather": ("Peut ramasser du", "MIEL après un", "combat."),
    "suction-cups": ("Ne peut pas être", "forcé à changer", "de POKéMON."),
    "poison-heal": ("Empoisonné, il", "regagne 1/8 de ses", "PV par tour."),
    "bulletproof": ("Immunisé contre", "les attaques de", "balle et de bombe."),
    "cud-chew": ("Remange sa BAIE", "mangée au tour", "suivant."),
    "armor-tail": ("Empêche les", "attaques de", "priorité adverses."),
}
