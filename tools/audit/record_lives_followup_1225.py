"""Retain bounded source experiments without changing the installed nightly."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
ROWS=(
    ('build/menu-nmi-copy-publish-1215/receipt.json','Music_Awindow_outputs_positive_1225',
     'music-awindow-positive-1225.json','tools/audit/qualify_music_awindow_outputs_1225.py',
     'All32 cold/warm comparisons pass with exact final public state and declared mapper/source-read substitutions. NMI remains disabled. This prepares interruptible loading; it is not a standalone speed improvement.'),
    ('build/split-isr-1215/receipt.json','Music_wait_Rda94_funding_1221',
     'music-wait-rda94-funding-1225.json','tools/audit/audit_music_wait_rda94_funding_1221.py',
     'Logical reader and declared pointer cases pass. Current native/indirect/alternate/DMC ownership remains open; no new ROM lease or helper installation.'),
    ('build/split-isr-1215/receipt.json','Music_bank_staging_controller_1221',
     'music-bank-controller-1225.json','tools/audit/study_music_bank_controller_1221.py',
     'Rejected for speed. Exact two-bank outputs and bounded input in a component fixture; no integrated public, interrupt or native qualification.'),
    ('build/music-page-wait-1215/receipt.json','Music_wait_raw_mount_1221',
     'music-raw-wait-mount-1225.json','tools/audit/study_music_wait_raw_mount_1221.py',
     'Isolated raw mount, one real Start and focused faults; no complete public composer. At least82 additional code bytes required;64 page waits are not a wall-time improvement.'),
    ('build/menu-nmi-copy-publish-1215/receipt.json','Jay_typed_postwrapper_tail_1221',
     'jay-typed-postwrapper-tail-1225.json','tools/audit/study_jay_typed_postwrapper_tail_1221.py',
     'Typed carry producer only. Both pending/skipped constructors and foreign callbacks pass; forced nested-NMI A/C map changes keep qualification held. No DMA/controller or cadence change.'))


def run(out):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    before=installed.read_bytes();assert H(before)==PIN
    proofs={}
    for aggregate,key,name,source,scope in ROWS:
        outer=json.loads((ROOT/aggregate).read_bytes());q=outer[key]
        assert q['source_only']and not q['Mesen']and q['ROM_files']==0
        assert q['source_SHA256']==H((ROOT/source).read_bytes()),source
        data=(json.dumps(q,indent=2)+'\n').encode();target=ROOT/'docs/qa'/name
        if target.exists():assert target.read_bytes()==data,'Retained experiment changed'
        else:target.write_bytes(data)
        proofs[key]=dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(data),source=source,
            source_SHA256=q['source_SHA256'],scope=scope)
    layout=ROOT/'docs/qa/music-awindow-layout-1225.json';q=json.loads(layout.read_bytes())
    assert q['layout_only']and q['hardware_NMI_enable_unchanged']and q['parent_SHA256']==PIN
    assert q['source_SHA256']==H((ROOT/'tools/audit/study_music_awindow_outputs_1225.py').read_bytes())
    proofs['Music_Awindow_output_layout_1225']=dict(path=layout.relative_to(ROOT).as_posix(),SHA256=H(layout.read_bytes()),
        scope='Output-window/ZP/scatter layout. Runtime32 comparison is separately retained; hardware NMI remains disabled. Admission/interrupt/native work is unqualified.')
    result=dict(goal_complete=False,installed_unchanged=True,installed_SHA256=PIN,
        source_SHA256=H(Path(__file__).read_bytes()),proofs=proofs,
        current_direction='Keep physical low RAM0 for native NMI; stage generic output in A-window RAM5/6, preserve caller ZP00..07. Prove whole-loader behavior before enabling interrupts.',
        pending=['Typed continuous-NMI admission, real caller/stack/map/SMC/PPU state and native time/input/pixel qualification.',
                 'Public-loader code funding and full current Rogue-page indirect/alternate/DMC closure before any proposed lease.',
                 'Jay/Steve loader wall time, remaining character constructors and lives-screen exits.'],
        cleanup=dict(path='build/jay-fifo-source-milestone-1215/current.json',
            removed_generated_duplicate=True,bytes=25560,SHA256='c506b6bdfd004da306641032171f6ba366743580f5a94d0a9d688f3065e1ec3c',
            retained='docs/qa/lives-progress-1221.json',scope='Exact bytes compared before unlink; unique sources and evidence retained.'),
        usage=dict(stop_new_work_remaining_percent=22,stop_before_remaining_percent=20))
    data=(json.dumps(result,indent=2)+'\n').encode();(ROOT/'docs/qa/lives-followup-1225.json').write_bytes(data)
    p=out/'receipt.json';outer=json.loads(p.read_bytes());outer['Lives_followup_1225']=result
    temp=p.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(p)
    note=ROOT/'docs/qa/continuation-current.json';history=json.loads(note.read_bytes())
    assert history['CURRENT_NIGHTLY']['sha256']==PIN
    history['current_revision_1225']=dict(path='docs/qa/lives-followup-1225.json',SHA256=H(data),
        installed_unchanged=PIN,goal_complete=False,
        current='A-window music-output layout fits existing envelopes and all32 public/output comparisons pass with NMI off. Continuous-NMI admission, screen-mask lifetime and interrupt behavior remain pending. Rejected slow staging and unfunded raw-wait design retained; no PRG87 grant. Typed SEC producer held for nested-NMI map restoration. No new nightly delivery.')
    note.write_text(json.dumps(history,indent=2)+'\n')
    assert installed.read_bytes()==before
    print('LIVES_FOLLOWUP_SAVED',len(proofs),PIN,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
