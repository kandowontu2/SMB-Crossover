"""Strict actual helper and NMI comparisons; one aggregate, no emulator/ROM."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
import compose_rogue_fast_music_1212 as C
import study_rogue_fast_music_1212 as P

T,N,W,F=C.T,C.T.N,C.W,P.F
OUT=P.OUT
CPU=F.CurrentCPU


def clone(seed,raw):return F.clone(seed,raw)


def compare(a,b,label):
    left,right=T.J.state(a),T.J.state(b)
    assert left==right,(label,'Complete state',[(i,x,y) for i,(x,y) in enumerate(zip(T.peek(a,0,0x8000),T.peek(b,0,0x8000)))
        if x!=y and not 0x17b<=i<0x200][:12])
    for name in ('joint_reads','joint_io_writes','joint_oam_dma','ram_writes','ppu_log'):
        assert getattr(a,name)==getattr(b,name),(label,name)
    assert not a.blocked and not b.blocked


def direct(m,entry,flags,index):
    m.raw_page(1,0xbe);m.raw_page(2,0xe1)
    N.put(m,CurrentBank=0xbe,CurrentBankC=0xe1)
    c=CPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=(index*17)&255,(index*31)&255,(index*73)&255,flags,224
    c.stPushWord(0x5aff);T.clear(m);T.execute(c,(0x5b00,224),bound=3000)
    return c


def primitives(seed,raw,image):
    p=C.program();counts=Counter();savings=Counter()
    for name in ('RdaBorrow','RdaRelease'):
        pair=[clone(seed,r) for r in (raw,image)]
        for flags in range(256):
            for i,m in enumerate(pair):
                for index,zp in enumerate(C.ZP):
                    list.__setitem__(m,zp,(flags*11+index*37)&255)
                    list.__setitem__(m,p['constants']['RdaZpState']+index,(flags*17+index*13)&255)
                    list.__setitem__(m,p['constants']['RgAudioCpuZp']+index,(flags*23+index*7)&255)
            cpus=[direct(m,p[k][name],flags,flags) for m,k in zip(pair,('old_symbols','symbols'))]
            assert T.regs(cpus[0])==T.regs(cpus[1]),(name,flags,T.regs(cpus[0]),T.regs(cpus[1]))
            compare(*pair,(name,flags));counts[name]+=1
            savings[cpus[0].processorCycles-cpus[1].processorCycles]+=1
    # Whole real reader APIs, including exact saved-P publication, X/Y and
    # software/hardware A/C maps. Source input pointers stay in the mapped ABI.
    for name in ('RdaRead8002Y','RdaRead8003Y','RdaRead801AY','RdaRead804CY','RdaReadE6Y','RdaReadECY'):
        pair=[clone(seed,r) for r in (raw,image)]
        for area in range(6):
            for flags in (0x20,0x21,0x24,0x65,0x71,0xe1):
                for index,y in enumerate((0,1,127,255)):
                    cpus=[]
                    for m,k in zip(pair,('old_symbols','symbols')):
                        list.__setitem__(m,0x23,area)
                        for pointer in (0xe6,0xec):
                            list.__setitem__(m,pointer,0x80);list.__setitem__(m,pointer+1,0x80)
                        m.raw_page(1,0xbe);m.raw_page(2,0xe1)
                        N.put(m,CurrentBank=0xbe,CurrentBankC=0xe1)
                        c=CPU(memory=m,pc=p[k][name]);c.a,c.x,c.y,c.p,c.sp=0xa7,19,y,flags,224
                        c.stPushWord(0x5aff);T.clear(m);T.execute(c,(0x5b00,224),bound=3000);cpus.append(c)
                    assert T.regs(cpus[0])==T.regs(cpus[1]),(name,area,flags,y)
                    compare(*pair,(name,area,flags,y));counts[name]+=1
                    savings[cpus[0].processorCycles-cpus[1].processorCycles]+=1
    return dict(passed=True,cases=dict(counts),cycle_saving_histogram=dict(sorted(savings.items())),
                exact_unmasked_AXYP_SP_savedP_and_private_state=True)


def scene_pairs(seed,raw,image):
    results=[]
    for world in range(3):
        for name,(area,queue,cloud) in P.SCENES.items():
            pair=[clone(seed,r) for r in (raw,image)]
            for m in pair:N.put(m,WorldNumber=world,AreaType=area,CloudTypeOverride=cloud,AreaMusicQueue=queue,EventMusicQueue=0)
            gains=[];old=[];new=[];pitch=sha256()
            for frame in range(96):
                costs=[]
                for m in pair:T.clear(m);costs.append(T.normal_nmi(m))
                compare(*pair,(world,name,frame))
                assert pair[0].empty_nmi['end']==pair[1].empty_nmi['end']
                assert T.peek(pair[0],0x1e1,0x200)==T.peek(pair[1],0x1e1,0x200)
                gains.append(costs[0]-costs[1]);old.append(costs[0]);new.append(costs[1])
                for at,value in pair[1].joint_io_writes:
                    if 0x4000<=at<0x400c and at&3>=2:pitch.update(bytes((frame,at&255,value)))
            assert min(gains)>=0,(name,world,min(gains))
            theme=pair[1][C.Sky.program()['constants']['RdsTheme']]
            row=dict(world=world+1,name=name,theme=theme,paired_ticks=96,mean_saved=sum(gains)/96,
                     min_saved=min(gains),max_saved=max(gains),old_peak=max(old),new_peak=max(new),pitch_SHA256=pitch.hexdigest())
            results.append(row);print('ROGUE_FAST_SCENE',json.dumps(row,separators=(',',':')),flush=True)
        assert len({r['theme'] for r in results[-5:]})==5
        assert len({r['pitch_SHA256'] for r in results[-5:]})==5
    return dict(passed=True,rows=results,complete_state_hardware_and_NMI_AXYP_exact=True,
                every_world_has_five_distinct_sky_preserving_themes=True)


def controls(seed,raw,image):
    pair=[clone(seed,r) for r in (raw,image)];count=0;gains=[]
    phases=[dict(GamePauseStatus=1),{},{},dict(GamePauseStatus=0),dict(AreaMusicQueue=16,CloudTypeOverride=3,WorldNumber=1)]
    phases += [dict(**{field:1<<bit}) for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue') for bit in range(8)]
    phases += [dict(EventMusicQueue=1<<bit) for bit in range(8)]
    for fields in phases:
        for m in pair:N.put(m,**fields)
        for _ in range(4):
            costs=[]
            for m in pair:T.clear(m);costs.append(T.normal_nmi(m))
            compare(*pair,('controls',fields,count));count+=1;gains.append(costs[0]-costs[1])
    # Source live cues have independent six-byte ingestion, including busy
    # NMI ownership. Use actual queue bytes and initialized scheduler state.
    for busy in (0,1):
        for bit in range(8):
            for m in pair:
                list.__setitem__(m,0x5fb6,busy)
                at=W.address(m.bundle,'RdSfx')+3;list.__setitem__(m,at,1<<bit)
            for _ in range(4):
                costs=[]
                for m in pair:T.clear(m);costs.append(T.normal_nmi(m))
                compare(*pair,('live',busy,bit,count));count+=1;gains.append(costs[0]-costs[1])
    return dict(passed=True,complete_pairs=count,SFX_bits=24,event_bits=8,pause_and_busy=True,
                minimum_saved=min(gains),maximum_saved=max(gains))


def main():
    installed=C.ROM.read_bytes();raw=C.Sky.compose(installed);assert C.H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    p=C.program();rows,callers=C.plan(raw)
    receipt=json.loads(OUT.read_bytes());assert receipt['passed'] and receipt['private_SHA256']==C.PARENT
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),source_only=True,
        Mesen=False,ROM_files=0,new_RAM=0,changed_bytes=sum(a!=b for a,b in zip(raw,image)),stages={},
        layout=dict(start=C.START,end=C.END,bytes=181,callers=callers,
            old_entries={n:p['old_symbols'][n] for n in C.NAMES},new_entries={n:p['symbols'][n] for n in C.NAMES},
            RdaReadRomValue_unchanged=True,source=p['source']),
        bindings={str(Path(f).resolve()):C.H(Path(f).read_bytes()) for f in
            (__file__,C.__file__,P.__file__,C.Sky.__file__,F.__file__,C.ROOT/'src/rogue_dawn_audio_reader_v6.s',
             C.ROOT/'src/rogue_dawn_audio_reader_native_v6.inc',C.Sky.Old.SOURCE)})
    receipt['fast_component']=q
    def save():OUT.write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    def stage(name,result):q['stages'][name]=result;save();print('ROGUE_FAST_CHECK',name,flush=True)
    try:
        assert len(image)==len(raw)
        protected=[(97,W.address(p['bundle'],'RdaReadRomValue'),W.address(p['bundle'],'RdaOriginalRng')),
                   (62,0xbfc4,0xc000)]
        for bank,start,end in protected:assert image[C.off(bank,start):C.off(bank,start)+end-start]==raw[C.off(bank,start):C.off(bank,start)+end-start]
        print('ROGUE_FAST_COMPOSE',q['candidate_SHA256'],q['changed_bytes'],callers,flush=True);save()
        with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            old=T.Q.P.start(raw,'ROGUE DAWN');new=T.Q.P.start(image,'ROGUE DAWN')
            assert T.J.state(old)==T.J.state(new),'Separate genuine cold full state'
            stage('primitives',primitives(old,raw,image))
            stage('scene_pairs',scene_pairs(old,raw,image))
            stage('controls',controls(old,raw,image))
        assert C.ROM.read_bytes()==installed
        assert all(C.H(Path(f).read_bytes())==h for f,h in q['bindings'].items())
        q.update(passed=True,scope='Strict current mapped source APIs and complete normal-NMI scenes/controls. Full private RAM and physical AXYP/SP match; P scratch is delayed inside a consumer-exclusive helper, never retired. No native cadence or lag recovery claim; root owns IRQ/native checks.')
    except BaseException as e:q['failure']=repr(e);raise
    finally:save()


if __name__=='__main__':main()
