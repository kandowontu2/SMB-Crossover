# Scrooge music on MMC5, December 12

The [five-song build](scrooge-native-1212.json) fits in the existing
2 MiB ROM. See the [track list and timing results](music-integration-1211.md#scrooge-mcduck).

* The [registry check](scrooge-host-1212.json) retired two Amazon recordings
  and redirected all 14 Scrooge selectors. The 52 other streams remain intact.
* The [Darkwing check](scrooge-dw-1212.json) moved 88 bytes of dispatch
  tables with four short readers to bank 51. A traversal of the score commands
  verified that the original data readers stay outside the reused span. This
  was necessary because one track did not repeat its entire internal state
  within 65,536 updates. The check includes both outcomes of repeat commands.
* The player uses 2,248 bytes at bank 49, `$C044` through `$C90B`. The
  first 68 bytes still serve the interrupt handler. The [score](scrooge-core-fast-1212.json)
  uses 4,104 bytes, including 192 in bank 42 and 320 in bank 103 from the
  [retired helpers](scrooge-space-1212.json).
* The [remaining allocation](scrooge-pool-1212.json) contains **393 bytes**
  across several gaps. The largest is **62 bytes**. This only counts the
  verified score and player allocation. Other banks may have unused space.

The following estimates describe earlier steps. Use the final allocation
above for subsequent work.

## Initial candidate after the Pit update

Scrooge played Amazon. Five DuckTales songs worked in isolation.
Their player and score need **2,173 more bytes** than the space available
after the Pit update, even if all 1,819 bytes of Amazon can be reused.

The [source test](scrooge-native-music-1212.json) identified nine distinct
loops after accounting for different starting points. It compared the
five-song player against 56,120 original updates. The test also checked 657
paused calls and 531 updates with the noise channel reserved for effects.
This player uses 2,235 bytes for code and 4,104 for music. Its measured cost
was about 4,322 to 4,704 cycles per update on average, peaking at 14,843.
Timing in the game remains untested.

### Where those bytes could come from

Pit uses 2,754 of the 5,101 previously free bytes. The trial DuckTales
player overlaps Pit in bank 46 and cannot be installed there.

Darkwing Duck runs relocated code in bank 51. The original copy in
physical bank 49 may provide 2,257 contiguous bytes at `$C044..$C915`.
Keep the first 68 bytes for the interrupt handler and the tables at
`$C915` and above. Four tables inside the proposed region still have
live readers. Moving their 88 bytes requires redirecting the reads and
checking every dispatch and indirect data read before reuse.

Three old Parodius routines could provide up to 848 additional bytes if
their callers have all been retired. In bank 42 the first range must end
at `$BD7A`, where a live 621-byte song starts. If both changes work, the
estimated margin is 844 bytes before adding the new calls, redirecting
reads and fitting the music into the remaining gaps. No space from these
two changes has been granted.

### Initial estimate before Pit

The [Parodius build](pa-area-delivery-1212.json) appeared to leave 180
bytes after the initial static estimate, including the Amazon allocation.

## Space in the crossover ROM

The new Parodius player leaves 5,101 bytes across 24 gaps in the music
allocation. The largest gap is 2,816 bytes in physical bank 46 at
`$B500..$C000`, file `$5D510..$5E010`. Its C-bank view is
`$D500..$E000`. The shared bank 102 player and other live cues stay in use.

The [retained music inventory](parodius-retire-1212.json) identifies
Scrooge's intro and loop as records 29 and 47. The two recordings occupy
1,819 bytes. Reusing them would bring the total to 6,920 bytes. First
verify that no remaining route reads them. The intervening 172 bytes at
`$A029..$A0D5` are excluded. All ranges below exclude the end address.
File offsets include the 16-byte NES header.

| Recording | Bank 7 CPU range | File range | Bytes |
| --- | --- | --- | ---: |
| Intro | `$A000..$A029` | `$E010..$E039` | 41 |
| Loop | `$A0D5..$A7C7` | `$E0E5..$E7D7` | 1,778 |

## Original cartridge

The retained DuckTales (USA) image has 131,088 bytes and SHA-256
`23f395b26644e9fce38b02973f16d8de2a69c358fd7934ec63404acafa1cfeb3`.
The UxROM interrupt handler maps 16 KiB bank 3 at `$C10B`, drains queued
requests through `$8003` at `$C124`, ticks `$8000` at `$C12A` and restores
the previous bank at `$C12D..$C132`.

| Component | Original CPU range | Original file range | Bytes |
| --- | --- | --- | ---: |
| Driver including embedded tables | `$8000..$896B` | `$C010..$C97B` | 2,411 |
| Shared tables and request directory | `$896B..$8AB0` | `$C97B..$CAC0` | 325 |
| Request 0 object | `$8AB0..$8EF7` | `$CAC0..$CF07` | 1,095 |
| Request 1 object | `$8EF7..$924D` | `$CF07..$D25D` | 854 |
| Request 2 object | `$924D..$9457` | `$D25D..$D467` | 522 |
| Request 3 object | `$9457..$97F0` | `$D467..$D800` | 921 |
| Request 4 object | `$97F0..$9A54` | `$D800..$DA64` | 612 |

The ranges total 6,740 bytes. The later test traced the indirect command
dispatch at `$8568` through `$E4`. The five songs use no DMC samples.

After relocation, repeat the source checks on the new layout. Test bank
restoration, interrupts, pause, sound effects and gameplay lag before
enabling playback.
