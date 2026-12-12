"""Current private Rogue audio timing; one bounded aggregate, no ROM/emulator."""
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch
import compose_rogue_sky_music_1212 as Sky
import check_mario_native_music_1211 as F

ROOT,T,N,W,H=Sky.ROOT,F.T,F.N,F.W,Sky.H
OUT=ROOT/'build/rogue-fast-music-1212/receipt.json'
PRIVATE='78003167dd6b4d6aa5ab60dc10f465769dfd84a023f9c52b9633245ccf80ea3b'
SCENES={'ground':(1,1,0),'water':(0,2,0),'cave':(2,4,0),'castle':(3,8,0),'sky':(1,16,3)}


class Profile:
    def __init__(self):
        b=W.Symbols.bundle()
        self.entries={(0xbe,W.address(b,n)):n for n in
            ('RdaBorrow','RdaRelease','RdaReadFixedCommon','RdaReadE6Y','RdaReadECY','RdsAudioFrame')}
        self.entries[0xe1,W.address(b,'RdaReadRomValue')]='RdaReadRomValue'
        self.calls=Counter();self.costs=Counter();self.stack=[];self.banks=Counter()
    def before(self,c):
        for i in range(len(self.stack)-1,-1,-1):
            stop,start,name=self.stack[i]
            if(c.pc,c.sp)==stop:
                self.costs[name]+=c.processorCycles-start;del self.stack[i]
        here=T.point(c);name=self.entries.get(here)
        if name:
            self.calls[name]+=1;m=c.memory
            ret=m[0x100+((c.sp+1)&255)]|m[0x100+((c.sp+2)&255)]<<8
            self.stack.append((((ret+1)&65535,(c.sp+2)&255),c.processorCycles,name))
        return here


class CPU(F.CurrentCPU):
    profile=None
    def step(self):
        q=type(self).profile;here=q.before(self) if q else None
        before=self.processorCycles;out=super().step()
        if q:q.banks[here[0]]+=self.processorCycles-before
        return out


def run():
    raw=Sky.ROM.read_bytes();assert H(raw)==Sky.PARENT
    image=Sky.compose(raw);assert H(image)==PRIVATE
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,installed_SHA256=H(raw),
           private_SHA256=PRIVATE,scenes=[],bindings={str(Path(p).resolve()):H(Path(p).read_bytes())
               for p in (__file__,Sky.__file__,F.__file__,Sky.Old.SOURCE)})
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            seed=T.Q.P.start(image,'ROGUE DAWN')
            for world in range(3):
                for name,(area,queue,cloud) in SCENES.items():
                    m=N.fork(seed);N.put(m,WorldNumber=world,AreaType=area,CloudTypeOverride=cloud,
                                       AreaMusicQueue=queue,EventMusicQueue=0)
                    costs=[];p=Profile();CPU.profile=p
                    for _ in range(32):
                        T.clear(m);costs.append(T.normal_nmi(m))
                    CPU.profile=None
                    row=dict(world=world+1,name=name,theme=m[Sky.program()['constants']['RdsTheme']],
                        mean_NMI=sum(costs)/len(costs),peak_NMI=max(costs),ticks=len(costs),
                        calls=dict(p.calls),inclusive_mean={k:v/len(costs) for k,v in p.costs.items()},
                        bank_mean={str(k):v/len(costs) for k,v in p.banks.items()})
                    q['scenes'].append(row);save();print('ROGUE_FAST_PROFILE',json.dumps(row,separators=(',',':')),flush=True)
        assert Sky.ROM.read_bytes()==raw
        q.update(passed=True,scope='Instruction timing under initialized normal-NMI scene fixtures on exact private 78003167; no physical DMA/IRQ/native cadence or lag-reduction claim. Inclusive scopes overlap.')
    except BaseException as e:q['failure']=repr(e);raise
    finally:CPU.profile=None;save()


if __name__=='__main__':run()
