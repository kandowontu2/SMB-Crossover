# Original music updates — December 11

The Downloads nightly is `fc3f7830`: Chip and Dale now use the original
*Chip ’n Dale Rescue Rangers* music driver and data through the shared mixer.
Their area and event selections, pause/resume, silence, owner changes and
borrowed audio state have focused source checks. The actual Downloads opening
reproduces the private emulator results for both characters.

Each native opening matched 70 original-driver calls, 460 ordered APU writes
and all 153 bytes of musical state at every call. The sample measured two lag
NMIs for 64 gameplay updates per character. It does not establish a complete
campaign or full-tune waveform comparison.

The host also passes 1,848 actual scanline IRQ cases, 2,529 paired legacy NMI
controls, and 15 native controls. Ordinary packed-music routes add 10 CPU
cycles per update; the shared Mike route adds 22. Existing songs, graphics and
gameplay are retained. No new RAM, backup ROM, captures or GitHub releases were
created. The earlier `6fd6e514` storage update was separately delivered after
18 actual Downloads comparisons.

Evidence:

- [Chip source](chip-music-host-source-1211.json): `2cb71379`, 1,823 bindings.
- [IRQ cuts](chip-music-irq-source-1211.json): `6e35a533`.
- [Qualified component](chip-music-qualified-1211.json): `f27420d3`.
- [Actual Downloads delivery](chip-music-delivery-1211.json): `f00f75d5`.
- [Music inventory](character-music-gaps-1211.md): all 101 identities, with
  original soundtracks, intentional sharing and donor gaps distinguished.

An earlier Pentarou control failed on the parent ROM because its ordinary
64-update autoscroll test encountered an enemy. Its 14 completed sibling
comparisons were retained; Pentarou passed the established 32-update opening
on both builds. That fixture failure was not treated as an audio regression.

Next are native SMB music for Mini Mario and SMB1 Bowser, followed by the
remaining original soundtracks. SMB3 has an exact compact stream component,
but its old storage plan overlaps newer characters. A source-funded original
Kirby/Meta driver replacement is being investigated to make room while
retaining MMC5. Its real DMC status, samples, timing and host lifecycle remain
open; its source prototypes are not installed. Everyone's music is not done.
