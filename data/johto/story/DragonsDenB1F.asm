; Lot 15d (docs/johto-story-d.md): Clair's scene at the foot of the Dragon's Den.
; Crystal puts the coord event on (19, 30), the cell the player reaches by the step out of the Shrine's door (the warp's own cell is (19, 29)).
; GX records the cell a door step ends on as the arrival cell, where no coord event fires (docs/johto-map-header-v2.md, GXS2_ARRIVED): the
; scene would never start. One step further south it does, and it is the same scene.

;! sub coord_event 19, 30, SCENE_DRAGONSDENB1F_CLAIR_GIVES_TM, DragonsDenB1F_ClairScene ==> coord_event 19, 31, SCENE_DRAGONSDENB1F_CLAIR_GIVES_TM, DragonsDenB1F_ClairScene
