# Pit and GB Pit as the second player

Private source candidate 42ea7295ca31824081f0277239e7ca964871dbaf03c4542459b3b3d503f535ab is a child of d63fc776. The combined private co-op build includes this change. Use coop_pit_lift.source_parent() to reconstruct the original test input in memory. The new dispatch uses the existing 36 bytes at C78 CA05 and RAM12 B4AB up to the repacked art at B520. Only odd guest ID 9 borrows the partner horizontal fraction for fuel.

Both variants use 60 powered lift updates per landing. Hold A after jumping. Down or releasing A suspends thrust. Water disables thrust. The shared ceiling sweep runs on each ascent. This first pass allows the ordinary jump to slow before engaging lift. Wing poses and power-dependent hitbox tuning remain open.

CPU checks covered exhaustion, recharge, unpowered and underwater controls, ceiling contact and an unobstructed 90-pixel ascent over 60 updates. The movement regression suite passed 1,372 ordinary cases, 2,700 flight cases and 48 solid probes.

Mesen opened World 1-1 with Mario and Luigi leading each variant. Normal controller runs are in coop-fleet-p2-{pit,gbpit}.json. Separate test ROMs forced P2 to tier two for coop-powered-fixture-{pit,gbpit}.json. All four powered runs went from Y 192 with 60 fuel to Y 30 with zero fuel while P1 remained small. These tests do not verify collecting the flower naturally, full-stage completion or physical hardware.
