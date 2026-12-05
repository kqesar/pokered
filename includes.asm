DEF GEN_2_GRAPHICS EQU 1
DEF GEN_2_MUSIC    EQU 1

INCLUDE "macros/asserts.asm"
INCLUDE "macros/const.asm"
INCLUDE "macros/predef.asm"
INCLUDE "macros/farcall.asm"
INCLUDE "macros/gx_hook.asm"
INCLUDE "macros/data.asm"
INCLUDE "macros/code.asm"
INCLUDE "macros/gfx.asm"
INCLUDE "macros/coords.asm"

;INCLUDE "macros/scripts/audio.asm"
INCLUDE "macros/scripts/maps.asm"
INCLUDE "macros/scripts/jessie_james.asm"
INCLUDE "macros/scripts/events.asm"
INCLUDE "macros/scripts/johto_maps.asm"
INCLUDE "macros/scripts/text.asm"

INCLUDE "macros/color.asm"

INCLUDE "constants/charmap.asm"
INCLUDE "constants/hardware.inc"
INCLUDE "constants/oam_constants.asm"
INCLUDE "constants/ram_constants.asm"
INCLUDE "constants/misc_constants.asm"
INCLUDE "constants/gfx_constants.asm"
INCLUDE "constants/serial_constants.asm"
INCLUDE "constants/script_constants.asm"
INCLUDE "constants/type_constants.asm"
INCLUDE "constants/battle_constants.asm"
INCLUDE "constants/battle_anim_constants.asm"
INCLUDE "constants/move_constants.asm"
INCLUDE "constants/move_animation_constants.asm"
INCLUDE "constants/move_effect_constants.asm"
INCLUDE "constants/item_constants.asm"
INCLUDE "constants/mega_constants.asm"
INCLUDE "constants/pokemon_constants.asm"
INCLUDE "constants/pokedex_constants.asm"
INCLUDE "constants/pokemon_data_constants.asm"
INCLUDE "constants/breeding_constants.asm"
INCLUDE "constants/nature_constants.asm"
INCLUDE "constants/ability_constants.asm"
INCLUDE "constants/gx_hook_constants.asm"
INCLUDE "constants/player_constants.asm"
INCLUDE "constants/trainer_constants.asm"
INCLUDE "constants/trainer_data_constants.asm"
INCLUDE "constants/icon_constants.asm"
INCLUDE "constants/sprite_constants.asm"
INCLUDE "constants/sprite_data_constants.asm"
INCLUDE "constants/palette_constants.asm"
INCLUDE "constants/list_constants.asm"
INCLUDE "constants/map_constants.asm"
INCLUDE "data/maps/johto/r1_maps.inc"
INCLUDE "constants/johto_map_constants.asm"
INCLUDE "constants/map_data_constants.asm"
INCLUDE "constants/map_object_constants.asm"
INCLUDE "constants/toggle_constants.asm"
INCLUDE "constants/sprite_set_constants.asm"
INCLUDE "constants/credits_constants.asm"
;INCLUDE "constants/audio_constants.asm"
INCLUDE "constants/music_constants.asm"
INCLUDE "constants/tileset_constants.asm"
INCLUDE "constants/johto_tileset_constants.asm"
INCLUDE "constants/johto_field_constants.asm"
INCLUDE "data/tilesets/johto_t1_warps.asm" ; macros only: the door and warp tile lists of the Johto tilesets
INCLUDE "constants/event_constants.asm"
INCLUDE "constants/text_constants.asm"
INCLUDE "constants/time_constants.asm"
INCLUDE "constants/menu_constants.asm"

; after the constants it names (EXCLAMATION_BUBBLE, DOWN..RIGHT): the script VM's bytecode macros, GX Lot 10.5c
INCLUDE "constants/gx_script_constants.asm"
INCLUDE "constants/johto_engine_flag_constants.asm"
INCLUDE "constants/johto_std_constants.asm"
INCLUDE "constants/johto_object_constants.asm"
INCLUDE "constants/johto_sprite_constants.asm" ; Lot 14s: SPRITE_R1_*, Crystal's own pictures (tools/gx/crystal_import/r1_sprites.py)
INCLUDE "constants/johto_event_constants.asm" ; Lot 12.4: the allocation of Crystal's event names
INCLUDE "macros/scripts/gx_script.asm"
INCLUDE "constants/johto_aliases.asm" ; Lot 12.4: placeholders for the Crystal names GX lacks (tools/gx/crystal_import/r1_names.py)
INCLUDE "constants/johto_fruittree_constants.asm"
INCLUDE "constants/johto_trainer_constants.asm"
INCLUDE "data/trainers/johto_class_lists.inc" ; macros only (GX 14t): the Johto classes in the engine's lists by class (smart AI, encounter music, happiness)
INCLUDE "macros/scripts/johto_stubs.asm" ; Lot 12.4: the Crystal commands the VM lacks, as no-op bytes

INCLUDE "color/wram.asm"
INCLUDE "color/data/map_palette_constants.asm"

IF DEF(_RED_VC)
INCLUDE "vc/pokered.constants.asm"
ENDC
IF DEF(_BLUE_VC)
INCLUDE "vc/pokeblue.constants.asm"
ENDC
