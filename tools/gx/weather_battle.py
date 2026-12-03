"""Scripted battles for the weather tests (B9.13, docs/weather.md): the ability runner (ability_battle.AbilityRun) plus the
weather byte. wBattleWeather = the type (bits 0-2), the turns left (bits 3-5), the tick-pending bit 6, the SOLARBEAM bit 7."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ability_battle import AbilityRun, BIG, SIDES, clean   # noqa: F401  (re-exported for the tests)

WEATHERS = ("NONE", "RAIN", "SUN", "SAND", "SNOW")
MOVES = {"RAIN": "RAIN_DANCE", "SUN": "SUNNY_DAY", "SAND": "SANDSTORM", "SNOW": "SNOWSCAPE"}
START = {"RAIN": "Une forte pluie", "SUN": "Le soleil brille!", "SAND": "SABLE se prépare!", "SNOW": "Il commence à"}
CONTINUE = {"RAIN": "La pluie continue", "SUN": "Les rayons sont", "SAND": "SABLE fait rage.", "SNOW": "La neige continue"}
END = {"RAIN": "La pluie s'est", "SUN": "disparaissent.", "SAND": "SABLE se calme.", "SNOW": "La neige s'est"}
MOVE_TYPES = {"RAIN": "WATER", "SUN": "FIRE", "SAND": "ROCK", "SNOW": "ICE"}


class WeatherRun(AbilityRun):
    def setup_w(self, kind, modern, weather="NONE", turns=5, **kw):
        """setup_ab + the weather (the tick is not pending: the turn about to be played sets it)."""
        self.setup_ab(kind, modern, **kw)
        self.set_weather(weather, turns)

    def set_weather(self, weather, turns=5):
        self.gx.w8("wBattleWeather", 0 if weather == "NONE" else WEATHERS.index(weather) | turns << 3)

    def weather(self):
        """(name, turns left, tick pending, solar flag)."""
        b = self.gx.r8("wBattleWeather")
        return WEATHERS[b & 7] if b & 7 < len(WEATHERS) else b & 7, b >> 3 & 7, bool(b & 64), bool(b & 128)

    def play_w(self, kind, side, ab, weather="NONE", turns=5, **kw):
        """AbilityRun.play with the weather set after the setup (before the turn)."""
        before = kw.pop("before", None)

        def setw(gx):
            self.set_weather(weather, turns)
            if before:
                before(gx)
        return self.play(kind, side, ab, before=setw, **kw)
