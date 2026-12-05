# Johto story, part B: Goldenrod to Olivine (Lot 14b)

Part B of Lot 14's story work makes Crystal's route from Goldenrod to Olivine (and Cianwood) playable in the debug ROM, with Yellow's two
Johto scenes of the roadmap (`~/Pokemon-GX/batch8-roadmap-fr.md`, "Yellow"). Part A (New Bark to Azalea) is another lane; part C (Route 42 to the Radio Tower, the Giovanni / Silver arc) is [johto-story-c.md](johto-story-c.md). Everything is
**debug ROM** except the two items (below); the Kanto side is untouched. Tests: `tools/gx/tests/johto/b14b_*`.

Crystal's own scripts already run since 12.4 and 14v; what this lot adds is (1) a way to **change the generated maps without losing
regeneration** (the story patches), (2) what the story needed that was not there (two key items, one engine fix), (3) the Yellow scenes,
(4) the parked Bug-Catching Contest behind one line, (5) French for the texts the official French lacks, (6) tests that play the area.

## Story patches: `data/johto/story/<Map>.asm`

The 224 maps are generated (`crystal_import/r1.py`, [johto-converter.md](johto-converter.md)) and never edited by hand: the next run would drop
the edit. A GX addition lives in a patch file named after the map; `crystal_import/r1_story.py` applies it to the generated text of that map
just before it is written. Committing source and output together keeps both in step (`b124_converter` runs the converter and fails if one
byte differs), and a patch whose anchor no longer exists (Crystal's source changed, or a rename) stops the converter with the file and the
anchor instead of silently doing nothing.

```mermaid
flowchart LR
    CR["pokecrystal map +<br/>French text"] --> GEN["r1.emit_map<br/>(generated text)"]
    GEN --> REN["label and constant renames<br/>(R1 prefix)"]
    REN --> APPLY["r1_story.apply<br/>data/johto/story/Map.asm"]
    APPLY --> OUT["data/maps/johto/r1/Map.asm<br/>(committed)"]
    APPLY -.->|"event names the patch uses"| EV["event allocation:<br/>free bits from the TOP"]
```

A patch file is plain assembly cut by directive lines (`;! ...`); a patch's body runs to the next directive, and patches run in file order.

| Directive | Effect |
|---|---|
| `;! after <line>` / `before` / `replace` | the body goes after / before / instead of the one generated line that is `<line>` (compared stripped; it must match exactly one) |
| `;! after-last <prefix>` | after the LAST generated line that starts with `<prefix>` (the end of a list: the objects, the `const` lines) |
| `;! replace-block <Label>` | the generated block `Label:` (to the next global label, `.local` labels included) is replaced by the body, which starts with `Label:` |
| `;! append` | new blocks (scripts, texts, movements) before the map's `_Blocks:` line |
| `;! sub <regex> ==> <text>` | `re.sub` (multi-line) on the whole map text, `\n` / `\t` in the text; it must match at least once |
| `;! drop <Label> ...` | removes these blocks (scripts and texts a patch makes useless); a missing block stops the run |
| `;! coord-events` | the body's lines are appended to the map's coord events (`SCENE_ALWAYS` = -1: a trigger of no scene) |

Rules that came out of using it: a patch file is not a "Kanto source" (`gx_source_labels` skips `data/johto/story`, or its labels got the
`R1` prefix and its own anchors stopped matching); a text block that a patch replaces with French leaves the English list
(`data/johto/english_texts.txt`); the event names that only a patch uses are allocated **from the top** of the free event bits (the bottom is
the converter's order), so a story name never takes a bit the converter would give Crystal's next event (Part B: `$9ec`-`$9ef`; the bit of
`EVENT_NEW_BARK_ARRIVAL_GREETED`, `$46a`, was allocated before the merge and is kept: the allocation is append only) and the two next to them).
New objects are appended after the map's last one (indices of the others never move: saves keep them) with their `const` appended too.

Files (the maps they patch): `BurnedTowerB1F`, `OlivineLighthouse6F` (Yellow), `Route35NationalParkGate`, `Route36NationalParkGate` (the
Contest), `BillsFamilysHouse`, `GoldenrodPokecenter1F`, `OlivineCity` (French). Test: `b14b_converter` (the six directives on a synthetic
map, the error cases, the files, the event bits).

## Unified story patches (Lots 14a + 14b merged)

Story A (New Bark to Azalea, [johto-story-a.md](johto-story-a.md)) and story B were written in parallel with two overlay mechanisms: A's
`tools/gx/crystal_import/story/<Map>.asm` (`;; sub`, `;; drop`, `;; coord_events`, labelled blocks that replace or add) and B's
`data/johto/story/<Map>.asm` (`;!` anchors). They are **one** now: B's, in `data/johto/story/`, with A's three extra directives (`sub`, `drop`,
`coord-events`, table above). B's was kept because it fails loudly on every kind of anchor (a line, a prefix, a block, the end of the map) and
because it already had the event rule and the English-list rule; A's labelled blocks (replace if the label exists, else add) became explicit
`replace-block` / `append`, so a Crystal change that renames a block is an error instead of a silent addition. A's seven files were ported
mechanically (the regenerated maps of A differ from before only by blank lines); there is one `r1_story.py`, one `apply(name, text, root)`
and one event rule: **names only a patch introduces take free bits from the top**. A's `EVENT_NEW_BARK_ARRIVAL_GREETED` keeps the bit it had
(`$46a`); nothing else of A or B collides (the allocation is a file, unique bits are tested by `b124_converter`).

The pictures follow 14w: a patch names an object's picture as `SPRITE_R1_<NAME>` (the converter renames Crystal's own only), and a picture
Crystal's map does not have is added in `r1_sprites.STORY_PICS` from GX's sheet (`gfx/sprites/<name>.png`): Jessie, James and Meowth for the
Slowpoke Well, **Yellow** (`SPRITE_R1_YELLOW`, palette green) for the Burned Tower B1F and the Lighthouse 6F. The hat feathers are drawn since Lot 16b for the Mahogany scene only (`SPRITE_R1_YELLOW_FEATHERS`, [johto-postgame.md](johto-postgame.md)); these two scenes keep the plain hat.

## Yellow in Johto (no battle)

The design is the roadmap's: Rosalia (Ecruteak) and the Olivine Lighthouse. Her sprite is the Kanto one (`SPRITE_YELLOW`), her voice the
boy-looking child's of [yellow.md](yellow.md): no feminine agreement and no name in either scene, so it reads the same whether or not the player
has met her in the Viridian Forest. She speaks of CHUCHU and the manga's empathy; she is not in a team scene (the roadmap has no fight here).

```mermaid
flowchart TD
    A["Burned Tower B1F: the player steps on (10, 6)<br/>Crystal's ReleaseTheBeasts"] --> B["the three beasts run away"]
    B --> C["NEW: Yellow arrives by the stairs,<br/>says what they felt, leaves"]
    C --> D["Crystal goes on: Eusine appears, the ladder, the events"]
    E["Lighthouse 6F: Yellow beside Amphy<br/>from the first visit"] --> F{"talk"}
    F -->|first| G["she calms him with CHUCHU:<br/>the remedy of IRISIA, to JASMINE's hand"]
    F -->|again| H["short reminder"]
    F -->|medicine in the bag| I["hurry, give it to JASMINE"]
    J["Jasmine cures Amphy (Crystal)"] --> K["NEW: Yellow says goodbye<br/>and walks off before Jasmine does"]
```

- **Burned Tower.** Yellow is the object after Eusine (index 9, hidden at every map load by an `OBJECTS` callback: no initial event, so saves
  made before this lot are fine). The scene is a `scall` inserted in Crystal's script after the beasts' run and before Crystal sets its own
  events; Eusine's lines and everything after it are Crystal's. `EVENT_BURNED_TOWER_YELLOW_SEEN` marks it.
- **Lighthouse.** Yellow stands at `(10, 8)` facing Amphy from the first visit (object 4, visible by default). Her three states follow the bag
  (`checkitem SECRETPOTION`) and `EVENT_OLIVINE_LIGHTHOUSE_YELLOW_MET`. The goodbye is `scall`ed from Jasmine's cure script just after
  "Je vais retourner a l'ARENE...": Yellow turns to the player, speaks, walks down to the stairs and is gone for good
  (`EVENT_OLIVINE_LIGHTHOUSE_6F_YELLOW`; the callback keeps her away after the cure, also after a CONTINUE).
- **Hat feathers.** The manga's Lugia and Ho-Oh feathers are **not drawn**: a second overworld sprite needs a new sprite id, and the ids after
  `SPRITE_YELLOW` (`$52`) are the sprite-lists lane's (14w) to give; a clash would have cost more than the feathers. A variant is one
  appended id, a 16x96 sheet like `YellowSprite` and the two object lines above, when that lane has landed.

## What the story needed

**Two key items.** `SQUIRTBOTTLE` (`$A6`, "CARAPUCE A O") and `SECRETPOTION` (`$A7`, "POTIONSECRET") follow `RAZOR_FANG`: they are key items
(never sold, tossed or held) in both ROMs. The converter's placeholder for every missing item was POTION, which made
`checkitem SECRETPOTION` true from the start (Jasmine would have taken any Potion) and `SQUIRTBOTTLE` the same for the Sudowoodo. The other 61
placeholders stay (the lot that writes the item list replaces them); the tests that pin `NUM_ITEMS` and the link block (`LAST_ITEM_90`, the
checksum of `EXT_11`) moved from `$A5` to `$A7`. The two ids come right after the last 9.0-era ones, so a save is not affected.

**One engine fix** (debug ROM only, `engine/overworld/movement.asm`, `CheckSpriteAvailability`). An NPC walking by `applymovement` onto a
cell outside the 10x9 screen read "invisible" every frame, was never updated again, and its movement never ended: the script (and the player)
waited for ever. Crystal's cutscenes do it (Jasmine leaves the Lighthouse by the top), so the cure scene soft-locked. A scripted NPC (movement
byte below `WALK`) now goes on, still undrawn. Found by the Lighthouse test (the cure never finished); the release ROM is unchanged by it.

**The Bug-Catching Contest is parked** (the specials are `SPECIAL_PARKED`, [script-vm.md](script-vm.md)). Both National Park gates keep their
ordinary NPCs every day (the contest officer is never shown, whatever the weekday) and their officer says one line, in French, that the
contest is suspended and the Park is open. The Park itself, Sudowoodo and the routes are Crystal's.

**French.** Crystal's texts are the official French wherever `pokecrystal-mobile-fra` has them. The ones it lacks that a player of this area
reads were English: the thirteen Pokecom Center visitors (Goldenrod), Bill's younger sister (her script gave out BILL's phone number: the
phone is parked, so she says her one useful line), the Battle Tower sign (Olivine). They are now French, in the tone of the official texts,
with the French names (ROUCOOL, GRANIVOL, LEO for Bill, DOUBLONVILLE, TOUR DE COMBAT); `check_text`: 0 lines too wide, the proofreading
tests pass. Left in English by decision: the unused texts of Cianwood, Route 36 and Route 45, and Violet's mobile texts (Part A).

## What plays

Checked with scripted runs on the real converted maps, from a debug session standing at each place ([tests](#tests)): Whitney (the fight, she
cries, Bridget's coord event, the badge and TM only after the walk away: Crystal's order), the flower shop's SQUIRTBOTTLE, the Sudowoodo
(no bottle: it shakes; with it: the question, the wild level-20 SUDOWOODO, the tree gone for good), Bill's EEVEE, the Dance Theater's SURF
(five girls' events), Morty (the closed gym before the Burned Tower, the badge after), the Burned Tower with Yellow, the Lighthouse with
Yellow, the pharmacy's SECRETPOTION, the cure, Jasmine's badge, Chuck's boulder and badge. The Johto badge bits are Crystal's:
Plain 2, Fog 3, Mineral 4, Storm 5. A "talk to everyone" pass (`StorySession.talk_to`) over 26 indoor maps of the area (Goldenrod's houses,
Dept. Store 1F-6F and roof, Game Corner, Radio Tower 1F-5F, Ecruteak, Olivine, the Lighthouse floors, Cianwood) found no hang, no stray
warp and no crash; the NPCs that say nothing are Crystal's "says nothing" objects and the ones behind scripts that wait for a day or an event.

## Deviations and notes

1. **Yellow's sprite has no feathers** (above). 2. **Items**: two real, 61 still POTION. 3. **A parked feature stays parked**: the Contest, the phone, the
Radio Tower's lucky-number show and Buena's quiz (Radio Tower 1F-2F), the Game Corner games, the Magnet Train, the Battle Tower: they do
nothing, the var reads 0 (the list per map is `b14v_stubs`). 4. **`wObtainedBadges` in the debug boot is 127**: the debug state has Kanto's badges, which is what
the Johto gates need; the tests compare it before and after instead of assuming 0. 5. **One battle a session** (the harness cannot win a second
one): Whitney, Sudowoodo, Morty, Jasmine and Chuck are one test each.
6. **Risky spot for the review**: the movement fix reaches every scripted NPC of the debug ROM (the Kanto maps are unaffected: the release is
the same bytes there, and the debug Kanto scripts walk on screen); an NPC that walks far off screen and the screen-edge wrap of the 8-bit
sprite coordinates were looked at only for 2-6 cells.

## Tests

`tools/gx/tests/johto/` (debug ROM; `GX_WORKDIR=/var/tmp/gx/14b GX_VIDEO=0`): `b14b_converter` (patch directives, files, event bits, items),
`b14b_yellow` (both scenes, Eusine after her, the three Lighthouse states, the cure, CONTINUE in both maps), `b14b_goldenrod` (Whitney,
flower shop, both park gates on two weekdays), `b14b_sudowoodo`, `b14b_bills`, `b14b_ecruteak` (Surf, the closed gym, Morty),
`b14b_olivine` (pharmacy, Jasmine), `b14b_cianwood` (Chuck). Helper: `tools/gx/b14b_session.py` (`StorySession`: `talk_through`, `talk_to`,
`play`, `until_event`, `reload` = save and CONTINUE, `wait_free` closes the shop menus and stray follower boxes the test's own keys opened).
Items touched the pins of `b93_layout`, `b110_v6_freeze`, `b99_link_unit`, `b116_link_unit`, `b71_data`, `b84_mints`, `b115d`, `b13a_data`.
