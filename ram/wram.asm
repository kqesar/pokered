SECTION "Audio RAM", WRAM0

; crysaudio start

; nonzero if playing
wMusicPlaying:: db

wAudio::
wChannel1:: channel_struct wChannel1
wChannel2:: channel_struct wChannel2
wChannel3:: channel_struct wChannel3
wChannel4:: channel_struct wChannel4

	ds 1

wCurTrackDuty:: db
wCurTrackVolumeEnvelope:: db
wCurTrackFrequency:: dw
wUnusedBCDNumber:: db ; BCD value, dummied out
wCurNoteDuration:: db ; used in MusicE0 and LoadNote

wCurMusicByte:: db
wCurChannel:: db
wVolume::
; corresponds to rAUDVOL
; Channel control / ON-OFF / Volume (R/W)
;   bit 7 - Vin->SO2 ON/OFF
;   bit 6-4 - SO2 output level (volume) (# 0-7)
;   bit 3 - Vin->SO1 ON/OFF
;   bit 2-0 - SO1 output level (volume) (# 0-7)
	db
wSoundOutput::
; corresponds to rAUDTERM
; bit 4-7: ch1-4 so2 on/off
; bit 0-3: ch1-4 so1 on/off
	db
wPitchSweep::
; corresponds to rAUD1SWEEP
; bit 7:   unused
; bit 4-6: sweep time
; bit 3:   sweep direction
; but 0-2: sweep shift
	db

wMusicID:: dw
wMusicBank:: db
wNoiseSampleAddress:: dw
wNoiseSampleDelay:: db
	ds 1
wMusicNoiseSampleSet:: db
wSFXNoiseSampleSet:: db

wLowHealthAlarm::
; bit 7: on/off
; bit 4: pitch
; bit 0-3: counter
	db

wMusicFade::
; fades volume over x frames
; bit 7: fade in/out
; bit 0-5: number of frames for each volume level
; $00 = none (default)
	db
wMusicFadeCount:: db
wMusicFadeID:: dw

	ds 5

wCryPitch:: dw
wCryLength:: dw

wLastVolume:: db
wUnusedMusicF9Flag:: db

wSFXPriority::
; if nonzero, turn off music when playing sfx
	db

	ds 1

wChannel1JumpCondition:: db
wChannel2JumpCondition:: db
wChannel3JumpCondition:: db
wChannel4JumpCondition:: db

wStereoPanningMask:: db

wCryTracks::
; plays only in left or right track depending on what side the monster is on
; both tracks active outside of battle
	db

wSFXDuration:: db
wCurSFX::
; id of sfx currently playing
	db

wSFXDontWait:: ds 1

wAudioEnd::

; crysaudio end


SECTION "Follower State", WRAM0

; GX follower Pokémon (engine/overworld/follower.asm), in the free bytes before
; $c100: WRAM0 proper, readable whatever WRAM bank is mapped (the palette code
; reads the last two with bank 2 mapped)
wFollowerY:: db ; map cell
wFollowerX:: db
; bits 0-1: follower's step X, 2-3: its step Y, 4-5: the player's step X, 6-7: its
; step Y (0, 1, or 3 for -1)
wFollowerSteps:: db
wFollowerLastWalkCounter:: db
wFollowerFlags:: db ; BIT_FOLLOWER_*
wFollowerTilesSpecies:: db ; species whose icon is in VRAM bank 1 (0: none)
wFollowerPalette:: db ; its PAL_* (object palette 6)


SECTION "Sprite State Data", WRAM0

wSpriteDataStart::

; data for all sprites on the current map
; holds info for 16 sprites with $10 bytes each
wSpriteStateData1::
; struct fields:
; - 0: picture ID (fixed, loaded at map init)
; - 1: movement status (0: uninitialized, 1: ready, 2: delayed, 3: moving)
; - 2: sprite image index (changed on update, $ff if off screen, includes facing direction, progress in walking animation and a sprite-specific offset)
; - 3: Y screen position delta (-1,0 or 1; added to Y pixels on each walking animation update)
; - 4: Y screen position (in pixels, always 4 pixels above grid which makes sprites appear to be in the center of a tile)
; - 5: X screen position delta (-1,0 or 1; added to field X pixels on each walking animation update)
; - 6: X screen position (in pixels, snaps to grid if not currently walking)
; - 7: intra-animation-frame counter (counting upwards to 4 until animation frame counter is incremented)
; - 8: animation frame counter (increased every 4 updates, hold four states (totalling to 16 walking frames)
; - 9: facing direction ($0: down, $4: up, $8: left, $c: right)
; - A: adjusted Y coordinate
; - B: adjusted X coordinate
; - C: direction of collision
; - D
; - E
; - F
wSpritePlayerStateData1::  spritestatedata1 wSpritePlayerStateData1 ; player is struct 0
; wSprite01StateData1 - wSprite15StateData1
FOR n, 1, NUM_SPRITESTATEDATA_STRUCTS
wSprite{02d:n}StateData1:: spritestatedata1 wSprite{02d:n}StateData1
ENDR

; more data for all sprites on the current map
; holds info for 16 sprites with $10 bytes each
wSpriteStateData2::
; struct fields:
; - 0: walk animation counter (counting from $10 backwards when moving)
; - 1:
; - 2: Y displacement (initialized at 8, supposed to keep moving sprites from moving too far, but bugged)
; - 3: X displacement (initialized at 8, supposed to keep moving sprites from moving too far, but bugged)
; - 4: Y position (in 2x2 tile grid steps, topmost 2x2 tile has value 4)
; - 5: X position (in 2x2 tile grid steps, leftmost 2x2 tile has value 4)
; - 6: movement byte 1 (determines whether a sprite can move, $ff:not moving, $fe:random movements, others unknown)
; - 7: (?) (set to $80 when in grass, else $0; may be used to draw grass above the sprite)
; - 8: delay until next movement (counted downwards, movement status is set to ready if reached 0)
; - 9: original facing direction (backed up by DisplayTextIDInit, restored by CloseTextDisplay)
; - A
; - B
; - C
; - D: picture ID
; - E: sprite image base offset (in video ram, player always has value 1, used to compute sprite image index)
; - F
wSpritePlayerStateData2::  spritestatedata2 wSpritePlayerStateData2 ; player is struct 0
; wSprite01StateData2 - wSprite15StateData2
FOR n, 1, NUM_SPRITESTATEDATA_STRUCTS
wSprite{02d:n}StateData2:: spritestatedata2 wSprite{02d:n}StateData2
ENDR

; The high byte of a pointer to anywhere within wSpriteStateData1 can be incremented
; to reach within wSpriteStateData2, and vice-versa for decrementing.
ASSERT HIGH(wSpriteStateData1) + 1 == HIGH(wSpriteStateData2)
ASSERT LOW(wSpriteStateData1) == 0 && LOW(wSpriteStateData2) == 0

wSpriteDataEnd::


SECTION "OAM Buffer", WRAM0

; buffer for OAM data. Copied to OAM by DMA
wShadowOAM::
; wShadowOAMSprite00 - wShadowOAMSprite39
FOR n, OAM_COUNT
wShadowOAMSprite{02d:n}:: sprite_oam_struct wShadowOAMSprite{02d:n}
ENDR
wShadowOAMEnd::


SECTION "Tilemap", WRAM0

; buffer for tiles that are visible on screen (20 columns by 18 rows)
wTileMap:: ds SCREEN_AREA

; This union spans 480 bytes.
UNION
; buffer for temporarily saving and restoring current screen's tiles
; (e.g. if menus are drawn on top)
wTileMapBackup:: ds SCREEN_AREA

NEXTU
; buffer for the blocks surrounding the player (6 columns by 5 rows of 4x4-tile blocks)
wSurroundingTiles:: ds SURROUNDING_WIDTH * SURROUNDING_HEIGHT

NEXTU
; buffer for temporarily saving and restoring shadow OAM
wShadowOAMBackup::
; wShadowOAMBackupSprite00 - wShadowOAMBackupSprite39
FOR n, OAM_COUNT
wShadowOAMBackupSprite{02d:n}:: sprite_oam_struct wShadowOAMBackupSprite{02d:n}
ENDR
wShadowOAMBackupEnd::

NEXTU
; list of indexes to patch with SERIAL_NO_DATA_BYTE after transfer
wSerialPartyMonsPatchList:: ds 200

; list of indexes to patch with SERIAL_NO_DATA_BYTE after transfer
wSerialEnemyMonsPatchList:: ds 200

; GX (B7.6): our own party's side channel (Sp. Def EVs, natures), kept while the party is in Gen 1 format
; for the exchange of the Cable Club; the 480-byte union has the room
wLinkOwnSideChannel:: ds LINK_SIDE_LENGTH
ENDU


SECTION "Overworld Map", WRAM0

; This union spans 1300 bytes.
UNION
wOverworldMap:: ds 1300
wOverworldMapEnd::

NEXTU
wTempPic:: ds PIC_SIZE tiles
ENDU


SECTION "WRAM", WRAM0

; the tiles of the row or column to be redrawn by RedrawRowOrColumn
wRedrawRowOrColumnSrcTiles:: ds SCREEN_WIDTH * 2

; coordinates of the position of the cursor for the top menu item (id 0)
wTopMenuItemY:: db
wTopMenuItemX:: db

; the id of the currently selected menu item
; the top item has id 0, the one below that has id 1, etc.
; note that the "top item" means the top item currently visible on the screen
; add this value to [wListScrollOffset] to get the item's position within the list
wCurrentMenuItem:: db

; the tile that was behind the menu cursor's current location
wTileBehindCursor:: db

; id of the bottom menu item
wMaxMenuItem:: db

; bit mask of keys that the menu will respond to
wMenuWatchedKeys:: db

; id of previously selected menu item
wLastMenuItem:: db

; It is mainly used by the party menu to remember the cursor position while the
; menu isn't active.
; It is also used to remember the cursor position of mon lists (for the
; withdraw/deposit/release actions) in Bill's PC so that it doesn't get lost
; when you choose a mon from the list and a sub-menu is shown. It's reset when
; you return to the main Bill's PC menu.
wPartyAndBillsPCSavedMenuItem:: db

; It is used by the bag list to remember the cursor position while the menu
; isn't active.
wBagSavedMenuItem:: db

; It is used by the start menu to remember the cursor position while the menu
; isn't active.
; The battle menu uses it so that the cursor position doesn't get lost when
; a sub-menu is shown. It's reset at the start of each battle.
wBattleAndStartSavedMenuItem:: db

wPlayerMoveListIndex:: db

; index in party of currently battling mon
wPlayerMonNumber:: db

; the address of the menu cursor's current location within wTileMap
wMenuCursorLocation:: dw

; how many times should HandleMenuInput poll the joypad state before it returns?
wMenuJoypadPollCount:: db

; id of menu item selected for swapping (counts from 1) (0 means that no menu item has been selected for swapping)
wMenuItemToSwap:: db

; offset of the current top menu item from the beginning of the list
; keeps track of what section of the list is on screen
wListScrollOffset:: db

; If non-zero, then when wrapping is disabled and the player tries to go past
; the top or bottom of the menu, return from HandleMenuInput. This is useful for
; menus that have too many items to display at once on the screen because it
; allows the caller to scroll the entire menu up or down when this happens.
wMenuWatchMovingOutOfBounds:: db

wTradeCenterPointerTableIndex:: db

; destination pointer for text output
; this variable is written to, but is never read from
wTextDest:: dw

; if non-zero, skip waiting for a button press after displaying text in DisplayTextID
wDoNotWaitForButtonPressAfterDisplayingText:: db

; This union spans 12 bytes.
UNION
; the received menu selection is stored twice
wLinkMenuSelectionReceiveBuffer:: dw
	ds 3
; the menu selection byte is stored twice before sending
wLinkMenuSelectionSendBuffer:: dw
	ds 3
wEnteringCableClub::
wLinkTimeoutCounter:: db

NEXTU
; temporary nybble used by Serial_ExchangeNybble
wSerialExchangeNybbleTempReceiveData::
; the final received nybble is stored here by Serial_SyncAndExchangeNybble
wSerialSyncAndExchangeNybbleReceiveData:: db
; the final received nybble is stored here by Serial_ExchangeNybble
wSerialExchangeNybbleReceiveData:: db
	ds 3
; this nybble is sent when using Serial_SyncAndExchangeNybble or Serial_ExchangeNybble
wSerialExchangeNybbleSendData:: db
	ds 4
wUnknownSerialCounter:: dw
ENDU

; $00 = player mons
; $01 = enemy mons
wWhichTradeMonSelectionMenu::
; 0 = player's party
; 1 = enemy party
; 2 = current box
; 3 = daycare
; 4 = in-battle mon
;
; AddPartyMon uses it slightly differently.
; If the lower nybble is 0, the mon is added to the player's party, else the enemy's.
; If the entire value is 0, then the player is allowed to name the mon.
wMonDataLocation:: db

; set to 1 if you can go from the bottom to the top or top to bottom of a menu
; set to 0 if you can't go past the top or bottom of the menu
wMenuWrappingEnabled:: db

; whether to check for 180-degree turn (0 = don't, 1 = do)
wCheckFor180DegreeTurn:: db

wToggleableObjectIndex:: db

wPredefID:: db
wPredefHL:: dw
wPredefDE:: dw
wPredefBC:: dw

wTrainerHeaderFlagBit:: db

; which NPC movement script pointer is being used
; 0 if an NPC movement script is not running
wNPCMovementScriptPointerTableNum:: db

; ROM bank of current NPC movement script
wNPCMovementScriptBank:: db

; This union spans 180 bytes.
UNION
wVermilionDockTileMapBuffer:: ds 5 * TILEMAP_WIDTH + SCREEN_WIDTH
wVermilionDockTileMapBufferEnd::

NEXTU
wOaksAideRewardItemName:: ds ITEM_NAME_LENGTH

NEXTU
wElevatorWarpMaps:: ds 11 * 2

NEXTU
; List of bag items that has been filtered to a certain type of items,
; such as drinks or fossils.
wFilteredBagItems:: ds 4

NEXTU
; Saved copy of OAM for the first frame of the animation to make it easy to
; flip back from the second frame.
wMonPartySpritesSavedOAM:: ds OBJ_SIZE * 4 * PARTY_LENGTH

NEXTU
wTrainerCardBlkPacket:: ds $40

NEXTU
wHallOfFame:: ds HOF_TEAM

NEXTU
wNPCMovementDirections:: ds 180

NEXTU
wDexRatingNumMonsSeen:: dw ; GX 11.4 e: words (big-endian), the counts reach 296
wDexRatingNumMonsOwned:: dw
wDexRatingText:: db

NEXTU
; If a random number greater than this value is generated, then the player is
; allowed to have three 7 symbols or bar symbols line up.
; So, this value is actually the chance of NOT entering that mode.
; If the slot is lucky, it equals 250, giving a 5/256 (~2%) chance.
; Otherwise, it equals 253, giving a 2/256 (~0.8%) chance.
wSlotMachineSevenAndBarModeChance:: db
	ds 2
; ROM back to return to when the player is done with the slot machine
wSlotMachineSavedROMBank:: db
	ds 166
wLuckySlotHiddenEventIndex:: db

NEXTU
; values between 0-6. Shake screen horizontally, shake screen vertically, blink Pokemon...
wAnimationType:: db
	ds 29
wAnimPalette:: db

NEXTU
	ds 60
; temporary buffer when swapping party mon data
wSwitchPartyMonTempBuffer:: ds PARTYMON_STRUCT_LENGTH

NEXTU
	ds 120
; this is the end of the joypad states
; the list starts above this address and extends downwards in memory until here
; overloaded with below labels
wSimulatedJoypadStatesEnd::

NEXTU
wUnusedFlag::
wBoostExpByExpAll:: db

	ds 59

wNPCMovementDirections2:: ds 10
; used in Pallet Town scripted movement
wNumStepsToTake:: db

	ds 48

wRLEByteCount:: db

wParentMenuItem::
; 0 = not added
; 1 = added
wAddedToParty::
; 1 flag for each party member indicating whether it can evolve
; The purpose of these flags is to track which mons levelled up during the
; current battle at the end of the battle when evolution occurs.
; Other methods of evolution simply set it by calling TryEvolvingMon.
wMiscBattleData::
wCanEvolveFlags:: db

wForceEvolution:: db

; if [wAILayer2Encouragement] != 1, the second AI layer is not applied
wAILayer2Encouragement:: db

	ds 1

; current HP of player and enemy substitutes
wPlayerSubstituteHP:: db
wEnemySubstituteHP:: db

; used for TestBattle (unused in non-debug builds)
wTestBattlePlayerSelectedMove:: db

	ds 1

; 0=regular, 1=mimic, 2=above message box (relearn, heal pp..)
wMoveMenuType:: db

wPlayerSelectedMove:: db
wEnemySelectedMove:: db

wLinkBattleRandomNumberListIndex:: db

; number of times remaining that AI action can occur
wAICount:: db

	ds 2

wEnemyMoveListIndex:: db

; The enemy mon's HP when it was switched in or when the current player mon
; was switched in, which was more recent.
; It's used to determine the message to print when switching out the player mon.
wLastSwitchInEnemyMonHP:: dw

; total amount of money made using Pay Day during the current battle
wTotalPayDayMoney:: ds 3

wSafariEscapeFactor:: db
wSafariBaitFactor:: db

	ds 1

wTransformedEnemyMonOriginalDVs:: dw

wMonIsDisobedient:: db

wPlayerDisabledMoveNumber:: db
wEnemyDisabledMoveNumber:: db

; When running in the scope of HandlePlayerMonFainted, it equals 1.
; When running in the scope of HandleEnemyMonFainted, it equals 0.
wInHandlePlayerMonFainted:: db

wPlayerUsedMove:: db
wEnemyUsedMove:: db

wEnemyMonMinimized:: db

wMoveDidntMiss:: db

; flags that indicate which party members have fought the current enemy mon
wPartyFoughtCurrentEnemyFlags:: flag_array PARTY_LENGTH

; Whether the low health alarm has been disabled due to the player winning the
; battle.
wLowHealthAlarmDisabled:: db

wPlayerMonMinimized:: db

; Sp. Def of both battle mons (special split, see engine/battle/special_split.asm).
; Not stored in the party structs: always derived from the Special DV / stat exp.
wBattleMonSpDef:: dw
wEnemyMonSpDef:: dw
wPlayerMonUnmodifiedSpDef:: dw
wEnemyMonUnmodifiedSpDef:: dw
; Sp. Def of wLoadedMon, for the status screen and the level-up stats box
wLoadedMonSpDef:: dw

; The nature byte (NATURE_MASK + BIT_NATURE_V4, as in MON_NATURE) of the enemy battle mon:
; set by PickEnemyMonDVsAndNature, copied into a caught Pokémon. In the padding of this union
; member, so it is cleared at battle start; _GivePokemon (a gift for a full party) also
; sets it outside a battle, see docs/natures.md, "Struct, save version 4".
wEnemyMonNature:: db

; GiveExpForEnemyMon / ExpShareGiveExp (engine/battle/experience.asm): the party mons that fought,
; kept across the GainExperience passes (GainEVs skips them in the EXP. ALL item's second pass).
; Not in wBuffer: a move prompt (TwoOptionMenu_SaveScreenTiles) overwrites wBuffer + 0..29.
wExpAllFighters:: db
; ExpShareGiveExp: the party slot being served, cleared at battle start with the rest
wExpShareSlot:: db

UNION
; the amount of damage accumulated by the enemy while biding
wEnemyBideAccumulatedDamage:: dw
NEXTU
; number of hits by enemy in attacks like Double Slap, etc.
wEnemyNumHits:: db
ENDU

; GX Mega Evolution (engine/battle/mega_evolution.asm), cleared at battle start
wPlayerMegaChoice:: db ; MEGA_* chosen in the FIGHT menu (START), 0: none
wPlayerMegaForm:: db ; MEGA_* of the player's mega, 0: none
wPlayerMegaSlot:: db ; its party slot + 1
wEnemyMegaForm:: db ; MEGA_* of the enemy's mega, 0: none
wEnemyMegaSlot:: db ; its party slot + 1
wMegaFlags:: db ; BIT_*_MEGA_USED
wMegaTemp:: dw ; (base Sp. Def, then the Sp. Def computed)
wMiscBattleDataEnd::
ENDU

; This union spans 39 bytes.
UNION
wInGameTradeGiveMonSpecies:: db
wInGameTradeTextPointerTablePointer:: dw
wInGameTradeTextPointerTableIndex:: db
wInGameTradeGiveMonName:: ds NAME_LENGTH
wInGameTradeReceiveMonName:: ds NAME_LENGTH
wInGameTradeMonNick:: ds NAME_LENGTH
wInGameTradeReceiveMonSpecies:: db

NEXTU
wPlayerMonUnmodifiedLevel:: db
wPlayerMonUnmodifiedMaxHP:: dw
wPlayerMonUnmodifiedAttack:: dw
wPlayerMonUnmodifiedDefense:: dw
wPlayerMonUnmodifiedSpeed:: dw
wPlayerMonUnmodifiedSpecial:: dw

; stat modifiers for the player's current pokemon
; value can range from 1 - 13 ($1 to $D)
; 7 is normal
wPlayerMonStatMods::
wPlayerMonAttackMod:: db
wPlayerMonDefenseMod:: db
wPlayerMonSpeedMod:: db
wPlayerMonSpecialMod:: db
wPlayerMonAccuracyMod:: db
wPlayerMonEvasionMod:: db
wPlayerMonSpDefMod:: db
	ds 1
wPlayerMonStatModsEnd::

	ds 1

wEnemyMonUnmodifiedLevel:: db
wEnemyMonUnmodifiedMaxHP:: dw
wEnemyMonUnmodifiedAttack:: dw
wEnemyMonUnmodifiedDefense:: dw
wEnemyMonUnmodifiedSpeed:: dw
wEnemyMonUnmodifiedSpecial:: dw

; stat modifiers for the enemy's current pokemon
; value can range from 1 - 13 ($1 to $D)
; 7 is normal
wEnemyMonStatMods::
wEnemyMonAttackMod:: db
wEnemyMonDefenseMod:: db
wEnemyMonSpeedMod:: db
wEnemyMonSpecialMod:: db
wEnemyMonAccuracyMod:: db
wEnemyMonEvasionMod:: db
wEnemyMonSpDefMod:: db
	ds 1
wEnemyMonStatModsEnd::

NEXTU
	ds 30
wEngagedTrainerClass:: db
wEngagedTrainerSet:: db
ENDU

wNPCMovementDirections2Index::
wUnusedLinkMenuByte::
; number of items in wFilteredBagItems list
wFilteredBagItemsCount:: db

; the next simulated joypad state is at wSimulatedJoypadStatesEnd plus this value minus 1
; 0 if the joypad state is not being simulated
wSimulatedJoypadStatesIndex:: db
; written to but nothing ever reads it
wUnusedSimulatedJoypadStatesMask:: db
; written to but nothing ever reads it
wUnusedOverrideSimulatedJoypadStatesIndex:: db
; mask indicating which real button presses can override simulated ones
; XXX is it ever not 0?
wOverrideSimulatedJoypadStatesMask:: db

; This union spans 30 bytes.
UNION
wTradedPlayerMonSpecies:: db
wTradedEnemyMonSpecies:: db
	ds 2
wTradedPlayerMonOT:: ds NAME_LENGTH
wTradedPlayerMonOTID:: dw
wTradedEnemyMonOT:: ds NAME_LENGTH
wTradedEnemyMonOTID:: dw

NEXTU
wTradingWhichPlayerMon:: db
wTradingWhichEnemyMon:: db
wNameOfPlayerMonToBeTraded:: ds NAME_LENGTH

NEXTU
; one byte for each falling object
wFallingObjectsMovementData:: ds 20

NEXTU
; array of the number of mons in each box
wBoxMonCounts:: ds NUM_BOXES

NEXTU
wPriceTemp:: ds 3 ; BCD

NEXTU
; the current mon's field moves
wFieldMoves:: ds NUM_MOVES
wNumFieldMoves:: db
wFieldMovesLeftmostXCoord:: db
wLastFieldMoveID:: db ; unused

NEXTU
wBoxNumString:: ds 3

NEXTU
; 0 = upper half (Y < 9)
; 1 = lower half (Y >= 9)
wBattleTransitionCircleScreenQuadrantY:: db
wBattleTransitionCircleScreenQuadrantX:: db

NEXTU
; after 1 row/column has been copied, the offset to the next one to copy from
wBattleTransitionCopyTilesOffset:: dw

NEXTU
; counts down from 7 so that every time 7 more tiles of the spiral have been
; placed, the tile map buffer is copied to VRAM so that progress is visible
wInwardSpiralUpdateScreenCounter:: db
	ds 9
; 0 = outward, 1 = inward
wBattleTransitionSpiralDirection:: db

NEXTU
; multiplied by 16 to get the number of times to go right by 2 pixels
wSSAnneSmokeDriftAmount:: db
; 0 = left half (X < 10)
; 1 = right half (X >= 10)
wSSAnneSmokeX:: db

NEXTU
wHoFMonSpecies::
wHoFTeamIndex:: db
wHoFPartyMonIndex:: db
wHoFMonLevel:: db
; 0 = mon, 1 = player
wHoFMonOrPlayer:: db
wHoFTeamIndex2:: db
wHoFTeamNo:: db

NEXTU
wRivalStarterTemp:: db
wRivalStarterBallSpriteIndex:: db

NEXTU
wFlyAnimUsingCoordList:: db
; $ff sentinel values at each end
wFlyLocationsList:: ds NUM_CITY_MAPS + 2

NEXTU
wWhichTownMapLocation:: db
wFlyAnimCounter:: db
wFlyAnimBirdSpriteImageIndex:: db

NEXTU
	ds 1
; difference in X between the next ball and the current one
wHUDPokeballGfxOffsetX:: db
wHUDGraphicsTiles::
wHUDUnusedTopTile:: db
wHUDCornerTile:: db
wHUDTriangleTile:: db
wHUDGraphicsTilesEnd::

NEXTU
; the level of the mon at the time it entered day care
wDayCareStartLevel:: db
wDayCareNumLevelsGrown:: db
wDayCareTotalCost:: dw ; BCD
wDayCarePerLevelCost:: dw ; BCD (always $100)

NEXTU
; which wheel the player is trying to stop
; 0 = none, 1 = wheel 1, 2 = wheel 2, 3 or greater = wheel 3
wStoppingWhichSlotMachineWheel:: db
wSlotMachineWheel1Offset:: db
wSlotMachineWheel2Offset:: db
wSlotMachineWheel3Offset:: db
; the OAM tile number of the upper left corner of the winning symbol minus 2
wSlotMachineWinningSymbol::
wSlotMachineWheel1BottomTile:: db
wSlotMachineWheel1MiddleTile:: db
wSlotMachineWheel1TopTile:: db
wSlotMachineWheel2BottomTile:: db
wSlotMachineWheel2MiddleTile:: db
wSlotMachineWheel2TopTile:: db
wSlotMachineWheel3BottomTile:: db
wSlotMachineWheel3MiddleTile:: db
wSlotMachineWheel3TopTile:: db
wPayoutCoins:: dw
; These flags are set randomly and control when the wheels stop.
; bit 6: allow the player to win in general
; bit 7: allow the player to win with 7 or bar (plus the effect of bit 6)
wSlotMachineFlags:: db
; wheel 1 can "slip" while this is non-zero
wSlotMachineWheel1SlipCounter:: db
; wheel 2 can "slip" while this is non-zero
wSlotMachineWheel2SlipCounter:: db
; The remaining number of times wheel 3 will roll down a symbol until a match is
; found, when winning is enabled. It's initialized to 4 each bet.
wSlotMachineRerollCounter:: db
; how many coins the player bet on the slot machine (1 to 3)
wSlotMachineBet:: db

NEXTU
wCanPlaySlots:: db
	ds 8
; temporary variable used to add payout amount to the player's coins
wTempCoins1:: dw
	ds 2
; temporary variable used to subtract the bet amount from the player's coins
wTempCoins2:: dw

NEXTU
wHiddenEventFunctionArgument:: db
wHiddenEventFunctionRomBank:: db
wHiddenEventIndex:: db
wHiddenEventY:: db
wHiddenItemOrCoinsIndex::
wHiddenEventX:: db

NEXTU
wPlayerSpinInPlaceAnimFrameDelay:: db
wPlayerSpinInPlaceAnimFrameDelayDelta:: db
wPlayerSpinInPlaceAnimFrameDelayEndValue:: db
wPlayerSpinInPlaceAnimSoundID:: db
	ds 6
	db ; temporary space used when wFacingDirectionList is rotated
; used when spinning the player's sprite
wFacingDirectionList:: ds 4
	ds 3
wSavedPlayerScreenY:: db
wSavedPlayerFacingDirection:: db

NEXTU
wPlayerSpinWhileMovingUpOrDownAnimDeltaY:: db
wPlayerSpinWhileMovingUpOrDownAnimMaxY:: db
wPlayerSpinWhileMovingUpOrDownAnimFrameDelay:: db

NEXTU
wTrainerSpriteOffset:: db
wTrainerEngageDistance:: db
wTrainerFacingDirection:: db
wTrainerScreenY:: db
wTrainerScreenX:: db

NEXTU
wTrainerInfoTextBoxWidthPlus1:: db
wTrainerInfoTextBoxWidth:: db
wTrainerInfoTextBoxNextRowOffset:: db

NEXTU
wOptionsTextSpeedCursorX:: db
wOptionsBattleAnimCursorX:: db
wOptionsBattleStyleCursorX:: db
wOptionsCancelCursorX:: db
; 0 = page 1, 1 = page 2, 2 = page 3, 3 = page 4
wOptionsPage:: db

NEXTU
; page 2 reuses the same cursor bytes
wOptionsBikeMusicCursorX:: db
wOptionsSurfMusicCursorX:: db
wOptionsSpriteStyleCursorX:: db

NEXTU
; and so does page 3
wOptionsPaletteStyleCursorX:: db
wOptionsBattleRulesCursorX:: db
wOptionsExpShareCursorX:: db

NEXTU
; and page 4 (two rows)
wOptionsOverworldFpsCursorX:: db
wOptionsFollowerCursorX:: db

NEXTU
; tile ID of the badge number being drawn
wBadgeNumberTile:: db
; first tile ID of the name being drawn
wBadgeNameTile:: db
; a list of the first tile IDs of each badge or face (depending on whether the
; badge is owned) to be drawn on the trainer screen
; the byte after the list gets read when shifting back one byte
wBadgeOrFaceTiles:: ds NUM_BADGES + 1
	ds 1
; temporary list created when displaying the badges on the trainer screen
; one byte for each badge; 0 = not obtained, 1 = obtained
wTempObtainedBadgesBooleans:: ds NUM_BADGES

NEXTU
wUnusedCreditsByte:: db
; the number of credits mons that have been displayed so far
wNumCreditsMonsDisplayed:: db

NEXTU
	ds 1
	db ; temporary space used when wJigglypuffFacingDirections is rotated
wJigglypuffFacingDirections:: ds 4

NEXTU
	ds 16
; $3d = tree tile, $52 = grass tile
wCutTile:: db
	ds 2
; 0 = cut animation, 1 = boulder dust animation
wWhichAnimationOffsets:: db

NEXTU
	ds 18
; the index of the sprite the emotion bubble is to be displayed above
wEmotionBubbleSpriteIndex:: db
wWhichEmotionBubble:: db

NEXTU
wChangeBoxSavedMapTextPointer:: dw

NEXTU
wSavedY::
wTempSCX::
; which entry from TradeMons to select
wWhichTrade::
wDexMaxSeenMon::
wPPRestoreItem::
wWereAnyMonsAsleep::
wNumShakes::
wWhichBadge::
wTitleMonSpecies::
wPlayerCharacterOAMTile::
; the number of small stars OAM entries to move down
wMoveDownSmallStarsOAMCount::
wChargeMoveNum::
wCoordIndex::
wSwappedMenuItem::
; 0 = no bite
; 1 = bite
; 2 = no fish on map
wRodResponse::
	db
; GX 11.4 e: the Pokédex list keeps its highest seen number and its scroll offset as words (wDexMaxSeenMon and wListScrollOffset are the
; low bytes). The two bytes are only live while the Pokédex runs, as wDexMaxSeenMon is; the other members of this union (map, badge,
; credits and options screens) are not.
wDexMaxSeenHi:: db
wDexScrollOffsetHi:: db
ENDU

; 0 = neither
; 1 = warp pad
; 2 = hole
wStandingOnWarpPadOrHole::
wOAMBaseTile::
wGymTrashCanIndex:: db

wSymmetricSpriteOAMAttributes:: db

wMonPartySpriteSpecies:: db

; in the trade animation, the mon that leaves the left gameboy
wLeftGBMonSpecies:: db

; in the trade animation, the mon that leaves the right gameboy
wRightGBMonSpecies:: db

wMiscFlags:: db

; This has overlapping related uses.
; When the player tries to use an item or use certain field moves, 0 is stored
; when the attempt fails and 1 is stored when the attempt succeeds.
; In addition, some items store 2 for certain types of failures, but this
; cannot happen in battle.
; In battle, a non-zero value indicates the player has taken their turn using
; something other than a move (e.g. using an item or switching pokemon).
; So, when an item is successfully used in battle, this value becomes non-zero
; and the player is not allowed to make a move and the two uses are compatible.
wActionResultOrTookBattleTurn:: db

; Set buttons are ignored.
wJoyIgnore:: db

; size of downscaled mon pic used in pokeball entering/exiting animation
; $00 = 5×5
; $01 = 3×3
wDownscaledMonSize::
; FormatMovesString stores the number of moves minus one here
wNumMovesMinusOne:: db

; This union spans 20 bytes.
UNION
; storage buffer for various name strings
wNameBuffer:: ds NAME_BUFFER_LENGTH

NEXTU
; data copied from Moves for one move
wMoveData:: ds MOVE_LENGTH
wPPUpCountAndMaxPP:: db

NEXTU
; amount of money made from one use of Pay Day
wPayDayMoney:: ds 3

NEXTU
; evolution data for one mon
wEvoDataBuffer:: ds NUM_EVOS_IN_BUFFER * 4 + 1 ; enough for Eevee's three 4-byte evolutions and 0 terminator
wEvoDataBufferEnd::

NEXTU
wBattleMenuCurrentPP:: db
	ds 3
wStatusScreenCurrentPP:: db
	ds 6
; list of normal max PP (without PP up) values
wNormalMaxPPList:: ds NUM_MOVES
ENDU

; This union spans 360 bytes.
UNION
; second buffer for temporarily saving and restoring current screen's tiles (e.g. if menus are drawn on top)
wTileMapBackup2:: ds SCREEN_AREA
NEXTU
; buffer for transferring the random number list generated by the other gameboy
wSerialOtherGameboyRandomNumberListBlock:: ds $11
ENDU

; This union spans 30 bytes.
UNION
; Temporary storage area
wBuffer:: ds 30

NEXTU
wEvoOldSpecies:: db
wEvoNewSpecies:: db
wEvoMonTileOffset:: db
wEvoCancelled:: db
; the sparkles of the evolution screen (B8.7)
wEvoFrame:: db ; position of the first sparkle on its path, 0-47
wEvoRings:: db ; sparkle pairs on screen, 1-6 (one more every 8 frames)
wEvoSparkleOut:: db ; 0 = the sparkles gather into the Pokémon, 1 = they burst out
wEvoCenterX:: db ; where they spiral, as an OAM position of an 8x8 sprite
wEvoCenterY:: db

NEXTU
wNamingScreenNameLength:: db
; non-zero when the player has chosen to submit the name
wNamingScreenSubmitName:: db
; 0 = upper case
; 1 = lower case
wAlphabetCase:: db
	ds 1
wNamingScreenLetter:: db

NEXTU
wChangeMonPicEnemyTurnSpecies:: db
wChangeMonPicPlayerTurnSpecies:: db

NEXTU
wHPBarMaxHP:: dw
wHPBarOldHP:: dw
wHPBarNewHP:: dw
wHPBarDelta:: db
wHPBarTempHP:: dw
	ds 11
wHPBarHPDifference:: dw

NEXTU
; lower nybble is x, upper nybble is y
wTownMapCoords::
; whether WriteMonMoves is being used to make a mon learn moves from day care
; non-zero if so
wLearningMovesFromDayCare::
	db

	ds 27

; the item that the AI used
wAIItem:: db
wUsedItemOnWhichPokemon:: db
ENDU

; sound ID during battle animations
wAnimSoundID:: db

; used as a storage value for the bank to return to after a BankswitchHome (bankswitch in homebank)
wBankswitchHomeSavedROMBank:: db

; used as a temp storage value for the bank to switch to
wBankswitchHomeTemp:: db

; 0 = nothing bought or sold in pokemart
; 1 = bought or sold something in pokemart
; this value is not used for anything
wBoughtOrSoldItemInMart:: db

; $00 - win
; $01 - lose
; $02 - draw
wBattleResult:: db

; bit 0: if set, prevents DisplayTextID from automatically drawing a text box
wAutoTextBoxDrawingControl:: db

; used in some overworld scripts to vary scripted movement
wSavedCoordIndex::
wOakWalkedToPlayer::
wNextSafariZoneGateScript:: db

; used in CheckForTilePairCollisions2 to store the tile the player is on
wTilePlayerStandingOn:: db

wNPCNumScriptedSteps:: db

; which script function within the pointer table indicated by
; wNPCMovementScriptPointerTableNum
wNPCMovementScriptFunctionNum:: db

; bit 0: set when printing a text predef so that DisplayTextID doesn't switch
;        to the current map's bank
wTextPredefFlag:: db

wPredefParentBank:: db

wSpriteIndex:: db

; movement byte 2 of current sprite
wCurSpriteMovement2:: db

; sprite offset of sprite being controlled by NPC movement script
wNPCMovementScriptSpriteOffset:: db

wScriptedNPCWalkCounter:: db

; always 0 since full CGB support was not implemented
wOnCGB:: db

; if running on SGB, it's 1, else it's 0
wOnSGB:: db

wDefaultPaletteCommand:: db

UNION
wPlayerHPBarColor:: dw

NEXTU
; species of the mon whose palette is used for the whole screen
wWholeScreenPaletteMonSpecies:: db

wEnemyHPBarColor:: db
ENDU

; 0: green
; 1: yellow
; 2: red
wPartyMenuHPBarColors:: ds PARTY_LENGTH

wStatusScreenHPBarColor:: db

wPartyMenuHPBarColorsPad:: ds 2 ; read by the 9-row loop of color.asm: wPartyMenuHPBarColors (6), wStatusScreenHPBarColor, these 2

wCopyingSGBTileData::
wWhichPartyMenuHPBar::
wPalPacket::
	db

; This union spans 49 bytes.
UNION
wPartyMenuBlkPacket:: ds $30

NEXTU
	ds 29
; storage buffer for various strings
wStringBuffer:: ds NAME_BUFFER_LENGTH

NEXTU
	ds 29
; the total amount of exp a mon gained
wExpAmountGained:: dw
wGainBoostedExp:: db
ENDU

; GX: wItemList holds 24 items (MAX_ITEM_LIST_LENGTH: the 21 mints and the 3 items of one clerk) and shares the 28 bytes of the Gym statue text (the names
; are copied when the Gym map loads, and in Viridian every frame of the map script; no wItemList user
; (marts, elevators, badge house) exists in a Gym, a list put in a Gym would garble the statue text); the 16 bytes that
; wItemList used to take stay unused here, so that no later address moves.
UNION
wGymCityName:: ds GYM_CITY_LENGTH

wGymLeaderName:: ds NAME_LENGTH
NEXTU
wItemList:: ds MAX_ITEM_LIST_LENGTH
ENDU

; GX (B8.6): non-zero when the partner of the Cable Club exchange sent a valid GX side channel (a GX v4
; build), 0 otherwise: 1 = LINK_PARTNER_GX, 2 = LINK_PARTNER_MODERN (10.0 I2: its extension block carries a data level of 1, so
; both Game Boys use the modern types and base Speed in a link battle, docs/link-protocol.md). Cleared by EncodeLinkParty,
; set by DecodeLinkParties; _AddEnemyMonToPlayerParty keeps the received happiness byte for any non-zero value. Not saved. Outside the union: the trade menus
; run between the exchange and the trade and reuse the union that holds the side channel.
wLinkGXPartner:: db
; GX (8.0): the last move ID both builds of the Cable Club exchange know: min(ours, the partner's), from its
; extension block, else LINK_OLD_LAST_MOVE. Set by EncodeLinkParty / DecodeLinkParties. A Pokémon with a move
; above it is not traded and blocks a link battle; Metronome picks no move above it in a link battle. Not saved.
wLinkSharedLastMove:: db
; GX (Batch 9, docs/batch9-plan.md "WRAM"): the 14 bytes 8.0 left free here, all declared by B9.3 (11 named, 3
; free) so that the later steps of the batch never edit this file. Not saved; each step clears its own bytes
; where the plan says.
wBattleMonItem:: db      ; B9.5: the held item of the player's active Pokémon (0 = none)
wEnemyMonItem:: db       ; B9.5: the enemy's; for a wild Pokémon the only copy, which goes into it when caught
wPlayerAbility:: db      ; B9.8: the effective ability of the player's active Pokémon, 0 when abilities are off
wEnemyAbility:: db       ; B9.8: the enemy's
; Bit allocation (the BIT_BATTLE_* constants of constants/battle_constants.asm; the later steps take new bytes, never these bits):
;   wBattleGXFlags  0-1 TORCHE (B9.8), 2-3 DELESTAGE (B9.10), 4 PIECE RUNE (B9.5), 5-7 entry waits and failure text (B9.8): FULL
;   wBattleGXFlags2 0-3 the berry each side ate (B9.8), 4-5 side has loaded a move (ANALYSTE, B9.10), 6 COLERIQUE (B9.10), 7 free
;   (B9.13's "arrived" bits move to wBattleGXFlags3 and B9.14's to wBattleGXFlags4, declared by their steps right after wBattleWeather)
wBattleGXFlags:: db      ; B9.5 / B9.8 / B9.10: Flash Fire, Unburden (each side), Amulet Coin, entry waits, failure text: no bit left
wBattleGXFlags2:: db     ; B9.8 / B9.10: the berry each side ate (Harvest, bits 0-3), moved this turn (4-5), critical hit taken (6); bit 7 free
wLinkSharedLastItem:: db ; B9.9: the last item ID both cable partners know (0: a partner older than 9.0)
wCaptureBall:: db        ; B9.7: the ball ItemUseBall threw; wCurItem does not survive until GetNewMonBall (a union with wCurPartySpecies), which uses it up
wBattleWeather:: db      ; B9.13 (docs/batch9-abilities-complete.md): the weather, its turns; cleared at battle start
wBattleGXFlags3:: db     ; B9.13: bit 0-1 the side's Pokémon came in after the start of the turn (weather); cleared at battle start
wBattleGXFlags4:: db     ; B9.14: bounce in progress, GAZ INHIBIT. announced (each side); 13c: RUMINANT ate / armed (bits 3-6); cleared at battle start

wListPointer:: dw

; Lot 11.2: the two bytes that held a name pointer nobody read (its three writers are gone). The party record of the
; trainer Pokémon being added (ReadTrainer, docs/trainers.md): its nature byte (bit 7 = BIT_NATURE_STAGED set when it has one, 0: none, the hash
; applies) and its held item (0: none). Read by FindBossNature and GetNewMonItem inside AddPartyMon, cleared at the end.
wTrainerMonNature:: db
wTrainerMonItem:: db

wItemPrices:: dw

wCurPartySpecies::
wCurItem::
wCurListMenuItem::
	db

; which pokemon you selected
wWhichPokemon:: db

; if non-zero, then print item prices when displaying lists
wPrintItemPrices:: db

; type of HP bar
; $00 = enemy HUD in battle
; $01 = player HUD in battle / status screen
; $02 = party menu
wHPBarType::
; ID used by DisplayListMenuID
wListMenuID:: db

; if non-zero, RemovePokemon will remove the mon from the current box,
; else it will remove the mon from the party
wRemoveMonFromBox::
; 0 = move from box to party
; 1 = move from party to box
; 2 = move from daycare to party
; 3 = move from party to daycare
wMoveMonType:: db

wItemQuantity:: db

wMaxItemQuantity:: db

; LoadMonData copies mon data here
wLoadedMon:: party_struct wLoadedMon

; bit 0: The space in VRAM that is used to store walk animation tile patterns
;        for the player and NPCs is in use for font tile patterns.
;        This means that NPC movement must be disabled.
; The other bits are unused.
wFontLoaded:: db

; walk animation counter
wWalkCounter:: db

; background tile number in front of the player (either 1 or 2 steps ahead)
wTileInFrontOfPlayer:: db

; The desired fade counter reload value is stored here prior to calling
; PlaySound in order to cause the current music to fade out before the new
; music begins playing. Storing 0 causes no fade out to occur and the new music
; to begin immediately.
; This variable has another use related to fade-out, as well. PlaySound stores
; the sound ID of the music that should be played after the fade-out is finished
; in this variable. FadeOutAudio checks if it's non-zero every V-Blank and
; fades out the current audio if it is. Once it has finished fading out the
; audio, it zeroes this variable and starts playing the sound ID stored in it.
wAudioFadeOutControl:: db

wAudioFadeOutCounterReloadValue:: db

wAudioFadeOutCounter:: db

; This is used to determine whether the default music is already playing when
; attempting to play the default music (in order to avoid restarting the same
; music) and whether the music has already been stopped when attempting to
; fade out the current music (so that the new music can be begin immediately
; instead of waiting).
; It sometimes contains the sound ID of the last music played, but it may also
; contain $ff (if the music has been stopped) or 0 (because some routines zero
; it in order to prevent assumptions from being made about the current state of
; the music).
wLastMusicSoundID:: db

; $00 = causes sprites to be hidden and the value to change to $ff
; $01 = enabled
; $ff = disabled
; other values aren't used
wUpdateSpritesEnabled:: db

wEnemyMoveNum:: db
wEnemyMoveEffect:: db
wEnemyMovePower:: db
wEnemyMoveType:: db
wEnemyMoveAccuracy:: db
wEnemyMoveMaxPP:: db
wPlayerMoveNum:: db
wPlayerMoveEffect:: db
wPlayerMovePower:: db
wPlayerMoveType:: db
wPlayerMoveAccuracy:: db
wPlayerMoveMaxPP:: db

wEnemyMonSpecies2:: db
wBattleMonSpecies2:: db

wEnemyMonNick:: ds NAME_LENGTH

wEnemyMon:: battle_struct wEnemyMon

wEnemyMonBaseStats:: ds NUM_STATS
wEnemyMonActualCatchRate:: db
wEnemyMonBaseExp:: db

wBattleMonNick:: ds NAME_LENGTH
wBattleMon:: battle_struct wBattleMon

; the trainer class (1-254), 0 in a wild battle. Lot 11.2: set by whoever requests the battle (set_opponent_trainer,
; InitBattleEnemyParameters), together with wCurOpponent = OPPONENT_TRAINER; InitWildBattle clears it.
wTrainerClass:: db

wTrainerPicPointer:: dw

UNION
wTempMoveNameBuffer:: ds MOVE_NAME_LENGTH
NEXTU
; The name of the mon that is learning a move.
wLearnMoveMonName:: ds NAME_LENGTH
ENDU

; money received after battle = base money × level of last enemy mon
wTrainerBaseMoney:: dw ; BCD

wToggleableObjectCounter:: db

; 13 bytes for the letters of the opposing trainer
; the name is terminated with $50 with possible
; unused trailing letters
wTrainerName:: ds 13

; lost battle, this is -1
; no battle, this is 0
; wild battle, this is 1
; trainer battle, this is 2
wIsInBattle:: db

; flags that indicate which party members should be be given exp when GainExperience is called
wPartyGainExpFlags:: flag_array PARTY_LENGTH

; in a wild (or static) battle, this is the species of pokemon (the low byte; 11.4 adds wCurOpponentHi)
; in a trainer battle, this is OPPONENT_TRAINER and the class is in wTrainerClass
; (before 11.2 it was the class + OPP_ID_OFFSET, a species-like id)
wCurOpponent:: db

; in normal battle, this is 0
; in old man battle, this is 1
; in safari battle, this is 2
wBattleType:: db

; bits 0-6: Effectiveness
   ;  $0 = immune
   ;  $5 = not very effective
   ;  $a = neutral
   ; $14 = super-effective
; bit 7: STAB
wDamageMultipliers:: db

; which entry in LoneAttacks to use
; it's actually the same thing as ^
wLoneAttackNo::
wGymLeaderNo:: db
; which instance of [youngster, lass, etc] is this?
wTrainerNo:: db

; $00 = normal attack
; $01 = critical hit
; $02 = successful OHKO
; $ff = failed OHKO
wCriticalHitOrOHKO:: db

wMoveMissed:: db

wBattleStatusData::
; always 0
wPlayerStatsToDouble:: db
; always 0
wPlayerStatsToHalve:: db

wPlayerBattleStatus1:: db
wPlayerBattleStatus2:: db
wPlayerBattleStatus3:: db

; always 0
wEnemyStatsToDouble:: db
; always 0
wEnemyStatsToHalve:: db

wEnemyBattleStatus1:: db
wEnemyBattleStatus2:: db
wEnemyBattleStatus3:: db

; when the player is attacking multiple times, the number of attacks left
wPlayerNumAttacksLeft:: db

wPlayerConfusedCounter:: db

wPlayerToxicCounter:: db

; high nibble: which move is disabled (1-4)
; low nibble: disable turns left
wPlayerDisabledMove:: db

	ds 1

; when the enemy is attacking multiple times, the number of attacks left
wEnemyNumAttacksLeft:: db

wEnemyConfusedCounter:: db

wEnemyToxicCounter:: db

; high nibble: which move is disabled (1-4)
; low nibble: disable turns left
wEnemyDisabledMove:: db

	ds 1

UNION
; the amount of damage accumulated by the player while biding
wPlayerBideAccumulatedDamage:: dw
NEXTU
; number of hits by player in attacks like Double Slap, etc.
wPlayerNumHits:: db
NEXTU
wUnknownSerialCounter2:: dw
ENDU

	ds 2
wBattleStatusDataEnd::

; non-zero when an item or move that allows escape from battle was used
wEscapedFromBattle:: db

UNION
wAmountMoneyWon:: ds 3 ; BCD
NEXTU
wObjectToHide:: db
wObjectToShow:: db
ENDU

; the map you will start at when the debug bit is set
wDefaultMap::
wMenuItemOffset::
; ID number of the current battle animation
wAnimationID:: db

wNamingScreenType::
wPartyMenuTypeOrMessageID::
; temporary storage for the number of tiles in a tileset
wTempTilesetNumTiles:: db

; used by the pokemart code to save the existing value of wListScrollOffset
; so that it can be restored when the player is done with the pokemart NPC
wSavedListScrollOffset:: db

	ds 2

; base coordinates of frame block
wBaseCoordX:: db
wBaseCoordY:: db

; low health alarm counter/enable
; high bit = enable, others = timer to cycle frequencies
wLowHealthAlarmOrig:: db

; counts how many tiles of the current frame block have been drawn
wFBTileCounter:: db

wMovingBGTilesCounter2:: db

; duration of each frame of the current subanimation in terms of screen refreshes
wSubAnimFrameDelay:: db
; counts the number of subentries left in the current subanimation
wSubAnimCounter:: db

; 1 = no save file or save file is corrupted
; 2 = save file exists and no corruption has been detected
wSaveFileStatus:: db

; number of tiles in current battle animation frame block
wNumFBTiles:: db

; This union spans 2 bytes.
UNION
wSpiralBallsBaseY:: db
wSpiralBallsBaseX:: db

NEXTU
; bits 0-6: index into FallingObjects_DeltaXs array (0 - 8)
; bit 7: direction; 0 = right, 1 = left
wFallingObjectMovementByte:: db
wNumFallingObjects:: db

NEXTU
wFlashScreenLongCounter::
wNumShootingBalls::
; $01 if mon is moving from left gameboy to right gameboy; $00 if vice versa
wTradedMonMovingRight::
wOptionsInitialized::
wNewSlotMachineBallTile::
; how much to add to the X/Y coord
wCoordAdjustmentAmount::
wUnusedWaterDropletsByte::
	db

wSlideMonDelay::
; generic counter variable for various animations
wAnimCounter::
; controls what transformations are applied to the subanimation
; 01: flip horizontally and vertically
; 02: flip horizontally and translate downwards 40 pixels
; 03: translate base coordinates of frame blocks, but don't change their internal coordinates or flip their tiles
; 04: reverse the subanimation
wSubAnimTransform::
	db
ENDU

wEndBattleWinTextPointer:: dw
wEndBattleLoseTextPointer:: dw
	ds 2
wEndBattleTextRomBank:: db

	ds 1

; the address _of the address_ of the current subanimation entry
wSubAnimAddrPtr:: dw

UNION
; the address of the current subentry of the current subanimation
wSubAnimSubEntryAddr:: dw
NEXTU
; If non-zero, the allow matches flag is always set.
; There is a 1/256 (~0.4%) chance that this value will be set to 60, which is
; the only way it can increase. Winning certain payout amounts will decrement it
; or zero it.
wSlotMachineAllowMatchesCounter:: db
ENDU

	ds 2

wOutwardSpiralTileMapPointer:: db

wPartyMenuAnimMonEnabled::
; non-zero when enabled. causes nest locations to blink on and off.
; the town selection cursor will blink regardless of what this value is
wTownMapSpriteBlinkingEnabled::
wUnusedMoveAnimByte:: db

; current destination address in OAM for frame blocks (big endian)
wFBDestAddr:: dw

; controls how the frame blocks are put together to form frames
; specifically, after finishing drawing the frame block, the frame block's mode determines what happens
; 00: clean OAM buffer and delay
; 02: move onto the next frame block with no delay and no cleaning OAM buffer
; 03: delay, but don't clean OAM buffer
; 04: delay, without cleaning OAM buffer, and do not advance [wFBDestAddr], so that the next frame block will overwrite this one
wFBMode:: db

; 0 = small
; 1 = big
wLinkCableAnimBulgeToggle::
wIntroNidorinoBaseTile::
wOutwardSpiralCurrentDirection::
wDropletTile::
wNewTileBlockID::
wWhichBattleAnimTileset::
; 0 = left
; 1 = right
wSquishMonCurrentDirection::
; the tile ID of the leftmost tile in the bottom row in AnimationSlideMonUp_
wSlideMonUpBottomRowLeftTile::
	db

wDisableVBlankWYUpdate:: db ; if non-zero, don't update WY during V-blank

wSpriteCurPosX:: db
wSpriteCurPosY:: db
wSpriteWidth:: db
wSpriteHeight:: db
; current input byte
wSpriteInputCurByte:: db
; bit offset of last read input bit
wSpriteInputBitCounter:: db

; determines where in the output byte the two bits are placed. Each byte contains four columns (2bpp data)
; 3 -> XX000000   1st column
; 2 -> 00XX0000   2nd column
; 1 -> 0000XX00   3rd column
; 0 -> 000000XX   4th column
wSpriteOutputBitOffset:: db

; bit 0 determines used buffer (0 -> sSpriteBuffer1, 1 -> sSpriteBuffer2)
; bit 1 loading last sprite chunk? (there are at most 2 chunks per load operation)
wSpriteLoadFlags:: db
wSpriteUnpackMode:: db
wSpriteFlipped:: db

; pointer to next input byte
wSpriteInputPtr:: dw
; pointer to current output byte
wSpriteOutputPtr:: dw
; used to revert pointer for different bit offsets
wSpriteOutputPtrCached:: dw
; pointer to differential decoding table (assuming initial value 0)
wSpriteDecodeTable0Ptr:: dw
; pointer to differential decoding table (assuming initial value 1)
wSpriteDecodeTable1Ptr:: dw

; input for GetMonHeader
wCurSpecies::
; input for GetName
wNameListIndex:: db
wNameListType:: db

wPredefBank:: db

wMonHeader::
; In the ROM base stats data structure, this is the dex number, but it is
; overwritten with the internal index number after the header is copied to WRAM.
wMonHIndex:: db
wMonHBaseStats::
wMonHBaseHP:: db
wMonHBaseAttack:: db
wMonHBaseDefense:: db
wMonHBaseSpeed:: db
wMonHBaseSpecial:: db
wMonHTypes::
wMonHType1:: db
wMonHType2:: db
wMonHCatchRate:: db
wMonHBaseEXP:: db
wMonHSpriteDim:: db
wMonHFrontSprite:: dw
wMonHBackSprite:: dw
wMonHMoves:: ds NUM_MOVES
wMonHGrowthRate:: db
wMonHLearnset:: flag_array NUM_TMS + NUM_HMS
wMonHPicBank:: db
wMonHeaderEnd::

; saved at the start of a battle and then written back at the end of the battle
wSavedTileAnimations:: db

	ds 2

wDamage:: dw

	ds 2

wRepelRemainingSteps:: db

; list of moves for FormatMovesString
wMoves:: ds NUM_MOVES

wMoveNum:: db

; concatenated move name list where intermediate '@' are replaced with '<NEXT>'
; Four 13-letter names need 4 x (13 + <NEXT>) + the final '@' = NUM_MOVES * MOVE_NAME_LENGTH + 1 bytes: the extra
; byte is the former, never-read wUnusedCurMapTilesetCopy, so the WRAM layout is unchanged.
wMovesString:: ds NUM_MOVES * MOVE_NAME_LENGTH + 1

; wWalkBikeSurfState is sometimes copied here, but it doesn't seem to be used for anything
wWalkBikeSurfStateCopy:: db

; the type of list for InitList to init
wInitListType:: db

; 0 if no mon was captured
wCapturedMonSpecies:: db

; Non-zero when the first player mon and enemy mon haven't been sent out yet.
; It prevents the game from asking if the player wants to choose another mon
; when the enemy sends out their first mon and suppresses the "no will to fight"
; message when the game searches for the first non-fainted mon in the party,
; which will be the first mon sent out.
wFirstMonsNotOutYet:: db

wNamedObjectIndex::
wTempByteValue::
wNumSetBits::
wTypeEffectiveness::
wMoveType::
wPokedexNum::
wTempTMHM::
wUsingPPUp::
wMaxPP::
; 0 for player, non-zero for enemy
wCalculateWhoseStats::
wPokeBallCaptureCalcTemp::
; lower nybble: number of shakes
; upper nybble: number of animations to play
wPokeBallAnimData::
	db

; When this value is non-zero, the player isn't allowed to exit the party menu
; by pressing B and not choosing a mon.
wForcePlayerToChooseMon:: db

; number of times the player has tried to run from battle
wNumRunAttempts:: db

wEvolutionOccurred:: db

wVBlankSavedROMBank:: db

	ds 1

wIsKeyItem:: db

wTextBoxID:: db

; bit 5: set when maps first load; can be reset to re-run a script
; bit 6: set when maps first load; can be reset to re-run a script (used less often than bit 5)
; bit 7: set when using an elevator map's menu; triggers the shaking animation
wCurrentMapScriptFlags:: db

wCurEnemyLevel:: db

; pointer to list of items terminated by $FF
wItemListPointer:: dw

; number of entries in a list
wListCount:: db

wLinkState:: db

wTwoOptionMenuID:: db

; the id of the menu item the player ultimately chose
wChosenMenuItem::
; non-zero when the whole party has fainted due to out-of-battle poison damage
wOutOfBattleBlackout:: db

; the way the user exited a menu
; for list menus and the buy/sell/quit menu:
; $01 = the user pressed A to choose a menu item
; $02 = the user pressed B to cancel
; for two-option menus:
; $01 = the user pressed A with the first menu item selected
; $02 = the user pressed B or pressed A with the second menu item selected
wMenuExitMethod:: db

; the size is always 6, so they didn't need a variable in RAM for this
wDungeonWarpDataEntrySize::
; 0 = museum guy
; 1 = gym guy
wWhichPewterGuy::
; there are 3 windows, from 0 to 2
wWhichPrizeWindow::
; a horizontal or vertical gate block
wGymGateTileBlock:: db

wSavedSpriteScreenY:: db
wSavedSpriteScreenX:: db
wSavedSpriteMapY:: db
wSavedSpriteMapX:: db

; GX (Lot 10.1b, docs/johto-engine-plan.md W5): the unnamed bytes of this section that nothing reads or writes, gathered
; here (39 bytes: 31 from 15 gaps elsewhere, 5 from the gap that was here, 3 reserved by 9.0). Not saved. Free for the Johto trials (script VM state,
; step 10.5c); unused and never cleared in the release. Placed here so that every label after it (down to wPlayerName,
; and so the link block, Party Data and Main Data) keeps its address.
wGXScriptState::
; The script VM (Lot 10.5c, docs/script-vm.md). The VM state proper is the first 22 bytes (up to wGXScriptMap); no script runs across a save, so
; none of it is saved. All of it is zero at boot (WRAM0 is cleared) and the spike never needs a clear on a map load.
wGXScriptBank:: db     ; bank of the next command
wGXScriptPos:: dw      ; its address
wGXScriptVar:: db      ; Crystal's wScriptVar: the result of the last check
wGXScriptFlags:: db    ; bit 0 running, bit 1 text box open, bit 2 closed but still on screen (a talk), bits 3-5 what it waits for, bit 6 run from a talk
wGXScriptWait:: db     ; the turn an object makes when its movement ends (bit 7 set)
wGXScriptTalked:: db   ; the sprite the player talked to (faceplayer)
wGXScriptDepth:: db    ; the scall frames in use, 0-4
wGXScriptStack:: ds 12 ; 4 frames: bank, address
wGXScriptTrainer:: db  ; loadtrainer's class + 1 (0 = none): startbattle sets wCurOpponent, so no frame starts the battle early
wGXScriptMap:: db      ; the map the script started on: a script does not go on across a map change it did not make
wGXScriptTextFar:: ds 5 ; not VM state: text_far bank:address, text_end, the buffer writetext prints through
wGXScriptScene:: db     ; not VM state: the scene byte of the spike (Johto keeps one per map in the Johto block)
wGXScriptCoordMap:: db  ; not VM state: the (map, x, y) a coord event was last looked up for (a step fires them once)
wGXScriptCoordX:: db
wGXScriptCoordY:: db
; 12.3: the spare bytes, named (the layout of docs/script-vm.md "Lot 12.3")
wGXScriptSpare::
wGXScriptSlot:: db      ; the scene slot + 1 of the current map (0 = a map with no scene byte; the debug Kanto content has none)
wGXScriptDefer:: ds 3   ; sdefer: the script that runs once the frame's events are done (bank, address); bank 0 = none
wGXScriptTrainerHdr:: dw ; the johto_trainer header of the trainer being talked to or met (bank = the script's bank)
wGXScriptFlags2:: db    ; see GXS2_* in constants/gx_script_constants.asm
wGXScriptFruit:: db     ; fruittree: the tree being picked
wGXScriptSpareEnd::
	ASSERT wGXScriptSpareEnd - wGXScriptSpare == 8, "wGXScriptSpare: 8 bytes"
wGXScriptStateEnd::

wWhichPrize:: db

; counts downward each frame
; when it hits 0, BIT_DISABLE_JOYPAD of wStatusFlags5 is reset
wIgnoreInputCounter:: db

; counts down once every step
wStepCounter:: db

; after a battle, you have at least 3 steps before a random battle can occur
wNumberOfNoRandomBattleStepsLeft:: db

wPrize1:: db
wPrize2:: db
wPrize3:: db

	ds 1 ; the $ff that ends the list CopyString writes at wPrize1 (PrizeMenu): not free

; This union spans 17 bytes.
UNION
wSerialRandomNumberListBlock:: ds $11

NEXTU
wPrize1Price:: dw
wPrize2Price:: dw
wPrize3Price:: dw

	ds 1

; shared list of 9 random numbers, indexed by wLinkBattleRandomNumberListIndex
wLinkBattleRandomNumberList:: ds 10
ENDU

wSerialPlayerDataBlock:: ; ds $1a8

; When a real item is being used, this is 0.
; When a move is acting as an item, this is the ID of the item it's acting as.
; For example, out-of-battle Dig is executed using a fake Escape Rope item. In
; that case, this would be ESCAPE_ROPE.
wPseudoItemID:: db

; GX (Lot 15d): the number (1-NUM_MACHINES) of the machine that wCurItem = ITEM_MACHINE names (constants/item_constants.asm). It was the
; "already owned" flag of AddPartyMon, written and never read; a Pokémon added in the middle of a machine flow would only
; change a number that every machine routine sets again before reading. Not saved.
wMachineNum:: db

	ds 2 ; with the 4 bytes around it, the 6-byte preamble of wSerialPlayerDataBlock: the link block puts wPlayerName at +6

wEvoStoneItemID:: db

wSavedNPCMovementDirections2Index:: db

wPlayerName:: ds NAME_LENGTH


SECTION "Party Data", WRAM0

wPartyDataStart::

wPartyCount:: db
wPartySpecies:: ds PARTY_LENGTH + 1

wPartyMons::
; wPartyMon1 - wPartyMon6
FOR n, 1, PARTY_LENGTH + 1
wPartyMon{d:n}:: party_struct wPartyMon{d:n}
ENDR

wPartyMonOT::
; wPartyMon1OT - wPartyMon6OT
FOR n, 1, PARTY_LENGTH + 1
wPartyMon{d:n}OT:: ds NAME_LENGTH
ENDR

wPartyMonNicks::
; wPartyMon1Nick - wPartyMon6Nick
FOR n, 1, PARTY_LENGTH + 1
wPartyMon{d:n}Nick:: ds NAME_LENGTH
ENDR
wPartyMonNicksEnd::

wPartyDataEnd::


SECTION "Main Data", WRAM0

wMainDataStart::

wPokedexOwned:: flag_array NUM_POKEMON
wPokedexOwnedEnd::

wPokedexSeen:: flag_array NUM_POKEMON
wPokedexSeenEnd::

wNumBagItems:: db
; item, quantity
wBagItems:: ds BAG_ITEM_CAPACITY * 2 + 1

wPlayerMoney:: ds 3 ; BCD

wRivalName:: ds NAME_LENGTH

wOptions:: db

wObtainedBadges:: flag_array NUM_BADGES

; options page 2 (see SPRITE_STYLE_* and BIT_*_MUSIC); this byte was unused
wOptions2:: db

wLetterPrintingDelayFlags:: db

wPlayerID:: dw

wMapMusicSoundID:: db
wMapMusicROMBank:: db

; offset subtracted from FadePal4 to get the background and object palettes for the current map
; normally, it is 0. it is 6 when Flash is needed, causing FadePal2 to be used instead of FadePal4
wMapPalOffset:: db

wCurMap:: db

; pointer to the upper left corner of the current view in the tile block map
wCurrentTileBlockMapViewPointer:: dw

; player's position on the current map
wYCoord:: db
wXCoord:: db

; player's position (by block)
wYBlockCoord:: db
wXBlockCoord:: db

wLastMap:: db
wUnusedLastMapWidth:: db

wCurMapHeader::
wCurMapTileset:: db
wCurMapHeight:: db
wCurMapWidth:: db
wCurMapDataPtr:: dw
wCurMapTextPtr:: dw
wCurMapScriptPtr:: dw
wCurMapConnections:: db
wCurMapHeaderEnd::

wNorthConnectionHeader:: map_connection_struct wNorth
wSouthConnectionHeader:: map_connection_struct wSouth
wWestConnectionHeader::  map_connection_struct wWest
wEastConnectionHeader::  map_connection_struct wEast

; sprite set for the current map (11 sprite picture ID's)
wSpriteSet:: ds SPRITE_SET_LENGTH
; sprite set ID for the current map
wSpriteSetID:: db

wObjectDataPointerTemp:: dw

; GX (docs/save-v5.md "ROM-derived fields refreshed on load"): the size of the map as the save has it, kept
; while LoadMapHeader reloads the header from the ROM (engine/overworld/saved_map.asm); 0 = not a load from a save
wGXLoadW:: db
wGXLoadH:: db

; the tile shown outside the boundaries of the map
wMapBackgroundTile:: db

; number of warps in current map (up to MAX_WARP_EVENTS)
wNumberOfWarps:: db

; current map warp entries
wWarpEntries:: ds MAX_WARP_EVENTS * 4 ; Y, X, warp ID, map ID

; if $ff, the player's coordinates are not updated when entering the map
wDestinationWarpID:: db

UNION
	ds 128
NEXTU
wChannel5:: channel_struct wChannel5
wChannel6:: channel_struct wChannel6
ENDU

; number of signs in the current map (up to MAX_BG_EVENTS)
wNumSigns:: db

wSignCoords:: ds MAX_BG_EVENTS * 2 ; Y, X
wSignTextIDs:: ds MAX_BG_EVENTS

; number of sprites on the current map (up to MAX_OBJECT_EVENTS)
wNumSprites:: db

; these two variables track the X and Y offset in blocks from the last special warp used
; they don't seem to be used for anything
wYOffsetSinceLastSpecialWarp:: db
wXOffsetSinceLastSpecialWarp:: db

wMapSpriteData:: ds MAX_OBJECT_EVENTS * 2 ; movement byte 2, text ID
wMapSpriteExtraData:: ds MAX_OBJECT_EVENTS * 2 ; trainer class/item ID, trainer set ID

; map height in 2x2 meta-tiles
wCurrentMapHeight2:: db

; map width in 2x2 meta-tiles
wCurrentMapWidth2:: db

; the address of the upper left corner of the visible portion of the BG tile map in VRAM
wMapViewVRAMPointer:: dw

; In the comments for the player direction variables below, "moving" refers to
; both walking and changing facing direction without taking a step.

; if the player is moving, the current direction
; if the player is not moving, zero
; map scripts write to this in order to change the player's facing direction
wPlayerMovingDirection:: db

; the direction in which the player was moving before the player last stopped
wPlayerLastStopDirection:: db

; if the player is moving, the current direction
; if the player is not moving, the last the direction in which the player moved
wPlayerDirection:: db

wTilesetBank:: db

; maps blocks (4x4 tiles) to tiles
wTilesetBlocksPtr:: dw

wTilesetGfxPtr:: dw

; list of all walkable tiles
wTilesetCollisionPtr:: dw

wTilesetTalkingOverTiles:: ds 3

wGrassTile:: db

	ds 4

; GX (Lot 11.1, W1, docs/save-v6-plan.md): the PC item list moved to SRAM (sGXPCItems, engine/menus/save.asm), which
; frees these 102 bytes of Main Data (they are still saved with it, as part of its image). They keep their place and
; hold two kinds of bytes, so that wCurrentBoxNum and everything after it stay where the 9.0 file has them:
; - the first GX_PC_TRANSIENT_SIZE (67) are scratch that is NOT meant to survive: TryLoadSaveFile clears them after a load
;   (ClearGXTransient, after the migration, never before it: a v5 file holds its PC items here until MigrateToV6 has
;   copied them) and a New Game zeroes them (PrepareOakSpeech). 11.4 and 11.5 carve the species / move high bytes and
;   the battle state of the new moves out of them;
; - the next GX_PC_PERSISTENT_SIZE (35) are saved and never cleared (the high bytes that pair with saved species fields,
;   the wild slots' high bytes, a reserve); they are 0 in every file the v6 step writes.
wGXV6Transient::
; 11.4, species high bytes (docs/species16.md, docs/save-v6-plan.md "Transient allocation"): 23 bytes. Each *Hi byte is the
; high byte of the 8-bit species variable it is named after (0 for every species below 256); the low byte stays where it
; was. The scratch ones are CONSUMED: the routine that reads one clears it, so a caller that never sets it stays right.
; Species argument of a lookup routine (GetMonHeader, PlayCry, GetGenderRatio, AbilityRow...: wCurSpeciesHi, in a
; register routine too); the dex and name arguments share one byte, as wPokedexNum and wNamedObjectIndex do.
wCurSpeciesHi:: db        ; wCurSpecies: the species argument (consumed)
wCurPartySpeciesHi:: db   ; wCurPartySpecies (persistent in a battle and a menu)
wPokedexNumHi::           ; wPokedexNum and wNamedObjectIndex are one byte, so are their high bytes
wNamedObjectIndexHi:: db
wMonHIndexHi:: db         ; wMonHIndex (written by GetMonHeader)
wEnemyMonSpeciesHi:: db   ; wEnemyMonSpecies
wEnemyMonSpecies2Hi:: db  ; wEnemyMonSpecies2
wBattleMonSpeciesHi:: db  ; wBattleMonSpecies
wBattleMonSpecies2Hi:: db ; wBattleMonSpecies2
wCurOpponentHi:: db       ; wCurOpponent (a wild or static species only)
wCapturedMonSpeciesHi:: db
wWholeScreenPaletteMonSpeciesHi:: db
wFollowerTilesSpeciesHi:: db
wSpecies16Tmp:: dw        ; scratch word (a 16-bit Pokédex number to print), big-endian as PrintNumber wants it
wEvoOldSpeciesHi:: db     ; wEvoOldSpecies
wEvoNewSpeciesHi:: db     ; wEvoNewSpecies
wTradedPlayerMonSpeciesHi:: db
wTradedEnemyMonSpeciesHi:: db
wChangeMonPicEnemyTurnSpeciesHi:: db  ; wChangeMonPicEnemyTurnSpecies (11.4 c)
wChangeMonPicPlayerTurnSpeciesHi:: db ; wChangeMonPicPlayerTurnSpecies (11.4 c)
wSpecies16Spare::
wHoFMonSpeciesHi:: db ; the high byte of wHoFMonSpecies (11.4 f)
wLinkSharedLastSpeciesHi:: db ; 11.6: min(ours, the partner's) highest species above $FF minus $FF (0: none), set by FindLinkExtension, cleared by EncodeLinkParty
wTradeAnimExternalClock:: db ; 11.4 g: 1 when the trade animation has the player's gameboy on the right (the left mon is the enemy's), else 0
wSpecies16End::
	ASSERT wSpecies16End - wGXV6Transient == 23, "11.4: 23 bytes of species high bytes (save-v6-plan.md)"
; 11.5, 9-bit moves (docs/moves16.md, docs/save-v6-plan.md "Transient allocation"): 16 B of move high bits, then the 28 B
; that the battle state of the 70 new moves will take (Lot 13). A move is `a`/low byte + its high bit; the high bits of the
; four slots of a list travel PACKED in the layout of struct byte MON_BALL, bit MOVE_HI_SHIFT + slot (so a struct copies in
; and out with one byte and a mask); the single-move variables below hold 0 or 1. Like the species ones, the bytes named
; "Arg" are consumed (cleared) by the routine that reads them; the others pair with the 8-bit variable they are named after.
wGXMoveReserve::
wBattleMonMovesHi:: db       ; wBattleMonMoves: the four slot bits, struct layout (persistent in a battle)
wEnemyMonMovesHi:: db        ; wEnemyMonMoves
wPlayerSelectedMoveHi:: db   ; wPlayerSelectedMove
wEnemySelectedMoveHi:: db    ; wEnemySelectedMove
wPlayerMoveNumHi:: db        ; wPlayerMoveNum (the move being used; its low byte is the move id, not the animation: a new move has its own)
wEnemyMoveNumHi:: db         ; wEnemyMoveNum
wPlayerUsedMoveHi:: db       ; wPlayerUsedMove
wEnemyUsedMoveHi:: db        ; wEnemyUsedMove
wPlayerDisabledMoveHi:: db   ; wPlayerDisabledMoveNumber
wEnemyDisabledMoveHi:: db    ; wEnemyDisabledMoveNumber
wMoveNumHi:: db              ; wMoveNum (the move a learn / TM / tutor / reminder flow talks about)
wChargeMoveHi:: db           ; wChargeMoveNum
wLinkSharedLastMoveHi:: db   ; 11.6: min(ours, the partner's) highest move above $FF minus $FF (0: none), set by FindLinkExtension, cleared by EncodeLinkParty
wMovesHi:: db                ; wMoves / wMonHMoves: the four slot bits, struct layout
wMoveArgHi:: db              ; the high bit of the move a lookup routine is handed in `a` (consumed): MoveRowPointer, the animation lookup
wMoveSpare:: db
wMoveRemap::                 ; the first REMIND_NEW_MAX bytes of the next block: the Move Reminder's list, outside a battle (engine/events/move_tutor.asm)
wGXMoveBattleState::         ; Lot 13c: the battle state of the new moves' effects, MOVE_STATE_SIZE bytes per side (offsets MS_*, constants/battle_constants.asm)
wPlayerMoveState:: ds MOVE_STATE_SIZE
wEnemyMoveState:: ds MOVE_STATE_SIZE
	ASSERT @ - wGXMoveBattleState == 28, "11.5: 28 bytes of battle state for the 70 moves (save-v6-plan.md)"
	ASSERT wGXMoveBattleState - wGXMoveReserve == 16, "11.5: 16 bytes of move high bits (save-v6-plan.md)"
wGXV6TransientEnd::
	ASSERT wGXV6TransientEnd - wGXV6Transient == GX_PC_TRANSIENT_SIZE, "W1: 67 transient bytes"
wGXV6Persistent::
; 11.4: the species high bytes that pair with a SAVED species field (never cleared at load): the Pokémon of Oak's Lab, the
; fossil and the wild slots. The wild slots' bytes are refreshed by LoadWildData at every map load.
wFossilMonHi:: db
wPlayerStarterHi:: db
wRivalStarterHi:: db
wGrassMonsHi:: ds NUM_WILDMONS      ; high byte of the species of wGrassMons slot 0-9 (the slots are 2 bytes, level then species)
wWaterMonsHi:: ds NUM_WILDMONS      ; the same for wWaterMons
; Lot 14v: the script VM's follow state (docs/script-vm.md "Lot 14v"): bit 7 a follow is on, bit 6 the NPC leads (else the player does),
; bits 0-5 the NPC's sprite index. Taken from the reserve; set by `follow`, cleared by `stopfollow` and at the end of every script
; (a script never lives across a save, so the byte is 0 in every file).
wGXFollow:: db
; Lot 14v: the NPC trades of Johto that were done, one bit each (bit n = NPC_TRADE n; the seven of Crystal)
wGXJohtoTrades:: db
; Lot 15d: the TM case bits of the machines 56-90 (idx = number - 1 = 55 and above: bit 55 is the spare bit of wTMCaseFlags, 56-95 are here), 5 bytes, saved
wTMCaseFlags2:: ds TM_CASE_BYTES_2
wGXV6PersistentReserve:: ds GX_PC_PERSISTENT_SIZE - 3 - 2 * NUM_WILDMONS - 2 - TM_CASE_BYTES_2
wGXV6PersistentEnd::
	ASSERT wGXV6PersistentEnd - wGXV6Transient == GX_PC_ITEMS_SIZE, "W1: the freed range is the 102 bytes of the old PC list"

; bits 0-6: box number
; bit 7: whether the player has changed boxes before
wCurrentBoxNum:: dw

; number of HOF teams
wNumHoFTeams:: db

; GX: 1 = the load from a save keeps the saved cell (LoadTilesetHeader must not move the player); was unused
wGXLoadKeep:: db

wPlayerCoins:: dw ; BCD

; bit array of toggleable objects; bit set = toggled off
wToggleableObjectFlags:: flag_array $100
wToggleableObjectFlagsEnd::

; GX: TMs and HMs in the TM case (TM01-TM50, HM01-HM05); was 7 unused bytes
wTMCaseFlags:: ds TM_CASE_BYTES_1

; saved copy of SPRITESTATEDATA1_IMAGEINDEX (used for sprite facing/anim)
wSavedSpriteImageIndex:: db

; each entry consists of 2 bytes
; * the sprite ID (depending on the current map)
; * the toggleable object index (global, used for wToggleableObjectFlags)
; terminated with $FF
wToggleableObjectList:: ds 16 * 2 + 1

	ds 1

wGameProgressFlags::
wOaksLabCurScript:: db
wPalletTownCurScript:: db
	ds 1
wBluesHouseCurScript:: db
wViridianCityCurScript:: db
	ds 2
wPewterCityCurScript:: db
wRoute3CurScript:: db
wRoute4CurScript:: db
	ds 1
wViridianGymCurScript:: db
wPewterGymCurScript:: db
wCeruleanGymCurScript:: db
wVermilionGymCurScript:: db
wCeladonGymCurScript:: db
wRoute6CurScript:: db
wRoute8CurScript:: db
wRoute24CurScript:: db
wRoute25CurScript:: db
wRoute9CurScript:: db
wRoute10CurScript:: db
wMtMoon1FCurScript:: db
wMtMoonB2FCurScript:: db
wSSAnne1FRoomsCurScript:: db
wSSAnne2FRoomsCurScript:: db
wRoute22CurScript:: db
	ds 1
wRedsHouse2FCurScript:: db
wViridianMartCurScript:: db
wRoute22GateCurScript:: db
wCeruleanCityCurScript:: db
	ds 7
wSSAnneBowCurScript:: db
wViridianForestCurScript:: db
wMuseum1FCurScript:: db
wRoute13CurScript:: db
wRoute14CurScript:: db
wRoute17CurScript:: db
wRoute19CurScript:: db
wRoute21CurScript:: db
wSafariZoneGateCurScript:: db
wRockTunnelB1FCurScript:: db
wRockTunnel1FCurScript:: db
	ds 1
wRoute11CurScript:: db
wRoute12CurScript:: db
wRoute15CurScript:: db
wRoute16CurScript:: db
wRoute18CurScript:: db
wRoute20CurScript:: db
wSSAnneB1FRoomsCurScript:: db
wVermilionCityCurScript:: db
wPokemonTower2FCurScript:: db
wPokemonTower3FCurScript:: db
wPokemonTower4FCurScript:: db
wPokemonTower5FCurScript:: db
wPokemonTower6FCurScript:: db
wPokemonTower7FCurScript:: db
wRocketHideoutB1FCurScript:: db
wRocketHideoutB2FCurScript:: db
wRocketHideoutB3FCurScript:: db
wRocketHideoutB4FCurScript:: db
	ds 1
wRoute6GateCurScript:: db
wRoute8GateCurScript:: db
	ds 1
wCinnabarIslandCurScript:: db
wPokemonMansion1FCurScript:: db
	ds 1
wPokemonMansion2FCurScript:: db
wPokemonMansion3FCurScript:: db
wPokemonMansionB1FCurScript:: db
wVictoryRoad2FCurScript:: db
wVictoryRoad3FCurScript:: db
	ds 1
wFightingDojoCurScript:: db
wSilphCo2FCurScript:: db
wSilphCo3FCurScript:: db
wSilphCo4FCurScript:: db
wSilphCo5FCurScript:: db
wSilphCo6FCurScript:: db
wSilphCo7FCurScript:: db
wSilphCo8FCurScript:: db
wSilphCo9FCurScript:: db
wHallOfFameCurScript:: db
wChampionsRoomCurScript:: db
wLoreleisRoomCurScript:: db
wBrunosRoomCurScript:: db
wAgathasRoomCurScript:: db
wCeruleanCaveB1FCurScript:: db
wVictoryRoad1FCurScript:: db
	ds 1
wLancesRoomCurScript:: db
	ds 4
wSilphCo10FCurScript:: db
wSilphCo11FCurScript:: db
	ds 1
wFuchsiaGymCurScript:: db
wSaffronGymCurScript:: db
	ds 1
wCinnabarGymCurScript:: db
wGameCornerCurScript:: db
wRoute16Gate1FCurScript:: db
wBillsHouseCurScript:: db
wRoute5GateCurScript:: db
wPowerPlantCurScript:: ; overload
wRoute7GateCurScript:: db
	ds 1
wSSAnne2FCurScript:: db
wSeafoamIslandsB3FCurScript:: db
wRoute23CurScript:: db
wSeafoamIslandsB4FCurScript:: db
wRoute18Gate1FCurScript:: db
	ds 6
wGameProgressFlagsEnd::

UNION
	ds 128
NEXTU
wChannel7:: channel_struct wChannel7
wChannel8:: channel_struct wChannel8
ENDU

wObtainedHiddenItemsFlags:: flag_array MAX_HIDDEN_ITEMS

wObtainedHiddenCoinsFlags:: flag_array MAX_HIDDEN_COINS

; $00 = walking
; $01 = biking
; $02 = surfing
wWalkBikeSurfState:: db

	ds 10

wTownVisitedFlag:: flag_array NUM_CITY_MAPS

; starts at 502
wSafariSteps:: dw

; item given to cinnabar lab
wFossilItem:: db
; mon that will result from the item
wFossilMon:: db

	ds 2

; the class of the trainer who engaged the player, 0 when it was a Pokémon object (Lot 11.2; it held the class
; + OPP_ID_OFFSET or the species before). Read by EndTrainerBattle to know whether the sprite stays.
wEnemyMonOrTrainerClass:: db

wPlayerJumpingYScreenCoordsIndex:: db

wRivalStarter:: db

; The region of wLastBlackoutMap: 0 = Kanto, 1 = Johto (Lot 12.1, save v6, docs/save-v6-plan.md). The nurse sets it
; together with the map (SetLastBlackoutMap); a blackout, Teleport, Dig and Escape Rope read both. It was an unnamed
; byte, never written: 0 in every save before v6 and in every new game (PrepareOakSpeech clears the player's data).
wLastBlackoutRegion:: db

wPlayerStarter:: db

; sprite index of the boulder the player is trying to push
wBoulderSpriteIndex:: db

wLastBlackoutMap:: db

; destination map (for certain types of special warps, not ordinary walking)
wDestinationMap:: db

; New Game settings (BIT_HARD_MODE, BIT_LEVEL_CAP), see docs/difficulty.md.
; Was an unused byte set to $ff: $ff (older saves) means NORMAL, no level cap.
wGameSettings:: db

; used to store the tile in front of the boulder when trying to push a boulder
; also used to store the result of the collision check ($ff for a collision and $00 for no collision)
wTileInFrontOfBoulderAndBoulderCollisionResult:: db

; destination map for dungeon warps
wDungeonWarpDestinationMap:: db

; which dungeon warp within the source map was used
wWhichDungeonWarp:: db

wUnusedCardKeyGateID:: db

; last Repel used, to offer another one when it wears off (GX)
wLastRepelUsed:: db

; GX: options page 4 (BIT_OVERWORLD_60FPS); was unused
wOptions3:: db
; GX: transient state of the 60 fps overworld (BIT_FPS_*); saved, but meaningless
; in a save; was unused
wOverworldFpsFlags:: db

; GX day / night clock (engine/rtc, docs/day-night.md). Saved with wMainData, all 0 in
; a save older than B5.6 (and after PrepareOakSpeech's FillMemory): the "clock set" bit
; of wRTCFlags tells whether the player ever set the time.
; The in-game time is the MBC3 real-time clock plus this start offset
; (Crystal's wStartDay..wStartSecond, same order).
wStartDay:: db ; 0-6: weekday offset (the 140-day RTC cycle is 20 whole weeks)
wStartHour:: db ; 0-23
wStartMinute:: db ; 0-59
wStartSecond:: db ; 0-59
wRTCFlags:: db ; BIT_RTC_CLOCK_SET

wStatusFlags1:: db
	ds 1
; GX (Lot 11.1, W4): was wBeatGymFlags, a duplicate of wObtainedBadges that the 8 Kanto gym scripts kept in step. Since save v6 it
; is the Johto badge byte (bits as BIT_*BADGE, written from Lot 12.5): the v5 -> v6 step zeroes it and no code writes it before.
wJohtoBadges:: db
	ds 1
wStatusFlags2:: db
wCableClubDestinationMap::
wStatusFlags3:: db
wStatusFlags4:: db
	ds 1
wStatusFlags5:: db
	ds 1
wStatusFlags6:: db
wStatusFlags7:: db
wElite4Flags:: db
	ds 1
wMovementFlags:: db

wCompletedInGameTradeFlags:: dw

	ds 2

wWarpedFromWhichWarp:: db
wWarpedFromWhichMap:: db

	ds 2

wCardKeyDoorY:: db
wCardKeyDoorX:: db

	ds 2

wFirstLockTrashCanIndex:: db
wSecondLockTrashCanIndex:: db

	ds 2

wEventFlags:: flag_array NUM_EVENTS

; This union spans 293 bytes.
UNION
wGrassRate:: db
wGrassMons:: ds WILDDATA_LENGTH - 1

	ds 8

wWaterRate:: db
wWaterMons:: ds WILDDATA_LENGTH - 1

NEXTU
; linked game's trainer name
wLinkEnemyTrainerName:: ds NAME_LENGTH

	ds 1

wSerialEnemyDataBlock:: ; ds $1a8

	ds 9

wEnemyPartyCount:: db
wEnemyPartySpecies:: ds PARTY_LENGTH + 1

wEnemyMons::
; wEnemyMon1 - wEnemyMon6
FOR n, 1, PARTY_LENGTH + 1
wEnemyMon{d:n}:: party_struct wEnemyMon{d:n}
ENDR

ENDU

wEnemyMonOT::
; wEnemyMon1OT - wEnemyMon6OT
FOR n, 1, PARTY_LENGTH + 1
wEnemyMon{d:n}OT:: ds NAME_LENGTH
ENDR

wEnemyMonNicks::
; wEnemyMon1Nick - wEnemyMon6Nick
FOR n, 1, PARTY_LENGTH + 1
wEnemyMon{d:n}Nick:: ds NAME_LENGTH
ENDR

wTrainerHeaderPtr:: dw

	ds 6

; the trainer the player must face after getting a wrong answer in the Cinnabar
; gym quiz
wOpponentAfterWrongAnswer:: db

; index of current map script, mostly used as index for function pointer array
; mostly copied from map-specific map script pointer and written back later
wCurMapScript:: db

; GX: these 7 bytes were unused padding, 0 in a save made before batch 5, except the
; first two: the Cable Club exchange overwrote them (the last byte of the partner's block,
; then $FE) until Batch 7, so a file saved after a link session by any build up to 6.9
; (or by Red / Blue) can hold anything there. CableClub_DoBattleOrTradeAgain keeps them now,
; and TryLoadSaveFile does not trust the version of such a file (RepairPlainSaveVersion).
; See docs/happiness.md and docs/day-night.md.
; Format version of the save (GX_SAVE_VERSION, 0 in a save from before batch 5);
; bit 7 is the happiness step phase (BIT_HAPPINESS_STEP_PHASE).
wGXSaveVersion:: db
; steps since the last happiness phase flip (counts to 256, over every map)
wHappinessStepCount:: db
; wTimeOfDay is the current period (MORN_F / DAY_F / NITE_F, set by UpdateTime),
; wCurTimeOfDay the one the palettes (B5.7) were last tinted for. Both are
; transient but live in these reserved, saved bytes (0 in an older save = morning)
wTimeOfDay:: db
wCurTimeOfDay:: db
; Daily flags (B5.11): bits of DAILY_* (constants/ram_constants.asm), valid for the
; in-game day wDailyFlagsDay; RefreshDailyFlags clears them when wCurDay differs
wDailyFlags:: db
wDailyFlagsDay:: db
; The region of the map the player is in: 0 = Kanto, 1 = Johto (Lot 10.1b, W3; read and written from step 10.5b).
; It is the last byte of the 3 that B5.11 reserved, never written before, so it is 0 in every save so far and in every
; new game (PrepareOakSpeech zeroes wPlayerName to wBoxDataEnd): naming it changes no save format.
wCurRegion:: db

wPlayTimeHours:: db
wPlayTimeMaxed:: db
wPlayTimeMinutes:: db
wPlayTimeSeconds:: db
wPlayTimeFrames:: db

wSafariZoneGameOver:: db

wNumSafariBalls:: db

; 0 if no pokemon is in the daycare
; 1 if pokemon is in the daycare
wDayCareInUse:: db

wDayCareMonName:: ds NAME_LENGTH
wDayCareMonOT::   ds NAME_LENGTH

wDayCareMon:: box_struct wDayCareMon

wMainDataEnd::


SECTION "Current Box Data", WRAM0

wBoxDataStart::

wBoxCount:: db
wBoxSpecies:: ds MONS_PER_BOX + 1

wBoxMons::
; wBoxMon1 - wBoxMon20
FOR n, 1, MONS_PER_BOX + 1
wBoxMon{d:n}:: box_struct wBoxMon{d:n}
ENDR

wBoxMonOT::
; wBoxMon1OT - wBoxMon20OT
FOR n, 1, MONS_PER_BOX + 1
wBoxMon{d:n}OT:: ds NAME_LENGTH
ENDR

wBoxMonNicks::
; wBoxMon1Nick - wBoxMon20Nick
FOR n, 1, MONS_PER_BOX + 1
wBoxMon{d:n}Nick:: ds NAME_LENGTH
ENDR
wBoxMonNicksEnd::

wBoxDataEnd::

IF GEN_2_GRAPHICS
wEXPBarPixelLength::  ds 1
wEXPBarBaseEXP::      ds 3
wEXPBarCurEXP::       ds 3
wEXPBarNeededEXP::    ds 3
wEXPBarKeepFullFlag:: ds 1
ENDC


SECTION "Follower Map", WRAM0

; GX follower Pokémon: the map wFollowerY / wFollowerX refer to (free bytes under
; the stack)
wFollowerMap:: db


SECTION "Clock State", WRAM0

; GX day / night clock (engine/rtc/rtc.asm), the free bytes under the stack, WRAM0
; proper like wFollowerMap. Not saved: rebuilt by UpdateTime (and StartClock at boot).
; Current day (RTC day counter + wStartDay, + the carry of the hours): the weekday
; is wCurDay % 7, 0 = Sunday. Crystal's wCurDay.
wCurDay:: db
; bit 0: the RTC was halted or had overflowed (battery lost) when the game started:
; a CONTINUE asks the time again (BIT_RTC_LOST)
wRTCBootStatus:: db


SECTION "Stack", WRAM0

; the stack grows downward
	ds $100 - 1
wStack:: db

ENDSECTION
