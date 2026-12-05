PlayBattleMusic::
	xor a
	ld [wMusicFade], a
	ld [wLowHealthAlarm], a
	dec a ; SFX_STOP_ALL_MUSIC
;	ld [wNewSoundID], a
	call PlaySound
	call DelayFrame
	ld c, 0 ; BANK(Music_GymLeaderBattle)
	ld a, [wGymLeaderNo]
	and a
	jr z, .notGymLeaderBattle
	ld a, MUSIC_GYM_LEADER_BATTLE
	jr .playSong
.notGymLeaderBattle
	ld a, [wCurOpponent] ; species-lo ok (the trainer marker, not a species)
	cp OPPONENT_TRAINER
	jr nz, .wildBattle
	ld a, [wTrainerClass]
	cp RIVAL3
	jr z, .finalBattle
	cp J_RED ; GX 14t: Red on Mt. Silver is the last battle too
	jr z, .finalBattle
	cp LANCE
	jr z, .leaderTheme
	sub FIRST_JOHTO_LEADER ; the Johto gym leaders, Elite Four and Champion are one run of ids
	cp LAST_JOHTO_LEADER - FIRST_JOHTO_LEADER + 1
	ld a, MUSIC_TRAINER_BATTLE
	jr nc, .playSong
.leaderTheme
	ld a, MUSIC_GYM_LEADER_BATTLE ; lance also plays gym leader theme
	jr .playSong
.finalBattle
	ld a, MUSIC_FINAL_BATTLE
	jr .playSong
.wildBattle
	ld a, MUSIC_WILD_BATTLE
.playSong
	jp PlayMusic
