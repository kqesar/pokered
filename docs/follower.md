# Follower Pokémon

The lead party Pokémon walks one cell behind the player, like Pikachu in Yellow or
every Pokémon in HeartGold / SoulSilver. **Options → page 4 → FOLLOWER POKéMON:
ON / OFF** (`wOptions3` bit 1, ON by default: the bit means OFF).

## Behaviour

| Situation | Follower |
|-----------|----------|
| Walking (30 or 60 fps, running with B) | one cell behind, on the cell the player just left, moving with the player's step |
| Facing | the direction of its last horizontal step (its icon mirrored to the right) |
| Animation | the icon's second frame (its bounce) in the second half of each step; once a second while standing |
| A in front of it (turn with a short tap, as in Gen 1) | its cry, then a remark by its happiness (six tiers, "MEWTWO est / ravi de marcher / avec toi!" at 200-249; [happiness.md](happiness.md#tiers)) |
| Tall grass | its bottom half behind the grass, like the map sprites |
| Boot, door, warp, fly, teleport in the same map | on the player's cell (hidden), behind the player after the first step |
| Walking into a connected map | behind the player right away |
| Ledge jump | hidden during the jump, behind after the next step |
| Bike, Surf, fishing | hidden (still tracked: it is behind when the player gets off) |
| Text box or START menu over it | hidden, as the map sprites |
| Lead fainted, empty party, option OFF | hidden |
| New lead (party reordered, a mon received) | its icon and colors at the next overworld iteration |
| Shiny lead | its shiny colors |
| Battles, menus | back at its cell afterwards |

## Why not Yellow's engine

Pokémon Yellow's Pikachu is map sprite 15. Its engine (pret/pokeyellow
`engine/pikachu/`, about 4 200 lines) touches around 100 places: spawn state per
warp type, collisions with the player, scripted scenes that hide or move it,
Pokémon Centers, the surfing Pikachu. Yellow's maps were also edited so that slot 15
is always free. Porting it to the Red base would mean auditing every map's sprite
count and every cutscene.

GX draws the follower itself instead. It is not a map object, so:

- no sprite slot, no VRAM sprite-set slot, no map edit;
- no collision code: it stands on the cell the player just left, which is walkable
  by definition (the player can walk back through it: they swap places);
- scripts never see it: cutscenes that move the player keep working, the follower
  just keeps following.

The price: it cannot block or push anything, and it does not use NPC-style
4-direction sprites (see Limits).

## Mechanism

```mermaid
flowchart TD
    subgraph Main["OverworldLoop iteration (main context, wram bank 1)"]
        T[FollowerOverworldTick] --> I{lead species<br>!= wFollowerTilesSpecies?}
        I -->|yes| L["GetMonIconPointer → FarCopyToVRAMBank1<br>(ROM0, 128 bytes, HBlank / VBlank)"]
        L --> P["StoreFollowerPaletteID, shiny flag<br>set PALETTE_DIRTY"]
        I -->|no| D
        P --> D{PALETTE_DIRTY?}
        D -->|yes, GBC colors| C["LoadFollowerPalette (bank 2C)<br>+ ApplyFollowerShinyColors"]
    end
    subgraph Frame["Every DelayFrame (PrepareOAMData, after the map sprites)"]
        O[FollowerOAM] --> TR["FollowerTrack<br>(walk counter 0 → n: a step starts;<br>n → 0: it arrives)"]
        TR --> H{FollowerHidden?<br>option, HP, bike/surf, jump,<br>on the player, palette dirty}
        H -->|drawn| S["FollowerScreenPosition<br>player + offset·16 + (its step − player step)·pixels walked"]
        S --> X{FollowerUnderTextBox?<br>tile ≥ MAP_TILESET_SIZE}
        X -->|no| W["FollowerWriteOAM: 4 entries<br>VRAM bank 1, palette 6, mirror, grass priority"]
    end
    LO["LoadOverworldSpritePalettes<br>(map load, menus)"] -->|writes palette 6 again| C2[LoadFollowerPalette]
```

### Tracking

The player's map coordinates change at the end of each step, when `wWalkCounter`
reaches 0. `FollowerTrack` runs every frame and compares the walk counter with the
value it saw last frame:

- **0 → n**: the player starts a step from (`wYCoord`, `wXCoord`). The follower's step
  is the vector from its cell to that cell (zero if it is on the player). The
  player's step vector is stored too (high nibble of `wFollowerSteps`).
- **n → 0**: the step is over; the follower's cell += its step.
- More than one cell away (a teleport in the same map): back on the player.
- Map changed (`wFollowerMap`): if the player stands on the edge it walked through
  (a step up ends on the bottom row of the map above, etc.), the follower is placed
  one cell behind, against the player's last step, which is still the previous map's
  side (Y = -1 when walking down into a map); otherwise (door, warp, fly) it goes on
  the player.

The screen position needs no state of its own: the player's sprite is fixed at
($3C, $40), so the follower is at the player's position + (its cell − the player's
cell) × 16 + (its step − the player's step) × pixels walked. Pixels walked come from
the walk counter (2 px per count at 30 fps, 1 at 60), so the follower follows the
camera at both rates, on the bike and with B.

### Graphics

- **Tiles**: the lead's GX party icon (16×16, two frames, 8 tiles) is copied to tiles
  0-7 of **VRAM bank 1**, which the game never uses for tile data (pokered-gbc only
  uses bank 1 for background attributes). OAM attribute bit 3 selects that bank, so
  the follower never competes with the map sprites' tiles. The copy runs with
  interrupts off, one byte per HBlank / VBlank check, because the interrupt wrapper
  does not save `rVBK` (a VBlank handler running with bank 1 mapped would write the
  background map into the attribute map). It is a ROM0 routine: the icon's bank must
  be mapped while copying.
- **Colors**: object palette 6, the overworld "tree" palette, which no map sprite uses
  (`SpritePaletteAssignments` never names `SPR_PAL_TREE`). It holds the species'
  palette (`DeterminePaletteID`, the same as the battle and party menu colors).
  `LoadOverworldSpritePalettes`, which reloads all 8 object palettes after a map load
  or a menu, writes palette 6 again right away (no frame with wrong colors). The
  shiny colors need wram bank 1 and a predef, which that routine (bank 2 mapped)
  cannot use: for a shiny lead it marks the palette dirty, the follower stays hidden,
  and the next overworld iteration applies the shiny colors. With the RED / YELLOW
  color styles, every sprite uses the classic palette and so does the follower.
  At morning and night the palette is tinted like every object palette, when the palette
  buffers are built: the follower's data is never rewritten (see Colors in
  [day-night.md](day-night.md)).
- **OAM**: 4 entries after the map sprites, in `PrepareOAMData`'s order, so the map
  sprites and the player are drawn in front of it when they overlap. Only when at
  least 4 entries are free, and never in the last 4 (the ledge shadow and the fishing
  rod use them).

### State

| Bytes | Where | Content |
|-------|-------|---------|
| `wFollowerY`, `wFollowerX`, `wFollowerSteps`, `wFollowerLastWalkCounter`, `wFollowerFlags`, `wFollowerTilesSpecies`, `wFollowerPalette` | section "Follower State", the 7 free bytes before `$c100` (wram0) | tracking, flags (`BIT_FOLLOWER_RIGHT`, `_SHINY`, `_PALETTE_DIRTY`), loaded icon, PAL_*. In wram0 so that the palette code can read them with wram bank 2 mapped. |
| `wFollowerMap` | section "Follower Map", free bytes under the stack | the map the coordinates refer to |
| `wOptions3` bit 1 | saved | `BIT_FOLLOWER_OFF` |

None of it is saved except the option: after loading a game the follower starts on
the player.

## Limits

- **Icons, not overworld sprites.** The follower is the party menu icon: the same
  picture in every direction (mirrored for right), 2 frames. Real 4-direction walking
  sprites for 193 species would be 193 sprite sheets to draw (HGSS-style) and a VRAM
  slot each.
- No jump animation over ledges: it reappears behind after the next step.
- During a scripted scene it keeps following the player; an NPC walking to the player
  may cross it.
- It flashes with the other palettes 4-7 sprites during the Cut animation (OBP1).
- Turning towards it needs the Gen 1 short tap (holding the direction walks into it
  and swaps places).

## Tests

`tools/gx/tests/follower/b45_follower.py` (video): hidden on the player at boot,
icon and species colors loaded; one cell behind along a path (4 OAM entries, VRAM
bank 1, palette 6); facing and mirroring after walking right / left; its relative
position frame by frame during a perpendicular step (2 px every other frame at 30 fps,
1 px every frame at 60); turning with a short tap, A: cry and text; hidden under the
START menu, on the bike (still tracked), when the lead faints, with the option OFF;
options page 4 rows and cursor; a new lead (Pikachu: icon and colors), a shiny lead
(shiny colors); after a door (on the player, then behind); into a connected map
(behind right away); tall grass (bottom entries behind it); a ledge jump (hidden,
then behind); after a battle (same cell, colors back).
