# Status screen, page 3 "INFOS" and the capture ball (Batch 9, step B9.7)

Page 3 shows what Batch 9 added to a Pokémon: the **held item**, the **ball** it was caught in and its **ability** with a
three-line description. It follows page 2 (moves and experience): **A** on page 2 opens it, **B** leaves as before, and
**A** or **B** closes page 3. Decisions: [D10 and D14 of the plan](batch9-plan.md#d10--où-montrer-objet-ball-et-talent).
Data: [save-v5.md](save-v5.md) (the bytes), [abilities.md](abilities.md) (names and descriptions).

```
         MEWTWO         ♀★      row 1 the name; row 0 right: the gender (18,0) and the shiny star (19,0), as on pages 1-2
 [pic]   BALL/                  row 3, the ball's name on row 4 (11 tiles at most)
         SAFARI BALL
 OBJET/RESTES                   row 7, the item at column 7 (13 tiles at most: ends on column 19); "---" for none
                                row 8 empty
 TALENT CACHE/                  row 9 (TALENT/ for a normal ability)
┌──────────────────┐            row 10
│TENSION           │            row 11, the name (13 tiles)
│(Actif en MODERNE)│            row 12: only under the GEN 1 rules (18 tiles), empty otherwise
│                  │            row 13: always empty, it separates the header from the text
│L'ennemi est tendu│            rows 14-16, the description (3 x 18 tiles)
│et ne peut plus   │
│manger de BAIE.   │
└──────────────────┘            row 17
```

**BALL is stacked** (label on row 3, name on row 4) while OBJET is inline, because of the width: the column right of
the picture has 11 tiles (columns 9-19) and `BALL/SAFARI BALL` needs 16. Stacking OBJET too would cost the row that
separates the note from the description. The picture takes rows 0-6, so OBJET sits on the free row 7 under it.

The page is drawn over a cleared screen with the picture of page 1, so a longer name never meets the frame. The widest
strings are checked by the test against the ROM tables (every ability, every item).

## Rules

| Field | What it shows |
|-------|---------------|
| OBJET | the item name; `---` (the French Crystal wording, `stats_screen.asm`) for 0 and for any byte that is not an item of this game (past `NUM_ITEMS`: the floors, the machines, a byte of another version) |
| BALL | the name of the item of the code in `MON_BALL` bits 0-3. A code of 5 or more (the Johto codes of Batch 11, or a byte no version wrote) is a POKé BALL, and so is 0, the code of every Pokémon older than save v5, of gifts and of in-game trades. The reserved bits 4-7 are ignored. The routine never indexes past the 5-entry table |
| TALENT | `GetMonAbility` of the struct. `TALENT CACHE/` when the slot is the hidden one **and** the species' hidden ability is the one shown: a slot that falls back to ability 1 (no hidden ability, or its stage not built) is a normal `TALENT/` |
| no ability | a struct without species (species 0, `$FF`, past the table; the egg's row of `MonAbilities`): a plain `TALENT/` label, `---` as the name, no description and no GEN 1 note |
| marks | the gender (18,0) and the shiny star (19,0), drawn by `StatusScreenMarks` like pages 1 and 2 |
| note | GEN 1 rules: abilities do nothing, so row 12 says "(Actif en MODERNE)" (D10), between brackets so that it reads as a note and not as the first line of the description. Items work under both rule sets (D3) and carry no note |
| egg | none. An egg has its own one-page screen (`EggStatusScreen`) and `StatusScreen2` returns at once for it: it holds nothing, has no ball to show and no ability |

## How it is wired

```mermaid
sequenceDiagram
    participant S as StatusScreen2 (bank $04)
    participant H as StatusScreenPage3Hook ("Abilities")
    S->>H: gxhook HOOK_STATUS_PAGE3 (replaces WaitForTextScrollButtonPress, 3 B -> 2 B)
    H->>H: WaitForTextScrollButtonPress (page 2 as before)
    alt B (or A and B together)
        H-->>S: ret: StatusScreen2 fades out as it always did
    else A
        H->>H: fade, clear, name and marks, ball, item, ability box, picture, fade in
        H->>H: wait for A or B (no blinking arrow: it would sit on (18,16), the last tile of description line 3)
        H-->>S: ret
    end
```

- The code shares the section `"Abilities"` (`engine/pokemon/status_page3.asm`, included by `main.asm`): `PlaceString`
  reads the ability names and descriptions with plain pointers, and `GetItemName` switches to the item data itself.
- **Why a hook:** the hook costs 2 bytes in a tight bank and keeps every register. The site is after the last
  VRAM write of page 2 and the dispatcher never touches `rWBK` (see [hooks.md](hooks.md)).
- The routine writes the tile map with `hAutoBGTransferEnabled` off and turns it back on, like page 2. It redraws the
  picture with `LoadFlippedFrontSpriteByMonIndex`, because page 2 prints its experience digits from column 7, inside the picture's area.

## The ball recorded at capture

```mermaid
flowchart LR
    I[ItemUseBall<br/>wCaptureBall = wCurItem] --> A{party full?}
    A -->|no| P[AddPartyMon]
    A -->|yes| B[SendNewMonToBox]
    P --> W[WriteNewMonNature, NEW_MON_CAUGHT]
    B --> W2[WriteEnemyMonNature, NEW_MON_CAUGHT]
    W --> N[InitMonGXBytes]
    W2 --> N
    N --> G[GetNewMonBall<br/>item to code, wCaptureBall = 0]
    G --> X[byte 25]
```

- `ItemUseBall` stores the item thrown in `wCaptureBall` (the plan's optional WRAM byte) as soon as the throw is allowed
  (`wCurItem` is a union with `wCurPartySpecies`, so it does not survive until the new Pokémon is built).
  A failed throw leaves it set; only a new Pokémon of the origin `NEW_MON_CAUGHT` uses it up, and the next throw overwrites it. Safari balls are thrown through the same routine
  (`wCurItem` = `SAFARI_BALL`), so they record code 4.
- `GetNewMonBall` (`engine/pokemon/new_mon_ball.asm`) is called by `InitMonGXBytes` for every new Pokémon. For the origin
  `NEW_MON_CAUGHT` it **always clears** `wCaptureBall`, and it maps the item through `BallCodeItems` (POKé, SUPER,
  HYPER, MASTER, SAFARI in code order) only during a wild battle (`wIsInBattle` = 1, the Safari too); an item that is no
  ball is a POKé BALL. Every other origin writes 0, as before. The party-full case needs nothing more:
  `SendNewMonToBox` reaches the same routine.
- **A gift sent to a box is also `NEW_MON_CAUGHT`** (`SendNewMonToBox`, from `GivePokemon` with a full party: LOKHLASS,
  EVOLI, the fossils...). It happens outside a wild battle, so it is not a capture: it gets 0, whatever a failed throw
  (a flight, a KO, a ghost, a fled Safari Pokémon) left in `wCaptureBall` (review B9.7, I1).
- `BallCodeItems` serves the status page too (the ball's name is the item's name), through `GetFarByte`.
- **The cable (`NEW_MON_LINK`) still writes 0**: the interface is B9.9's, which can read the received byte 25 there
  (`wLoadedMon` holds the received struct) and keep codes up to 4.

### The egg: `GetEggBall` / `HOOK_EGG_BALL` (for B9.6 and B9.10)

The egg path is `InheritEggBall` in `breeding.asm` (B9.6), which calls this hook; B9.10 uses the same rule:

```asm
	ld a, [parent's byte 25]   ; the parent that gives the species: the female, or the one that is not a DITTO
	gxhook HOOK_EGG_BALL       ; a = the egg's ball code; bc, de and hl are kept
	; ... after AddPartyMon / the box copy has run (InitMonGXBytes wrote byte 26, the species' high byte, there):
	ld [egg's byte 25], a
```

The code is the parent's, except MASTER BALL (gen 7 rule: an egg is never in a Master ball) and any code this game has
no ball for, which become POKé BALL. The reserved nibble is dropped. A `callfar` would lose `a`, which is why it is a hook.

## Tests

| Script | What |
|--------|------|
| `status-screen/b97_page3.py` | unit: every ability that can show (name, description from the ROM tables) through `StatusPage3Ability`, both rule sets, the frame and margins intact; the 16 ball codes and their high nibble, every item number and the numbers that are not items; the derived, fallback and hidden slots. Through the UI: old Pokémon, each ball, a code past the table, a bad item, the longest item, the GEN 1 note, the longest ability name and the widest description, a battle, a PC box Pokémon, B on page 2, an egg. Contact sheet `~/Images/pokemon-gx-tests/b97/b97_review_sheet.png` |
| `held-items/b97_ball.py` | `ItemUseBall` in a wild battle with each ball (party, party full to the box, both rule sets, Safari): byte 25, byte 26, nature byte; `wCaptureBall` used up; a failed throw, then a gift for a full party (box byte 25 = 0); `GetNewMonBall` by origin and by `wIsInBattle`; `GetEggBall` for the 256 bytes |
