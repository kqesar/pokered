# Batch 9 — plan

Batch 9 adds the three things Gen 1 never had and Johto will build on:
- **held items** (Gen 2);
- **abilities** (Gen 3 and later);
- **the Poké Ball each Pokémon was caught in**.

It is the last batch before Johto to change the save. **Save v5** is a one-way upgrade from v4, like v3 to v4.

The cable stays compatible with 8.0, 7.0 and Red / Blue / Yellow. The v4 side channel is sent unchanged, and the 8.0
extension block grows from 1 to 4 payload bytes. That is the constraint [batch8-plan.md](batch8-plan.md#decisions-2026-12-01)
set for this batch.

Status: **proposed on 2026-12-02**. The recommended option of every decision below is adopted unless the user vetoes it.
Every figure was measured on `a2b2e6f0` (release 8.0) with `make -j16`, `python3 tools/gx/bank_space.py` and `pokered.map`.

Companion pages:
- [batch8-plan.md](batch8-plan.md): the roadmap to Johto;
- [natures.md](natures.md): save v4 and the cable format;
- [breeding.md](breeding.md);
- [battle-rules.md](battle-rules.md);
- [hidden-power.md](hidden-power.md): the move-loader hook;
- [mega-evolution.md](mega-evolution.md);
- [status-screen.md](status-screen.md);
- [french.md](french.md).

## Standing rules (unchanged from Batch 8)

- **Cartridge.** It stays 2 MiB MBC3 with a clock. Targets are BGB, mGBA and RetroArch (Gambatte and SameBoy cores).
- **After each release.** The ROM goes to `~/pokemon-gx.gbc`. The shared release page is updated, and the release is one commit.
- **No online feature.** All of them were turned down. Offline sharing over the cable is fine.
- **Method.**
  - One worktree per step, written by Sonnet at `high` effort.
  - At most 3 agents run at a time.
  - Opus only reviews. It reviews at `xhigh` for any step that touches the save, the cable or the battle engine.
- **Tests.**
  - Run on a copy of the ROM outside the repository: `tools/gx/run_tests.sh` with `GX_JOBS=5`.
  - Contact sheets go to `~/Images/pokemon-gx-tests/<feature>/` and are read by eye.
  - `make check` must report 0 lines that are too wide.
- **Credits.** Data comes from PokeAPI, pinned at commit `2829e849` (`pokemon_abilities.csv`, `ability_names.csv`, `pokemon_items.csv`, move flags). French texts come from `pokecrystal-mobile-fra`. Polished Crystal is used only as a reference for the design, not for its code. Every source is credited in the README.

## Résumé des décisions

Une ligne par décision, l'option recommandée. Le détail, avec les options écartées, suit.

| # | Sujet | Recommandé |
|---|-------|------------|
| D1 | Objets tenus | 20 nouveaux objets (Gen 2 + 4 modernes simples), et 3 objets existants qui gagnent un effet (PIERRE STASE, ROCHE ROYALE, PEAU METAL) |
| D2 | Numéros d'objets | `$8E`-`$A1`. Les étages (pseudo-objets) passent en `$A2`-`$AF`. Il reste 20 numéros libres pour Johto |
| D3 | Objets et règles de combat | Actifs en MODERNE et en GEN 1, coupés en combat par câble |
| D4 | Donner / prendre | OBJET dans le menu du POKéMON (DONNER / PRENDRE), avec les textes de Cristal FR |
| D5 | Objets des sauvages | Taux modernes : 50 % / 5 %, 100 % pour RONFLEX. 60 % / 20 % avec OEIL COMPOSE en tête |
| D6 | Objets des dresseurs | Seuls les boss, avec une table comme celle des natures des boss |
| D7 | Nombre de talents | Les 96 talents applicables, en deux étapes : 58 talents principaux, puis 38 seconds, cachés et Méga |
| D8 | Stockage du talent | Bits 5-6 de l'octet de nature : 0 = déduit (anciens POKéMON), 1 = talent 1, 2 = talent 2, 3 = caché |
| D9 | Talents cachés | Les alphas l'ont toujours ; l'élevage le transmet à 60 %. Pas de Pilule Talent |
| D10 | Affichage | Une page 3 « INFOS » à l'écran de statut : OBJET, BALL, TALENT et sa description |
| D11 | Talents et règles | MODERNE seulement, coupés par câble ; leurs effets hors combat aussi |
| D12 | Talents Méga | Ceux des jeux récents (GRIFFE DURE, MEGA BLASTER...), sauf ceux qui demandent la météo |
| D13 | Météo | Pas de météo dans ce batch. Les talents de météo sont remplacés ; ils reviendront sans toucher la sauvegarde |
| D14 | Ball de capture | Un code sur 4 bits : POKé, SUPER, HYPER, MASTER, SAFARI, et 5-15 pour Johto. Les anciens POKéMON ont une POKé BALL. L'oeuf prend la Ball de la mère (MASTER devient POKé) |
| D15 | Sauvegarde | v5, à sens unique ; la 8.0 refuse un fichier v5 |
| D16 | PIERRE STASE en pension | Le POKéMON la tient désormais, et celle du SAC reste |
| D17 | Câble | Objets, Ball et talents passent entre deux 9.0. Avec une 8.0, une 7.0 ou Rouge, un POKéMON qui tient un objet est refusé à l'échange |
| D18 | Échanges en jeu | L'objet part avec le POKéMON (Gen 2). Le CANARTICHO reçu à Carmin sur Mer tient un BATON |
| D19 | Pension | Les objets restent tenus. Une PIERRE STASE tenue par un parent transmet la nature ; si les deux en tiennent une, c'est 50/50. La question du gardien disparaît |
| D20 | Méga-gemmes | Restent dans le SAC, pas tenues (comme en 8.0) |

Seule décision qui s'écarte de la feuille de route : **D7**. Elle annonçait environ 45 talents ; ce plan en recommande 96.
La seconde étape (B9.10) peut être coupée, ce qui ramène à 58 talents principaux, jamais en dessous.

## Décisions en détail

### D1 — Liste des objets tenus

| Option | Pour | Contre |
|--------|------|--------|
| **A. 20 objets : Gen 2, plus CEINTURE PRO, ORBE VIE, GRELOT COQUE, GRELOT ZEN (Recommandé)** | Chaque famille d'effet a son objet : soin, survie, vitesse, critique, précision, dégâts, EXP, argent, fuite, bonheur, évolution. Chacun s'obtient à Kanto. Il reste 20 numéros | Pas de boosters de type (CHARBON, EAU MYSTIQUE...) : 17 objets, à ajouter avec Johto |
| B. Gen 2 complet (environ 40 objets) | Fidèle à Cristal | Prend les 40 numéros libres, et Johto n'en a plus. Beaucoup de doublons d'effet |
| C. Set compétitif moderne (MOUCHOIR CHOIX, VESTE DE COMBAT...) | Profondeur moderne | Le verrouillage des Choix et la Veste demandent de nouvelles mécaniques et une IA. Loin du jeu Gen 1 |

### D2 — Numéros d'objets

| Option | Pour | Contre |
|--------|------|--------|
| **A. Insérer en `$8E`-`$A1` et décaler les étages, comme B8.4 (Recommandé)** | Aucun numéro sauvegardé ne change, car les étages ne sont jamais dans le SAC. Les tables restent contiguës | 20 numéros libres seulement ensuite (`$B0`-`$C3`) |
| B. Prendre les numéros des étages et refaire les menus d'ascenseur | 14 numéros de plus | Travail d'ascenseur hors sujet, à faire plutôt en Batch 11-12 si Johto le demande |
| C. Ajouter après les étages | Rien ne bouge | Les étages entrent dans `NUM_ITEMS` : il leur faut des prix, des pointeurs d'usage et des drapeaux. Fragile |

### D3 — Objets et règles de combat

| Option | Pour | Contre |
|--------|------|--------|
| **A. Actifs dans les deux règles, coupés par câble (Recommandé)** | Un objet se possède, comme une nature ou une Méga-gemme, qui restent actives en GEN 1. L'option GEN 1 ne change que les formules | Un combat GEN 1 n'est plus du « pur Gen 1 » quand le joueur équipe ses POKéMON |
| B. MODERNE seulement, comme les talents | Règles GEN 1 puristes | Les objets du joueur ne servent plus en GEN 1. Incohérent avec les Méga |
| C. Actifs aussi par câble | Plus riche entre deux 9.0 | Une 8.0 ne connaît pas les objets : les deux consoles calculeraient deux combats différents (désynchronisation) |

### D4 — Donner et prendre

| Option | Pour | Contre |
|--------|------|--------|
| **A. OBJET dans le menu du POKéMON, avec DONNER / PRENDRE / RETOUR (Recommandé)** | Le chemin de Cristal ; ses textes FR existent | Le menu du POKéMON prend une ligne de plus (avec 4 capacités de terrain, il touche le haut de l'écran) |
| B. DONNER dans le SAC seulement | Moins de code | Pas de PRENDRE ; c'est le chemin le moins naturel |
| C. Les deux | Le plus confortable | Plus de code dans des banques pleines. DONNER depuis le SAC est le premier candidat à la coupe |

Ordre du menu (comme Cristal FR) : capacités de terrain, puis STATS, ORDRE, OBJET, RETOUR.

### D5 — Objets des POKéMON sauvages

| Option | Pour | Contre |
|--------|------|--------|
| **A. Taux modernes : 50 % (commun), 5 % (rare), 100 % quand les données le disent ; 60 % / 20 % avec OEIL COMPOSE en tête (Recommandé)** | Les objets rares restent atteignables, et OEIL COMPOSE (PAPILUSION, facile à avoir) a un vrai usage | Plus généreux que la Gen 2 |
| B. Taux de Cristal : 23 % / 2 % | Fidèle à la Gen 2 | Un objet à 2 % est presque introuvable sans OEIL COMPOSE |
| C. Aucun | Simple | Plusieurs objets n'auraient plus de source (BALLE LUMIERE, MASSE OS, POUDRE METAL...) |

### D6 — Objets des dresseurs

| Option | Pour | Contre |
|--------|------|--------|
| **A. Seuls les boss, par une table `boss_items` du même format que `boss_natures` (Recommandé)** | Les champions, la Ligue, le rival et Giovanni deviennent plus riches, pour peu de données | Les dresseurs ordinaires restent sans objet (comme en Gen 2) |
| B. Tous les dresseurs | Plus de variété | 391 dresseurs à remplir, et la difficulté monte partout |
| C. Aucun | Rien à écrire | Les boss ne profitent pas des objets |

Règle :
- avant la Ligue, seul le POKéMON le plus fort de chaque champion tient un objet ;
- le rival en tient un à partir de Sylphe SARL ;
- le Conseil 4, le Maître, Giovanni (y compris en revanche) et les combats d'après-Ligue : toute l'équipe.

Un objet consommé par un dresseur revient au combat suivant.

### D7 — Nombre de talents

Mesure sur les 193 espèces de GX, avec les données PokeAPI.

On écarte d'abord les talents de météo (15), ceux des combats doubles (2) et ceux dont la mécanique manque (Joli Sourire,
Glu, Heavy / Light Metal, Gloutonnerie). On écarte aussi ceux qui coûtent trop ou n'informent que (Miroir Magik, Gaz
Inhibiteur, Imposteur, Fouille, Prédiction, Anticipation, Infiltration, Inconscient).

Il reste 92 talents d'espèce, plus 4 talents de Méga : 96 en tout.

| Option | Pour | Contre |
|--------|------|--------|
| A. Environ 45, l'estimation de la feuille de route | Le moins de travail | 16 espèces n'ont pas leur vrai premier talent ; 131 n'en ont qu'un ; le choix du talent 2 et du talent caché n'a presque plus de sens |
| B. 58, tous les premiers talents | Chaque espèce a son vrai talent 1 | Seuls 51 des 93 seconds talents et 49 des 114 talents cachés existent |
| **C. Les 96, en deux étapes (Recommandé)** | Chaque espèce a ses vrais talents. Les points d'accroche (hooks) sont les mêmes qu'en A et B ; un talent de plus ne coûte qu'une ligne de table, un nom, une description et un test de famille (environ 4 Ko en tout pour l'étape II) | Une étape de plus (B9.10). **Si elle est coupée, on revient à B** : les talents non faits retombent sur le talent 1, sans toucher la sauvegarde ni le câble |

### D8 — Stockage du talent

| Option | Pour | Contre |
|--------|------|--------|
| **A. Bits 5-6 de l'octet de nature = l'emplacement : 0 = déduit, 1 = talent 1, 2 = talent 2, 3 = caché (la disposition de Polished Crystal) (Recommandé)** | Lisible et déterministe. Les POKéMON v4 (bits à 0) n'ont pas besoin de migration. Les nouveaux POKéMON ont toujours 1, 2 ou 3 | Pour les anciens, l'emplacement 0 est déduit : talent 1 ou 2 selon le bit 0 de (DV1 xor DV2 xor ID DRESSEUR haut xor bas) |
| B. Bit 5 = caché, bit 6 = inversion d'un emplacement déduit | Rend aussi la main aux anciens POKéMON | Moins lisible ; le même résultat demande toujours le calcul |
| C. Rien de stocké, tout est déduit | Zéro octet | Pas de talent caché, ni de transmission par l'élevage |

L'emplacement 0 est déduit indépendamment du type de PUISS. CACHEE : pour un dresseur donné, le bit 0 du DV Spécial varie librement.
Un POKéMON chromatique peut donc avoir l'un ou l'autre talent.

### D9 — Sources de talents cachés

| Option | Pour | Contre |
|--------|------|--------|
| **A. Les alphas ont toujours leur talent caché (1 rencontre sur 85) ; l'élevage le transmet à 60 % (règle Gen 6) (Recommandé)** | Donne une vraie valeur aux alphas, sans objet en plus | Un talent caché reste rare au début du jeu |
| B. A, plus PILULE TALENT et PATCH TALENT | Le joueur choisit son talent | 2 numéros d'objet de plus, alors que Johto en manque |
| C. Aucune source | Simple | Les 114 talents cachés ne servent qu'aux boss |

### D10 — Où montrer objet, Ball et talent

| Option | Pour | Contre |
|--------|------|--------|
| **A. Une page 3 « INFOS » après la page 2, par A (B quitte toujours) : OBJET, BALL, TALENT et 3 lignes de description. En règles GEN 1, une ligne en plus : « Actif en MODERNE. » (Recommandé)** | Place pour la description française, rien de déplacé sur les pages 1 et 2 | Un appui de plus pour tout voir |
| B. Talent sur la page 1 (à la place de N°ID / DO), objet sur la page 2 | Pas de page en plus | Pas de description, et l'ID du dresseur disparaît |
| C. Dans le panneau SELECT (DV / EV) | Pas de page en plus | Mélange deux sujets ; le panneau est déjà plein |

### D11 — Talents et règles de combat

Décidé par la feuille de route, confirmé ici :
- les talents agissent seulement en règles MODERNE ;
- ils n'agissent jamais par câble (`ModernRulesActive` répond déjà « Gen 1 » en combat par câble) ;
- leurs effets hors combat suivent la même règle : SYNCHRO, OEIL COMPOSE, CORPS ARDENT, RAMASSAGE.

Option écartée : des talents actifs en GEN 1, ce qui contredit la feuille de route et le but du réglage.

### D12 — Talents des Méga-Évolutions

| Option | Pour | Contre |
|--------|------|--------|
| **A. Ceux des jeux récents ; un talent qui demande la météo ou AMOUR FILIAL est remplacé par le talent normal (Recommandé)** | Une Méga change vraiment le combat, comme en Gen 6 | 4 talents de plus, seulement pour les Méga |
| B. La Méga garde le talent de sa forme normale | Rien à faire | Une Méga perd une partie de son intérêt |

### D13 — Météo

| Option | Pour | Contre |
|--------|------|--------|
| **A. Pas de météo ; talents de remplacement pour 10 espèces (Recommandé)** | Hors du budget de ce batch. Seul l'emplacement est sauvé, donc le vrai talent reviendra avec la météo sans migration | 10 espèces ont un talent provisoire, marqué dans l'annexe |
| B. Ces espèces n'ont pas de talent en attendant | Fidèle aux données | Un trou visible (« TALENT : aucun ») |
| C. Ajouter la météo (DANSE PLUIE, ZENITH, TEMPETESABLE, GRELE...) | Complet | Ces capacités n'existent pas dans GX : capacités, animations, IA, combat. C'est un batch à lui seul |

Talents de remplacement :
- CHETIFLOR, BOUSTIFLOR, EMPIFLOR, JOLIFLOR, PHYLLALI : ENGRAIS ;
- SABELETTE, SABLAIREAU : ARMURBASTON ;
- GIVRALI : ISOGRAISSE.

NOEUNOEUF, NOADKOKO, MAGICARPE, TYRANOCIF, SAQUEDENEU, BOULDENEU, NYMPHALI, MYSTHERBE, ORTIDE et RAFFLESIA ont seulement leur talent
caché d'applicable : il devient leur talent 1.

### D14 — Ball de capture

| Option | Pour | Contre |
|--------|------|--------|
| **A. Code sur 4 bits dans l'octet 25 : 0 = POKé BALL, 1 = SUPER BALL, 2 = HYPER BALL, 3 = MASTER BALL, 4 = SAFARI BALL, 5-15 réservés aux Balls de Johto (Recommandé)** | 0 = POKé BALL, donc les anciens POKéMON, les cadeaux et les échanges en jeu ont une POKé BALL sans migration. Les 4 bits hauts restent libres | - |
| B. Le numéro d'objet entier dans l'octet 25 | Direct | Prend l'octet entier, que le Batch 11 voudra |
| C. Pas de Ball | Rien à faire | La feuille de route la demande |

Règles :
- un oeuf prend la Ball du parent qui donne l'espèce (la femelle, ou celui qui n'est pas METAMORPH) ; MASTER BALL devient POKé BALL (règle Gen 7) ;
- la Ball s'affiche à la page 3 ;
- colorer la Ball de l'animation d'envoi est une option coupable.

### D15 — Version de sauvegarde

| Option | Pour | Contre |
|--------|------|--------|
| **A. v5, à sens unique ; la 8.0 et la 7.0 refusent un fichier de version supérieure à 4 (Recommandé)** | Même chemin que v3 vers v4. Une 8.0 ne lit jamais un SAC qui contient des numéros qu'elle ne connaît pas | Pas de retour en 8.0 : garder une copie du .sav |
| B. Rester en v4 | La 8.0 recharge un fichier 9.0 | Une 8.0 lirait RESTES (`$8E`) comme l'étage B2F : un nom faux, et une utilisation qui peut planter |

### D16 — La PIERRE STASE déjà confiée à la pension (sauvegardes v4)

| Option | Pour | Contre |
|--------|------|--------|
| **A. La migration fait tenir une PIERRE STASE au POKéMON de cette place ; celle du SAC reste (Recommandé)** | Aucune perte. La migration peut être rejouée après une coupure de courant (elle réécrit la même valeur). L'élevage en cours donne le même oeuf | Le joueur a une PIERRE STASE de plus (sans conséquence) |
| B. Déplacer la pierre : retirer celle du SAC | Compte exact | Il faut un ordre d'écriture prouvé sur deux blocs (SAC dans les données principales, place 2 dans le bloc d'extension). Une coupure au mauvais moment perd la pierre |
| C. Ignorer | Rien à faire | L'élevage perd en silence la nature choisie |

### D17 — Câble

| Option | Pour | Contre |
|--------|------|--------|
| **A. Entre deux 9.0, objet, Ball et talent passent. Avec un jeu plus ancien, un POKéMON qui tient un objet est refusé au choix de l'échange, par le chemin de refus de PUISS. CACHEE : « <MON> tient un objet. Retire-le avant l'échange. » (Recommandé)** | Aucun objet perdu | Le joueur doit retirer l'objet |
| B. Ranger l'objet dans le SAC tout seul avant l'envoi | Pas de refus | Cas du SAC plein ; un objet qui bouge sans que le joueur le demande |
| C. Envoyer, et l'objet disparaît | Simple | Perte silencieuse |

Un POKéMON envoyé vers une 8.0 ou une 7.0 perd sa Ball et son talent caché : ces versions remettent à zéro les octets
réservés. S'il revient, il a une POKé BALL et un talent déduit. C'est le même cas que le bonheur envoyé vers Rouge (B8.6) ;
les notes de version le disent.

### D18 — Échanges en jeu

| Option | Pour | Contre |
|--------|------|--------|
| **A. L'objet tenu part avec le POKéMON donné (Gen 2). Le POKéMON reçu n'a pas d'objet, sauf le CANARTICHO de Carmin sur Mer, qui arrive avec un BATON (Recommandé)** | Fidèle, et une source pour le BATON | Le joueur peut perdre un objet par mégarde |
| B. L'objet revient dans le SAC | Pas de perte | Cas du SAC plein ; écart avec la série |

### D19 — Pension et élevage

| Option | Pour | Contre |
|--------|------|--------|
| **A. Règles modernes. Les objets restent tenus pendant la garde. Une PIERRE STASE tenue par un parent (y compris METAMORPH) transmet sa nature ; si les deux en tiennent une, 50/50. La question « Lui confier la PIERRE STASE ? » disparaît (Recommandé)** | Un seul système ; environ 40 octets libérés dans la banque `$15` | Le texte du vieil homme de la Route 5 change |
| B. Garder la question de 7.0 et les bits de `sGXBreedFlags` en plus de l'objet tenu | Rien à changer pour la pension | Deux façons de tenir la même pierre |

### D20 — Méga-gemmes

| Option | Pour | Contre |
|--------|------|--------|
| **A. Elles restent des objets rares dans le SAC, comme en 8.0 (Recommandé)** | La place d'objet tenu reste libre (RESTES et une Méga) ; les sauvegardes 8.0 n'ont rien à changer | Écart avec la Gen 6 |
| B. Tenues, comme en Gen 6 | Fidèle à la Gen 6 | Une Méga ne peut plus tenir d'autre objet ; tout joueur 8.0 doit redonner ses gemmes |

## Held items

### The list

20 new numbers, in this order, plus 3 existing items that gain a held effect. Names are those of Crystal FR, or the
French name for later items, in 13 letters or fewer.

| ID | Constant | Nom | Effect when held | Sources in Kanto | Price |
|----|----------|-----|------------------|------------------|-------|
| `$8E` | `LEFTOVERS` | RESTES | end of turn: +1/16 max HP | hidden in the Celadon Diner (a nod to Gold / Silver / Crystal); RONFLEX x2 and GOINFREX 100 % | 4 000 (not sold) |
| `$8F` | `BERRY` | BAIE | HP <= 1/2: +10 HP, eaten | Celadon 5F, battle clerk; RATTATAC, PIKACHU, the RONDOUDOU line 50 %; RAMASSAGE | 100 |
| `$90` | `GOLD_BERRY` | BAIE DOREE | HP <= 1/2: +30 HP, eaten | Celadon 5F, battle clerk; RATTATAC 5 % | 400 |
| `$91` | `MIRACLEBERRY` | BAIE MIRACLE | cures any status and confusion, eaten | Celadon 5F, battle clerk; MEW 100 % | 800 |
| `$92` | `FOCUS_BAND` | BANDEAU | 10 % (26/256): survives a KO with 1 HP | the Karate Master of the Saffron Dojo, once, after the fight; the MACHOC line 5 % | 4 000 |
| `$93` | `QUICK_CLAW` | VIVE GRIFFE | 20 % (51/256): moves first within its priority | Game Corner (2 000 coins); MIAOUSS, PERSIAN, SABELETTE 5 % | 4 000 |
| `$94` | `SCOPE_LENS` | LENTILSCOPE | critical stage +1 (GEN 1 rules: threshold x2) | Game Corner (2 000 coins) | 4 000 |
| `$95` | `BRIGHTPOWDER` | POUDRE CLAIRE | the foe's accuracy x0.9 | hidden item, Seafoam Islands | 4 000 |
| `$96` | `EXPERT_BELT` | CEINTURE PRO | super-effective hits x1.2 | Celadon 5F, post-League clerk (after the 21 mints: 24 lines, the list's maximum) | 10 000 |
| `$97` | `LIFE_ORB` | ORBE VIE | damage x1.3; the holder loses 1/10 max HP per damaging move | Celadon 5F, post-League clerk | 10 000 |
| `$98` | `SHELL_BELL` | GRELOT COQUE | heals 1/8 of the damage it deals | Celadon 5F, post-League clerk | 10 000 |
| `$99` | `LIGHT_BALL` | BALLE LUMIERE | PIKACHU: Attack and Sp. Atk x2 | PIKACHU 5 % | 1 000 |
| `$9A` | `LUCKY_PUNCH` | POING CHANCE | LEVEINARD: critical stage +2 | LEVEINARD 50 % (Gen 5+ data) | 1 000 |
| `$9B` | `STICK` | BATON | CANARTICHO: critical stage +2 | CANARTICHO 5 %; the in-game trade CANARTICHO | 1 000 |
| `$9C` | `THICK_CLUB` | MASSE OS | OSSELAIT, OSSATUEUR: Attack x2 | OSSELAIT, OSSATUEUR 5 % | 1 000 |
| `$9D` | `METAL_POWDER` | POUDRE METAL | METAMORPH not transformed: Defense x2 | METAMORPH 5 % | 1 000 |
| `$9E` | `LUCKY_EGG` | OEUF CHANCE | EXP x1.5 | LEVEINARD, LEUPHORIE 5 %; a new Oak aide on Route 18 Gate 2F (100 species caught) | 10 000 |
| `$9F` | `AMULET_COIN` | PIECE RUNE | prize money x2 if the holder was sent out | a new Oak aide on Route 16 Gate 2F (40 species) | 10 000 |
| `$A0` | `SMOKE_BALL` | BOULE FUMEE | always escapes a wild battle | Game Corner (800 coins); SMOGO, SMOGOGO 5 % | 4 000 |
| `$A1` | `SOOTHE_BELL` | GRELOT ZEN | happiness gains x1.5 | a member of the Vermilion Fan Club, once | 4 000 |
| `$78` | `EVERSTONE` | PIERRE STASE | blocks evolutions by level, happiness, trade and Tyrogue's stats (a stone used from the bag still works); at the Day Care, passes on the nature | the old man of Route 5 (unchanged); RACAILLOU 5 %. **No longer a key item** | 3 000 |
| `$59` | `KINGS_ROCK` | ROCHE ROYALE | 10 % (26/256) flinch on damaging moves that cannot already flinch | Celadon 4F (unchanged); PTITARD's evolutions, RAMOLOSS's 5 % | unchanged |
| `$54` | `METAL_COAT` | PEAU METAL | Steel moves x1.2 | Celadon 4F (unchanged); MAGNETI, MAGNETON, MAGNEZONE, STEELIX 5 % | unchanged |
| `$5A` | `DRAGON_SCALE` | ECAILLE DRACO | none (none in the later games either) | Celadon 4F; HYPOTREMPE, MINIDRACO, DRABY lines 5 % | unchanged |

Notes on the table:
- **Prices** are those of PokeAPI for items that are not sold: an item sells for half its price. The prices of the 3 berries and of the 3 post-League items are GX choices.
- **The Game Corner** gets a 4th prize window, "OBJETS", next to the other three. B9.6 checks the counter tile before adding the `bg_event`; if the tile does not fit, the 3 items go to the 4F clerk instead.
- **Evolution items stay usable from the bag**, as in 8.0: ROCHE ROYALE, PEAU METAL and ECAILLE DRACO evolve by use. Evolving by a trade while holding the item is not added.

Held-item rules (Gen 2 unless noted):
- **What can be held.** Any item that is not a key item, a TM / HM or a Mega Stone. Badges and floors are not items.
- **Eggs** cannot hold an item. OBJET is not in an egg's menu.
- **Used-up items are lost.** For the player, a berry eaten in battle is gone from the Pokémon (Gen 2). An enemy trainer's item comes back at the next fight.
- **Catching.** A caught wild Pokémon keeps its item.
- **The PC.** A Pokémon keeps its item in a box. Releasing it from the PC puts its item in the bag first. If the bag is full, the release is refused with "Le SAC est plein."
- **In battle**, items work under both rule sets ([D3](#d3--objets-et-règles-de-combat)) and never in a link battle (`HeldItemsActive` returns "no" when `wLinkState` is `LINK_STATE_BATTLING`).

### Wild holds

The table is generated once from PokeAPI `pokemon_items.csv` and kept to the 23 items above. For each species, it takes the
first data found in this order:
1. FireRed / LeafGreen (Kanto);
2. HeartGold / SoulSilver (Gen 2 species);
3. later games.

Snorlax uses the Gen 2 and Gen 4+ data (100 % RESTES), and Chansey uses the Gen 5+ data.

| Espèce | 50 % | 5 % |
|--------|------|-----|
| RATTATAC | BAIE | BAIE DOREE |
| PIKACHU | BAIE | BALLE LUMIERE |
| RAICHU, PICHU | - | BAIE |
| RONDOUDOU, GRODOUDOU, TOUDOUDOU | BAIE | - |
| MIAOUSS, PERSIAN, SABELETTE | - | VIVE GRIFFE |
| TETARTE, TARTARD, TARPAUD, RAMOLOSS, FLAGADOSS, ROIGADA | - | ROCHE ROYALE |
| MACHOC, MACHOPEUR, MACKOGNEUR | - | BANDEAU |
| RACAILLOU | - | PIERRE STASE |
| MAGNETI, MAGNETON, MAGNEZONE, STEELIX | - | PEAU METAL |
| CANARTICHO | - | BATON |
| OSSELAIT, OSSATUEUR | - | MASSE OS |
| SMOGO, SMOGOGO | - | BOULE FUMEE |
| LEVEINARD | POING CHANCE | OEUF CHANCE |
| LEUPHORIE | - | OEUF CHANCE |
| METAMORPH | - | POUDRE METAL |
| HYPOTREMPE, HYPOCEAN, HYPOROI, MINIDRACO, DRABY, DRACKHAUS, DRATTAK | - | ECAILLE DRACO |
| RONFLEX, GOINFREX | RESTES 100 % | - |
| MEW | BAIE MIRACLE 100 % | - |

How the roll works:
- **When.** At `LoadEnemyMonData`, for wild battles only, static encounters included. One `Random` gives 50 % for the common item, the next 5 % for the rare one.
- **OEIL COMPOSE.** With it on the lead Pokémon, under MODERN rules, the rates are 60 % / 20 %.
- **Data.** Two bytes per species, about 400 bytes, in a floating section.

### Battle texts (French)

The Crystal FR texts are reused where they exist (`pokecrystal-mobile-fra/data/text/battle.asm`):

| Item | Text |
|------|------|
| RESTES, BAIE, BAIE DOREE | "<MON> / récupère avec / RESTES!" (`RecoveredUsingText`) |
| BANDEAU | "<MON> / protégé par / BANDEAU!" (`HungOnText`) |
| BAIE MIRACLE | Crystal FR's status-cure texts |

The modern items get Gen 4-style lines:
- ORBE VIE: "<MON> / perd un peu de PV!"
- GRELOT COQUE: "<MON> / récupère des PV / avec GRELOT COQUE!"
- VIVE GRIFFE: "<MON> / est rapide grâce / à VIVE GRIFFE!"

### Party menu (UI)

The Pokémon menu reads, from the top: field moves, STATS, ORDRE, OBJET, RETOUR. OBJET opens DONNER / PRENDRE / RETOUR.

Texts from Crystal FR `data/text/common_2.asm`:
- `_PokemonHoldItemText` "<MON> tient / <ITEM>.";
- `_PokemonNotHoldingText` "<MON> ne / tient rien.";
- `_PokemonTookItemText` "Pris <ITEM> / de <MON>.";
- `_PokemonAskSwapItemText`, `_PokemonSwapItemText`, `_ItemCantHeldText` "Cet objet ne peut / être tenu.";
- `_ItemStorageFullText`.

**DONNER.** It opens the bag. A key item, a TM or a Mega Stone gives "Cet objet ne peut être tenu." If the Pokémon already
holds an item, the game offers a swap: the old item goes back to the bag in the same step, and "Le SAC est plein." is
checked before anything moves.

**PRENDRE.** It gives "Pris RESTES de ONIX." With an empty hand, "ONIX ne tient rien." With a full bag, "Le SAC est plein."

**Optional, first to be cut:**
- DONNER in the bag's item menu (USE / GIVE / TOSS);
- an item mark in the party list.

## Abilities

### Storage and choice of the slot

- **Storage.** Bits 5-6 of byte 23 (`MON_NATURE`). `ABILITY_SLOT_MASK` is `%01100000`; the values are 0 (derived), 1, 2 and 3 (hidden). `NATURE_MASK` (`%00011111`) already ignores them.
- **Derived slot (0).** Used for v4 and older Pokémon. It is slot 1, or slot 2 when the species has one and bit 0 of `DV1 ^ DV2 ^ OTID_hi ^ OTID_lo` is set.
- **Missing ability.** A slot that points to an ability the species lacks (no slot 2, no hidden, or a Stage II ability not built) falls back to slot 1.
- **New Pokémon** always get 1, 2 or 3. The value is set by `GetNewMonAbilitySlot`, called from the one routine that fills the GX bytes of a new Pokémon (B9.3):

| Origin | Slot |
|--------|------|
| Wild, static, gift | 1 or 2 at random (1 when the species has no slot 2) |
| Alpha | 3 when the species has a hidden ability, else as wild (B9.10; until then as wild) |
| Egg | the parent that gives the species: hidden at 60 % if it has it, else its slot at 80 %, else the other (B9.10; until then at random) |
| Regular trainer | bit 0 of (species xor trainer number xor party index) + 1: the same at each fight |
| Boss | bits 5-6 of its `boss_natures` byte; 0 there means as regular |
| In-game trade | 1 |

A mint (B8.4) and every other writer of `MON_NATURE` keep bits 5-6: B9.3 checks every writer with a grep and a test.

### Display

**The status screen.** A page 3 "INFOS" ([D10](#d10--où-montrer-objet-ball-et-talent)):

```
 ONIX          No.095
 OBJET/  RESTES
 BALL/   SUPER BALL
 TALENT/ FERMETE
  Survit à un coup
  avec 1 PV s'il a
  tous ses PV.
  Actif en MODERNE.   (GEN 1 rules only)
```

- The sketch is the plan's; the built layout (rows, "(Actif en MODERNE)" note, "---" for no item) is in [status-page3.md](status-page3.md).
- A hidden ability shows "TALENT CACHE/".
- Descriptions are 3 lines of 18 characters, written from the French PokeAPI flavour text (Gen 8-9) and shortened by hand. They are checked by `tools/gx/check_text.py`.

**In battle.** Gen 3-4-style messages:
- "INTIMIDATION de / ARBOK baisse / l'ATTAQUE de / PIKACHU!"
- "MEWTWO exerce / une PRESSION!"
- "BRISE MOULE de / LEVIATOR!"
- "L'ennemi est tendu / et ne peut plus / manger de BAIE!" (TENSION)

An ability that blocks an effect says so ("ONIX tient bon / grâce à FERMETE!"). A passive modifier says nothing.

### Rules

- **When an ability works.**
  - It works only when `AbilitiesActive` says so, which is `ModernRulesActive`.
  - That covers both the battle and the field effects.
  - It never works in a link battle, because `ModernRulesActive` already returns "Gen 1" there.
- **The cache.**
  - The ability of each side is cached in WRAM at send-out (`wPlayerAbility`, `wEnemyAbility`; 0 = none).
  - It is cached again at a Mega Evolution, and when TRACE copies an ability.
- **Mold Breaker.** BRISE MOULE ignores the target's abilities flagged "breakable". This is one flag byte per ability, as in Polished Crystal's `data/abilities/flags.asm`.
- **The trainer AI.** The Smart AI treats an immunity ability as "no effect" (for example, Ground into LEVITATION). It knows nothing else about abilities.

### The 96 abilities by family

- **Stage.** I = Batch step B9.8; II = B9.10, the part that can be cut.
- **Species.** The count is "normal / hidden": how many GX species have it in a normal slot, and how many as hidden.
- **Hook.** The italic line under each family names the hook it uses ([table](#hook-points)).
- **RAMASSAGE.** It is a stage I ability with no battle effect, so it comes with the field effects in B9.10.

| Talent | Étape | Espèces | Effect |
|--------|-------|---------|--------|
| **Immunités de type** | | | *MoveHitTest* |
| ABSORBE-EAU | I | 6 / 0 | Water moves heal 1/4 HP instead of hitting |
| ABSORBE-VOLT | I | 1 / 0 | Electric moves heal 1/4 HP |
| TORCHE | I | 7 / 0 | Fire immunity; then its Fire moves x1.5 |
| PARATONNERRE | I | 5 / 5 | Electric immunity, Sp. Atk +1 |
| MOTORISE | I | 1 / 0 | Electric immunity, Speed +1 |
| PEAU SECHE | II | 2 / 1 | Water heals 1/4 HP, Fire taken x1.25 (weather part dropped) |
| LEVITATION | I | 4 / 0 | Ground immunity |
| ANTI-BRUIT | I | 4 / 0 | sound-move immunity |
| ENVELOCAPE | II | 0 / 3 | powder-move immunity |
| MOITEUR | I | 6 / 5 | EXPLOSION / DESTRUCTION fail on both sides |
| PEAU MIRACLE | II | 0 / 1 | status moves aimed at it: 50 % accuracy |
| **Immunités de statut** | | | *status infliction* |
| ECHAUFFEMENT | I | 3 / 0 | no paralysis |
| INSOMNIA | I | 2 / 0 | no sleep (REPOS fails) |
| ESPRIT VITAL | I | 3 / 7 | no sleep |
| VACCIN | I | 1 / 0 | no poison |
| IGNIFU-VOILE | I | 2 / 0 | no burn |
| TEMPO PERSO | I | 5 / 0 | no confusion, Intimidate immunity (Gen 8) |
| BENET | I | 7 / 0 | Intimidate immunity (Gen 8; no Attract in GX) |
| ATTENTION | I | 9 / 5 | no flinch, Intimidate immunity (Gen 8) |
| ECRAN POUDRE | I | 3 / 0 | the foe's secondary effects do not apply to it |
| **Gardes de stats** | | | *StatModifierDownEffect* |
| CORPS SAIN | I | 2 / 0 | the foe cannot lower its stats |
| HYPER CUTTER | I | 3 / 0 | Attack cannot be lowered |
| COEUR DE COQ | II | 0 / 3 | Defense cannot be lowered |
| REGARD VIF | I | 7 / 0 | accuracy cannot be lowered; ignores the foe's evasion |
| LUMIATTIRANCE | I | 2 / 0 | as REGARD VIF (Gen 9 effect) |
| **Réactions de stats** | | | *post-damage, stat drop, faint* |
| ACHARNE | II | 0 / 4 | a stat lowered by the foe: Attack +2 |
| BATTANT | I | 3 / 0 | a stat lowered by the foe: Sp. Atk +2 |
| COLERIQUE | II | 3 / 0 | takes a critical hit: Attack to +6 |
| COEUR NOBLE | II | 0 / 2 | hit by Dark: Attack +1 |
| PHOBIQUE | I | 0 / 1 | hit by Bug / Ghost / Dark, or Intimidated: Speed +1 |
| ARMUROUILLEE | II | 0 / 5 | hit by a physical move: Defense -1, Speed +2 |
| IMPASSIBLE | II | 1 / 5 | flinches: Speed +1 |
| IMPUDENCE | II | 0 / 3 | knocks out a foe: Attack +1 |
| PIEDS CONFUS | II | 3 / 2 | confused: foe accuracy x0.5 |
| **Contact et coups reçus** | | | *post-damage* |
| STATIK | I | 7 / 1 | contact: 30 % paralysis |
| POINT POISON | I | 7 / 0 | contact: 30 % poison |
| CORPS ARDENT | I | 3 / 3 | contact: 30 % burn; field: eggs hatch twice as fast |
| POSE SPORE | I | 2 / 1 | contact: 30 % poison, paralysis or sleep |
| CORPS MAUDIT | I | 1 / 0 | hit: 30 % disables the move |
| BOOM FINAL | II | 0 / 2 | knocked out by contact: the attacker loses 1/4 HP |
| TOXITOUCHE | II | 0 / 2 | its contact moves: 30 % poison |
| SUINTEMENT | II | 2 / 0 | draining moves and VAMPIGRAINE hurt the drainer |
| PUANTEUR | I | 2 / 3 | its damaging moves: 10 % flinch |
| **Bonus à 1/3 PV** | | | *damage* |
| ENGRAIS | I | 3 / 0 | Grass x1.5 at HP <= 1/3 |
| BRASIER | I | 3 / 0 | Fire x1.5 at HP <= 1/3 |
| TORRENT | I | 3 / 0 | Water x1.5 at HP <= 1/3 |
| ESSAIM | I | 3 / 0 | Bug x1.5 at HP <= 1/3 |
| **Attaque** | | | *damage, MoveHitTest, multi-hit, side effects* |
| CRAN | I | 7 / 1 | statused: Attack x1.5, the burn cut ignored |
| TECHNICIEN | II | 5 / 2 | power <= 60: x1.5 |
| SANS LIMITE | II | 0 / 7 | moves with a secondary effect x1.3, effect removed |
| AGITATION | II | 0 / 6 | Attack x1.5, physical accuracy x0.8 |
| POING DE FER | II | 1 / 0 | punch moves x1.2 |
| TEMERAIRE | II | 1 / 3 | recoil and crash moves x1.2 |
| ADAPTABILITE | I | 2 / 0 | STAB x2 instead of x1.5 |
| RIVALITE | II | 6 / 0 | same gender x1.25, opposite x0.75 |
| SNIPER | I | 3 / 3 | critical hits x1.5 more |
| LENTITEINTEE | II | 2 / 1 | not very effective hits x2 |
| ANALYSTE | II | 0 / 8 | moves last: x1.3 |
| PEAU FEERIQUE | I | 0 / 1 | Normal moves become Fairy, x1.2 |
| PEAU CELESTE | II | 0 / 0 | Normal moves become Flying, x1.2 (Mega) |
| MEGA BLASTER | II | 0 / 0 | pulse moves x1.5 (Mega) |
| GRIFFE DURE | II | 0 / 0 | contact moves x1.3 (Mega) |
| QUERELLEUR | II | 1 / 0 | Normal and Fighting hit Ghost; Intimidate immunity |
| OEIL COMPOSE | I | 2 / 0 | accuracy x1.3; field: wild items 60 % / 20 % |
| ANNULE GARDE | II | 3 / 0 | every move by or at it hits |
| MULTI-COUPS | II | 2 / 0 | multi-hit moves hit 5 times |
| SERENITE | II | 3 / 0 | secondary effect chances x2 |
| BRISE MOULE | II | 1 / 0 | ignores the target's breakable abilities |
| **Défense** | | | *damage, survive, crit, recoil, residual* |
| ISOGRAISSE | I | 4 / 0 | Fire and Ice taken x0.5 |
| FILTRE | II | 2 / 0 | super-effective taken x0.75 |
| SOLIDE ROC | II | 1 / 0 | super-effective taken x0.75 |
| MULTIECAILLE | II | 0 / 1 | at full HP: damage taken x0.5 |
| ECAILLE SPE. | II | 0 / 2 | statused: Defense x1.5 |
| ARMURBASTON | I | 2 / 2 | no critical hits |
| COQUE ARMURE | I | 7 / 0 | no critical hits |
| FERMETE | I | 11 / 0 | survives at 1 HP from full HP; OHKO moves fail |
| GARDE MAGIK | I | 3 / 3 | no indirect damage (poison, burn, VAMPIGRAINE, recoil, ORBE VIE) |
| TETE DE ROC | I | 15 / 0 | no recoil (not LUTTE) |
| **Entrée et sortie** | | | *send-out, withdraw* |
| INTIMIDATION | I | 8 / 0 | on entry: foe Attack -1 |
| TELECHARGE | II | 3 / 0 | on entry: Attack or Sp. Atk +1 against the lower defence |
| CALQUE | I | 2 / 0 | on entry: copies the foe's ability |
| PRESSION | I | 5 / 0 | foe moves cost 2 PP |
| TENSION | I | 0 / 7 | the foe cannot eat its berry |
| MEDIC NATURE | I | 5 / 0 | status cured on switch-out |
| REGE-FORCE | I | 0 / 5 | heals 1/3 HP on switch-out |
| **Fin de tour, vitesse, fuite** | | | *residual, turn order, escape, sleep* |
| MUE | I | 7 / 0 | end of turn: 1/3 chance to cure its status |
| RECOLTE | I | 0 / 2 | end of turn: 50 % to get its eaten berry back |
| PIED VELOCE | II | 0 / 1 | statused: Speed x1.5, the paralysis cut ignored |
| DELESTAGE | II | 0 / 1 | its item used up: Speed x2 |
| MATINAL | I | 3 / 0 | sleeps half as long |
| FUITE | I | 7 / 4 | always escapes a wild battle |
| PIEGE SABLE | I | 2 / 0 | grounded foes cannot flee or switch |
| MARQUE OMBRE | II | 0 / 0 | foes cannot flee or switch (Mega) |
| MAGNEPIEGE | I | 3 / 0 | Steel foes cannot flee or switch |
| SYNCHRO | I | 6 / 0 | passes burn, paralysis and poison back; field: 50 % wild nature = its own |
| RAMASSAGE | I | 2 / 0 | field: 10 % after a battle to pick up an item if it holds none |

### Mega Evolution abilities

| Méga | Talent |
|------|--------|
| FLORIZARRE | ISOGRAISSE |
| DRACAUFEU X | GRIFFE DURE |
| DRACAUFEU Y | SECHERESSE (weather, B9.13) |
| TORTANK | MEGA BLASTER |
| DARDARGNAN | ADAPTABILITE |
| ROUCARNAGE | ANNULE GARDE |
| ALAKAZAM | CALQUE |
| FLAGADOSS | COQUE ARMURE |
| ECTOPLASMA | MARQUE OMBRE |
| KANGOUREX | AMOUR FILIAL (B9.14) |
| SCARABRUTE | PEAU CELESTE |
| LEVIATOR | BRISE MOULE |
| PTERA | GRIFFE DURE |
| MEWTWO X / Y | IMPASSIBLE / INSOMNIA |
| STEELIX | FORCE SABLE (weather, B9.13) |
| CIZAYOX | TECHNICIEN |
| TYRANOCIF | SABLE VOLANT (weather, B9.13) |
| GALEKING | FILTRE |
| DRATTAK | PEAU CELESTE |

The Mega abilities are the real ones (addendum, step B9.12). A Mega ability is built with its stage (II, III or IV); until then, `GetMegaAbility` answers 0 and a Mega keeps its own ability.

### Abilities that are not kept

**None any more.** The 30 abilities this section used to leave out (weather, double battles, missing mechanic, cost or
information only) are all kept: see [batch9-abilities-complete.md](batch9-abilities-complete.md) (the user decision "tous les
talents comme les jeux modernes", 2026-12-02). Their numbers are 97-127.

The full assignment for all 193 species is in [Appendix A](#appendix-a--abilities-of-every-species).

## Capture ball

- **Where it is stored.** Byte 25, bits 0-3 (`MON_BALL`, `BALL_MASK %00001111`). Bits 4-7 of byte 25 and all of byte 26 stay 0, reserved for Batch 11. A high byte for 16-bit species is the obvious use of byte 26.
- **Codes.** 0 POKé BALL, 1 SUPER BALL, 2 HYPER BALL, 3 MASTER BALL, 4 SAFARI BALL, 5-15 reserved for the Johto balls. Johto's are LEVEL, APPAT, LUNE, AMI, LOVE, MASSE, SPEED, COMPET and PARC: 9 codes, so 2 stay free.
- **Writing it.**
  - `ItemUseBall` records the ball used.
  - `GetNewMonBall` writes it when the caught Pokémon goes to the party or, if the party is full, to a box.
  - Any other origin writes 0: gifts, in-game trades, static encounters given by script, and every v4 or older Pokémon.
  - An egg takes the ball of the parent that gives the species. A MASTER BALL there becomes a POKé BALL.
- **Display.** Page 3 "BALL/". A coloured ball in the send-out animation is a cut candidate, not planned.
- **Cable.** It travels in a reserved byte of the v4 side channel (see [Link](#link-cable)).

## Technical design

### Room: Battle Core, tight banks and the `rst $30` hook

Measured at `a2b2e6f0`:

| Bank | Free | What Batch 9 needs there |
|------|------|--------------------------|
| ROM0 | 376 | the hook dispatcher |
| `$0f` Battle Core (`core.asm` with `effects.asm`) | **239** | about 30 hook sites and their glue |
| `$03` (`add_mon.asm`, `item_effects.asm`) | 15 | new-mon GX bytes, the ball at capture |
| `$04` (`status_screen.asm`, `start_sub_menus.asm`, `party_menu.asm`, `end_of_battle.asm`) | 7 | page 3, the OBJET entry, Pickup |
| `$0b` (`breeding.asm`) | 128 | Everstone, the egg's ball and ability |
| `$0e` (`evos_moves.asm`, `trainer_ai.asm`) | 62 | Everstone, the AI immunity |
| `$14` (`init_battle_variables.asm`, `prize_menu.asm`, Mega Evolution) | 43 | clearing the new battle bytes, the 4th prize window, the Mega ability |
| `$15` (`experience.asm`, the Day Care keepers) | 13 | Lucky Egg (the keepers free about 40) |
| `$1a` (`decrement_pp.asm`) | 0-1 | nothing: Pressure hooks the caller in the Battle Core |
| `$1d` Natures (`natures.asm`, `link_gx.asm`, boss natures) | **3** | the cable, Synchronize, the boss items |
| `$25` (`bills_pc.asm`) | 4 | release returns the item |
| `$32` Status Screen GX | 0 | nothing (page 3 is a new section) |
| `$3d` Happiness (`UpgradeGXSave`, `SetHappinessMovePower`, `ChangeHappiness`) | 8 | the v5 step, Soothe Bell, Pixilate / Aerilate |
| floating ROMX | 983 123 (58 empty banks `$45`-`$7e`) | all the new code and data |

A `callfar` costs 8 bytes and clobbers `a`, `b` and `hl`. That is too much for these banks.

**The fix is a ROM0 dispatcher on the free vector `rst $30`.** The gap `$002c`-`$003f` is free, and `rst $38` stays the crash vector.

```mermaid
sequenceDiagram
    participant S as Hook site (any bank)<br/>rst $30 / db HOOK_ID
    participant D as GXHookDispatch (ROM0, ~50 B)
    participant T as Hook table (bank "GX Hooks")<br/>3 bytes per id: bank, address
    participant H as Hook routine (any floating bank)
    S->>D: rst $30 (pushes the address of the id byte)
    D->>D: save a; read the id; return address +1
    D->>T: switch to the table bank, read bank and address
    D->>H: switch bank (hLoadedROMBank first, as Bankswitch), call with a, bc, de, hl as at the site
    H-->>D: ret (a, f and the registers its contract names)
    D-->>S: restore the caller's bank, return after the id byte
```

What each part costs:
- **A hook site** is 2 bytes. A site that needs a flag back reads `f` after the `rst`.
- **The table** has up to 255 ids, 3 bytes each, in one floating bank.
- **The dispatcher** never touches `SVBK` (the WRAM bank-1 trap). It updates `hLoadedROMBank` before `rROMB`, so an interrupt in the middle restores the right bank.

**Battle Core room (B9.2).** Four rarely used move effects leave the Battle Core and are replaced by 3-byte stubs (`rst $30`, id, `ret`):
- `SwitchAndTeleportEffect`, 201 bytes;
- `MimicEffect`, 138;
- `DisableEffect`, 127;
- `BideEffect`, 50.

The goal is 640 or more bytes free. If that is not enough, `TypeEffects` (361) follows with its reader. Their calls back into
the Battle Core become `callfar` in the new bank.

**Tight banks (B9.1).** Each bank that Batch 9 hooks must reach 16 or more free bytes. (B9.1 measured that the free bytes of a
bank do not limit its floating sections: see [B9.1 as built](#b91-as-built).)
- **Bank `$1d`.** `boss_natures.asm` and `FindBossNature` (about 430 bytes) move to a new floating section "Boss Data", called through the hook. Its later neighbour is `boss_items.asm`.
- **Bank `$3d`.** One routine of `happiness.asm` that the save step does not need moves out. B9.1 measures to pick it.
- **Other banks** are moved only if a step's budget below shows less than 16 bytes.

### Hook points

| Hook | Where | Step | Used by |
|------|-------|------|---------|
| Move loader | `SetHappinessMovePower` (already the end of `LoadMoveStats`, 0 Battle Core bytes) | B9.8 | PEAU FEERIQUE, PEAU CELESTE, the per-move side-effect mode (SANS LIMITE, SERENITE, ECRAN POUDRE) |
| Damage | after `AdjustDamageForMoveType` | B9.5, B9.8 | type and species items, CEINTURE PRO, ORBE VIE, pinch abilities, attacker and defender modifiers |
| Hit test | start of `MoveHitTest` | B9.5, B9.8 | POUDRE CLAIRE, type immunities and absorbs, ANNULE GARDE, OEIL COMPOSE, REGARD VIF |
| Critical | `CriticalHitTest`, both rule paths | B9.5, B9.8 | LENTILSCOPE, POING CHANCE, BATON, ARMURBASTON, COQUE ARMURE, SNIPER |
| Survive | `ApplyDamageToEnemyPokemon` / `...PlayerPokemon` | B9.5, B9.8 | BANDEAU, FERMETE |
| After damage | after the damage text | B9.5, B9.8 | ROCHE ROYALE, GRELOT COQUE, ORBE VIE recoil, contact abilities, stat reactions, BOOM FINAL |
| End of turn | `HandlePoisonBurnLeechSeed` | B9.5, B9.8 | RESTES, berries, MUE, RECOLTE, GARDE MAGIK |
| Send-out | `SendOutMon`, `EnemySendOut` | B9.5, B9.8 | the item and ability cache, INTIMIDATION, TELECHARGE, CALQUE, PRESSION, TENSION, PIECE RUNE participation |
| Withdraw | `SwitchPlayerMon` and the enemy switch | B9.8 | MEDIC NATURE, REGE-FORCE |
| Status | `FreezeBurnParalyzeEffect`, `PoisonEffect`, `SleepEffect`, `ConfusionSideEffect` | B9.8 | status immunities, SYNCHRO |
| Stat drop | `StatModifierDownEffect` | B9.8 | CORPS SAIN and the guards, ACHARNE, BATTANT |
| Recoil | `RecoilEffect` | B9.8 | TETE DE ROC, GARDE MAGIK, TEMERAIRE |
| PP | the caller of `DecrementPP` in the Battle Core (bank `$1a` is full) | B9.8 | PRESSION |
| Turn order | the speed comparison | B9.5, B9.8 | VIVE GRIFFE, PIED VELOCE, DELESTAGE |
| Escape | `TryRunningFromBattle`, switch | B9.5, B9.8 | BOULE FUMEE, FUITE, PIEGE SABLE, MARQUE OMBRE, MAGNEPIEGE |
| Explosion, OHKO, multi-hit | `ExplodeEffect`, `OneHitKOEffect`, `TwoToFiveAttacksEffect` | B9.8 | MOITEUR, FERMETE, MULTI-COUPS |
| Drain | `DrainHPEffect`, Leech Seed | B9.8 | SUINTEMENT |
| Faint | `HandleEnemyMonFainted` / `HandlePlayerMonFainted` | B9.8 | IMPUDENCE |
| Experience | `GainExperience` (bank `$15`) | B9.5 | OEUF CHANCE |
| Prize money | end of trainer battle | B9.5 | PIECE RUNE |
| Wild data | `LoadEnemyMonData` | B9.5 | wild item roll |
| Trainer data | `ReadTrainer` / boss natures | B9.5 | boss items |
| New Pokémon | one `InitMonGXBytes` call where a Pokémon is created (`_AddPartyMon`, `_AddEnemyMonToPlayerParty`, `SendNewMonToBox`) | B9.3 | item (B9.5), ball (B9.7), ability slot (B9.4, B9.10) |
| Evolution | `TryEvolvingMon` | B9.6 | PIERRE STASE |
| Happiness | `ChangeHappiness` | B9.6 | GRELOT ZEN |
| Wild nature | `PickEnemyMonDVsAndNature` | B9.10 | SYNCHRO (50 %) |
| Hatching | the egg step counter | B9.10 | CORPS ARDENT |
| After battle | `end_of_battle.asm` | B9.10 | RAMASSAGE |
| AI | `AIEnemyTrainerChooseMoves` (Smart AI) | B9.8 | immunity abilities |
| Mega | the Mega Evolution routine | B9.10 | re-reads the ability |

Data generated by `tools/gx/gen_abilities.py` (B9.4) from the pinned PokeAPI CSV files:
- `data/pokemon/abilities.asm`: 3 bytes per species index;
- `data/abilities/names.asm`;
- `data/abilities/descriptions.asm`;
- `data/abilities/flags.asm`: breakable, and the family bits;
- `data/moves/flags.asm`: one byte per move, with the contact, sound, punch, pulse and powder bits.

### WRAM

The battle union `wMiscBattleData` (`$CC5B`-`$CD0F`) is exactly full. The new bytes come from the 14 reserved WRAM0 bytes
after `wLinkSharedLastMove` (`ds 14 ; free (GX)`). B9.3 declares all of them at once, so later steps never edit
`ram/wram.asm` in parallel.

| Byte | Use | Cleared |
|------|-----|---------|
| `wBattleMonItem`, `wEnemyMonItem` | the held item of each active Pokémon. For a wild Pokémon, the only copy: it goes into the caught Pokémon | at battle start (`InitBattleVariables` does not reach them), at send-out |
| `wPlayerAbility`, `wEnemyAbility` | the effective ability, 0 when abilities are off | at send-out, Mega, Trace |
| `wBattleGXFlags` | TORCHE player / enemy, DELESTAGE player / enemy, PIECE RUNE participation, side effect suppressed for the current move, 2 free bits | at battle start |
| `wBattleGXFlags2` | the berry eaten by each side for RECOLTE (2 bits each: none, BAIE, BAIE DOREE, BAIE MIRACLE), 4 free bits | at battle start |
| `wBattleGXFlags3` | B9.13: the weather's two "arrived" bits (a new byte, taken from the free bytes after `wBattleWeather`; B9.10 and B9.14 need the free bits of the two bytes above); `wBattleGXFlags4` is reserved for B9.14 (BOUNCING, GAZ INHIBIT.) | at battle start |
| `wLinkSharedLastItem` | the last item number both cable partners know (0 = a partner older than 9.0) | at each cable session |

That uses 7 of the 14 bytes and leaves 7 for Johto. (As built, B9.3 declares 9, with `wCaptureBall` and `wBattleWeather`, and leaves 5: [B9.3 as built](#b93-as-built).) The ball of a capture is passed in a register to `GetNewMonBall`. If
`wCurItem` does not survive until then, B9.7 takes an 8th byte.

### Save v5

**Struct.** Box Pokémon are still 33 bytes and party Pokémon 44. Only the meaning of reserved bits changes:

| Byte | v4 | v5 |
|------|----|----|
| 7 | happiness | unchanged |
| 23 `MON_NATURE` | bit 7 = v4 marker, bits 0-4 = nature, bits 5-6 = 0 | bits 5-6 = ability slot (0 = derived) |
| 24 | reserved, 0 | `MON_ITEM`: the held item, 0 = none |
| 25 | reserved, 0 | `MON_BALL`: bits 0-3 = ball code, bits 4-7 reserved (0) |
| 26 | reserved, 0 | reserved (0), kept for Batch 11 |

- `\1Reserved: ds 3` in `macros/ram.asm` becomes `\1Item`, `\1Ball` and `\1Reserved: ds 1`.
- The comment "must stay 0 (the v4 test of the migration relies on it)" is reworded. That test is run only by `MigrateToV4`, on v3 files, which are migrated before any byte gets a meaning.

**Version.**
- `GX_SAVE_VERSION` becomes 5. The v4 checksum key `$a5` is kept, because 7.0 and 8.0 already refuse a version above 4.
- `UpgradeGXSave` gets one more step, `cp 5` then `MigrateToV5` through the hook, before the version write. A v3 file goes through v4 and then v5 in the same load.
- `RepairPlainSaveVersion` (B7.F) learns version 5.

**`MigrateToV5`** in a floating section:
1. For each Day Care slot whose legacy bit (`BIT_BREED_EVERSTONE_SLOT1` / `_SLOT2` of `sGXBreedFlags`) is set, write `EVERSTONE` to byte 24 of that slot's Pokémon. Slot 1 is `wDayCareMon`, in the main data. Slot 2 is the SRAM play copy, in the extension block.
2. Clear nothing, and do not touch the bag stone ([D16](#d16--la-pierre-stase-déjà-confiée-à-la-pension-sauvegardes-v4)).
3. Bits 3-4 become legacy: 9.0 never reads or sets them again.

No Pokémon in the party or the boxes changes. Their bytes 24-26 and bits 5-6 are 0 in every v4 file: v4 writes the nature
as `$80 | nature`, with a nature below 25, and the cable writes the reserved bytes as 0.

**Write and power cut.** The carry from `UpgradeGXSave` makes `TryLoadSaveFile` call `FinishMigration`, which writes the
party, then the extension block, then the main data (keyed):

| Power cut after | State of the file | Next load |
|-----------------|-------------------|-----------|
| nothing written | v4 | migrates again |
| party | v4 (the party did not change) | migrates again |
| extension block | v4 main data; slot 2 already holds the stone | migrates again and writes the same stone again |
| main data | v5, slot 1 holds the stone | no migration |

The migration only writes values that do not depend on its earlier runs. That makes it idempotent, so every cut point is safe.

**Writers of the nature byte.** Each one must keep bits 5-6:
- the mints;
- `WriteNewMonNature`;
- `InheritEggNature`, which writes the nature and not the ability;
- the cable decode.

Each reader masks with `NATURE_MASK`. `EncodeLinkMon` sends `nature & %10011111`: an 8.0 accepts only `$80`-`$98`.

**Fixture.**
- `tools/gx/tests/save-compat/make_v4_80_save.py --regenerate` builds `fixtures/v4_gx80.sav` from tag `gx-8.0`, the same way as `make_v4_70_save.py`.
- It has a full party, full boxes, a mint, a Pokémon that knows Hidden Power, and the Everstone on slot 1. A second file has it on slot 2.
- `b8_v4_70_load.py` changes: loading a 7.0 file now migrates and writes, so the test checks the v5 result instead of "nothing written".

### Link cable

What a 9.0 sends:
- **The v4 side channel**, unchanged in shape: 35 bytes at offset 150, version 4. The nature byte is cleaned of bits 5-6. The 3 reserved bytes of each Pokémon now carry struct bytes 24, 25 and 26: item, ball and 0. They are covered by the channel's sum. 8.0 and 7.0 read the sum and ignore the bytes, writing 0.
- **The GXE block** follows the channel sum, with `n = 4`:

| Payload byte | 8.0 (`n = 1`) | 9.0 (`n = 4`) |
|--------------|---------------|---------------|
| 0 | last move ID known (`$C0`) | unchanged |
| 1 | - | last item ID known (`NUM_ITEMS` = `$A1`) |
| 2 | - | ability slots of Pokémon 1-3 (2 bits each, at most `$3F`) |
| 3 | - | ability slots of Pokémon 4-6 |

The total is 150 + 35 + 4 + 4 + 1 = 194 bytes, within 200, and the `LINK_EXT_LENGTH` ASSERT checks it. No payload byte can be
`$FD`-`$FF`. An 8.0 accepts `n > 1` and reads byte 0 only. A 9.0 must accept `n >= 4` and read the first 4 bytes, so that a
future 10.0 can grow the block again.

What a 9.0 does with what it receives:

| Partner | `wLinkSharedLastItem` | Item | Ball | Ability slot | Trade refused |
|---------|----------------------|------|------|--------------|---------------|
| 9.0 | `min($A1, partner byte 1)` | kept if it is holdable and `<= wLinkSharedLastItem`, else 0 | code `<= 4` kept, else 0 | from GXE bytes 2-3 | as 8.0 (moves) |
| 8.0 (`n = 1`) | 0 | 0 | 0 (POKé BALL) | 0 (derived) | a Pokémon holding any item, plus the 8.0 rules |
| 7.0 (no GXE) | 0 | 0 | 0 | 0 | the same, plus Hidden Power (8.0 rule) |
| Red / Blue / Yellow | 0 | 0 | 0 | 0 | the same as 7.0 |

- **Byte 26 and the high nibble of byte 25** are always written as 0 on receipt.
- **The refusal** reuses `CheckLinkTradeMon` / `PrintLinkRefusal`, with a new message: "<MON> / tient un objet. / Retire-le avant / l'échange."
- **The Colosseum** needs no refusal. Held items and abilities are off in a link battle, so both Game Boys compute the same battle whatever the partner's version.

### Day Care, breeding and trades

**Deposit.** A deposited Pokémon keeps its item, so the Day Care structs hold it in byte 24. The keepers' Everstone
question (`AskEverstone`, `ReleaseEverstone`, the 4 `daycare_keeper` sites in bank `$15`) is removed. The old man's
text (Route 5) now says: give it to a Pokémon to hold; it stops evolution, and at the Day Care it passes on the nature.

**`CreateEgg`.**
- **Nature.** `InheritEggNature` reads byte 24 of the two slots, from WRAM for slot 1 and the SRAM play copy for slot 2, instead of the flag bits. With one Everstone, the holder passes its nature. With two, one of them at random. With none, the nature is random.
- **Ball (B9.6).** The parent that gives the species passes its ball; MASTER becomes POKé.
- **Ability (B9.10).** See the table [above](#storage-and-choice-of-the-slot).
- **No item.** The egg holds nothing.

**Trades.**
- **Cable**, see above.
- **In-game trades.** The given Pokémon leaves with its item. The received one gets item 0, ball 0 and slot 1. The exception is the Vermilion CANARTICHO, which holds a BATON.

## Batch 9 steps

```mermaid
flowchart LR
    B91[B9.1 rst hook + tight banks] --> B92[B9.2 Battle Core room]
    B91 --> B93[B9.3 Save v5, items, struct]
    B91 --> B94[B9.4 Ability data]
    B92 --> B95[B9.5 Items in battle]
    B93 --> B95
    B93 --> B96[B9.6 Items outside battle]
    B93 --> B97[B9.7 Ball + page 3]
    B94 --> B97
    B94 --> B98[B9.8 Abilities I]
    B95 --> B98
    B93 --> B99[B9.9 Cable]
    B94 --> B99
    B98 --> B910[B9.10 Abilities II]
    B96 --> B910
    B910 --> B911[B9.11 Release 9.0]
    B99 --> B911
    B97 --> B911
```

The work runs in three lanes and five waves, with at most 3 agents at a time:

| Wave | Lane A (Battle Core) | Lane B (save, items, cable) | Lane C (data, screens) |
|------|---------------------|----------------------------|------------------------|
| 0 | B9.1 | - | - |
| 1 | B9.2 | B9.3 | B9.4 |
| 2 | B9.5 | B9.6 | B9.7 |
| 3 | B9.8 | B9.9 | - |
| 4 | B9.10 | - | - |
| 5 | B9.11 (all) | | |

Merge order within a wave is A, then B, then C. Lane A owns `core.asm` and `effects.asm`; no other lane edits them.

Each file has one owner per wave:

| File | Who edits it |
|------|--------------|
| item tables (`constants/item_constants.asm`, `data/items/*`, key item flags, `ItemUsePtrTable`) | B9.3. B9.6 then adds only marts, gifts and the prize window |
| `ram/wram.asm` | B9.3 only |
| `add_mon.asm` | B9.3 only (the single `InitMonGXBytes` call). B9.5, B9.7 and B9.10 fill their own stub, each in its own file |
| `breeding.asm` | B9.6 (Everstone, egg ball), then B9.10 (egg ability) |
| `happiness.asm` | B9.3 (`UpgradeGXSave`), B9.6 (Soothe Bell), B9.8 (move loader): different waves |
| `natures.asm` | B9.1 (boss natures move out), B9.10 (Synchronize) |
| `link_gx.asm`, `cable_club.asm` | B9.9 only |
| `status_screen*.asm` | B9.7 only |
| texts | each step creates its own file (`data/text/text_gx_items.asm`, `text_gx_abilities.asm`...) |

| # | What changes for the player | Files | Tests | Review | Status |
|---|-----------------------------|-------|-------|--------|--------|
| B9.0 | This plan | `docs/batch9-plan.md`, `docs/next-batch-plan.md` | - | - | **done** |
| B9.1 | Nothing visible. A ROM0 dispatcher on `rst $30` (2 bytes per hook site, from any bank). Room in the tight banks Batch 9 hooks: boss natures out of bank `$1d`, one routine out of bank `$3d`, 16 or more bytes in each hooked bank | `home/header.asm`, `home/gx_hook.asm` (new), `engine/gx/hooks.asm` (new table), `main.asm`, `engine/pokemon/natures.asm`, `data/trainers/boss_natures.asm` | `tooling/b91_hook_dispatch.py` (registers in and out, bank restored, an interrupt during dispatch, nested hooks); `natures/b85_boss_natures.py`, `post-game-battles/` unchanged | Opus xhigh | **done** ([B9.1 as built](#b91-as-built)) |
| B9.2 | Nothing visible. Battle Core room: Whirlwind / Roar / Teleport, Mimic, Disable and Bide leave the Battle Core, which reaches 640 or more free bytes | `engine/battle/effects.asm`, `engine/battle/core.asm`, `engine/battle/effects_gx.asm` (new) | `battle-rules/b92_moved_effects.py` (each move, both sides, wild and trainer, both rule sets, against a golden run of 8.0); the existing battle suites | Opus xhigh | **done** ([B9.2 as built](#b92-as-built)) |
| B9.3 | Save v5 (automatic at first load). The 20 item names and prices exist (not yet obtainable). PIERRE STASE is no longer a key item. A PIERRE STASE given at the Day Care in 8.0 becomes held | `constants/item_constants.asm`, `data/items/{names,prices,key_items}.asm`, `ItemUsePtrTable` (the 3 berries usable from the bag like potions), `constants/pokemon_data_constants.asm`, `macros/ram.asm`, `ram/wram.asm`, `constants/ram_constants.asm`, `engine/pokemon/happiness.asm`, `engine/pokemon/save_v5.asm` (new), `engine/menus/save.asm`, `engine/pokemon/add_mon.asm` (`InitMonGXBytes`), the writers of `MON_NATURE` | `save-compat/b93_v5_migration.py`, `b93_power_cut.py` (a cut after each write), `b93_downgrade.py` (8.0 refuses v5), `b93_v3_chain.py` (v3 to v5 in one load), `b93_layout.py` (offsets, masks), `b93_nature_bits.py` (a mint and a boss keep bits 5-6); `make_v4_80_save.py`; `b8_v4_70_load.py` updated; `french/b53_data.py` (names of 13 or fewer) | Opus xhigh | **done** ([B9.3 as built](#b93-as-built)) |
| B9.4 | Nothing visible yet. Ability data: `tools/gx/gen_abilities.py` (PokeAPI pinned to `2829e849`), table per species ([Appendix A](#appendix-a--abilities-of-every-species)), 96 names, French descriptions, flags, move flags, the Mega table, `GetMonAbility` (slot, derived slot, fallback), `GetNewMonAbilitySlot` (wild, trainer, boss, gift) | `tools/gx/gen_abilities.py`, `data/abilities/*`, `data/pokemon/abilities.asm`, `data/moves/flags.asm`, `engine/pokemon/abilities.asm` (new) | `abilities/b94_data.py` (generated tables equal the appendix; names of 13 or fewer; descriptions 3 x 18), `abilities/b94_slots.py` (slots 0-3, species without slot 2 or hidden, stage-II fallback) | Opus high (data and French) | **done** ([as built](#b94-as-built)) |
| B9.5 | **Held items work in battle**: the 23 effects, the texts, berries eaten, enemy items. Wild Pokémon hold items (and keep them when caught); bosses hold items. RESTES, BAIE... are found on RONFLEX, PIKACHU... | `engine/battle/core.asm` (hook sites), `engine/battle/held_items.asm` (new), `data/pokemon/wild_items.asm` (new, generated), `data/trainers/boss_items.asm` (new), `engine/battle/experience.asm`, `data/text/text_gx_items.asm` | `held-items/b95_battle_items.py` (one scripted battle per item, forced `Random`, both sides, both rule sets), `b95_wild_items.py` (rates on a fixed seed within tolerance, a capture keeps the item, RONFLEX 100 %, party full goes to a box with its item), `b95_boss_items.py`, `b95_unit_hooks.py` (each routine alone, and every hook inert in a link battle) | Opus xhigh | **done** ([as built](#b95-as-built)) |
| B9.6 | **Give and take**: OBJET in the Pokémon menu, swap, full bag, eggs. Release from the PC returns the item. PIERRE STASE held: stops evolution, passes the nature at the Day Care (no more question). GRELOT ZEN. The sources: berries at Celadon 5F, 3 post-League items, the Game Corner window, the Seafoam and Diner hidden items, the Dojo gift, the two Oak aides, the Fan Club gift, the CANARTICHO with its BATON | `engine/menus/start_sub_menus.asm`, `engine/menus/text_box.asm`, `engine/menus/held_item_menu.asm` (new), `engine/pokemon/bills_pc.asm`, `engine/pokemon/breeding.asm`, `engine/pokemon/evos_moves.asm`, `engine/pokemon/happiness.asm`, `data/items/marts.asm`, `data/events/prizes.asm`, `engine/events/prize_menu.asm`, map objects and scripts of Celadon 5F, the Game Corner prize room, Celadon Diner, Seafoam, the Dojo, Route 16 / 18 Gate 2F, the Fan Club, Route 5 (the old man's text), in-game trades | `held-items/b96_party_menu.py` (contact sheet), `b96_pc_daycare.py` (a deposit keeps the item; held Everstone; both 50/50 on a seed; the migrated v4 Day Care gives the same egg), `b96_evolution.py` (level, happiness and Tyrogue blocked; a stone from the bag still works), `b96_sources.py` | Opus high + sheet | **done** ([B9.6 as built](#b96-as-built)) |
| B9.7 | **Page 3 "INFOS"** on the status screen: OBJET, BALL, TALENT and its description (GEN 1 rules: "Actif en MODERNE."). The ball is recorded at capture, and the egg takes the mother's | `engine/pokemon/status_screen.asm` (one hook site), `engine/pokemon/status_page3.asm` (new), `engine/items/item_effects.asm` (`ItemUseBall`), `engine/pokemon/new_mon_ball.asm` (new) | `status-screen/b97_page3.py` (contact sheet: item / none, the 5 balls, normal and hidden ability, GEN 1 line, longest name and description, egg), `held-items/b97_ball.py` (each ball, box when the party is full, Safari, old Pokémon = POKé BALL) | Opus high + sheet | **done** ([B9.7 as built](#b97-as-built)) |
| B9.8 | **Abilities, stage I**: the 58 first abilities in battle under MODERN rules, battle messages, the Smart AI immunity | `engine/battle/core.asm`, `engine/battle/effects.asm` (hook sites), `engine/battle/abilities.asm` (new), `engine/pokemon/happiness.asm` (move loader), `engine/battle/trainer_ai.asm`, `data/text/text_gx_abilities.asm` | `abilities/b98_families.py` (one scripted battle per family, both sides), `b98_gen1_off.py`, `b98_link_off.py`, `trainer-ai/b98_ai_immunity.py`, a contact sheet of the messages | Opus xhigh | **done** ([as built](#b98-as-built)) |
| B9.9 | **Cable**: item, ball and ability travel between two 9.0; a Pokémon holding an item is refused with an older partner | `engine/link/link_gx.asm`, `engine/link/cable_club.asm`, `constants/serial_constants.asm` | `natures/b99_link_unit.py` (GXE `n = 4` encode and decode, sums, never `$FD`-`$FF`), `b99_link_trade.py` (9.0 to 9.0; against the 8.0 build: refusal, ball and hidden ability lost; against 7.0 and Red), `b99_link_battle.py` (Colosseum against 8.0 and 9.0, no desync) | Opus xhigh | **done** ([B9.9 as built](#b99-as-built)) |
| B9.10 | **Abilities, stage II**: the 38 second, hidden and Mega abilities. Alphas with their hidden ability, eggs passing it on (60 % / 80 %). The field effects: SYNCHRO (wild nature 50 %), OEIL COMPOSE (items 60 % / 20 %), CORPS ARDENT (eggs), RAMASSAGE | `engine/battle/abilities.asm`, `engine/battle/core.asm`, `engine/pokemon/breeding.asm`, `engine/pokemon/natures.asm`, `engine/battle/end_of_battle.asm`, `engine/battle/mega_evolution.asm`, the alpha roll | `abilities/b910_families.py`, `b910_off.py`, `b910_stack.py`, `b910_texts.py`, `b910_field.py` | Opus xhigh | **done** ([as built](#b910-as-built)) |
| B9.11 | Docs, full test run, final review, **release 9.0**: BPS patches, shared page, ROM in `~/pokemon-gx.gbc`, launch test on BGB, mGBA and RetroArch, GitHub push | `docs/` (new `held-items.md`, `abilities.md`; `natures.md`, `breeding.md`, `battle-rules.md`, `status-screen.md`, `happiness.md` updated), `tools/gx/release/` | full suite, `save-compat/` with the new v4 fixture | Opus xhigh | **done** (release 9.0, 2026-12-03; [docs/release.md](release.md)) |
| B9.12 | Nothing visible in battle yet. **Every modern ability is assigned** (127; [addendum](batch9-abilities-complete.md)): the 87 changed species, real Mega abilities, no stand-ins. **5 new moves** `$C1`-`$C5`: DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE, ATTRACTION (placeholder effect), taught by tutor list 2 and by level-up (36 entries). Weight reader. Lane C, wave 3, merges after B9.8 and B9.9 | `tools/gx/{ability_data,gen_abilities,add_moves,gen_tutor,gen_move_split}.py`, `constants/{ability_ids,ability_constants,move_constants}.asm`, `data/abilities/*`, `data/pokemon/abilities.asm`, `data/moves/{moves,names,animations,sfx,special_moves,tutor_moves,flags}.asm`, `data/pokemon/evos_moves.asm`, `engine/pokemon/abilities.asm` (stage 1-4), `engine/events/move_tutor.asm`, `home/item_price.asm`, list 2's map files, `engine/pokemon/weight.asm` + `data/pokemon/mega_weights.asm` (new), `constants/gx_hook_constants.asm` (`const_next` lines only), Appendix A | `abilities/b94_data.py` and `b94_slots.py` updated (127, stage 1-4), `abilities/b912_data.py`, `moves/b912_new_moves.py` (rows, flags, animation smoke test, Metronome range, `GetItemPrice`), `moves/b912_tutor_list2.py` (contact sheet), `moves/b912_learnsets.py` (36 entries, reminder, the 398 trainers against the real 8.0 build, list of changed static movesets), `pokedex-pages/b912_weight.py`, `moves/b912_link_refusal.py`; re-run `b97_page3.py`, `b98_*`, `b76_link_*`, `b99_*` (shared move `$C5` with 9.0, `$C0` with 8.0, DANSE PLUIE refused against 8.0) | Opus high + sheet | **done** ([B9.12 as built](#b912-as-built)) |
| B9.13 | **Weather**: the 4 weather moves (both rule sets, and between two 9.0 by cable), 5 turns, the turn tick and its texts, Fire / Water, SOLARBEAM, THUNDER / BLIZZARD, freeze, sand damage, Rock / Ice stats; the 15 weather abilities and the Mega setters (MODERN); AI. Lane A, wave 5 | `engine/battle/core.asm` (tick, charge-up, accuracy and stats if absent), the effect lists, `constants/move_effect_constants.asm`, `engine/battle/weather.asm` (new), `engine/battle/abilities.asm`, `engine/battle/mega_evolution.asm` (`MegaTurnStart`), `smart_ai.asm`, `trainer_ai.asm`, `data/text/text_gx_weather.asm` (new), `ram/wram.asm` only if B9.3 did not declare `wBattleWeather`, `docs/weather.md` (new) | `weather/b913_weather_moves.py`, `b913_weather_damage.py` (against an independent model, both rule sets), `b913_weather_abilities.py`, `b913_tick_faint.py`, `b913_gen1_link.py` (9.0 against 9.0 replay, refusal against 8.0), `trainer-ai/b913_ai_weather.py`, a contact sheet of the texts | Opus xhigh | **done** ([B9.13 as built](#b913-as-built)) |
| B9.14 | **ATTRACTION and infatuation**, JOLI SOURIRE, BENET; **Low Kick by weight** (MODERN), HEAVY / LIGHT METAL; FOUILLE, PREDICTION, ANTICIPATION, IMPOSTEUR, GAZ INHIBIT., MIROIR MAGIK, INFILTRATION, INCONSCIENT, AMOUR FILIAL; GLU, GLOUTONNERIE, GARDE-AMI and COEUR SOIN assigned with no trigger. Lane A, wave 6 | `engine/battle/core.asm` (infatuation, substitute, second-hit sites), `engine/battle/effects.asm` (`JumpMoveEffect`), the effect lists, `engine/battle/attract.asm` (new), `engine/battle/abilities.asm`, `engine/pokemon/happiness.asm` (Low Kick), `smart_ai.asm`, `data/text/text_gx_attract.asm` (new) | `abilities/b914_attract.py`, `b914_weight.py`, `b914_info.py`, `b914_magic_bounce.py` (29 moves, both sides), `b914_neutralizing_gas.py`, `b914_imposter.py`, `b914_infiltrator_unaware.py`, `b914_parental_bond.py`, `b914_no_trigger.py` (guards called directly), `trainer-ai/b914_ai_attract.py`, a contact sheet of the texts | Opus xhigh | **done** ([B9.14 as built](#b914-as-built)) |

Addendum (2026-12-02): every modern ability is kept, so D7, D12 and D13 are superseded. B9.12-B9.14 are designed in
[batch9-abilities-complete.md](batch9-abilities-complete.md), which also gives the new waves (B9.11 moves to wave 7)
and the budgets.

Each step writes or updates its own page of `docs/` in the same commit. B9.11 only checks them together.

### Budgets

Estimates per step. Each step replaces them with measured figures in its "as built" note.

| Step | ROM0 | Battle Core `$0f` | Tight banks | Floating ROMX | WRAM0 reserved | Item numbers |
|------|------|-------------------|-------------|---------------|----------------|--------------|
| start (8.0) | 376 free | 239 free | see [Room](#room-battle-core-tight-banks-and-the-rst-30-hook) | 983 123 free | 14 | 40 free |
| B9.1 | about -50; **as built -69** (307 free) | 0 | `$1d` +430, `$3d` +16 or more; **as built: not a limit** (floating sections, see [B9.1 as built](#b91-as-built)) | about -0.6 KB; **as built -3 B** (983 120 free) | 0 | 0 |
| B9.2 | 0 | +400 or more (640 or more free); **as built +534** (773 free) | 0 | about -0.6 KB; **as built -115 B** (975 115 free) | 0 | 0 |
| B9.3 | 0 | 0 | `$3d` -6, `$03` -6; **as built** `$03` -82, `$04` -3, `$01` +2 176 (item data moved out) | about -0.6 KB (names, prices, migration); **as built -611 B** (974 619 free) | -7 (declared); **as built -14** (9 named, 5 free) | -20 |
| B9.4 | 0 | 0 | 0 | about -7.5 KB (descriptions 5.3, names 1.3, tables 0.9) | 0 | 0 |
| B9.5 | 0 | about -150; **as built -39** (734 free) | `$15` -2; **as built +5** (hook site and call) | about -3 KB (wild table 0.4, boss table 0.3); **as built about -2.6 KB** (`"Held Items"` 2 061 B, boss table and `FindBossItem` in `"New Mon GX"`) | 0 | 0 |
| B9.6 | 0 | 0 | **as built: see [B9.6 as built](#b96-as-built)**; estimate `$15` +40, `$04` -4, `$25` -2, `$0e` -2, `$3d` -2, `$14` -6 | about -2.5 KB | 0 | 0 |
| B9.7 | 0 | 0 | `$04` -3, `$03` -2 | about -1 KB | 0 (1 if needed) | 0 |
| B9.8 | 0 | about -150 | `$3d` -2, `$0e` -2 | about -5 KB | 0 | 0 |
| B9.9 | 0 | 0 | `$1d` about -150; **as built**: no pinned bank, the floating `"Natures"` section +390 B | **as built -399 B** (974 518 -> 974 119 free) | 0 | 0 |
| B9.10 | 0 | about -60; **as built -4** (682 free) | `$04` -2 (the rest as planned: none); no pinned bank near its limit | about -4 KB; **as built -2 246 B** (962 419 -> 960 173 free) | 0 | 0 |
| B9.12 | 0; **as built -2** (302 free) | 0; **as built -1** (735 free: `SpecialMoveFlags`, 24 to 25 bytes, lives in the Battle Core bank) | `$10` -92, `$0e` -102; no pinned bank near its limit | about -2.8 KB; **as built -2 800 B** (969 361 -> 966 561 free) | 0 | 0 |
| B9.13 | 0; **as built 0** (302 free) | about -20; **as built -35** (686 -> 651 free: the sites in `core.asm`) | `$0e` about -60; **as built -13** (2 111 -> 2 098 free: `trainer_ai.asm`), `effects.asm` -6 | about -3 KB; **as built -2 213 B** (962 392 -> 960 179 free: `weather.asm` and its texts are 1 810 B in `"Held Items"`, which now ends at `$7ff8`) | 0 (`wBattleWeather` was declared by B9.3) | 0 |
| **after Batch 9 (measured, 9.0)** | **302 free** | **587 free** (B9.2 moved effects out) | `$0e` 2 094, `$1e` 153, `$05` 121 free; already tight and not Batch 9's: `$19` 32, `$1a` 1, `$1b` 0, `$31` 0 | **955 919 free** (Batch 9 used 27 204 B) | **3 left** (+ 4 empty bytes in WRAM0) | **20 left** |

SRAM does not change: items, ball and slot live in the struct.

### B9.8 as built

Page: [abilities.md](abilities.md#in-battle-b98-stage-i). Commit "feat: abilities in battle, stage I (B9.8)". 17 hook ids
`$58`-`$68`; the code is `engine/battle/abilities.asm`, included in the floating section `"Held Items"` (2 114 to 5 995 bytes,
code, tables and `data/text/text_gx_abilities.asm`). Battle Core 736 to **687 free (-49)**, `$0e` (trainer AI) -14, `$14` -3,
`"Abilities"` +131 (`CacheBattleAbility`, `GetMegaAbility`), stack 129 bytes at the deepest ability path.

Deviations and choices (the detail is in [abilities.md](abilities.md#deviations-and-choices)):
- **MOLD BREAKER is stage II**; stage I has no ability that needs it.
- **Immunities act on damaging moves in the hit test, on status moves in the effect hook** (`JumpMoveEffect` is wrapped by
  `HOOK_ABILITY_EFFECT_PRE` / `_POST`, which snapshot the target to see what an effect did: SYNCHRO, BATTANT, MATINAL).
- **The abilities share the held items' hooks** where the site is the same (damage, accuracy, after damage, end of turn,
  survive, send-out), which kept the Battle Core cost to 49 bytes.
- **The announce has no button wait**: "RHINOFEROS ennemi!" is 18 tiles and a `prompt` needs the last tile for `▼`.
  `AbilityAnnounce` waits 45 frames; B9.13 / B9.14 call it (and `AbilityAnnounceSide` / `AbilityAnnounceFor`) the same way.
- **GUTS and the pinch abilities are damage multipliers**, not stat changes (as the held items: no hook on the stat load).
- **TORCHE lasts until the Pokémon leaves**; PUANTEUR, CORPS MAUDIT and the contact abilities roll 30 % (77/256) / 10 % (26/256);
  MUE 1/3, RECOLTE 1/2.
- **RAMASSAGE** has no battle effect (B9.10). **PRESSION** only costs PP when the *player's* move meets it (enemy PP is not tracked).
- **The Smart AI** drops a move the player's ability makes useless (types, sound, the effects of `AbilityEffectRules`), and does not withdraw a trapped Pokémon.
- **The enemy's entry ability** works at once when a trainer sends out its next Pokémon, except in "shift" style when the player
  switches (it waits for the new Pokémon). After a double KO the player's entry waits for the next foe. At the start of a battle the
  player's goes first.
- **Escape** follows Gen 3: BOULE FUMEE, FUITE, then the trap; a trapped run keeps the turn. **TRANSFORM** copies the target's ability.
- **Review fixes** (Opus review, `b98_review.py`): Mega Evolution wrote the wrong ability (a `callfar` lost `a`), TWINEEDLE lost its
  second hit, RECOLTE's record is per Pokémon, a substitute stops the reactions, GUTS on a critical hit, ROCHE ROYALE vs ATTENTION /
  ECRAN POUDRE, MATINAL on every sleep, BATTANT not on HAZE, the AI sees status immunities. Not done: the nits N1-N4, N6 of the review.
- **Tests of earlier steps touched**: `abilities/b94_slots.py` (the stage I Megas now have their ability from `GetMegaAbility`). Review fixes: `type-chart/b83_hidden_power.py` and `battle-rules/b81_used_move_text.py` zero the ability caches (RONFLEX's ISOGRAISSE halved Hidden Power FEU; VACCIN stopped a Metronome-picked POISON GAS).
- New scaffolding: `tools/gx/ability_battle.py` (`AbilityRun`: `play`, the caches written after the setup).

### B9.4 as built

Page: [abilities.md](abilities.md). Section `"Abilities"` (floating, bank `$17` in this build), 7 890 bytes
(budget 7.5 KB: descriptions 5 472, names 1 344, species table 591, move flags 192, flags 96, Mega 20, code about 170).
Floating ROMX free: 983 123 to 975 233. ROM0, Battle Core and tight banks: untouched.

Deviations and choices:
- **Numbering.** Stage I is 1-58, stage II 59-96 with the four Mega-only abilities last (93-96), so "built or not" is one
  compare (`ABILITY_LAST_ACTIVE`). The plan's family order is kept inside each block and stored as the family in bits 4-7 of
  `AbilityFlags` (the "family bits"); bits 0-3 are breakable, no-Intimidate, no-Trace and stage II (the last two come from
  Polished Crystal's flag table).
- **One switch.** `ABILITIES_STAGE_II` in `constants/ability_constants.asm` (0 now). B9.10 sets it to 1; `b94_slots.py` was run
  against both builds.
- **Stored slots point at an ability the species has** (slot 2 only with an ability 2, a boss byte naming a missing slot becomes
  1), and do not depend on the stage. The effective ability is the plan's.
- **Egg and alpha.** `ABILITY_ORIGIN_EGG` is "as wild" and alpha is "as wild" until stage II is on (then the hidden slot); the
  parents' rule of the egg is B9.10's, in `breeding.asm`.
- **`ABILITY_SLOT_MASK` and the slot constants live in `constants/ability_constants.asm`** (B9.3 owns `pokemon_data_constants.asm`
  and must not define them twice). The only edits outside new files: `main.asm` (one new section, after "Happiness"),
  `includes.asm` (one `INCLUDE`), `tools/gx/tests/README.md`.
- Tables are indexed by species index (entry = species - 1), not by dex number, so a caller needs no `IndexToPokedex`.
- Appendix A is exactly reproduced (193 species; 193 / 93 / 114 abilities in slots 1 / 2 / hidden); the family table's
  "species normal / hidden" counts of all 96 abilities match the generated data.

### B9.5 as built

Page: [held-items.md](held-items.md). Commit "feat: held items in battle (B9.5)". 14 hook ids `$20`-`$2d` (14 Battle Core sites,
1 in `experience.asm`); section `"Held Items"` (floating) 2 061 bytes; Battle Core 773 to **734 free (-39)**, ROM0 unchanged
(307 free), `$15` +5.

Deviations and choices:
- **Damage items sit before the damage roll.** The hook is the end of `AdjustDamageForMoveType`, as the plan's table says, and
  `RandomizeDamage` follows it: an item's factor is exact on the damage before the roll only. Tests allow 3 points.
- **Species and physical items are damage multipliers**, not stat changes: BALLE LUMIERE x2 on any move of PIKACHU (stands for
  Attack and Sp. Atk x2), MASSE OS x2 on the physical moves of CUBONE / MAROWAK, POUDRE METAL /2 on a physical hit against
  DITTO. No hook on the stat load, which would have to survive Mega Evolution and Transform.
- **Wild roll in one draw**: below 128 the common item (50 %), the next 13 values the rare one (5 %); equal items are held
  100 % with no draw. B9.10's OEIL COMPOSE changes the two constants (`HELD_WILD_COMMON_RATE`, `HELD_WILD_RARE_RATE`).
- **Mirror match (review N4) copies the held item** with the nature byte (`ASSERT MON_ITEM == MON_NATURE + 1`): the mirror is
  the player's own build. Random trainers hold nothing.
- **A link battle is not simulated**: a turn waits for the other Game Boy. `b95_unit_hooks.py` calls every hook with
  `wLinkState` at `LINK_STATE_BATTLING` and items on both sides (nothing changes, no draw). The plan's `b95_link_off.py`
  against the 8.0 build is replaced by it; B9.9's cable test plays the real link.
- **Quick Claw cancels out** when both sides roll it; the text names the holder (`<USER>` follows `hWhoseTurn`).
- **Hook returns**: `HOOK_HELD_CRIT_BONUS` must return `a = 0` when inactive (the site is `add b`); `HeldMoveIsSpecial` cannot
  `callfar IsSpecialAttack` (hl is loaded, and a ROMX routine cannot switch its own bank): it reads the flag table with
  `GetFarByte`.
- **Unknown item bytes** are never dispatched on (review M4): every test of an effect compares for equality, and
  `b95_battle_items.py` plays five junk bytes on both sides.
- New shared test scaffolding: `tools/gx/held_battle.py` (a battle runner that forces the draws of the held-item sites only).
- **Tests of earlier steps touched**: a wild RONFLEX now holds RESTES and heals at the end of each turn, so the tests that
  measure damage on it clear `wEnemyMonItem` after the battle starts (`happiness/r2_return_battle.py`,
  `type-chart/b83_hidden_power.py`); `natures/b93_nature_bits.py` expects the boss item in byte 24 (bytes 25-26 stay 0);
  `natures/b73_struct_audit.py` counts the two new `MON_ITEM` references in `generated_trainers.asm`.
- **`battle-rules/b92_moved_effects.py`** (the per-build-delta version of main) passes with `wEnemyMonItem` pinned to 0 for the
  wild RONFLEX (it holds RESTES in this build only) and sampled frames with a blank top row dropped (review I2).

**Review fixes (B9.5 review).** BAIE MIRACLE recomputes the stats with `CalculateModifiedStats` and, for the player,
`ApplyBadgeStatBoosts` (Crystal's `CalcPlayerStats`), not a shift of the current value; it is kept by a holder that fainted
from poison. Texts: RESTES, berries and BAIE MIRACLE use `RecoveredUsingText`; VIVE GRIFFE the plan's text; GRELOT COQUE
"NOM de / <USER> / rend des PV!" (`<USER>` is up to 17 tiles: `check_text.py` now counts `<USER>` and `<TARGET>` at 17; four
older `<TARGET>!` texts are in its baseline, kept identical to 8.0). VIVE GRIFFE rolls only for a side that uses a move
(`HeldWillMove`); BANDEAU clears the OHKO text; ROCHE ROYALE does not flinch through a substitute; MAGNETON holds PEAU METAL
in the wild; the two `jp z` after the claw hook are `jr z` (Battle Core 734 -> 736 free); a damage above $ffff saturates.

Hand-off to B9.6/B9.7: items are read from `wBattleMonItem` / `wEnemyMonItem` and the party structs; `HeldEatItem` shows how a
used-up item is removed. Hand-off to B9.10: OEIL COMPOSE thresholds (153 / 204 cumulative) in `HeldWildRoll`.

## Risks and what to cut

### Risks

| Risk | Mitigation |
|------|------------|
| A battle-engine regression (moved effects, about 30 hook sites) | B9.2 is compared to a golden run of 8.0; one scripted test per item and per ability family on both sides and both rule sets; Opus xhigh on every lane-A step |
| A link desync | `HeldItemsActive` and `AbilitiesActive` both test `wLinkState` first; `b95_unit_hooks.py` (every hook inert with `wLinkState` battling), `b98_link_off.py` and `b99_link_battle.py` play against the 8.0 build |
| Save loss | the migration is idempotent; a power-cut test after each write; an 8.0 fixture from the real tag; 8.0 refuses v5 |
| A bank overflows during a step | `rst $30` sites (2 bytes); B9.1 makes 16 or more bytes in each hooked bank; `bank_space.py` warnings are read at each merge |
| Item numbers for Johto | 20 remain. The 14 floors can be reclaimed in Batch 11-12, along with `ITEM_32`. No Ability Capsule or Patch |
| WRAM | 7 of 14 reserved bytes planned; **11 of 14 used at 9.0** (3 left, plus 4 empty bytes in WRAM0): the real limit before Johto. Nothing else in the batch needs WRAM |
| French text width | names of 13 or fewer; descriptions 3 x 18 checked by `check_text.py`; contact sheets of page 3 and the messages |
| `Random` runs in VBlank; wild-item and ability rolls | tests force `Random` or use fixed seeds; rates are checked within a tolerance |
| Trace, Mold Breaker and Mega order bugs | one flag table; the ability cache is rebuilt at send-out, Mega and Trace only; dedicated tests in B9.10 |
| Quota: 11 steps | five waves of at most 3 agents; stage II (B9.10) can be cut without touching the save or the cable |

### Cut list, in order

1. DONNER in the bag menu, and the item mark in the party list (B9.6): OBJET in the Pokémon menu is enough.
2. Field effects (B9.10): RAMASSAGE, SYNCHRO, OEIL COMPOSE, CORPS ARDENT. BAIE stays obtainable from shops and wild Pokémon.
3. The Game Corner window (B9.6): VIVE GRIFFE, LENTILSCOPE and BOULE FUMEE move to the Celadon 4F clerk.
4. Abilities stage II (B9.10): 58 abilities stay. Starred slots fall back to slot 1, and hidden abilities exist only on paper. Save and cable are unchanged.
5. Ability descriptions on page 3: the name alone. This saves about 5 KB, but room is not the problem.

These are never cut: the safety of save v5, the cable refusal for held items, and items and abilities off in a link battle.

## Verification

**Per step:**
- the step's tests, on a copy of the ROM outside the repository;
- the full suite (188 scripts in 8.0);
- `make check`;
- `bank_space.py`;
- for any UI, a contact sheet read by eye and redone when it is mediocre.

**Before 9.0:**
- `save-compat/` passes with the new v4 fixtures, and 8.0 refuses the v5 file;
- the BPS patches applied to Red, 8.0, 7.0, 6.9, 6.8 and 5.11 give exactly the 9.0 ROM;
- a real launch in mGBA, and in RetroArch with the Gambatte and SameBoy cores;
- a cable session between the 9.0 and the 8.0 builds (scripted, two emulators).

**Compatibilité (texte des notes de version)**

- Deux jeux en 9.0 sont entièrement compatibles par câble : l'objet tenu, la Ball et le talent voyagent avec le POKéMON.
- Avec un jeu en 8.0, en 7.0 ou Rouge / Bleu / Jaune :
  - un POKéMON qui tient un objet ne peut pas être échangé ; retirez l'objet avec OBJET > PRENDRE ;
  - les autres s'échangent ; arrivés dans l'ancien jeu, ils perdent leur Ball et leur talent caché, même s'ils reviennent ensuite ;
  - les règles de la 8.0 restent valables (PUISS. CACHEE avec la 7.0) ;
  - un POKéMON qui connaît DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE ou ATTRACTION ne s'échange pas et ne combat pas : ces capacités marchent en combat par câble entre deux 9.0 seulement, elles sont refusées face à la 8.0.
  - Les combats par câble se jouent toujours sans objets ni talents.
- La 9.0 convertit votre sauvegarde (8.0, 7.0 ou plus ancienne) au premier chargement. Une fois convertie, la 8.0 ne peut plus la lire.
  Gardez une copie du fichier .sav avant de passer en 9.0.
- Si une PIERRE STASE était confiée à la PENSION, le POKéMON gardé la tient désormais, et la vôtre reste dans le SAC.
- Les talents n'agissent qu'en règles MODERNE (OPTIONS, page 3). Les objets tenus agissent dans les deux règles.

## As built

Notes of each step (deviations from the plan, numbers measured) are added below as the step lands.

### B9.1 as built

Measured on top of `b90be901` (`make -j16`, `python3 tools/gx/bank_space.py`, `pokered.map`). Page: [hooks.md](hooks.md).

- **Dispatcher.** `rst $30` at `$0030` (`jp GXHookDispatch`, 3 bytes), `GXHookDispatch` in a floating ROM0 section
  (66 bytes): **ROM0 376 -> 307 free (-69)**, against about -50 in the plan. The extra 19 bytes keep every frame
  on the stack, so nested hooks need no RAM, and keep `bc` untouched. A site costs 182 M-cycles (0.5 % of a
  double-speed frame). Site macro `gxhook HOOK_*`, table macro `hook_target`. The ids are in
  `constants/gx_hook_constants.asm`, in **one block per step** (B9.2 `$08`, B9.3 `$10`, B9.4 `$18`, B9.5 `$20`,
  B9.6 `$40`, B9.7 `$50`, B9.8 `$58`, B9.9 `$98`, B9.10 `$a0`, debug tests `$f0`), so parallel steps never edit the
  same line. The table is the floating section `"GX Hooks"`, 4 bytes in the release build.
- **Vectors checked.** `$0028` holds `IsPartyMonEgg` (floating `"Egg ROM0"`), so `rst $28` is not free.
  `$002c`-`$003f` was free. `$0038`-`$003f` stays padding (the crash vector), and `b91_hook_dispatch.py` fails if a
  floating ROM0 section ever lands there.
- **Deviation: the "tight banks" are not tight.** The table in [Room](#room-battle-core-tight-banks-and-the-rst-30-hook)
  counts the free bytes of each bank in the map. Only pinned banks are limited by them. `$1d` (`"Natures"`), `$3d`
  (`"Happiness"`), `$0b` (`"Breeding Data"`), `$25` (`"Bill's PC"`) and `$32` (`"Status Screen GX"`) hold
  **floating** sections. When such a section grows, `rgblink` moves it to another bank. This was tested: adding 300
  bytes to `"Happiness"` and to `"Natures"` linked fine, and the two sections went to `$3a` and `$21`. The pinned
  banks that Batch 9 hooks have plenty of room: `$03` 1 419, `$04` 1 340, `$0e` 2 271, `$14` 5 582, `$15` 4 622
  (room = 16 KiB minus the pinned sections, as in `bank_space.py --all`). Only the Battle Core (`$0f`, 239, B9.2) and
  `$1a` (1, not hooked) are tight. So:
  - **Boss natures moved anyway**, as planned: `FindBossNature` and `BossNatures` went to the new floating section
    `"Boss Data"` (`engine/pokemon/boss_data.asm` + `data/trainers/boss_natures.asm`, 471 bytes), called through
    `HOOK_FIND_BOSS_NATURE`. The reason is not room. It gives the hook a real user that every trainer party
    exercises, and B9.5's `boss_items.asm` its section.
  - **Nothing left `"Happiness"`** (bank `$3d`). Moving a routine would only add a hook and gain nothing.
  - Later steps should read `bank_space.py --all` (the room of pinned banks) and the size of their own floating
    section, not the free bytes of a bank.
- **Free bytes per bank in the map, before -> after** (they move with every link): `$03` 15 -> 15, `$04` 7 -> 7,
  `$0b` 128 -> 128, `$0e` 62 -> 62, `$0f` 239 -> 239, `$14` 43 -> 43, `$15` 13 -> 13, `$1a` 1 -> 1, `$1d` 3 -> 42
  (`"Natures"` itself moved to `$23`), `$25` 4 -> 1, `$32` 0 -> 0, `$3d` 8 -> 24. Floating ROMX 983 123 -> 983 120
  free.
- **Tests.** New: `tooling/b91_hook_dispatch.py` (vectors, table, registers in and out from ROM0 and ROMX, flags
  both ways, nested hooks, a timer interrupt swept over every instruction of the dispatch, single and nested, 1 424 runs, the real hook in
  the release ROM). It runs on debug-only test hooks in banks `$7c`-`$7e` and a debug-only ROM0 site.
  `natures/b85_boss_natures.py` and `post-game-battles/` are unchanged and pass. `natures/b73_struct_audit.py`
  lists the 3 new files that name `FindBossNature`, and `natures.asm` goes from 47 to 46.

### B9.2 as built

Measured on top of `2465e359` (release build, `bank_space.py --all`, `pokered.map`). Page: [hooks.md](hooks.md#users).

- **Battle Core `$0f`: 239 -> 773 free bytes (+534)**, against 640 or more. `TypeEffects` stays in the Battle Core.
  The four effects (`BideEffect`, `SwitchAndTeleportEffect`, `MimicEffect`, `DisableEffect`) and their texts,
  `IsUnaffectedText` included (only Teleport used it), left for the floating section `"Battle Effects GX"`
  (`engine/battle/effects_gx.asm`, 613 bytes). Their old labels are 3-byte stubs (`gxhook HOOK_*`, `ret`), so
  `MoveEffectPointerTable` and every caller are unchanged. Hook ids `$08`-`$0c`: the four effects and
  `HOOK_BATTLE_RANDOM`. `"GX Hooks"` grows from 4 to 40 bytes. ROM0 unchanged (307 free). Floating ROMX
  975 230 -> 975 115 free (-115: the new section and the table, minus the room the Battle Core gained).
- **Deviation: `BattleRandom` through a hook, not `callfar`.** The plan said "calls back into the Battle Core become
  `callfar`". `BattleRandom` returns its draw in `a`, and `Bankswitch` returns the bank in `a`, so a `callfar`
  would lose the draw. The six draws go through `HOOK_BATTLE_RANDOM` (2 bytes, every register as with a `call`).
  Later steps can use it from any bank. The other calls back are `callfar` / `jpfar`, at points where `a`, `b`,
  `c` and `hl` are dead. `PlayBattleAnimation` and `PlayBattleAnimation2` take `a`: the moved code writes
  `wAnimationID` (their first instruction) and far-calls the rest (`PlayBattleAnimationGotID`, and a new local
  label `PlayBattleAnimation2.gotID`, 0 bytes).
- **What differs, and why it does not matter.** The registers an effect returns with (the core reloads them: every
  effect is reached through `JumpMoveEffect`, which sets `b` and returns), the dead register copies in `wPredef*`,
  the stack depth (the hook frame), and a few hundred cycles, so a frame can end at another instruction. In a
  single-player battle `BattleRandom` reads `Random`, which already depends on timing. In a link battle it reads
  the shared list, which does not depend on timing.
- **Tests.** `battle-rules/b92_moved_effects.py` runs every scenario on this build and on a build of `gx-8.0` (release
  SHA1 `55c93e01` checked). It makes 138 effect calls: the 6 moves, both sides, wild and trainer, GEN 1 and MODERN,
  and every branch of the four routines (Teleport's level test passed, failed and after a rejected draw; Roar's
  "but it failed" in a trainer battle; Mimic's menu, random pick, link, invulnerable target and miss; Disable's
  re-draw on an empty slot or one without PP, no PP, already disabled, link and miss; Bide on 2 or 3 turns).
  `BattleRandom` is forced to the same draws in both builds. WRAM and HRAM after each call must be identical,
  except the bytes that follow the frame, the audio, the stack or a bank number (listed in the test). The texts
  and the number of draws must be identical too. It also plays 9 real turns on both builds, with the same texts
  and battle state. A mutant that drops one write of `BideEffect_` fails it. The test takes 30 seconds. It
  injects its calls at `Joypad` only, because the harness's hook on `DelayFrame`'s `halt` runs on every cycle of
  the halt, which was 30 times slower here.

### B9.3 as built

Measured on top of `2465e359` (`make -j8`, `python3 tools/gx/bank_space.py --all`). Page: [save-v5.md](save-v5.md).

- **Room.** ROM0 307 free (unchanged), Battle Core untouched. Pinned banks: `$03` 1 419 -> 1 337 (the 20 entries of
  `ItemUsePtrTable`, the berries in `ItemUseMedicine`, `IsKeyItem_`), `$04` 1 340 -> 1 337 (the 3 berries of
  `UsableItems_PartyMenu`), `$01` 357 -> 2 533 (see below). Floating ROMX 975 230 -> 974 619 free (-611: names, prices,
  `InitMonGXBytes` 83 bytes with its two stubs, `MigrateToV5` 61 bytes).
  The review fixes add 22 floating bytes (974 597 free: the gate, the strict test, slot 2's saved copy) and 1 in `$03`
  (1 336: `KeyItemFlags` now has a bit for each floor, which `IsKeyItem_` copies, 22 bytes).
- **Deviation: item names and prices left bank 1.** The 20 new entries overflowed `bank1` in the debug build (by 231 bytes).
  Every reader switches to `BANK(ItemNames)` / `BANK(ItemPrices)`, so both tables moved unchanged to the floating section
  `"Item Data"`.
- **Deviation: `MigrateToV5` runs in `FinishMigration`**, after `ConvertDayCare2Play`, not in `UpgradeGXSave`. The Everstone
  bits and slot 2 are in the extension block, which `LoadGXExtData` loads after `UpgradeGXSave`. `UpgradeGXSave` still writes
  version 5 (through `GX_SAVE_VERSION`), and v3 reaches v5 in one load.
- **Deviation: `ConvertDayCare2Play` is gated on the file's version** (after the B9.3 review, C1). B9.3 is the first build that
  runs `FinishMigration` on a v4 file, and `FinishMigration` converts slot 2. A power cut after the block copy leaves slot 2
  holding `EVERSTONE` in a v4 file, which 8.0's struct test would convert again as stat exp. The first version loosened the test
  (`IsV5BoxMon`: slot masked, any item up to `NUM_ITEMS`, any ball up to 15), which let realistic 6.x Pokémon pass for converted: a CARBOS-boosted
  Speed stat exp with a little Special stat exp kept its stat exp as EVs and got a key item and an unknown ball. The fix:
  `ConvertDayCare2Play` returns on a file whose own version byte is 4 or more (as 7.0 and 8.0, which never ran it on v4 data),
  and `IsV5BoxMon` is 8.0's strict test again, with byte 24 at 0 or `EVERSTONE`. The bound on v3 structs is 8.0's
  ([save-v5.md](save-v5.md#the-migrations-struct-test-isv5boxmon)); `save-compat/b93_v3_vitamins.py` fails on the first version.
- **Slot 2's stone is written in both copies of the block** (review M1). `MigrateToV5` writes byte 24 of the saved copy and
  its checksum in two consecutive stores (13 bytes), so the block copy of the migration save rewrites identical bytes and a
  cut inside it keeps the slot and the breeding flags. The remaining window is one instruction.
- **`InitMonGXBytes`** (`engine/pokemon/new_mon_gx.asm`, hook `$10`) replaces the zeros writer of `WriteNatureByte` for every
  new Pokémon. The origins `NEW_MON_*` are in `constants/ability_constants.asm` (the first five equal `ABILITY_ORIGIN_*`).
  `GetNewMonItem` / `GetNewMonBall` are created as stubs returning 0 (`new_mon_item.asm`, `new_mon_ball.asm`), for B9.5 and
  B9.7 to fill in (contract: b = species, c = origin, de = the nature byte, a = result, bc and de kept). Hooks:
  `HOOK_INIT_MON_GX_BYTES` `$10`, `HOOK_NEW_MON_ABILITY_SLOT` `$11` (a wild Pokémon's slot ORed into `wEnemyMonNature`),
  `HOOK_MIGRATE_TO_V5` `$12`.
- **WRAM: the 14 bytes are all declared.** That is the 7 of the table, plus `wCaptureBall` (the optional 8th byte of B9.7) and
  `wBattleWeather` (B9.13, asked by [batch9-abilities-complete.md](batch9-abilities-complete.md)), and 5 free bytes. B9.3 clears
  none of them: each step clears its own.
- **Interim limits** (until B9.6 / B9.9):
  - The cable only masks the slot. A traded Pokémon arrives with slot 0, and the player's own party is back at slot 0
    after a cable session, because the party is rewritten in the wire format and read back.
  - The PIERRE STASE is now sellable, while the Day Care bits still drove `InheritEggNature` until B9.6 (which made it read the held item).
- **French names.** The plan's spellings are used (`POUDRE CLAIRE`, `BALLE LUMIERE`, `BANDEAU`). Crystal FR writes
  `POUDRECLAIRE`, `BALLELUMIERE` and `BANDEAU +`.
- **Tests.** New: `save-compat/b93_{layout,v5_migration,power_cut,downgrade,v3_chain}.py`, `natures/b93_nature_bits.py`,
  `save-compat/make_v4_80_save.py` with `fixtures/v4_gx80{,_slot2}.{sav,rtc,json}` (made by the 8.0 release ROM). Updated:
  the save-compat tests of B7.3 and B8 (target version 5), the nature-byte tests (slot masked or checked; the wild and gift
  draws use one more `Random`), `b71_data` / `b84_mints` (PIERRE STASE, floors), `b73_struct_audit` (`MON_ITEM`, `MON_BALL`,
  `ABILITY_SLOT_MASK` counted; the 2 new files reviewed).

### B9.6 as built

Measured on top of `8a9519a6` (`make -j16`, `python3 tools/gx/bank_space.py --all`). Page: [held-items-ui.md](held-items-ui.md).

- **Room.** ROM0 304 free (-3 against the 307 of the B9.3 notes: `GiveItem` and the helpers the menu needs are called, nothing new
  lives there). Battle Core untouched. New floating section `"Held Item Menu"` (`engine/menus/held_item_menu.asm`): 612 bytes
  (`$0264`), in bank `$3e` after the link. Pinned banks now: `$04` 1 301 free, `$0e` 2 258, `$14` 5 567, `$15` 4 662, `$25` 4 975.
  Floating ROMX 973 114 free (974 597 after the B9.3 review: about -1.5 KB for the menu, 3 new objects and scripts, the prize
  window data, the new texts and the berries in the marts). Banks `$19` / `$1a` / `$1b` / `$31` stay pinned at 32 / 1 / 0 / 0 bytes
  of room, as before.
- **Deviations from the plan.**
  - **`MAX_ITEM_LIST_LENGTH` is 26** (it was 24 when B9.3 counted 21 mints): the mint clerk of Celadon 5F lists 21 mints plus
    CEINTURE PRO, ORBE VIE and GRELOT COQUE, so the list needs 24 items, the count and the `$ff`. `wItemList` shares its bytes with
    the 28-byte Gym statue text, so no WRAM was added.
  - **The egg's ball** is the mother's (the partner of a Ditto): `InheritEggBall` in `breeding.asm`; a MASTER BALL becomes a POKé BALL.
  - **The Game Corner window** fits the counter: a window tile at (8, 2) in `GameCornerPrizeRoom.blk`, so the 3 items did not go to the
    4F clerk. Windows 2 and 3 now share the item-name path of the prize menu.
  - **The 3 post-League items** (CEINTURE PRO, ORBE VIE, GRELOT COQUE) are in the mint clerk's stock at ¥10 000, since a clerk that
    already sells endgame items has the right audience; the plan only said "Celadon 5F".
  - **The keepers lose their callfars** and the `daycare_keeper` macro its third argument (bank `$15`). `sGXBreedFlags` bits 3-4 are
    no longer written; bit 5 still gates the old man's gift.
  - **`GetHolderName` and the swap** keep nothing across the YES / NO box (see the page): the pick is rebuilt from the list scroll
    offset and the saved cursor.
- **Sources as built.** Berries on the stat-item clerk; the 4th prize window (VIVE GRIFFE and LENTILSCOPE 2000, BOULE FUMEE 800);
  hidden items POUDRE CLAIRE (Seafoam B1F) and RESTES (Celadon Diner); BANDEAU from the Karate Master after the Dojo; PIECE RUNE (40
  species) and OEUF CHANCE (100 species) from two new Oak aides on Route 16 / 18 Gate 2F; GRELOT ZEN from the Seel fan; the Vermilion
  CANARTICHO holding a BATON. Four new event flags in `const_skip` gaps.
- **Tests.** New `held-items/b96_party_menu.py` (contact sheet), `b96_pc_daycare.py` (replaces `breeding/b77_everstone.py`),
  `b96_evolution.py`, `b96_sources.py`, helpers in `tools/gx/held_tools.py`.
- **Left for B9.5 / B9.7.** Battle effects of the items, the item on the status screen, balls in capture. B9.6 only moves the byte.

### B9.7 as built

Page: [status-page3.md](status-page3.md). Measured on top of `8a9519a6` (`make -j16`, `python3 tools/gx/bank_space.py --all`).

- **Room.** ROM0 307 free (unchanged), Battle Core 773 (unchanged), `$03` 1 336 -> 1 330 (the `wCaptureBall` store in
  `ItemUseBall`, 6 bytes), `$04` 1 337 -> 1 338 (the hook site is 2 bytes where the call was 3). Floating ROMX about -0.6 KB:
  `status_page3.asm` 379 bytes (code and texts, in the `"Abilities"` section), `new_mon_ball.asm` about +34 bytes (the stub
  became the lookup, `BallCodeItems` and `GetEggBall`), and about +190 bytes of hook table, because ids `$50`-`$51` extend the
  table up to `$51` (the other blocks will fill the gap).
- **Layout.** Differs from the plan's sketch: name and BALL at the top right next to the picture, then OBJET, the TALENT label
  and a framed box (name, 3 lines). The GEN 1 line sits between the name and the description, in a row that is empty under the
  MODERN rules, so both rule sets use the same frame and the same description rows. An item name is 13 tiles at most, so the
  fields are frameless (a frame would leave 12).
- **Hook.** `HOOK_STATUS_PAGE3` (`$50`) replaces the `WaitForTextScrollButtonPress` of `StatusScreen2`; `HOOK_EGG_BALL` (`$51`) is
  the egg rule for B9.6 / B9.10. One site only, in a pinned bank, not between a VRAM wait and its write, `rWBK` is 1.
- **Ball at capture.** `ItemUseBall` stores `wCurItem` in `wCaptureBall` (the plan's optional byte), `GetNewMonBall` maps it to
  the code for `NEW_MON_CAUGHT` and clears it. Party full, Safari and every ball go through that one path. `NEW_MON_LINK` stays
  0 for B9.9. **The egg's ball is not written yet**: B9.6 and B9.10 call `HOOK_EGG_BALL` from `breeding.asm` (see
  [status-page3.md](status-page3.md#the-egg-geteggball--hook_egg_ball-for-b96-and-b910)).
- **Defensive display.** Ball code >= 5, reserved bits, an item past `NUM_ITEMS` and a struct without species never index
  past a table: POKé BALL, RIEN and RIEN (B9.3 review, M4).
- **Test notes.** A capture sets the `TRANSFORMED` bit and a second `ItemUseBall` in the same battle then reads a METAMORPH (the
  game's own quirk, line `.skip6`): `b97_ball.py` resets `wEnemyBattleStatus3` and the species between throws. `SendNewMonToBox`
  inserts the new Pokémon at the **front** of the box.

### B9.9 as built

Measured on top of `f30fa1b6` (`make -j16`, `bank_space.py --all`, `pokered.map`). Page: [link-protocol.md](link-protocol.md).

- **Room.** ROM0 307 free and Battle Core untouched (unchanged). The floating section `"Natures"` (which holds `link_gx.asm`)
  grows from 2 020 to 2 410 bytes (+390, against "about -150" in the budget table: the plan counted the encode and decode,
  and the item check, the move name in the refusal and the two-pass decode came on top). Floating ROMX 974 518 -> 974 119 free
  (-399, with 9 bytes in `new_mon_gx.asm`). WRAM: no new byte (`wLinkSharedLastItem` was declared by B9.3). `make check`: 0 too wide.
- **Format as planned**: side channel entry = Sp. Def EV, nature (slot masked), item, ball, 0; extension block `n = 4` (last move,
  last item, slots of 1-3, slots of 4-6), 9 bytes, 194 of 200. `n >= 4` is read as 9.0, `n` of 1-3 as 8.0.
- **Deviation: own party items are not re-checked.** The plan keeps "kept if holdable and `<= wLinkSharedLastItem`" for what is
  received. For our own party (decoded from `wLinkOwnSideChannel`, slots from the list we sent) `wLinkSharedLastItem` holds
  `LINK_ITEMS_TRUSTED` (`$FF`) while it is decoded, so a session never takes an item away from us: a later change of the holdable rule
  must not be what costs a player an item, and a cable session must not be where the difference costs a player an item. Only what cannot
  travel is repaired at encode time (an item above `$A1`, the ball's high nibble, byte 26).
- **Deviation: `InitMonGXBytes` keeps bytes 24-25 for `NEW_MON_LINK`** (`new_mon_gx.asm`, 9 bytes) instead of asking
  `GetNewMonItem` / `GetNewMonBall`: the stubs belong to B9.5 / B9.7, which fill them for captures and gifts, and the cable bytes
  are checked by `FinishLinkParty` already. Merge note: if B9.5 or B9.7 also touch that tail of `InitMonGXBytes`, keep the
  `cp NEW_MON_LINK` branch.
- **Holdable = B9.6's rule** (review M1, M2). `LinkItemHoldable` calls `IsItemHoldable` (through `IsCurItemHoldable`, a farcall loses `a`)
  and saves / restores `wCurItem`, the same byte as `wCurPartySpecies`: not a key item, not a Mega Stone, not COIN, not a floor or a TM.
  `LinkItemKept` adds the bound `<= wLinkSharedLastItem`. `CheckLinkTradeMon` refuses only a holdable item above that bound: a held
  byte that is not holdable counts as "holds nothing", as OBJET says (B9.6), and the partner drops it. Test: `b99_coin_holdable.py`.
- **The refusal names the move** (review note of B9.3): `LinkMovesUnknown` returns the offending move, `GetMoveName` fills
  `wNameBuffer` and the text uses `text_ram` ("*MOVE*: échange refusé." / "combat annulé."). The item refusal names the Pokémon
  ("*NICKNAME* / tient un objet." then "Retire-le avant / l'échange."): both fit the box, `make check` 0 too wide, rendered and looked at
  (`~/Images/pokemon-gx-tests/b99/`; the scripted flow runs from the overworld, so the test copies `wTileMap` to the BG map by hand
  before the snapshot: the older `b76_*` snapshots of the same flow show the overworld, not the box).
- **Hooks.** None: `link_gx.asm` is a plain section and the cable needs no `rst $30` site.
- **Tests.** New: `natures/b99_link_unit.py` (33 checks), `b99_link_trade.py` (9.0 to 9.0, the real 8.0 release build, Red),
  `b99_link_battle.py` (a Colosseum battle against 9.0, 8.0 and Red). Updated: `b76_link_unit` / `b76_link_trade` /
  `b76_link_battle` (the 9.0 block is sent; `EXT_LEN` is 9), `b93_nature_bits` (a cable Pokémon keeps bytes 24-25),
  `link_tools.py` (the 9.0 model: `ext90`, `ext_fields`, `random_v9_struct`, the key item table read from
  `data/items/key_items.asm`). The 8.0 partner of `b99_link_trade` is the real build: its `EncodeLinkParty` makes the channel and
  the block, and its `DecodeLinkParties` reads what we sent (GX partner, last move `$C0`, nature `$80`-`$98`, bytes 24-26 = 0).
- **Interim limits of B9.3 are gone**: our own slots survive a session, and a cable Pokémon keeps its slot, item and ball.
- **For the later steps.** B9.12 adds moves `$C1`-`$C5`: an 8.0 partner refuses them through the unchanged
  `wLinkSharedLastMove` (the extension block keeps byte 0 as the last move). The refusal text already names the move.

### B9.12 as built

Measured on top of `719ef222` (`make -j16`, `bank_space.py --all`, `pokered.map`). Pages: [abilities.md](abilities.md),
[move-tutor.md](move-tutor.md), [link-protocol.md](link-protocol.md), [the addendum](batch9-abilities-complete.md).

- **Room.** ROM0 304 -> 302 free (-2: `GetItemPrice`, the only ROM0 file touched; `b72_calcstat_golden` keeps the floor of 300); Battle Core `$0f` 736 -> **735** (see the first
  deviation); bank `$10` -92 (`GetSpeciesWeight`, `MegaWeights`) and `$0e` -102 (the tutor and its second list); floating ROMX
  969 361 -> 966 561 free (-2 800: the 31 names and descriptions, the learnsets, the slot table, the five move rows).
  **On the merged tree (after B9.8 and B9.9, review fixes included):** ROM0 302, Battle Core 686 (B9.8 left 687: the same 1 byte), `$0e` 2 111
  (2 138 before the review fixes: +27 bytes for the trainer rule and the AI skip below), `$10` 5 357, floating ROMX 962 392. The floating section
  `"Abilities"` is 10 527 bytes. `make check`: 1 792 files, **0 too wide**. WRAM: no new byte.
- **Deviation: the Battle Core loses 1 byte, not 0.** The plan counted "no Battle Core byte" for the five placeholder moves, but
  `SpecialMoveFlags` (one bit per move, generated by `gen_move_split.py`) lives in the Battle Core bank and goes from 24 to 25 bytes. Nothing
  else in the bank changed (no effect list, no `core.asm` line). B9.8 and B9.13 should budget 1 byte less.
- **Data as planned.** 127 abilities (stages I-IV: 58, 38, 15, 16), 193 species with slots 1 / 2 / hidden = 193 / 123 / 186, 87 species
  changed, the 20 real Mega abilities, the `ABILITIES_STAGE` (1-4) switch and `ABILITY_LAST_ACTIVE` 58 / 96 / 111 / 127. Numbers 1-96 did not
  move. `ABILITIES_STAGE_II` stays as an alias (`ABILITIES_STAGE >= 2`) so B9.8's code, written for it, still builds.
  `tools/gx/gen_abilities.py` is reproducible offline (PokeAPI at `2829e849`, CSVs from the directory given) and now **rewrites Appendix A**
  of this file; nothing generated was edited by hand.
- **GetMegaAbility** answers 0 for an ability above `ABILITY_LAST_ACTIVE` (the form keeps its own ability), so a Mega whose real ability is
  stage IV (AMOUR FILIAL) was inert, not wrong, until B9.14 (done there). Ability 1 of a species may be of a later stage (FEUILLE GARDE, CHLOROPHYLLE):
  it is returned and inert; page 3 shows it. Tested on the longest name, rendered and looked at (`~/Images/pokemon-gx-tests/b912/`).
- **The five moves** `$C1`-`$C5`, `NUM_ATTACKS` = `$C5` (197), all with `SPLASH_EFFECT` ("Sans effet!"), power 0, accuracy 100: DANSE PLUIE Water 5 PP,
  ZENITH Fire 5, TEMPETESABLE Rock 10, CHUTE NEIGE Ice 10, ATTRACTION Normal 15. Every animation ID shifted by 5 (the code uses the symbols; the 20
  IDs `$EB`-`$FE` stay free). Animations: MIST (rain), GROWTH (sun), SAND_ATTACK, HAZE (snow), LOVELY_KISS, shown on a contact sheet
  (`b912_new_moves_sheet.png`); the snow is HAZE's blue drops, not white: B9.13 may tint it. `MOVEFLAG_REFLECTABLE` (bit 5) is set on 29 moves,
  ATTRACTION included.
- **Tutor list 2.** A 5th NPC (Beauty) at (6, 1) of Mr. Psychic's house, next to the bookshelf: a free tile found by looking at the rendered
  room; DANSE PLUIE 144 species, ZENITH 148, TEMPETESABLE 52, CHUTE NEIGE 48 (Snowscape or Hail: `ALSO` in `gen_tutor.py`), ATTRACTION 174, all 1 500.
  `MoveTutor` and `MoveTutor2` share `MoveTutorList` (the list parameters stay on the stack until `MoveTutorBye`); the 27-move list 1 is unchanged.
  **Fixed on the way: `GetItemPrice`** took every id from `HM01` (`$C4`) as a TM, which priced CHUTE NEIGE and ATTRACTION as TMs; it now skips that
  test in `MOVESLISTMENU`. `home/names.asm` (`cp HM01`) is not reached with a move id: the tutor list names its entries with `GetMoveName` (the list shows CHUTE NEIGE and ATTRACTION in the contact sheet).
- **Level-up**: exactly the 36 entries of the addendum (18 / 5 / 9 / 4 / 0), in level order. The learnset rule "the last moves at its level"
  changes the moves of **81 (species, level) pairs** among trainers, wild slots and static Pokémon (printed by `moves/b912_learnsets.py`: TORTANK
  and GYARADOS lines at Misty / Lance / the Rival, DEWGONG and GLACEON at Lorelei, TRIOPIKEUR and ONIX in the caves, MAGMORTAR at Blaine and the Rival...).
  Each gains a weather move and loses its first move of the slot; this was a balance change, not a bug, and the review decided it for **trainers**
  (next item): the pairs that still change are wild and static Pokémon only (34).
- **Review decision: trainers keep their 8.0 movesets (open question for the user).** The coordinator's default, to be confirmed by the user:
  no gym leader, Elite Four member, rival, Giovanni, rematch or generated trainer gets one of the five new moves (they are placeholders
  until B9.13 / B9.14 and would be wasted turns). Mechanism: `WriteMonMoves` (`engine/pokemon/evos_moves.asm`) skips a learnset move that is
  `RAIN_DANCE` or later when the party under construction is the enemy's (`wMonDataLocation` lower nybble not 0, `wIsInBattle` 0: `ReadTrainer`
  and the generated trainers; a wild Pokémon has `wIsInBattle` 1 and ours has nybble 0, so both keep the new learnsets) and the previous moves of
  the learnset stay. Test: `moves/b912_learnsets.py` reads all 398 trainers through the real `ReadTrainer` in this build and in the real 8.0
  build and asserts the same species, levels and moves, none with a new move, and the post-game random trainers too.
  **To flip it** (let trainers use the new moves): delete the block between `.skipMinLevelCheck` and `.moveAllowed` in `WriteMonMoves` (about
  ten lines, marked "GX (B9.12)"), then update `b912_learnsets.py` (the 398-trainer check becomes a list of the 53 trainer pairs that change).
  Decide it before B9.13 gives the weather moves their effect: from then on a trainer with DANSE PLUIE is a real balance question.
- **The AI never favours a placeholder.** `AIMoveChoiceModification3` encouraged any move whose type is super effective, damaging or not, so
  DANSE PLUIE (Water) crowded out THUNDER against a Ground Pokémon (Lt. Surge's rematch ZAPDOS). Layer 3 now skips every `SPLASH_EFFECT` move
  (`engine/battle/trainer_ai.asm`, 4 lines); B9.13 / B9.14 give the five a real effect and may drop the skip for them. Test:
  `trainer-ai/b912_ai_placeholders.py`. With the rule above no trainer owns one anyway, so this is a second guard.
- **Weight reader**: `GetSpeciesWeight` (bank `$10`, `b` = species, `c` = Mega form, `hl` = 0.1 kg) reads the weight of the Pokédex entry,
  so no table is needed for the 196 species, plus `MegaWeights` (20 words). Nothing calls it before B9.14.
- **Hooks**: only `const_next` lines in `constants/gx_hook_constants.asm` (`$b8` B9.12, `$c0` B9.13, `$d0` B9.14, `$e0` Johto, before `$f0`); no hook site.
- **Cable**: a 9.0 sends `$C5`; an 8.0 gives `$C0`, so the five moves are refused through the unchanged guard and named in the text.
  `link_tools.LAST_MOVE_90` is `$C5`; `b99_link_unit` and `b99_link_trade` follow it. Test: `moves/b912_link_refusal.py`.
- **Tests.** New: `abilities/b912_data.py`, `moves/b912_new_moves.py`, `b912_tutor_list2.py`, `b912_learnsets.py`, `b912_link_refusal.py`,
  `pokedex-pages/b912_weight.py`. Updated: `b94_data.py`, `b94_slots.py` (127 abilities, stages 1-4), `b97_page3.py` (FEUILLE GARDE),
  `link_tools.py` (`LAST_MOVE_90` = `$C5`, models default to it), `b76_link_unit`, `b99_link_unit`, `b99_link_trade`, and the tests that hard-coded the old numbers
  (`NUM_ATTACKS` `$C0`, 24 flag bytes, `SHOWPIC_ANIM` `$C1`, Hidden Power as the last move: `b53_data`, `r1_return_unit`, `b83_hidden_power`,
  `b83c_metronome_link`; `r2_return_battle` refuses `NUM_ATTACKS + 1` instead of `$C1`; `b81_used_move_text` restarts the battle when a Metronome
  pick won it; `b92_moved_effects` ignores `wSubAnimSubEntryAddr`, a ROM address of the animation being played, and compares `wAnimationID` (the same byte as
  `wMenuItemOffset`) as a distance from `SHOWPIC_ANIM`, which moved from `$C1` to `$C6`; it also pins the nature and Attack of both foes of the real turns,
  which follow the frame timing of each build). Tests pick species by ability, never by name.
- **For B9.8's merge to re-check.** `ABILITY_LAST_ACTIVE` and `ABILITIES_STAGE` (the alias), the 5 moves in `ResidualEffects` lists (none:
  they use `SPLASH_EFFECT`), the Battle Core bank is 1 byte smaller than B9.8 measured, `ability_ids.asm` is regenerated (numbers 1-96 identical,
  97-127 new), and the hook ids `$b8`-`$ef` are now reserved.

### B9.10 as built

Measured on top of `60b5da21` (B9.8 and B9.12 merged; `make -j16`, `bank_space.py --all`, `pokered.map`, a baseline build of that commit).
Pages: [abilities.md](abilities.md#stage-ii-b910), [breeding.md](breeding.md#the-eggs-ability), [hooks.md](hooks.md).

- **Room.** ROM0 302 free (**unchanged**); Battle Core `$0f` 686 -> **682** (-4: the type chart 2, the two flinch sites 4, the leech seed 4; the
  speed order rides on `HOOK_HELD_QUICK_CLAW`; the six side-effect draws are in the Battle Core too, `effects.asm` being part of it: -6);
  `$04` 1 302 -> 1 300 (-2, the `EndOfBattle` hook); no other pinned bank
  moved. Floating ROMX 962 419 -> 960 173 free (**-2 246**): `"Held Items"` (holds `abilities.asm`) 5 995 -> 7 466, `"Abilities"` 10 641 ->
  11 109 (the field file), `"Breeding Data"` +110, `"Natures"` +2, `"Happiness"` -5. `make check`: **0 too wide**. WRAM: no new byte
  (`wBattleGXFlags` bits 2-3 and `wBattleGXFlags2` bits 4-6 were free). Stack: **119 bytes** at the deepest stage II path, 137 free.
- **Hooks.** Nine ids, `$a0`-`$a8` (the plan's block `$a0`-`$b7` is far from full): turn start, flinch, type chart, leech seed, side-effect
  draw, wild nature, egg cycle, after battle, egg ability. All the battle ones are off under GEN 1 rules and in a link battle.
- **What was built.** The 38 abilities 59-96 with the families of [abilities.md](abilities.md#stage-ii-b910) (damage, accuracy, hit reactions, KO
  reactions, flinch, drain, side-effect draw, multi-hit, order, trap, Mega-only), `ABILITIES_STAGE` = 2 (so the alphas get their hidden
  ability and the 16 Mega forms whose ability is numbered 96 or below get it on Mega Evolution), and the field effects.
- **Deviation: the hit reactions read the move's own type.** `wMoveType` shares its address with `wTypeEffectiveness` and the name
  buffers, and holds garbage by the time `AbilityAfterDamage` runs; PHOBIQUE (B9.8) read it there and was right only by luck of
  the byte left. The reactions now use `AbilityMoveType` (the move bytes of `hWhoseTurn`). Found by the COEUR NOBLE and COLERIQUE tests.
- **Deviation: SERENITE halves the draw** rather than doubling the stored percentage (exactly twice the chance, no cap).
- **Deviation: ANALYSTE needs the foe to have moved first this turn** (a "moved" bit set by the move loader, cleared at the turn start).
- **Deviation: PIED VELOCE and DELESTAGE change the order only** (equal priorities, through `HOOK_HELD_QUICK_CLAW`), not the escape formula.
- **Deviation: RIVALITE reads the DVs' gender** (`GetBattleMonGender`); LENTITEINTEE, FILTRE and SOLIDE ROC read the AI's type chart pairs.
- **The weather halves** (PEAU SECHE in rain and sun, ENVELOCAPE in sand) were B9.13's and are done there ([weather.md](weather.md)); BRISE MOULE has no text of its own.
- **Deviation: RAMASSAGE** applies after a win (or when a wild Pokémon flees: `wBattleResult` 0; a capture and the player's run give nothing), from a 32-item level table (not the games' 100), holding nothing, 10 %.
- **Field effects.** SYNCHRO (wild only, a draw below 128), OEIL COMPOSE (153 / 204), CORPS ARDENT (two `EggStep`), RAMASSAGE, and
  `InheritEggAbility` (60 % hidden, 80 % same slot, the parent that gives the species, a derived slot for a v4 Pokémon): see the pages above. The
  forced-draw tests found one real bug: `AbilityAfterBattle` lost the party index to a `ld bc` and used a name routine without its
  table (`GetPartyMonName2`).
- **Tests.** `b910_families.py`, `b910_off.py` (36 pairs on both sides in GEN 1 and the new hooks in GEN 1 and link), `b910_stack.py`, `b910_texts.py`
  (renders in `~/Images/pokemon-gx-tests/b910/`, looked at), `b910_field.py`; `b98_review.py` checks the stage II Mega forms and
  takes the coordinator's `wPlayerMoveNum` fix for `AbilityDamage`; `held_battle.py` treats `AbilitySideRandom`'s draw as a core draw so
  that `b98_families.py` keeps its seeds. Full suite on the tree merged with `cfc46dff` (B9.12 and its review fixes): every test passes after
  the adjustments below; merged tree: ROM0 302 free, Battle Core 682, `$04` 1 300, floating ROMX 960 146 free.
- **Review fixes (Opus).** TINTED LENS / FILTER / SOLID ROCK no longer clobber `wMoveType` (METAL COAT, DRY SKIN); a leech seeder knocked out
  by SUINTEMENT in the residual faints before it moves (two checks in `core.asm`, +16 bytes: Battle Core **666** free); PIED VELOCE undoes the
  MODERN halving, not a quartering; GARDE MAGIK blocks BOOM FINAL and SUINTEMENT; ANNULE GARDE is not lowered by BRIGHTPOWDER (Fly / Dig stay
  out of reach: a deviation); `turn(end_on_switch=...)` is opt-in; the bit allocation of the two GX flag bytes is written in `ram/wram.asm`.
- **Older tests adjusted for the new rules.** `b66_egg_creation` (the egg draws once more: 5 draws), `b96_pc_daycare` and `b73_creation` (an egg
  or an alpha can have the hidden slot 3), `b73_struct_audit` (new readers of the nature byte), `b64_reader_audit` (RAMASSAGE skips eggs),
  `b97_page3` (the Mega-only abilities have no species slot), `b92_moved_effects` (`wPredefParentBank` follows the bank layout),
  `b912_new_moves` (the player's status is cleared between moves: a full paralysis of the sequence skipped two of them).

### B9.13 as built

Branch `worktree-agent-adc42bc69a393a915`, from `feat-gx-expansion` at `f7f40275` with B9.12 merged. Design: [batch9-abilities-complete.md](batch9-abilities-complete.md#weather-b913);
the built system: [weather.md](weather.md).

- **Room.** ROM0 302 free (unchanged); Battle Core `$0f` 686 -> **651** (-35, on the tree with B9.8, B9.9 and the B9.12 review fixes); `$0e` 2 111 -> 2 098 (-13, `trainer_ai.asm`); floating ROMX
  962 392 -> 960 179 free (-2 213; `weather.asm` and its texts are 1 810 bytes; `"Held Items"` is `$1eab` bytes and ends at `$7ff8`). `make check`: 1 796 files, **0 too wide**.
  WRAM: `wBattleWeather` is B9.3's (bits 6 and 7 are used); the arrived bits are in `wBattleGXFlags3`, a byte of its own taken from the 5 free ones after it (review I3), with `wBattleGXFlags4` reserved for B9.14.
- **Hooks.** Eleven ids `$c0`-`$ca`: tick, effect, charge, damage, accuracy, stats, freeze, loaded player / enemy, AI (see [hooks.md](hooks.md)). They are **not** gated by
  `HeldItemsActive`: the moves and their effects on moves must work in a link battle; the abilities are gated inside each routine by `AbilityOfSide`.
  `ABILITIES_STAGE` is now 3.
- **The turn start** is `callfar WeatherTurnStart` where `MainInBattleLoop` called `MegaTurnStart`; `WeatherTurnStart` calls `MegaTurnStart` first, so B9.10 can
  change that routine freely. Nothing else of the Mega code is touched.
- **Deviations from the design.**
  1. *Bit 7* of `wBattleWeather` (free in the design) marks "SOLARBEAM skipped its charge": the text must follow "X lance LANCE-SOLEIL!", but the hook at the charge site runs
     before it, so the text is printed at the damage step. On screen the sun text ("rayonne!", the charge text of the move) comes before the beam animation.
  2. *The count* (not a deviation: it is Gen 3-9). The cast turn already ticks, so a move gives four ticks with effects and the fifth prints the end text.
  3. *(Reversed by the review.)* A Speed tie after a doubler is now drawn 50/50 (`AbilitySpeedOrder` calls `WeatherEnemyFirst`), like every other tie.
  4. *FEUILLE GARDE* has its own checks (`WeatherSunActive` in `AbilityCanInflict`, `AbilityEffectBlocked`, the Rest path) rather than rows in `AbilityEffectRules`.
  5. *The AI* skips weather moves in layer 3's type pass, and the layer-4 status pass treats `WEATHER_EFFECT` as neutral; `HOOK_WEATHER_AI` adds its adjustment.
  6. *Texts.* The sand damage text has no "!" (18 tiles with RHINOFEROS ennemi before the arrow).
  7. *No snow setter ability*, as in the design (W1).
- **Rendered and looked at** (`~/Images/pokemon-gx-tests/b913/`): casts, ticks (with the animation in the colours of the weather), end texts, failures, the sand damage with the
  longest names, the ability heals and losses, the setter entries, SOLARBEAM with and without the sun. The rain and sun casts reuse MIST's and GROWTH's palette flash (the purple frame
  is MIST's own, seen on the move itself); the snow is HAZE's blue drops, not white (B9.12's choice, not changed here).
- **Merge notes.** *B9.10* sets `ABILITIES_STAGE` 2 and owns `MegaTurnStart`: after both merges the stage is 3; no other overlap in `abilities.asm` (B9.13 touches `AbilityEntryPlayer_`,
  `AbilityEntryEffect`, `AbilityCanInflict`, `AbilityEffectBlocked` only). *The B9.12 review fix* (merged into this branch from `cfc46dff`): layer 3 skips `SPLASH_EFFECT` moves, which the four weather moves no longer are, so B9.13 added the same skip for
  `WEATHER_EFFECT` right after it (both lines stay; ATTRACT kept `SPLASH_EFFECT` until B9.14, which gave it `ATTRACT_EFFECT`) and layer 4 rates the cast (`HOOK_WEATHER_AI`). Trainers do not learn the weather moves
  (`WriteMonMoves` skips `$C1`-`$C5` for enemy parties), so no trainer uses a weather move until the user flips that decision, and the AI rules are tested by calling the routines (`b913_ai_weather.py`).
  The four moves no longer use `SPLASH_EFFECT` (`moves.asm`, `add_moves.py`, `b912_new_moves.py` updated).
- **Review fixes** (`fix: B9.13 review`). C1: `HOOK_WEATHER_LOADED_ENEMY` also ends `LoadEnemyMonFromParty` (the cable partner's load path), 651 -> 649 free in the Battle Core. I1: `WeatherTick` ends with `callfar ReadPlayerMonCurHPAndStatus`. I2: the enemy load hook skips the bit while `wFirstMonsNotOutYet` is set. I3: the arrived bits moved to `wBattleGXFlags3`. M1: the bits are cleared before `MegaTurnStart`. M2: the tie after a doubler is drawn. M3: THUNDER in the sun scales by 5/7 (`WeatherScaleE`). Both Quick Claws now fall through to the Speed path. Test: `b913_review_fixes.py`. Merged with B9.10 (`141c7e88`): the weather doublers are a case of `AbilityEffectiveSpeed`, so `AbilitySpeedOrder` compares both sides' effective Speeds once (no chaining; `WeatherSpeedOrder` is gone) and `WeatherSpeedOf` calls it; B9.10's flag bits stay in `wBattleGXFlags` / `2`, B9.13's in `wBattleGXFlags3`; `ABILITIES_STAGE` is 3; the Mega forms of CHARIZARD Y, TYRANITAR and STEELIX get their weather ability.
- **Tests.** New in `tools/gx/tests/weather/`: `b913_weather_moves.py`, `b913_weather_damage.py` (whole turns with ratios and the hook routines with exact values: an independent
  model would be the same arithmetic, so the multipliers are written out), `b913_weather_abilities.py`, `b913_tick_faint.py` (faint by a move and by the sand, the replacement, wild end,
  cancelled menu, double KO), `b913_gen1_link.py` (the routines with `wLinkState` battling and the tie rule of the two clocks; a full Colosseum replay was not scripted), `b913_texts.py`
  (contact sheets); `trainer-ai/b913_ai_weather.py`. Updated: `moves/b912_new_moves.py` (the effect of the four rows).
### B9.14 as built

Measured on top of `cfc46dff` (baseline built from `git archive` in a scratch directory, `make -j8`, `tools/gx/bank_space.py --all`,
`pokered.map`). Pages: [abilities.md](abilities.md#in-battle-b914-stage-iv), [hooks.md](hooks.md), [battle-rules.md](battle-rules.md).

- **Room.** ROM0 302 -> 302 (0). Battle Core `$0f` 686 -> **644** free (-42; the budget was about -35). `$0e` 2 111 -> 2 107 (-4, layer 3 of the AI). `$14` -3 (`init_battle_variables.asm` clears `wBattleGXFlags4`).
  `"Happiness"` +7 (the Low Kick branch), `"Abilities"` +15 (stage 4), `"Held Items"` **0** ($176b before and after: `AbilityOfSide` is rewritten in
  place and one hook site added). New floating section `"Abilities IV"`: **1 876 bytes** at the first commit, 2 084 after the review fixes (code, `LowKickPowers`, texts). WRAM: **one new byte**,
  `wBattleGXFlags4` (declared in `ram/wram.asm` right after `wBattleWeather`, inside the 14-byte block 8.0 left free, so 4 bytes stay free; cleared in
  `init_battle_variables.asm` with the other two): `BIT_BATTLE_BOUNCING` (bit 0), `BIT_BATTLE_GAS_PLAYER` / `_ENEMY` (bits 1-2). B9.10 and B9.13 take bits of
  `wBattleGXFlags` / `wBattleGXFlags2` and B9.13's `wBattleGXFlags3`, so B9.14 touches none of them. `INFATUATED` is bit 3 of `w*BattleStatus2`, no WRAM.
  `b93_layout.py` expects the 11 named bytes of the merged tree (B9.13's `wBattleGXFlags3` before it).
- **Placement.** B9.13 fills `"Held Items"` to the end of its bank, so, as the coordinator asked, nothing of B9.14 is in `"Held Items"` or
  `"Abilities"`: everything is in `"Abilities IV"` (`engine/battle/attract.asm`, `engine/battle/abilities_iv.asm`, `data/text/text_gx_attract.asm`),
  reached by 12 hook ids (`$d0`-`$db`) and by six retargets of B9.8's ids to wrappers that forward with `callfar` / `jpfar`. The section has local copies
  of the helpers it needs because a ROMX routine cannot switch the bank it runs in (a first version that used `FarKeepA` crashed for that reason).
- **Stage.** `ABILITIES_STAGE` = 4 (merge order B9.10, B9.13, B9.14); every ability of the 127 is active. `b98_review.py` and `held_battle.py` were touched
  (see below).
- **Deviations from the addendum.**
  - GAZ INHIBIT. is a filter on the cache read (`AbilityGasHook`) instead of zeroing the caches, so nothing has to be restored; the "disparaît" text is not printed.
    A holder that disappears by Mega Evolution or Transform is noticed late.
  - INCONSCIENT reads the unmodified stats (no badge boost; the attacker's burn is kept) and ignores the foe's evasion only.
  - INFILTRATION bypasses the substitute for damage only; contact abilities of a substituted target do not trigger. It also ignores PROTECTION and MUR LUMIERE (not on a critical hit) and BRUME.
  - AMOUR FILIAL: one crit roll and one secondary roll; not eligible: status, multi-hit, OHKO, trapping, self-KO, the two-turn moves and BIDE. Fixed-damage moves hit twice in full and recoil follows each hit (the addendum's list; an earlier line of this page listed fixed damage, charge and recoil by mistake).
  - MIROIR MAGIK rolls the accuracy of the bounced move once; ANTICIPATION ignores Hidden Power's real type; the AI's Low Kick uses the table power 50.
  - GLU, GLOUTONNERIE, GARDE-AMI and COEUR SOIN are assigned without a trigger (no item-stealing move, no ally).
  - The turn text is "<USER> / ne pense qu'à / <TARGET>" (the addendum's "est amoureux de" did not fit 18 tiles with "ennemi").
- **Review fixes** (Opus review of `c6db9406`, on top of the merge with B9.10 and B9.13): AMOUR FILIAL excludes charge, Fly, Dig and BIDE; PREDICTION follows the addendum's table
  (OHKO 150, RIPOSTE 120, nine fixed or variable moves 80, status 0, a tie drawn); Low Kick drops its flinch under MODERN rules; INFILTRATION ignores the screens;
  a double KO no longer runs the replacement's entry ability twice after a gas holder falls; INCONSCIENT keeps the attacker's burn; the AI does not throw ATTRACTION into
  MIROIR MAGIK; IMPOSTEUR fails silently behind a substitute or against a Fly or Dig user; and a bug the new tests found in ANTICIPATION (it read the bank number instead of the
  type effectiveness after `callfar`). "Abilities IV" is 2 084 bytes (+208); Battle Core is untouched (587 free on the merged tree).
- **Tests.** `b914_attract.py` (36 checks and the AI into MIROIR MAGIK), `b914_abilities.py`, `b914_stack.py` (216 bytes at the deepest path, 40 free), `b914_texts.py` (contact sheets in
  `~/Images/pokemon-gx-tests/b914/`, every sheet looked at); `held_battle.py` knows the new section for `held_rnd`; `b98_review.py` filters its form
  expectations to `NUM_STAGE_I_ABILITIES`. Weight, info, bounce, gas, imposter, infiltrator / unaware, Parental Bond and no-trigger checks are folded into
  `b914_abilities.py` rather than the eight files the table planned.

## Appendix A — abilities of every species

- Generated by `tools/gx/gen_abilities.py` (B9.12): every species has exactly the abilities of the latest games, slot 1,
  slot 2 and hidden; nothing is left out and nothing is a stand-in. The 87 species that changed since B9.4 are listed in
  [batch9-abilities-complete.md](batch9-abilities-complete.md#species-whose-abilities-change-87).
- Abilities marked `*` are numbered 59 or more: they come with stage II, III or IV (B9.10, B9.13, B9.14). Until its stage an
  ability is inert, and a slot that points to it falls back to talent 1 (`ABILITIES_STAGE`).
- Source: PokeAPI `pokemon_abilities.csv` at commit `2829e849`, default form of each species, French names from `ability_names.csv` (language 5), in capitals without accents, 13 letters or fewer.

| No. | Pokémon | Talent 1 / Talent 2 | Talent caché | Note |
|-----|---------|---------------------|--------------|------|
| 1 | BULBIZARRE | ENGRAIS | CHLOROPHYLLE\* |  |
| 2 | HERBIZARRE | ENGRAIS | CHLOROPHYLLE\* |  |
| 3 | FLORIZARRE | ENGRAIS | CHLOROPHYLLE\* |  |
| 4 | SALAMECHE | BRASIER | FORCE SOLEIL\* |  |
| 5 | REPTINCEL | BRASIER | FORCE SOLEIL\* |  |
| 6 | DRACAUFEU | BRASIER | FORCE SOLEIL\* |  |
| 7 | CARAPUCE | TORRENT | CUVETTE\* |  |
| 8 | CARABAFFE | TORRENT | CUVETTE\* |  |
| 9 | TORTANK | TORRENT | CUVETTE\* |  |
| 10 | CHENIPAN | ECRAN POUDRE | FUITE |  |
| 11 | CHRYSACIER | MUE | - |  |
| 12 | PAPILUSION | OEIL COMPOSE | LENTITEINTEE\* |  |
| 13 | ASPICOT | ECRAN POUDRE | FUITE |  |
| 14 | COCONFORT | MUE | - |  |
| 15 | DARDARGNAN | ESSAIM | SNIPER |  |
| 16 | ROUCOOL | REGARD VIF / PIEDS CONFUS\* | COEUR DE COQ\* |  |
| 17 | ROUCOUPS | REGARD VIF / PIEDS CONFUS\* | COEUR DE COQ\* |  |
| 18 | ROUCARNAGE | REGARD VIF / PIEDS CONFUS\* | COEUR DE COQ\* |  |
| 19 | RATTATA | FUITE / CRAN | AGITATION\* |  |
| 20 | RATTATAC | FUITE / CRAN | AGITATION\* |  |
| 21 | PIAFABEC | REGARD VIF | SNIPER |  |
| 22 | RAPASDEPIC | REGARD VIF | SNIPER |  |
| 23 | ABO | INTIMIDATION / MUE | TENSION |  |
| 24 | ARBOK | INTIMIDATION / MUE | TENSION |  |
| 25 | PIKACHU | STATIK | PARATONNERRE |  |
| 26 | RAICHU | STATIK | PARATONNERRE |  |
| 27 | SABELETTE | VOILE SABLE\* | BAIGNE SABLE\* |  |
| 28 | SABLAIREAU | VOILE SABLE\* | BAIGNE SABLE\* |  |
| 29 | NIDORAN♀ | POINT POISON / RIVALITE\* | AGITATION\* |  |
| 30 | NIDORINA | POINT POISON / RIVALITE\* | AGITATION\* |  |
| 31 | NIDOQUEEN | POINT POISON / RIVALITE\* | SANS LIMITE\* |  |
| 32 | NIDORAN♂ | POINT POISON / RIVALITE\* | AGITATION\* |  |
| 33 | NIDORINO | POINT POISON / RIVALITE\* | AGITATION\* |  |
| 34 | NIDOKING | POINT POISON / RIVALITE\* | SANS LIMITE\* |  |
| 35 | MELOFEE | JOLI SOURIRE\* / GARDE MAGIK | GARDE-AMI\* |  |
| 36 | MELODELFE | JOLI SOURIRE\* / GARDE MAGIK | INCONSCIENT\* |  |
| 37 | GOUPIX | TORCHE | SECHERESSE\* |  |
| 38 | FEUNARD | TORCHE | SECHERESSE\* |  |
| 39 | RONDOUDOU | JOLI SOURIRE\* / BATTANT | GARDE-AMI\* |  |
| 40 | GRODOUDOU | JOLI SOURIRE\* / BATTANT | FOUILLE\* |  |
| 41 | NOSFERAPTI | ATTENTION | INFILTRATION\* |  |
| 42 | NOSFERALTO | ATTENTION | INFILTRATION\* |  |
| 43 | MYSTHERBE | CHLOROPHYLLE\* | FUITE |  |
| 44 | ORTIDE | CHLOROPHYLLE\* | PUANTEUR |  |
| 45 | RAFFLESIA | CHLOROPHYLLE\* | POSE SPORE |  |
| 46 | PARAS | POSE SPORE / PEAU SECHE\* | MOITEUR |  |
| 47 | PARASECT | POSE SPORE / PEAU SECHE\* | MOITEUR |  |
| 48 | MIMITOSS | OEIL COMPOSE / LENTITEINTEE\* | FUITE |  |
| 49 | AEROMITE | ECRAN POUDRE / LENTITEINTEE\* | PEAU MIRACLE\* |  |
| 50 | TAUPIQUEUR | VOILE SABLE\* / PIEGE SABLE | FORCE SABLE\* |  |
| 51 | TRIOPIKEUR | VOILE SABLE\* / PIEGE SABLE | FORCE SABLE\* |  |
| 52 | MIAOUSS | RAMASSAGE / TECHNICIEN\* | TENSION |  |
| 53 | PERSIAN | ECHAUFFEMENT / TECHNICIEN\* | TENSION |  |
| 54 | PSYKOKWAK | MOITEUR / CIEL GRIS\* | GLISSADE\* |  |
| 55 | AKWAKWAK | MOITEUR / CIEL GRIS\* | GLISSADE\* |  |
| 56 | FEROSINGE | ESPRIT VITAL / COLERIQUE\* | ACHARNE\* |  |
| 57 | COLOSSINGE | ESPRIT VITAL / COLERIQUE\* | ACHARNE\* |  |
| 58 | CANINOS | INTIMIDATION / TORCHE | COEUR NOBLE\* |  |
| 59 | ARCANIN | INTIMIDATION / TORCHE | COEUR NOBLE\* |  |
| 60 | PTITARD | ABSORBE-EAU / MOITEUR | GLISSADE\* |  |
| 61 | TETARTE | ABSORBE-EAU / MOITEUR | GLISSADE\* |  |
| 62 | TARTARD | ABSORBE-EAU / MOITEUR | GLISSADE\* |  |
| 63 | ABRA | SYNCHRO / ATTENTION | GARDE MAGIK |  |
| 64 | KADABRA | SYNCHRO / ATTENTION | GARDE MAGIK |  |
| 65 | ALAKAZAM | SYNCHRO / ATTENTION | GARDE MAGIK |  |
| 66 | MACHOC | CRAN / ANNULE GARDE\* | IMPASSIBLE\* |  |
| 67 | MACHOPEUR | CRAN / ANNULE GARDE\* | IMPASSIBLE\* |  |
| 68 | MACKOGNEUR | CRAN / ANNULE GARDE\* | IMPASSIBLE\* |  |
| 69 | CHETIFLOR | CHLOROPHYLLE\* | GLOUTONNERIE\* |  |
| 70 | BOUSTIFLOR | CHLOROPHYLLE\* | GLOUTONNERIE\* |  |
| 71 | EMPIFLOR | CHLOROPHYLLE\* | GLOUTONNERIE\* |  |
| 72 | TENTACOOL | CORPS SAIN / SUINTEMENT\* | CUVETTE\* |  |
| 73 | TENTACRUEL | CORPS SAIN / SUINTEMENT\* | CUVETTE\* |  |
| 74 | RACAILLOU | TETE DE ROC / FERMETE | VOILE SABLE\* |  |
| 75 | GRAVALANCH | TETE DE ROC / FERMETE | VOILE SABLE\* |  |
| 76 | GROLEM | TETE DE ROC / FERMETE | VOILE SABLE\* |  |
| 77 | PONYTA | FUITE / TORCHE | CORPS ARDENT |  |
| 78 | GALOPA | FUITE / TORCHE | CORPS ARDENT |  |
| 79 | RAMOLOSS | BENET / TEMPO PERSO | REGE-FORCE |  |
| 80 | FLAGADOSS | BENET / TEMPO PERSO | REGE-FORCE |  |
| 81 | MAGNETI | MAGNEPIEGE / FERMETE | ANALYSTE\* |  |
| 82 | MAGNETON | MAGNEPIEGE / FERMETE | ANALYSTE\* |  |
| 83 | CANARTICHO | REGARD VIF / ATTENTION | ACHARNE\* |  |
| 84 | DODUO | FUITE / MATINAL | PIEDS CONFUS\* |  |
| 85 | DODRIO | FUITE / MATINAL | PIEDS CONFUS\* |  |
| 86 | OTARIA | ISOGRAISSE / HYDRATATION\* | CORPS GEL\* |  |
| 87 | LAMANTINE | ISOGRAISSE / HYDRATATION\* | CORPS GEL\* |  |
| 88 | TADMORV | PUANTEUR / GLU\* | TOXITOUCHE\* |  |
| 89 | GROTADMORV | PUANTEUR / GLU\* | TOXITOUCHE\* |  |
| 90 | KOKIYAS | COQUE ARMURE / MULTI-COUPS\* | ENVELOCAPE\* |  |
| 91 | CRUSTABRI | COQUE ARMURE / MULTI-COUPS\* | ENVELOCAPE\* |  |
| 92 | FANTOMINUS | LEVITATION | - |  |
| 93 | SPECTRUM | LEVITATION | - |  |
| 94 | ECTOPLASMA | CORPS MAUDIT | - |  |
| 95 | ONIX | TETE DE ROC / FERMETE | ARMUROUILLEE\* |  |
| 96 | SOPORIFIK | INSOMNIA / PREDICTION\* | ATTENTION |  |
| 97 | HYPNOMADE | INSOMNIA / PREDICTION\* | ATTENTION |  |
| 98 | KRABBY | HYPER CUTTER / COQUE ARMURE | SANS LIMITE\* |  |
| 99 | KRABBOSS | HYPER CUTTER / COQUE ARMURE | SANS LIMITE\* |  |
| 100 | VOLTORBE | ANTI-BRUIT / STATIK | BOOM FINAL\* |  |
| 101 | ELECTRODE | ANTI-BRUIT / STATIK | BOOM FINAL\* |  |
| 102 | NOEUNOEUF | CHLOROPHYLLE\* | RECOLTE |  |
| 103 | NOADKOKO | CHLOROPHYLLE\* | RECOLTE |  |
| 104 | OSSELAIT | TETE DE ROC / PARATONNERRE | ARMURBASTON |  |
| 105 | OSSATUEUR | TETE DE ROC / PARATONNERRE | ARMURBASTON |  |
| 106 | KICKLEE | ECHAUFFEMENT / TEMERAIRE\* | DELESTAGE\* |  |
| 107 | TYGNON | REGARD VIF / POING DE FER\* | ATTENTION |  |
| 108 | EXCELANGUE | TEMPO PERSO / BENET | CIEL GRIS\* |  |
| 109 | SMOGO | LEVITATION / GAZ INHIBIT.\* | PUANTEUR |  |
| 110 | SMOGOGO | LEVITATION / GAZ INHIBIT.\* | PUANTEUR |  |
| 111 | RHINOCORNE | PARATONNERRE / TETE DE ROC | TEMERAIRE\* |  |
| 112 | RHINOFEROS | PARATONNERRE / TETE DE ROC | TEMERAIRE\* |  |
| 113 | LEVEINARD | MEDIC NATURE / SERENITE\* | COEUR SOIN\* |  |
| 114 | SAQUEDENEU | CHLOROPHYLLE\* / FEUILLE GARDE\* | REGE-FORCE |  |
| 115 | KANGOUREX | MATINAL / QUERELLEUR\* | ATTENTION |  |
| 116 | HYPOTREMPE | GLISSADE\* / SNIPER | MOITEUR |  |
| 117 | HYPOCEAN | POINT POISON / SNIPER | MOITEUR |  |
| 118 | POISSIRENE | GLISSADE\* / IGNIFU-VOILE | PARATONNERRE |  |
| 119 | POISSOROY | GLISSADE\* / IGNIFU-VOILE | PARATONNERRE |  |
| 120 | STARI | LUMIATTIRANCE / MEDIC NATURE | ANALYSTE\* |  |
| 121 | STAROSS | LUMIATTIRANCE / MEDIC NATURE | ANALYSTE\* |  |
| 122 | M.MIME | ANTI-BRUIT / FILTRE\* | TECHNICIEN\* |  |
| 123 | INSECATEUR | ESSAIM / TECHNICIEN\* | IMPASSIBLE\* |  |
| 124 | LIPPOUTOU | BENET / PREDICTION\* | PEAU SECHE\* |  |
| 125 | ELEKTEK | STATIK | ESPRIT VITAL |  |
| 126 | MAGMAR | CORPS ARDENT | ESPRIT VITAL |  |
| 127 | SCARABRUTE | HYPER CUTTER / BRISE MOULE\* | IMPUDENCE\* |  |
| 128 | TAUROS | INTIMIDATION / COLERIQUE\* | SANS LIMITE\* |  |
| 129 | MAGICARPE | GLISSADE\* | PHOBIQUE |  |
| 130 | LEVIATOR | INTIMIDATION | IMPUDENCE\* |  |
| 131 | LOKHLASS | ABSORBE-EAU / COQUE ARMURE | HYDRATATION\* |  |
| 132 | METAMORPH | ECHAUFFEMENT | IMPOSTEUR\* |  |
| 133 | EVOLI | FUITE / ADAPTABILITE | ANTICIPATION\* |  |
| 134 | AQUALI | ABSORBE-EAU | HYDRATATION\* |  |
| 135 | VOLTALI | ABSORBE-VOLT | PIED VELOCE\* |  |
| 136 | PYROLI | TORCHE | CRAN |  |
| 137 | PORYGON | CALQUE / TELECHARGE\* | ANALYSTE\* |  |
| 138 | AMONITA | GLISSADE\* / COQUE ARMURE | ARMUROUILLEE\* |  |
| 139 | AMONISTAR | GLISSADE\* / COQUE ARMURE | ARMUROUILLEE\* |  |
| 140 | KABUTO | GLISSADE\* / ARMURBASTON | ARMUROUILLEE\* |  |
| 141 | KABUTOPS | GLISSADE\* / ARMURBASTON | ARMUROUILLEE\* |  |
| 142 | PTERA | TETE DE ROC / PRESSION | TENSION |  |
| 143 | RONFLEX | VACCIN / ISOGRAISSE | GLOUTONNERIE\* |  |
| 144 | ARTIKODIN | PRESSION | RIDEAU NEIGE\* |  |
| 145 | ELECTHOR | PRESSION | STATIK |  |
| 146 | SULFURA | PRESSION | CORPS ARDENT |  |
| 147 | MINIDRACO | MUE | ECAILLE SPE.\* |  |
| 148 | DRACO | MUE | ECAILLE SPE.\* |  |
| 149 | DRACOLOSSE | ATTENTION | MULTIECAILLE\* |  |
| 150 | MEWTWO | PRESSION | TENSION |  |
| 151 | MEW | SYNCHRO | - |  |
| 169 | NOSTENFER | ATTENTION | INFILTRATION\* |  |
| 172 | PICHU | STATIK | PARATONNERRE |  |
| 173 | MELO | JOLI SOURIRE\* / GARDE MAGIK | GARDE-AMI\* |  |
| 174 | TOUDOUDOU | JOLI SOURIRE\* / BATTANT | GARDE-AMI\* |  |
| 182 | JOLIFLOR | CHLOROPHYLLE\* | COEUR SOIN\* |  |
| 186 | TARPAUD | ABSORBE-EAU / MOITEUR | CRACHIN\* |  |
| 196 | MENTALI | SYNCHRO | MIROIR MAGIK\* |  |
| 197 | NOCTALI | SYNCHRO | ATTENTION |  |
| 199 | ROIGADA | BENET / TEMPO PERSO | REGE-FORCE |  |
| 208 | STEELIX | TETE DE ROC / FERMETE | SANS LIMITE\* |  |
| 212 | CIZAYOX | ESSAIM / TECHNICIEN\* | LIGHT METAL\* |  |
| 230 | HYPOROI | GLISSADE\* / SNIPER | MOITEUR |  |
| 233 | PORYGON2 | CALQUE / TELECHARGE\* | ANALYSTE\* |  |
| 236 | DEBUGANT | CRAN / IMPASSIBLE\* | ESPRIT VITAL |  |
| 237 | KAPOERA | INTIMIDATION / TECHNICIEN\* | IMPASSIBLE\* |  |
| 238 | LIPPOUTI | BENET / PREDICTION\* | HYDRATATION\* |  |
| 239 | ELEKID | STATIK | ESPRIT VITAL |  |
| 240 | MAGBY | CORPS ARDENT | ESPRIT VITAL |  |
| 242 | LEUPHORIE | MEDIC NATURE / SERENITE\* | COEUR SOIN\* |  |
| 246 | EMBRYLEX | CRAN | VOILE SABLE\* |  |
| 247 | YMPHECT | MUE | - |  |
| 248 | TYRANOCIF | SABLE VOLANT\* | TENSION |  |
| 304 | GALEKID | FERMETE / TETE DE ROC | HEAVY METAL\* |  |
| 305 | GALEGON | FERMETE / TETE DE ROC | HEAVY METAL\* |  |
| 306 | GALEKING | FERMETE / TETE DE ROC | HEAVY METAL\* |  |
| 371 | DRABY | TETE DE ROC | SANS LIMITE\* |  |
| 372 | DRACKHAUS | TETE DE ROC | ENVELOCAPE\* |  |
| 373 | DRATTAK | INTIMIDATION | IMPUDENCE\* |  |
| 439 | MIME JR. | ANTI-BRUIT / FILTRE\* | TECHNICIEN\* |  |
| 440 | PTIRAVI | MEDIC NATURE / SERENITE\* | GARDE-AMI\* |  |
| 446 | GOINFREX | RAMASSAGE / ISOGRAISSE | GLOUTONNERIE\* |  |
| 462 | MAGNEZONE | MAGNEPIEGE / FERMETE | ANALYSTE\* |  |
| 463 | COUDLANGUE | TEMPO PERSO / BENET | CIEL GRIS\* |  |
| 464 | RHINASTOC | PARATONNERRE / SOLIDE ROC\* | TEMERAIRE\* |  |
| 465 | BOULDENEU | CHLOROPHYLLE\* / FEUILLE GARDE\* | REGE-FORCE |  |
| 466 | ELEKABLE | MOTORISE | ESPRIT VITAL |  |
| 467 | MAGANON | CORPS ARDENT | ESPRIT VITAL |  |
| 470 | PHYLLALI | FEUILLE GARDE\* | CHLOROPHYLLE\* |  |
| 471 | GIVRALI | RIDEAU NEIGE\* | CORPS GEL\* |  |
| 474 | PORYGON-Z | ADAPTABILITE / TELECHARGE\* | ANALYSTE\* |  |
| 700 | NYMPHALI | JOLI SOURIRE\* | PEAU FEERIQUE |  |
| 979 | COURROUSIN | ESPRIT VITAL / ATTENTION | ACHARNE\* |  |
