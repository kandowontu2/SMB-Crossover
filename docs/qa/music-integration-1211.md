# Original music updates — December 11

The Downloads nightly is `75bf7fbc`. It retains Chip and Dale's original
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

Mini Mario and SMB1 Bowser now use native SMB music, replacing their Rygar
fallback. Their native SoundEngine handles the existing music and SFX queues;
this does not assert a separate Game Boy Mini soundtrack arrangement. SMB3
Bowser keeps its previous music route, and Rogue Dawn's context remains intact.

The source checks cover all twelve cue roles, all 24 individual SFX queue bits,
pause/resume/silence and foreign controls: 644 complete NMI pairs and 45,056
finite pairs. Another 624 actual IRQ vectors pass. All four actual Downloads
opening controller/result hashes match their private checks. The older
source-only attempt that changed V was rejected and fixed with PHP/PLP; it
was never installed. See [source](mario-native-music-source-1211.json),
[qualification](mario-music-qualified-1211.json) and
[delivery](mario-music-delivery-1211.json).

The remaining original soundtracks are still in progress. SMB3 has an exact compact stream component,
but its old storage plan overlaps newer characters. A source-funded original
Kirby/Meta driver replacement is being investigated to make room while
retaining MMC5. Its real DMC status, samples, timing and host lifecycle remain
open; its source prototypes are not installed. Everyone's music is not done.

The independent [bank review](kirby-bank-lease-review-1211.json) verifies a
possible eight-bank layout for the joint Kirby/Meta and SMB3 port while keeping
Chip/Dale, Mini Mario, existing non-music code, graphics and the MMC5 header.
That is a capacity result; the new host still needs integration checks.

The [Final Fantasy component](final-fantasy-music-component-1211.json) retains
the original game's executable score loops and compares all eleven selected
tunes against its original driver: 45,056 paired ticks and 193,458 ordered APU
stores, plus 2,550 lifecycle checks. Its 12 SMB area/event selections are an
explicit adaptation shared by the four classes. The component needs 9,548
bytes before host integration; it has no current bank allocation and is not
yet in Downloads.

Its separate [compact host export](final-fantasy-music-host-component-1211.json)
reduces the conditional payload to 9,474 bytes and reuses the existing mixer
image fields. Original table reads and borrowed scratch restoration have
targeted checks; the four-class route and physical placement remain pending.

The [native lag baselines](kirby-smb3-music-baselines-native-1211.json) cover
64 actual gameplay updates per target on the installed `75bf7fbc`: Kirby,
Meta Knight and the four SMB3 players each measured zero lag NMIs; SMB3 Bowser
measured 64. Their actual executed controller hashes were regenerated exactly
by `run_kirby_smb3_music_native_1211.py --baseline-check`. These are the old
music baselines, not results for the proposed original-driver update.

The first [private Kirby diagnostic](kirby-smb3-first-host-native-diagnostic-1211.json)
matched 76 original-driver calls, 260 ordered intents and the complete musical
state. It increased lag from zero to 17 NMIs per 64 gameplay updates. Its
water-theme source test also exceeded one frame before DMA and IRQ costs, so
that image is blocked from installation. The constructor is checkpointed in
Git at `df2a6533`; later branch and reader optimizations are being tested.

The [Darkwing component](darkwing-original-music-component-1211.json) retains
the full original NSF payload and executes its score loops. It passes all
eight selected requests: 2,048 play calls, eight init calls, 14,278 ordered APU
stores, and 2,816 inline-dispatch checks. Its conditional payload is 19,221
bytes. Cue lifecycle, mixer and bank integration are still pending.
