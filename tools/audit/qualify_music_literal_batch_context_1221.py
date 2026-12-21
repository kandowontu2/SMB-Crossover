"""Fresh batching Start gates; all21 prior sealed sources remain literal."""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json,time
import music_source_pin_1221 as Pin
import compose_music_literal_batch_1221 as C
import study_music_literal_batch_1221 as Study
import qualify_music_literal_inline_context_1221 as Prior

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
KEY='Music_literal_batch_context_1221'
DOC=ROOT/'docs/qa/music-literal-batch-context-1221.json'
REQUIRED=('admission','start-BURNS','start-MINI','start-JAY','start-STEVE')
PARENT='4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'
CHILD='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
SEAL=ROOT/'docs/qa/music-literal-inline-qualification-1221.json'
SEAL_SHA='15bf32f1defebccf8ce814e99bc2abf2b1700682ff410c6a7f98ead406e7ea1c'
CENSUS=ROOT/'tools/audit/census_roster_lives_costs_1221.py'
CENSUS_SHA='e6ad734b762ba748ea8c4336b6a0b45b30685de38b09794f558a62a9f283cde5'


def inputs():
    blob=SEAL.read_bytes();assert H(blob)==SEAL_SHA and H(CENSUS.read_bytes())==CENSUS_SHA
    seal=json.loads(blob);assert seal['qualified'] is True;sources=seal['source_seal']['sources'];assert len(sources)==21
    for n,h in sources.items():assert H((ROOT/n).read_bytes())==h,n
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PARENT
    image=C.compose(raw);assert H(image)==CHILD and C.inverse(image)==raw
    p=C.program();at,old,new=p['record'];assert raw[at:at+512]==old and image[at:at+512]==new
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    assert p['sizes']=={'HOOK':660,'EXT':465,'AUX':24}and len(p['after']['images']['EXT'])==466
    for n in('study_music_literal_batch_1221.py','compose_music_literal_batch_1221.py',
             'qualify_music_literal_batch_context_1221.py','qualify_music_literal_batch_admission_1221.py'):
        path=ROOT/'tools/audit'/n;sources[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    return raw,image,p,dict(parent_SHA256=PARENT,candidate_SHA256=CHILD,parent_source_seal_SHA256=H(blob),sources=sources,
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),packet_before_SHA256=H(old),packet_after_SHA256=H(new),
        after_labels_SHA256=H(json.dumps(p['after']['symbols'],sort_keys=True,separators=(',',':')).encode()))


def save(output,binding,stage,row,observer):
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault(KEY,dict(stages={}))
    if q.get('parent_SHA256'):assert all(q[k]==v for k,v in binding.items()),'Batch context binding changed'
    q.update(binding,schema='music-literal-batch-context-1221/v1',gate_schema_version=1,required_stages=list(REQUIRED),
        source_only=True,Mesen=False,ROM_files=0,native_qualified=False,installed=False)
    q['stages'][stage]=dict(row,observed_qualifier_SHA256=H(Path(observer).read_bytes()))
    q['passed']=q['complete']=set(q['stages'])==set(REQUIRED)and all(q['stages'][s]['passed']is True for s in REQUIRED)
    q['fault_scope']='PhysicalRAM4 version/header refusal and complete retry only; no payload-readback API or corrupted-zero-fragment guarantee.'
    q['interrupt_scope']='Fresh batch/new labels; private hardwareNMIoff+I1, real maskedIRQ; normalNMI at Restore after privateframes retire. Raw publicAXYP/SP unmasked. General BGM/publicentry mask closure belongs to primary qualifier.'
    outer[KEY]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n');DOC.write_text(json.dumps(q,indent=2)+'\n')


def finish(raw,binding):
    assert H(SEAL.read_bytes())==SEAL_SHA and H(CENSUS.read_bytes())==CENSUS_SHA
    for n,h in binding['sources'].items():assert H((ROOT/n).read_bytes())==h,n
    current=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert Pin.normalize(current)==Pin.normalize(raw)


def actual(output,stage):
    raw,image,p,binding=inputs();start=time.monotonic();save(output,binding,stage,dict(passed=False),__file__)
    text=inspect.getsource(Prior.Frozen.actual);scope=dict(vars(Prior.Frozen));scope.update(C=C,__file__=__file__)
    exec(compile(text,__file__+'::fresh-batch-Start','exec'),scope)
    names={'start-BURNS':'BURNS','start-MINI':'MINI MARIO','start-JAY':'JAY MCCRAY','start-STEVE':'STEVE HERMANN'}
    row=scope['actual'](image,names[stage],lambda r:save(output,binding,stage,r,__file__))
    assert row['passed']and row['reached_private_heads']>0 and row['enabled_normal_NMIs']>0
    assert row['counts']['masked_IRQ']==row['counts']['hardware_NMI_masked']==row['reached_private_heads']
    z=p['after']['symbols'];row.update(seconds=round(time.monotonic()-start,3),instantiated_observer_SHA256=H(text.encode()),
        current_labels={n:z[n]for n in('Restore','ReadSite1','LiteralFast','LiteralSlow','Advance','RefillCall')},
        RefillCall_opcode='JMP',full_raw_public_flags=True)
    finish(raw,binding);save(output,binding,stage,row,__file__)
    print('LITERAL_BATCH_START',stage,row['reached_private_heads'],row['minimum_SP'],row['seconds'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--stage',required=True,choices=REQUIRED[1:]);a=p.parse_args();actual(a.output,a.stage)
