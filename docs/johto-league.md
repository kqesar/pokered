# The Johto League and what follows it (Lot 16a)

A Kanto champion who has the eight badges of Johto walks to the Indigo Plateau and challenges the Johto Elite Four and Peter (Lance, the Champion); the
surprise fight against Jessie, James and Meowth follows, then the Hall of Fame, and **Kanto changes**: the pair hold the empty Viridian gym (and the Mahogany
HQ), the other seven Kanto leaders fight their rematch, and three people say where Yellow went. Decisions are the user's, in
`~/Pokemon-GX/batch8-roadmap-fr.md` ("Enchaînement validé (2026-12-03)", "Jessie/James : baroud d'honneur", "Revanches", "Yellow"). **Debug ROM only**
until Lot 16 (the release has no Johto map): every addition is under `IF DEF(_DEBUG)` except data that the release carries anyway (the five parties of
the Johto Council). Tests: `tools/gx/tests/johto/b16a_*`, helper `tools/gx/b16a_session.py`.

```mermaid
flowchart TD
    L["Indigo lobby (Kanto)<br/>League door, warp 3 at (8, 0)"] -->|"Kanto badges only, or the Johto League not asked for"| K["Lorelei's room: the Kanto League<br/>(rematch teams as before)"]
    L -->|"8 Johto badges + Kanto League won:<br/>the first time imposed, then the hostess' choice"| W["gateway GATEWAY_TO_WILLS_ROOM<br/>Will's room (region 1)"]
    W --> E4["Will, Koga, Bruno, Karen (Crystal's rooms and scripts)"] --> P["Peter's room"]
    P -->|"Peter beaten"| H["Peter heals the team"] --> S["Jessie, James, Meowth burst in<br/>party 8, can be LOST: no blackout"]
    S -->|"they settle in the Viridian gym<br/>EVENT_L16A_PAIR_SETTLED"| G["Crystal's ending: Lula, Oak, the way out"]
    G -->|"gateway GATEWAY_TO_HALL_OF_FAME"| HOF["Kanto's Hall of Fame script"]
    HOF --> W2["EVENT_JOHTO_BEAT_ELITE_FOUR, lairs open again,<br/>the Kanto leaders' rematch opens, the rumours"]
```

## The door: the Kanto lobby keeps its League maps

The Johto Elite Four rooms are Crystal's own maps (region 1, converted since 12.4); they are not the Kanto League's rooms with other teams. The
lobby's door leads to Lorelei's room as ever; with the eight badges of Johto **and** the Kanto League it leads to Will's room through the existing
gateway (`GATEWAY_TO_WILLS_ROOM`). The **Kanto Elite Four stays as it was**, rematch teams included: a player may still choose it, and a Kanto-only
player sees no change (`b16a_kanto_parity`). Why not the other design ("the Kanto rooms host the Johto teams"): it would rewrite five asm scripts of
Kanto and its trainer tables to say again what Crystal's scripts, already converted and tested, say; the gateways were built in 12.x exactly for this.

- **How the door switches.** `IndigoPlateauLobbyLeagueDoor` (`engine/events/johto_league.asm`, debug ROM) runs every frame from the lobby's map script
  and writes the destination of warp 3 in the copy of the warp table the map keeps in WRAM (`wWarpEntries`): `(LORELEIS_ROOM, warp 1)` or
  `(GATEWAY, GATEWAY_TO_WILLS_ROOM)`. The ROM's own entry is untouched; no warp was added, nothing moves in a save.
- **Which League.** `JohtoLeagueDoorIsJohto`: Kanto League beaten (`EVENT_BEAT_ELITE_FOUR`) and `wJohtoBadges == $FF`; then Johto while the Johto League is
  not won (`EVENT_JOHTO_BEAT_ELITE_FOUR`: the first visit imposes it, the roadmap's "précision du 2026-12-03"), afterwards the last answer of the hostess
  (`EVENT_L16A_LEAGUE_CHOICE_JOHTO`). A player without the Kanto League (a debug save) gets Kanto's.
- **The hostess** is the Cooltrainer F of the lobby (object 3, no new object, no toggle): her old line for everyone else; for a qualified player the
  announcement of the Johto League the first time, then "OUI: JOHTO / NON: KANTO", the flag follows the answer and the door with it.
- **Coming back.** The gateway `GATEWAY_TO_INDIGO_LOBBY` now lands on the lobby's warp 3 (the door), as Lorelei's room does. A blackout wakes the player at
  the last heal point (the lobby's nurse if he healed there).

## The reset: one mark, set by the first room

Crystal resets its League in the callback of the Plateau's Pokemon Center (the five rooms' doors, the beaten flags, the five scenes). Kanto's lobby is
an asm map, so the reset is done by Will's room, in its TILES callback (it runs before the map is set up, so the scenes written there are the ones
the map then reads): `EVENT_L16A_JOHTO_LEAGUE_ENTERED` clear means "a new run": clear the doors and the beaten flags, put the five scenes back at "lock the
door", set the mark. The lobby clears the mark at every load (a blackout, the Hall of Fame, a new try); a battle or a CONTINUE inside the League keeps its state
(`b16a_league`: a save in Koga's room). The Hall of Fame script reads the same mark to know the League just won is Johto's.

## The Hall of Fame

Crystal's `warp HALL_OF_FAME` became `warp GATEWAY, -1, GATEWAY_TO_HALL_OF_FAME`: Kanto's own Hall of Fame map (`HALL_OF_FAME`, region 0) and its script
run as for the Kanto League (Oak, the induction, the League PC, the save, the reset of the heal point to Pallet Town). The record is the 11.4 f format: a Johto
species keeps its high byte at offset 13 (`b16a_league` inducts a TYPHLOSION and reads it back from SRAM after a power cycle). `HallOfFameLeagueDone`, called once
from that script (`scripts/HallOfFame.asm`), clears the two lair flags (a League won reopens both lairs) and, when the mark is set, sets
`EVENT_JOHTO_BEAT_ELITE_FOUR` (the name Crystal's scripts use for "the League is beaten": its post-League branches in Johto read it).

## The second run: stronger teams, no surprise

"Ensuite, l'hôtesse laisse choisir entre les deux Ligues, chacune dans sa version revanche." A Johto League won once is fought again with **a second party of
six** for Will, Koga, Bruno, Karen and Peter (`tools/gx/crystal_import/r1_extra_parties.py`; levels 61-72 against Crystal's 40-50 of the first run, an item and
a nature each, the theme of each: psychic, poison, fighting, dark, dragon; between the first run and the 78-82 of Kanto's rematch). They are hand-written
parties appended after Crystal's of their class: the numbers of Crystal's never move, the story patches choose by `EVENT_JOHTO_BEAT_ELITE_FOUR`.

## The surprise (the roadmap's "baroud d'honneur")

Right after Peter is beaten and before the Hall of Fame:

1. **Peter heals the team** (fade to white, `SPECIAL_HEAL_PARTY`): the roadmap's "équipe soignée avant", so that the hardest fight of the League is not one
   against a team that has just fought a Dragonite.
2. **Jessie, James and Meowth burst in** (three objects added to Peter's room, hidden by a NEWMAP callback at every entry, shown by the scene; the earthquake,
   `MUSIC_MEET_JESSIE_JAMES`, the Meowth cry). Their lines, French, in the tone of their scenes; the Johto saga's trio (Pokepedia's pages of Jessie and James:
   Arbok, Wobbuffet and Lickitung for her, Weezing, Victreebel and, for the lairs, the Gyarados of his Magikarp for him; Meowth always).
3. **The fight: party 8** of the class `JESSIE_JAMES` (debug ROM, `data/trainers/parties.asm`): Meowth 52 (Amulet Coin), Wobbuffet 55, Arbok 56, Weezing 56,
   Victreebel 57, Lickitung 57, an item and a nature each: above Peter's Dragonite 50, below the lairs. **It can be lost**: `BATTLETYPE_CANLOSE` (below), so the
   title stays (no blackout, the roadmap's "une défaite ne coûte pas le titre"); a different text says so.
4. **They leave** by the blast-off and say they settle in the Viridian gym, empty since Giovanni went west (`EVENT_L16A_PAIR_SETTLED`), then Peter's line and
   Crystal's ending (Lula, Oak, the way to the Hall of Fame).

The surprise happens **once**: when `EVENT_L16A_PAIR_SETTLED` is set, the next Johto Leagues go straight from Peter's fight to Crystal's ending (the pair is in
its lair by then).

### Crystal's BATTLETYPE_CANLOSE, made real

The VM set a flag for `loadvar VAR_BATTLETYPE, BATTLETYPE_CANLOSE` since 12.3 but nothing read it: a script's battle that may be lost always blacked out
(Cherrygrove's rival fight of 14a included, never lost in a test). `HOOK_GX_CANLOSE` (`$ef`) stands in `OverworldLoop` for `callfar AnyPartyAlive` after a
battle (6 bytes **fewer** in ROM0, debug ROM only) and answers "alive" for a can-lose battle; the flag is spent by the battle, won or lost. The script then reads
the result in its var: `0` won, `1` lost (Crystal's `iftrue` after `startbattle` is "the rival won"). `b16a_surprise` loses the fight for real (a Pokemon with 1 HP).

## The lairs, once per League won

| Lair | Where | Party | Who is there |
|---|---|---|---|
| Viridian gym | Giovanni's corner of the spinner maze: Jessie (2, 1), James (3, 1), Meowth (4, 2) | **9**: Meowth 76 ... Lickitung 82, four moves each | from the surprise on, once Giovanni has left; the gym leader's rematch of Giovanni is the only fight there before |
| Mahogany HQ, B1F | the west room off the way to the stairs (objects 10-12): Jessie (4, 7), James (4, 8), Meowth (3, 8) | **10**: Wobbuffet 72 first, Gyarados 78 (James's Magikarp) for the Lickitung | from the surprise on, once the HQ is cleared (`EVENT_CLEARED_ROCKET_HIDEOUT`) |

- **Once per League won.** Winning a lair sets `EVENT_L16A_VIRIDIAN_LAIR_BEATEN` / `EVENT_L16A_MAHOGANY_LAIR_BEATEN`; the Hall of Fame script clears both, for
  either League (Kanto's too): "revanche une fois par Ligue gagnée (le générique remet à zéro)". Beaten, they only talk.
- **Viridian is a Kanto map**: three appended toggles (`TOGGLE_VIRIDIAN_GYM_JESSIE/JAMES/MEOWTH`, `$F5-$F7`), three objects after the 11 of the gym (debug
  ROM: `IF DEF(_DEBUG)` in the objects file), three text pointers and one new script step (`SCRIPT_VIRIDIANGYM_PAIR_LAIR_END`). The toggles are **shown by
  default** (a save made before needs no init event: bank 3 had no room for one) and the gym's map script hides them every frame they should not be there
  (`ViridianGymPairSync`, through Yellow's `YellowSyncObject`). The fight is a *generated* battle like Yellow's (the class and a party number, no trainer
  header, which would be one-shot); a defeat is the ordinary blackout.
- **Mahogany is a Johto map**: objects 10-12 with `EVENT_L16A_MAHOGANY_TRIO` as their visibility flag, set by an OBJECTS callback at every load.

## The other seven Kanto leaders

The leaders' rematch (B5.12) was after the Kanto League. The roadmap: after the **second** League, so that the player goes to Johto first (and "les revanches
déjà débloquées se reverrouillent": said in the release notes of 12.0). `CheckKantoRematch` (`macros/scripts/events.asm`) replaces the League test in the seven
gym scripts: **`EVENT_JOHTO_BEAT_ELITE_FOUR`, in the debug ROM and in the release since 12.0** (an earlier draft kept the release on the Kanto League, which had no Johto to go to). Giovanni's rematch is
unchanged (after the Kanto League: it starts his departure and Johto's opening). `b16a_lairs` checks that the seven are locked after the Kanto League alone;
`post-game-battles/b512_gym_rematch` (unlocked, all seven) sets the Johto event.

## Rumours and the invitation to see Yellow

Same places as 11.0's invitation after the Kanto League ([yellow.md](yellow.md)): the mother (after her healing), the girl of Viridian City, the girl of the
forest's south gate. After the Johto League and until Yellow's last fight (`EVENT_L16A_YELLOW_FINAL_DONE`, **set by Lot 16b** ([johto-postgame.md](johto-postgame.md))), they say she left the Viridian
Forest for Mahogany, near the old FREDO (Pryce): "ACAJOU, à JOHTO". No name and no gender (the player may never have met her: the lines of yellow.md are a boy's
before the secret); the mother and the city girl also say what Kanto says (the leaders want a rematch; "un chat qui parle" in the Viridian gym).
Her fight itself is 16b's (Mahogany's gym). **Left out on purpose**: an NPC in Johto itself (Lot 16b owns the Mahogany scenes) and the lobby's hostess (she talks about the League).

## Ids (all appended, save-stable)

| What | Value |
|---|---|
| Events | from the top of the free bits (`data/johto/event_allocation.json`, append only; the names are listed in `data/johto/story/WillsRoom.asm` so that the converter allocates them): `EVENT_L16A_JOHTO_LEAGUE_ENTERED`, `_LEAGUE_CHOICE_JOHTO`, `_LANCES_ROOM_TRIO`, `_PAIR_SETTLED`, `_VIRIDIAN_LAIR_BEATEN`, `_MAHOGANY_LAIR_BEATEN`, `_MAHOGANY_TRIO`, `_YELLOW_FINAL_DONE`. Two parallel lots that allocate from the top need a merge of the JSON (the converter re-run) |
| Toggles | `$F5-$F7` (debug ROM), after `TOGGLE_ROUTE_22_GATE_GUARD_EAST` |
| Objects | Viridian gym 12-14 (debug), Peter's room 4-6, Mahogany HQ B1F 10-12 |
| Parties | `JESSIE_JAMES` 8, 9, 10 (debug ROM); `R1PARTY_<WILL, KOGA, BRUNO, KAREN, CHAMPION>_REMATCH` (every ROM, floating banks) |
| Hook | `HOOK_GX_CANLOSE` `$ef` (debug ROM) |
| Gateways | `GATEWAY_TO_INDIGO_LOBBY` now (lobby, warp 3); `GATEWAY_TO_WILLS_ROOM` and `GATEWAY_TO_HALL_OF_FAME` are used |
| Texts | French, 18 columns (`make check`: 0 too wide) |

## Room, saves, old saves

ROM0: **-6 bytes used** in the debug ROM (the hook site is smaller than the `callfar` it replaces), release unchanged. Bank 3 was full: `push_boulder.asm` (only
reached by `farcall`) moved to its own floating section to make room for the three toggle entries (a layout change of the release; its behaviour is
the same). WRAM 0. Saves: the events and toggles are appended; an old save has them all clear, which reads "no Johto League won, the pair not settled, the lair
objects hidden by the first frame of the gym". CONTINUE is tested inside the League and in both lairs.

## Deviations and notes

1. **The Kanto and Johto Councils do not share rooms** (above): the roadmap allowed it only "SAUF si les salles de Cristal sont trop différentes".
2. **The leaders' rematch lock is in the release too** (12.0): `CheckKantoRematch` tests `EVENT_JOHTO_BEAT_ELITE_FOUR` there as well, and the release notes say that the rematches lock again.
3. **The pair's teams are Johto-saga teams at Johto-saga levels** (the plan's Johto level raise is not applied anywhere yet): the first Johto League is the
   weakest the player has met since the Kanto one, by Crystal's design; the second run and the lairs are where the difficulty is.
4. **No Johto NPC for the Yellow invitation** (above), and no new object in the lobby.
5. **Risky for the review**: `HOOK_GX_CANLOSE` runs after every battle of the debug ROM (a hook that replaces `AnyPartyAlive` at that one site); the toggle default
   ON with a per-frame hide (a one-frame flash was not seen in the contact sheets, but the sprites are drawn after the map script); the TILES callback of Will's
   room writes event and scene bytes before the map is set up (tested, but it is the one place where the order matters).

## Tests (`GX_WORKDIR=/var/tmp/gx/16a GX_VIDEO=0`)

| Test | Checks |
|---|---|
| `b16a_league` | the door in every state (no badge, seven, no Kanto League, eight and the League, won, the hostess' choice both ways), the hostess' lines, the real run (door, the four, Peter, the stale-state reset, the mark), the surprise (heal, positions, party 8, lines, event), Crystal's ending and the gateway, the Hall of Fame (events, lairs, record with a Johto species, save), CONTINUE after it, the second run (reset, stronger teams, a save in Koga's room, no surprise) |
| `b16a_road` | Route 26's door to the hub (region 0), the Plateau and Route 23 connected on foot, the Plateau's door, the lobby's League door for the eight badges, Will's room (Victory Road's own floors are Kanto's tests) |
| `b16a_surprise` | the fight lost for real: no blackout, the lost branch, the event, the Hall of Fame |
| `b16a_lairs` | Viridian (hidden, settled, Giovanni, positions, the fight, the record, a second talk, CONTINUE, a defeat, the reset), Mahogany (hidden, the HQ, the fight, record, CONTINUE), the seven leaders locked after the Kanto League alone |
| `b16a_rumours` | the three people in five states each (Kanto League alone, none, Johto League, revealed, Yellow's last fight done) |
| `b16a_kanto_parity` | a player without Johto progress: the door, Lorelei's party 1, the rematch party 2, the Hall of Fame hook, the hostess' old line, the release has none of the routines |

Also run: the `b14a`, `b14t`, `b15c` tests, `post-game-battles/`, `jessie-james/b103`, `trainers/b112`, `yellow/` (invitation, forest, plateau), `save-compat/` and
`tooling/` folders, `b124_converter`, `b91_hook_dispatch`. `b14t_classes` counts 341 Johto parties (Lot 16b: Gold's), `b14t_parity` discounts the three debug parties of the pair,
`b104_giovanni_leaves` counts the gym's objects in the release and in the debug ROM.
