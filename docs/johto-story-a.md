# Johto story, part A: from Kanto into Johto, New Bark to Azalea (Lot 14a)

A champion of Kanto walks into Johto through the Route 22 hub and plays Crystal's first chapters on the converted maps: New Bark Town,
Elm's lab, Cherrygrove, Violet, the Sprout Tower, Azalea and the Slowpoke Well, with the first two Johto badges. Debug ROM only, like
every Johto map until Lot 16: the release ROM is byte-identical (a test pins its SHA-1). The story is the user's: Johto opens after the
Kanto League and the rematch in which Giovanni leaves his gym; Silver is Giovanni's son; Jessie, James and Meowth replace the grunts of
the Slowpoke Well ([batch8-roadmap](../../Pokemon-GX/batch8-roadmap-fr.md) "Enchainement valide"). Part B (Yellow's Johto scenes, the rest
of Johto) is not here.

```mermaid
flowchart LR
    HUB["Route 22 hub<br/>east guard hides when<br/>EVENT_GIOVANNI_LEFT_GYM"] -->|"mat: GATEWAY_TO_ROUTE_26"| R26["Route 26 / 27<br/>(Surf from Route 27)"]
    R26 -->|"east shore (17, 6-9)"| NB["New Bark Town<br/>the teacher greets the champion"]
    NB --> LAB["Elm's lab<br/>starter, aide's Potion"]
    LAB --> MP["Mr. Pokemon<br/>the egg (a story event), Chen"]
    MP --> CG["Cherrygrove<br/>Silver's first fight"]
    CG --> VIO["Violet: Sprout Tower<br/>(Silver's scene), Falkner<br/>Zephyr badge = bit 0"]
    VIO --> AZ["Azalea: Slowpoke Well<br/>Jessie, James, Meowth, Kurt"]
    AZ --> BUG["Silver again, Bugsy<br/>Hive badge = bit 1"]
```

## What changes, and how Crystal stays regenerable

Crystal's scripts are converted by `tools/gx/crystal_import/r1.py` and must stay regenerable (Crystal's maps are the source of truth, the
output is committed). GX's story edits are therefore **patch files** in `data/johto/story/<Map>.asm` (one mechanism for stories A and B, see
[johto-story.md](johto-story.md) "Unified story patches"), applied by `r1_story.py` to each converted map after the line rules and before the
events are collected. Story A uses these directives of it:

| Directive | Effect |
|---|---|
| `;! replace-block <Label>` / `;! append` | replace the block of that label (script, text, movement) / add new blocks before `<Map>_Blocks` |
| `;! sub <regex> ==> <replacement>` | `re.sub` on the map text; a pattern that matches nothing stops the run (a changed Crystal cannot silently lose an edit) |
| `;! drop <Label> ...` | removes blocks the patch makes useless |
| `;! coord-events` | appended to the map's coord events (`SCENE_ALWAYS` = -1 for a trigger that does not depend on a scene) |

The one event name a patch of A introduces, `EVENT_NEW_BARK_ARRIVAL_GREETED` (bit `$46a`), was allocated before the merge and keeps its bit
(`data/johto/event_allocation.json` is append only; later story names take bits from the top). `r1_story.STORY_INITIAL_EVENTS` are events that start set on top of Crystal's `InitializeEventsScript` (the three
that hide the player's mother and the neighbour). One converter rule is not an overlay: `<RIVAL>` becomes the fixed name `SILVER` in every
text (`NameRival` stays parked, a user question is pending; nothing is stored). `tools/gx/tests/johto/b14a_overlay.py` tests A's directives and files,
`b124_converter` still proves that the committed files are what the converter writes.

## The pieces

**Entry.** The east guard of the hub (object 2, `ROUTE22GATE_GUARD_EAST`) gets an appended toggle, `TOGGLE_ROUTE_22_GATE_GUARD_EAST` (`$F4`,
shown by default, so a save of before needs no init). `Route22Gate_Script` hides it when `EVENT_GIOVANNI_LEFT_GYM` is set, with the
`YellowSyncObject` pattern (a bit test every frame, `HideObject` once). The door was already a gateway in the debug ROM. The toggle, its
table row and the script hook are `IF DEF(_DEBUG)`: the release ROM does not change. When Lot 16 turns Johto on in the release, these three
lose their conditional. The west door (Route 28) stays closed. The Chen letter and the mother's rumour of the roadmap are not built here.

**New Bark Town.** Crystal's New Bark is open to the sea on the east: a champion arrives by Surf from Route 27 and lands on the shore at
x = 17. Four coord events (17, 6-9) play a greeting once: the teacher (an existing object) runs to him, says who he is and that Chen warned
Elm, and goes back; the event is the guard against a replay. The same scene sets the house's scene to its no-op value. There is no mother:
the player's house is an empty house ("MAISON A LOUER"; its two mother objects and the neighbour start hidden). The teacher at the west edge
keeps Crystal's coord event (it ends with the starter) but sends the champion to the lab instead of warning him about wild Pokemon, and
her two "mom" lines are neutral.

**Elm's lab** keeps Crystal's script: the greeting names the Kanto champion, the three balls (Chikorita, Cyndaquil, Totodile: level 5, the rest
of the party untouched; a full party sends the gift to the PC), the directions without the phone number, the aide's Potion at the door.
After Mr. Pokemon, the officer (who learns Silver's name), Elm's thanks, the "go for the gyms of Johto" lines, the aide's Poke Balls.
Dropped: the Route 29 catching tutorial scene (a champion does not need it), the mobile flag.

**Mr. Pokemon.** The Mystery Egg is **an event** (`EVENT_GOT_MYSTERY_EGG_FROM_MR_POKEMON`), not an item: the Johto item list is Lot 14's and
until then every item is a `POTION`. The jingle and the text are Crystal's, `giveitem` / `takeitem` / `checkitem` are replaced by the event.
Chen's visit stays without the Pokedex gift (the player has one); the Red Scale branch goes with its item (the Lake of Rage is part B).

**Silver.** At the window of the lab (his lines already speak of his father), at Cherrygrove (he knows the champion, his father lost to
him, his name stays "???" until the officer), on the third floor of the Sprout Tower (his father "thought like me"), in Azalea (the
Rockets are what his father left to two idiots). The Cherrygrove texts keep Crystal's labels: `_YouLost` is what Silver says when the *player* won.

**Slowpoke Well.** Jessie, James and Meowth wait in the north-west room, in the cells of four of Crystal's objects (the grunts' trainer headers
and texts are dropped): Jessie (5, 2), James (7, 3), Meowth (6, 4) and a third tailless Slowpoke (10, 4). Stepping on row 5 (cells 4-7) plays
the ambush; talking to one of them plays it too. One battle against the class `JESSIE_JAMES` (party 5 of `JessieJamesData`: Meowth 14, Koffing
15, Wobbuffet 15, Arbok 17, with the boss-style items and natures of 10.3), then the blast-off, then Crystal's own ending (Kurt, the
events, the warp to his house). The music, the class, the pictures and the sprites are 10.3's. The lines are written in the tone of
the Yellow scenes (the French of the game, the motto "tu vas avoir des ennuis / ça va barder"); the Slowpoke tails are their fund-raising
after the BOSS left.

**Badges.** Crystal's gym scripts set `ENGINE_ZEPHYRBADGE` and `ENGINE_HIVEBADGE`: bits 0 and 1 of `wJohtoBadges` (12.5 owns the display).
`VAR_BADGES` now counts the **Johto** badges only: the gym scripts act on the 6th and the 7th (`ifequal 6` / `ifequal 7`: the Rockets of
Goldenrod and of the Radio Tower), and a champion of Kanto brings eight more.

**Respawn.** A Johto nurse used to leave the Kanto heal point (`GXSpecialSetBlackoutPoint` returned in region 1, a leftover of the
spike); it now calls `SetLastBlackoutMap`, which stores the point with its region (12.1). The Kanto point therefore stays until the
champion is healed by a Johto nurse, and `Region1FlyWarpDataPtr` got the heal points of this lot's towns (Cherrygrove, Violet, Route 32,
Azalea: Crystal's spawn points); 12.5 adds the rest. Elm's machine and Mr. Pokemon's rest do not move the point.

## Deviations and findings

1. The plan's Route 22 east door opens with the existing `EVENT_GIOVANNI_LEFT_GYM`, no new event, one toggle.
2. `VAR_BADGES` is the Johto count (a measured fact: with the Kanto byte the 6th/7th-badge scenes would never fire for a champion).
   `b123_data` changed.
3. The base did not link: `std_scripts.asm` defined `MartSignText`, which `home/overworld_text.asm` also exports (`-E` exports every
   label). The Johto text is `R1MartSignText` now.
4. The Johto items are placeholders (`POTION`): the TM of Falkner (Mud-Slap) and of Bugsy (Fury Cutter) are given as a Potion until Lot 14's
   items; `HM_FLASH` of the Sprout Tower is real. Not touched here.
5. The harness cannot win a second battle in one session: each fight of the tests is its own boot.

## Tests (`tools/gx/tests/johto/`)

| Test | Checks |
|---|---|
| `b14a_overlay` | A's directives, the committed patch files, the allocation append-only, no `<RIVAL>` left |
| `b14a_entry` | the hub: the guard blocks and talks before, goes when Giovanni has left, survives START > SAVE and CONTINUE, the mat leads to Route 26 |
| `b14a_newbark` | the hub door, the shore greeting once, the empty house, the west teacher, Elm's lab (Cyndaquil, level 5, no phone), the aide, CONTINUE |
| `b14a_violet` | Silver in the Sprout Tower, Falkner and the Zephyr badge (bit 0, Kanto byte untouched), CONTINUE |
| `b14a_azalea` | the well (objects, ambush, the French lines, the fight, the blast-off, Kurt, the scene of Azalea), Silver in Azalea, Bugsy and the Hive badge, CONTINUE |
| `b14a_respawn` | the heal point: Kanto until a Johto nurse, then Cherrygrove; a blackout lands there, healed |

Contact sheets: `~/Images/pokemon-gx-tests/johto-story-a/`.
