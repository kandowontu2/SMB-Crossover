# Scrooge music follow-up, December 12

Five DuckTales songs may fit on MMC5. The initial size estimate leaves
**180 bytes** for adapting the player, assuming we can reuse the space
occupied by the current Amazon theme. This is a static estimate for the
[Parodius build](pa-area-delivery-1212.json). Scrooge still plays Amazon.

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

The ranges total 6,740 bytes. Trace the indirect command dispatch at
`$8568` through `$E4` to check for additional code and score reads.
The initial scan found no direct DMC writes in the audio bank.

Run the five requests through the original driver. Confirm song identities
and full loops, then measure score reads, APU writes, RAM use, stack depth
and cycles. Use those results to size the relocated player and its connection
to the mixer. Test bank restoration, interrupts, pause and sound effects
before enabling playback.
