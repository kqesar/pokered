SECTION "bank1", ROMX

INCLUDE "data/sprites/facings.asm"
INCLUDE "engine/events/black_out.asm"
INCLUDE "engine/battle/safari_zone.asm"
INCLUDE "engine/movie/title.asm"
INCLUDE "engine/pokemon/load_mon_data.asm"
INCLUDE "data/items/prices.asm"
INCLUDE "data/items/names.asm"
INCLUDE "data/text/unused_names.asm"
INCLUDE "engine/gfx/sprite_oam.asm"
INCLUDE "engine/gfx/oam_dma.asm"
INCLUDE "engine/link/print_waiting_text.asm"
INCLUDE "engine/overworld/sprite_collisions.asm"
INCLUDE "engine/debug/debug_menu.asm"
INCLUDE "engine/events/pick_up_item.asm"
INCLUDE "engine/overworld/movement.asm"
INCLUDE "engine/link/cable_club.asm"
INCLUDE "engine/menus/main_menu.asm"
INCLUDE "engine/movie/oak_speech/oak_speech.asm"
INCLUDE "engine/overworld/special_warps.asm"
INCLUDE "engine/debug/debug_party.asm"
INCLUDE "engine/menus/naming_screen.asm"
INCLUDE "engine/movie/oak_speech/oak_speech2.asm"
INCLUDE "engine/items/subtract_paid_money.asm"
INCLUDE "engine/menus/swap_items.asm"
INCLUDE "engine/events/pokemart.asm"
INCLUDE "engine/pokemon/learn_move.asm"
INCLUDE "engine/events/pokecenter.asm"
INCLUDE "engine/events/set_blackout_map.asm"
INCLUDE "engine/menus/display_text_id_init.asm"
INCLUDE "engine/link/cable_club_npc.asm"
INCLUDE "engine/menus/text_box.asm"
INCLUDE "engine/battle/move_effects/drain_hp.asm"
INCLUDE "engine/menus/players_pc.asm"
INCLUDE "engine/pokemon/remove_mon.asm"
INCLUDE "engine/events/display_pokedex.asm"


; Hooks for color hack
INCLUDE "color/cable_club.asm"
INCLUDE "color/oak_intro.asm"
IF GEN_2_GRAPHICS
INCLUDE "color/load_hp_and_exp_bar.asm"
ENDC


SECTION "bank3", ROMX

INCLUDE "engine/joypad.asm"
INCLUDE "data/maps/songs.asm"
INCLUDE "data/maps/map_header_banks.asm"
INCLUDE "engine/overworld/clear_variables.asm"
INCLUDE "engine/overworld/player_state.asm"
INCLUDE "engine/events/poison.asm"
INCLUDE "engine/overworld/tilesets.asm"
INCLUDE "engine/overworld/daycare_exp.asm"
INCLUDE "data/maps/toggleable_objects.asm"
INCLUDE "engine/overworld/field_move_messages.asm"
INCLUDE "engine/items/inventory.asm"
INCLUDE "engine/overworld/wild_mons.asm"
INCLUDE "engine/items/item_effects.asm"
INCLUDE "engine/menus/draw_badges.asm"
INCLUDE "engine/overworld/update_map.asm"
INCLUDE "engine/overworld/cut.asm"
INCLUDE "engine/overworld/toggleable_objects.asm"
INCLUDE "engine/overworld/push_boulder.asm"
INCLUDE "engine/pokemon/add_mon.asm"
INCLUDE "engine/flag_action.asm"
INCLUDE "engine/events/heal_party.asm"
INCLUDE "engine/math/bcd.asm"
INCLUDE "engine/movie/oak_speech/init_player_data.asm"
INCLUDE "engine/items/get_bag_item_quantity.asm"
INCLUDE "engine/overworld/pathfinding.asm"
INCLUDE "engine/gfx/hp_bar.asm"

INCLUDE "color/update_hp_bar.asm"


SECTION "Font Graphics", ROMX

INCLUDE "gfx/font.asm"


SECTION "Battle Engine 1", ROMX

INCLUDE "engine/overworld/is_player_just_outside_map.asm"
INCLUDE "engine/pokemon/status_screen.asm"
INCLUDE "engine/menus/party_menu.asm"
INCLUDE "gfx/player.asm"
INCLUDE "engine/overworld/turn_sprite.asm"
INCLUDE "engine/menus/start_sub_menus.asm"
INCLUDE "engine/battle/end_of_battle.asm"
INCLUDE "engine/battle/wild_encounters.asm"
INCLUDE "engine/battle/move_effects/recoil.asm"
INCLUDE "engine/battle/move_effects/conversion.asm"
INCLUDE "engine/battle/move_effects/haze.asm"
INCLUDE "engine/battle/get_trainer_name.asm"
INCLUDE "engine/math/random.asm"

INCLUDE "color/status_screen.asm"

IF GEN_2_GRAPHICS
EXPBarGraphics:  INCBIN "gfx/gs/exp_bar.2bpp"
EXPBarGraphicsEnd:
ENDC


SECTION "Battle Engine 2", ROMX

INCLUDE "engine/gfx/load_pokedex_tiles.asm"
INCLUDE "engine/overworld/map_sprites.asm"
INCLUDE "engine/overworld/emotion_bubbles.asm"
INCLUDE "engine/events/evolve_trade.asm"
INCLUDE "engine/battle/move_effects/substitute.asm"
INCLUDE "engine/menus/pc.asm"


SECTION "Play Time", ROMX

INCLUDE "engine/play_time.asm"


SECTION "Doors and Ledges", ROMX

INCLUDE "engine/overworld/auto_movement.asm"
INCLUDE "engine/overworld/doors.asm"
INCLUDE "engine/overworld/ledges.asm"


SECTION "Pokémon Names", ROMX

INCLUDE "data/pokemon/names.asm"
INCLUDE "engine/movie/oak_speech/clear_save.asm"
INCLUDE "engine/events/elevator.asm"


SECTION "Hidden Events 1", ROMX

INCLUDE "engine/menus/oaks_pc.asm"
INCLUDE "engine/events/hidden_events/new_bike.asm"
INCLUDE "engine/events/hidden_events/oaks_lab_posters.asm"
INCLUDE "engine/events/hidden_events/safari_game.asm"
INCLUDE "engine/events/hidden_events/cinnabar_gym_quiz.asm"
INCLUDE "engine/events/hidden_events/magazines.asm"
INCLUDE "engine/events/hidden_events/bills_house_pc.asm"
INCLUDE "engine/events/hidden_events/oaks_lab_email.asm"


SECTION "Bill's PC", ROMX

INCLUDE "engine/pokemon/bills_pc.asm"


SECTION "Battle Engine 3", ROMX

INCLUDE "engine/battle/print_type.asm"
INCLUDE "engine/battle/save_trainer_name.asm"
INCLUDE "engine/battle/move_effects/focus_energy.asm"


SECTION "Battle Engine 4", ROMX

INCLUDE "engine/battle/move_effects/leech_seed.asm"


SECTION "Battle Engine 5", ROMX

INCLUDE "engine/battle/display_effectiveness.asm"
INCLUDE "gfx/trainer_card.asm"
INCLUDE "engine/items/tmhm.asm"
INCLUDE "engine/battle/scale_sprites.asm"
INCLUDE "engine/battle/move_effects/pay_day.asm"
INCLUDE "engine/slots/game_corner_slots2.asm"


SECTION "Battle Engine 6", ROMX

INCLUDE "engine/battle/move_effects/mist.asm"
INCLUDE "engine/battle/move_effects/one_hit_ko.asm"


SECTION "Slot Machines", ROMX

INCLUDE "engine/movie/title2.asm"
INCLUDE "engine/battle/link_battle_versus_text.asm"
INCLUDE "engine/slots/slot_machine.asm"
INCLUDE "engine/events/pewter_guys.asm"
INCLUDE "engine/math/multiply_divide.asm"
INCLUDE "engine/slots/game_corner_slots.asm"


SECTION "Battle Engine 7", ROMX

INCLUDE "data/moves/moves.asm"
INCLUDE "data/pokemon/cries.asm"
INCLUDE "engine/battle/unused_stats_functions.asm"
INCLUDE "engine/battle/scroll_draw_trainer_pic.asm"
INCLUDE "engine/battle/trainer_ai.asm"
INCLUDE "engine/battle/smart_ai.asm"
INCLUDE "engine/battle/generated_trainers.asm"
INCLUDE "engine/events/game_settings.asm"
INCLUDE "engine/battle/draw_hud_pokeball_gfx.asm"
INCLUDE "gfx/trade.asm"
INCLUDE "engine/pokemon/evos_moves.asm"
INCLUDE "engine/battle/move_effects/heal.asm"
INCLUDE "engine/battle/move_effects/transform.asm"
INCLUDE "engine/battle/move_effects/reflect_light_screen.asm"

INCLUDE "color/draw_hud_pokeball_gfx.asm"


SECTION "Battle Core", ROMX

INCLUDE "engine/battle/core.asm"
;INCLUDE "engine/battle/effects.asm"


; B8.1: out of Battle Core (reached with callfar; PrintText runs its text_asm in this bank)
SECTION "Used Move Text", ROMX

INCLUDE "engine/battle/used_move_text.asm"


SECTION "bank10", ROMX

INCLUDE "engine/menus/pokedex.asm"
INCLUDE "engine/movie/trade.asm"
INCLUDE "engine/movie/intro.asm"
INCLUDE "engine/movie/trade2.asm"

; Hooks for color hack
INCLUDE "color/trade.asm"


SECTION "Pokédex Rating", ROMX

INCLUDE "engine/events/pokedex_rating.asm"


SECTION "Hidden Events Core", ROMX

INCLUDE "engine/overworld/hidden_events.asm"


SECTION "Screen Effects", ROMX

INCLUDE "engine/gfx/screen_effects.asm"


SECTION "Predefs", ROMX

INCLUDE "engine/events/give_pokemon.asm"
INCLUDE "engine/predefs.asm"


SECTION "Battle Engine 8", ROMX

INCLUDE "engine/battle/init_battle_variables.asm"
INCLUDE "engine/battle/move_effects/paralyze.asm"


SECTION "Hidden Events 2", ROMX

INCLUDE "engine/events/card_key.asm"
INCLUDE "engine/events/prize_menu.asm"
INCLUDE "engine/events/hidden_events/school_notebooks.asm"
INCLUDE "engine/events/hidden_events/fighting_dojo.asm"
INCLUDE "engine/events/hidden_events/indigo_plateau_hq.asm"


SECTION "Battle Engine 9", ROMX

INCLUDE "engine/battle/experience.asm"


SECTION "Diploma", ROMX

INCLUDE "engine/events/diploma.asm"


SECTION "Trainer Sight", ROMX

INCLUDE "engine/overworld/trainer_sight.asm"

IF GEN_2_GRAPHICS
INCLUDE "color/exp_bar.asm"
ENDC


SECTION "Battle Engine 10", ROMX

INCLUDE "engine/battle/common_text.asm"
INCLUDE "engine/pokemon/experience.asm"
INCLUDE "engine/events/oaks_aide.asm"


SECTION "Saffron Guards", ROMX

INCLUDE "engine/events/saffron_guards.asm"


SECTION "Starter Dex", ROMX

INCLUDE "engine/events/starter_dex.asm"


SECTION "Wild Data", ROMX

INCLUDE "data/wild/maps.asm"


SECTION "Hidden Events 3", ROMX

INCLUDE "engine/pokemon/set_types.asm"
INCLUDE "engine/events/hidden_events/reds_room.asm"
INCLUDE "engine/events/hidden_events/route_15_binoculars.asm"
INCLUDE "engine/events/hidden_events/museum_fossils.asm"
INCLUDE "engine/events/hidden_events/school_blackboard.asm"
INCLUDE "engine/events/hidden_events/vermilion_gym_trash.asm"


SECTION "Cinnabar Lab Fossils", ROMX

INCLUDE "engine/events/cinnabar_lab.asm"


SECTION "Hidden Events 4", ROMX

INCLUDE "engine/events/hidden_events/gym_statues.asm"
INCLUDE "engine/events/hidden_events/bench_guys.asm"
INCLUDE "engine/events/hidden_events/blues_room.asm"
INCLUDE "engine/events/hidden_events/pokecenter_pc.asm"


SECTION "Battle Engine 11", ROMX

INCLUDE "engine/battle/decrement_pp.asm"
INCLUDE "gfx/version.asm"


SECTION "bank1C", ROMX

INCLUDE "engine/movie/splash.asm"
INCLUDE "engine/movie/hall_of_fame.asm"
INCLUDE "engine/overworld/healing_machine.asm"
INCLUDE "engine/overworld/player_animations.asm"
INCLUDE "engine/battle/ghost_marowak_anim.asm"
INCLUDE "engine/battle/battle_transitions.asm"
INCLUDE "engine/items/town_map.asm"
INCLUDE "engine/gfx/mon_icons.asm"
INCLUDE "engine/events/in_game_trades.asm"
INCLUDE "engine/gfx/palettes.asm"

SECTION "Engine Save", ROMX

INCLUDE "engine/menus/save.asm"

BlackTile:
	REPT 16
	db $ff
	ENDR
BlackTileEnd:

INCLUDE "color/ghost_marowak_anim.asm"
INCLUDE "color/color.asm"



SECTION "Itemfinder 1", ROMX

INCLUDE "engine/movie/credits.asm"
INCLUDE "engine/pokemon/status_ailments.asm"
INCLUDE "engine/items/itemfinder.asm"


SECTION "Vending Machine", ROMX

INCLUDE "engine/events/vending_machine.asm"


SECTION "Itemfinder 2", ROMX

INCLUDE "engine/menus/league_pc.asm"
INCLUDE "engine/events/hidden_items.asm"


SECTION "bank1E", ROMX

INCLUDE "engine/battle/animations.asm"
INCLUDE "engine/overworld/cut2.asm"
INCLUDE "engine/overworld/dust_smoke.asm"
INCLUDE "gfx/fishing.asm"
INCLUDE "data/moves/animations.asm"
INCLUDE "data/battle_anims/subanimations.asm"
INCLUDE "data/battle_anims/frame_blocks.asm"
INCLUDE "engine/overworld/elevator.asm"
INCLUDE "engine/items/tm_prices.asm"

INCLUDE "color/animations.asm"


SECTION "Options Menu", ROMX

INCLUDE "engine/menus/options.asm"


SECTION "Gen 1 Mon Pics", ROMX

INCLUDE "engine/gfx/gen1_mon_pics.asm"


SECTION "Overworld Extras", ROMX

INCLUDE "engine/overworld/bike_shortcut.asm"
INCLUDE "engine/overworld/overworld_fps.asm"
INCLUDE "engine/overworld/field_move_prompt.asm"
INCLUDE "data/text/field_move_prompts.asm"


SECTION "Move Tutor", ROMX

; TMs moved out of Battle Engine 1 (full) to share the bank with the tutor table
INCLUDE "engine/items/tms.asm"
INCLUDE "engine/events/move_tutor.asm"


SECTION "Battle Engine 12", ROMX

INCLUDE "engine/battle/intro_slide.asm"
INCLUDE "engine/battle/special_split.asm"


SECTION "Modern Catch", ROMX

INCLUDE "engine/items/modern_catch.asm"


SECTION "Evolution Movie", ROMX

; moved out of bank1E (full)
INCLUDE "engine/movie/evolution.asm"
INCLUDE "engine/gfx/night_screen.asm"
INCLUDE "engine/pokemon/hatch.asm" ; shares the night screen: same section


SECTION "Base Stats", ROMX

; moved out of Battle Engine 7 (full) for the GX species
INCLUDE "data/pokemon/base_stats.asm"


SECTION "Mon Icons Engine", ROMX

INCLUDE "engine/gfx/mon_icons_gx.asm"
INCLUDE "engine/overworld/follower.asm"
INCLUDE "gfx/mon_icons_gx.asm"


INCLUDE "gfx/follower_views.asm"


SECTION "Clock", ROMX

; Day / night clock (batch 5): MBC3 RTC, clock-set screens, see docs/day-night.md
INCLUDE "engine/rtc/rtc.asm"
INCLUDE "engine/rtc/timeset.asm"
INCLUDE "engine/events/happiness_events.asm"


SECTION "Bookshelf Texts", ROMX

; moved out of bank3 (full): only reached through farcall (PrintBookshelfText)
; and dba hidden event pointers
INCLUDE "engine/events/hidden_events/bookshelves.asm"
INCLUDE "engine/events/hidden_events/indigo_plateau_statues.asm"
INCLUDE "engine/events/hidden_events/book_or_sculpture.asm"
INCLUDE "engine/events/hidden_events/elevator.asm"
INCLUDE "engine/events/hidden_events/town_map.asm"
INCLUDE "engine/events/hidden_events/pokemon_stuff.asm"


SECTION "TM Case", ROMX

INCLUDE "engine/items/tm_case.asm"


SECTION "List Menu Info", ROMX

INCLUDE "engine/menus/list_menu_info.asm"


SECTION "Start Menu", ROMX

INCLUDE "engine/menus/draw_start_menu.asm"


SECTION "Quality of Life", ROMX

INCLUDE "engine/events/quality_of_life.asm"


SECTION "Pokedex GX Pages", ROMX

INCLUDE "engine/menus/pokedex_gx_pages.asm"


SECTION "Status Screen GX", ROMX

INCLUDE "engine/pokemon/status_screen_gx.asm"


SECTION "GX Guide", ROMX

INCLUDE "engine/events/gx_guide.asm"


SECTION "Shiny", ROMX

INCLUDE "engine/gfx/shiny.asm"
INCLUDE "engine/battle/wild_dvs.asm"


SECTION "Mega Evolution", ROMX

INCLUDE "engine/battle/mega_evolution.asm"
INCLUDE "data/pokemon/mega_forms.asm"


SECTION "Breeding Data", ROMX

INCLUDE "data/pokemon/breeding.asm"
INCLUDE "engine/pokemon/gender.asm"
INCLUDE "engine/pokemon/breeding.asm"


SECTION "Eggs", ROMX

INCLUDE "engine/pokemon/egg.asm"

EggPic:: INCBIN "gfx/pokemon/front/egg.pic" ; 6x6 tiles (GetMonHeader)
EggIcon:: INCBIN "gfx/icons/mon/egg.2bpp"   ; 2 frames of 4 tiles (GetMonIconPointer)


SECTION "Happiness", ROMX

INCLUDE "engine/pokemon/happiness.asm"


SECTION "Gym Leader Rematch", ROMX

INCLUDE "engine/events/gym_leader_rematch.asm"


SECTION "English Nicknames", ROMX

INCLUDE "engine/pokemon/rename_english_nicks.asm"


; CalcStat reads NatureStatEffects with a plain load: the table shares its section (so its bank).
SECTION "Stats", ROMX

INCLUDE "engine/pokemon/stats.asm"
INCLUDE "data/pokemon/natures.asm"
; _CalcStat (stats.asm) is the only plain reader. The status screen reads both tables with BANK() (FarCopyData, GetFarByte).
ASSERT BANK(NatureStatEffects) == BANK(_CalcStat), "_CalcStat reads NatureStatEffects without a bank switch"


; GainEVs reads EVYields with a plain load: the table shares its section (so its bank).
SECTION "Natures", ROMX

INCLUDE "engine/pokemon/natures.asm"
INCLUDE "engine/link/link_gx.asm" ; same bank: it calls the routines above without a bank switch
INCLUDE "data/pokemon/ev_yields.asm"
INCLUDE "data/trainers/boss_natures.asm"
ASSERT BANK(EVYields) == BANK(GainEVs), "GainEVs reads EVYields without a bank switch"
ASSERT BANK(EncodeLinkParty) == BANK(CeilSqrt16), "link_gx.asm calls the routines of natures.asm without a bank switch"


; The ROM is 2 MB (MBC3, banks $00-$7f): this section in the last bank makes rgblink
; write every bank, so rgbfix finds 2 MB and sets the header size byte to $06. Floating
; sections use the empty banks $40-$7e when the lower ones are full.
; Rom2MBCheck returns the loaded ROM bank (always $7f): the tooling test
; tools/gx/tests/tooling/b60c_rom_size.py calls it to prove the top bank is reachable.
SECTION "ROM size", ROMX[$7ff0], BANK[$7f]

Rom2MBCheck::
	ldh a, [hLoadedROMBank]
	ret
