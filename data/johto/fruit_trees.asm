; The fruit of each tree of the script command fruittree (docs/script-vm.md "Fruit trees"): JohtoFruitTrees[tree - 1] = the item.
; Crystal's 32 trees are the converter's (12.4, data/items/fruit_trees.asm there); this holds the debug ones.
JohtoFruitTrees:
	db POTION       ; 1
	db ANTIDOTE     ; 2
	ds 30, POTION   ; the rest of the 32 flags: unused here
