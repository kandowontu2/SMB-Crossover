"""Actual active GBPit music is invariant under each reached C-name loan cut."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,json
import component_bgm_pictures_1214 as UI
import qualify_bgm_real_play_1214 as Real
import qualify_lives_portrait_isr_1214 as Existing

T,N=UI.Names.Fixture.T,UI.Names.Fixture.N
DIRECT_INVOKE=N.invoke


def probe(c,kind,baseC,baseShadow,stores):
    if kind=='IRQ'and c.p&4:return dict(masked=True,minimum_SP=c.sp)
    effects=[];minimum=255
    for original in(False,True):
        m=Existing.clone(c.memory);m.active_copy_watch=False
        if original:m.raw_page(2,baseC);m[0x7da1]=baseShadow
        cpu=UI.Names.Fixture.CurrentAuditCPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
        regs=T.regs(cpu);live=bytes(m[0x101+cpu.sp:0x200]);smc=bytes(m[0x15a:0x17b]);fg=(bytes(m[3:11]),bytes(m[0x200:0x300]),bytes(m[0x4ae:0x503]))
        maps=tuple(m.rawtags);shadow=m[0x7da1];m.writes.clear();m.joint_io_writes.clear()
        cpu.nmi()if kind=='NMI'else cpu.irq()
        for steps in range(200000):
            if(cpu.pc,cpu.sp)==(regs[5],regs[4]):break
            minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Active copy ISR BRK',T.point(cpu));cpu.step()
        else:raise AssertionError(('Active copy ISR bound',T.point(cpu)))
        assert T.regs(cpu)==regs and bytes(m[0x101+cpu.sp:0x200])==live and bytes(m[0x15a:0x17b])==smc
        assert(bytes(m[3:11]),bytes(m[0x200:0x300]),bytes(m[0x4ae:0x503]))==fg
        expected=list(maps)
        if kind=='NMI'and c.pc in stores:expected[2]=shadow
        assert tuple(m.rawtags)==tuple(expected),(kind,'Active copy maps',T.point(c),maps,tuple(m.rawtags),shadow)
        apu=tuple((a,v)for a,v in m.writes if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015)
        effects.append((apu,bytes(m[0x6f3d:0x7307]),tuple(map(bytes,m.ram[1:8]))))
    assert effects[0]==effects[1],(kind,'Active APU and complete native/private music state equals original C context',T.point(c))
    return dict(masked=False,minimum_SP=minimum)


def active(m,built):
    assert N.get(m,'SoundTestPlaying')==1 and N.get(m,'SoundTestHero')==41 and m.rawtags[3]==0xee
    baseC,baseShadow=m.rawtags[2],m[0x7da1];stores={built['symbols'][x]for x in('RemoteDataMap','RemoteDataRestore')}
    reached=set();counts=Counter();minimum=255;start=built['symbols']['RemoteHeroLine'];end=built['symbols']['LocalHero']
    def watch(c):
        nonlocal minimum
        memory=c.memory
        if not getattr(memory,'active_copy_watch',False):return
        owned=memory.rawtags[1]==0xe3 and(start<=c.pc<end or 0xa444<=c.pc<0xa46f and memory[5]==16 and memory[6]==0x20 and memory[7]==0xc8)
        if not owned or c.pc in reached:return
        reached.add(c.pc)
        for kind in('IRQ','NMI'):
            result=probe(c,kind,baseC,baseShadow,stores);counts[kind+'_masked'if result['masked']else kind]+=1;minimum=min(minimum,result['minimum_SP'])
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):watch(self);return super().step()
    N.put(m,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0);m.active_copy_watch=True
    with patch.object(N,'NesMPU',CPU):DIRECT_INVOKE(m,'SoundTestQueue')
    m.active_copy_watch=False
    assert m.rawtags[3]==0xee and m.rawtags[2]==baseC and m[0x7da1]==baseShadow
    assert len(reached)>=40 and counts['NMI']>=40 and counts['IRQ']>=40,(reached,counts,'Actual active cut callbacks required')
    return dict(passed=True,reached_heads=len(reached),counts=dict(counts),minimum_SP=minimum,E_view=0xee,
        actual_APU_trace_native6F3D_7307_and_all7_private_banks_equal_to_original_C=True,
        exact_AXYP_stack_all33SMC_ZP_OAM_text_maps=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();raw=UI.Prior.ROM.read_bytes();built=UI.build(UI.Shared.compose(UI.Names.compose(raw)));image=built['image']
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());prior=outer.get('BGM_UI_active_copy_ISR_1214',{})
    pending=dict(passed=False,source_qualified=False,candidate_SHA256=UI.H(image),pending='Actual active-copy IRQ/NMI probes running; zero-head records are invalid.')
    if prior.get('active_probe',{}).get('reached_heads')==0:pending['discarded_fixture_result']='Earlier watch was bypassed by the extended cold invoker. Zero-head result is not evidence.'
    outer['BGM_UI_active_copy_ISR_1214']=pending;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    result=Real.run(raw,image,lambda m:active(m,built))
    q=dict(result,candidate_SHA256=UI.H(image),parent_SHA256=UI.H(raw),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    outer=json.loads(path.read_bytes());outer['BGM_UI_active_copy_ISR_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('BGM_ACTIVE_COPY_ISR '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
