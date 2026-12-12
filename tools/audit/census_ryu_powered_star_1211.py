"""Actual native Star callback plus accepted-DW audio ancestry; no emulator."""
from collections import Counter
from pathlib import Path
import inspect
import json

import census_ryu_runtime_star_1211 as V1

T,ROOT,H=V1.T,V1.ROOT,V1.H
OUT=ROOT/'build/ryu-powered-star-1211/receipt.json'
PIN='f976802eed5d01c2859e83d82e0527e3118869866b4577ccf382e735bc34ced5'


class CPU(V1.CPU):
    recorder=None
    def step(self):
        m=self.memory
        if getattr(m,'ng_star_active',False):
            point=T.point(self)
            for name in('SoundEngine','MusicHandler'):
                if name in m.bundle['syms']and self.pc==T.W.address(m.bundle,name):
                    m.ng_star_counts[name+'@actualtag'+hex(point[0])]+=1
        return super().step()


def fields(m):
    result=V1.fields(m)
    for name in('Square2SoundQueue','GuestPowerupActive','ObjectOffset'):
        result[name]=T.N.get(m,name)
    result['Star_actor_flag_slot5']=T.N.get(m,'Enemy_Flag',5)
    return result


def main():
    assert H(Path(V1.__file__).read_bytes())==PIN
    body=inspect.getsource(V1.main)
    before='T.N.put(m,FmAlts=fm,AreaMusicQueue=64,EventMusicQueue=0,GamePauseStatus=0)'
    after='''T.N.put(m,FmAlts=fm,AreaMusicQueue=0,EventMusicQueue=0,GamePauseStatus=0,ObjectOffset=5)
                    for name,value in dict(Enemy_Flag=1,Enemy_ID=46,Enemy_State=128,PowerUpType=2,
                        Enemy_X_Position=T.N.get(m,'Player_X_Position'),Enemy_PageLoc=T.N.get(m,'Player_PageLoc'),
                        Enemy_Y_Position=T.N.get(m,'Player_Y_Position'),Enemy_Y_HighPos=1).items():
                        m[T.W.address(m.bundle,name)+5]=value
                    T.N.invoke(m,'NrPrepare',a=2,x=5,y=0,p=0x31)
                    T.N.invoke(m,'HandlePowerUpCollision',a=2,x=5,y=0,p=0x31)
                    collected=fields(m)
                    assert collected['StarInvincibleTimer']==35 and collected['AreaMusicQueue']==64
                    assert collected['Square2SoundQueue']==32 and collected['Star_actor_flag_slot5']==0
                    assert collected['GuestPowerupActive']==0'''
    assert body.count(before)==1;body=body.replace(before,after)
    before="names+=tuple(name for name in bundle['syms']if 'star' in name.lower()and'music'in name.lower())"
    after="names+=tuple(name for name in bundle['syms']if any(word in name.lower()for word in('sound','music','audio')))"
    assert body.count(before)==1;body=body.replace(before,after)
    before='result=dict(hero=hero,FmAlts=fm,snapshots=snapshots'
    after='result=dict(hero=hero,FmAlts=fm,collected=collected,snapshots=snapshots'
    assert body.count(before)==1;body=body.replace(before,after)
    context=dict(V1.__dict__);context.update(CPU=CPU,OUT=OUT,fields=fields)
    exec(compile(body,str(Path(__file__).resolve())+':powered_callback','exec'),context)
    context['main']()
    q=json.loads(OUT.read_bytes())
    q['bindings'][Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q['bindings'][Path(V1.__file__).relative_to(ROOT).as_posix()]=PIN
    q['actual_native_powerup_callback']='Declared mature nativeStar slot5, actualNrPrepare thenHandlePowerUpCollision, timer35/AreaQueue40/Square2itemSFX20/actorerasure/nofreeze before eight complete sourceNMIs.'
    q['natural_controller_pickup_claim']=False
    q['SoundEngine_MusicHandler_all_actual_tags_watched']=True
    q['conclusion']='Report exact powered runtime behavior from snapshots/APU/qualified entries; do not infer a musical fallback from the sharedrecord8 label or from AS_NSFnull.'
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('RYU_POWERED_STAR_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
