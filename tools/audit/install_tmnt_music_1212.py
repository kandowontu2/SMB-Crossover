"""Install only the verified private MMC5 image and recheck Downloads in Mesen."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys

import run_tmnt_playlist_1212 as Menu
import run_tmnt_openings_1212 as Test
import run_ff_playlists_native_1211 as FF
import run_scrooge_ff_rooms_1212 as Areas

C,B,H,PIN=Test.C,Menu.B,Menu.H,Test.PIN
DOC=C.ROOT/'docs/qa'
OUT=C.ROOT/'build/tmnt-delivery-1212/receipt.json'
PROOFS=('full-space','kirby-holes','kirby-transitions','dw-retire','host','packed','fast-reader',
        'joint','game-irq','shared','playlist','rooms','baseline','opening')


def qualify(raw,image):
    assert H(raw)==C.PARENT and H(image)==PIN and C.inverse(image)==raw
    assert len(image)==len(raw)==2097168 and image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    hashes={}
    data={}
    for key in PROOFS:
        blob=(DOC/f'tmnt-{key}-1212.json').read_bytes()
        hashes[key]=H(blob)
        row=data[key]=json.loads(blob)
        assert row['passed'],key
        if 'parent_SHA256'in row:assert row['parent_SHA256']==C.PARENT,key
        if key in ('joint','game-irq','shared'):assert row['candidate_SHA256']==PIN,key
        if key in ('playlist','opening','rooms'):assert row['ROM_SHA256']==PIN,key
        for name,sha in row.get('bindings',{}).items():
            if name.endswith('.py')and'tmnt'in name and'1212'in name:
                source=Path(name)
                if not source.is_absolute():
                    source=C.ROOT/source if source.parent!=Path('.')else C.ROOT/'tools/audit'/source
                assert H(source.read_bytes())==sha,(key,name)
    assert data['kirby-holes']['ROM_SHA256']==C.PARENT and data['baseline']['ROM_SHA256']==C.PARENT
    assert data['kirby-transitions']['current_SHA256']==C.PARENT and not data['kirby-transitions']['proposed_slots_read_fetch_hits']
    dw=data['dw-retire']
    assert dw['input_SHA256']==C.PARENT and dw['retirement_granted_for_registered_initialized_owners']and dw['retired_reads_or_fetches']==0
    assert data['full-space']['native_parser_cases']==19654
    fast=data['fast-reader']
    assert fast['player_only_SHA256']==H(C.program()['player']['packed'])
    assert fast['playback']['paired_calls']==49164 and fast['readers']['cases']==61684
    assert sum(x['source']['normal_NMI_pairs'] for x in data['game-irq']['rows'])==356
    assert len(data['shared']['rows'])==14 and all(x['passed']for x in data['shared']['rows'])
    menu=data['playlist']
    assert menu['peak_NMI_cycles']<29780 and menu['distinct_themes']==12 and len(menu['rows'])==56
    assert len(data['rooms']['cases'])==20 and len(data['opening']['cases'])==20
    for name in C.TURTLES:
        cases=[r for r in data['rooms']['cases']if r['name']==name]
        assert len(cases)==len({r['pitch_SHA256']for r in cases})==5
        assert tuple(r['requests'][-1]+1 for r in cases)==C.Host.TRACKS[:5]
        assert cases[0]['pause']['frames']==20
        assert sum(r['sample_reads']for r in cases)>0
        assert data['opening']['cases'][name]['lag']<=1
    return data,hashes


def ff_playlist():
    # GB Pit was appended after the four class rows.
    original=FF.controller
    def nav(raw):
        return Menu.one(original(raw),"for i=1,4 do press('up')end","for i=1,5 do press('up')end")
    obj=SimpleNamespace(PIN=PIN,Prev=FF.Latest.Prev)
    with patch.multiple(FF,Area=C,Latest=obj,OUT=OUT,controller=nav):
        FF.main()
    q=json.loads(OUT.read_bytes())
    assert q['passed']and q['ROM_SHA256']==PIN
    assert q['original_calls']==8764 and q['distinct_pitch_signatures']==14 and len(q['rows'])==28
    for i in range(7):
        rows=q['rows'][i::7]
        assert len({r['title']for r in rows})==len({r['first260_pitch_SHA256']for r in rows})==4
    for i in range(4):assert len({r['title']for r in q['rows'][i*7:i*7+7]})==7
    return q


def main():
    assert sys.argv[1:]==['--install']and __debug__
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    raw=B.ROM.read_bytes()
    idle=script.read_bytes()
    before=B.check(B.ROM)
    assert not before['matching_patch_files']and idle.startswith(b'-- Shared Mesen queue idle.')
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    image=C.compose(raw)
    data,proofs=qualify(raw,image)
    control=json.loads((DOC/'wwf-delivery-1212.json').read_bytes())
    assert control['installed']and control['candidate_SHA256']==C.PARENT
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,proof_SHA256=proofs,
        pre_guard=before,backups=0,captures=0,releases=0,installer_SHA256=H(Path(__file__).read_bytes()),
        scope='Downloads 1-1 openings on four turtles and four FF classes, all 14 Leonardo and 28 class playlist selections. FF ground starts in Downloads, 16 private direct room starts including sky with 1-1 entry bits.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    if OUT.exists():
        prev=json.loads(OUT.read_bytes())
        assert prev.get('installed')is False
        q['prior_failure']=prev.get('failure')
    save()
    assert raw==B.ROM.read_bytes()==target.read_bytes() and script.read_bytes()==idle and B.check(B.ROM)==before
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(B.ROM)
        assert not q['post_guard']['matching_patch_files']and target.read_bytes()==B.ROM.read_bytes()==image
        assert C.inverse(B.ROM.read_bytes())==raw
        print('Installed and byte-verified',PIN,flush=True)
        q['openings']=Test.Base.run(image,'downloads',OUT,(*C.TURTLES,*FF.FF.NAMES))
        for name,r in q['openings']['cases'].items():
            old=data['opening']['cases'][name]
            for k in ('lag','APU_SHA256','measured_Main','writes'):assert r[k]==old[k],(name,k)
        save()
        q['tmnt']=Menu.run(image,OUT,True,(33,))
        assert q['tmnt']['rows']==data['playlist']['rows'][:14]
        save()
        q['FF']=ff_playlist()
        for x,y in zip(q['FF']['rows'],control['FF']['rows'],strict=True):
            for k in ('title','first260_pitch_SHA256','ticks','APU_writes','pixel_hash'):assert x[k]==y[k],k
        save()
        with patch.multiple(Areas.FF,Sky=SimpleNamespace(PARENT=PIN),OUT=OUT):Areas.FF.main()
        q['FF_rooms']=json.loads(OUT.read_bytes())
        assert q['FF_rooms']['ROM_SHA256']==PIN
        Areas.compare(q['FF_rooms'],control['FF_rooms'])
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files']and target.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and set(B.SHARED.iterdir())=={target,script}
        q.update(passed=True,installed=True)
    except BaseException as e:
        q['failure']=repr(e)[:650]
        B.ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert raw==B.ROM.read_bytes()==target.read_bytes() and B.check(B.ROM)==before
        raise
    finally:
        save()
        print('Delivery verified',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
