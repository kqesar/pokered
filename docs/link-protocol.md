# Link cable protocol (GX 9.0)

What the Cable Club exchange carries between two Game Boys, from Red / Blue / Yellow up to GX 9.0, and what each build does
with the part it does not understand. The party is sent as it lies in WRAM, so every extension has to hide in bytes that the
older builds read as something else or not at all. History: the side channel and its parser are in
[natures.md](natures.md#link-cable-b76) (B7.6), the extension block in [natures.md](natures.md#extension-block-80) (8.0),
the item, ball and slot fields here (B9.9). Code: `engine/link/link_gx.asm`, `constants/serial_constants.asm`.

## The layers

```mermaid
flowchart TB
    subgraph list["200-byte patch list that is sent"]
        direction LR
        A["0-149<br/>stock patch list<br/>(two parts, two $FF)"] --> B["150-184<br/>v4 side channel 'GX4'<br/>35 bytes"] --> C["185-193<br/>extension block 'GXE'<br/>9 bytes (9.0)"] --> D["194-199<br/>zeros"]
    end
    R["Red / Blue / Yellow"] -. stops at the 2nd $FF .-> A
    G7["GX 7.0"] -. stops at the channel sum .-> B
    G8["GX 8.0"] -. reads payload byte 0 .-> C
    G9["GX 9.0"] -. reads 4 payload bytes .-> C
```

| Layer | Offset | Added by | Read by |
|-------|--------|----------|---------|
| Party in Gen 1 format (bytes 17-26 = five stat exp) | the party block | Red | everybody |
| v4 side channel: 5 bytes per Pokémon: Sp. Def EV, nature byte, 3 reserved | 150, 35 bytes | 7.0 | 7.0, 8.0, 9.0 |
| Extension block: the last move ID | 185, 6 bytes | 8.0 | 8.0, 9.0 |
| Extension block, `n = 4`: last item, ability slots | 185, 9 bytes | 9.0 | 9.0 |

A layer an older build does not know sits where it never looks: 7.0 stops at the channel's sum byte, and the stock
unpatch loops of every build stop at the second terminator. The channel's header and version never changed (7.0 compares
all 4 header bytes and the sum covers the version), so **8.0 and 9.0 look like 7.0 to a 7.0 partner**.

## What 9.0 sends

**Side channel entry, 5 bytes per Pokémon** (the 3 bytes that 7.0 and 8.0 sent as 0):

| Byte | Content | Sanitised before sending |
|------|---------|--------------------------|
| 0 | Sp. Def EV | clamped to 252 |
| 1 | nature byte, `$80`-`$98` | the ability slot (bits 5-6) is **removed**: an 8.0 accepts `$80`-`$98` only and would derive another nature |
| 2 | held item (struct byte 24) | above `NUM_ITEMS` (`$A1`) becomes 0, so a hacked byte can never be `$FD`-`$FF` |
| 3 | ball (struct byte 25) | `& BALL_MASK` (the high nibble is reserved) |
| 4 | struct byte 26 | always 0 |

**Extension block** (`n = 4`, 9 bytes, the sum is 7 bits over `n` and the payload):

| Payload byte | Content |
|--------------|---------|
| 0 | last move ID known (`NUM_ATTACKS`), unchanged since 8.0: `$C0` (HIDDEN_POWER) for 8.0, `$C5` (ATTRACT) for a 9.0 since B9.12 |
| 1 | last item ID known (`NUM_ITEMS`) |
| 2 | ability slots of Pokémon 1-3: bits 0-1, 2-3, 4-5 |
| 3 | ability slots of Pokémon 4-6, the same |

The slots are not in the channel because bits 5-6 of the nature byte would break an 8.0 (above), and not in byte 4 of the entry
because the extension block is the place a new build can be recognised by length. `n >= 4` **is** the "I am a 9.0" signal. The whole
exchange is 150 + 35 + 9 = 194 bytes of 200 (`ASSERT` in `serial_constants.asm`). No byte is `$FD`-`$FF`: items, balls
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

## Tests

`natures/b99_link_unit.py` (encode, decode, sums, no `$FD`-`$FF`, every partner kind and bad block against `link_tools.py`),
`natures/b99_link_trade.py` (9.0 to 9.0, 9.0 against the real 8.0 release build, against Red; screenshots of the refusal in
`~/Images/pokemon-gx-tests/b99/`), `moves/b912_link_refusal.py` (B9.12: each of the five new moves refused against `$C0`, named in the text, accepted against `$C5`; HIDDEN_POWER refused against `$BF` as before). `b76_*` and `b93_nature_bits.py` cover the layers underneath.
