# TMNT additional score allocation

Root grants the following physical PRG bank 107 intervals for additional
native TMNT score data on parent
`efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7`.
CPU intervals are half-open in the A000 window:

| Interval | Bytes | Intended source track |
| --- | ---: | --- |
| B01B to B3A0 | 901 | 9, Sewer 2 |
| B6D2 to B959 | 647 | 12, Boss |
| BABB to BDEE | 819 | 15, Way to go! |

This decision relies on the exact current keeper exclusion in
[tmnt-extra-lease-review-1212.json](tmnt-extra-lease-review-1212.json),
SHA-256 `5ec37ec880fc3365798d816e93dc30c0b73d92e967daa450338b878d53030fd1`.
It rebound the current Kirby/Meta Knight data domains and current descriptor
roots, and excluded the retained 7,229-byte native TMNT map. The review's own
allocation flags remain false; this separate root decision grants the ranges.

The grant covers current normal initialized typed producers and their
registered private-frame/FarCall contracts. It does not promise malformed
descriptors or arbitrary corrupt state. Existing source bytes outside these
three intervals retain their owners. Track 4 is excluded: its proposed bank
104 placement still collides with twelve retained bytes.

Before a candidate may ship, its extra score graphs, source playback, read
boundaries, host selection, mapper/IRQ behavior and actual installed launch
must pass. This document reserves storage; it does not claim implementation
or delivery of the extra tracks.
