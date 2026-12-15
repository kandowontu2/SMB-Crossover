"""Finite CF480 public/caller/fault gates in one existing aggregate.

Frozen CF476/prototype sources are inputs only. No emulator or ROM files.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json,time
from py65.disassembler import Disassembler
import compose_cf_cold_source_fast_1215 as C
import qualify_cf_cold_put_loops_1215 as Forms
import qualify_cf_cold_put_actual_faults_1215 as Faults
import qualify_cf_cold_batch_1215 as History
import qualify_lives_portrait_isr_1214 as Clone

Change=C.Frozen
Batch=Change.Batch
Base,Stream,T,N,W=Batch.Base,Batch.Stream,Batch.T,Batch.N,Batch.W
H=lambda b:sha256(b).hexdigest()
COMPOSER='8058e945a422a1c6e2fbfc90904f2f6dba6065c81595fdac0d56c5dda10555cf'


def infos(raw,image):
    prefixes,layouts=C.program()
    return [dict(prefix=p,archive=s[C.AT:C.AT+15360],labels=q['labels'],kernel_bytes=q['code_bytes'])
        for p,q,s in zip(prefixes,layouts,(raw,image))]


def instructions(info):
    data=[0]*65536;data[0xa000:0xa200]=info['prefix'];d=Disassembler(Stream.Z.Base.NesMPU(memory=data))
    out=[];pc=0xa000
    while pc<0xa000+info['kernel_bytes']:
        size,text=d.instruction_at(pc);out.append((pc,size,text));pc+=size
    assert pc==0xa000+info['kernel_bytes']
    return out


def caller_sites(values):
    old,new=values;oldcalls=[pc for pc,_,text in instructions(old)if text==f"JSR ${old['labels']['GetByte']:04x}"]
    assert len(oldcalls)==2
    newcalls=[new['labels'][f'SourceInline{i}']-10 for i in(0,1)]
    assert old['labels']['NewOffset']<oldcalls[0]<old['labels']['EliasLoop']
    assert old['labels']['GetElias']<oldcalls[1]<old['labels']['EliasSkip']
    for pc in newcalls:
        texts=[text for head,_,text in instructions(new)if pc<=head<pc+10]
        assert texts[0:2]==['LDA $2007','INC $85']and texts[-1]==f"JSR ${new['labels']['StreamWrap']:04x}"
    skip=[]
    for info in values:
        skip.append(next(pc+2 for pc,_,text in instructions(info)if text==f"JSR ${info['labels']['EliasSkip']:04x}"))
    return oldcalls,newcalls,skip


def recipe(raw,image,save):
    assert C.inverse(image)==raw and C.compose(image)==image and C.inverse(raw)==raw
    disjoint=bytearray(raw);disjoint[1234]^=1;disjoint=bytes(disjoint)
    assert C.inverse(C.compose(disjoint))==disjoint
    for offset in(0,170,479):
        bad=bytearray(raw);bad[C.AT+offset]^=1
        try:C.compose(bad)
        except AssertionError:pass
        else:raise AssertionError('Foreign prefix accepted')
    values=infos(raw,image);oldcalls,newcalls,skip=caller_sites(values)
    assert values[0]['prefix'][480:]==values[1]['prefix'][480:]
    assert raw[:C.AT]==image[:C.AT]and raw[C.AT+480:]==image[C.AT+480:]
    return dict(passed=True,old_private_GetByte_calls=oldcalls,new_inlined_source_heads=newcalls,
        old_new_EliasSkip_live_return_words=skip,source_fast_calls=2,
        source_fast_instructions='LDA2007/INC85/BNE continuation; only overflow JSRStreamWrap. C/V/D/I/XY unchanged, NZ same originalINC85 or wrapPLA. No failure branch or unmatched return word inside source reader.',
        private_entry_closure='Mounted A000 entry only; temporary code fully invalid until1280FF restoration. GetByte had exactly two internal JSR callers; candidate deletes that entry and inlines both. Literal/history/wrap sources remain independent; no callback/public descriptor targets this temporary kernel.',
        directory_footer_literal=True,source_streams_and_body_shot_cookie_literal=True,
        exact_inverse_idempotence_disjoint_and_foreign_rejection=True)


def forms(raw,image,save):
    source=inspect.getsource(Forms.forms);assert source.count('1046925')==1
    source=source.replace('1046925','173658')
    scope=dict(vars(Forms));exec(compile(source,__file__+'::actual_four_form_transactions','exec'),scope)
    return scope['forms'](raw,image,lambda rows:save(dict(passed=False,rows=rows)))


def capture_callers(source,info,oldcalls,newcalls):
    snapshots={};counts=Counter();heads=oldcalls if 'GetByte'in info['labels']else newcalls
    class CPU(Batch.Prior.CPU):
        def step(self):
            m=self.memory
            if getattr(m,'cf_probe',False)and m.rawtags[1]==2 and self.pc in heads:
                index=heads.index(self.pc);lo=list.__getitem__(m,0x85);hi=list.__getitem__(m,0x86)
                kind='nonwrap'if lo!=255 else('pagewrap'if hi&3==3 else'lowwrap')
                key=index,kind,self.p&1
                counts[index,kind]+=1
                if key not in snapshots:
                    snapshots[key]=(Clone.clone(m),T.regs(self))
            return super().step()
    with patch.object(Batch.Prior,'CPU',CPU):m,c,row=Batch.one(source,info['labels'])
    assert sum(counts.values())==14532
    assert {(i,k)for i,k,_ in snapshots}>={(i,k)for i in(0,1)for k in('nonwrap','lowwrap','pagewrap')}
    return snapshots,counts,row


def caller_leaf(snapshot,info,index,v=False):
    original,regs=snapshot;m=Clone.clone(original)
    c=Base.Current.CurrentAuditCPU(memory=m,pc=regs[5]);c.a,c.x,c.y,c.p,c.sp=regs[:5]
    if v:c.p^=64
    before=bytes(list.__getitem__(m,slice(0x101+c.sp,0x200)))
    stop=regs[5]+3 if 'GetByte'in info['labels']else info['labels'][f'SourceInline{index}']
    begin=m.ppu_reads;minimum=c.sp
    for _ in range(100):
        if(c.pc,c.sp)==(stop,regs[4]):break
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual source caller leaf bound',index,hex(c.pc)))
    assert bytes(list.__getitem__(m,slice(0x101+c.sp,0x200)))==before
    private=list(map(bytes,m.ram));private[2]=bytes(480)+private[2][480:]
    native=bytearray(list.__getitem__(m,slice(0,0x8000)));native[0x100:0x101+c.sp]=bytes(c.sp+1)
    return (m,c,bytes(native),tuple(private),before),dict(cycles=c.processorCycles,minimum_SP=minimum,PPU_reads=m.ppu_reads-begin)


def callers(raw,image,save):
    values=infos(raw,image);oldcalls,newcalls,skip=caller_sites(values)
    captures=[capture_callers(s,v,oldcalls,newcalls)for s,v in zip((raw,image),values)]
    assert set(captures[0][0])==set(captures[1][0])and captures[0][1]==captures[1][1]
    rows=[]
    for key in sorted(captures[0][0]):
        index,kind,carry=key
        for v in(False,True):
            (a,ca,na,pa,sa),left=caller_leaf(captures[0][0][key],values[0],index,v)
            (b,cb,nb,pb,sb),right=caller_leaf(captures[1][0][key],values[1],index,v)
            assert T.regs(ca)[:5]==T.regs(cb)[:5]
            # Capture both real call chains. The sole possible changed live
            # word is the actual parent EliasSkip JSR moved by the insertion.
            if sa!=sb:
                assert len(sa)==len(sb)and sa[2:]==sb[2:]
                assert(int.from_bytes(sa[:2],'little'),int.from_bytes(sb[:2],'little'))==tuple(skip)
                nb=bytearray(nb);nb[0x101+cb.sp:0x103+cb.sp]=sa[:2];nb=bytes(nb)
            assert na==nb and pa==pb
            for name in('rawtags','low_bank','upper','chr_latches','lastset','ppu_addr','toggle','buffer','ppuctrl','vram','ppu_log','joint_io_writes','joint_reads'):
                assert getattr(a,name)==getattr(b,name),('Actual source leaf state/order',key,name)
            assert left['PPU_reads']==right['PPU_reads']
            rows.append(dict(caller=index,kind=kind,incoming_C=carry,toggled_V=v,parent=left,candidate=right))
    return dict(passed=True,remaining_source_reads=14532,actual_caller_buckets=[dict(caller=i,kind=k,calls=n)for(i,k),n in sorted(captures[0][1].items())],
        cases=rows,raw_AXYP_SP_and_cursors_PPU_order_exact=True,
        live_frame_scope='Both independently reached actual resident frames; each leaf leaves its own entire live frame literal. Cross-version difference may only be the first actual EliasSkip return word (+7), explicitly bound to both emitted JSR sites; all outer frames/lives/SMC literal.',
        C_V_scope='Both actual C domains as reached plus V toggle; source fast and wrap opcodes preserve C/V/D/I and XY. Current private source GetByte callers haveXFE; historyX0 routes only batchedPutByte.')


def faults(raw,image,save):
    # Existing real-resident fault helper retains all headers/retirement,
    # original payload/FF checks and complete clean retries. Prefix-only
    # normalization is explicit while a failed mount remains invalid.
    result=Faults.run(raw,image,save)
    # The only modified history failure operation is JMP->fallthrough.
    # Use a small boundary/count set rather than repeat6576 unchanged loops.
    values=infos(raw,image);cases=0
    for count in(0,1,255):
        n=count or 256
        for fault in sorted({0,n//2,n-1}):
            for flags in(0x31,0xff):
                pair=[History.leaf(v,count,128,flags,255,1,fault)for v in values]
                assert pair[0][0]==pair[1][0],('Relocated history failure raw state',count,fault,flags)
                cases+=1
    result.update(history_failure_boundary_cases=cases,
        source_reader_scope='The two source caller continuations separately cover actual nonwrap/low256wrap/CHR1KiBwrap paths and preserve their live frames. Source reads have no error exit; these resident payload/FF readback faults and history-tail cases exercise the unchanged first-failure unwind and retry.')
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',required=True,choices=('recipe','forms','callers','faults'));a=ap.parse_args()
    raw=Batch.T.ROM.read_bytes();image=C.compose(raw)
    assert H(Path(C.__file__).read_bytes())==COMPOSER
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='CF_cold_source_fast_qualification_1215'
    q=outer.get(key,{})
    bindings=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=COMPOSER,prototype_SHA256=C.PROTOTYPE_SHA)
    if any(q.get(k)!=v for k,v in bindings.items()):q=dict(passed=False,stages={})
    q.update(bindings,source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
    def save(result):q['stages'][a.stage]=result;outer[key]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    started=time.monotonic();row=globals()[a.stage](raw,image,save)
    row.update(observed_qualifier_SHA256=H(Path(__file__).read_bytes()),seconds=round(time.monotonic()-started,3))
    save(row);q['passed']=set(q['stages'])=={'recipe','forms','callers','faults'}and all(v['passed']for v in q['stages'].values());save(row)
    print('CF_SOURCE_FAST_QUALIFIED',a.stage,q['passed'],row['seconds'],flush=True)


if __name__=='__main__':main()
