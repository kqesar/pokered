; SELECT in the overworld: get on or off the Bicycle without opening the bag.
; Does nothing if the player doesn't own the Bicycle, is surfing, or is under the
; game's control.
BicycleShortcut::
	call IsPlayerCharacterBeingControlledByGame
	ret nz
	ld b, BICYCLE
	call IsItemInBag
	ret z
	ld a, [wWalkBikeSurfState]
	cp 2 ; surfing?
	ret z
	and a ; walking?
	jr z, .getOn
; get off, unless the map forces the bike (Cycling Road)
	ld a, [wStatusFlags6]
	bit BIT_ALWAYS_ON_BIKE, a
	jr nz, .denied
	xor a
	jr .changeState
.getOn
	call IsBikeRidingAllowed
	jr nc, .denied
	ld a, 1
.changeState
	ld [wWalkBikeSurfState], a
	ld [wWalkBikeSurfStateCopy], a
	call LoadPlayerSpriteGraphics
	jp PlayDefaultMusicIfNotPlaying

.denied
	ld a, SFX_DENIED
	jp PlaySound
