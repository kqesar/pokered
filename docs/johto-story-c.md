# Johto story, part C: Route 42 to the Radio Tower, the Giovanni / Silver arc (Lot 15c)

Part C plays Crystal's middle of the game for a champion of Kanto on the converted maps: Route 42 and Mt. Mortar, Mahogany, the Lake of Rage, the
Team Rocket HQ under Mahogany's Souvenir Shop, Pryce's gym (badge 7 of the debug ROM's Johto order is bit 6), and the takeover of the Goldenrod Radio
Tower, where the roadmap's Giovanni / Silver arc is staged and the pair Jessie / James / Meowth gets its second and third scenes. **Debug ROM
only**: the story lives in the converted maps, which the release does not run until Lot 16. Part A (New Bark to Azalea) and part B (Goldenrod to
Olivine) are [johto-story-a.md](johto-story-a.md) and [johto-story.md](johto-story.md); Yellow's Mahogany scene is after the Johto League and is not here.
Tests: `tools/gx/tests/johto/b15c_*`; helper `tools/gx/b15c_session.py`.

```mermaid
flowchart TD
    R42["Route 42 + Mt. Mortar<br/>(three doors, Crystal's maps)"] --> MAH["Mahogany Town<br/>the gym is blocked by a fisher"]
    LAKE["Lake of Rage: the Red Gyarados"] -->|"Peter (Lance) knows the champion"| MART["Souvenir Shop: Peter uncovers the stairs"]
    MART --> B1["HQ B1F: Jessie, James, Meowth<br/>(party 6, levels 22-23)"]
    B1 --> B2["B2F: Ariana, the Electrodes, Siphon"]
    B2 --> B3["B3F: Silver, passwords, the executive"]
    B3 -->|"EVENT_CLEARED_ROCKET_HIDEOUT"| PRYCE["Pryce: Glacier Badge = bit 6"]
    PRYCE -->|"6th badge: Goldenrod's Rockets<br/>7th: the Tower (std script) + the broadcast calling Giovanni"| TOWER["Radio Tower 1F-4F"]
    TOWER --> KEYS["5F west: fake Director (Basement Key = event)<br/>Underground door, Warehouse Director (Card Key = event)<br/>3F shutter"]
    KEYS --> E5["5F east: Jessie, James, Meowth<br/>(party 7, levels 36-38)"]
    E5 --> ARC["the executive, then Giovanni, Silver:<br/>CHAINED fights, no heal"]
    ARC --> END["Director, Clear Bell, Team Rocket disbanded"]
```

## What Crystal already did, and what this lot added

Crystal's scripts of these maps run on the script VM since 12.4 / 14v. What was missing is small and was found by playing the area:

1. **Two std scripts were parked** (`GXStdParked`): Crystal's `GoldenrodRocketsScript` and `RadioTowerRocketsScript`, which a gym leader's script jumps to
   at the 6th and the 7th badge. Without them the takeover never started. They are now real (`engine/gx/std_scripts.asm`: the events and the flag of
   Crystal's scripts; the phone call of the "weird broadcast" is replaced by a text, below). Test: `b15c_pryce`.
2. **Key items without an id are events.** `docs/johto-items.md`: the item ids are exhausted and the converter's stand-in is `POTION`, so a
   `checkitem BASEMENT_KEY` would be true from the first step (and a `giveitem` gives a Potion under the key's name). Four spots, each in a patch file
   (`data/johto/story/`):

   | Crystal | GX | Where |
   |---|---|---|
   | *(Lot 15d: real items again, the three patches are gone)* `verbosegiveitem BASEMENT_KEY` (the fake Director) + `checkitem` at the Underground's door | `EVENT_GOT_BASEMENT_KEY_FROM_FAKE_DIRECTOR`, the jingle and "CLE SOUS-SOL" | `RadioTower5F`, `GoldenrodUnderground` |
   | `verbosegiveitem CARD_KEY` (the real Director) + `checkitem` at the 3F slot | Crystal's own `EVENT_RECEIVED_CARD_KEY`, the jingle and "CARTE MAGN." | `GoldenrodUndergroundWarehouse`, `RadioTower3F` |
   | *(Lot 15d: the real RED_SCALE again, with `itemnotify`)* `giveitem RED_SCALE` (the Red Gyarados) | `EVENT_LAKE_OF_RAGE_GOT_RED_SCALE`; no `itemnotify` | `LakeOfRage` |
   | `verbosegiveitem HM_WHIRLPOOL` (Peter) | Crystal's `EVENT_GOT_HM06_WHIRLPOOL` with the jingle and "la CS SIPHON!" | `TeamRocketBaseB2F` |

   `CARD_KEY` is a real item in GX (Silph Co.'s card), so the trap was the opposite one: a champion who finished Silph already carries it, and the Tower's
   shutter would have opened without the Underground. The test puts a Silph card in the bag and checks that the slot stays shut until the Director's event.
   Wesley's `BLACKBELT_I` is not a key: it is a real **FOCUS_BAND** (a fighter's headband; his lines follow), because a Fighting booster has no id either and a
   Potion with that name is worse than a different real item. The Rage Candy Bar stays a Potion at 300 P (a Gen 1 Potion costs 300: the shop's price is honest).
   **Siphon has no machine item** (the user decides which of the 55 machine ids to retire): the event is set, nothing is in the bag, and a Pokemon must know
   the move ([johto-field-moves.md](johto-field-moves.md)). The line becomes a `verbosegiveitem` again the day the id exists.
3. **Peter knows the champion** (`LakeOfRage` patch). Crystal's Lance introduces himself to a stranger; in GX he is the Kanto League's fourth member and has
   already lost to the player ("Tu m'as battu a la LIGUE"). Only the intro changes; his other lines (the Mart, the HQ) are Crystal's French and already
   talk to a peer.
4. **Jessie, James and Meowth**, twice, and **Giovanni / Silver** once, described below.

## Jessie, James and Meowth in Johto (third and fourth scenes, after Kanto's four and the Slowpoke Well)

Roadmap: "points strategiques ... QG Rocket d'Acajou et Tour Radio, equipes coherentes avec l'anime de la periode Johto qui changent au fil de l'aventure". A
Johto trio, scene by scene, all the **class JESSIE_JAMES** (`data/trainers/parties.asm`, debug ROM only like the Well's fifth party: the release keeps its
four, byte for byte), the same music, sprites and blast-off as [jessie-james.md](jessie-james.md):

| Where | Party | Team (lead first) | Why there |
|---|---|---|---|
| Slowpoke Well (14a) | 5 | Meowth 14, Koffing 15, Wobbuffet 15, Arbok 17 | the first Johto chapter, their Kanto team plus Wobbuffet |
| **HQ, B1F** | **6** | Meowth 22, Wobbuffet 22, Arbok 23, Weezing 23 | the foot of the stairs, in the corridor of the cameras and traps they claim; above the grunts (16-18), under the executives (Ariana 23-25, the executive of B3F 22-24 is a weak fight by Crystal's design) |
| **Radio Tower, 5F** | **7** | Meowth 36, Lickitung 37, Victreebel 37, Wobbuffet 37, Arbok 38, Weezing 38 | the corridor to the boss's room, above the executive Archer (33-35) |

Source of the teams (not deduced from memory): the Pokepedia pages of Jessie and James (the sources the brief names, the fetch of Bulbapedia was refused
with a 403): Jessie keeps Arbok and Wobbuffet and holds the Lickitung ("Excelangue") she got in the Orange Islands and traded in the Johto saga; James holds
Weezing and the Victreebel ("Empiflor") of episode 261, in the Johto League season. Meowth leads in Kanto's scenes and in the HQ, and stays in the party
of the Tower. Natures and held items are the boss rules of [jessie-james.md](jessie-james.md) (Meowth: Amulet Coin, Jolly; the others one each). The levels
are tied to the surrounding Crystal levels; the Johto level raise of the plan (40-75) is one table away: the levels are literals of `parties.asm`.

**Scenes.** B1F: three new objects (8, 9, 10: the map had 7) stand before the stairs `(3, 14)`; a step on row 16 (`x` 1-5) or a talk starts it; the
fight, the after-text and the blast-off follow the Well's script (VM, `loadtrainer JESSIE_JAMES, 6`); `EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES`
hides them for good. 5F: objects 6-8 bar the corridor at `x` 14, four coord events on `(12-13, 1-2)`; a lost fight is the blackout and the scene
replays. Their lines carry the **seed of the "new bosses" arc**: in the HQ "le BOSS parti, ce QG est notre seule chance"; in the Tower they do not want
Giovanni back ("S'il revient, adieu notre promotion!") and "un jour, c'est nous qui dirigerons la TEAM ROCKET".

## Giovanni and Silver: the broadcast, the return, the chained fights

The roadmap: "a la chute de la Tour Radio, le message de la Rocket appelle Giovanni (comme dans HGSS) ; il revient, Silver le confronte, puis combats
enchaines sans soin (Silver puis Giovanni)", decision of 2026-12-03; **the true double battle is not built**.

```mermaid
sequenceDiagram
    participant P as Player
    participant A as Executive (Archer's slot)
    participant G as Giovanni (object 9)
    participant S as Silver (object 10)
    Note over P: 7th badge: the broadcast in the gym calls GIOVANNI
    P->>A: step on (16, 5): the executive's lines, his fight (J_EXECUTIVEM party 1)
    A-->>P: beaten ("le BOSS n'a donc pas entendu notre appel?")
    G->>P: walks in from the stairs (the Director's walk): "ce n'etait pas un appel, c'etait du bruit"
    S->>G: walks in after him: "tu n'es jamais revenu pour moi" / "la force se prend"
    S->>P: "je ne peux pas te defier tant que ce dresseur est plus fort que moi"
    P->>S: fight 1: Crystal's RIVAL1_5 team, the starter that beats the player's
    S-->>G: beaten: "mon pere, c'est a toi, maintenant"
    P->>G: fight 2 at once, nothing heals: party 5 of GIOVANNI
    G-->>P: beaten: the Team Rocket is finished; "deux bons a rien vendent des QUEUES de RAMOLOSS en mon nom. Qu'ils essaient."
    S->>S: leaves ("je te retrouverai"), then Giovanni ("ne le laisse pas gagner trop facilement")
    Note over P: Crystal's ending: the Director, the Clear Bell
```

- **Why the player fights Silver, then Giovanni**: Silver cannot challenge his father while the person who beat the father is stronger, so the
  player's fight is the price of Silver's own duel; Giovanni then answers the champion who beat his son. No healing: nothing in the script heals (the test
  hurts the lead before the first fight and finds it as hurt before the second).
- **Silver's team** is Crystal's `RIVAL1_5` (Sneasel 34, Golbat 36, Magneton 35, Haunter 35, Kadabra 35 and the evolved starter 38), the starter that
  beats the player's as in Crystal's other rival scripts; `r1_story.story_trainer_pairs` makes the converter write the three parties the patch names
  (335 Johto parties, three more than before).
- **Giovanni's team** (party 5 of his class, debug ROM only): his Viridian Gym team at the level of the place: Persian 46, Dugtrio 47, Kangaskhan 48,
  Nidoqueen 48, Nidoking 49, Rhydon 51, an item and a nature each. His rematch team (78-84) is for the post-League player, not for a Johto
  mid-game. If the plan's Johto level raise lands, these literals move with the executives'.
- **A defeat** is the ordinary blackout to the last heal point. The scene state stays `ROCKET_BOSS` and `EVENT_RADIO_TOWER_ARCHER_BEATEN`
  (set after the executive's fight) makes the replay skip him: the player meets Giovanni's arrival again, and **both fights are fought again** (a win
  against Silver does not stand: they are one scene).
- **Giovanni and Silver exist only during the scene**: their objects are hidden by a `NEWMAP` callback (it runs on every entry, not after a battle and not
  on CONTINUE), so the chained battles keep them on screen and a blackout in the middle never leaves them at the stairs. A new map object of the
  converter needs no initial event this way.
- **The broadcast**: `GXStdRadioTowerRockets` shows it right after the 7th badge ("BOSS GIOVANNI, nous vous appelons! Revenez diriger la TEAM!"), in
  place of Crystal's phone call; the executive of the Tower says in his own French that the takeover is meant to bring the boss back.
- **Seed for later**: Giovanni's words about two incompetents and Slowpoke tails name the Well's pair, who in turn have said (twice) that they want
  his place. `EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE` records that the arc happened, for the "new bosses" lot.

## Ids

Everything is appended and save-stable. New events (names only a patch uses: **from the top of the free bits**, `data/johto/event_allocation.json`,
append only): `EVENT_LAKE_OF_RAGE_GOT_RED_SCALE`, `EVENT_GOT_BASEMENT_KEY_FROM_FAKE_DIRECTOR`, `EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES`,
`EVENT_RADIO_TOWER_5F_JESSIE_JAMES`, `EVENT_RADIO_TOWER_5F_GIOVANNI`, `EVENT_RADIO_TOWER_5F_SILVER`, `EVENT_RADIO_TOWER_ARCHER_BEATEN`,
`EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE`. Parallel lots that also allocate from the top need a merge of that file: two lots naming
different events would otherwise share a bit. New objects: B1F 8-10, Radio Tower 5F 6-10 (a Johto map holds 15 at most). New pictures:
`SPRITE_R1_GIOVANNI` (`r1_sprites.STORY_PICS`, GX's own sheet) and Silver's Crystal picture added to the Tower's list. Trainer parties: Silver's three
(generated), `JESSIE_JAMES` 6 and 7, `GIOVANNI` 5 (debug only). No new item, toggle, scene, class or WRAM.

## Decisions and deviations

1. **Where the pair stands**: B1F, not B3F's office: B2F and B3F have 14 objects and a Johto map holds 15; B1F had 7, so three objects fit and the
   floor is the natural "boss left, we run the shop" corridor. Cost: the pair's fight is the first of the HQ, at levels 22-23 (a weak fight for a
   champion; the party is one table away).
2. **Levels are Crystal's** (the plan's Johto raise is not applied anywhere yet): Silver 34-38, Giovanni 46-51, the pair 22-23 and 36-38.
3. **TMs of the gym leaders are still stand-ins** (`POTION`): Pryce's "reçoit POTION!" with the TM's description is the same cosmetic bug as every Johto
   gym since 14a; not fixed here (35 machine ids, the user's decision).
4. **Siphon and the Black Belt**: above.
5. **Mahogany's gym slide** (the Ice Path rule, trainers' sight lines on the ice): Pryce's fight is tested at his spot; the slide to him is
   [johto-field-moves.md](johto-field-moves.md)'s "Not done".
6. **Route 42 / Mt. Mortar** are tested as doors: the route is cut in three parts by the mountain, each of its three doors leads to Mortar's outside area
   at the cell Crystal gives. Walking the interior (Surf, Strength, Waterfall) is the field-move tests'.
7. **The Silver of the HQ (B3F)** is Crystal's scene (he does not fight there); his Radio Tower fight is the one added.

## Tests (`tools/gx/tests/johto/`, debug ROM, `GX_WORKDIR=/var/tmp/gx/15c`)

| Test | Checks |
|---|---|
| `b15c_lake` | Route 42's three Mortar doors and the Mahogany road, the town's houses; the Red Gyarados (level 30), the Red Scale as an event with nothing in the bag, Peter's new intro and his help (the radio signal, the HQ scene armed), Wesley's real Focus Band once |
| `b15c_hq` | the Mart scene, B1F (objects, ambush, class, party, levels, lines, blast-off, no re-trigger), B2F (Peter's healing, Ariana, the three Electrodes, Siphon as an event, the clear events), B3F (Silver, passwords, the office door, the executive), the gym open |
| `b15c_hq_lost` | a lost fight against the pair: the blackout to Mahogany (region 1), the party healed, the scene replays and can be won, CONTINUE |
| `b15c_pryce` | the fisher before the gym and after, Pryce (class, badge bit 6, Kanto byte untouched, TM once), the 7th badge's Tower takeover and the broadcast, the 6th badge's Goldenrod takeover |
| `b15c_tower` | the takeover from the badge, Rockets on 1F-4F, the fake Director and the Basement Key event (bag untouched), the Underground door locked then open, the Warehouse Director and the Card Key event with a Silph card in the bag, the 3F slot, the pair on 5F (class, party 7, six species, levels) |
| `b15c_giovanni` | the whole arc (texts, positions, classes, parties, HP carried, events, the Clear Bell, CONTINUE), the three starters' Silver parties, a defeat by Silver, a defeat by Giovanni after Silver (blackout, replay, win, CONTINUE after the blackout) |

Also run for this lot: `b124_converter`, `b14b_converter`, `b14a_overlay`, `b14t_classes` (now 335 parties), `b14t_parity` (the Kanto parties byte for byte, the two
debug-only additions discounted), `b14i_data` (12 placeholders, 34 machines), `b14s_*`, every `b14*` / `b123*` / `b124*` / `b125*` test, the
`jessie-james`, `post-game-battles/b104` and `b512`, `natures/b85`, `held-items/b95`, `trainers/b112`, `trainer-ai/g3`, `mon-colors/b114d` tests. The
release ROM is **not** byte-identical to the base: the Johto trainer data and sheets are in its floating banks (150 B of them: Silver's three
parties and Giovanni's picture); no Kanto byte moves (`b14t_parity`), ROM0 and WRAM are unchanged. Contact sheet:
`~/Images/pokemon-gx-tests/johto-story-c/giovanni_scene_sheet.png`.

## Room

ROM0 unchanged (548 B free in the release, 284 B in the debug ROM); release floating ROMX 34,525 -> 34,375 B free; WRAM none; the debug ROM's "Johto Std Scripts"
section grew by two short scripts and the broadcast text.
