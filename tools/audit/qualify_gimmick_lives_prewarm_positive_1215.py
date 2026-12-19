"""Private real-caller cache-only positive before compressed-space funding.

Install the exact prototype bytes in the decoded live arena only after its
authentic constructor. This tests the proposed leaf's semantics; it does not
qualify a cartridge producer, header migration, allocation or native cadence.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,inspect,json
import study_gimmick_entry_cache_1215 as Entry
import study_gimmick_lives_prewarm_1215 as Build

T,N,Profile=Entry.T,Entry.N,Entry.Profile
H=lambda b:sha256(b).hexdigest()


def observer():
    source=inspect.getsource(Entry.run)
    assert source.count('def run(output):')==1
    source=source.replace('def run(output):','def observe(raw):',1)
    source=source.replace('    raw=Binding.ROM.read_bytes();assert H(raw)==Binding.PIN\n','',1)
    source=source.split("    path=output/'receipt.json'",1)[0]+'    return m,q\n'
    scope=dict(vars(Entry));exec(compile(source,__file__+'::actual_entry','exec'),scope)
    return scope['observe'],H(source.encode())


def one(raw,candidate):
    target,info=Build.prototype(raw);BaseCPU=T.AuditCPU;BaseBus=Profile.Bus64
    before,after=bytes.fromhex(info['old_call']),bytes.fromhex(info['new_call'])
    hook=info['HOST_call_CPU']-0xc000
    helper=target[1][Build.START-0xc000:Build.START-0xc000+info['helper_bytes']]
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            self.prewarm_installed=False;self.prewarm_hw=[];self.prewarm_here=None;self.prewarm_minimum=255
            super().__init__(*a,**kw)
        def __setitem__(self,at,value):
            if isinstance(at,int)and 0x4000<=at<=0x5015 and at not in(0x4014,0x4016):
                self.prewarm_hw.append((at,value&255))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                here=T.point(self);m.prewarm_here=here;m.prewarm_minimum=min(m.prewarm_minimum,self.sp)
                if candidate and not m.prewarm_installed and here==(6,0xdf00)and Entry.phase(m)==(1,1,7):
                    assert bytes(m.ram[6][hook:hook+3])==before
                    assert bytes(m.ram[6][Build.START-0xc000:Build.END-0xc000])==bytes(Build.END-Build.START)
                    m.ram[6][hook:hook+3]=after
                    m.ram[6][Build.START-0xc000:Build.START-0xc000+len(helper)]=helper
                    m.prewarm_installed=True
            return super().step()
    observe,derived=observer()
    with patch.object(T,'AuditCPU',CPU),patch.object(Profile,'Bus64',Bus):m,q=observe(raw)
    assert m.prewarm_installed==candidate
    return m,q,info,derived


def run(output):
    raw=Build.Binding.ROM.read_bytes();reference=raw
    if H(reference)!=Build.Binding.PIN:
        import compose_jay_output_tail_1215 as JayTail
        reference=JayTail.inverse(reference)
    assert H(reference)==Build.Binding.PIN,'Exact9e7 or its source-backed disjoint Jay output-tail descendant'
    with patch.object(Build.Binding,'PIN',H(raw)):
        a,old,info,derived=one(raw,False);b,new,again,derived2=one(raw,True)
    assert info==again and derived==derived2
    assert a.prewarm_hw==b.prewarm_hw,'All ordered APU/MMC5 requests must remain literal'
    assert len(old['decode_calls'])==len(new['decode_calls'])==6
    assert [r['page']for r in old['decode_calls']]==[r['page']for r in new['decode_calls']]==list(Build.PAGES)
    assert all(r['phase']==[1,3,12]for r in old['decode_calls'])
    assert all(r['phase']==[1,1,7]for r in new['decode_calls'])
    assert all(x['output_SHA256']==y['output_SHA256']for x,y in zip(old['decode_calls'],new['decode_calls']))
    # Remove only the two exact new code regions, leaving every cache, NSF,
    # callback field, score byte and native/other-WRAM value under comparison.
    assert bytes(b.ram[6][0x1f3c:0x1f3f])==bytes.fromhex(info['old_call'])
    b.ram[6][Build.START-0xc000:Build.START-0xc000+info['helper_bytes']]=bytes(info['helper_bytes'])
    differences=[(bank,i,x,y)for bank in range(1,8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    assert not differences,('All7 physical private WRAM banks',differences[:40])
    native=[(i,list.__getitem__(a,i),list.__getitem__(b,i))for lo,hi in((0,0x100),(0x200,0x800),(0x5c00,0x8000))
        for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,('All retained native RAM including preferences and WRAM0',native[:40])
    assert(a.rawtags,a.chr_latches,a.vram,a.ppuctrl)==(b.rawtags,b.chr_latches,b.vram,b.ppuctrl)
    assert old['extra_idle_Main_NMI_cycles']==new['extra_idle_Main_NMI_cycles']
    q=dict(passed=True,source_only=True,production_qualified=False,Mesen=False,ROM_files=0,current_SHA256=H(raw),
        source_reference_9e7_SHA256=H(reference),source_SHA256=H(Path(__file__).read_bytes()),prototype_source_SHA256=H(Path(Build.__file__).read_bytes()),
        original_observer_source_SHA256=H(Path(Entry.__file__).read_bytes()),derived_observer_SHA256=derived,
        fixture='Exact new machine bytes injected into genuine freshly constructed decoded Gimmick arena at first actual livesHOST. No cartridge/cold-producer substitution is claimed.',
        prototype=info,parent=old,candidate=new,
        literal_ordered_APU_MMC5_requests=len(a.prewarm_hw),all_source_state_score_cache_and_other_8WRAM_native_PPU_maps_exact=True,
        min_SP=[a.prewarm_minimum,b.prewarm_minimum],
        stage_decode_cycles_removed=sum(r['cycles']for r in old['decode_calls']),
        maximum_separate_lives_page_decode=max(r['cycles']for r in new['decode_calls']),
        pending=['Fit compressed source into existing capacity','Actual cartridge mount/producer/read closure, all caller/AXYP and interrupt contracts','Root native input cadence/visible rendering/APU validation'])
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Gimmick_lives_prewarm_positive_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('GIMMICK_LIVES_PREWARM_POSITIVE',q['current_SHA256'],q['stage_decode_cycles_removed'],q['maximum_separate_lives_page_decode'],q['min_SP'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();run(a.output)
