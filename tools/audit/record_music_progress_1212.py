"""Bind the delivered music, public bytes and current human tracker counts."""
from pathlib import Path
import json
import compose_parodius_events_1212 as C

ROOT,H=C.ROOT,C.H
OUT=ROOT/'build/music-progress-1212/receipt.json'
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'


def load(name):return json.loads((ROOT/'docs/qa'/name).read_bytes())


def save(name,value):(ROOT/'docs/qa'/name).write_text(json.dumps(value,indent=2)+'\n')


def main():
    raw=C.ROM.read_bytes();assert H(raw)==PIN and C.compose(C.inverse(raw))==raw
    delivered=load('parodius-events-delivery-1212.json');assert delivered['passed']and delivered['installed']
    shared=load('shared-nightly-download-1212.json')
    assert shared['passed']and shared['authenticated']is False and shared['response_SHA256']==PIN
    sheet=load('music-sheet-update-1212.json')
    assert sheet['installed_ROM_SHA256']==PIN and sheet['counts']=={'Completed':62,'Partial':3,'Not done':34,'Needs source review':2}
    doc=load('continuation-current.json');m=doc['MUSIC_PRIORITY_1211'];follow=m['private_followup_1212']
    follow['Parodius']='Installed4fa5043c. All42 controller Music Test choices and9 cold starts passed from Downloads. Original selection/death/game-over cues are source verified. Star reuses Bonus; SMB win/time-warning use documented source choices. See parodius-events-delivery-1212.json.'
    follow['Ryu']='Private427dfcdf source and Mesen original270-byte state/APU checks pass. Ryu32lag/64Main andThomas64lag/64Main. Hold. Original Main cost is unchanged; NMI adds2680cycles. A separate inline reader optimization is in progress. See ryu-current-1212.json, ryu-current-native-1212.json and ryu-current-profile-1212.json.'
    follow['Ryu_after_TMNT']='Safe B6/B5 score layout, packed A102 host, V2 raw87 return and V3 late-Play effect restoration are source-qualified on427dfcdf. Preserve live15 and both displaced source prefixes. Do not install that slower private candidate.'
    follow['Ryu_input']='Downloads now4fa5043c. First compose_parodius_events_1212.inverse to07a763da, then compose_ff_transport_1212.inverse to0ccae9e2 for NG layout/host. A fresh NG composite must reapply the Parodius events overlay using current packed host symbols and public segment views.'
    follow['Celeste_MMC5']='Authentic source rebuilt. The full8KiB engine and all60 indexed score-bank references match the supplied original ROM. Actual source songs23/25/36 plus12 other selected cues executed256updates each with MMC5 pulse writes. Port is NOT installed. See celeste-original-source-1212.json and celeste-original-api-1212.json; do not substitute aggregateNSF track IDs.'
    follow['Sunny']='Original MMC3 source driver APIs AD17/ADAD/AE69 and five data banks identified. Native Init and Play args captured in sunny-music-api-1212.json. Fourteen-cue original CPU footprint proof is in progress. Port NOT installed; tracker remains Not done.'
    follow['music_tracker']='Live Sheets saved:62 Completed,3 Partial,34 Not done,2 Needs source review. Supermaaa and Mini original soundtracks are unverified. Sunny/Celeste remain Not done. All3 Parodius alternate lifecycle slots are now implemented.'
    follow['usage_cutoff']='Stop all agents and root at20%remaining as requested. Latest account check December12 shows29%remaining.'
    verify='Actual Downloads42 Music Test choices,13146 original source calls,273-byte source states and ordered APU writes; nine cold 1-1 starts; menu pixels stable. Public Drive download matches exact installed bytes without authentication. Patch guards pass. No full traversal claim.'
    delivery_sha=H((ROOT/'docs/qa/parodius-events-delivery-1212.json').read_bytes())
    proof_sha=H((ROOT/'docs/qa/parodius-events-1212.json').read_bytes())
    m['delivered'].update(SHA256=PIN,parent_SHA256=C.PARENT,qualification='docs/qa/parodius-events-1212.json',
        qualification_SHA256=proof_sha,delivery='docs/qa/parodius-events-delivery-1212.json',delivery_SHA256=delivery_sha,
        verification=verify,music='Parodius alternates now use authentic source music for every area/event slot. Retains FF385cycle transport saving and12 TMNT themes. Tracker62 complete,3partial,34notdone,2needsreview.')
    m['current_source'].update(constructor='tools/audit/compose_parodius_events_1212.py',
        constructor_SHA256=H(Path(C.__file__).read_bytes()),selector='Two A102 journal rows,16bytes total. Source-owned dead filter stores11-cue table. Every other family and all native players/scores stay literal.',
        private='docs/qa/parodius-events-1212.json',verification=verify)
    m['remaining']='34 identities still borrow another game for every cue. Three alternates have partial coverage. Two Mario variants need original soundtrack comparison. Sunny and Celeste original engines are being prepared; NG optimization remains private. See music-sheet-update-1212.json.'
    doc['CURRENT_NIGHTLY'].update(sha256=PIN,parent_sha256=C.PARENT,receipt_path='docs/qa/parodius-events-delivery-1212.json',
        receipt_SHA256=delivery_sha,composer='tools/audit/compose_parodius_events_1212.py',verification=verify)
    save('continuation-current.json',doc)
    q=dict(passed=True,ROM_SHA256=PIN,recomposed_exact=True,public_SHA256=shared['response_SHA256'],
        counts=sheet['counts'],changed_docs=['continuation-current.json'],captures=0)
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(q)


if __name__=='__main__':main()
