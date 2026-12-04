; Crystal's InitializeEventsScript, the Johto part: the events that start set (objects that start hidden, ...). Run once per save,
; at the first map setup in region 1, behind EVENT_JOHTO_EVENTS_INIT (engine/gx/johto_events.asm GXJohtoInitEvents). $ffff ends it.
; The 12.4 converter regenerates this list from pokecrystal with the allocated event ids; until then it holds the debug content's.
JohtoInitialEvents:
IF DEF(_DEBUG)
	dw EVENT_GXVM_7 ; the debug content: set once, never again
ENDC
	dw $ffff
