# Controller two alternate selection

The d24fd3dd candidate is held. Keep the verified 32065391 co-op ROM for play.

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
off into RAM. The compact observer in `coop_cursor.py` fails before the
wrong-bank RTI. See `coop-cursor.json`. Direct selection passes.

Reproduce with `coop_private_probe.run(guests=('MR GIMMICK',),tour=True)`
under the bounded runner. A fix needs to prevent nested audio reentry
without skipping ordinary lag audio or changing the scanline split.
Preserve the two authenticated audio return addresses $E37B and $E400
and check all seven NMI replicas. Run the tour again from every slot,
including the remaining fourth-row leads, before promoting this candidate.
