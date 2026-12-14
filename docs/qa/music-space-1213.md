# Current MMC5 music space — December 13

**A 46-byte FF dispatch move exposes 6,144 contiguous PRG bytes.** It is
enough for the historical 5,445-byte complete Goku/Dragon Power component,
with 699 bytes remaining. No music stream, score, channel, instrument,
sample, RAM bank or CHR page needs to be removed or recompressed for this
layout. The allocator/host/native decisions remain with root.

The inspected bank first came from the `00b68b6c` Turtle nightly. During
the review root installed Quick successor
`d908c53272151bbb1030ef389f5f5c42965c063f09f55b37094bac383934f761`;
the final bounded controls ran against those actual Downloads bytes.
Physical bank 47 is identical on both parents, SHA-256
`124703860379a9dc6a52a5312fc56dd042255f29369c513bed52df030b3c2988`.
No ROM file, Mesen process, Git change or delivery was produced by this
review.

## Concrete layout

All intervals are half-open. PRG bank numbers are physical 8 KiB banks.

| Bank 47 C view | Bytes | Current/final owner |
| --- | ---: | --- |
| `$C000..<$C778` | 1,912 | Unchanged FF driver, primer, tables, writers and Init. |
| `$C778..<$C7BB` | 67 | Unchanged FF class selector and four class playlists. |
| `$C7BB..<$C7D2` | 23 | Installed FF private transport. Its first JSR is retargeted. |
| `$C7D2..<$C800` | 46 | Reassembled FF dispatch, moved from `$CEE2..<$CF10`. |
| **`$C800..<$E000`** | **6,144** | **New contiguous source-owned candidate extent.** |
| Hypothetical `$C800..<$DD45` | 5,445 | Size of the complete historical Dragon Power component. |
| Hypothetical `$DD45..<$E000` | 699 | Remaining adapter/score capacity after that historical size. |

The same physical free extent appears at `$A800..<$C000` in the A window;
these are aliases, not two allocations. Goku must be relinked against its
chosen CPU view, current RAM aliases and writer callbacks. Its old absolute
bank-96 binary is a footprint reference, not installable bytes.

The old dispatch splits otherwise available C-bank space into 1,808- and
4,336-byte pieces. Moving it immediately after the installed transport joins
them. The result packs all current FF bank-47 code into exactly 2,048 bytes.
The only FF caller change is the two-byte operand at `$C7BC..<$C7BE`, from
`$CEE2` to `$C7D2`. Reassembly changes four bytes in the dispatch itself:
the addresses of its own low/high target tables. It preserves the current
class-selector target for Init and the original FF Play target.

## Current consumer and ownership evidence

`tools/audit/check_music_space_1213.py` exposes `move(raw)` and
`inverse(image)`. They operate only in memory. The journal restores the old
dispatch location to its authenticated source preimage. It checks the
complete original bank-47 hash before accepting a parent, so it fails if
another writer has consumed any part of the proposed extent.

The checker binds these actual consumers rather than inferring ownership
from fill bytes:

* The source allocation record authenticates the whole bank as the prior
  music pool. No retained legacy stream placement intersects it. Both gaps
  outside current FF code still match their exact source preimages.
* Every current A102 host section matches its source assembly. The only
  initialized FF mode producers are Init mode 4 and Play mode 5. Both call
  `JFfCallBridge`.
* The actual FF bridge prefixes in E109 and E110 match, including the
  installed final `JMP $C7BB`. Both FF modes therefore reach the private
  transport's single dispatch JSR. Generic `$CEE2` calls remain intact for
  Kirby/SMB3/Darkwing in their own mapped C banks.
* The current 66 legacy descriptor roots, 144 public entries and 224 RDA
  entries do not publish bank 47 as another entry or data source. Existing
  source-owned music-pointer and saved-bank contracts remain in force.
* The FF core, all packed tables, class selector and native score are
  unchanged. This move does not create a new score-reading route or alter
  the admitted requests. The earlier complete source/reader evidence is
  retained; the fresh tests below cover the changed dispatcher.

This is the normal initialized source API contract. It does not authorize
detached raw entries, manufactured mode/bank tuples, corrupted pointers or
old savestates retaining a pre-move executable address.

## Controls and reusable composition

The bounded run passed 12,288 paired dispatch cases: both modes, every
parameter byte, eight flag patterns and three A/X/Y patterns. Original and
moved dispatches reach the same target with identical physical A/X/Y/P/SP,
complete stack bytes and CPU cycles.

All 48 class/role pairs also ran actual current FF Init and 64 Play calls
through each dispatch location: 3,120 paired calls and 3,072 paired Play
ticks. A/X/Y/P/SP, every byte below `$8000` including the APU images, and
cycles match. This is a finite current integration control, not a new
complete-song or native cadence claim.

`inverse(move(parent))` is byte-exact. Applied to installed `d908c532`, the
in-memory compacted image hashes to
`82c356f4fa0f0b0f4dde74bff4e7369a0ee8833da16068ead2978e5db540ae42`.

Run from the repository root:

```text
python -B tools/audit/run_bounded_build_v1.py --resume --output build/music-space-1213 --max-files 2 --timeout 300 -- python -B tools/audit/check_music_space_1213.py
```

The sole generated output is `build/music-space-1213/receipt.json`, SHA-256
`18f9118bd90c7ee7490536e640761aca33bacc0cabb888a761dfcf0a0bb4eda0`.
It records all bindings, controls and exact extents. The runner's storage
preflight and live two-file bound passed.

## Further data packing and obsolete streams

Do not count historical retired streams twice. Kirby's 114,032-byte old
capture retirement and the 34,366-byte Ryu retirement already funded
installed original drivers, scores, hosts, samples and relocations. The old
Bass-16 and Ryu-14 orphan streams likewise fed earlier allocations. Their
old source locations are not a fresh current-parent space grant.

The earlier FF typed score audit in `docs/qa/ff-space-1212.json` identifies
1,038 bytes unselected by the current 18 FF requests, largest fragment 758
bytes. It also gives a conservative live-score packing bound of 6,546
bytes. These are further conditional score-packing leads; this review does
not grant them or implement a pointer translation. The current full FF
bank-47 code plus that live score still totals 8,594 bytes, **402 bytes over
one bank**. Do not promise that packing FF releases its score bank.

The 14,437-byte long-match compression saving in
`music-storage-capacity-next-v2-1204.json` is a data-model result for old
parent `b060ef3c`, with a proposed decoder change. Later retirements and
allocations make it an outdated global capacity estimate. A new selected
stream/owner census and decoder timing proof would be required before
using it as current funding. The concrete 6 KiB dispatch compaction above
requires neither codec change nor stream relocation.

Protect all current allocations, including the reserved C50
`$C4B4..<$C76F`, Quick's three bank-104 score slots, all existing TMNT
components, Sunny CHR 743–755 and WRAM 4–7, and live Celeste CHR 740–742.
None participates in this proposal. Root still needs to grant the bank-47
extent, qualify Goku's freshly linked host/cues/ownership/interrupts and
playback, and run native FF regression on the final composed candidate.
