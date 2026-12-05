; Lot 15c: the Card Key slot reads the story event (the Warehouse's Director sets EVENT_RECEIVED_CARD_KEY), not the bag
; (data/johto/story/GoldenrodUndergroundWarehouse.asm): a Kanto champion's Silph card would open it for nothing.

;! sub \tcheckitem CARD_KEY\n\tiftrue \.HaveCardKey ==> \tcheckevent EVENT_RECEIVED_CARD_KEY\n\tiftrue .HaveCardKey
