; GX 12.2b (engine/overworld/johto_field.asm, docs/johto-field-moves.md): the field moves of region 1 that have a gate. JohtoFieldMoveGate
; takes one of these in e (12.5 puts the Johto badges behind it). The last two are reserved for Lot 14's Headbutt and Rock Smash.
DEF JFM_WATERFALL  EQU 0
DEF JFM_WHIRLPOOL  EQU 1
DEF JFM_HEADBUTT   EQU 2
DEF JFM_ROCK_SMASH EQU 3

DEF wJohtoFieldFlags EQUS "(wSpritePlayerStateData2End - 1)" ; the spare byte of the player's sprite state (nothing reads it)
DEF wJohtoTickNeeded EQUS "(wSpritePlayerStateData2 + SPRITESTATEDATA2_0C)" ; nonzero: JohtoFieldTick has work (ice tileset, climb on): home.asm tests it
                                                                         ; before the hook; the player's own sprite state has no ATTR (14s)
