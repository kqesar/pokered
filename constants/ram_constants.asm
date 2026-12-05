; wSlotMachineFlags
	const_def 6
	const BIT_SLOTS_CAN_WIN               ; 6
	const BIT_SLOTS_CAN_WIN_WITH_7_OR_BAR ; 7

; wMiscFlags
	const_def
	const BIT_SEEN_BY_TRAINER      ; 0
	const BIT_BOULDER_DUST         ; 1
	const BIT_TURNING              ; 2
	const BIT_USING_GENERIC_PC     ; 3
	const BIT_NO_SPRITE_UPDATES    ; 4
	const BIT_NO_MENU_BUTTON_SOUND ; 5
	const BIT_TRIED_PUSH_BOULDER   ; 6
	const BIT_PUSHED_BOULDER       ; 7

; wAutoTextBoxDrawingControl
DEF BIT_NO_AUTO_TEXT_BOX EQU 0

; wTextPredefFlag
DEF BIT_TEXT_PREDEF EQU 0

; wFontLoaded
DEF BIT_FONT_LOADED EQU 0

; wCurrentMapScriptFlags
DEF BIT_CUR_MAP_FLASH_OFFERED EQU 0 ; GX: FLASH was offered since entering the map
	const_def 5
	const BIT_CUR_MAP_LOADED_1 ; 5
	const BIT_CUR_MAP_LOADED_2 ; 6
	const BIT_CUR_MAP_USED_ELEVATOR ; 7

; wOptions
DEF TEXT_DELAY_MASK EQU %111
	const_def 6
	const BIT_BATTLE_SHIFT     ; 6
	const BIT_BATTLE_ANIMATION ; 7

DEF TEXT_DELAY_FAST   EQU %000 ; 0
DEF TEXT_DELAY_MEDIUM EQU %001 ; 1
DEF TEXT_DELAY_SLOW   EQU %011 ; 3

; wOptions2 (options page 2, saved with the game)
DEF SPRITE_STYLE_MASK EQU %11
	const_def
	const SPRITE_STYLE_GBC    ; 0 (default: Gen 2 pics and palettes)
	const SPRITE_STYLE_RED    ; 1
	const SPRITE_STYLE_YELLOW ; 2
DEF PALETTE_STYLE_MASK EQU %1100
	const_def 0, 1 << 2
	const PALETTE_STYLE_GBC    ; %0000 (default: pokered-gbc colors)
	const PALETTE_STYLE_RED    ; %0100 (Red/Blue Super Game Boy colors)
	const PALETTE_STYLE_YELLOW ; %1000 (Yellow Game Boy Color colors)
	const_def 4
	const BIT_GEN1_BATTLE_RULES ; 4 (set = Gen 1 battle rules, see docs/battle-rules.md)
	const BIT_EXP_SHARE       ; 5 (set = the whole party gets experience, see docs/quality-of-life.md)
	const BIT_BIKE_MUSIC      ; 6 (set = play the bike music)
	const BIT_SURF_MUSIC      ; 7 (set = play the surf music)

; wOptions3 (options page 4, saved with the game; 0 in older saves)
	const_def
	const BIT_OVERWORLD_60FPS ; 0 (set = the map scrolls at 60 fps, see docs/overworld-60fps.md)
	const BIT_FOLLOWER_OFF    ; 1 (set = no follower Pokémon, see docs/follower.md)

; wFollowerFlags (follower Pokémon, see docs/follower.md)
	const_def
	const BIT_FOLLOWER_RIGHT      ; 0 (with _SIDE: it faces right, the side view is mirrored; else left)
	const BIT_FOLLOWER_SHINY      ; 1 (the lead is shiny)
	const BIT_FOLLOWER_PALETTE_DIRTY ; 2 (its colors must be loaded again by OverworldLoop)
	const BIT_FOLLOWER_UP         ; 3 (its last step was up: it shows its back view)
	const BIT_FOLLOWER_SIDE       ; 4 (its last step was left / right: its side view; neither _UP nor _SIDE: the front)
	const BIT_FOLLOWER_PAL7       ; 5 (debug ROM, Johto: the map has fruit trees, which need object palette 6: the follower takes palette 7)
DEF FOLLOWER_PALETTE EQU 6 ; its GBC object palette (the overworld's "tree" one, used by no map sprite)

; wOverworldFpsFlags (60 fps overworld, see docs/overworld-60fps.md)
	const_def
	const BIT_FPS_WALKED      ; 0 (the last overworld iteration was a walking one)
	const BIT_FPS_SPRITE_TICK ; 1 (toggled by each walking iteration: sprites every other one)

; wGXSaveVersion (see docs/happiness.md)
DEF GX_V6_VERSION EQU 6 ; the version UpgradeGXSave and MigrateToV6 build; MigrateToV7 raises it to GX_SAVE_VERSION
DEF GX_SAVE_VERSION EQU 7 ; 1: happiness byte in the mon structs (batch 5); 2: default English nicknames made French; 3: GX extension block in SRAM (batch 6); 4: EVs and natures (batch 7); 5: held item, ball and ability slot (batch 9, docs/save-v5.md); 6: the PC items in an SRAM block, the Johto badge byte (Lot 11.1, docs/save-v6-plan.md); 7: the machines are no item ids and the new items take their ids, the TM case grows (Lot 15d, the stamp rule of docs/save-v6-plan.md)
DEF GX_SAVE_VERSION_MASK EQU %01111111
; Version 4: the main checksum is stored XOR this (nonzero), so a build that does not know version 4
; reads a wrong checksum and refuses the file (docs/natures.md, "Checksum key and no way back"). A v4 build accepts both.
; Version 5 keeps the same key: 7.0 and 8.0 refuse a version above 4 by the byte itself (TryLoadSaveFile).
DEF GX_V4_CHECKSUM_KEY EQU $a5
; the last version sealed with the plain checksum: a plain file is of this version or older, whatever
; its version byte says (RepairPlainSaveVersion, docs/natures.md "Version byte of a plain file")
DEF GX_LAST_PLAIN_SAVE_VERSION EQU 3
; Version 6 (Lot 11.1): the 102 bytes of the PC item list that W1 freed in Main Data (WRAM $d546-$d5ab): the first 67 are
; transient scratch (cleared after a load and by a New Game), the other 35 persistent (saved, never cleared)
DEF GX_PC_TRANSIENT_SIZE EQU 67
DEF GX_PC_PERSISTENT_SIZE EQU 35
DEF BIT_HAPPINESS_STEP_PHASE EQU 7 ; flips every 256 steps, +1 happiness when it falls

; GX extension block of the save (ram/sram.asm sGXExtPlay, docs/breeding.md "Save v3"):
; GX_EXT_SIZE bytes, kept twice in SRAM bank 1 (play copy, saved copy + checksum)
DEF GX_EXT_SIZE EQU 128
; One Day Care slot: wDayCareInUse .. wDayCareMon (wram.asm) = sGXDayCare2InUse .. sGXDayCare2Mon
; (sram.asm); asserted in engine/overworld/daycare_exp.asm
DEF DAYCARE_SLOT_SIZE EQU 56
; sGXBreedFlags
	const_def
	const BIT_BREED_EGG_READY  ; 0 (the Day Care has an egg for the player)
	const BIT_BREED_COMPATIBLE ; 1 (the two Day Care mons can breed)
	const BIT_BREED_WOMAN_MET  ; 2 (the player has talked to the old woman)
; the PIERRE STASE (B7.7, docs/breeding.md "Everstone"): which Day Care slot holds it, whether the old man gave it
	const BIT_BREED_EVERSTONE_SLOT1 ; 3 (the gentleman's slot, wDayCareMon)
	const BIT_BREED_EVERSTONE_SLOT2 ; 4 (the old woman's slot, sGXDayCare2Mon)
; bits 3-4 are legacy from save v5 on (D16, docs/save-v5.md): MigrateToV5 turns them into a held EVERSTONE and does
; not clear them, so they stay set forever in a migrated file (the egg's nature reads them until B9.6). Any reuse
; must first clear them in every file, with a migration step.
	const BIT_BREED_EVERSTONE_GIVEN ; 5 (the old man of Route 5 has given the stone)

; wDailyFlags bits (B5.11): things the player can do once per in-game day
	const_def
	const BIT_DAILY_OLDER_CUT ; the older haircut brother has cut a mon today
	const BIT_DAILY_YOUNGER_CUT ; the younger one has
	const BIT_DAILY_GROOMING ; Daisy has groomed a mon today
	const BIT_DAILY_YELLOW ; the player has fought Yellow today (docs/yellow.md)

; wLetterPrintingDelayFlags
	const_def
	const BIT_FAST_TEXT_DELAY ; 0
	const BIT_TEXT_DELAY      ; 1

; wCurMapTileset
DEF BIT_NO_PREVIOUS_MAP EQU 7

; wCurrentBoxNum
DEF BIT_HAS_CHANGED_BOXES EQU 7
DEF BOX_NUM_MASK EQU %01111111

; wObtainedBadges, wJohtoBadges
	const_def
	const BIT_BOULDERBADGE ; 0
	const BIT_CASCADEBADGE ; 1
	const BIT_THUNDERBADGE ; 2
	const BIT_RAINBOWBADGE ; 3
	const BIT_SOULBADGE    ; 4
	const BIT_MARSHBADGE   ; 5
	const BIT_VOLCANOBADGE ; 6
	const BIT_EARTHBADGE   ; 7
DEF NUM_BADGES EQU const_value

; wJohtoBadges (Lot 12.5; Crystal's order, which ENGINE_ZEPHYRBADGE.. use through JohtoEngineFlags). The field moves of region 1 follow
; Crystal's badges: Flash Zephyr, Cut Hive, Strength Plain, Surf Fog, Fly Storm, Whirlpool Glacier, Waterfall Rising.
	const_def
	const BIT_ZEPHYRBADGE   ; 0
	const BIT_HIVEBADGE     ; 1
	const BIT_PLAINBADGE    ; 2
	const BIT_FOGBADGE      ; 3
	const BIT_MINERALBADGE  ; 4
	const BIT_STORMBADGE    ; 5
	const BIT_GLACIERBADGE  ; 6
	const BIT_RISINGBADGE   ; 7
DEF NUM_JOHTO_BADGES EQU const_value
; GetFieldBadges (debug ROM) answers in the bit positions the Kanto field-move checks already read (Flash BOULDER, Cut CASCADE, Fly THUNDER,
; Strength RAINBOW, Surf SOUL); Whirlpool and Waterfall, which Kanto has no use for, take the two positions left (a field move that
; Lot 15 adds checks these)
DEF BIT_FIELD_WHIRLPOOL EQU BIT_MARSHBADGE
DEF BIT_FIELD_WATERFALL EQU BIT_VOLCANOBADGE

; wStatusFlags1
	const_def
	const BIT_STRENGTH_ACTIVE           ; 0
	const BIT_SURF_ALLOWED              ; 1
	const_skip                          ; 2 ; unused
	const BIT_GOT_OLD_ROD               ; 3
	const BIT_GOT_GOOD_ROD              ; 4
	const BIT_GOT_SUPER_ROD             ; 5
	const BIT_GAVE_SAFFRON_GUARDS_DRINK ; 6
	const BIT_UNUSED_CARD_KEY           ; 7

; wStatusFlags2
	const_def
	const BIT_WILD_ENCOUNTER_COOLDOWN ; 0
	const BIT_NO_AUDIO_FADE_OUT       ; 1

; wStatusFlags3
	const_def
	const BIT_INIT_TRADE_CENTER_FACING ; 0
	const_skip 2                       ; 1-2 ; unused
	const BIT_WARP_FROM_CUR_SCRIPT     ; 3
	const BIT_ON_DUNGEON_WARP          ; 4
	const BIT_NO_NPC_FACE_PLAYER       ; 5
	const BIT_TALKED_TO_TRAINER        ; 6
	const BIT_PRINT_END_BATTLE_TEXT    ; 7

; wStatusFlags4
	const_def
	const BIT_GOT_LAPRAS              ; 0
	const BIT_UNKNOWN_4_1             ; 1
	const BIT_USED_POKECENTER         ; 2
	const BIT_GOT_STARTER             ; 3
	const BIT_NO_BATTLES              ; 4
	const BIT_BATTLE_OVER_OR_BLACKOUT ; 5
	const BIT_LINK_CONNECTED          ; 6
	const BIT_INIT_SCRIPTED_MOVEMENT  ; 7

; wStatusFlags5
	const_def
	const BIT_SCRIPTED_NPC_MOVEMENT   ; 0
	const BIT_UNKNOWN_5_1             ; 1
	const BIT_UNKNOWN_5_2             ; 2
	const_skip                        ; 3 ; unused
	const BIT_UNKNOWN_5_4             ; 4
	const BIT_DISABLE_JOYPAD          ; 5
	const BIT_NO_TEXT_DELAY           ; 6
	const BIT_SCRIPTED_MOVEMENT_STATE ; 7

; wStatusFlags6
	const_def
	const BIT_GAME_TIMER_COUNTING ; 0
	const BIT_DEBUG_MODE          ; 1
	const BIT_FLY_OR_DUNGEON_WARP ; 2
	const BIT_FLY_WARP            ; 3
	const BIT_DUNGEON_WARP        ; 4
	const BIT_ALWAYS_ON_BIKE      ; 5
	const BIT_ESCAPE_WARP         ; 6

; wStatusFlags7
	const_def
	const BIT_TEST_BATTLE        ; 0
	const BIT_NO_MAP_MUSIC       ; 1
	const BIT_FORCED_WARP        ; 2
	const BIT_TRAINER_BATTLE     ; 3
	const BIT_USE_CUR_MAP_SCRIPT ; 4
	const BIT_FLY_TO_JOHTO       ; 5 ; GX 12.5: the Fly warp in progress goes to a map of region 1 (LoadSpecialWarpData reads and clears it)
	const_skip 1                 ; 6 ; unused
	const BIT_USED_FLY           ; 7

; wElite4Flags
	const_def
	const BIT_UNUSED_BEAT_ELITE_4 ; 0
	const BIT_STARTED_ELITE_4     ; 1

; wMovementFlags
	const_def
	const BIT_STANDING_ON_DOOR ; 0
	const BIT_EXITING_DOOR     ; 1
	const BIT_STANDING_ON_WARP ; 2
	const_skip 3               ; 3-5 ; unused
	const BIT_LEDGE_OR_FISHING ; 6
	const BIT_SPINNING         ; 7

; hFindPathFlags
	const_def
	const BIT_PATH_FOUND_Y ; 0
	const BIT_PATH_FOUND_X ; 1

; hNPCPlayerRelativePosFlags
	const_def
	const BIT_PLAYER_LOWER_Y ; 0
	const BIT_PLAYER_LOWER_X ; 1

; rLCDC
DEF LCDC_DEFAULT EQU LCDC_ON | LCDC_WIN_9C00 | LCDC_WIN_ON | LCDC_BLOCK21 | LCDC_BG_9800 | LCDC_OBJ_8 | LCDC_OBJ_ON | LCDC_BG_ON

; wGameSettings (chosen at New Game, see docs/difficulty.md)
	const_def
	const BIT_HARD_MODE ; 0
	const BIT_LEVEL_CAP ; 1

; wMegaFlags (Mega Evolution, see docs/mega-evolution.md)
	const_def
	const BIT_PLAYER_MEGA_USED ; 0
	const BIT_ENEMY_MEGA_USED  ; 1
