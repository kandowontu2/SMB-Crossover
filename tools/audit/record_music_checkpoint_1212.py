"""Save delivered versus private music work without promoting an uninstalled port."""
from pathlib import Path
import json
import hashlib

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/music-checkpoint-1212/receipt.json'
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
H=lambda v:hashlib.sha256(v).hexdigest()


def main():
    installed=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    assert H(installed.read_bytes())==PIN
    path=ROOT/'docs/qa/continuation-current.json';doc=json.loads(path.read_bytes())
    m=doc['MUSIC_PRIORITY_1211'];f=m['private_followup_1212']
    assert m['delivered']['SHA256']==PIN
    proofs=('ryu-inline-native','sunny-native-component','sunny-cold-public','sunny-code-bootstrap',
            'sunny-ram-player','sunny-compressed-ram-player','mmc5-music-wram','celeste-native-component')
    bindings={}
    for name in proofs:
        p=ROOT/'docs/qa'/f'{name}-1212.json';raw=p.read_bytes();assert json.loads(raw)['passed']
        bindings[p.relative_to(ROOT).as_posix()]=H(raw)
    f['Ryu']='Private a5722783 retains installed Parodius events and the faster inline native reader. Original state/APU and eight controls pass. Mean NMI saves200cycles against prior private427d, but gameplay remainsRyu32lag/64Main andThomas64/64. HOLD; not installed. See ryu-inline-native-1212.json.'
    f['Sunny']='Standalone original14cue component3725B plus123B caller-ZP wrapper passes938cold-source calls. Actual Mesen bufferedPPUDATA loads and compressed score decoding match938originalAPI calls across14cues. NOT installed: game host, lifecycle, SFX, IRQ and physical storage still open. See sunny-compressed-ram-player-1212.json.'
    f['Sunny_storage']='Full five-bank packed score15014B. Four packed code/public images2815B plus249B decoder and58B directories=18136B before loader/host. Numeric cue labels only; source scene labels unverified. A smaller six-cue first delivery is under consideration; no allocation granted.'
    f['MMC5_music_RAM']='Private reset diagnostic: current header09 provides32768B; header0A provides65536B with8distinctbanks and realCPU code execution fromRAM4. Downloads header remains09; no installed RAM expansion. See mmc5-music-wram-1212.json.'
    f['Celeste_MMC5']='Actual original8KiB engine and60score references match supplied original. Standalone6829B port retains423state bytes, MMC5pulse/DPCM intents. NOT installed. Asynchronous original DPCM ranges conflict with resident E code and cannot use transient C-window mapping. Cold host, sample residency and storage remain open.'
    f['CHR_alias_trial']='REJECTED. A self-funded418Bwide publisher replacement fits180B and finite source proof passes208128cases. Native first87roster openings passed, thenHulkHogan read6144bytes through a source loader that bypasses common aliases. Do not reclaim six blank pages or install this global rewrite. See chr-alias-native-rejected-1212.json.'
    f['art_tail_review']='Sunny728..739 has real foreign source/carrier keepers and is unavailable. Celeste743..755 is still under typed global ownership review; its zero native reads alone are not a lease. No art has been overwritten.'
    f['usage_cutoff']='Stop root and all helpers at20%remaining. Latest December12 account check26%remaining.'
    f['queue']='Root owns one Mesen queue. Every diagnostic restores candidate/controller in finally. Installed/public4fa5043c unchanged; no captures, backups, patches or releases.'
    path.write_text(json.dumps(doc,indent=2)+'\n')
    note='''# Music checkpoint — December 12

The delivered nightly and public tester download are both `4fa5043c`.
Parodius alternates now have original source music in every registered role.
The live tracker is 62 Completed, 3 Partial, 34 Not done and 2 Needs source review.
Sunny and Celeste remain **Not done** because these ports are not installed.

Sunny's original player now runs from MMC5 RAM in a private emulator diagnostic.
All fourteen cues match the original player's state, registers and ordered sound
commands across 938 calls. A second diagnostic loads packed scores through real
PPUDATA, decompresses them on the NES CPU and passes the same comparisons. This
does not yet test Sunny gameplay, original SFX mixing, IRQs or transitions.

The full packed Sunny payload needs 18,136 bytes before loader and host costs.
Storage placement remains the blocker. The proposed blank graphics aliases were
rejected after Hulk Hogan's actual loader read those pages. Sunny's historical
unused graphics tail is already reused. Celeste's tail requires further global
ownership checks; observing no reads in Celeste alone is insufficient.

The faster private Ninja Gaiden reader retains exact source playback and saves
about 200 interrupt cycles per update, but its gameplay lag remains unchanged.
It is held outside the nightly. Celeste's standalone music port retains the
MMC5 channels; asynchronous DPCM sample placement remains unresolved.

All source and private diagnostic results are saved separately from delivery
receipts. No private ROM, patch release, video or frame sequence was published.
'''
    (ROOT/'docs/qa/music-checkpoint-1212.md').write_text(note)
    result=dict(passed=True,installed_SHA256=PIN,private_ports_installed=False,
                proofs=bindings,source_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('Music checkpoint saved; nightly unchanged',PIN[:8])


if __name__=='__main__':main()
