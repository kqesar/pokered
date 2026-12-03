; Battle texts of the weather (Batch 9, B9.13, docs/weather.md). They are printed by engine/battle/weather.asm, from the same
; section. The wording is Crystal FR's (pokecrystal-mobile-fra, data/text/battle.asm) where it exists; the snow lines are GX's,
; written in the same voice. Every row is 18 tiles or fewer (tools/gx/check_text.py); "<USER>" is the side of hWhoseTurn.

; the four weathers in WEATHER_RAIN..WEATHER_SNOW order: indexed by the weather - 1
WeatherStartTexts:
	dw WeatherRainStartText, WeatherSunStartText, WeatherSandStartText, WeatherSnowStartText
WeatherContinueTexts:
	dw WeatherRainContinueText, WeatherSunContinueText, WeatherSandContinueText, WeatherSnowContinueText
WeatherEndTexts:
	dw WeatherRainEndText, WeatherSunEndText, WeatherSandEndText, WeatherSnowEndText

WeatherRainStartText:
	text "Une forte pluie"
	line "commence!"
	prompt

WeatherSunStartText:
	text "Le soleil brille!"
	prompt

WeatherSandStartText:
	text "Une TEMPETE de"
	line "SABLE se prépare!"
	prompt

WeatherSnowStartText:
	text "Il commence à"
	line "neiger!"
	prompt

WeatherRainContinueText:
	text "La pluie continue"
	line "de tomber."
	prompt

WeatherSunContinueText:
	text "Les rayons sont"
	line "puissants."
	prompt

WeatherSandContinueText:
	text "La TEMPETE de"
	line "SABLE fait rage."
	prompt

WeatherSnowContinueText:
	text "La neige continue"
	line "de tomber."
	prompt

WeatherRainEndText:
	text "La pluie s'est"
	line "arrêtée."
	prompt

WeatherSunEndText:
	text "Les rayons"
	line "disparaissent."
	prompt

WeatherSandEndText:
	text "La TEMPETE de"
	line "SABLE se calme."
	prompt

WeatherSnowEndText:
	text "La neige s'est"
	line "arrêtée."
	prompt

WeatherSandHitsText: ; the sand damage of the tick
	text "La TEMPETE de"
	line "SABLE touche"
	cont "<USER>" ; (no "!": 18 tiles with "RHINOFEROS ennemi" before the ▼)
	prompt

WeatherCloudNineText: ; CIEL GRIS on entry, after the announce
	text "Les effets de la"
	line "météo s'effacent."
	prompt

WeatherHurtText: ; FORCE SOLEIL and PEAU SECHE in the sun
	text "<USER>"
	line "perd des PV!"
	prompt

WeatherSolarBeamText: ; SOLARBEAM in the sun: no charge turn
	text "<USER>"
	line "rayonne!"
	prompt
