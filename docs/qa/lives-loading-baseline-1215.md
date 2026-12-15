# Remaining lives-screen loading delays

Installed ROM: `0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301`.
The preceding goal turn made progress: it installed the qualified UI build,
verified actual Downloads launches, and pushed the source. The broader loading
goal remains active; the following waits are still present.

The complete 101-character native matrix was recorded on `49e805a6`. Its only
differences from the installed ROM are two menu background colors and one WWF
portrait origin operand. The qualified three-byte overlay changes no loader
code, encoded data, or instruction cost. These are retained observations,
not a claimed new 101-character run.

| Character or family | Start confirmation to lives image, frames |
| --- | ---: |
| Mario, Toad, Peach, Supermaaa and Kamikaze | 12 |
| Most established characters | 15–16 |
| Jay McCray | 336 |
| Steve Hermann | 335 |
| Prince of Persia | 318 |
| Burns, Smith, Iron, Beans | 200 |
| Sonic and Super Sonic | 58 |
| GetSu Fuma | 50 |
| Six WWF wrestlers | 48 |

The ordinary visible lives hold is intentional. `ScreenTimer=7` decreases
once per 21 Main updates; its initial phase varies. The observed lives-to-stage
intervals are 141–162 frames. Moving a blocking loader behind the image and
then running the whole timer would add the same wait, rather than remove it.

Current cold acquisition runs inside `MoveAllSpritesOffscreen`, reached by
screen task 0 before the palette and portrait. Prince and Contra Force also
execute private initialized actor code during palette setup. The exact paths
and requirements for a genuinely cooperative loader are in
[the acquisition study](lives-acquisition-study-1215.md).

Fresh **installed Downloads** profiling measured stable task-7 NMIs for Mario,
Prince, Jay, Burns and Sunny. Each rendering-enable prefix took 901 or 902 CPU
cycles, including one OAM DMA. Each had zero PPU data reads/writes before that
enable, and no busy NMI during the measured hold. Removing a proved redundant
static DMA could free about 514 cycles, but no such change is installed.
Any input pump needs a real deadline, mapping restoration, and a lives-aware
busy-NMI path; a small buffer alone is insufficient.

Evidence is aggregated in `build/global-lag-1214/dispatch.json` under
`lives_native_foot` and `stable_lives_vblank_native_1215`. The fresh profiler is
`tools/audit/profile_lives_vblank_native_1215.py`; it captures no images and
makes no script RAM writes.

New byte-oriented encoder prototypes fit the existing Prince/Jay carriers and
round-trip the authenticated decoded bytes. Full worker timing, failure paths,
interrupts and native qualification are still required. The installed ROM is
unchanged by these experiments.

The shared Drive upload is still blocked: a separate helper's browser session
also failed before UI access with the same kernel-assets path-not-found error.
That external blocker does not prevent the remaining source optimization.
