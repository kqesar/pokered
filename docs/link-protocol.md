# Link cable protocol (GX 12.0)

What the Cable Club exchange carries between two Game Boys, from Red / Blue / Yellow up to GX 12.0, and what each build does
with the part it does not understand. The party is sent as it lies in WRAM, so every extension has to hide in bytes that the
older builds read as something else or not at all. History: the side channel and its parser are in
[natures.md](natures.md#link-cable-b76) (B7.6), the extension block in [natures.md](natures.md#extension-block-80) (8.0),
the item, ball and slot fields here (B9.9). Code: `engine/link/link_gx.asm`, `constants/serial_constants.asm`.

11.0 (Lot 11.6) adds the species and moves of 256 and above to the wire, see [Link v6](#link-v6-110) below: entry byte 4 of the side channel carries
their high bits, and the extension block grows to `n = 7`. The sections up to there describe 9.0 and 10.0, which are unchanged on the wire.

## The layers

```mermaid
flowchart TB
    subgraph list["200-byte patch list that is sent"]
        direction LR
        A["0-149<br/>stock patch list<br/>(two parts, two $FF)"] --> B["150-184<br/>v4 side channel 'GX4'<br/>35 bytes"] --> C["185-194<br/>extension block 'GXE'<br/>10 bytes (10.0)"] --> D["195-199<br/>zeros"]
    end
    G11["GX 11.0"] -. reads 7 payload bytes .-> C
    R["Red / Blue / Yellow"] -. stops at the 2nd $FF .-> A
    G7["GX 7.0"] -. stops at the channel sum .-> B
    G8["GX 8.0"] -. reads payload byte 0 .-> C
    G9["GX 9.0 / 9.0.1"] -. reads 4 payload bytes .-> C
    G10["GX 10.0"] -. reads 5 payload bytes .-> C
```

| Layer | Offset | Added by | Read by |
|-------|--------|----------|---------|
| Party in Gen 1 format (bytes 17-26 = five stat exp) | the party block | Red | everybody |
| v4 side channel: 5 bytes per Pokémon: Sp. Def EV, nature byte, 3 reserved | 150, 35 bytes | 7.0 | 7.0, 8.0, 9.0 |
| Extension block: the last move ID | 185, 6 bytes | 8.0 | 8.0, 9.0 |
| Extension block, `n = 4`: last item, ability slots | 185, 9 bytes | 9.0 | 9.0, 10.0 |
| Extension block, `n = 5`: the data level | 185, 10 bytes | 10.0 | 10.0 |
| Side channel entry byte 4 and extension block `n = 7`: the high bytes of species and moves, and the highest of each that the sender knows | 150 (entry byte 4), 185, 12 bytes | 11.0 | 11.0 |

A layer an older build does not know sits where it never looks: 7.0 stops at the channel's sum byte, and the stock
unpatch loops of every build stop at the second terminator. The channel's header and version never changed (7.0 compares
all 4 header bytes and the sum covers the version), so **8.0 and 9.0 look like 7.0 to a 7.0 partner**.

## What 9.0 sends (10.0 adds one byte, below)

**Side channel entry, 5 bytes per Pokémon** (the 3 bytes that 7.0 and 8.0 sent as 0):

| Byte | Content | Sanitised before sending |
|------|---------|--------------------------|
| 0 | Sp. Def EV | clamped to 252 |
| 1 | nature byte, `$80`-`$98` | the ability slot (bits 5-6) is **removed**: an 8.0 accepts `$80`-`$98` only and would derive another nature |
| 2 | held item (struct byte 24) | above `NUM_ITEMS` (`$A1`) becomes 0, so a hacked byte can never be `$FD`-`$FF` |
| 3 | ball (struct byte 25) | `& BALL_MASK` (the high nibble is reserved) |
| 4 | struct byte 26 | always 0 |

**Extension block** (`n = 5` since 10.0, `n = 4` for 9.0 and 9.0.1; 10 bytes, the sum is 7 bits over `n` and the payload):

| Payload byte | Content |
|--------------|---------|
| 0 | last move ID known (`NUM_ATTACKS`), unchanged since 8.0: `$C0` (HIDDEN_POWER) for 8.0, `$C5` (ATTRACT) for a 9.0 since B9.12 |
| 1 | last item ID known (`NUM_ITEMS`) |
| 2 | ability slots of Pokémon 1-3: bits 0-1, 2-3, 4-5 |
| 3 | ability slots of Pokémon 4-6, the same |
| 4 | **data level** (10.0): 1 = modern types and base stats (see below); 0 would mean the Gen 1 data |

The slots are not in the channel because bits 5-6 of the nature byte would break an 8.0 (above), and not in byte 4 of the entry
because the extension block is the place a new build can be recognised by length. `n >= 4` **is** the "I am a 9.0" signal, `n >= 5` the "I am a 10.0" one. The whole
exchange is 150 + 35 + 10 = 195 bytes of 200 (`ASSERT` in `serial_constants.asm`). No byte is `$FD`-`$FF`: items, balls
and slots are bounded as above, and the sum is masked to 7 bits.

Our own party is encoded in place and restored from `wLinkOwnSideChannel` (item, ball) and from the block we sent (slots), so
it comes back **byte for byte**: a session never changes our own Pokémon. Only a value that cannot travel (an item above `$A1`,
the ball's high nibble, byte 26) is repaired, the same way a hacked EV is clamped.

## What 9.0 does with what it receives

```mermaid
flowchart TD
    A[FindLinkSideChannel] -->|no channel| N[Red / old GX: item 0, ball 0, slot 0, shared item 0]
    A -->|channel| B[FindLinkExtension]
    B -->|no valid block, or n < 4| O[7.0 / 8.0: item 0, ball 0, slot 0, shared item 0<br/>shared last move: BF or the 8.0 byte]
    B -->|n >= 4| C[9.0: shared item = min of both ends, slots read]
    C --> D{each Pokémon}
    D --> E["item kept if 1 <= item <= shared item<br/>and holdable (IsItemHoldable, as OBJET)"]
    D --> F["ball kept if < NUM_BALL_CODES"]
    D --> G["slot ORed into the nature byte; byte 26 = 0"]
```

| Partner | `wLinkSharedLastItem` | Item | Ball | Ability slot | Trade refused |
|---------|-----------------------|------|------|--------------|---------------|
| 9.0 | `min(NUM_ITEMS, its byte 1)` | kept if holdable and at most that | kept below 5, else 0 | its slot | a move above `wLinkSharedLastMove` |
| 8.0 (`n = 1`) | 0 | 0 | 0 (POKé BALL) | 0 (derived) | the same, **and any Pokémon that holds an item** |
| 7.0 (no block) | 0 | 0 | 0 | 0 | the same, and Hidden Power |
| Red / Blue / Yellow | 0 | 0 | 0 | 0 | the same as 7.0 |

- A block with `n` of 1-3 is an 8.0's: only the last move is read. A block with `n > 4` (a later build) is read as 9.0 from its
  first 4 bytes (`LINK_EXT_MIN_V9`, distinct from the length we send, `LINK_EXT_PAYLOAD_LENGTH`), so the block can grow again.
- "Holdable" is B9.6's `IsItemHoldable`, the same rule as OBJET: not a key item (badges, the Bicycle), not a Mega Stone, not COIN, not
  a floor or a TM. A struct that carries one (a hacked partner) loses it on receipt, and the trade check treats such a byte on our side
  as "holds nothing" (no refusal). `wLinkSharedLastItem` is also the bound of the check, so an older 9.x build that knows fewer items never
  receives one it cannot name.
- **Our own party is exempt**: while it is decoded `wLinkSharedLastItem` holds `LINK_ITEMS_TRUSTED` (`$FF`), so nothing of ours is
  taken away by a rule that a later step of the game might change.
- **Hidden ability and ball are lost** with an older partner, in both directions: our slot never reaches an 8.0, and what an
  8.0 sends has none. A Pokémon that goes to an 8.0 and comes back (another trade) returns with slot 0 and ball 0. That is the price of
  the compatibility: an 8.0 refuses any nature byte outside `$80`-`$98`.

### The refusals

`CheckLinkTradeMon` runs when the player picks a Pokémon to trade, before anything is sent. It looks at the 4 moves, then at the item.

| Case | Text (2 pages in the Cable Club box) |
|------|--------------------------------------|
| a move above the partner's last one | "Le jeu de ton ami / ne connaît pas" ; "*MOVE NAME*: / échange refusé." |
| an item above `wLinkSharedLastItem` (any item for an older partner) | "*NICKNAME* / tient un objet." ; "Retire-le avant / l'échange." |

The move is **named** since 9.0 (the 8.0 text hard-coded PUISS. CACHEE, but B9.12 adds five moves that an 8.0 does not know). Since B9.12
a 9.0 sends `$C5`, so against an 8.0 (`$C0`) `wLinkSharedLastMove` is `$C0` and a Pokémon that knows DANSE PLUIE, ZENITH, TEMPETESABLE,
CHUTE NEIGE or ATTRACTION is refused in a trade and keeps a Colosseum battle from starting, exactly as PUISS. CACHEE is for a 7.0: no
new code, the guard compares every move with the shared last one. Metronome rerolls a draw above it, on both sides (the shared random
list stays aligned). The longest name, TEMPETESABLE (12 letters), fits the refusal text (14 tiles with the colon). The
Colosseum (`CheckLinkBattleParty`) refuses on moves only, with the same text ending "combat annulé." **There is no refusal for
items in a link battle**: held items and abilities are off there (`HeldItemsActive` and `AbilitiesActive` both test `wLinkState`; `b99_link_battle` and `b98_link_off` check it), so both Game Boys compute the same battle whatever the partner's version.

### The received Pokémon

`DecodeLinkMon` copies item and ball from the channel; `FinishLinkParty` checks them and adds the slot. `_AddEnemyMonToPlayerParty` then
calls `InitMonGXBytes` with the origin `NEW_MON_LINK`, which keeps bytes 23-25 as they are (the slot, item and ball are already right)
and writes byte 26. `GetNewMonItem` / `GetNewMonBall` are not asked for a cable Pokémon.

## Link v6 (11.0)

Lot 11.6. The party struct does not grow (the species' high byte is struct byte 26, the high bit of each move is bits 4-7 of byte 25: [save-v6-plan.md](save-v6-plan.md)), and
the Gen 1 block that the wire carries has no room for either, so both go where 9.0 put the other GX fields. Code: `engine/link/link_gx.asm`, `engine/pokemon/new_mon_gx.asm`.

```mermaid
flowchart LR
    own["our struct: byte 25 = ball | move bits << 4, byte 26 = species high"] -->|EncodeLinkMon| e4["entry byte 4 = (move bits << 3) | (byte 26 & 7), at most $7F"]
    e4 --> wire["side channel, offset 150: any older build skips byte 4"]
    wire -->|DecodeLinkMon| rx["the partner's struct: byte 25 / 26 from entry byte 4"]
    rx -->|"FinishLinkMon, LinkBoundBigIds"| ok["kept only up to min(ours, theirs) of the advertised bounds, else 0"]
    own -. "wLinkOwnSideChannel" .-> back["our own party: restored whole, whatever the partner"]
```

**Entry byte 4** was "always 0" in 7.0 to 10.0 (7.0 and 8.0 skip entry bytes 2-4, 9.0 and 10.0 skip byte 4 and write byte 26 = 0: decoded with the real 7.0, 8.0, 9.0 and 9.0.1 ROMs in the 11.0 review, and with the
real 10.0, 9.0.1 and 8.0 ones in `link-v6/b116_link_pair.py`). It is now `(the four move bits << 3) | the species' high byte`: at most `$7F`, so never `$FD-$FF`; the sum covers it as before.
The old partners therefore see our party exactly as before, with the low bytes of the species and moves only.

**Extension block, `n = 7`** (12 bytes at 185, the exchange is 150 + 35 + 12 = 197 of 200). **Deviation from the frozen plan** (`n = 6`, bytes 4 and 5): 10.0 shipped with the
data level at payload byte 4, and a 10.0 reads that byte, so the species bound would have been read as a data level (and a bound of 0, the release, as "Gen 1 data": another battle).
The new bytes follow it:

| Payload byte | Content |
|---|---|
| 0-3 | as 9.0: last move `$C5` (stays: a 9.0 reads it as its bound), last item, ability slots |
| 4 | data level (10.0), `LINK_DATA_LEVEL` = 1 |
| 5 | highest species id above `$FF` this build knows, minus `$FF` (0 = none; at most `$7F`, so `$17E` is the highest a block can name) |
| 6 | the same for moves (`$47` for `$146`) |

`n >= 7` (`LINK_EXT_MIN_V11`) is the "I am an 11.0" signal, as `n >= 4` was for 9.0 and `n >= 5` for 10.0; 8.0, 9.0 and 10.0 accept any `n` below 11. The 12.0 release advertises `$5F` and `$47`
(`LINK_LAST_SPECIES_HI` = `$0101` + `NUM_NEW_SPECIES` (94) - 1 - `$FF`, and `LINK_LAST_MOVE_HI` for the 70 new moves of Lot 13), so two 12.0 builds trade the new species and moves; an 11.0 partner or Red sends no such block and the bound is 0 (the debug ROM, with its 3 test species, sends 4 and `$47`; the 11.0 and earlier builds advertised 0 and 0). The bounds in play are `min(ours, theirs)`: `wLinkSharedLastSpeciesHi` (the spare byte of W1's species range) and
`wLinkSharedLastMoveHi`, 0 for every partner without an `n >= 7` block.

| Partner | Species of 256+ | Moves of 256+ | Kanto moves, items, ball, slot |
|---|---|---|---|
| 11.0 or later | `$01xx` with `xx` below the shared bound | a move whose low byte is below the shared bound | as 9.0 |
| 10.0, 9.0 / 9.0.1 | refused | refused | as 9.0 |
| 8.0, 7.0, Red, Blue, Yellow | refused (and the Gen 1 rule: no species outside Red's 151) | refused | as before |

The refusals are the existing ones (the "ne connaît pas" text, with the move or the species named), in `CheckLinkTradeMon` (the choice, before anything is sent) and `CheckLinkBattleParty`
(before the battle starts). The Pokémon Center attendant no longer refuses (it did from 11.4 b to 11.6 for every partner, because the wire was 8-bit): the partner is unknown there, and the party
list goes out with low bytes, which an old partner shows as another species in its trade list but cannot pick. Our own side refuses what the partner cannot take.

**Received Pokémon.** `DecodeLinkMon` puts the entry's two parts in byte 26 and in bits 4-7 of byte 25; `FinishLinkMon` (`LinkBoundBigIds`) clears a species high byte and each move bit that
the shared bounds do not cover (a conforming partner never sends one, because it refuses its own party first; this guards against one that does not), and `InitMonGXBytes` keeps byte 26,
the move bits, the item and the ball for a Pokémon that arrives by cable (`NEW_MON_LINK`).

A species `$0100` or a move `$100` is no id (the first new ones are `$101`): the guards treat low byte 0 as unknown (review M3). **Asymmetric refusal (review M5).** Each side checks only its own party against the shared
bound, so a later build with a bound above 11.0's facing the 11.0 release refuses its own 256+ party and returns to the room while 11.0 starts the battle and waits (the old Red / 8.0 pattern); both sides hold the same
minimum bound, so each could also refuse for the partner's party and both would stop together. A design choice left as it is. **The trade animation (review I1):** `TradeCenter_Trade` sets
`wTradedPlayerMonSpeciesHi` and `wTradedEnemyMonSpeciesHi`, so the picture, cry, palette and names of a 256+ species are right on both Game Boys.

**Our own party comes back whole (review I3).** Byte 25 and byte 26 of our structs are overwritten by the squares of the Sp. Atk EV on the wire; `wLinkOwnSideChannel` keeps entry byte 4
and `DecodeLinkMon` restores both from it, for every partner (Red included). Before 11.6, 9.0's decoder masked the nibble and wrote byte 26 = 0 for our own party too, so every Cable Club
session would have stripped the 9-bit moves and the species high bytes. A value that cannot travel is repaired as a hacked EV is (a species high byte above 7 is masked).

**Ghost on the wire, again.** The known limit above (GX's Ghost id `$1B` reaches Red as a type it has no name for) stays. The idea of choosing the id after a pre-exchange handshake does not fit:
`EncodeLinkParty` runs before the first byte is exchanged, and the only traffic before the party is the stock random-number list. A marker in it could tell an 11.0 from the rest, but not
Red from 9.0.1 or older GX, which also send nothing, and a GX 9.0.1 that read `$08` computes another battle (DARK). Translating would need to know the partner is Red.

**Tests.** `natures/b116_link_unit.py` (the block bytes, our own party back whole with nine kinds of partner, the partner's structs against the model within every bound, the two guards),
`link-v6/b116_link_pair.py` (two emulated Game Boys: 11.0 with 11.0 trades a 256+ species for another and fights with 256+ species and moves, the views mirroring turn by turn, the high bits of the moves in play included, and the trade animation of both 256+ species checked; by default also against 9.0.1 and 8.0 (`11-901`, `11-80`); 11.0 against the
real 10.0, 9.0.1, 8.0 and pret's Red refuses a 256+ species and a 256+ move in the trade and the Colosseum and still trades a Kanto Pokémon), and the older link tests, whose models now
include the `n = 7` block (`link_tools.ext11`, `ext_bounds`, `decode_struct(..., bounds=)`).

## Tests

`natures/b99_link_unit.py` (encode, decode, sums, no `$FD`-`$FF`, every partner kind and bad block against `link_tools.py`),
`natures/b99_link_trade.py` (9.0 to 9.0, 9.0 against the real 8.0 release build, against Red; screenshots of the refusal in
`~/Images/pokemon-gx-tests/b99/`), `moves/b912_link_refusal.py` (B9.12: each of the five new moves refused against `$C0`, named in the text, accepted against `$C5`; HIDDEN_POWER refused against `$BF` as before). `b76_*` and `b93_nature_bits.py` cover the layers underneath.

## Types and stats, the data level (10.0)

Since 10.0 every species has the types and base stats of the current games. The wire cannot say "FAIRY" to an older build, so:

- **The party goes on the wire with the Gen 1 types** of the seven species whose types changed (Clefairy, Clefable, Jigglypuff, Wigglytuff
  NORMAL, Mr. Mime PSYCHIC, Magnemite, Magneton ELECTRIC): no partner ever reads a FAIRY or STEEL byte from us. We encode before we know who
  is on the other end, so this never depends on the partner. Stats travel as computed.
- **The data level** (payload byte 4 of the block) tells a partner that we hold the modern data. Both Game Boys compute the whole
  battle locally, so they must read the same bytes: the level they **share** is `min(ours, theirs)`, and a partner without the byte (9.0.1
  and older, every build that sends `n < 5`) counts as 0. Level 1 is the only level there is; 0 never goes on the wire, and a later build
  that sends a higher number is read as 1.
- **The shared level lives in `wLinkGXPartner`**, which already held 0 (no GX channel: Red / Blue / Yellow) or 1 (a GX channel): it is now
  `LINK_PARTNER_GX + level`, so **2 = a partner whose data level is 1 (a 10.0)**. Every older reader of the byte tests it with `and a`
  and is unchanged (the trade keeps the partner's happiness for 1 and 2). Not saved, 0 bytes of WRAM.

```mermaid
flowchart TD
    A[FindLinkExtension] -->|n < 5, or byte 4 = 0| L0["level 0: wLinkGXPartner = 1"]
    A -->|n >= 5 and byte 4 >= 1| L1["level 1: wLinkGXPartner = 2"]
    L1 --> D["DecodeLinkParties: RefreshEnemyTypes<br/>the partner's party gets its species' types"]
    L1 --> C["Colosseum: LinkBattleGen1Types skipped<br/>our party keeps the modern types"]
    L1 --> K["CriticalHitTest: LinkGen1BaseSpeed skipped<br/>the modern base Speed"]
    L0 --> G["Gen 1 fallback: the partner's types as sent,<br/>LinkBattleGen1Types on ours, Gen 1 base Speed"]
```

| Pair | Types in the battle | Base Speed (crits) |
|------|---------------------|--------------------|
| 10.0 with 10.0 | modern on both sides | modern |
| 10.0 with 9.0.1, 9.0, 8.0, 7.0 | Gen 1 for the seven species (as 10.0 shipped without the level) | Gen 1 |
| 10.0 with Red / Blue / Yellow | the same | Gen 1 |

### Move data and type chart (10.0 fix)

The data level above covers species data only. The **move table and the type chart** are not on the wire either, and GX has modern power,
type and accuracy for 44 moves, a Gen 6+ chart (other pairs, other order of the pairs) and no Defense halving for EXPLOSION / SELFDESTRUCT,
so against Red / Blue / Yellow the two Game Boys computed different damage (THUNDERBOLT and ICE BEAM: 95 power there, 90 here). The partner kind
decides, from `wLinkGXPartner`, during a battle (`wLinkState` = `LINK_STATE_BATTLING`):

| `wLinkGXPartner` | Partner | Moves, chart, Explosion |
|------------------|---------|-------------------------|
| 0 | Red / Blue / Yellow | pret's, for both sides (`engine/link/link_gen1.asm`, three `HOOK_LINK_GEN1_*` hooks) |
| 1 | GX 7.0 to 9.0.1 | GX's (identical in all those builds, checked against each real build) |
| 2 | GX 10.0 | GX's |

**Type ids and species on the wire to Red** (measured with the two-emulator pair against `pret/master`, `type-chart/b106c_link_pair.py`):

- **GHOST is `$08` in Red and `$1B` in GX** (GX's `$08` is DARK, since the Gen 2 type layout). The wire carries `$1B` to every partner, so Red stores a
  traded or battling Gastly / Haunter / Gengar with type `$1B`, a byte it has no name or chart row for (no STAB, neutral, "special" in the Gen 1
  split), as every GX since 7.0 did. It cannot be translated to `$08`: the party is encoded before the partner's kind is known (`EncodeLinkParty`
  runs first; the partner's side channel arrives after the party block, and Red, 9.0.1 and older GX send nothing before it that tells them apart),
  and a GX 9.0.1 or older that read `$08` would see a DARK Pokémon and compute another battle. So the battle is made consistent instead: the
  tables above carry **Red's ids** (`GEN1_GHOST` = `$08`), a GX Ghost (`$1B`) is inert on both Game Boys as it is on Red's, and a Red Ghost (`$08`) is a
  Ghost on both. The sweep leads with a Gengar on each side.
- Red's Gengar in a trade becomes GX's (`$1B`, POISON) on arrival (`_AddEnemyMonToPlayerParty`); in the Colosseum the 10.0 holds it with Red's ids.
- **Species GX added** (any index whose Pokédex number is not 1-151, an egg included) are refused against a Gen 1 partner, trade and Colosseum
  (`LinkSpeciesUnknownGen1`, "ne connaît pas *NAME*"), as GX moves are (`wLinkSharedLastMove`): Red would otherwise read a Pokémon of another kind
  with types it has no names for (Dark `$08` reads as its GHOST). Red has no check of its own: against a refusal it starts its half of the battle
  and waits (as it already did for a refused move).
- **Species of 256 and above:** since 11.0 they travel (see [Link v6](#link-v6-110)); against Red, Blue, Yellow and every GX older than 11.0 they are refused by name, as above.
  (11.4 b refused them for every partner, first at the Pokémon Center attendant, because the wire was 8-bit.)
- The DARK, STEEL and FAIRY ids (`$08`, `$09`, `$1C`) therefore never reach Red: only the seven species that changed types (already sent as Gen 1)
  and the 144 others carry types both games know, GHOST aside.

Table, hook sites and audit: [battle-rules.md](battle-rules.md#gen-1-data-in-a-link-battle-with-red--blue--yellow-100-fix). Nothing is added
to the wire, so no peer is affected.

The Pokémon each side receives are refreshed on arrival whatever the level (`_AddEnemyMonToPlayerParty`, [types.md](types.md#cable-gen-1-partners-and-older-gx)).
The partner's party is refreshed with `RefreshEnemyTypes` (`natures.asm`): the same guards as `RefreshPartyTypes` (an egg and a struct with no base
data stay as they were). Cost: about 50 B in the link bank, 6 B in Battle Core, 0 B of WRAM.

**Tests.** `type-chart/b106c_link.py` (the scripted 10.0 partner: wire, types in RAM, crit thresholds, `RefreshEnemyTypes` for 0-6 Pokémon),
`natures/b99_link_unit.py` / `b76_link_unit.py` (the 10-byte block, the level cases and `wLinkGXPartner` against `link_tools.gx_partner`),
`natures/b99_link_trade.py`, and `type-chart/b106d_link_gen1_data.py` (move data, damage pipeline and chart against pret's Red and the real older builds), **`type-chart/b106c_link_pair.py`: two emulated Game Boys**, each running its own build (this tree against
itself, the real 9.0.1, 9.0, 8.0 and 7.0 release builds and pret's Red), the cable replaced at the game's own exchange points. A Colosseum
battle (the two views must mirror each other turn by turn, and the types in RAM are the ones the shared level says) and a trade for each pair.

## Item ids and machines (Lot 15d)

`NUM_ITEMS` is `$D0` since Lot 15d (13 items took the ids `$C4-$D0` that the 55 machines had: [johto-items.md](johto-items.md)), and the extension block's "last item" byte
(`LAST_ITEM_90`) follows: `47 58 45 07 c5 d0 ...`. The rule of the shared bound is unchanged (`wLinkSharedLastItem` = the smaller of both builds' last item, a received
item byte above it, or 0 for a build with no block, becomes "no item"), and it is what makes the retirement safe on the wire:

| Partner | Item bytes | A machine |
|---|---|---|
| 11.0, 10.0, 9.0.1 and 9.0 (`NUM_ITEMS` `$A1`: `PEER_ITEM_90` of `link_tools.py`) | at most their own last item: the shared bound is theirs | an old build never held a machine (it was in the case), and a byte above their bound would be dropped anyway: no machine id crosses, in either direction |
| 8.0 and older, Red | none (item 0) | none |
| this build with this build | up to `$D0` | `ITEM_MACHINE` (`$FD`) is never a held item (`IsItemHoldable`), and `$FD-$FF` never appear on the wire |

A 11.0 partner holds nothing above its own table (`$A1` at most) and this build never sends it an id above `$A1`, so the ids `$C4-$D0` that this build gave to new items are never read by it as machines: the shared
bound cuts them. The trade and the Colosseum tests (`b99_link_unit`, `b116_link_unit`, `b116_link_pair`, `b106c_link_pair`) pin the byte and the cases.

