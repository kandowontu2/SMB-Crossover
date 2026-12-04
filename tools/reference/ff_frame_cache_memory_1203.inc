; Dedicated post-link MMC5 frame-cache allocation. No existing field is reused.
; The baseline linker BSS ends at $07EB; the source-domain allocation proof is
; docs/qa/shared-ff-lease-ram-final-source-1203.json, SHA-256 ff3ce0a7...419d47.
; This component reserves only $07EE. $07EB..$07ED and $07EF remain unclaimed.
; The final source qualifier binds these values to the generated operands.
; This declaration does not initialize RAM: the FF heartbeat must run before
; the first eligible scoped read. No RAM power-on value is assumed.

FwFrameHeaderLease         = $07EE
FwFrameHeaderLeaseBytes    = 1
FwFrameHeaderLeaseOff      = $00
FwFrameHeaderLeaseArmed    = $BF
FwFrameHeaderLeasePositive = $80

.assert FwFrameHeaderLease = $07EE, error, "Frame-cache native RAM ownership changed"
.assert FwFrameHeaderLeaseBytes = 1, error, "Frame-cache RAM allocation grew"
