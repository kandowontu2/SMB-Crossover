"""Real IRQ/busy-NMI vectors at reached browser publication instructions.

All fixtures are initialized by current menu producers. They use the actual
foreground registers, maps, live stack and context loans at each sampled head.
The stopped-browser audio branch is in scope; no imported-playing theorem.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json
import component_bgm_pictures_1214 as UI
import qualify_lives_portrait_isr_1214 as Existing
import audit_bgm_menu_preview_1214 as Audit

T,N=UI.Names.Fixture.T,UI.Names.Fixture.N


def loan(m,addresses):
    return(bytes(m[3:11]),bytes(m[0x146:0x153]),bytes(m[0x200:0x300]),bytes(m[0x4ae:0x503]),
        bytes(m[0x73e0:0x73ef]),tuple(m[x]for x in addresses),bytes(m[0x73c5:0x73d1]),tuple(map(bytes,m.ram[1:8])))


def probe(c,kind,addresses,c_stores):
    assert N.get(c.memory,'NmiDisable')==255 and N.get(c.memory,'CrossoverMenuState')==8
    m=Existing.clone(c.memory);m.bgm_ISR_arena=True;m.bgm_watch=False
    cpu=UI.Names.Fixture.CurrentAuditCPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    before=T.regs(cpu);frame=bytes(m[0x101+cpu.sp:0x200]);smc=bytes(m[0x15a:0x17b]);storage=loan(m,addresses)
    maps=tuple(m.rawtags),m.upper,tuple(m.chr_latches)
    if kind=='IRQ'and cpu.p&4:return dict(masked=True,minimum_SP=cpu.sp)
    cpu.nmi()if kind=='NMI'else cpu.irq();minimum=cpu.sp
    for steps in range(200000):
        if(cpu.pc,cpu.sp)==(before[5],before[4]):break
        minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Actual browser ISR BRK',kind,T.point(cpu));cpu.step()
    else:raise AssertionError(('Actual browser ISR bound',kind,T.point(cpu)))
    assert T.regs(cpu)==before,(kind,'RawAXYP/SP/PC',T.point(c),before,T.regs(cpu))
    assert bytes(m[0x101+cpu.sp:0x200])==frame and bytes(m[0x15a:0x17b])==smc,(kind,'Live frame/all33SMC',T.point(c),minimum)
    assert loan(m,addresses)==storage,(kind,'Loan/flags/OAM/text/preferences/audio-private banks',T.point(c))
    expected_maps=list(maps[0])
    if kind=='NMI'and c.pc in(0x166,0x175):
        # Exact source SFC publication cut: CurrentBank is already the new
        # value and its immediately following STA5115 has not executed.
        # NMI restoring that source shadow publishes the same bank early;
        # the resumed original STA5115 repeats it before any A-window use.
        assert bytes(c.memory[0x15a:0x16b])==bytes.fromhex('8d6201ad450148a9')+bytes((c.memory[0x162],))+bytes.fromhex('8d45018d1551a9')+bytes((c.memory[0x16a],))
        expected_maps[1]=c.memory[0x145]
    if kind=='NMI'and c.memory.rawtags[1]==0xe3 and c.pc in c_stores:
        assert bytes(c.memory[c.pc:c.pc+3])==bytes.fromhex('8d1651')and c.a==c.memory[0x7da1]
        expected_maps[2]=c.memory[0x7da1]
    assert(tuple(m.rawtags),m.upper)==(tuple(expected_maps),maps[1]),(kind,'Actual PRG/map restore',T.point(c),maps,tuple(m.rawtags))
    if kind=='NMI':
        assert tuple(m.chr_latches)==maps[2],('BusyNMI retains old hardwareCHR',T.point(c))
        assert not any(a in(0x2006,0x2007,0x4014)for a,v in m.joint_io_writes),('BusyNMI consumes no partial queue/OAM',T.point(c),m.joint_io_writes)
    assert not m.blocked
    return dict(masked=False,minimum_SP=minimum,steps=steps)


def one(raw,image,built,index):
    models=UI.Huff.Five.semantic(raw)[0];name=Audit.ALIAS.get(Audit.text(models[index]['name']),Audit.text(models[index]['name']))
    identity=Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    reached=set();counts=Counter();minimum=255;deep=None;seen_data=set();addresses=built['metadata']['picture_context_addresses']
    start=built['symbols']['PictureQueue'];end=built['symbols']['PackedProfile']+18
    remote=built['symbols']['RemoteHeroLine'];c_stores={built['symbols'][x]for x in('RemoteDataMap','RemoteDataRestore')}
    def watch(c):
        nonlocal minimum,deep
        m=c.memory
        if not getattr(m,'bgm_watch',False)or getattr(m,'bgm_ISR_arena',False):return
        if deep is None or c.sp<deep[0]:
            deep=(c.sp,Existing.clone(m),T.regs(c))
        tag,pc=T.point(c)
        if pc==0xa444 and tag==0xe3 and m[5]==16 and m[6]==0x20 and m[7]==0xc8:seen_data.add(m.rawtags[2]&127)
        owned=(tag==0xe3 and(remote<=pc<end or 0xa1f2<=pc<0xa21e or 0xa444<=pc<0xa46f and m[5]==16 and m[6]==0x20 and m[7]==0xc8))or(tag==-1 and 0x15a<=pc<0x17b)
        key=tag,pc
        if not owned or key in reached:return
        reached.add(key)
        for kind in('IRQ','NMI'):
            r=probe(c,kind,addresses,c_stores);counts[kind+'_masked'if r['masked']else kind]+=1;minimum=min(minimum,r['minimum_SP'])
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):watch(self);return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        UI.Names.Fixture.P.normal_nmi(m)
        N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
        m[0x2ff]=255;m.bgm_watch=True;N.invoke(m,'SoundTestQueue');m.bgm_watch=False
        # Also cover the real deepest nested callback cursor, outside the
        # changed-code envelopes; its exact initialized frame is retained.
        sp,arena,regs=deep;arena.bgm_watch=False;c=UI.Names.Fixture.CurrentAuditCPU(memory=arena,pc=regs[5]);c.a,c.x,c.y,c.p,c.sp=regs[:5]
        for kind in('IRQ','NMI'):
            r=probe(c,kind,addresses,c_stores);counts['deep_'+kind+'_masked'if r['masked']else'deep_'+kind]+=1;minimum=min(minimum,r['minimum_SP'])
    return dict(passed=True,name=name,row=index,reached_heads=len(reached),ISR_counts=dict(counts),minimum_SP=minimum,
        deepest_foreground_SP=sp,data_window_banks=sorted(seen_data),
        scope='First reached head in each changed/public transport instruction plus actualdeepestnestedcallback, initialized stoppedMode8. Rawregs/liveframe/all33SMC/ZP03..0A/43OAMloans/preferences/text/8WRAMmaps retained; busyNMI publishes no partialOAM/CHR/text. No fullplaying-driver or nativephysicaltiming claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('rows',nargs='*',type=int);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();built=UI.build(UI.Shared.compose(UI.Names.compose(raw)));image=built['image'];path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='BGM_UI_actual_ISR_1214';q=outer.get(key,{})
    if q.get('candidate_SHA256')!=UI.H(image):q=dict(rows={})
    q.update(candidate_SHA256=UI.H(image),parent_SHA256=UI.H(raw),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),source_qualified=False);outer[key]=q
    for i in a.rows or(1,10,41,44,45,51,56,61,65,68,70,72):
        if str(i)in q['rows']:continue
        row=one(raw,image,built,i);q['rows'][str(i)]=row;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('BGM_ACTUAL_ISR '+json.dumps(row,separators=(',',':')),flush=True)


if __name__=='__main__':main()
