# The Kanto side of the way to Johto (Lot 16)

The roadmap (`batch8-roadmap-fr.md`, "Validé (2026-12-03)") gives the player a reason and a way to the east door of the Route 22 hub once the Kanto
League is won: the mother's call, a rumour in Viridian, a letter from Prof. Oak (Chen) for Prof. Elm, a guard who steps aside for it, and the Giovanni
rematch as the safety net for a player who arrives too early. Lot 14a had opened the door as soon as `EVENT_GIOVANNI_LEFT_GYM` was set and left the
story to Lot 16; this is that story. Code and texts: `engine/events/chen_letter.asm` (one ROMX section, `farcall`ed from the scripts).

```mermaid
flowchart TD
    L["Kanto League won"] --> M["Pallet Town: first return<br/>the mother calls (EVENT_MOM_JADIELLE_NEWS)"]
    M -->|"Giovanni still in his gym"| G["rumour: the Viridian gym has reopened<br/>(also Viridian's girl)"]
    G --> R["Giovanni rematch: he leaves<br/>(EVENT_GIOVANNI_LEFT_GYM)"]
    R --> O["Prof. Oak talks:<br/>the letter for Prof. Elm (EVENT_GOT_CHEN_LETTER)"]
    O --> D["Route 22 hub: the east guard steps aside<br/>the east door is the gateway to Route 26"]
    D -.->|"too early"| H["the guard names the next step:<br/>Giovanni first, then Prof. Oak"]
```

| Piece | Where | Rule |
|---|---|---|
| Mother's call | `PalletTown_Script` (every frame, `ChenLetterMomDue`) | once, at the first frame without a step, script or text after `EVENT_BEAT_ELITE_FOUR`; the text box is Pallet's (`TEXT_PALLETTOWN_MOM`) and her words depend on Giovanni: the gym reopened, or Prof. Oak is looking for the player |
| Viridian's girl | `ViridianCityGirlText` | until Giovanni has left, the rumour comes before Yellow's (the Johto League's rumour still comes first) |
| Prof. Oak | `OaksLabOak1Text` (`ChenLetterOakTalk`) | League won, no letter: Giovanni still there, a hint (the normal talk follows); Giovanni gone, the letter is given once |
| East guard | `Route22GateGuardEastText` (`ChenLetterGuardPick`) and `Route22GateEastGuardSteps` | three sentences (before the League, Giovanni first, Prof. Oak first); he leaves the aisle (toggle `$F4`) when `EVENT_GOT_CHEN_LETTER` is set |

Two event bits, `EVENT_MOM_JADIELLE_NEWS` and `EVENT_GOT_CHEN_LETTER`, are allocated by the converter from the top of the free bits (`$9c5`, `$9c6`;
`data/johto/event_allocation.json`, append only): no Kanto script is a converter input, so the two names are mentioned in the comment of
`data/johto/story/NewBarkTown.asm` and `emit_events` allocates every name a story patch mentions. (Appending them to `constants/event_constants.asm` took
`$9e9` / `$9ea`, which the allocator had given to Lot 15c, and the last 16 bits belong to the debug content.) The letter is an event, not an item (no id spent; no bag line to explain).

**Deviations from the roadmap.** The mother "comes out and calls" the player: she has no sprite in Pallet Town (a new object would need a toggle and a
walk script), her call is a text box from her door and the house keeps her where she is. The "aide who runs out of the gym" of the 2026-12-03 chain
(step 3) is not built: the mother, the girl and Oak carry the same information, and the guard is the safety net. A save made before this build in which Giovanni
had already left finds the guard back at his post (`EVENT_GOT_CHEN_LETTER` is clear) and is sent to Prof. Oak by him.

**Tests** (`tools/gx/tests/johto/b16c_chen.py`): the call once and only once, its two texts, Oak's hint, letter and the repeat, the guard's three sentences,
the aisle opening with the letter and not before, the east door leading to Route 26, an old save with Giovanni gone.
