"""Final source/native qualification, exact owner bounds and inverse journal."""
from pathlib import Path
from hashlib import sha256
import argparse,json,sys
import compose_lives_next_1221 as C
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def run(out):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)=='3616aa3fd4bd9b929af2bc0230b79fe448f8d3d78be6d77187c992ccd7a92840'
    assert C.inverse(image,raw)==raw
    proofs={};loaded={}
    def read(name,generated=None):
        path=ROOT/'docs/qa'/name
        if generated:
            blob=(ROOT/generated).read_bytes();path.write_bytes(blob)
        else:blob=path.read_bytes()
        q=json.loads(blob);proofs[path.relative_to(ROOT).as_posix()]=H(blob);loaded[name]=q
        return q
    prince=read('prince-immediate-source-1221.json')
    assert prince.get('passed')or prince.get('source_qualified'),'Prince source seal is required'
    assert prince['source_qualified']and not prince['observer_history']['current_error']
    for name,digest in prince['source_seal']['sources'].items():assert H((ROOT/'tools/audit'/name).read_bytes())==digest,name
    assert H((ROOT/'tools/audit/seal_prince_immediate_1221.py').read_bytes())==prince['source_seal']['source_SHA256']
    aggregate=read('prince-immediate-aggregate-1221.json','build/prince-flag-immediate-1221/receipt.json')
    assert proofs['docs/qa/prince-immediate-aggregate-1221.json']==prince['aggregate']['SHA256']
    assert aggregate['passed']and aggregate['parent_SHA256']==H(raw)
    assert aggregate['candidate_SHA256']==H(C.Prince.compose(raw))
    assert aggregate['source_SHA256']==H(Path(C.Prince.__file__).read_bytes())
    assert aggregate['parent_source_SHA256']==H(Path(C.Prince.Parent.__file__).read_bytes())
    stages=('fields','fault-matched','fault-ordinary','mount','isr-none','isr-matched','isr-ordinary')
    assert all(aggregate['qualification'][key]['passed']for key in stages)
    assert all(len(aggregate['qualification'][key]['rows'])==9 for key in('fault-matched','fault-ordinary'))
    assert len(aggregate['qualification']['mount']['rows'])==6
    assert aggregate['qualification']['warm']['passed']
    assert aggregate['whole']['cycles_saved']==24624
    clear=read('shared-lives-clear-pair-1221.json')
    sq=clear['source_qualification'];assert sq['passed']and sq['CPU_saved_per_call']==453
    for name,digest in sq['sources'].items():assert H((ROOT/'tools/audit'/name).read_bytes())==digest,name
    cf=read('cf-history-fallthrough-qualification-1221.json')
    assert cf['source_qualified']and cf['passed']and all(q['passed']for q in cf['stages'].values())
    assert cf['composer_SHA256']==H(Path(C.CF.__file__).read_bytes())
    assert cf['qualifier_SHA256']==H((ROOT/'tools/audit/qualify_cf_history_fallthrough_1221.py').read_bytes())
    native=read('lives-next-native-1221.json');repeat=read('prince-next-repeat-1221.json')
    bgm=read('lives-next-bgm-1221.json','build/lives-next-bgm-1221/receipt.json')
    menu=read('lives-next-menu-1221.json','build/lives-next-menu-1221/receipt.json')
    bus=read('shared-clear-dummy-native-1221.json');cf_native=read('cf-fallthrough-native-1221.json')
    for q in(native,repeat,bgm,menu):assert q['passed']and q['candidate_SHA256']==H(image)
    assert len(native['controls'])==12 and len(repeat['runs'])==3
    assert all(r['qm']['confirm_to_lives_frames']==134 and r['lives_to_stage_frames']==139 for r in repeat['runs'])
    assert bgm['samples']==576 and not any(bgm['counters'].values())
    assert menu['expected_samples']==505 and not any(menu['indicators'].values())
    assert bus['passed']and all(q['passed']and q['actual_read_count']==173 for q in bus['dummy_read_checks'].values())
    assert cf_native['passed']and cf_native['candidate_SHA256']==H(C.CF.compose(raw))
    assert all(q['qm']['confirm_to_lives_frames']==160 for q in cf_native['controls'].values())

    P=C.Prince.Parent.Parent.P
    allowed=set(range(C.Clear.Parent.AT,C.Clear.Parent.AT+36))|set(range(C.CF.AT,C.CF.AT+480))
    for logical in list(range(P.DECODER,P.DECODER+169))+list(range(P.Packet.WORKER+0x16a,P.Packet.WORKER+0x16a+80)):
        allowed.add(P.CHR+P.PAGES[logical//1024]*1024+logical%1024)
    allowed.update(range(P.COOKIE,P.COOKIE+16))
    changed=[i for i,(a,b)in enumerate(zip(raw,image))if a!=b]
    assert len(raw)==len(image)and set(changed)<=allowed
    a,b=P.Packet.carrier(raw),P.Packet.carrier(image)
    info=C.Prince.inspect(raw);direct=C.Prince.compose(raw)
    assert b==P.Packet.carrier(direct)
    for i,(x,y)in enumerate(zip(a,b)):
        if x!=y:assert P.DECODER<=i<P.DECODER+169 or P.Packet.WORKER+0x16a<=i<P.Packet.WORKER+0x16a+80
    restore=len(info['header_bytes'])+sum(len(info['packed'][i])for i in(0,3,1))
    assert a[restore:restore+254]==b[restore:restore+254]
    assert raw[C.CF.AT+480:C.CF.AT+24576]==image[C.CF.AT+480:C.CF.AT+24576]
    archive=(P.CHR+743*1024,P.CHR+756*1024)
    assert raw[archive[0]:archive[1]]==image[archive[0]:archive[1]]
    spans=[];index=0
    while index<len(raw):
        if raw[index]==image[index]:index+=1;continue
        start=index
        while index<len(raw)and raw[index]!=image[index]:index+=1
        spans.append(dict(file_start=start,before_hex=raw[start:index].hex(),after_hex=image[start:index].hex()))
    dependencies={}
    for module in tuple(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if not name:continue
        path=Path(name).resolve()
        if path.suffix=='.py'and path.is_relative_to(ROOT):dependencies[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for name in('tools/audit/install_lives_next_1221.py','tools/audit/qualify_lives_next_1221.py',
                 'tools/audit/probe_lives_next_1221.py','tools/audit/probe_prince_next_repeat_1221.py',
                 'tools/audit/probe_shared_clear_dummy_1221.py','tools/audit/qualify_prince_immediate_1221.py'):
        dependencies[name]=H((ROOT/name).read_bytes())
    q=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=H(raw),image_SHA256=H(image),
        sources=[dict(path=name,SHA256=digest)for name,digest in sorted(dependencies.items())],proofs=proofs,
        restore_spans=spans,exact_inverse=True,disjoint_proof=C.disjoint_proof(raw),changed_bytes=len(changed),
        ownership='Only existing Prince169+80/cookie, PRG10A24036B and CF480B. Encoded streams, final254B decoder, CF footer/atlas/archive, music archive743..755 and all other bytes remain literal.',
        verification=dict(Prince_frames_before=135,Prince_frames_after=134,three_starts=True,
            CF_frames_before=161,CF_frames_after=160,four_forms=True,shared_clear_CPU_saved=453,
            new_dummy_reads_per_clear=173,private_lives_controls=12,menu_inputs=505,BGM_inputs=576),
        excluded='All cooperative loaders, DMA omission, CPU music staging and the unqualified CF Elias child.',
        limitations='Overall loading/exit and stage idle lag remain open. Existing first4 Prince validator and legacyRAM1 fault terminal are preserved. No completed goal, zero-lag, old-savestate compatibility or full1-1 claim.')
    assert Pin.reverse(image,q)==raw
    out.mkdir(parents=True,exist_ok=True);data=(json.dumps(q,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(data);(ROOT/'docs/qa/lives-next-qualification-1221.json').write_bytes(data)
    assert Pin.normalize(image)==Pin.normalize(raw)and installed.read_bytes()==raw
    print('LIVES_NEXT_QUALIFIED',H(image),len(changed),len(spans),len(dependencies),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
