# Original music updates — December 11

The Downloads nightly is **`709e8aa3`**. SMB3 Mario, Luigi, Toad, Peach and
Bowser now use original SMB3 music and samples for all twelve registered
area/event roles. Kirby and Meta Knight use the original executable Kirby
driver and its full source payload, including DMC percussion. Chip/Dale's
Rescue Rangers driver and Mini Mario/SMB1 Bowser's native SMB music remain.

Actual Downloads launches for all seven changed music identities and the
37-hero sustained Music Test matched their private controller and observation
hashes. The local ROM was replaced directly, with no backup ROM, captures or
GitHub release. Patch guards are clear. Start fresh after reopening the ROM.

The source checks cover all twelve musical cycles, cue/SFX admission, pause,
silence, owner changes and 54 retained legacy records. There are 10,494 actual
resumed IRQ cases and 811,008 typed-writer comparisons. Native HUD IRQs stayed
on scanline 31. A full water-theme test executed 5,571 original plays and
verified 79,030 DMC reads; its maximum native NMI cost was 26,786 cycles.

The source timing budget is 29,530 cycles against 29,780 for the tested
nonrepeat packet/palette/browser cases, including conservative DMA and IRQ
allowances. It is not a proof for arbitrary repeat packets or every possible
rendering state. The mapper, header, CHR and RAM allocation sizes are unchanged.

Music has a measurable CPU cost. These are lag NMIs per 64 gameplay updates
in the same short, enemy-free opening; complete 1-1 clears and all powerups
are separate work.

| Character | Previous music | Current music |
| --- | ---: | ---: |
| Kirby | 0 | 14 |
| Meta Knight | 0 | 9 |
| SMB3 Mario / Luigi | 0 each | 4 each |
| SMB3 Toad / Peach | 0 each | 5 each |
| SMB3 Bowser | 64 | 64 |

Twenty-one foreign native controls retain their exact tested audio through a
source-verified unchanged-byte/input bridge. That keeps the original test
image hash; it does not describe 21 new runs on the final image. Mini Mario's
opening remains at zero lag in those controls. Further performance work is
still needed, especially for the Kirby family and existing slow characters.

Final Fantasy, Darkwing and TMNT have executable original-driver source
components ready. Final Fantasy's host addon is under review: its actual
Music Test registration and cold installed-image inverse need fixes before
native delivery. These games still use their donors in the installed ROM.
The [101-identity inventory](character-music-gaps-1211.md) lists 41 complete
donor identities, three partial Parodius soundtracks and version-specific gaps.

Evidence:

- [Qualification](kirby-smb3-qualified-1211.json): `83edc73c`, 1,861 bindings.
- [Actual Downloads delivery](kirby-smb3-delivery-1211.json): `c2252782`.
- [Source host](kirby-smb3-host-source-1211.json), [IRQ proof](kirby-smb3-irq-source-1211.json), [native openings](kirby-smb3-final-host-native-1211.json), [water stress](kirby-water-final-native-1211.json) and [foreign-control bridge](kirby-smb3-legacy-native-reuse-1211.json).
- [FF component](final-fantasy-music-component-1211.json), [compact FF export](final-fantasy-music-host-component-1211.json), [Darkwing](darkwing-original-music-component-1211.json) and [TMNT](tmnt-original-music-component-1211.json).

The first delivery attempt passed the emulator runs but read the wrong menu
receipt in Python, so it rolled back automatically. Its
[failure](kirby-smb3-delivery-orchestration-negative-1211.json) is retained.
The corrected installer gives that menu run its own bounded output root;
the successful delivery above reran all actual checks. Earlier over-budget
music hosts were private diagnostics and were never delivered.
