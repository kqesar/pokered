; GX hook ids (Batch 9, docs/hooks.md). A hook site is `gxhook HOOK_*` (2 bytes, any bank); the id
; indexes GXHookTable (engine/gx/hooks.asm), which gives the bank and address of the hook routine.
;
; Each Batch 9 step owns a block of ids, so steps that run in parallel add hooks on different lines
; of this file and of the table and merge without conflict. A step adds its ids at the end of its
; own block, and one `hook_target` line per id in the table, in the same order. An id that is
; not in the table yet points to GXHookNone (a plain ret). tooling/b91_hook_dispatch.py fails on a
; HOOK_* constant without a table entry, on a block that overflows into the next one, and on a
; table that is not in id order.

	const_def
; B9.1: the dispatcher and the tight banks
	const HOOK_FIND_BOSS_NATURE ; FindBossNature (Boss Data): a, carry = the boss nature

	const_next $08 ; B9.2: Battle Core room (the moved move effects)
	const HOOK_BIDE_EFFECT                ; BideEffect_ (Battle Effects GX): the effect of BIDE_EFFECT
	const HOOK_SWITCH_AND_TELEPORT_EFFECT ; SwitchAndTeleportEffect_: Whirlwind, Roar, Teleport
	const HOOK_MIMIC_EFFECT               ; MimicEffect_
	const HOOK_DISABLE_EFFECT             ; DisableEffect_ (these four return nothing, clobber all)
	const HOOK_BATTLE_RANDOM              ; BattleRandom (Battle Core), for code outside it: a = random,
	                                      ; bc, de, hl kept (link: the shared list), like a plain call
	const_next $10 ; B9.3: save v5, item tables, InitMonGXBytes
	const HOOK_INIT_MON_GX_BYTES    ; InitMonGXBytes (New Mon GX): the nature byte and bytes 24-26 of a new Pokémon; keeps de
	const HOOK_NEW_MON_ABILITY_SLOT ; GetNewMonAbilitySlot (Abilities): a = the slot of a new Pokémon; keeps bc, de, hl
	const HOOK_MIGRATE_TO_V5        ; MigrateToV5 (Save v5): the Day Care Everstones become held (FinishMigration)
	const_next $18 ; B9.4: ability data
	const HOOK_J_COUNTER    ; JohtoCounter: HandleCounterMove for a move that is not COUNTER: z = it was VOILE MIROIR (wDamage / wMoveMissed set), nz = not; clobbers all
	const HOOK_J_AI         ; JohtoAI: the trainer AI's layer for the new moves: a = the adjustment of the move in wEnemyMove* (signed; + discourages); keeps bc, de, hl
	const HOOK_J_ESCAPE     ; JohtoEscape: TryRunningFromBattle (wild): carry = REGARD NOIR / TOILE hold the player's Pokemon (text printed); keeps hl, de
	const_next $20 ; B9.5: held items in battle (engine/battle/held_items.asm; docs/held-items.md)
	const HOOK_HELD_LOAD_PLAYER    ; end of LoadBattleMonFromParty: the held item of the sent-out mon into wBattleMonItem; keeps all
	const HOOK_HELD_LOAD_ENEMY     ; end of LoadEnemyMonData: wEnemyMonItem (a trainer's party byte, a wild roll); keeps all
	const HOOK_HELD_END_TURN       ; HandlePoisonBurnLeechSeed, after the leech seed: RESTES, berries; keeps all
	const HOOK_HELD_SURVIVE_ENEMY  ; ApplyDamageToEnemyPokemon, after the substitute test: BANDEAU; keeps all
	const HOOK_HELD_SURVIVE_PLAYER ; ApplyDamageToPlayerPokemon, same
	const HOOK_HELD_DAMAGE         ; end of AdjustDamageForMoveType: damage items of the attacker and the defender; keeps all
	const HOOK_HELD_AFTER_DAMAGE   ; after DisplayEffectiveness: GRELOT COQUE, ORBE VIE, ROCHE ROYALE; keeps all
	const HOOK_HELD_ACCURACY       ; MoveHitTest.doAccuracyCheck: b = the accuracy, POUDRE CLAIRE lowers it; keeps all but b
	const HOOK_HELD_CRIT_BONUS     ; ModernCriticalHitTest: a = the critical stages the attacker's item adds (0-2); keeps bc, de, hl
	const HOOK_HELD_CRIT_GEN1      ; CriticalHitTest (GEN 1 rules): b = the threshold, doubled per stage; keeps all but b
	const HOOK_HELD_QUICK_CLAW     ; MainInBattleLoop.compareSpeed: a = 0 no claw, 1 the player moves first, 2 the enemy; keeps bc, de, hl
	const HOOK_HELD_ESCAPE         ; TryRunningFromBattle (wild): carry = the player's mon holds BOULE FUMEE; keeps all but a
	const HOOK_HELD_LUCKY_EGG      ; GainExperience: carry = party mon wWhichPokemon holds OEUF CHANCE; keeps bc, de, hl
	const HOOK_HELD_PRIZE          ; TrainerBattleVictory: wAmountMoneyWon x2 when PIECE RUNE took part; keeps all
	const_next $40 ; B9.6: held items outside battle (no hook yet; P2 uses $40-$47 and $4b-$4f for HOME code moved to ROMX)
	const HOOK_HOME_DEX_FLAG_NUM    ; _DexFlagActionNum (engine/gx/home_dex_flags.asm): the flag action on wPokedexNum / wPokedexNumHi; keeps b, de, hl; returns a, c
	const HOOK_HOME_DEX_FLAG_ACTION ; _DexFlagAction: the flag action b on number de of the array hl; keeps b, de, hl; returns a, c
	const HOOK_HOME_DEX_COUNT       ; _CountDexFlags: hl = wPokedexOwned / wPokedexSeen -> de = the count
	const HOOK_HOME_DEX_OWNED_SAT   ; _CountDexOwnedSat: a = the number of owned Pokemon, 255 at most
	const HOOK_HOME_DEX_PRINT_NUM   ; _PrintDexNum: wPokedexNum / wPokedexNumHi printed at hl, leading zeros
	const HOOK_HOME_DEX_PRINT_COUNT ; _PrintDexCount: the count de printed at hl, right-aligned
	const HOOK_HOME_MACHINE_NAME    ; _GetMachineName (engine/gx/home_machine_name.asm): the name of machine wMachineNum to wNameBuffer; keeps hl, de, bc, wNamedObjectIndex
	const HOOK_HOME_MOVE_NAME       ; _GetMoveName (engine/gx/home_moves16_moved.asm): de = wNameBuffer, the name of the move in wNamedObjectIndex / wMoveArgHi; keeps hl
	const_next $48 ; P1 ($48-$4f; $40-$47 stays B9.6's, $4b-$4f is free for a next HOME step): HOME code moved to ROMX (docs/home-budget.md). Each stub in ROM0 keeps its old name and is `gxhook` + `ret`
	               ; (3 bytes); the routine keeps a, f, bc, de and hl as they were at the call, both ways
	const HOOK_HOME_UNPACK_SPRITE ; _UnpackSprite (home/uncompress.asm): the unpacking modes of the sprite decompressor; returns nothing
	const HOOK_HOME_QUANTITY_MENU ; _DisplayChooseQuantityMenu (home/list_menu.asm): the quantity (and price) box; returns a and the flags of the old routine
	const HOOK_HOME_LIST_ENTRIES  ; _PrintListMenuEntries (home/list_menu.asm): the entries of the list menu; returns nothing
	const_next $4b ; P2 (HOME budget, the 9-bit move lookups; $4f is the last free id of the block)
	const HOOK_HOME_REMIND_ENTRY    ; _RemindEntryToMove: a = a Move Reminder list entry -> a = the low byte of the move, wMoveArgHi; keeps bc, de, hl
	const HOOK_HOME_MOVE_ROW        ; _MoveRowPointer: a = the low byte of a move, wMoveArgHi (consumed) -> hl = its row of Moves / NewMoves, bc = MOVE_LENGTH; keeps de
	const HOOK_HOME_MOVE_ANIM       ; _GetMoveAnimation: a = the low byte of a move, wMoveArgHi (consumed) -> a = its animation; keeps bc, hl
	const HOOK_HOME_LOAD_MOVE_ROW   ; _LoadMoveRow9: a = a move's low byte, de = where to copy its row -> de past it; clobbers a, bc, hl
	const_next $50 ; B9.7: capture ball, status page 3
	const HOOK_STATUS_PAGE3 ; StatusScreenPage3Hook (Abilities): page 3 after page 2's wait; returns nothing, clobbers all
	const HOOK_EGG_BALL     ; GetEggBall (New Mon GX): a = byte 25 of the parent -> a = the egg's ball code; keeps bc, de, hl
	const_next $58 ; B9.8: abilities, stage I (engine/battle/abilities.asm; docs/abilities.md "In battle"). Every hook is off
	               ; when ModernRulesActive says GEN 1 rules or a link battle. The sites that item hooks already serve
	               ; (damage, accuracy, after damage, end of turn, survive, send-out loads) call the ability routines from
	               ; the item hook, so they have no id of their own.
	const HOOK_ABILITY_ENTRY_PLAYER ; end of SendOutMon: the entry ability of the player's Pokemon (and the enemy's one, pending at the battle start); keeps all
	const HOOK_ABILITY_ENTRY_ENEMY  ; EnemySendOutFirstMon, after the HUD: the entry ability of the enemy's Pokemon (waits when the player's is not out); keeps all
	const HOOK_ABILITY_HIT_TEST     ; start of MoveHitTest: carry = an ability makes the damaging move miss (type immunities, SOUNDPROOF, MOITEUR, FERMETE); keeps all but a
	const HOOK_ABILITY_MISS_TEXT    ; start of PrintMoveFailureText: carry = an ability already said why; keeps all but a
	const HOOK_ABILITY_EVASION      ; CalcHitChance: c = 14 - the target's evasion stage; REGARD VIF / LUMIATTIRANCE make it 7; keeps all but c
	const HOOK_ABILITY_CRIT         ; start of ModernCriticalHitTest: carry = no critical hit (ARMURBASTON, COQUE ARMURE); keeps all but a
	const HOOK_ABILITY_RESIDUAL     ; HandlePoisonBurnLeechSeed after hl = HP: carry = skip poison, burn and leech seed (GARDE MAGIK); keeps hl, de
	const HOOK_ABILITY_WITHDRAW     ; start of SwitchPlayerMon: MEDIC NATURE, REGE-FORCE for the Pokemon that leaves; keeps all
	const HOOK_ABILITY_ESCAPE       ; TryRunningFromBattle (wild, after HOOK_HELD_ESCAPE): a = 0 nothing, 1 escapes (FUITE), 2 trapped (PIEGE SABLE, MAGNEPIEGE: the turn is kept); keeps hl, de
	const HOOK_ABILITY_TRAP         ; PartyMenuOrRockOrRun.notAlreadyOut: carry = the player's Pokemon is trapped (text printed); keeps all but a
	const HOOK_ABILITY_PP           ; PlayerCanExecuteMove after DecrementPP: PRESSION costs one more PP; keeps all
	const HOOK_ABILITY_EFFECT_PRE   ; JumpMoveEffect: carry = skip the effect; else bc = the snapshot HOOK_ABILITY_EFFECT_POST gets
	const HOOK_ABILITY_EFFECT_POST  ; JumpMoveEffect after the effect: bc = the snapshot; SYNCHRO, BATTANT, MATINAL; keeps all
	const HOOK_ABILITY_MOVE_LOAD    ; end of SetHappinessMovePower (the move loader): PEAU FEERIQUE; keeps all
	const HOOK_ABILITY_MEGA         ; end of MegaEvolvePlayer / MegaEvolveEnemy (hWhoseTurn = the side): the ability of the Mega form; keeps all
	const HOOK_ABILITY_AI           ; trainer AI .typeCheck and .statusMove: carry = the player's ability makes the enemy's move useless; keeps all but a
	const HOOK_ABILITY_AI_WITHDRAW  ; SwitchEnemyMon after the roster copy: carry = the enemy is trapped, else MEDIC NATURE / REGE-FORCE; keeps all but a
	; Lot 13c, stage V (engine/battle/abilities_v.asm): the one hook the new abilities need, in the free ids of this block
	const HOOK_ABILITY_MOVE_PRIORITY ; JMovePriority (the Johto Moves bank): b = the high bit, a = the low byte of a move -> a = its priority (4 = normal); clobbers b, d, hl
	const HOOK_ABILITY_JOHTO_PRIORITY ; JohtoPriority (the Johto Moves bank), for PriorityV: a = 0 / 1 / 2 (a farjp would lose a: Bankswitch loads it with the bank)

	const_next $98 ; B9.9: cable
	const_next $a0 ; B9.10: abilities, stage II ($a0-$b7). Same rules as B9.8's: off under GEN 1 rules and in a link battle.
	const HOOK_ABILITY_TURN_START   ; start of MegaTurnStart: nobody has moved yet this turn (ANALYSTE), no critical hit waits (COLERIQUE); keeps all
	const HOOK_ABILITY_FLINCH       ; Check*StatusConditions, after the "flinched" text (hWhoseTurn = the one that flinched): IMPASSIBLE; keeps all
	const HOOK_ABILITY_TYPE_CHART   ; AdjustDamageForMoveType, before the chart: d and e = the defender's types, QUERELLEUR hides a Ghost one; keeps all but d, e
	const HOOK_ABILITY_LEECH_SEED   ; HandlePoisonBurnLeechSeed after the seeded mon lost bc: carry = SUINTEMENT, the seeder loses them instead; keeps all but a
	const HOOK_ABILITY_SIDE_RANDOM  ; the draw of a side effect's chance (replaces the BattleRandom call): SERENITE halves it; a = the draw, keeps bc, de, hl
	const HOOK_ABILITY_WILD_NATURE  ; PickEnemyMonDVsAndNature after RandomNature: a = the nature; SYNCHRO of the lead gives its own 50 % of the time; keeps bc, de, hl
	const HOOK_ABILITY_EGG_CYCLE    ; HappinessStep: one egg cycle (replaces farjp EggStep): carry = an egg is due; CORPS ARDENT in the party doubles it
	const HOOK_ABILITY_AFTER_BATTLE ; EndOfBattle, after a won battle: RAMASSAGE; keeps all
	const HOOK_EGG_ABILITY          ; InheritEggAbility: a = the slot of the parent that gives the species (bits 5-6), b = the egg's species; returns a = the egg's slot
	; Lot 13c: the 70 Crystal moves (engine/battle/johto_moves*.asm, docs/johto-moves.md), in the free ids of stage II's block
	const HOOK_J_EFFECT    ; JohtoEffectHook: _JumpMoveEffect, a = an effect id of FIRST_JOHTO_EFFECT or more: runs it; clobbers all
	const HOOK_J_MOVE_LOAD ; JohtoMoveLoad: the move loader (SetHappinessMovePower) for a move of 256 and above: the power / effect of FLAIL, MAGNITUDE, PRESENT...; clobbers all
	const HOOK_J_TURN       ; JohtoTurnStart: top of MainInBattleLoop: what lasts one turn ends (PROTECT, ENDURE, the "has moved" and "just came in" bits); clobbers all
	const HOOK_J_PRIORITY   ; JohtoPriority: after the moves are chosen: a = 0 the speeds decide, 1 the player first, 2 the enemy first (replaces the QUICK ATTACK / COUNTER tests); clobbers all
	const HOOK_J_USED_MOVE  ; JohtoUsedMove: start of DisplayUsedMoveText: the mover has acted (DESTINY BOND, PROTECT count, FURY CUTTER run); clobbers all
	const HOOK_J_HIT_TEST   ; JohtoHitTest: MoveHitTest after the abilities: a = 0 goes on, 1 missed (PROTECT, SNORE awake); clobbers a, b, c, d, e, hl
	const HOOK_J_MISS_TEXT  ; JohtoMissText: start of PrintMoveFailureText: carry = printed here (PROTECT, SNORE awake); clobbers all but carry
	const HOOK_J_EFFECT_PRE ; JohtoEffectPre: JumpMoveEffect: carry = RUNE PROTECT stops the foe's status effect; clobbers all
	const HOOK_J_SURVIVE    ; JohtoSurvive: ApplyDamageTo*Pokemon after the Focus Band's hook, a = the defender's side: ENDURE, FALSE SWIPE leave 1 HP; keeps hl
	const HOOK_J_FAINT_BOND ; JohtoFaintBond: after a hit, DESTINY BOND takes the attacker down; keeps all but a, hl
	const HOOK_J_END_TURN   ; JohtoEndTurn: HandlePoisonBurnLeechSeed after the berries: NIGHTMARE, CURSE, PERISH SONG, PRESCIENCE, counts; keeps hl
	const HOOK_J_ENTRY      ; JohtoEntry: a = the side that came in (SendOutMon 0, EnemySendOutFirstMon 1): its state is reset, PICOTS hurt it; keeps all
	const HOOK_J_TRAP       ; JohtoTrap: a = a side that wants to switch: carry = REGARD NOIR / TOILE hold it (the player's gets its text); keeps hl, de
	const HOOK_J_LOCK_ON    ; JohtoLockOn: MoveHitTest, before the accuracy roll: carry = the user is locked on (LIRE-ESPRIT / VERROUILLAGE), used up; clobbers all but carry
	const_next $b8 ; B9.12: every ability assigned, the five weather moves ($b8-$bf)
	const HOOK_J_SELECT     ; JohtoSelect: a = a side whose move was just chosen: ENCORE puts its last move back; keeps all
	const HOOK_J_SLEEP_MOVE ; JohtoSleepMove: the sleep check of hWhoseTurn's Pokemon: carry = it chose SNORE or BLABLA DODO, which work asleep; keeps all
	const HOOK_J_THAW       ; JohtoThaw: the frozen check, hl = the status byte: carry = a thawing move (ROUE DE FEU, FEU SACRE) melts it; keeps hl
	const HOOK_J_CRIT       ; JohtoCrit: CriticalHitTest, c = the move's low byte: a new move becomes a high-critical Kanto id or 0; keeps all but c
	const HOOK_J_TYPE_CHART ; JohtoTypeChart: AdjustDamageForMoveType before the chart, d and e = the defender's types: CLAIRVOYANCE hides a Ghost one from Normal / Fighting moves; keeps all but d, e
	const HOOK_J_EVASION    ; JohtoEvasion: CalcHitChance, c = 14 - the target's evasion stage: CLAIRVOYANCE stops it above +0; keeps all but c
	const HOOK_J_MULTI_HIT  ; JohtoMultiHit: the multi-hit loop before the count goes down: TRIPLE PIED's next hit is stronger; keeps hl
	const HOOK_J_CALL_MOVE  ; JohtoCallMove: BLABLA DODO picks one of the user's moves and loads it: carry = it failed; clobbers all
	const_next $c0 ; B9.13: weather ($c0-$cf; engine/battle/weather.asm, docs/weather.md). The sites work under both rule sets and in
	               ; a link battle (weather moves are content, abilities are MODERN only: each routine tests it itself).
	const HOOK_WEATHER_TICK          ; top of MainInBattleLoop, after the HP checks: the turn's end-of-turn weather; carry = a Pokemon fainted (the site jumps back to the top); clobbers all
	const HOOK_WEATHER_EFFECT        ; WeatherEffect (the effect of RAIN_DANCE, SUNNY_DAY, SANDSTORM, SNOWSCAPE): hWhoseTurn = the user; clobbers all
	const HOOK_WEATHER_CHARGE        ; CheckIf{Player,Enemy}NeedsToChargeUp: carry = SOLARBEAM in the sun, no charge turn (the site goes to ...CanExecuteMove); keeps all but flags
	const HOOK_WEATHER_DAMAGE        ; end of AdjustDamageForMoveType, before HOOK_HELD_DAMAGE: Fire / Water / SOLARBEAM / FORCE SABLE scale wDamage; keeps all
	const HOOK_WEATHER_ACCURACY      ; MoveHitTest.doAccuracyCheck, after HOOK_HELD_ACCURACY: b = the accuracy in and out; carry = the move never misses (THUNDER in rain, BLIZZARD in snow); keeps all but b
	const HOOK_WEATHER_STATS         ; GetDamageVarsFor{Player,Enemy}Attack .scaleStats: hl = the attacker's offensive stat, bc = the defender's: sand Sp. Def, snow Defense, FORCE SOLEIL; returns both; keeps de
	const HOOK_WEATHER_FREEZE        ; FreezeBurnParalyzeEffect .freeze1 / .freeze2: carry = no freezing (sun); keeps all but a
	const HOOK_WEATHER_LOADED_PLAYER ; end of LoadBattleMonFromParty: the player's Pokemon came in during the turn; keeps all
	const HOOK_WEATHER_LOADED_ENEMY  ; end of LoadEnemyMonData: the enemy's; keeps all
	const HOOK_WEATHER_AI            ; trainer AI layer 4: a = the weather's adjustment of the move in wEnemyMove* (signed; + discourages); keeps bc, de, hl
	const_next $d0 ; B9.14: Attract, weight and the other abilities ($d0-$df; engine/battle/attract.asm, abilities_iv.asm)
	const HOOK_ATTRACT_EFFECT      ; AttractEffect_: the effect of ATTRACT_EFFECT (stub AttractEffect in effects.asm); returns nothing, clobbers all
	const HOOK_INFATUATION         ; InfatuationCheck: Check*StatusConditions, before the Disable and paralysis tests: carry = the love paralyses the mover; clobbers all
	const HOOK_LOW_KICK            ; LowKickPower: SetHappinessMovePower, hl = the power byte (the effect byte before it): MODERN rules, by weight; clobbers all
	const HOOK_STATS_IV            ; StatsHookIV: GetDamageVarsFor*Attack at .scaleStats: hl = the offensive stat, bc = the defensive one, both may change; keeps de
	const HOOK_INFILTRATOR         ; InfiltratorCheck: ApplyDamageTo*Pokemon (substitute) and MoveHitTest (BRUME, 2 sites): carry = the attacker has INFILTRATION; keeps all but a and f
	const HOOK_PARENTAL_BOND       ; ParentalBond: ExecutePlayerMove / ExecuteEnemyMove after the first hit: AMOUR FILIAL makes a second one; clobbers all
	const HOOK_GET_GENDER          ; GetGender (Breeding Data), for code in another bank: a = species, hl = DVs -> carry genderless, else z female / nz male; keeps bc, de, hl
	const HOOK_ABILITY_GAS         ; AbilityGasHook: AbilityOfSide, a = the ability, hl = its cache byte -> a (0 under the foe's GAZ INHIBIT.); keeps bc, de
	const HOOK_ABILITY_ENTRY_IV    ; AbilityEntryIVHook: top of AbilityEntryEffect, a = the ability: stage IV's entry abilities; keeps all
	const HOOK_ABILITY_PRE_STAGE_I ; AbilityEffectPre (stage I) for the stage IV wrapper of HOOK_ABILITY_EFFECT_PRE: the same registers and results
	const HOOK_ABILITY_ENTRY_RERUN ; AbilityEntry (stage I): a = a side: its entry ability runs (a GAZ INHIBIT. left); clobbers all
	const HOOK_SPECIES_WEIGHT      ; GetSpeciesWeight (bank $10), for code in another bank: b = species, c = Mega form -> hl = weight in 0.1 kg; keeps bc
	const HOOK_STATUS_TYPE_IMMUNE  ; ModernStatusTypeImmune (Battle Core), ParalyzeEffect_: a = 1 << PSN or 1 << PAR -> carry = MODERN rules and the target (not hWhoseTurn) is Steel / Electric; keeps all but a
	const HOOK_LINK_GEN1_MOVE      ; LinkGen1MoveHook (Link Gen 1), LoadMoveStats after the copy, de = past the 6 bytes: in a link battle with a Gen 1 game the power, type and accuracy of pret's move; clobbers a, b, de, hl
	const HOOK_LINK_GEN1_CHART     ; LinkGen1Chart (Link Gen 1), AdjustDamageForMoveType after the type bonus, d, e = defender types: carry = pret's chart was applied to wDamage (link battle with a Gen 1 game), the loop is skipped; keeps d, e
	const HOOK_LINK_GEN1_EXPLODE   ; LinkGen1Explode (Link Gen 1), CalculateDamage, a = move effect, c = Defense: EXPLODE_EFFECT halves c in a link battle with a Gen 1 game; keeps a, b, d, e, hl
	const_next $e0 ; Johto ($e0-$ef)
	const HOOK_SAVED_MAP_STASH ; SavedMapStash (Saved Map): first line of LoadMapHeader: a load from a save (bit 7 of wCurMapTileset) sends a lost map to the last heal point, keeps its size, header and NPCs aside; clobbers all
	const HOOK_SAVED_MAP_PLACE ; SavedMapPlace (Saved Map): LoadMapHeader .finishUp, hl = the def_warps_to table: keeps the saved cell, or sends the player to warp 1; keeps hl, clobbers the rest
; Lot 10.5b, the region spike (docs/regions.md): debug build only, the release has no region code
	const HOOK_REGION_BANK    ; SwitchToMapRomBank: a = the Kanto bank of map c, a = the region's bank of it when wCurRegion = 1; keeps all but a, b, hl
	const HOOK_REGION_HEADER  ; LoadMapHeader: hl = the header pointer of wCurMap, hl = the region's when wCurRegion = 1; keeps all but a, hl
	const HOOK_REGION_SONG    ; LoadMapHeader after wMapMusicSoundID: the region's song of wCurMap when wCurRegion = 1; keeps all but a
	const HOOK_REGION_GATEWAY ; WarpFound2: a warp to GATEWAY switches region, map and warp; keeps bc, de, hl
	const HOOK_REGION_TILESET ; LoadTilesetHeader: hl = the row of Tilesets, hl = the region's row of wCurMapTileset when wCurRegion = 1; keeps all but a, hl
	const HOOK_REGION_OUTSIDE ; CheckIfInOutsideMap, region 1: z = a route or a town (Crystal's CheckOutdoorMap); keeps bc, de, hl
	const HOOK_REGION_BIKE    ; IsBikeRidingAllowed, region 1: carry = a town, a route, a cave or a gate; keeps bc, de, hl
	; Lot 12.2, the T1 renderer (docs/t1-renderer.md): production, inert on a map of Kanto's tile format
	const_next $e9
	const HOOK_T1_MAPVIEW  ; JohtoT1MapView: LoadCurrentMapView, hl = the view in wSurroundingTiles: a T1 map copies it itself (bank bit stripped, attributes to W2_T1AttrMap), carry; clobbers all
	const HOOK_T1_ROW      ; JohtoT1RowAttr: end of CopyToRedrawRowOrColumnSrcTiles, hl = source + 40: the row's attributes to W2_T1AttrSrc; keeps all
	const HOOK_T1_COLUMN   ; JohtoT1ColumnAttr: end of ScheduleColumnRedrawHelper, hl = source + 360: the column's attributes; keeps all
	const HOOK_T1_TILES    ; JohtoT1Tiles: end of LoadTilesetTilePatternData (LCD off): the roof and the VRAM bank 1 half; keeps all
	const HOOK_T1_SCREEN   ; JohtoT1ScreenAttr: start of CopyScreenTileBufferToVRAM: the screen's attributes, text cells included, to W2_TilesetPaletteMap; keeps all
	const HOOK_T1_RELOAD   ; JohtoT1Reload: CheckMapConnections after LoadTileBlockMap: a connection to another T1 tileset reloads tiles and view; clobbers all
	; Lot 16a (engine/gx/script_vm_cmds.asm): the battle of a script that can be lost (Crystal's BATTLETYPE_CANLOSE), debug build only
	const_next $ef
	const HOOK_GX_CANLOSE  ; GXCanLoseHook: OverworldLoop after a battle, in place of callfar AnyPartyAlive: d = AnyPartyAlive's, d = 1 for a battle a script started as can-lose (the flag is spent either way); clobbers a, b, c, hl
IF DEF(_DEBUG)
	const_next $f0 ; debug build only: the dispatcher's own tests
	const HOOK_TEST_REGS   ; GXHookTestRegs: a + 1, bc + 1, de + 1, hl + 1, carry = (a + 1 < $80)
	const HOOK_TEST_NESTED ; GXHookTestNested: a hook that runs HOOK_TEST_REGS from its own bank
ENDC
	const_next $f2 ; Johto, release too
	const HOOK_J_ROAM      ; JohtoRoamHook (Lot 15d, docs/johto-story-d.md): a = 0 the roamer's HP is kept, 1 it was caught, 2 the battle ends, 3 TryEnemyFlee (carry = it ran); keeps bc, de, hl
	const_next $f4 ; Lot 12.2b (engine/overworld/johto_field.asm, docs/johto-field-moves.md): ice, waterfall, surf collision
	const HOOK_J_FIELD_TICK ; JohtoFieldTick: OverworldLoop after JoypadOverworld: region 1 forces the pad on ice and up a waterfall; clobbers all
	const HOOK_J_SURF_COLL  ; JohtoSurfCollision: CollisionCheckOnWater before the Kanto tests: a = 0 Kanto's rules, 1 keep surfing, 2 collision, 3 stop surfing; clobbers all but a result

	const_next $f6 ; Lot 14s: the Johto sprite loader (docs/johto-sprites.md), debug build only
	const HOOK_R1_SPRITES ; Region1InitMapSprites: top of InitMapSprites: carry = a region-1 map with a sprite list: its pictures are loaded, InitMapSprites returns; clobbers all
	const HOOK_J_CARPET    ; JohtoCarpetWarp (Lot 15d): IsPlayerFacingEdgeOfMap's end, carry in = the edge rule said yes: region 1 adds a WARP_CARPET he walks along; carry out; keeps bc, de, hl

	const_next $f8 ; the script VM spike (10.5c, docs/script-vm.md): debug build only, not in the release ROM
	const HOOK_GX_SCRIPT_TICK ; GXScriptTick: RunMapScript, every overworld frame: resumes a waiting script, or starts the coord event under the player; clobbers all
	const HOOK_GX_SCRIPT_TALK ; GXScriptTalkHook: DisplayTextID, hl = the text address: a talk with an object that has a script runs it, hl = an empty text; else hl unchanged; the site needs only hl, everything else is clobbered
; Lot 12.3 (engine/gx/johto_events.asm): the events of a Johto map, region 1 only; debug build, not in the release ROM
	const HOOK_GX_MAP_LOADED  ; GXMapLoadedHook: LoadMapHeader .finishUp, hl = the def_warps_to table (kept): scene cache, NEWMAP and OBJECTS callbacks, the object pass; clobbers all but hl
	const HOOK_GX_TILES       ; GXTilesHook: end of LoadTileBlockMap: the TILES callback; keeps all
	const HOOK_GX_CONNECTION  ; GXConnectionHook: the connected map was loaded: the first cell may fire a coord event; clobbers a, hl
	const HOOK_GX_HIDDEN      ; GXHiddenHook: IsObjectHidden: carry = region 1 answered through hIsToggleableObjectOff; clobbers a, hl
	const HOOK_GX_BGEVENT     ; GXBgEventHook: the A press after IsSpriteOrSignInFrontOfPlayer: carry = a bg event's script ran; clobbers all
	const_next $ff ; Lot 16 (docs/johto-story-d.md, Route 44): the last id
	const HOOK_J_HOP ; JohtoHopAheadHook: CollisionCheckOnLand after CheckTilePassable said no: carry = the tile ahead is a Johto hop cell, walkable from any side (the jump is taken from it, JohtoT1LedgeInput); clobbers a, b, c, d, e, hl
