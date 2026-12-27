# Controller two alternate selection

The original failure was reproduced on d24fd3dd. The guard is in the
private co-op revision 7c69eac5. The earlier failure receipt is in Git
at 6183a6d2.

Controller two previously could not return to a supported base when the lead
selected an alternate in slots 2, 5, 7, 8, 9, 10 or 11. Save the lead's
variant fields before switching pads. The controller runs in
`coop-expanded.json` exercise all seven slots and launch with Mario after
reaching the base. The matrix still accepts 2,448 pairs.

The longer controller tour reaches all 24 partners with Mr Gimmick leading,
then starts with Mario. At gameplay update 138 a nested NMI interrupts
PRG29 at $AACC. The outer audio worker has mapped $9D while the foreground
shadow $0145 still holds $98. The nested audio exit restores $98. RTI
resumes in PRG24 at $AACC, reaches the unrelated RTI at $AACE and goes
off into RAM. The compact observer in `coop_cursor.py` detects that
wrong-bank return. Direct selection passes.

Reproduce with `coop_private_probe.run(guests=('MR GIMMICK',),tour=True)`
under the bounded runner. During lag service the handler decrements the
foreground busy flag from FF to FE and restores it after audio. Another
NMI during that service rearms the split and increments the skip count
but returns before switching A or running the audio driver. The two
authenticated audio return addresses $E37B and $E400 stay in place.
This guard covers reentry during lag service specifically.

The repaired route still encounters the interrupt at update 138, this
time at $AAB5 in bank 29 with the foreground shadow set to $98. It
returns in bank 29 and reaches update 260. See `coop-cursor.json`
for 32 starting slots and the partner list visited by each controller.
The tour starts gameplay with Mario after visiting each partner.
