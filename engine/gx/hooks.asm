; GX hook table (Batch 9, docs/hooks.md): 3 bytes per hook id, the bank and the address of its routine.
; GXHookDispatch (home/gx_hook.asm) reads it; constants/gx_hook_constants.asm numbers the ids. Add a
; hook with one `hook_target` line in id order, inside the block of your step.

GXHookTable::
; B9.1
	hook_target HOOK_FIND_BOSS_NATURE, FindBossNature
; B9.2
	hook_target HOOK_BIDE_EFFECT, BideEffect_
	hook_target HOOK_SWITCH_AND_TELEPORT_EFFECT, SwitchAndTeleportEffect_
	hook_target HOOK_MIMIC_EFFECT, MimicEffect_
	hook_target HOOK_DISABLE_EFFECT, DisableEffect_
	hook_target HOOK_BATTLE_RANDOM, BattleRandom
; B9.3
	hook_target HOOK_INIT_MON_GX_BYTES, InitMonGXBytes
	hook_target HOOK_NEW_MON_ABILITY_SLOT, GetNewMonAbilitySlot
	hook_target HOOK_MIGRATE_TO_V5, MigrateToV5
; B9.4
; B9.5
	hook_target HOOK_HELD_LOAD_PLAYER, HeldLoadPlayer
	hook_target HOOK_HELD_LOAD_ENEMY, HeldLoadEnemy
	hook_target HOOK_HELD_END_TURN, HeldEndTurn
	hook_target HOOK_HELD_SURVIVE_ENEMY, HeldSurviveEnemy
	hook_target HOOK_HELD_SURVIVE_PLAYER, HeldSurvivePlayer
	hook_target HOOK_HELD_DAMAGE, HeldDamage
	hook_target HOOK_HELD_AFTER_DAMAGE, AfterDamageIV ; B9.14: + JOLI SOURIRE
	hook_target HOOK_HELD_ACCURACY, HeldAccuracy
	hook_target HOOK_HELD_CRIT_BONUS, HeldCritBonus
	hook_target HOOK_HELD_CRIT_GEN1, HeldCritGen1
	hook_target HOOK_HELD_QUICK_CLAW, HeldQuickClaw
	hook_target HOOK_HELD_ESCAPE, HeldEscape
	hook_target HOOK_HELD_LUCKY_EGG, HeldLuckyEgg
	hook_target HOOK_HELD_PRIZE, HeldPrize
; B9.6
; P1
	hook_target HOOK_HOME_UNPACK_SPRITE, _UnpackSprite
	hook_target HOOK_HOME_QUANTITY_MENU, _DisplayChooseQuantityMenu
	hook_target HOOK_HOME_LIST_ENTRIES, _PrintListMenuEntries
; B9.7
	hook_target HOOK_STATUS_PAGE3, StatusScreenPage3Hook
	hook_target HOOK_EGG_BALL, GetEggBall
; B9.8
	hook_target HOOK_ABILITY_ENTRY_PLAYER, AbilityEntryPlayerIV ; B9.14: + GAZ INHIBIT. leaving
	hook_target HOOK_ABILITY_ENTRY_ENEMY, AbilityEntryEnemyIV ; B9.14
	hook_target HOOK_ABILITY_HIT_TEST, AbilityHitTest
	hook_target HOOK_ABILITY_MISS_TEXT, AbilityMissText
	hook_target HOOK_ABILITY_EVASION, AbilityEvasionIV ; B9.14: + INCONSCIENT
	hook_target HOOK_ABILITY_CRIT, AbilityCritBlock
	hook_target HOOK_ABILITY_RESIDUAL, AbilityResidual
	hook_target HOOK_ABILITY_WITHDRAW, AbilityWithdrawPlayer
	hook_target HOOK_ABILITY_ESCAPE, AbilityEscape
	hook_target HOOK_ABILITY_TRAP, AbilityTrap
	hook_target HOOK_ABILITY_PP, AbilityPressure
	hook_target HOOK_ABILITY_EFFECT_PRE, AbilityEffectPreIV ; B9.14: MIROIR MAGIK first
	hook_target HOOK_ABILITY_EFFECT_POST, AbilityEffectPost
	hook_target HOOK_ABILITY_MOVE_LOAD, AbilityMoveLoad
	hook_target HOOK_ABILITY_MEGA, AbilityMega
	hook_target HOOK_ABILITY_AI, AbilityAIIV ; B9.14: + ATTRACTION, MIROIR MAGIK
	hook_target HOOK_ABILITY_AI_WITHDRAW, AbilityWithdrawEnemy
; B9.9
; B9.10
	hook_target HOOK_ABILITY_TURN_START, AbilityTurnStart
	hook_target HOOK_ABILITY_FLINCH, AbilityFlinch
	hook_target HOOK_ABILITY_TYPE_CHART, AbilityTypeChart
	hook_target HOOK_ABILITY_LEECH_SEED, AbilityLeechSeed
	hook_target HOOK_ABILITY_SIDE_RANDOM, AbilitySideRandom
	hook_target HOOK_ABILITY_WILD_NATURE, AbilityWildNature
	hook_target HOOK_ABILITY_EGG_CYCLE, AbilityEggCycle
	hook_target HOOK_ABILITY_AFTER_BATTLE, AbilityAfterBattle
	hook_target HOOK_EGG_ABILITY, GetEggAbilitySlot
; B9.12
; B9.13
	hook_target HOOK_WEATHER_TICK, WeatherTick
	hook_target HOOK_WEATHER_EFFECT, WeatherEffect_
	hook_target HOOK_WEATHER_CHARGE, WeatherCharge
	hook_target HOOK_WEATHER_DAMAGE, WeatherDamage
	hook_target HOOK_WEATHER_ACCURACY, WeatherAccuracy
	hook_target HOOK_WEATHER_STATS, WeatherStats
	hook_target HOOK_WEATHER_FREEZE, WeatherFreeze
	hook_target HOOK_WEATHER_LOADED_PLAYER, WeatherLoadedPlayer
	hook_target HOOK_WEATHER_LOADED_ENEMY, WeatherLoadedEnemy
	hook_target HOOK_WEATHER_AI, WeatherAI
; B9.14
	hook_target HOOK_ATTRACT_EFFECT, AttractEffect_
	hook_target HOOK_INFATUATION, InfatuationCheck
	hook_target HOOK_LOW_KICK, LowKickPower
	hook_target HOOK_STATS_IV, StatsHookIV
	hook_target HOOK_INFILTRATOR, InfiltratorCheck
	hook_target HOOK_PARENTAL_BOND, ParentalBond
	hook_target HOOK_GET_GENDER, GetGender
	hook_target HOOK_ABILITY_GAS, AbilityGasHook
	hook_target HOOK_ABILITY_ENTRY_IV, AbilityEntryIVHook
	hook_target HOOK_ABILITY_PRE_STAGE_I, AbilityEffectPre
	hook_target HOOK_ABILITY_ENTRY_RERUN, AbilityEntry
	hook_target HOOK_SPECIES_WEIGHT, GetSpeciesWeight
	hook_target HOOK_STATUS_TYPE_IMMUNE, ModernStatusTypeImmune ; M1
	hook_target HOOK_LINK_GEN1_MOVE, LinkGen1MoveHook
	hook_target HOOK_LINK_GEN1_CHART, LinkGen1Chart
	hook_target HOOK_LINK_GEN1_EXPLODE, LinkGen1Explode
	hook_target HOOK_SAVED_MAP_STASH, SavedMapStash
	hook_target HOOK_SAVED_MAP_PLACE, SavedMapPlace
IF DEF(_DEBUG)
	hook_target HOOK_REGION_BANK, RegionBankHook
	hook_target HOOK_REGION_HEADER, RegionHeaderHook
	hook_target HOOK_REGION_SONG, RegionSongHook
	hook_target HOOK_REGION_GATEWAY, RegionGatewayHook
	hook_target HOOK_REGION_TILESET, RegionTilesetHook
	hook_target HOOK_REGION_OUTSIDE, RegionOutsideHook
	hook_target HOOK_REGION_BIKE, RegionBikeHook
ENDC
	hook_target HOOK_T1_MAPVIEW, JohtoT1MapView
	hook_target HOOK_T1_ROW, JohtoT1RowAttr
	hook_target HOOK_T1_COLUMN, JohtoT1ColumnAttr
	hook_target HOOK_T1_TILES, JohtoT1Tiles
	hook_target HOOK_T1_SCREEN, JohtoT1ScreenAttr
	hook_target HOOK_T1_RELOAD, JohtoT1Reload
IF DEF(_DEBUG)
	hook_target HOOK_TEST_REGS, GXHookTestRegs
	hook_target HOOK_TEST_NESTED, GXHookTestNested
	hook_target HOOK_GX_SCRIPT_TICK, GXScriptTick
	hook_target HOOK_GX_SCRIPT_TALK, GXScriptTalkHook
	hook_target HOOK_GX_MAP_LOADED, GXMapLoadedHook
	hook_target HOOK_GX_TILES, GXTilesHook
	hook_target HOOK_GX_CONNECTION, GXConnectionHook
	hook_target HOOK_GX_HIDDEN, GXHiddenHook
	hook_target HOOK_GX_BGEVENT, GXBgEventHook
ENDC
GXHookTableEnd::

; The routine of an id that has no hook yet: returns with every register as at the site.
GXHookNone:
	ret
