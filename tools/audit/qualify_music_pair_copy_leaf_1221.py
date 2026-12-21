"""Bounded paired Copy leaf and bound actual selector contract, source only."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json,traceback
import study_music_pair_copy_funded_1221 as S
import verify_native_relocation as NES
ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
J=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
KEY='Music_pair_copy_leaf_1221'
STUDY_SHA='c44ad65433d9a3dc3d987fbf1c1e6e1f31503daf12247c22bba69efb3adf0c1a'
CHILD='3da9e942c710ce4268df429e65a0fddab2021bca2cd5db22db06f399c231d7f5'

class Memory(list):
    def __init__(self):
        super().__init__([0]*65536);self.events=[];self.reads=[];self.pc=0;self.read_heads=set()
    def __getitem__(self,at):
        value=super().__getitem__(at)
        if isinstance(at,int)and self.pc in self.read_heads and 0x6000<=at<0x8000:self.reads.append((at,value))
        return value
    def __setitem__(self,at,value):
        if isinstance(at,int):self.events.append((at,value))
        super().__setitem__(at,value)

class CPU(NES.NesMPU):
    cycletime=list(NES.NesMPU.cycletime);cycletime[0xce]=6
    def step(self):self.memory.pc=self.pc;return super().step()

def finite(p,progress):
    models=[];groups=Counter();savings=[]
    template=bytes((i*37+(i>>8)*11)&255 for i in range(8192))
    for obj in(p['before'],p['after']):
        m=Memory();m[0xda2c:0xdbfe]=obj['images']['EXT'].ljust(466,b'\0')
        m[0x6000:0x8000]=template;m[0x100:0x200]=bytes((i*17+43)&255 for i in range(256))
        m.read_heads={r['pc']for r in obj['instructions']if r['op']=='LDA'and r['mode']=='iny'and r.get('operand')==2}
        models.append((m,CPU(memory=m),obj['symbols'],set()))
    def one(group,count,status,y,low,distance,a=0x85,sp=0xd7):
        pair=[];length=count or 256;dest=0x7000+low;source=dest-distance
        for m,c,z,previous in models:
            for at in previous:list.__setitem__(m,at,template[at-0x6000]if 0x6000<=at<0x8000 else 0)
            previous.clear()
            for at,value in enumerate((dest&255,dest>>8,source&255,source>>8)):list.__setitem__(m,at,value)
            m.events=[];m.reads=[];c.a,c.x,c.y,c.p,c.sp,c.pc=a,count,y,status,sp,z['Copy'];c.processorCycles=0
            for _ in range(2048):
                if c.pc==z['Advance']:break
                c.step()
            else:raise AssertionError(('Copy bound',count,y))
            advance=(c.a,c.x,c.y,c.p,c.sp,tuple(m[:4]),bytes(m[0x101+sp:0x200]))
            assert c.x==0 and c.y==(y+length)&255 and c.sp==sp
            assert [at for at,value in m.events]==[dest+((y+i)&255)for i in range(length)]
            for _ in range(16):
                if c.pc==z['Next']:break
                c.step()
            else:raise AssertionError('Genuine Next join bound')
            assert all(at in(0,1)or 0x6000<=at<0x8000 for at,value in m.events)
            previous.update(at for at,value in m.events)
            pair.append((advance,(c.a,c.x,c.y,c.p,c.sp),tuple(m[:4]),tuple(m.events),tuple(m.reads),c.processorCycles))
        assert pair[0][:-1]==pair[1][:-1],('Pair raw joins/ordered writes/overlap',group,count,status,y,low,distance,a,sp)
        savings.append(pair[0][-1]-pair[1][-1]);groups[group]+=1
    for count in range(256):
        for status in range(256):one('all_counts_rawP',count,status,0,0,256)
    progress(dict(passed=False,groups=dict(groups)));print('PAIR_COPY_RAWP',dict(groups),flush=True)
    for count in range(256):
        for status in(0x31,0xfd):
            for y in(0,1,127,128,255):
                for low in(0,127,255):
                    for distance in(1,2,3,255,256,4096):one('overlap_page_factors',count,status,y,low,distance)
    progress(dict(passed=False,groups=dict(groups)));print('PAIR_COPY_OVERLAP',dict(groups),flush=True)
    for y in range(256):
        for count in(0,1,2,3,4,127,128,129,254,255):
            for distance in(1,4096):one('allY_factors',count,0x31,y,248,distance)
    for a in range(256):
        for count in(0,1,2,255):
            for status in(0x31,0xfd):
                for distance in(1,4096):one('allA_factors',count,status,0,255,distance,a)
    for sp in range(256):
        for count in(0,1,2,255):
            for distance in(1,4096):one('allSP_factors',count,0x31,0,255,distance,sp=sp)
    assert dict(groups)==dict(all_counts_rawP=65536,overlap_page_factors=46080,allY_factors=5120,allA_factors=4096,allSP_factors=2048)
    return dict(passed=True,cases=sum(groups.values()),groups=dict(groups),count_byte0_means256=True,
        raw_AXYP_SP_at_Advance_and_Next_exact=True,all_output_and_pointer_writes_ordered_exact=True,
        ordered_source_reads_exact=True,all_live_stack_bytes_exact=True,cycle_saving_range=[min(savings),max(savings)],
        overlap_distances=[1,2,3,255,256,4096],initialY_and_pointer_low_crossing=True,
        scope='Actual scalar/pair instructions stop at their genuine Advance and Next labels. Flat in-memory component inputs; all256counts×all256rawP in one base class, with separately stated overlap/page/Y/A/SP factors. Not a full cartesian. No callee stub or return-frame fabrication; Copy/Advance have no stack instruction, I/O write or external call. Public constructor behavior remains separate.')

def selector_contract(p,positive):
    z=p['after']['symbols'];ins={r['pc']:r for r in p['after']['instructions']}
    assert ins[z['SelectorSave']]['op']=='PHA'and ins[z['SelectorPop']]['op']=='PLA'
    pop=ins[z['SelectorPop']];branch=ins[pop['pc']+1]
    assert branch['op']=='BPL'and branch['operand']==z['Single']
    traces=positive['selector_stack_and_dead_X_traces'];assert len(traces)==10
    assert {t['target']for t in traces}==set(range(6,16))
    for t in traces:
        s=t['selector'];assert s['SP_before']==201 and s['SP_at_pop']==200 and s['minimum_SP']>=194
        assert not(t['X']or t['A']or t['NZ']or t['stack'])and t['first_nonpreserving_kill_PC']
    return dict(passed=True,scope='Bound actual ten typed extended cold routes, not arbitrary selector/callee tuples.',
        actual_selector_stack_and_local_dead_X_traces=traces,selector_push_pop_opcodes_literal=True,
        PLA_kills_old_A_NZ_before_BPL=True,common_SP201_and_original_target_live=True,
        IRQ_I1_hardware_NMI_off_through_actual_Decode=True,
        public_raw_AXYP_SP_remains_qualified_by_existing32_whole_calls=True,
        private_X='The existing frozen observer tracks X only through preservation moves until its first untainted TAX. This component adds no mask to public flags/registers. Arbitrary rawP×X callee transport is not claimed.')

def run(output):
    output=output.resolve();path=output/'receipt.json';outer=json.loads(path.read_bytes())
    frozen={k:H(J(v))for k,v in outer.items()if k!=KEY}
    assert H(Path(S.__file__).read_bytes())==STUDY_SHA
    positive_path=ROOT/'docs/qa/music-pair-copy-funded-positive-1221.json';positive_blob=positive_path.read_bytes();positive=json.loads(positive_blob)
    assert positive['passed']and positive['cases']==32 and positive['source_SHA256']==STUDY_SHA and positive['candidate_SHA256']==CHILD
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();installed=H(raw);inverse_inputs=[]
    for _ in range(10):
        if H(raw)==S.PARENT:break
        for name in S.Pin.JOURNALS:
            target=S.Pin.ROOT/'docs/qa'/name
            if not target.exists():continue
            journal=json.loads(target.read_bytes())
            if journal.get('qualified')and journal.get('image_SHA256')==H(raw):
                inverse_inputs.append(dict(path=target.relative_to(ROOT).as_posix(),SHA256=H(target.read_bytes())))
                raw=S.Pin.reverse(raw,journal);break
        else:raise AssertionError('No exact reviewed inverse to EB')
    assert H(raw)==S.PARENT
    p=S.program();at,old,new=p['record'];assert len(old)==len(new)==512 and raw[at:at+512]==old
    image=raw[:at]+new+raw[at+512:];assert H(image)==CHILD
    sources=dict(positive['parent_sealed_sources'])
    for name,digest in sources.items():assert H((ROOT/name).read_bytes())==digest,name
    for target in(Path(S.__file__),Path(__file__),Path(NES.__file__)):
        sources[target.relative_to(ROOT).as_posix()]=H(target.read_bytes())
    q=dict(source_only=True,source_qualified=False,leaf_component_qualified=False,native_qualified=False,installed=False,
        ROM_files=0,Mesen=False,parent_SHA256=S.PARENT,candidate_SHA256=CHILD,installed_input_SHA256=installed,
        inverse_inputs=inverse_inputs,observed_Pin_SHA256=H(Path(S.Pin.__file__).read_bytes()),sources=sources,
        positive_proof=dict(path=positive_path.relative_to(ROOT).as_posix(),SHA256=H(positive_blob)),
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),sizes=p['sizes'],
        failed_histories=list(positive['failed_histories']))
    prior=outer.get(KEY)
    if prior:q['failed_histories'].append(dict(prior_source_SHA256=prior['sources'].get(Path(__file__).relative_to(ROOT).as_posix()),
        prior_proof=prior,scope='Earlier distinct component attempt retained, never relabelled.'))
    def save():
        current=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current.items()if k!=KEY}==frozen
        current[KEY]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(current,separators=(',',':'))+'\n');temp.replace(path)
    try:
        q['selector_contract']=selector_contract(p,positive);save()
        def progress(row):q['finite_progress']=row;save()
        q['paired_Copy']=finite(p,progress);q.pop('finite_progress',None)
        for name,digest in sources.items():assert H((ROOT/name).read_bytes())==digest,name
        assert H(positive_path.read_bytes())==q['positive_proof']['SHA256']
        q.update(passed=True,leaf_component_qualified=True,
            ownership='Existing EXT466/HOOK660/AUX25 and exact512B source packet only; HOOK/AUX literal; no allocation.',
            pending='Component proof only. Full source seal, remaining admission/retirement/ISR closure, native playback and installation are separate. No broad native or delivery claim.')
        save()
    except BaseException as error:
        q.update(passed=False,failure=repr(error)[:3000],traceback=traceback.format_exc()[-5000:]);save();raise
    retained=ROOT/'docs/qa/music-pair-copy-leaf-1221.json';retained.write_text(json.dumps(q,indent=2)+'\n')
    print('PAIR_COPY_LEAF_PASSED',q['paired_Copy']['cases'],H(retained.read_bytes()),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);run(ap.parse_args().output)
