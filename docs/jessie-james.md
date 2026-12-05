# Jessie, James and Meowth (Lot 10.3)

Team Rocket's comic duo meets the player at the four places where Pokémon Yellow puts them: Mt. Moon B2F, Rocket Hideout B4F,
Pokémon Tower 7F and Silph Co. 11F. Scenes, trigger cells, movements and music cue follow
[pret/pokeyellow](https://github.com/pret/pokeyellow); the lines are the official French ones of
[Narishma-gb/pokeyellow-fr](https://github.com/Narishma-gb/pokeyellow-fr). Test: `tools/gx/tests/jessie-james/b103_jessie_james.py`.

## What happens

Every scene is a small state machine in the map's script table (the same six states on the four maps):

```mermaid
stateDiagram-v2
    [*] --> Default
    Default --> Halt: player steps on a trigger cell, event not set
    Halt --> MoveA: music, J and J shown, "!" bubble
    MoveA --> MoveB: first one walks (MoveSprite)
    MoveB --> Challenge: second one walks
    Challenge --> AfterBattle: Meowth shown + cry, challenge text, fight starts
    AfterBattle --> BlastOff: won: blast-off line and music
    AfterBattle --> Default: lost: all three hidden, nothing set
    BlastOff --> End: fade out, hide the three
    End --> Default: event set, default music
```

The macros of `macros/scripts/jessie_james.asm` (`jj_show`, `jj_hide`, `jj_move`, `jj_face`, `jj_music`, `jj_start_battle`...)
hold the steps the four maps share (pokeyellow writes each scene out in about 300 lines per map). Each map script keeps
only what is specific to it: where they stand, how they walk, which texts they say.

| Place | Trigger cell | They come from | Final cells (player on the cell) | Meowth | Party |
|-------|--------------|----------------|----------------------------------|--------|-------|
| Mt. Moon B2F | (3, 5), the player then walks 1 step up | east, (9, 3) and (9, 4) | Jessie (3, 3), James (4, 4) | (4, 3) | Lv 16 Ekans, Meowth, Koffing |
| Rocket Hideout B4F | (24 or 25, 12-14) | behind the door, (24, 10) and (25, 10) | in front of and beside the player | (26, 12) | Lv 25 Koffing, Meowth, Ekans |
| Pokémon Tower 7F | (10 or 11, 12) | north, (10, 8) and (11, 8) | in front of and beside the player | (9, 12) | Lv 27 Meowth, Arbok, Weezing |
| Silph Co. 11F | (1-3, 3) west hall, below the 7F stairs | south, (2, 8) and (3, 8) | in front of and beside the player | (2, 4), or (3, 4) from column 2 | Lv 33 Weezing, Arbok, Meowth |

The player is never moved except at Mt. Moon (as in Yellow). The follower is drawn by the engine ([follower.md](follower.md)): it
stands on the cell the player left, which can be the cell "in front of" the player that the pair walk to (Silph's west hall
entered from the south, the Hideout door entered from the north, the Tower entered from row 11 or from (9, 12)). So every scene
starts with `jj_snap_follower` (`FollowerSnapToPlayer`, now global): the follower goes onto the player's cell, where the player is
drawn over it, and no actor ever shares a cell with it. The test plays every approach cell of each place (the cells the BFS of the
review found reachable before the scene, from the north, the south and the sides) and checks that.

## Choices

**A new trainer class, `JESSIE_JAMES`, not `ROCKET`.** The pair needs a trainer picture (Yellow's, `gfx/trainers/jessiejames.png`)
and their own name in the fight ("JESSIE JAMES fait appel à ..."). With `ROCKET` the picture would be chosen by a test in the
pinned ROM0 hook (302 bytes free; the brief keeps 300). A class costs about nine table rows (name, pointer, AI, move choices,
picture and prize money, party), no ROM0, and `FindBossNature` / `FindBossItem` already work per class. It reuses `PAL_ROCKET`
(the palette table is full). Trainer class `$30`; the parties are trainer numbers 1-4 of `JessieJamesData`.

**Natures and held items** follow the boss rules (B8.5, B9.5), by hand: since Lot 11.2 they are fields of the 4 party records in
`data/trainers/parties.asm` ([trainers.md](trainers.md); before, `boss_natures.asm` and `boss_items.asm`), Adamant / Jolly / Bold
mixes. Meowth always holds PIECE RUNE (Amulet Coin: flavour only, since the
prize bonus is set from the player's side, `HeldLoadPlayer_`, and not from the foe's);
the others Berry, Bright Powder, Quick Claw, Scope Lens, Leftovers or Expert Belt (see the table). The whole team holds one, as for
Giovanni and the League.

**Levels** are Yellow's (14, 25, 27, 31) raised to just above the strongest grunt of each place in GX (16, 25, 27, 33: the
strongest grunt of Silph 11F is Lv 32), so that the pair is the hardest fight of the place and not a trap for a player who fought
every grunt. Mt. Moon's three Lv 16 Pokémon (Berry, Bright Powder, GenericAI) make the hardest fight before Misty: a design call
to check in play.

**Per map, who they replace** (Red's story keeps its grunts wherever the pair does not stand in the way):

- Mt. Moon B2F, Pokémon Tower 7F, Silph Co. 11F: the grunts stay (Yellow removes them); nothing overlaps, and Mr. Fuji, the
  fossils and Giovanni are untouched. Silph's scene is gated off once Giovanni is beaten (`EVENT_BEAT_SILPH_CO_GIOVANNI`):
  Team Rocket has left the building. The Tower's is gated off once Mr. Fuji is rescued (`EVENT_RESCUED_MR_FUJI`): in Yellow the
  pair shut the player in on the way up, before the rescue, and a player who is past it would hear "Le vieux s'est plaint alors
  on l'a enfermé" for nothing.
- Rocket Hideout B4F: the two grunts in front of Giovanni's door are replaced, as in Yellow: Jessie and James are objects 2 and 3,
  the slots the door grunts had, so the third grunt (who drops the LIFT KEY) stays object 4 with his own flag
  `EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2` and a 9.0 save keeps his beaten or unbeaten state (Meowth is the last object). In Red
  the door opens when both door grunts are beaten; now it also opens when the pair walks out of it, at the start of the scene
  (`EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED` is set then). The door is reached only from (24, 12) and (25, 12), so the scene
  starts on any cell x = 24-25, y = 12-14 (Yellow's trigger is y = 14 only), and the walks are computed from the player's row:
  nobody can reach the door without meeting them. The line "nous humilier au MONT SELENITE" also plays for a player who never
  met the pair there (an older save, or one who skipped (3, 5)): accepted.

**Meowth** is a map object (a third sprite), as in the other scenes of the game, not the follower. It stands on two legs, like
the Meowth of the anime that walks beside Jessie and James: its sheet is drawn by hand in `tools/gx/gen_meowth_npc.py` (6 cells
in the NPC layout: down, up, left standing, then walking; right is the mirror), the head (pointed ears, coin, cream face) after
the follower art (`gfx/follower_views/meowth.png`), whose side views are a quadruped. No upright Meowth exists in the sprites of
pokeyellow, pokecrystal, pokered-template or polishedcrystal (battle pics, party icons, follower art only), so nothing is
borrowed. It cries (`PlayCry`) when it appears and stays still. Notes:

- The walking frames swap the legs and the swing of the arms; the side view has the torso upright, two legs and the tail curled
  up behind. Checked at x6 and in the four places (`~/Images/pokemon-gx-tests/jessie-james/sheet_meowth_upright_x6.png`).
- The overworld has no free object palette (5 is the emotion bubble, 6 the follower, 7 rocks and fossils), so Meowth uses
  PAL_OW_BROWN: a peach body and brown ears, paws and tail, where the follower's own palette is cream.
- At Silph Co. the object stands at (3, 5), under the text box, where the game draws no sprite while a box is open: the scene moves it to
  (2, 4) (column 2: (3, 4)) before showing it, beside Jessie and James (`SilphCo11FJessieJamesPlaceMeowth`).

Jessie and James come from pokeyellow's sheets with an orange and a blue overworld palette. The only change is the chin of
the down view (and its walking frame): Yellow's black row right under the mouth read as a beard in colour, so those 6 pixels are
skin and the black row below stays as the collar.

**Music**: `Music_MeetJessieJames` was in the ROM with no id. It is `MUSIC_MEET_JESSIE_JAMES`, the last id, with a pointer in both
branches of `crysaudio/music_pointers_red.asm`. It plays at the start, and again for the blast-off line, then the map music
comes back. At the Hideout the door sound plays to its end first (`WaitForSoundToFinish`): `jj_music` starts with
`SFX_STOP_ALL_MUSIC`, which silences every channel, the sound effect included, and a sound effect played after the music would
take `wMusicID`.

**Lost fight.** `OverworldLoop` runs the map script once with `wIsInBattle = LOST_BATTLE` before the blackout: the script hides
the three and goes back to the default state, with the event unset, so the scene plays again next time.

## Ids

A save stores toggles, event flags, trainer flags, item, move and species ids, the picture ids of the map objects and the map and
music ids BY INDEX, so none of them is ever inserted in the middle of its list: a new id is appended after the last 9.0 one and a
new meaning never reuses an old flag (the 10.3 review found 12 toggles inserted mid-table, which flipped 160 toggles of a 9.0 save).
`tests/save-compat/b103b_stable_ids.py` compares every id of 9.0 with the tag `gx-9.0`.

| What | Where | Count |
|------|-------|-------|
| Toggles | appended after `TOGGLE_ARTICUNO` (`$E4-$EF`, `FIRST_APPENDED_TOGGLE`): Jessie, James, Meowth of Mt. Moon, the Hideout, the Tower, Silph, all OFF. Their entries are the last of `ToggleableObjectStates`, in `ToggleableObjectAppendedStates`, and name their map one by one | 12 (the plan said 8: Meowth is an object too); 16 of 256 left |
| Event flags | `constants/event_constants.asm`, in free bits: `EVENT_BEAT_<MAP>_JESSIE_JAMES` x4; `EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT`, `EVENT_ROCKET_HIDEOUT_4_JESSIE_JAMES_ON_LEFT`, `EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE` / `_ON_LEFT` (which side the player stands on, for the walks); `EVENT_APPENDED_TOGGLES_INIT` (below) | 9 |
| Sprites | `SPRITE_JESSIE` `$4f`, `SPRITE_JAMES` `$50`, `SPRITE_MEOWTH` `$51`, after the last 9.0 sprite (`constants/sprite_constants.asm`; the hex comments of the still sprites were recomputed: they were off by one). They walk, so `map_sprites.asm` no longer says "a sprite from `FIRST_STILL_SPRITE` on has 4 tiles" but "one of the `NUM_STILL_SPRITES` from there" (`sub` instead of `cp`: 2 bytes of that bank). Their rows are the last of `SpriteSheetPointerTable` and `SpritePaletteAssignments` | 3 |
| Trainer class | `JESSIE_JAMES` `$30`, the last class; picture `JessieJamesPic` ("Trainer Pics", bank `$13`) | 1 |
| Objects | appended to the objects of each map (Mt. Moon, the Tower, Silph), or, at the Hideout, Jessie and James in the slots of the two door grunts (objects 2 and 3) and Meowth last | 12 |

## Old saves

The review ran 9.0 saves through this build; what makes them safe:

- **Toggle bits.** The `$E4-$EF` bits of a 9.0 save are 0, which reads "shown". The first map load of a save without
  `EVENT_APPENDED_TOGGLES_INIT` (`InitAppendedToggleableObjects`, called by `MarkTownVisitedAndLoadToggleableObjects`) sets the bit of
  every appended toggle whose default is OFF and sets the event: what `InitializeToggleableObjectsFlags` did for a new game. A Lot
  that appends more toggles with a default OFF adds one such event for its batch.
- **The per-map list.** A map's toggles after the 9.0 list are not next to its own run, so the loader also scans
  `ToggleableObjectAppendedStates` (12 entries) for the current map, with the index of each entry (not a running count).
- **Objects.** The first objects of every map keep their sprite at their index (the test checks it for all maps), so the 10.2
  CONTINUE, which compares picture ids, no longer puts the NPCs of a map with a ball, a boulder or a fossil back on their ROM cells.
- **The CONTINUE fix** (10.2 lane, `engine/overworld/saved_map.asm`): CONTINUE refreshes the ROM-derived map fields (header, script and text
  pointers, sprite table), so a 9.0 save standing **inside a trigger area** plays the scene at the first frame. The tests load their saves
  as they are (the old test-only patch of the saved map header is gone).

`tests/jessie-james/b103c_old_saves.py` writes saves with the real 9.0 release ROM (the 8.0 fixture that 9.0 upgrades, three item
balls picked up, the player in each of the four maps before and after the original fights of the map, the Lift Key grunt beaten or
not, and one in Pallet Town) and loads them here: all 228 toggle bits and every event flag of 9.0 are the save's, the 12 new toggles are
hidden, Zapdos, Moltres, Articuno, Bill, the boulder and the fossils read what the save said, and the scene plays.

## Johto: the Rocket HQ and the Radio Tower (Lot 15c)

Two more Johto scenes, parties 6 and 7 of the same class (debug ROM only): B1F of the Mahogany HQ (Meowth 22, Wobbuffet 22, Arbok 23, Weezing 23) and the
corridor of the Goldenrod Radio Tower's 5F (Meowth 36, Lickitung 37, Victreebel 37, Wobbuffet 37, Arbok 38, Weezing 38), with the teams of the Johto saga
sourced from Pokepedia. They want the Team Rocket's seat, and do not want Giovanni back. Scenes, lines, the reasoning of the places and the tests:
[johto-story-c.md](johto-story-c.md).

## Johto: the League, the Viridian gym and the Mahogany HQ (Lot 16a)

Three more parties of the class (debug ROM): **8** at the Johto League (the surprise after Peter, Meowth 52 ... Lickitung 57, a defeat does not cost the title), **9** in
the Viridian gym they take over (Meowth 76 ... Lickitung 82, four moves each) and **10** in the Mahogany HQ (Wobbuffet 72 ... the Gyarados of James's Magikarp 78),
the two lairs once per League won. Scenes, lines, the objects and the tests: [johto-league.md](johto-league.md).

## Limits

- No in-progress event: the scene only sets its event at the very end, so a power cut mid-scene replays it from the trigger cell.
- Yellow's fast walk (`NPC_MOVEMENT_*_FAST`) does not exist in GX: the pair walks at normal speed.
- Mt. Moon B2F also opens on (12-13, 5) into the same room: only (3, 5) triggers, as in Yellow.
- `b103_jessie_james.py` patches the map header of the save it reloads: CONTINUE keeps the saved map header (script, text and block pointers), and the test's save is made by the debug ROM, whose addresses differ from the release ROM's. That is a general CONTINUE issue (it also hits a save from an older build), being fixed in the 10.2 lane; the patch stays until then (see "Old saves").
- Meowth's palette is the overworld brown, not its follower cream (no free object palette).

## Johto: the Slowpoke Well (Lot 14a)

They reappear in Johto at the Slowpoke Well, in the place of the four grunts, after Giovanni has left and the Team Rocket is theirs (the
scene, the objects and the lines are in [johto-story-a.md](johto-story-a.md)). A fifth party of the class, **debug ROM only** (`IF DEF(_DEBUG)`
in `data/trainers/parties.asm`: the release keeps its four, byte for byte): Meowth 14 (Amulet Coin, Jolly), Koffing 15 (Bright Powder, Bold),
Wobbuffet 15 (Leftovers, Calm), Arbok 17 (Expert Belt, Adamant): their Kanto team of the anime with Wobbuffet of the Johto saga, at the
levels of the grunts and the leaders of the first chapters. Their scene is a VM script (`MUSIC_MEET_JESSIE_JAMES`, `loadtrainer JESSIE_JAMES, 5`),
not the `jj_*` asm macros of the Kanto scenes.
