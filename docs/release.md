# Releases: BPS patches

The ROM of Pokémon GX is never distributed: it contains Nintendo's code and data. A release is a set of
**BPS patches** (byuu / Near's format, the one Rom Patcher JS, Flips and most emulators' patch menus
apply) that turn a ROM the player already owns into the GX ROM. The pipeline lives in
`tools/gx/release/` and writes to `~/Pokemon-GX/releases/` (outside the repo: patches are artifacts, not
sources).

```mermaid
flowchart LR
    R["original Pokémon Red (USA, Europe)<br/>SHA1 ea9bcae6…"] -- "pokemon-gx-6.8.bps (full)" --> G["GX 6.8 ROM<br/>2 MiB"]
    O["an earlier GX release<br/>(5.11, 6.7…)"] -- "pokemon-gx-5.11-to-6.8.bps (upgrade)" --> G
    P["pret/master<br/>make pokered.gbc"] -. "builds R, SHA1-checked" .-> R
    H["git archive REF<br/>make pokered.gbc"] -. "builds" .-> G
```

## Which ROM is the base

The base is the **English** ROM *Pokémon Red Version (USA, Europe)*, SHA1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`,
CRC32 `9f7fdd53`, 1 MiB. pret builds it byte for byte (`roms.sha1`), so the pipeline rebuilds it from
`pret/master` and compares the SHA1; `--base ROM` gives it a ROM file instead.

It is **not** the French *Pokémon Version Rouge* cartridge: that dump has another SHA1 and the patch (BPS
checks the CRC32 of its source) refuses it. The game is French anyway, since Batch 5 translated it
([french.md](french.md)): the player needs the English ROM only as a starting point. Every player text
below, `notes-fr.md` and `checksums.txt` say so, and `releases.json` names the base `RED["name"]` of
`make_release.py` ("Pokémon Red Version (USA, Europe)"). Never write "Rouge" for the base.

**This repo's `master` is not that ROM.** `master` merges pret with dannye's `pokered-gbc` colour hack
(its `pokered.gbc` is a Game Boy Color ROM, `-Cjsv`, that no player owns), and its build has SHA1
`46dd4479…`, not the one in its `roms.sha1`. A patch against it could only be applied by someone who
rebuilt that fork. The pipeline therefore takes the `pret/master` ref (`git fetch pret` if the ref is
missing).

## Release ROM

`make pokered.gbc` (the **non-debug** ROM; `pokered_debug.gbc` is the test build, `-p 0xff` padding and a
debug party). It is built from a clean `git archive REF` in a temp directory, never in the working tree, so
uncommitted files cannot leak in. `--ref` defaults to `HEAD`; the commit is recorded in `release.json`.

## Version scheme

`BATCH.STEP` or `BATCH.STEP.FIX`, three integers at most.

- `BATCH`: the batch of `docs/next-batch-plan.md` in progress (`6` for Batch 6).
- `STEP`: the last step **completely** done in that batch (`6.8` after B6.8; a half-done step is not
  counted: its work ships in the next release). `7.0` starts Batch 7.
- `FIX`: a patch release that only fixes bugs of `BATCH.STEP`, without a new step (`6.8.1`).

The first patch release is **6.8** (HEAD `82f8394c`: B6.8 done, B6.9 colours in; annotated tag `gx-6.8`, now on GitHub). The build handed out
before the patches, on 2026-11-17, is registered as **5.11** (Batch 5 complete, commit `ee879cef`,
release ROM SHA1 `09f1ac171b322317cc697fe1655172e18f3e7ef7`, save version 2).

The second is **6.9** (commit `14480da6`: Batch 6 complete, B6.9 final review fixes in; annotated tag
`gx-6.9`, now on GitHub; release ROM SHA1 `0d14b2a12ec17b24bd86e2ff4f3bd673079c98e6`, save version 3). Its patches:
full 734 115 bytes; 6.8 to 6.9 44 016 bytes, `save ok` (`GX_SAVE_VERSION` stays 3, `ram/sram.asm` unchanged since
6.8); 5.11 to 6.9 165 614 bytes, `upgrade`. `delivered_upgrade.py` and `release_bps.py` (with the real ROMs) pass against
6.9. Work after `14480da6` (Batch 7) ships in 7.0.

The third is **7.0** (commit `b12e1829`: Batch 7 complete, all reviews fixed; annotated tag `gx-7.0`, now on
GitHub; release ROM SHA1 `973896cb78b12481ebe893b07710b39cbe6098e3`, 2 MiB, save version 4). Its patches: full
737 253 bytes; 6.9 to 7.0 43 760 bytes, `upgrade`; 6.8 to 7.0 87 135 bytes, `upgrade`; 5.11 to 7.0 171 525 bytes,
`upgrade` (every crossing to save version 4 is one-way). The full suite (173 scripts) and the real-ROM half of
`release_bps.py` pass on `b12e1829`; each upgrade patch applied to its rebuilt source gives the 7.0 ROM SHA1. Work
after `b12e1829` ships in the next release, `7.x` or `8.0`.

The fourth is **8.0** (commit `31cd4f91`: Batch 8 complete, the step reviews and the final review fixed; annotated
tag `gx-8.0`, on GitHub; release ROM SHA1 `55c93e014860b4b5cb5116065968970c7c0c9de8`, 2 MiB, save version 4). Its
patches: full 740 491 bytes; 7.0 to 8.0 51 198 bytes, `ok`; 6.9 to 8.0 61 650 bytes, 6.8 to 8.0 104 961 bytes and 5.11
to 8.0 186 515 bytes, `upgrade`. Evidence for `ok`: `save-compat/b8_v4_70_load.py` loads a save written by the real 7.0
release ROM (nothing written at load, party, box, player, bag and Day Care identical) and the final review found every
saved label at its 7.0 address and no item or move ID renumbered. The way back is not guaranteed: an 8.0 save opened in
7.0 loads, but is unsafe once it holds a mint or a Pokémon knowing Hidden Power ([hidden-power.md](hidden-power.md)).
The full suite (188 scripts), `release_bps.py` with the real Red ROM and `delivered_upgrade.py` pass on `31cd4f91`.
Batch 8 was squashed into that one commit before the push (pre-squash history: local ref
`refs/archive/pre-squash-8.0`, bundle `~/Pokemon-GX/history/pre-squash-8.0.bundle`).

The fifth is **9.0** (commit `c0622bb1`: Batch 9 complete, the step reviews and the final review fixed; annotated tag
`gx-9.0`; release ROM SHA1 `88754102ab82ca28ae8c219927379adef1b347ca`, 2 MiB, save version 5). Its patches: full
761 142 bytes; 8.0 to 9.0 79 651 bytes, 7.0 to 9.0 89 030 bytes, 6.9 to 9.0 92 858 bytes, 6.8 to 9.0 136 157 bytes and
5.11 to 9.0 213 862 bytes, all `upgrade` (the 4 to 5 crossing is one-way, like 3 to 4: the real 8.0 reports a 9.0 save as
destroyed and writes nothing, see [save-v5.md](save-v5.md)). Evidence: `save-compat/b93_*` and the final review's
`e2e_save.py` run saves written by the real 8.0 and 7.0 release ROMs through the 9.0 migration; a two-emulator cable session
between the 9.0 and the real 8.0 mirrors every move choice. The full suite (248 scripts), `release_bps.py` with the real Red ROM
and `delivered_upgrade.py` pass on `c0622bb1`; each patch applied to its rebuilt source gives the 9.0 ROM SHA1. Batch 9 was
squashed into that one commit on top of the 8.0 docs commit before the push (pre-squash history: local ref
`refs/archive/pre-squash-9.0`, bundle `~/Pokemon-GX/history/pre-squash-9.0.bundle`; the commit hashes cited in the Batch 9
docs resolve through it). Tests that need an earlier tag (`gx-8.0`) skip when it is missing, as in CI's shallow checkout.

The sixth is **9.0.1** (commit `6c8a9879`: the 9.0 tree plus the CONTINUE map refresh, a bug-fix release; annotated tag
`gx-9.0.1`; release ROM SHA1 `61aedce9e01cc85b094685b207c36553e067d459`, 2 MiB, save version 5). It fixes a freeze of 9.0 on
CONTINUE for a file saved by an older GX in a map that 9.0 moved in ROM (Saffron's Pokémon Center, Victory Road 1F...),
and repairs the files 9.0 had already migrated ([save-v5.md](save-v5.md)); no map data and no RAM address moves. Its
patches: full 761 707 bytes; 9.0 to 9.0.1 5 204 bytes, `ok` (same format, both ways: a 9.0.1 save loads in 9.0);
8.0 to 9.0.1 80 942 bytes, 7.0 to 9.0.1 90 292 bytes, 6.9 to 9.0.1 93 952 bytes, 6.8 to 9.0.1 137 253 bytes and
5.11 to 9.0.1 214 427 bytes, all `upgrade`. Evidence: the C1 review (real saves written by the 5.11, 7.0, 8.0 and 9.0
release ROMs, `save-compat/b102_*`, `b91_map_data_unchanged.py`); `release_bps.py` with the real Red ROM and
`delivered_upgrade.py` pass on `6c8a9879`, and each patch applied to its rebuilt source gives the 9.0.1 ROM SHA1.

The seventh is **10.0** (commit `023da799`: Batch 10 up to 10.6c, the final review and its follow-ups fixed; annotated tag
`gx-10.0`; release ROM SHA1 `5fbb3a401869b2a416eb42c5002e69fabb5b455d`, 2 MiB, save version 5). It ships modern types and base stats for every species
([types.md](types.md)), the MODERN-rule status and fixed-damage immunities ([battle-rules.md](battle-rules.md)), Crystal's
morning and night palettes on Kanto ([day-night.md](day-night.md)), the Route 22 hall and a final Giovanni rematch. Its patches:
full 785 766 bytes; 9.0.1 to 10.0 88 375 bytes, `ok` (same format v5, both ways); 9.0 to 10.0 90 254 bytes, 8.0 to 10.0
122 185 bytes, 7.0 to 10.0 128 057 bytes, 6.9 to 10.0 130 561 bytes, 6.8 to 10.0 173 862 bytes and 5.11 to 10.0 249 731 bytes,
all `upgrade` except 9.0, which is `ok` (`GX_SAVE_VERSION` is 5 since 9.0; `ram/sram.asm` and the saved layout are the 9.0.1 ones).
`--save-compat ok` against 9.0.1. Evidence: the final review (`~/Pokemon-GX/reviews/release-10.0-review.md`): real saves written by the
7.0, 8.0, 9.0 and 9.0.1 release ROMs CONTINUE in 10.0 on their own cell, at night too, and a 10.0 save loads back in the real 9.0.1
(`way_back.py`); the types and stats of a party are refreshed at CONTINUE and are not part of the file. Way back, for the notes:
a save inside the Route 22 hall restarts at the gate's south door, and two Rocket Hideout grunts come back. Link: 10.0 with 10.0 plays
with modern types (data level 1, [link-protocol.md](link-protocol.md#types-and-stats-the-data-level-100)); 10.0 with any older
build or Red / Blue / Yellow uses the Gen 1 types for the seven changed species; two-emulator runs mirror every turn. Before cutting it,
run `tooling/release_bps.py` with `GX_BASE_ROM` (the real-ROM half, skipped without it) and `delivered_upgrade.py`; each patch applied
to its rebuilt source must give SHA1 `5fbb3a401869b2a416eb42c5002e69fabb5b455d`. Drafts of the player notes and of the save note:
`~/Pokemon-GX/releases/10.0-draft/` (no mention of where the Route 22 doors lead, nor of any new battle: the page has no spoilers).
The real-ROM half of `release_bps.py` (`GX_BASE_ROM`, pret/master built, SHA1 `ea9bcae6…`) and `delivered_upgrade.py` pass on `023da799`; each patch
applied to its real or rebuilt source (9.0.1, 9.0, 8.0, 7.0 builds; 6.9, 6.8 from their full patch; 5.11 rebuilt from `ee879cef` by `make_release.py`) gives the 10.0
ROM SHA1, and a fresh `git archive` build of the commit gives it too. Batch 10 was squashed into that one commit on top of the 9.0.1 docs commit before the push
(pre-squash history: local ref `refs/archive/pre-squash-10.0`, bundle `~/Pokemon-GX/history/pre-squash-10.0.bundle`, which needs `997816fa`; the commit
hashes cited in the Batch 10 docs resolve through it).

The eighth is **11.0** (commit `d2bae540`: Lot 11, the final review and its four fixes done; annotated tag `gx-11.0`; release ROM SHA1
`7ef88cfe3b65db37ce111b533527523f2b327d5b`, 2 MiB, save version 6). It ships the per-species colours (normal and shiny, [mon-colors.md](mon-colors.md)),
the trainer palettes by class ([trainers.md](trainers.md)), Yellow the healer ([yellow.md](yellow.md)), EZ-Flash IV / Goomba support
([ezflash-goomba.md](ezflash-goomba.md)) and save format v6 ([save-v6-plan.md](save-v6-plan.md)). Its patches: full 802 397 bytes; 10.0 to 11.0 109 014 bytes,
9.0.1 to 11.0 139 693, 9.0 to 11.0 140 253, 8.0 to 11.0 158 491, 7.0 to 11.0 162 356, 6.9 to 11.0 164 506, 6.8 to 11.0 207 791 and 5.11 to 11.0 279 002 bytes,
all `upgrade` (`--save-compat upgrade`: the 5 to 6 crossing is one-way, and 10.0 and every older build report the converted file as destroyed, untouched).
Evidence: the final review (`~/Pokemon-GX/reviews/release-11.0-review.md`): 29 real saves written by the published release ROMs CONTINUE in 11.0 on their own cell
and the real 10.0 refuses the 11.0 file without writing; the guarded full suite (360 scripts) passes on the candidate (`134eedec` plus a README-only commit).
Every patch applied to its real or rebuilt source (full patch of each earlier release on Red; 5.11 rebuilt from `ee879cef`) gives the 11.0 ROM SHA1 and is refused on
every other source. Lot 11 was squashed into that one commit on top of the 10.0 docs commit before the push (pre-squash history: local ref
`refs/archive/pre-squash-11.0`, bundle `~/Pokemon-GX/history/pre-squash-11.0.bundle`, which needs `997816fa`; the `lot11-int` hashes cited in the 11.x docs resolve through it).

The ninth is **12.0** (commit `616bbeb4`: Lots 12-16, the final review and its fixes done; annotated tag `gx-12.0`; release ROM SHA1
`6523df2fbb27a690b8ba9fe690d83e0807a6577c`, 2 MiB, save version 7). It ships the second region and everything it needs ([johto-release.md](johto-release.md)), the
Kanto leaders' rematches behind its League, the DelayFrame fix and save format v7. Its patches: full 1 183 642 bytes; 11.0 to 12.0 509 224 bytes,
10.0 to 12.0 540 754, 9.0.1 to 12.0 570 641, 9.0 to 12.0 571 119, 8.0 to 12.0 583 100, 7.0 to 12.0 586 878, 6.9 to 12.0 588 861, 6.8 to 12.0 632 297 and
5.11 to 12.0 663 311 bytes, all `upgrade` (`--save-compat upgrade`: the 6 to 7 crossing is one-way, and 11.0 and every older build report the converted file as
destroyed, untouched). Evidence: the final review (`~/Pokemon-GX/reviews/release-12.0-review.md`) and the guarded full suite on the candidate (`8c1c8029`, 456 scripts at 0 FAIL).
Every patch applied to its real or rebuilt source (full patch of each earlier release on Red; 5.11 rebuilt from `ee879cef`) gives the 12.0 ROM SHA1 and is refused on
every other source; a fresh `git archive` build of the tag gives it too; `release_bps.py` with the real Red ROM, `delivered_upgrade.py` and `bez_jagoomba_mgba.py`
(Jagoomba Color v0.5 in mGBA) pass on the tag. Lots 12-16 were squashed into that one commit on top of the 11.0 docs commit before the push (pre-squash history: local ref
`refs/archive/pre-squash-12.0`, bundle `~/Pokemon-GX/history/pre-squash-12.0.bundle`, which needs `997816fa` and `bae161fa`; the `johto-int` hashes cited in the 12.x to 16.x docs resolve through it).

The tenth is **12.1** (commit `369d01b1`: the 12.0 review's item-name fixes, a bug-fix release; annotated tag `gx-12.1`; release ROM SHA1
`f5711bd6e49d5a525cf475af7b17d0c9588671da`, 2 MiB, save version 7). Item names of 11 letters or more were cut, or ran into stale bytes, in the "found" and
"received" boxes (`GXGiveItemData`, `GXFruitTreeItem`, `GXScriptNameToBuffer`, `getstring`: the copies now use `ITEM_NAME_LENGTH`); one box also ends in a
full stop instead of `!`. The ROM differs from 12.0 in five data bytes (`$0F4BD3`, `$0F4C3D`, `$0F4FE7`, `$0F6173`, `$16A7D6`) and the global checksum: no RAM
symbol, map layout, id or link code moves. Its patches: full 1 183 642 bytes; 12.0 to 12.1 55 bytes, `ok` (same format v7, both ways: a 12.1 save loads in 12.0);
11.0 to 12.1 509 224, 10.0 to 12.1 540 754, 9.0.1 to 12.1 570 641, 9.0 to 12.1 571 119, 8.0 to 12.1 583 100, 7.0 to 12.1 586 878, 6.9 to 12.1 588 861,
6.8 to 12.1 632 297 and 5.11 to 12.1 663 311 bytes, all `upgrade` as for 12.0. Evidence: the gate review (`~/Pokemon-GX/reviews/release-12.1-review.md`, FIX-THEN-SHIP,
I1, M1 and M2 fixed in `2d41be3c`; M3, `claude_setup.py` out of a git checkout, deferred as tooling only) and the guarded full suite (458 scripts at 0 FAIL).
Every patch applied to its real or rebuilt source (full patch of each earlier release on Red; 5.11 rebuilt from `ee879cef`) gives the 12.1 ROM SHA1, and a
fresh `git archive` build of the tag gives it too; `release_bps.py` with the real Red ROM, `b17_spoilers.py` and `delivered_upgrade.py` pass. The 12.1 work is not
squashed: the commits after the 12.0 record were already public (the project `.claude` setup, pushed before the release), and a squash would
need a force-push, which this procedure never does. The tag sits on `369d01b1`, whose tree is the release tree; the record commit follows it.

## Release 12.0: what the notes say, and what they must not

The ninth release is the first with the new region in the ROM ([johto-release.md](johto-release.md)). That region is a secret: the page, `notes-fr.md`,
the credits and every page data file stay free of its names (the filter, below). Texts for the notes, in French and ready to paste (the first three
go in the changelog file given to `make_release.py`; the save paragraph is the one `render_texts` writes from `KEYED_UPGRADE_FR`, quoted here to show what it tells):

- Teaser, in place of any description of the content: « Après la Ligue, ta mère, le PROF. CHEN et les rumeurs de JADIELLE ont des choses à te dire… »
- Rematches: « Les revanches des champions d'arène ne sont plus offertes juste après la Ligue : elles reviennent plus tard dans l'aventure. Si tu les
  avais débloquées, elles sont de nouveau verrouillées jusque-là. »
- Cable: « Échanges et combats restent compatibles avec la 11.0, la 10.0, la 9.0.1, la 9.0, la 8.0, la 7.0 et Rouge / Bleu / Jaune ; ce que l'autre
  version ne connaît pas est refusé au moment du choix. »
- Save: « Nouveau format de sauvegarde (version 7), converti tout seul au premier lancement, quand le menu CONTINUER / NOUVEAU JEU s'affiche. Une
  sauvegarde ouverte en 12.0 ne s'ouvre plus en 11.0 ni avant (« La sauvegarde est détruite ! ») : copie ton .sav et ton .rtc avant de mettre à jour,
  et n'y choisis surtout pas NOUVEAU JEU. »

Not written anywhere public: the two new HMs and the Diploma's rule (a Kanto player's game does not change), any place, species or item of the
new region, the legendary beasts, the Jessie / James battles and the new bosses. Run `tooling/release_bps.py` (the real Red ROM) and
`delivered_upgrade.py` before cutting.

### Spoiler filter

`tools/gx/release/spoilers.py` holds the one list (`SPOILER`: the places of the region in French and English, the 94 species it adds, its people and
arcs, the generation words next to "espèces"). `make_release.py` (`render_texts`) refuses a `notes-fr.md` that matches, `tooling/release_bps.py` checks
`CREDITS_FR` and a rendered 12.0 notes file, `tooling/b17_spoilers.py` checks that the list covers the ROM's own tables (`data/pokemon/johto/names.asm`,
`data/maps/johto/landmarks.asm`) and that Kanto words (the Diploma, the Eevee evolutions, "Rouge") are not caught, and the page builder
(`~/Pokemon-GX/gdoc-build/vitrine/build.py`) loads the same list for the notes, the credits, `releases.json`, `features.json` and `ideas.json`. A new
secret term goes into `spoilers.py` first. `README.md` keeps the precise credits (the repo is the place for them); `CREDITS_FR` carries every GitHub link
of the README (a test checks it) with neutral wording.

## History squashed on 2026-12-02

The unpushed history of Batches 6 and 7 was squashed into one commit per release before the first push
(the squashed branch and the three tags `gx-6.8`, `gx-6.9`, `gx-7.0` have been on GitHub since 2026-12-02).
Each tree is identical to the old commit (the three ROM SHA1s below are unchanged). The tags `gx-6.8`,
`gx-6.9` and `gx-7.0` point at the new commits.

| Release | Old hash | New hash | Release ROM SHA1 |
| --- | --- | --- | --- |
| 6.8 | `82f8394c` | `4b308dbd` | `f64f3e0e72af31e6f95fb043835c3b5658b0af76` |
| 6.9 | `14480da6` | `60ead444` | `0d14b2a12ec17b24bd86e2ff4f3bd673079c98e6` |
| 7.0 | `b12e1829` | `9fa07ed9` | `973896cb78b12481ebe893b07710b39cbe6098e3` |

Older step hashes cited in the docs (and the 6.9 save fixture, whose files keep the name
`v3_14480da6.*` as provenance) resolve through the local bundle
`~/Pokemon-GX/history/pre-squash-7.0.bundle` (`git fetch <bundle> 'refs/*:refs/bundle/*'`); the docs are not rewritten.

## Cutting a release

```sh
git fetch pret                                   # the ref the original Red is built from
printf '%s\n' "Nouveauté 1" "Nouveauté 2" > /tmp/changelog.txt      # French, one line per change
python3 tools/gx/release/make_release.py --version 6.9 --changelog /tmp/changelog.txt \
    --save-compat ok --save-note "Evidence, in English" [--ref <commit>] [--date YYYY-MM-DD]
```

The folder is built in a temp folder (`.gxrel-*`) next to the target and renamed into place at the end: a
failed run, or a second run of the same version, never leaves a half-written folder or a stale `.bps`.
The run also creates the annotated tag `gx-6.9` on the commit, locally (`--no-tag` skips it; an existing
tag on another commit stops the run before the build). Tags are not pushed by the script: push the branch and
the tag together (`git push origin feat-gx-expansion gx-6.9`, never with force). A rebase or squash after the
push would orphan the commit named in `release.json`: from now on the history is public, one commit per release.
`--rewrite-texts 6.8` rewrites `checksums.txt` and `notes-fr.md` of an existing release from its
`release.json` (a label or a text fixed in the script) without touching the patches.

For `~/Pokemon-GX/releases/6.9/` it writes:

| File | Content |
|------|---------|
| `pokemon-gx-6.9.bps` | full patch, original Red to this build |
| `pokemon-gx-OLD-to-6.9.bps` | one **upgrade** patch from each earlier release (every release is rebuilt for this, see below) |
| `checksums.txt` | SHA1 of the base, of the result and of each patch |
| `notes-fr.md` | French notes for the players: what is new, the base ROM (English Red), which patch to take, the save line per earlier release (the crossing to save version 4 has its own, one-way wording), the way back, the credits (RHH pokeemerald-expansion, Polished Crystal, pokecrystal, PokeAPI, … as in `README.md`; a test keeps the two in step) and the fan-made, non-affiliated line |
| `release.json` | the same, machine-readable |

and rewrites `~/Pokemon-GX/releases/releases.json`, the index for the web page: `schema`, `base`,
`latest`, and `releases[]` newest first, each with `version`, `date`, `commit`, `kind` (`patch` or
`legacy`), `rom_size`, `sha1` / `crc32` of the result, `save_version`, `save_compat`,
`save_compat_note`, `tag`, `notes[]` and `patches[]` (`kind` `full` or `upgrade`, `from_label`, `from_version`,
`from_sha1`, `file`, `size`, `sha1`, `crc32` of the patch; an `upgrade` patch also has `from_save_version` and
its own `save_compat`). Paths are relative to `releases/`.

**Earlier releases are never stored as ROMs.** A release made of patches is rebuilt by applying its full
patch to the Red ROM; a `legacy` one (handed out as a ROM before the patches existed) by building its
recorded commit, and the SHA1 must match or no upgrade patch is made from it. A legacy release is
registered once:

```sh
python3 tools/gx/release/make_release.py --register-legacy 5.11=/path/to/old/pokemon-gx.gbc \
    --date 2026-11-17 --commit ee879cef --save-version 2 --save-note "..."
```

### Before cutting a release (checklist)

Written for the first save-v6 release (11.0); the rules apply to every later release.

- **Save stamp.** Does this build write a value the previous release cannot read (a map id, a species or a move
  beyond its tables, an item, a block format it does not know, a new use of a reserved field)? Then it stamps the next
  save version through an identity migration: the rule and its reason are in
  [save-v6-plan.md](save-v6-plan.md) (rule 5, "The stamp rule"). For 11.0, v6 is new and the answer is "no v7".
- **`--save-compat`.** Compare `GX_SAVE_VERSION` at `--ref` and at the previous release. 5 to 6 gives
  `--save-compat upgrade`, and every source is `upgrade`. 11.0 is the first release that refuses a newer stamp, so the
  notes say that 10.0 and every older build report the converted file as destroyed.
- **Save note.** `--save-note` goes into `release.json` and onto the web page: evidence from real save files, in English,
  and no wording that names content not yet announced. Suggested text for 11.0: *Save v6 (the PC items in their own SRAM
  block, a reserved block and wider id fields for later; docs/save-v6-plan.md). Every older file is converted at the main
  menu and then refused untouched by 10.0, 9.0.1, 9.0, 8.0 and 7.0 (b111_v6_downgrade). Machines left in a 9.0/10.0 bag
  or PC move into the TM case bits. A save standing on a cell the ROM blocks do not allow restarts at the map's first
  warp (SavedMapPlace).*
- **Fixtures.** A save of the previous release (for 11.0 the four `v5_gx100_*` files, committed) goes through
  `save-compat/b116_save_v6.py` and `delivered_upgrade.py`.
- **Local-only checks.** `tooling/release_bps.py` with `GX_BASE_ROM=<original Red>` and `delivered_upgrade.py` with the
  full history (see "What CI does not run" below); the build must be free of unmapped characters (the Makefile makes
  `-Wunmapped-char` an error) and `make check` at 0 too-wide lines.
- **Pre-squash ref.** Before the history is squashed for the push, keep the old history: local ref
  `refs/archive/pre-squash-<version>` and a bundle in `~/Pokemon-GX/history/` (the docs cite integration-branch hashes).
- **Last.** The record commit, then `~/pokemon-gx.gbc` only after the patches are verified.

**Answers for 12.0** (final review, `~/Pokemon-GX/reviews/release-12.0-review.md`):

- **Save stamp: yes, v7** (`MigrateToV7`, `GX_SAVE_VERSION` = 7). 12.0 writes item ids `$C4-$D0`, TM bits above 55, species and moves above `$FF` and
  region-1 map ids, none of which 11.0 can read. The conversion is one-way and 11.0 calls a v7 file destroyed: **keep a copy of the `.sav` and `.rtc`**.
- **`--save-compat upgrade`** against 11.0, and every source is `upgrade`; `first_keyed_release` is 12.0 (the notes say "ne s'ouvre plus avec une version
  antérieure à la 12.0 (la 11.0 comprise)").
- **Fixture of the previous release.** `save-compat/fixtures/v6/v6_real110_base` and `v6_real110_pc50` (`.sav`, `.rtc`, and a `.json` that says how) were written by
  the **real published 11.0 ROM** (built out of tree from `gx-11.0`, SHA-1 `7ef88cfe…`, the one of the release), not by a debug build: the real 11.0 CONTINUEd the real 10.0
  fixtures `v5_gx100_base` / `_pc50`, walked and saved. `b15d_save_v7` loads them in 12.0 (CONTINUE, version 7, bag, PC list and machine bits as the file has them, a second
  CONTINUE of the written file gives the same state). The review made 29 such files (`rel12_saves.py`, `~/Pokemon-GX/reviews/release-12.0-repro/`); two are committed. The older v6 fixtures
  (`v6_gx110_fullbox`, `v6_lot11int_pc50`) come from the DEBUG ROM (`make_v6_fixtures.py`).
- **Save note** (English, for `--save-note`, no term of the new content): *Save v7 (an identity stamp over v6; machine ids leave the item table: machines
  left in a v6 bag or PC move into the TM case bits, docs/save-v6-plan.md "As built in Lot 15d"). Every older file is converted at the main menu, then
  refused untouched by 11.0, 10.0, 9.0.1, 9.0, 8.0 and 7.0 (release-12.0 review: 29 real fixtures, 29 files written by the real 11.0, v7_refused_by_old). A
  power cut during that first write leaves the old file, the converted one, or the vanilla "destroyed" window of the main data.*
- **README.** "Release 12.0" in "Since then", and "Save v7 (12.0) is one-way too" (done).
- **Local-only checks, in this order.** Build with no unmapped character (the Makefile fails on one), `make check`, the guarded full suite once, then
  `release_bps.py` with `GX_BASE_ROM` and `delivered_upgrade.py`; the release ROM SHA-1 of the candidate is the one recorded, so a fix after the review
  changes it.

### What the script checks before writing

- the base is the original Red (SHA1), and no two source ROMs (or a source and the target) are identical;
- `--save-compat` agrees with the save versions (below), and an earlier release that cannot be rebuilt with
  its recorded SHA1 stops the run (`--force` skips its upgrade patch, with a warning);
- each patch applied to its own source gives the target byte for byte;
- each patch is **refused** (`BpsError`, CRC32) on every other source: the full patch on an old GX ROM,
  an upgrade patch on Red or on another GX version;
- the commit and `GX_SAVE_VERSION` read at `--ref` go to `release.json`.

By hand, with the tools alone: `apply_bps.py base.gbc patch.bps out.gbc` (exit status 1 and no output
file on a wrong base or a damaged patch) and `make_bps.py base target out.bps --verify`. The encoder is
greedy (equal runs, 8-byte hash for `SourceCopy` / `TargetCopy`) and about 1.4 s for a 2 MiB ROM; it is
a few percent larger than Flips would make and always correct.

Tests: `tools/gx/tests/tooling/release_bps.py` (synthetic cases, wrong base, damaged patch, the
`save_compat` rules, the credits; with `GX_BASE_ROM=<original Red>` also the real ROMs) and
`tools/gx/tests/save-compat/delivered_upgrade.py` (below).

**What CI does not run.** `.github/workflows/main.yml` checks out shallow (`fetch-depth` 1) and has no
original Red ROM, so two release checks only run locally: part B of `delivered_upgrade.py` (the way back
needs commit `ee879cef` in the history and a rebuild; it prints `SKIP B`) and the real-ROM half of
`release_bps.py` (`GX_BASE_ROM` unset; it prints `SKIP real ROMs`). Run both with the full history and
the Red ROM before cutting a release. The patch files themselves are never built in CI.

## `save_compat`

For a player who updates and keeps playing. Each **upgrade patch** carries its own value, derived from the
`save_version` of its source release against the new one (`ok` if equal, `upgrade` if it rose, never a
lower one); `--save-compat` is the value against the **previous** release and the script refuses it when it
disagrees with the versions (`ok` while the version rose, `upgrade` while it did not), except `break`,
which applies to every source. `notes-fr.md` lists one line per earlier release, so a 5.11 player using
a 6.9 patch is told about the 2 → 3 conversion even if 6.8 → 6.9 is `ok`:

| Value | Meaning | Use when |
|-------|---------|----------|
| `ok` | the old `.sav` loads as it is, the new build writes the same format | `GX_SAVE_VERSION` unchanged, no layout change |
| `upgrade` | the old save loads and is converted automatically (`UpgradeGXSave`); going back is not supported | `GX_SAVE_VERSION` raised, with a step for every older version |
| `break` | the old save does not load or would be corrupted | never intended: the rule is "no save layout change" ([day-night.md](day-night.md#hard-constraint-old-saves)); if it ever happens, say it in the notes and the web page |

Rules: read `GX_SAVE_VERSION` (`constants/ram_constants.asm`) at the release ref and at the previous one;
`upgrade` iff it rose; always attach evidence (`--save-note`) from a save file: the
`save-compat/` tests and fixtures, never the code alone. A release that raises the version also needs a
fixture of the previous format, as `docs/tooling.md` describes.

**Evidence for 6.8 (`upgrade`).** `GX_SAVE_VERSION` is 3 in 6.8 and was 2 in 5.11 ([happiness.md](happiness.md#version-scheme),
[breeding.md](breeding.md#save-v3-b63)). `delivered_upgrade.py` loads the fixture `v2_ee879cef.sav` (Pallet Town, 4 mons with nicknames and
happiness, 2 in the box, bag, money, badges, a Day Care mon, clock set) with the 6.8 ROM. The fixture is a
save file of the delivered 5.11 build, but not a played game: its party, box, Day Care and bag were
**injected with that build's debug ROM**, then its release ROM did CONTINUE, one step and SAUVER
(`make_delivered_save.py`, which asserts the rebuilt release ROM has the delivered SHA1):

- CONTINUE works; the 16 byte regions of the save (names, ID, party, nicknames, OTs, money, badges,
  options, bag, box, Day Care) are identical, the clock stays set and runs;
- `wGXSaveVersion` is the current one (4 since Batch 7; the Pokémon structs are converted, [natures.md](natures.md)); START > SAUVER writes a file whose main checksum (keyed since version 4) and extension-block checksum
  are right; reloading it gives the same regions and the same version;
- **the way back, closed by Batch 7**: the delivered 5.11 ROM (rebuilt from `ee879cef`, SHA1 checked) reads the version 4
  file as damaged ("file destroyed", no CONTINUE) and leaves it untouched; the current ROM loads it again. Up to
  version 3 (Batch 6) the old ROM played a save without an egg (the extension block is outside its checksum).

**Evidence for 7.0 (`upgrade`, version 3 -> 4, one-way).** `GX_SAVE_VERSION` is 4 ([natures.md](natures.md#migration-save-version-4)):
the file is converted and written **at the main menu**, before CONTINUE, with a keyed checksum that every older build reads as
damaged. `--save-note` cites `save-compat/b73_v4_migration.py` (the 6.9 fixture against a Python model, byte for byte; v0, v1, v2),
`b73_power_cut.py`, `b73_downgrade.py` (the 6.9 build refuses the v4 file untouched), `delivered_upgrade.py` (the delivered 5.11 save
up, and refused by 5.11 after), and the final review's B1 tests: `save-compat/b7f_plain_version.py` (a 6.x file whose version byte
a link session overwrote loads as version 3) and `natures/b7f_link_clobber.py` (the exchange keeps the byte; a 6.9 file written
after a link session loads in 7.0). `make_release.py` gives the 3 -> 4 crossing its own French line and way-back paragraph
(`KEYED_UPGRADE_FR` with `V4_NATURES_FR`, `V4_BACK_FR`): converted at the first start, "La sauvegarde est détruite !" on an older version, no NOUVEAU
JEU there (it overwrites the file without asking), keep the `.sav` / `.rtc`, stats within 10 %. A release of version 3 or
below keeps the 6.x texts word for word (`tooling/release_bps.py`). Before cutting it, run `tooling/release_bps.py` with
`GX_BASE_ROM` (the real-ROM half, local only).

**Save version 5 and later (9.0, [save-v5.md](save-v5.md)).** Every upgrade toward a keyed version (4 or more) gets
`KEYED_UPGRADE_FR`, keyed on the highest crossing: converted at the menu of the build the player starts (this release),
refused by every version older than the **first release of the target's save version** (`first_keyed_release`; for 9.0 that
is 9.0, so 8.0 and 7.0 call the file destroyed), no NOUVEAU JEU there, keep the `.sav` / `.rtc`. Only a source below version 4
also reads the natures sentence. The way-back paragraph names the same release. `tooling/release_bps.py` renders a 9.0
against 8.0, 7.0, 6.9 and 5.11, and a 9.1 against 9.0, and prints the 9.0 save section.

**The way back was never supported** (and since Batch 7 it is refused, by the keyed checksum, [natures.md](natures.md#checksum-key-and-no-way-back)). It was run only on a save without Batch 6 data. With an egg in the party
5.11 would misbehave, by reading the code and not by a run: it has no `EGG` species (`$C5`), so it reads the
name, icon and cry tables out of range, treats the hatch counter as happiness (it raises it), and a Pokémon Center
`HealParty` gives the egg HP. Back on 6.x that egg has HP above 0, which breaks the invariant of
[breeding.md](breeding.md#hatching-b67): it is alive, can be sent out and no longer hatches. So the notes tell the
player never to go back to 5.11 after 6.x, and nothing claims the save survives it.

## Players: how to install or update (French text for the web page)

> ### Installer Pokémon GX
>
> **Ce qu'il te faut**
> - Ta propre ROM de **Pokémon Red Version (USA, Europe)**, la version **anglaise** : 1 Mo, SHA1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`. Le patch ne s'applique **pas** à une ROM de la cartouche française « Pokémon Version Rouge » (autre SHA1, il est refusé). Pas d'inquiétude pour la langue : une fois le patch appliqué, le jeu est entièrement en français. Tu peux lire le SHA1 de ta ROM avec
>   [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) : la page l'affiche pour le fichier choisi.
> - Le patch `pokemon-gx-X.Y.bps` de la dernière version (la ROM de Pokémon GX n'est pas fournie : elle est fabriquée chez toi).
> - Un émulateur Game Boy Color avec **horloge temps réel** (voir la liste vérifiée dans le guide).
>
> **Appliquer le patch**
> 1. Ouvre [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) (tout se passe dans ton navigateur, rien n'est envoyé).
> 2. « ROM file » : choisis ta ROM de Pokémon Red (anglaise). « Patch file » : choisis le `.bps`.
> 3. Clique sur « Apply patch » : le fichier obtenu se télécharge. Si la page refuse (erreur de somme de contrôle), ce n'est pas la bonne ROM de départ (une ROM française, par exemple) : revérifie le SHA1 ci-dessus.
> 4. Renomme le résultat en `pokemon-gx.gbc` (extension `.gbc`) et vérifie son SHA1 : il doit être celui indiqué dans les notes de la version.
> 5. Lance-le dans ton émulateur et règle l'horloge quand le jeu la demande.
>
> ### Mettre à jour
>
> - **Le plus simple, toujours valable** : applique le **nouveau patch complet** sur ta ROM de **Pokémon Red (USA, Europe)** d'origine, pas sur ta ROM GX actuelle (un patch complet est refusé sur une ROM GX : il a été fait pour Red).
> - **Raccourci** : si tu as la ROM GX **exacte** d'une version précédente, tu peux appliquer le patch « mise à jour » qui porte son nom (`pokemon-gx-5.11-to-6.8.bps` pour passer de la 5.11 à la 6.8, environ 5 fois plus léger). Si la page refuse, utilise le patch complet sur Red.
>
> ### Ta sauvegarde
>
> 1. **Avant tout, copie ton fichier `.sav`** **et** le fichier d'horloge `.rtc` s'il y en a un en lieu sûr.
> 2. Place la nouvelle ROM **dans le même dossier que l'ancienne sauvegarde et avec le même nom de base** : `pokemon-gx.gbc` + `pokemon-gx.sav`. Un autre nom, c'est une nouvelle partie vide.
> 3. Une sauvegarde d'une ancienne version est convertie automatiquement. Depuis la 7.0, la conversion a lieu **dès le premier lancement**, quand le menu CONTINUER / NOUVEAU JEU s'affiche, avant même que tu choisisses quoi que ce soit : chaque Pokémon reçoit une nature, qui peut changer certaines de ses statistiques d'au plus 10 %. Ça ne marche que dans ce sens : une fois convertie, ta sauvegarde ne s'ouvre plus avec une version plus ancienne, qui affiche « La sauvegarde est détruite ! ». **N'y choisis surtout pas NOUVEAU JEU** : la première sauvegarde de cette nouvelle partie écraserait la tienne sans rien demander. Pour revenir en arrière, il faut la copie de l'étape 1. **Ne reviens jamais à la 5.11 après avoir joué en 6.x** : ce n'est pas pris en charge et les œufs pourraient être abîmés. Les notes de chaque version disent si la mise à jour change le format.
> 4. L'horloge : comme pour une vraie cartouche, l'émulateur doit garder l'heure réelle ; le jeu te la demande à la première ouverture.

The URL was fetched on 2026-11-30: the page is Rom Patcher JS v3.5, lists BPS among its formats and
shows CRC32 / MD5 / SHA-1 of the loaded ROM. The BPS format itself carries the CRC32 of the source, so a
wrong ROM is detected by the patch; the text above still gives the SHA1 so a player can check first.

### Credits and disclaimer (French text for the web page, same as `notes-fr.md`)

> *Pokémon GX est un projet de fan, non officiel et sans lien avec Nintendo, Game Freak ou Creatures Inc. ;
> Pokémon est leur marque. La ROM n'est pas fournie, seuls des patchs le sont.* Crédits : voir la section
> « Crédits » de `notes-fr.md` (pret/pokered, pret/pokecrystal, pret/pokeemerald, Polished Crystal,
> rh-hideout/pokeemerald-expansion pour les vues du suiveur, PokeAPI, pokered-gbc, einstein95/pokered-fr).
