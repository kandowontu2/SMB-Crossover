"""Deliver the measured FF wrapper, then verify the installed launch context."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import run_ff_transport_native_1212 as Test
import install_tmnt_music_1212 as Prior

C,B,H,PIN=Test.C,Test.B,Test.H,Test.PIN
OUT=C.ROOT/'build/ff-transport-delivery-1212/receipt.json'
DOC=C.ROOT/'docs/qa'


def main():
    assert sys.argv[1:]==['--install']and __debug__
    raw=C.ROM.read_bytes()
    assert H(raw)==C.PARENT
    image=C.compose(raw)
    assert H(image)==PIN and C.inverse(image)==raw
    assert len(image)==len(raw)==2097168 and image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    hashes={}
    for key in ('ff-transport','ff-transport-native'):
        blob=(DOC/(key+'-1212.json')).read_bytes()
        proof=json.loads(blob)
        assert proof['passed']
        assert proof.get('candidate_SHA256',proof.get('ROM_SHA256'))==PIN
        for path,sha in proof.get('bindings',{}).items():
            if 'ff_transport'not in path:continue
            file=Path(path)
            if not file.is_absolute():file=C.ROOT/path if file.parent!=Path('.')else C.ROOT/'tools/audit'/path
            assert H(file.read_bytes())==sha,path
        hashes[key]=H(blob)
    model=json.loads((DOC/'ff-transport-1212.json').read_bytes())
    assert model['measured_cycles_saved_per_FF_Init_or_Play']==385
    private=json.loads((DOC/'ff-transport-native-1212.json').read_bytes())
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    q=dict(passed=False,installed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN,pre_guard=guard,proof_SHA256=hashes,
           installer_SHA256=H(Path(__file__).read_bytes()),backups=0,releases=0,captures=0,
           scope='Ten actual Downloads 1-1 openings including four FF classes. All28 class AudioTest selections and source replay. Save385cycles per music call; no native gameplay lag improvement.')
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        C.ROM.write_bytes(image)
        target.write_bytes(image)
        q['post_guard']=B.check(B.ROM)
        assert not q['post_guard']['matching_patch_files']and C.ROM.read_bytes()==target.read_bytes()==image
        q['openings']=Test.run(image,OUT,True)
        for name,row in q['openings']['cases'].items():
            for key in ('lag','previous_lag','APU_SHA256','measured_Main','writes'):
                assert row[key]==private['cases'][name][key],(name,key)
        save()
        source_observer=Prior.FF.N.observer
        def observer():
            old=Prior.FF.N.C
            p=old.program()
            p=dict(p,symbols=dict(p['symbols'],JCoreReturn=C.program()['symbols']['FfTransportCoreReturn']))
            with patch.object(old,'program',return_value=p):text=source_observer()
            return Prior.Menu.one(text,
                '(not ffBank(FC.return_pc,109)and not ffBank(FC.return_pc,110))',
                '(not ffBank(FC.return_pc,47))')
        with patch.multiple(Prior,C=C,PIN=PIN,OUT=OUT),patch.object(Prior.FF.N,'observer',observer):
            q['FF']=Prior.ff_playlist()
        old=json.loads((DOC/'tmnt-delivery-1212.json').read_bytes())['FF']
        for a,b in zip(q['FF']['rows'],old['rows'],strict=True):
            for key in ('name','title','first260_pitch_SHA256','APU_writes','ticks','pixel_hash'):
                assert a[key]==b[key],(key,a[key],b[key])
        assert script.read_bytes()==idle and target.read_bytes()==C.ROM.read_bytes()==image
        q['final_guard']=B.check(B.ROM)
        assert not q['final_guard']['matching_patch_files']
        assert C.compose(C.inverse(C.ROM.read_bytes()))==image
        q.update(passed=True,installed=True)
    except BaseException as error:
        q['failure']=repr(error)[:650]
        C.ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert C.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        raise
    finally:
        save()
        print('FF transport delivery',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
