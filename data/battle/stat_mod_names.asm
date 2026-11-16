; Stats that move effects can raise or lower
; The relevant move effect IDs correspond to the stats

StatModTextStrings:
	list_start STAT_NAME_LENGTH - 1
	li "FOR"
	li "DEF"
	li "VIT"
	li "SPE"
	assert_list_length SPECIAL_DOWN_SIDE_EFFECT - ATTACK_DOWN_SIDE_EFFECT + 1
	li "PRE"
	li "ESQ"
	assert_list_length EVASION_UP1_EFFECT - ATTACK_UP1_EFFECT + 1
	assert_list_length EVASION_DOWN1_EFFECT - ATTACK_DOWN1_EFFECT + 1
	assert_list_length EVASION_UP2_EFFECT - ATTACK_UP2_EFFECT + 1
	assert_list_length EVASION_DOWN2_EFFECT - ATTACK_DOWN2_EFFECT + 1
	li "DEF.SPE" ; MOD_SP_DEF, only with the special split
	assert_list_length NUM_STAT_MODS - 1 ; one byte is unused
	li "ATQ.SPE" ; replaces "SPE" when the special split is active
