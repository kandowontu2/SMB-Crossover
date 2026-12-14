# Contra Force graphics corruption

Status: fixed and delivered in `6e72d37e`. All four characters passed actual
Downloads launches and captured airborne poses; the tester download matches.

The original body atlas occupies physical CHR pages 959–967; projectiles use
968. Later allocations reused 959–961 for Donkey Kong Jr. and 962–968 for Mini
Mario. The allocation audits considered the CF executable carrier at 935–958
but omitted these graphics publishers. All ten historical allocation preimages
match the recovered CF artwork, confirming the overlap existed at allocation.

Native Burns frame 41 selects body record 28 and page 964 correctly. Its OAM
and palettes agree with the archived records, but the selected page contains
program instructions. The corrupted screenshot is byte-identical with the
recent CF header optimization removed. The new optimization is not the cause.

Authentic art has been recovered in memory from four exact members of the
retained October 31 source packet: 9,216 body bytes and 1,024 projectile bytes.
All 156 body records and 123 projectile records match the current metadata.
See `recover_cf_atlas_1214.py` for hashes and reproducible recovery.

The repair compresses CF's code into 935–949 and places the losslessly repacked
body at 950–957 and projectiles at 958. DK Jr./Mini 959–968 remain byte-identical.
The next CF transport optimization remains private.

Bowser's old all-FF 943 read now uses the identical protected page 925, with
byte-exact cold-load verification. The staged decoder performs a separate full
payload readback and restores its borrowed FF workspace before publishing the
version06 cache headers. Audio banks 4–7 remain unchanged.

Verification includes all four CF opening/attack/populated comparisons, four
actual Downloads image-hash matches, an observed projectile, and ten native
allocation controls covering Mini, DK Jr., both Bowsers and all Parodius ships.
Source proofs cover all poses/projectiles, cold constructors/readback faults,
192 busy NMIs, current foreign publishers and music reader domains.

Warm gameplay lag counts are unchanged. The first CF load takes roughly three
seconds longer because code is decompressed and verified. See
[the bound receipt](cf-chr-repair-1214.json) for exact scope and provenance.
