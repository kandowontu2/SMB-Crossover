# Lives loading follow-up

Downloads still contains **AEC2B866**. This follow-up has not installed a new
nightly. The delivered build has the corrected lives portraits and names and
the startup splash. Loading and stage-entry lag remain unfinished.

## Private improvements being checked

| Change | What passed | What remains |
| --- | --- | --- |
| Earlier music setup before gameplay | Four ordinary source routes and eight Mesen runs. Mario, Scrooge, Kirby and Octopus retain exact menu/lives images and the same stage-entry frame. Audio writes inside the first two NMIs match. Scrooge, Kirby and Octopus each go from one early-stage missed-input frame to zero; Mario stays at zero. | Title, busy/catchup and interrupt contracts, followed by broader roster controls. |
| Interruptible Jay/Steve music loading, paired-copy version `3172` | Twenty Mesen runs across five Start timings. Both actors have zero input-free full frames inside the music-loading window, exact images and no rendered graphics-source reads. Source caller, output, reader and continuation checks pass. | Loading takes one or two extra elapsed frames. The main loader still blocks, and the separate character constructor still stalls. |
| Revised final wait, version `6aa` | Fits the same 206-byte helper. All 32 nonadmitted cold/warm source calls, current reader audit and both periodic Start comparisons pass. Forced normal NMIs at 195 publisher instruction heads per actor preserve live state. | Finish both caller continuations, then native timing and broader normal-producer/input/fault controls. Forced interrupt tests do not prove physical reachability. |

The first earlier-music comparison stopped on a control-mailbox write. The
revised observer keeps the raw writes and records whether each happened inside
NMI or in the following Main. The extra write belongs to Main completion; it
is not an extra audio register write. The initial failed comparison remains
retained separately.

The original changed Y register and dispatch-pointer observations also remain
retained. Their source proofs apply to the four checked ordinary routes; they
are not a blanket permission to ignore register or scratch differences.

## Remaining work

- Qualify and deliver useful private improvements without changing music,
  artwork, public state or input behavior.
- Reduce the separate Jay/Steve character-constructor delay and review the
  remaining roster constructors and lives-to-stage spikes.
- Keep testing actual game updates and input polls. An intentional lives-screen
  timer is reported separately from CPU lag.

No new ROM, video or frame-image forest is retained for these experiments.
Source and evidence are pushed to GitHub; releases remain empty. The tester
Drive file is left to the user to update, as requested.

Evidence: [lives-followup-1225.json](lives-followup-1225.json).
Stop new work at **22% usage remaining**, leaving room to save and push before
the user's **20% floor**. The goal remains incomplete.
