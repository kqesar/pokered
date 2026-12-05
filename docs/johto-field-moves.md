# Johto field effects of the collision classes (Lot 12.2b)

12.2 renumbered Crystal's tilesets so that a probe tile's number says its collision class (`JohtoT1TileClass`, [t1-renderer.md](t1-renderer.md))
but wired only ledges. 12.2b wires the rest of what Crystal does with a class beyond "walk or not": ice, pits, the waterfall and the
whirlpool, with the two field moves that go with them. Everything is gated on region 1 (until Lot 16 it was in the debug ROM only and the release ROM was byte-identical: [johto-release.md](johto-release.md)). Code: `engine/overworld/johto_field.asm`; texts: `data/text/johto_field_moves.asm`.

```mermaid
flowchart TB
    LOOP["OverworldLoop: JoypadOverworld"] -->|"HOOK_J_FIELD_TICK ($f4)"| TICK["JohtoFieldTick:<br>ice: keep the last direction on the pad<br>climb: keep UP on the pad"]
    COLL["CollisionCheckOnWater"] -->|"HOOK_J_SURF_COLL ($f5)"| SURF["JohtoSurfCollision:<br>water / waterfall while climbing / land / blocked"]
    WARP["WarpFound2 (any warp)"] -->|"RegionGatewayHook"| PIT["JohtoPitFall: momentum off;<br>a pit sets BIT_DUNGEON_WARP"]
    A["A press: FieldMoveOnA"] -->|"callfar"| ONA["JohtoFieldMoveOnA:<br>waterfall / whirlpool prompt"]
    MENU["party menu: GetMonFieldMoves"] -->|"JohtoFieldMoveData"| ENTRIES["CASCADE / SIPHON entries"]
    ONA --> USE["JohtoUsedWaterfall / JohtoUsedWhirlpool"]
    ENTRIES --> USE
    USE --> GATE["JohtoFieldMoveGate (GetFieldBadges, 12.5)"]
```

| Class | What it does | How |
|---|---|---|
| `COLL_ICE`, `COLL_ICE_2B` | the player slides in the direction of his last step until the next cell is blocked (wall, object) or the cell he stands on is not ice | Crystal's `CheckStandingOnIce` forces the input; here the tick hook ORs the direction into `hJoyHeld` when the player has been moving (`wPlayerMovingDirection != 0`), stands on ice and the cell ahead is walkable and free. Only the two tilesets with ice (Ice Path, the Mahogany gym's) pay for the class lookup: the 60 fps walk has no frame to spare (a first version looked the class up on every Johto step and lagged Route 32 and Goldenrod) |
| `COLL_PIT`, `COLL_PIT_68` | a fall to the warp's destination | pits were already warp tiles (12.4). The fall is pokered's "dungeon warp" arrival (`EnterMapAnim`: the player drops in spinning): `JohtoPitFall` sets `BIT_DUNGEON_WARP` at the top of `WarpFound2`. Crystal's skyfall + earthquake is approximated by it |
| `COLL_WATERFALL`, `COLL_CURRENT_DOWN` | blocks a surfer; CASCADE climbs it | `Script_UsedWaterfall`: step up until the player's own tile is not a waterfall. Here a flag in the spare byte of the player's sprite state (`wSpritePlayerStateData2 + $f`, bit 0 climbing, bit 1 "has entered the fall") makes the tick hook press UP; the surf collision hook lets the surfer enter waterfall cells while it is set. The flag ends at the top, on a sprite, or when the cell above is neither water nor fall |
| `COLL_WHIRLPOOL`, `_2C` (and the buoys, class `$27`) | block a surfer; SIPHON removes a whirlpool | Crystal's `WhirlpoolBlockPointers`: on the Johto tileset the block `$07` becomes `$36`, the way the cut tree swaps a block (`JohtoFindWhirlpoolBlock` is `ReplaceTreeTileBlock`'s address rule); the swap is in the map's RAM copy only, so a new visit of the map has the whirlpool back, as in Crystal |
| any warp | ends the player's momentum | `wPlayerMovingDirection` is zeroed in `JohtoPitFall`, so a player who arrives on ice (a pit onto Ice Path B2F) stands there |

**Surf collision.** `CollisionCheckOnWater` compared the tile ahead with pokered's water id `$14`, which means nothing on a T1 map.
`HOOK_J_SURF_COLL` answers from the class instead (0 = Kanto's rules, 1 keep surfing, 2 collision, 3 stop surfing: land ahead is
walkable). Starting to surf (the SURF prompt, `IsNextTileShoreOrWater`) and fishing are **not** touched: they are shared with the
wild-encounter work and Lot 15; the tests start the surf state directly (`wWalkBikeSurfState = 2`).

**The party menu.** `FieldMoveNames` gets CASCADE (index 10) and SIPHON (11), and `.outOfBattleMovePointers` two entries. They are
found through `JohtoFieldMoveData` (`data/moves/field_moves.asm`: low byte, ninth bit, name index, column), looked up only in region
1, because WATERFALL is a plain attack in Kanto: a Kanto Pokémon that knows it has no entry (tested). WHIRLPOOL is a 9-bit move, so
`GetMonFieldMoves` no longer skips a move with a high bit when it is a Johto row; that is the only change to its flow. **Adding
Headbutt or Rock Smash is one row in `JohtoFieldMoveData`, one name, one pointer and one `JFM_*` id** (`JFM_HEADBUTT`,
`JFM_ROCK_SMASH` are reserved in `constants/johto_field_constants.asm`).

**HM gating hook.** (Lot 16: the HM is required as well as the badge, Crystal's rule; `e` = 1 the badge is missing, 2 the machine, HM07 Waterfall / HM06 Whirlpool, is not in the TM case; the party menu prints the matching refusal.) `JohtoFieldMoveGate` (farcall, `e` = a `JFM_*` id, returns `e` = 0 when allowed) is called by the A-press scripts and by the
menu entries. It reads 12.5's `GetFieldBadges` (Crystal's badge per move: Rising Badge for CASCADE, Glacier Badge for
SIPHON; Headbutt and Rock Smash need none); a refusal in the menu prints the usual "new BADGE required" text. No HM item gives the move yet (the Lot 14 items are
placeholders), so a Pokémon must know it.

**Text in region 1.** A text script shown with `DisplayTextID` in region 1 is taken for an object's unless its pointer table is in
ROM0 (`GXTalkRegion1`); the two prompts have their table in a 4-byte ROM0 section and ids 16 and 17 (a smaller id is read as a
sprite number).

## As built

- Hooks `$f4` and `$f5` (debug only), no new ROM0 code besides 2 B per site and the 4-byte table. ROM0 free: 388 B (debug), unchanged
  (release byte-identical). WRAM: none (one spare sprite-state byte).
- Files outside this lane: `home/overworld.asm` (the two hook sites), `engine/overworld/region.asm` (one call), `engine/menus/text_box.asm`
  and `start_sub_menus.asm`, `data/moves/field_*.asm`, `engine/overworld/field_move_prompt.asm` (one call),
  `engine/overworld/johto_t1.asm` (the farcall wrapper `JohtoT1ClassOfE`: Bankswitch clobbers `a`, `b`, `c`).
- Deviations from Crystal: the ice step is not faster than a walking step; the fall is pokered's spin, not a skyfall; a ledge at the
  end of an ice slide stops the slide instead of being hopped; a boulder that falls into a pit is Lot 15d's (stone table, [johto-story-d.md](johto-story-d.md)).
- Not done: the Mahogany gym slide with its trainers (their sight lines start battles; the Ice Path floors cover the rule).

## Tests (`tools/gx/tests/johto/`)

`b122b_ice` (32 slides on the four Ice Path floors against Crystal's rule on Crystal's own classes, a held other direction, an
object in the way, normal ground), `b122b_pit` (Ice Path B1F's four pits, Burned Tower 1F's, a stairway as the control), `b122b_waterfall`
(Tohjo Falls: blocked, the prompt, the climb cell by cell, the menu, Kanto), `b122b_whirlpool` (Route 41: blocked, the prompt, removal,
return on a new visit, the menu, buoys), `b122b_kanto_parity` (release ROM SHA-1 and the 12.2 Kanto session against the base build).

**Lot 16, ledges.** Crystal's hop cells are LAND and the jump starts from the cell the player stands on, so a ledge row can be walked along and the Ice Path slide goes on onto one: `HOOK_J_HOP` (`$ff`, `CollisionCheckOnLand`) lets the walk enter a hop cell, `JohtoT1LedgeInput` reads the cell under the player, `JohtoFieldTick` does not stop a slide at one. Tests: `b122_collision`, `b15d_ice`, `b16_route44`.
