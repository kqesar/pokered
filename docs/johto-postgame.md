# The Johto post-game: Mt. Silver, Gold and Yellow's last fight (Lot 16b)

After the Johto League ([johto-league.md](johto-league.md)) the champion can walk to Mt. Silver, where Crystal has Red; and Yellow, who left the Viridian
Forest for Mahogany, waits beside Pryce for her last fight. Decisions are the user's (`~/Pokemon-GX/batch8-roadmap-fr.md`: "Mont Argenté (accord du
2026-12-03)", "Yellow"). **Debug ROM only** until Lot 16's flip (the release has no Johto map). Tests: `tools/gx/tests/johto/b16b_*`.

```mermaid
flowchart TD
    H["Route 22 hub (Kanto, region 0)<br/>west door, the guard of Route 28"] -->|"16 badges AND the Johto League:<br/>the guard steps away (toggle F8)"| R["gateway GATEWAY_TO_ROUTE_28"]
    R --> R28["Route 28 (Crystal) -> Mt. Silver outside -> the cave"] --> S["summit: Gold"]
    S -->|"won"| E["he leaves, the team is healed,<br/>one closing line, EVENT_L16B_GOLD_BEATEN"]
    S -->|"lost"| B["ordinary blackout; Gold stays"]
    L["Johto League won"] --> Y["Mahogany gym: Yellow beside Pryce (6, 3)"]
    Y -->|"talk: the secret if not told, the decision, the question"| F["class YELLOW, party 2 (level 68-72)"]
    F -->|"won"| D["EVENT_L16A_YELLOW_FINAL_DONE: the Kanto rumours stop"]
    F -->|"lost (CANLOSE)"| Y2["she heals the team, asks again"]
```

## The door to Mt. Silver

Crystal's `VICTORY_ROAD_GATE` guard checks the badges. GX's hub (`ROUTE_22_GATE`, [route22-hub.md](route22-hub.md)) already routes its west door to the gateway
`GATEWAY_TO_ROUTE_28` in the debug ROM and holds it shut with a guard; the roadmap's gate is stricter than Crystal's: **all sixteen badges and the Johto
League won** ("écart volontaire à Cristal"). `Route22GateWestGuardSteps` (`scripts/Route22Gate.asm`, debug ROM) runs every frame beside the east guard's
steps: `wObtainedBadges & wJohtoBadges == $FF` and `EVENT_JOHTO_BEAT_ELITE_FOUR`, then `HideObject` on `TOGGLE_ROUTE_22_GATE_GUARD_WEST` (`$F8`, appended,
shown by default: a save made before has the bit clear and needs no init event, like the east guard's and the Viridian trio's). The guard's own text already
says what is needed ("les 16 BADGES et avoir vaincu la LIGUE de JOHTO"). Route 28, Mt. Silver's outside and the cave rooms are Crystal's converted maps
(12.4); the mountain's wild data and trainers were already there. `b16b_silver` walks from the hub's west door to Route 28 and from the outside through
the cave's door, checks the connection offsets and that every warp of the area names an existing warp; the cave's rooms and Route 28's winding path are
not walked (the harness's search does not cross Route 28's ledges: it is Crystal's own map, covered by `b122_*` and `b124_walk`).

## Gold

Crystal's Red is replaced, in the one map where he stands (`SilverCaveRoom3`, `data/johto/story/SilverCaveRoom3.asm`), by **Gold**: silent ("..."), the music
fading as Crystal's script does, then the fight. The class keeps Crystal's key `RED` in the tables (the scripts say `R1CLASS_RED`, the party lists keep their
names) but is **Gold's** in everything the player sees (`r1_classes.GOLD_PIC`): the French name `GOLD`, the picture (Crystal's player picture
`gfx/player/chris.png`, 56x56 and four shades like the trainer pictures, so it passes the same converter) and a gold palette (`PAL_J_RED`, a row appended to
the Johto trainer palettes). The overworld picture is Crystal's `chris.png` sheet (`gfx/sprites/gold.png`, `SPRITE_R1_GOLD`, brown object palette), one more
story picture (`r1_sprites.STORY_PICS`).

**The team** (`r1_extra_parties.py`, `R1PARTY_RED_GOLD` = party 2 of the class, Crystal's Red party is still party 1, unused) is the manga's
(*Pokémon La Grande Aventure*, Gold, Silver and Crystal and after; Serebii's and Wikipedia's pages of Gold, read on 2026-12-05): Sudowoodo (his Sudobo, 75),
Ambipom (Aibo, 76), Mantine (Tibo, 76), Politoed (Polibo, 77), Togekiss (Togebo, 78) and **Typhlosion** (Explotaro, 82) as the ace. Crystal's Red has 73-81.
Pichu (a gift of Yellow in the manga) and Sunflora are left out: six places. Ambipom and Togekiss are the Gen 4 forms of the manga's Aipom and Togetic, which GX
has: the later manga shows them evolved. Items, natures and moves are legal in GX (`PARTY_MOVES | PARTY_MOVES_HI | PARTY_ITEM | PARTY_NATURE`).

- **Who is there.** An OBJECTS callback (`SilverCaveRoom3GoldCallback`) shows him once the Johto League is won and `EVENT_L16B_GOLD_BEATEN` is clear, and hides him
  otherwise. Crystal clears `EVENT_RED_IN_MT_SILVER` from its own Hall of Fame map, which GX does not use; deciding at every load also gives him to a player who won the
  League with a build of Lot 16a (no init event, nothing in the save to migrate).
- **Won.** Crystal's script goes on (he leaves, the party is healed), then `EVENT_L16B_GOLD_BEATEN` is set and a short French closing line is said ("Un vrai DRESSEUR
  ne s'arrête jamais..."). Crystal's `credits` command is not in the VM and the Kanto credits roll ends in a reset of the game: left out on purpose, the line is the
  "credits-style ending" the brief asked for if cheap.
- **Lost.** The ordinary blackout (Crystal's rule for Red; not `BATTLETYPE_CANLOSE`): the player wakes at the last heal point (the Mt. Silver Pokemon Center if he
  healed there), Gold is still at the summit, nothing is recorded.

## Yellow in Mahogany

The roadmap: "Acajou, près de Frédo (l'Homme Masqué du manga) après la Ligue de Johto; elle choisit de le suivre comme à la fin de l'arc du manga; combat final
(équipe évoluée, ~70)". She is in **Mahogany's gym**, beside Pryce, not in the town: the gym is a closed room whose sprite list already has Pryce's picture (a picture added
to the town would also be loaded by the three connected routes, `r1_sprites` gives a neighbour the pictures of its connections), and "près de Frédo" is then literal.

- **Who is there.** An OBJECTS callback (`MahoganyGymYellowCallback`) shows her at (6, 3), next to Pryce (5, 3), once the Johto League is won; she is never hidden again
  (the object is the 8th of the gym, appended: the 7 of Crystal's keep their index). Her picture is **the feathered one**, `SPRITE_R1_YELLOW_FEATHERS` (`gfx/sprites/yellow_feathers.png`,
  `tools/gx/gen_yellow_feathers.py`): the Kanto sheet plus a small plume of the manga's Lugia and Ho-Oh feathers on the right of the crown, in the six frames (a
  second overworld id was cheap through `STORY_PICS`; only the shades the sprite has, so the plume is a light tuft with a dark outline).
- **The talk.** If the player never heard the secret (`EVENT_YELLOW_REVEALED`, Kanto's flag) she tells it first, short, and sets it; then what the manga says
  of Pryce, the Masked Man of the ice ("Il porta jadis un masque de glace"): the old man does not need a mask any more and she refuses to let him leave alone ("Je le
  suivrai où qu'il aille"); then the question "Prêt?". NO leaves everything as it was; YES starts the fight. Her voice is a girl's from here on (the secret is told).
- **The fight.** Class `YELLOW`, **party 2** (debug ROM, `data/trainers/parties.asm` after party 1, which is the Kanto 55-60 and unchanged): the same six, evolved,
  levels 68-72, an item and a nature each, Chuchu last (and the manga's Surf for Pika): Butterfree 68, Raticate 69, Omastar 70, Golem 70, Dodrio 71, Pikachu 72.
  A generated battle as the forest's (`loadtrainer YELLOW, 2`: no trainer header, so no one-shot flag).
- **Won.** `EVENT_L16A_YELLOW_FINAL_DONE` is set (Lot 16a's: the three Kanto people stop saying she went to Mahogany; `b16a_rumours` covers those lines), her thanks and
  Pryce's farewell are said, and she stays beside him ("he is not left alone" is the epilogue). Later talks are a short farewell about the feathers.
- **Lost.** Not a blackout: `BATTLETYPE_CANLOSE` (16a's), she heals the party (white fade) and says to come back whenever; nothing is recorded, the question can be answered again.

## Ids (all appended, save-stable)

| What | Value |
|---|---|
| Toggle | `TOGGLE_ROUTE_22_GATE_GUARD_WEST` `$F8` (debug ROM) |
| Events | `EVENT_L16B_GOLD_BEATEN`, `EVENT_L16B_MAHOGANY_YELLOW_HIDDEN` (the gym object's visibility flag, driven by the callback): from the top of the free bits (`data/johto/event_allocation.json`, append only). Two lots that allocate from the top need a merge of that JSON (re-run the converter) |
| Objects | Mahogany gym 8 (Yellow) |
| Parties | `R1PARTY_RED_GOLD` = party 2 of `J_RED`; `YELLOW` party 2 (debug ROM) |
| Sprites | `SPRITE_R1_GOLD`, `SPRITE_R1_YELLOW_FEATHERS` (story pictures, after the 14b ones) |
| Class | `J_RED` (`$40`): name `GOLD`, picture `JRedPic` (Chris), palette `PAL_J_RED`; no id moved |

## Room, saves

ROM0 0 B, WRAM 0, no hook. A save made before has the toggle bit clear (the guard is shown), neither event set (Gold hidden, Yellow absent until the League is won, then
present: the callbacks decide at every load). CONTINUE is tested at the summit after a win, in the gym after the last fight.

## Deviations and notes

1. **Red is gone from the game's Johto side**: the class keeps its key but it is Gold's (the roadmap's decision). The Crystal party `RED1` stays in the lists, unused.
2. **No credits roll**: a line instead (above). 3. **Yellow's scene is in the gym, not the town** (sprite room, "près de Frédo"). 4. **The Mt. Silver walk is
partial in the test** (Route 28 and the cave's rooms are Crystal's converted maps, tested elsewhere). 5. **Post-game touches left out on purpose**: Crystal's
remaining 16-badge / League events are the phone rematches (the phone is parked, [script-vm.md](script-vm.md)) and Ho-Oh's Tin Tower (Lot 15's); nothing else
in Crystal's maps reads the League that GX can support without a new engine part. 6. **Risky for the review**: the story patch that replaces Crystal's `Red` block (its `credits` line goes with it), and the two OBJECTS callbacks that `appear` /
`disappear` objects whose visibility flags Crystal's own scripts also set (Gold's `disappear` after the fight sets `EVENT_RED_IN_MT_SILVER`; the callback also checks
`EVENT_L16B_GOLD_BEATEN`, so the two never disagree).

## Tests (`GX_WORKDIR=/var/tmp/gx/16b GX_VIDEO=0`)

| Test | Checks |
|---|---|
| `b16b_silver` | the toggle id, the guard in five states (Kanto-only, 16 badges without the League, the League with 15 badges either way, everything: gone), the hub's west door to Route 28, the connection with Mt. Silver's outside and its door to the first room, every warp of the area, Gold: hidden before the League, there after it, the fight (class, party 2, the six, levels, items, the name GOLD), the win (heal, closing line, flags), CONTINUE, a defeat (blackout, Gold still there) |
| `b16b_yellow` | absent before the League, present after it, the secret, the question (NO, then YES), party 2, the win (event, farewell), the later talk, CONTINUE, the defeat (no blackout, healed, asked again), Kanto's party 1 untouched, the feathered sheet is the generator's output |

Also run: `b16a_*` (the League, the rumours), `b14t_*`, `b124_converter`, `b14a_entry`, `b14s_sprites`, `b126_palettes`, `b15c_pryce`, `yellow/`.
