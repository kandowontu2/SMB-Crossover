"""Fresh literal-inline Start gates; frozen shared-fetch proofs stay literal."""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json,time
import music_source_pin_1221 as Pin
import component_music_literal_inline_1221 as Component
import compose_music_literal_inline_1221 as C
import study_music_literal_inline_1221 as Study
import qualify_music_shared_fetch_context_1221 as Frozen

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
KEY='Music_literal_inline_context_1221'
DOC=ROOT/'docs/qa/music-literal-inline-context-1221.json'
REQUIRED=('admission','start-BURNS','start-MINI','start-JAY','start-STEVE')
SEAL=ROOT/'docs/qa/music-shared-fetch-qualification-1221.json'
SEAL_SHA='de6a23d759afb2654d33bd2ae9df285e9a2f14df27b287cc5ed4e0401c0107a1'


def inputs():
    blob=SEAL.read_bytes();assert H(blob)==SEAL_SHA
    seal=json.loads(blob);assert seal['qualified'] is True
    sources=seal['source_seal']['sources'];assert len(sources)==14
    for n,h in sources.items():assert H((ROOT/n).read_bytes())==h,n
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==Component.PARENT
    image=C.compose(raw);assert H(image)==Component.CHILD and C.inverse(image)==raw
    assert image==Component.compose(raw)
    p=C.program();at,old,new=p['record'];assert raw[at:at+512]==old and image[at:at+512]==new
    assert raw[:at]==image[:at] and raw[at+512:]==image[at+512:]
    assert p['sizes']=={'HOOK':660,'EXT':466,'AUX':24}
    for n in ('study_music_literal_inline_1221.py','component_music_literal_inline_1221.py',
              'compose_music_literal_inline_1221.py','qualify_music_literal_inline_context_1221.py',
              'qualify_music_literal_inline_admission_1221.py'):
        path=ROOT/'tools/audit'/n;sources[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    binding=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),parent_source_seal_SHA256=H(blob),sources=sources,
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),packet_before_SHA256=H(old),packet_after_SHA256=H(new),
        after_labels_SHA256=H(json.dumps(p['after']['symbols'],sort_keys=True,separators=(',',':')).encode()))
    return raw,image,p,binding


def save(output,binding,stage,row,observer):
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault(KEY,dict(stages={}))
    if q.get('parent_SHA256'):assert all(q[k]==v for k,v in binding.items()),'Context binding changed'
    q.update(binding,schema='music-literal-inline-context-1221/v1',gate_schema_version=1,required_stages=list(REQUIRED),
        source_only=True,Mesen=False,ROM_files=0,native_qualified=False,installed=False)
    q['stages'][stage]=dict(row,observed_qualifier_SHA256=H(Path(observer).read_bytes()))
    q['passed']=q['complete']=set(q['stages'])==set(REQUIRED)and all(q['stages'][s]['passed']is True for s in REQUIRED)
    q['fault_scope']='Existing physical-RAM4 header/version refusal and clean retry only; no payload-readback failure API or malformed-stream guarantee.'
    q['interrupt_scope']='Fresh candidate/new labels; private hardwareNMIoff/I1 with real maskedIRQ; normalNMI at actual reenable after privateframes retire. No old results relabelled.'
    outer[KEY]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n');DOC.write_text(json.dumps(q,indent=2)+'\n')


def finish(raw,binding):
    assert H(SEAL.read_bytes())==SEAL_SHA
    for n,h in binding['sources'].items():assert H((ROOT/n).read_bytes())==h,n
    current=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert Pin.normalize(current)==Pin.normalize(raw)


def actual(output,stage):
    raw,image,p,binding=inputs();start=time.monotonic();save(output,binding,stage,dict(passed=False),__file__)
    text=inspect.getsource(Frozen.actual);scope=dict(vars(Frozen));scope.update(C=C,__file__=__file__)
    exec(compile(text,__file__+'::fresh-literal-inline-Start','exec'),scope)
    names={'start-BURNS':'BURNS','start-MINI':'MINI MARIO','start-JAY':'JAY MCCRAY','start-STEVE':'STEVE HERMANN'}
    row=scope['actual'](image,names[stage],lambda r:save(output,binding,stage,r,__file__))
    assert row['passed'] and row['reached_private_heads']>0 and row['enabled_normal_NMIs']>0
    assert row['counts']['masked_IRQ']==row['counts']['hardware_NMI_masked']==row['reached_private_heads']
    row.update(seconds=round(time.monotonic()-start,3),instantiated_observer_SHA256=H(text.encode()),
        current_Restore_PC=p['after']['symbols']['Restore'],current_literal_site=p['after']['symbols']['ReadSite1'],
        current_literal_cold=p['after']['symbols']['LiteralCold'],current_literal_ready=p['after']['symbols']['LiteralReady'])
    finish(raw,binding);save(output,binding,stage,row,__file__)
    print('LITERAL_INLINE_START',stage,row['reached_private_heads'],row['minimum_SP'],row['seconds'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--stage',required=True,choices=REQUIRED[1:]);a=p.parse_args();actual(a.output,a.stage)
