**E27B1ED2 is installed in Downloads.** The user reported a continuous trill in every Celeste Mario song tested on an NES with EverDrive N8 Pro. The original Celeste Mario game sounds correct on that setup. The previous nightly was 380ABE94. A physical listening check of this replacement is still required.

The player now enables the MMC5 pulse channels without polling their length status every update. A simulated zero status made the previous host reset the pulses 128 times over 64 updates. The replacement resets them twice at startup. Mesen reports ordinary status throughout the original trace, so the fault test establishes a plausible mechanism rather than demonstrating the N8 Pro's behavior.

The port also suppressed some identical-value high-period writes that the original driver uses to restart a pulse. A small helper now carries those requests through the shadow registers. Its three callers return directly to the original channel continuation, where A is overwritten before use. Flags and X/Y are retained. A complemented cache value guarantees a rewrite for every possible high byte. When the high byte is zero, the host also refreshes sweep 08. Sweep is disabled in this initialized music path. Native sound effects retain their separate ownership checks.

Castle now uses original game song 27, **EMB Area-Sp**, from Map 3's Shadow Mario chase rooms. This is the third map counted from one, not the later Spelunker map. The supplied source maps song 27 to sb07. The older original has these chase rooms in physical PRG18, while the current source donor places them in PRG25. Only the castle entry changes among the fourteen cues.

The score was packed by sharing identical pattern suffixes at valid command boundaries and removing unreachable DPCM table entries. Musical pattern bytes and timing remain unchanged. The score uses 8,168 of the existing 8,192 bytes. The compressed packet uses all 10,528 bytes in its existing twelve CHR tails. No additional PRG, CHR, WRAM or sample space was allocated. The eleven-byte pulse helper occupies the existing Celeste core padding, and the pause helper stays in the existing 512-byte host.

Verification completed as follows.

- All fourteen pulse roles passed 768 CPU updates each, along with twelve native sound-effect queue cases and pause/resume checks. The comparison permits restored repeated phase writes and redundant disabled-sweep writes.
- The nine retained scores match their previous versions and the authenticated source. The chase score matches the source patterns in the relocated driver through its complete loop, including all 935 source bytes. These comparisons retain the port's existing DPCM adaptation.
- All fourteen BGM cues ran in Mesen. Each checked the full decoded score bank and immutable core/host bytes. There were no blank frames or nested NMIs in the observed playback windows.
- The Downloads filename passed the automatic-patch guard before and after replacement. Overworld and castle playback were repeated from that filename. Celeste's lives and initial gameplay images match the previous nightly exactly. Confirmation to the lives card remains 48 frames, followed by 141 frames to gameplay.

The soundtrack still uses the existing seven shortened DPCM samples and sample aliases. Those sounds are adapted and cannot establish full original-game audio fidelity. The nearby E125 sample prefix contains live CV3 and Sypha effects, so it was left intact. Restoring the full original sample set requires a separately qualified storage plan.

The usage floor was explicitly cancelled by the user. GitHub releases remain empty, Downloads was replaced without a backup, and the Drive update remains deferred to the user.

The [packet and inverse](celeste-chase-packet-1226.json), [CPU checks](celeste-trill-cpu-1226.json), [fourteen native cues](celeste-trill-all-cues-1226.json) and [installed delivery](celeste-audio-delivery-1226.json) bind these results to the tested bytes. The detailed private transcript predates the final helper and is historical. The original status trace is retained for comparison.
