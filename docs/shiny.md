# Shiny Pokémon

Roadmap step 1. Shiny Pokémon use the Gen 2 rule, so a Pokémon is shiny or not for
its whole life (the DVs are part of the party / box data, nothing new is saved).

## Rule

A mon is shiny when its **Defense, Speed and Special DVs are 10** and its **Attack DV
is 2, 3, 6, 7, 10, 11, 14 or 15** (bit 1 set): 8 Attack values out of 16, 1/16 for
each other DV, so **1 in 8192** (`IsShinyDVs`, engine/gfx/shiny.asm). Trainers' Pokémon
have fixed DVs (Attack 9, others 8): never shiny. The nature ([natures.md](natures.md)) is a separate byte
drawn after the DVs: it neither depends on nor changes shininess, and a Shiny Charm re-roll draws the nature once, not per roll. Eggs from the Day Care (batch 6) pass on a shiny parent's Defense and Special: a shiny pair gives a shiny egg 1 time in 64 ([breeding.md](breeding.md#the-egg-createegg)).

## What changes

| Where | How |
|-------|-----|
| Battle, both sides | the two middle colors of the mon's palette become its shiny colors, after the normal palette is loaded (`ApplyBattleMonColors` at the end of `SetPal_Battle_Common`); skipped while the mon is transformed |
| Send-out (wild intro, trainer send-out, player send-out) | Crystal's shiny animation after the cry (`ShinySparkle`, see below). The cry itself is the species' own, bit for bit (checked on the emulated audio: identical until the cry ends); a 20-frame pause separates it from the sparkles' `SFX_SHINE`, which players heard as part of the cry when it followed at once. |
| Status screen | shiny colors on the picture (`ApplyStatusScreenColors` at the end of `SetPal_StatusScreen`) and a ★ in the top-right corner |

The Pokédex keeps the normal colors (it shows species). Since batch 3 the status
screen also shows a **★** in its top-right corner, where Crystal puts it
(`StatusScreenMarks`, engine/gfx/shiny.asm).

The glyph lives in the font, in tile `$df` (`charmap "★"`): codes `$c0-$df` had no
glyph in the English font (`gfx/gs/font.png`, the font used with `GEN_2_GRAPHICS`;
`gfx/font/font.png` is not built). The status screen reuses tiles `$c0-$c8` for its
own graphics (EXP bar...), so the star takes the last one. Since the French font
(batch 5, B5.1) `$c9-$dc` hold accents and elisions: `$dd-$df` (◆ α ★) are the last
blank tiles, and a future mark needs a free tile: `$be`, `$bf`, `$e4` and `$e5`, freed when the English
contractions left the charmap in B5.2 (see [french.md](french.md#charmap-and-font-b51)).

## Colors

Since 11.3 the shiny pair is the second half of the 8-byte entry of the species in `data/pokemon/mon_colors.asm`, by internal
species id, next to the normal pair ([mon-colors.md](mon-colors.md)). Sources, unchanged: Gen 1 and 2 pret/pokecrystal
`gfx/pokemon/<name>/shiny.pal`; Aron and Bagon lines pret/pokeemerald (the shiny color at the index of the normal color
`convert_sprites.py` picked); Gen 4+ Rangi42/polishedcrystal `shiny.pal`. `gen_shiny.py` and `shiny_palettes.asm` are gone.

## Engine notes

- The palettes are buffered in WRAM bank 2 (`W2_BgPaletteData`, 8 bytes per palette);
  the battle mon's DVs are in WRAM bank 1. `LoadShinyColors` is a wrapper of `LoadMonColors` (bank `$2C`), which switches to
  bank 2 only to copy the 4 bytes and set the force-update flags, without pushing anything: the stack lives in switchable WRAM
  (see the pitfall in [options.md](options.md)).
- Colors apply with every PALETTE COULEURS / SPRITES POKéMON setting (they replace colors
  1-2 of whatever palette the species uses).

## Test

`tools/gx/tests/shiny/s1_shiny.py` (video `s1_shiny.mp4`): the DV rule on six values, a wild
Pikachu forced shiny (sparkle, orange colors), a shiny Mewtwo on the player's side and
its status screen. The harness `call_async` now also starts routines from the entry
of `Joypad`: the battle menu polls the pad in ROMX code and never reaches
`DelayFrame`.

## Shiny Charm (batch 3)

Key item `SHINY_CHARM` ($60, the ID the removed BOX LINK used; CHARME CHROMA in the game), given **once** by the
Game Designer (the DESIGNER, Celadon Mansion 3F) together with the Diploma, when the Pokédex is
complete (`EVENT_GOT_SHINY_CHARM`, an unused Celadon flag). With a full bag he asks
to come back and still shows the Diploma.

Effect: `RollWildMonDVs` (engine/battle/wild_dvs.asm, called by `LoadEnemyMonData`
for every wild mon that is not transformed) rolls the DVs up to **3 times** while
they are not shiny, so the odds go from 1 / 8192 to about 3 / 8192, the same ×3 as
the modern charm (1 / 4096 → 3 / 4096). It covers all wild Pokémon, static ones and
fishing included; alphas keep their DVs (never shiny), trainers keep fixed DVs.

```mermaid
flowchart LR
    S[LoadEnemyMonData, wild] --> A{alpha?}
    A -->|yes| K[alpha DVs kept]
    A -->|no| C{CHARME CHROMA<br>in the bag?}
    C -->|no| R1[1 roll]
    C -->|yes| R3[up to 3 rolls,<br>stop on a shiny one]
```

Test: `tools/gx/tests/shiny/g17_shiny_charm.py` (video): the gift with the Diploma
(every text page checked against the ▼ column), only once; `IsShinyDVs` is reached
once per wild mon without the charm and three times with it, and a shiny roll is
kept at once.

Showcase: `tools/gx/tests/shiny/s2_shiny_showcase.py` records one battle where both
sides are shiny (a red Gyarados and the player's Mewtwo, each with its sparkle), a
turn, and the status screen with the ★ (`~/Images/pokemon-gx-tests/shiny/s2_shiny_showcase.mp4`).

## Send-out animation (batch 4, user request: same as Gen 2)

`ShinySparkleAnim` (engine/gfx/shiny.asm) replays pret/pokecrystal's `BattleAnim_Shiny`
frame by frame, outside the Gen 1 move animation engine (it has no circle motion nor
Crystal's objects):

| Crystal | GX |
|---------|----|
| 8 × `anim_obj BATTLE_ANIM_OBJ_SHINY, 48, 96, $00..$38`, `anim_wait 4` between | 8 sparkles, one every 4 frames, `anim_wait 32` at the end: 60 frames |
| `BattleAnimFunc_Shiny`: circle of radius $10 (`BattleAnim_Sine / Cosine`) | `ShinySparkleOffsets`: 16 px every 45° |
| enemy side: `FIX_COORDS` (x = 180 - x, y = $88 - y), x offsets mirrored | centers (48, 96) / (132, 40) in OAM coordinates, dx mirrored |
| frameset `SPARKLE`: OAMSET_74 (tile $06 mirrored 4×), 14, 15, 14, 15, 3 each | burst 16x16, big cross, small cross, big, small; 4 frames each |
| tiles of `gfx/battle_anims/speed.png` ($06, $00, $01) | `gfx/battle/shiny_sparkle.png` (the same 3 tiles) |
| `PAL_BATTLE_OB_YELLOW` | `ATK_PAL_YELLOW` through `W2_SpritePaletteMap` |
| `BATTLE_BG_EFFECT_FLASH_INVERTED $0, $4, $3` | BGP inverted from frame 5 to 9 |
| `BATTLE_BG_EFFECT_CYCLE_OBPALS_GRAY_AND_YELLOW $0, $2, $0` | OBP0 `%11100100` / `%10010000` every 3 frames |
| `anim_sound 0, 0, SFX_SHINE` for each sparkle | `SFX_SHINE`: crysaudio already had `Sfx_Shine`, it only needed an entry in the Gen 1 sound table |

`tools/gx/tests/shiny/s2_shiny_showcase.py` shows it on both sides.
