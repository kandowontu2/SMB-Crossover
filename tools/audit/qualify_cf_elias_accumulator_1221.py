"""Separate CF Elias child: real caller/lifetime/transaction/fault/ISR gates."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,time
import compose_cf_elias_accumulator_1221 as C
import qualify_cf_history_fallthrough_1221 as Q
import check_cf_literal_batch_positive_1221 as Fixture
import qualify_lives_portrait_isr_1214 as Clone
import music_source_pin_1221 as Pin

Batch,Stream=Fixture.Batch,Fixture.Stream
H=lambda b:sha256(b).hexdigest()
KEY='CF_Elias_accumulator_qualification_1221'
REQUIRED={'recipe','callers','lifetime','forms','faults','isr-BURNS','isr-SMITH','isr-IRON','isr-BEANS','isr-literal','isr-history'}


def instructions(code):
    from py65.disassembler import Disassembler
    data=[0]*65536;data[0xa000:0xa1e0]=code
    d=Disassembler(Stream.Z.Base.NesMPU(memory=data));pc=0xa000;out={}
    while pc<0xa1e0:
        n,text=d.instruction_at(pc);out[pc]=(n,text);pc+=n
    return out


def recipe(raw,image,save):
    (old,_),(new,_)=C.program()
    assert C.inverse(image)==raw and C.compose(raw)==image and C.compose(image)==image and C.inverse(raw)==raw
    assert raw[:C.AT]==image[:C.AT]and raw[C.AT+480:]==image[C.AT+480:]
    canonical,_=Pin.read();canonical=C.Frozen.Parent.compose(canonical)
    assert C.inverse(C.compose(canonical))==canonical
    altered=bytearray(raw);altered[1234]^=1;altered=bytes(altered)
    assert C.inverse(C.compose(altered))==altered
    for original,fn in((raw,C.compose),(image,C.inverse)):
        for offset in range(512):
            bad=bytearray(original);bad[C.AT+offset]^=1
            try:fn(bad)
            except AssertionError:pass
            else:raise AssertionError(('Foreign prefix accepted',offset))
    return dict(passed=True,foreign_prefix_rejections=1024,inverse_idempotence_disjoint_exact=True,
        normalized_parent_SHA256=H(canonical),normalized_child_SHA256=H(C.compose(canonical)),
        restore_spans=[dict(file_start=C.AT,before_hex=old.hex(),after_hex=new.hex())],
        code_used=[472,480],prefix512_footer32_literal=True,all_outside480_literal=True,
        packet14975_and_body_shot_DK_Mini_925_unchanged=True,all1280FF_and_fullcache07_unchanged=True,
        closure='Only existing resident A000 entry. Three typed Elias call families remain private; EliasSkip retains original TYA/BCS/RTS entry. No new callback, RAM or descriptor. CopyInit X lifetime separately checked; function return AXYP/Y and caller first uses separately checked.',
        register_algorithm='Data ASL/ROL A and subsequent prefix ASL remain in order. A holds accumulator; Y is saved only if that prefix requires refill. LDA2007/INC85/BNE/JSRwrap/ROL/STA82 are original. TYA restores accumulator after refill; final TAY publishes Y and original N/Z. C/V/I/D preserved exactly at typed returns.')


def callers(raw,image,save):
    (old,ol),(new,nl)=C.program();tables=[instructions(c)for c in(old,new)]
    names=('GetElias','GetEliasPost','EliasLoop');sites=[]
    for labels,table in zip((ol,nl),tables):
        family={name:[]for name in names}
        for pc,(_,text)in table.items():
            for name in names:
                if text==f"JSR ${labels[name]:04x}":family[name].append(pc)
        assert {k:len(v)for k,v in family.items()}=={'GetElias':1,'GetEliasPost':2,'EliasLoop':1}
        sites.append(family)
    mapped={pc:(name,i,sites[1][name][i])for name,values in sites[0].items()for i,pc in enumerate(values)}
    base=Batch.Prior.CPU;leafCPU=Q.timed_cpu(base);counts=Counter();returns=Counter();refills=Counter();pending=None;minimum=255
    class CPU(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            nonlocal pending,minimum
            m=self.memory
            if getattr(m,'cf_probe',False)and m.rawtags[1]==2:
                if pending and(self.pc,self.sp)==pending['return']:
                    v=pending;other,cc=v['model'],v['cpu']
                    assert Batch.T.regs(self)[:5]==Batch.T.regs(cc)[:5],('Typed Elias rawAXYP/SP',v['key'],Batch.T.regs(self),Batch.T.regs(cc))
                    for lo,hi in((0,0x17b),(0x101+self.sp,0x8000)):
                        assert list.__getitem__(m,slice(lo,hi))==list.__getitem__(other,slice(lo,hi)),('Caller native/liveframe',v['key'],lo,hi)
                    left=list(map(bytes,m.ram));right=list(map(bytes,other.ram));right[2]=old+right[2][480:]
                    assert left==right,('Caller all8WRAM/metadata',v['key'])
                    for field in('rawtags','low_bank','upper','chr_latches','lastset','ppu_addr','toggle','buffer','ppuctrl','vram','ppu_reads'):
                        assert getattr(m,field)==getattr(other,field),('Caller device',v['key'],field)
                    for field,start in v['logs'].items():
                        assert getattr(m,field)[start:]==getattr(other,field),('Caller order',v['key'],field)
                    name=v['key'][0];counts[name]+=1;returns[name,self.y]+=1
                    read=m.ppu_reads-v['reads'];refills['cases_with_refill'if read else'cases_without_refill']+=1
                    refills['PPUDATA_reads']+=read
                    refills['low_cursor_wrap_cases']+=int(m[0x85]<v['source_lo'])
                    refills['CHR_page_wrap_cases']+=int(m.ram[2][Stream.PAGE-Stream.ORIGIN]!=v['source_page'])
                    pending=None
                    if sum(counts.values())%2000==0:
                        save(dict(passed=False,cases=sum(counts.values()),entries=dict(counts)));print('CF_ELIAS_CALLERS',sum(counts.values()),flush=True)
                if self.pc in mapped:
                    assert pending is None
                    name,index,newpc=mapped[self.pc]
                    if name=='EliasLoop':assert self.a==self.y
                    prior=m.cf_ordered_RAM;m.cf_ordered_RAM=[]
                    try:other=Clone.clone(m)
                    finally:m.cf_ordered_RAM=prior
                    other.ram[2][:480]=new;other.cf_probe=True
                    other.cf_store_labels=set();other.cf_compare_labels=set()
                    for field in('cf_ordered_RAM','ppu_log','joint_io_writes','joint_reads'):setattr(other,field,[])
                    cc=leafCPU(memory=other,pc=newpc);cc.a,cc.x,cc.y,cc.p,cc.sp=self.a,self.x,self.y,self.p,self.sp
                    for steps in range(2048):
                        if(cc.pc,cc.sp)==(newpc+3,self.sp):break
                        minimum=min(minimum,cc.sp);cc.step()
                    else:raise AssertionError(('Actual Elias leaf bound',name,index,hex(cc.pc)))
                    pending=dict(model=other,cpu=cc,key=(name,index),return_=(self.pc+3,self.sp),
                        logs={field:len(getattr(m,field))for field in('cf_ordered_RAM','ppu_log','joint_io_writes','joint_reads')},
                        reads=m.ppu_reads,source_lo=m[0x85],source_page=m.ram[2][Stream.PAGE-Stream.ORIGIN])
                    pending['return']=pending.pop('return_')
            return super().step()
    with patch.object(Batch.Prior,'CPU',CPU):_,_,row=Fixture.fixture()(raw,ol)
    assert pending is None and counts=={'GetEliasPost':6806,'GetElias':4338,'EliasLoop':3066}
    assert refills['PPUDATA_reads']-refills['CHR_page_wrap_cases']==8414,dict(refills)
    assert refills['low_cursor_wrap_cases']and refills['CHR_page_wrap_cases'],dict(refills)
    assert sum(n for(name,value),n in returns.items()if value==0)>0
    continuation=[]
    for oldpc,(name,index,newpc)in mapped.items():
        continuation.append(dict(name=name,index=index,old_caller=oldpc,new_caller=newpc,
            old_first_instruction=tables[0][oldpc+3][1],new_first_instruction=tables[1][newpc+3][1]))
    return dict(passed=True,cases=sum(counts.values()),entries=dict(counts),refills=dict(refills),minimum_SP=minimum,
        return_Y_histogram=[dict(name=name,Y=y,calls=n)for(name,y),n in sorted(returns.items())],
        actual_caller_continuations=continuation,actual_transaction=row,
        exact='Every14210 actual current-stream call: independent child from genuine parent caller frame. Full rawA/X/Y/P/SP at mapped return; outer live frame/nativeSMC/all8WRAM/metadata/ZP/PPU/read+write order exact. A==Y specialized entry proved at all3066 actual calls. Includes all8414bit-byte refills plus original CHR-wrap dummy reads, real cursor/CHR wraps and Y0/overflow returns. No synthetic compressed input or masks.',
        first_uses='Literal Post returns to JMPPutByte, whose LDXFE/LDA2007 defineX/A before source stores and DEY consumesY. GetElias returns to Copy LDA83/SBC80, consumingC0 and laterY length. Offset Post immediately BEQSuccess consumesZ then DEY/TYA consumesY. Specialized Loop returns to INY/BCCCopy, consumingY/C. Raw returns match, so these first uses match.')


def lifetime(raw,image,save):
    code,labels=C.program()[1];table=instructions(code);base=Batch.Prior.CPU;active=None;observed={};steps=Counter()
    class CPU(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            nonlocal active
            m=self.memory
            if getattr(m,'cf_probe',False)and m.rawtags[1]==2:
                domain=(m.ram[2][Stream.BANK-Stream.ORIGIN]+1,bool(m.ram[2][Stream.MODE-Stream.ORIGIN]&128))
                if self.pc==labels['Literal']and domain not in observed and active is None:
                    assert self.x==255;active=domain
                if active is not None:
                    assert domain==active and self.pc in table
                    if self.pc==labels['PutByte']:
                        assert m[self.pc]==0xa2 and m[self.pc+1]==254
                        observed[domain]=dict(instructions=steps[domain],first_write=self.pc,initial_X=255,defined_X=254);active=None
                    else:
                        assert 'X'not in table[self.pc][1],('X read/write before original PutByte definition',hex(self.pc),table[self.pc])
                        steps[domain]+=1
            return super().step()
    with patch.object(Batch.Prior,'CPU',CPU):_,_,row=Fixture.fixture()(image,labels)
    assert active is None and set(observed)=={(b,v)for b in(1,2,3)for v in(False,True)}
    return dict(passed=True,cases=[dict(bank=b,verify=v,**r)for(b,v),r in sorted(observed.items())],actual_transaction=row,
        exact='All six actual Run first-literal paths startXFF after CopyInit. No instruction reads/writesX through current entry/loop/refill/wrap states until original PutByte LDXFE definesX before STA/CMP($85,X). Entry RestoreZP independently defines final publicX; four-form full return checks retain it.',
        flags='Removed DEX changed XFF toXFE only: both values N1/Z0, all other flags unchanged. First Literal LDY1 then ASL82 establish typed prefix flags. No added scratch, stack or SMC.')


def forms(raw,image,save):
    check=Q.adapt(Q.Forms,Q.Forms.forms,[('==1046925','==26340')])
    with patch.object(Q.Forms.Base.Current,'CurrentAuditCPU',Q.timed_cpu(Q.Forms.Base.Current.CurrentAuditCPU)):
        return check(raw,image,lambda rows:save(dict(passed=False,rows=rows)))


def faults(raw,image,save):
    with patch.object(Q.Faults,'CPU',Q.timed_cpu(Q.Faults.CPU)):
        return Q.Faults.run(raw,image,save)


def interrupt(image,name):
    labels=C.program()[1][1];prior=Q.ISR.Prior
    probe=Q.adapt(prior,prior.probe,[
        ("elif variant=='AXC':c.a^=0x5a;c.x^=0x10;c.p^=1",
         "elif variant=='AXYC':c.a^=0x5a;c.x^=0x10;c.y^=0xa5;c.p^=1")])
    watch="""key=(bank,mode,self.pc,ret if wrap else self.sp,inline and lo in(0,255),wrap and hi&3==0)
                        if labels['GetElias']<=self.pc<labels['StreamWrap']:
                            bit=list.__getitem__(m,0x82)
                            yc=0 if self.y==0 else 1 if self.y==1 else 2 if self.y<128 else 3
                            ac=0 if self.a==0 else 1 if self.a==self.y else 2 if self.a<128 else 3
                            bc=0 if bit==0 else 1 if bit==128 else 2 if bit==1 else 3
                            key=(*key,yc,ac,bc,self.p&3)"""
    check=Q.adapt(Q.ISR,Q.ISR.one,[
        ("_,layouts=C.program();labels=layouts[1]['labels']","labels=trial_labels"),
        ("labels['VerifyFailure']+5","labels['VerifyFailure']+3"),
        ("labels['VerifyFailure']+4","labels['VerifyFailure']+2"),
        ("for i in range(5)","for i in range(3)"),
        ('if inline or wrap or failed:',"if inline or wrap or failed or labels['Literal']<=self.pc<0xa000+480:"),
        ('key=(bank,mode,self.pc,ret,lo in(0,255),hi&3==0)',watch),
        ("('actual','V','AXC')","('actual','V','AXYC')")])
    check.__globals__['trial_labels']=labels
    failure=name if name in('literal','history')else None
    with patch.object(prior,'CPU',Q.timed_cpu(prior.CPU)),patch.object(prior,'probe',probe):
        result=check(image,'BURNS'if failure else name,failure)
    result['scope']='Genuine current menu/Select/Start, all reached decoder heads/stack/bank/mode/wrap/failure contexts. Elias cuts additionally distinguish current Y zero/seed/grown/high, partialA zero/equalY/low/high, bitbuffer zero/sentinel/one/other and rawC/Z. Actual/V/AXYC variants preserve rawAXYP/SP/PC/liveSMC+stack, allZP/prefix/maps/PPU and independent APU state. No NMI reader of partialA/Y-derived workspace or bitbuffer; IRQ I1 masked.'
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',required=True);a=ap.parse_args();assert a.stage in REQUIRED
    normalized,installed=Pin.read();actual=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(actual)==installed and Pin.normalize(actual)==normalized
    raw=C.Frozen.Parent.compose(actual);image=C.compose(raw);start=time.monotonic();path=a.output/'receipt.json'
    canonical=C.Frozen.Parent.compose(normalized)
    bindings=dict(normalized_parent_SHA256=H(canonical),normalized_child_SHA256=H(C.compose(canonical)),
        composer_SHA256=H(Path(C.__file__).read_bytes()),qualifier_SHA256=H(Path(__file__).read_bytes()))
    def save(result):
        outer=json.loads(path.read_bytes());q=outer.get(KEY,{})
        if any(q.get(k)!=v for k,v in bindings.items()):q=dict(stages={})
        q.update(bindings,source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
        result=dict(result,parent_SHA256=H(raw),candidate_SHA256=H(image),installed_input_SHA256=installed)
        q['stages'][a.stage]=result;q['passed']=set(q['stages'])==REQUIRED and all(v['passed']for v in q['stages'].values())
        q['source_qualified']=q['passed'];outer[KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        (Pin.ROOT/'docs/qa/cf-elias-accumulator-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False))
    result=interrupt(image,a.stage[4:])if a.stage.startswith('isr-')else globals()[a.stage](raw,image,save)
    result['seconds']=round(time.monotonic()-start,3);save(result)
    print('CF_ELIAS_GATE',a.stage,result['passed'],result['seconds'],flush=True)


if __name__=='__main__':main()
