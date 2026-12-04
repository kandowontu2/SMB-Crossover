; A separate post-link BSS contribution preserves the frozen native layout.
.setcpu "6502"
.include "ff_frame_cache_memory_1203.inc"
.export FwFrameHeaderLeaseStorage
.segment "FF_FRAME_CACHE_RAM"
FwFrameHeaderLeaseStorage: .res FwFrameHeaderLeaseBytes
.assert FwFrameHeaderLeaseStorage = FwFrameHeaderLease, lderror, "Frame-cache BSS moved"
