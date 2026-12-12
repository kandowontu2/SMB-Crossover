"""Conditional Ryu host lifetime/SFX review; one aggregate, no emulator."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_ryu_joint_host_1211 as C
import review_darkwing_joint_host_1211 as B
import census_ryu_powered_star_1211 as Star

T,CPU=B.T,B.CPU
ROOT=C.ROOT;OUT=ROOT/'build/ryu-host-lifetime-review-1211/receipt.json'
PIN='8266e495710c55dc5f9a699f6ca42fd87c48c5fa2a0d5ae960ef36f9d831f066'
SOURCE='b755dd4200ba1d0a57b637a7ee580dcd8e7eab5b54866d2e7a396a134458314a'
PATHS=(__file__,C.__file__,C.Ry.__file__,C.Ry.Base.__file__,C.Base.__file__,B.__file__,
    T.__file__,T.N.__file__,T.W.__file__,T.B.__file__,Star.__file__,Star.V1.__file__)
LOADED={Path(x).resolve().relative_to(ROOT).as_posix():C.H(Path(x).read_bytes())for x in PATHS}


def fields(m,names):return {name:T.N.get(m,name)for name in names}


def block(m,name,size):
    at=T.W.address(m.bundle,name);return T.peek(m,at,at+size)


def effect_state(m):
    result=fields(m,('AvAudioChar','AvAudioId','AvAudioRequest','AvAudioMask','AvAudioOldMask',
        'GuestNativeEnable','GuestCombinedEnable','GuestMixMask','GuestMixPreviousMask',
        'Square1SoundBuffer','Square2SoundBuffer','NoiseSoundBuffer'))
    for name,size in(('AvAudioPtr',2),('AvAudioSfx',16),('AvAudioMusic',16),('GuestNativeApu',16),
        ('GuestNativeDirty',16),('GuestFxApu',24),('GuestFxDirty',16),('GuestExpansionApu',8)):
        result[name]=block(m,name,size).hex()
    return result


def data_address(c,op,mode):
    if op in('JSR','JMP','STA','STX','STY')or mode in('imm','imp','acc','rel'):return None
    m=c.memory;v=m[c.pc+1]
    if mode in('abs','abx','aby'):
        v|=m[c.pc+2]<<8
        return(v+(c.x if mode=='abx'else c.y if mode=='aby'else 0))&65535
    if mode=='iny':return((m[v]|m[(v+1)&255]<<8)+c.y)&65535
    if mode=='inx':
        v=(v+c.x)&255;return m[v]|m[(v+1)&255]<<8
    return None


def menu(raw,image):
    p=C.program();calls=Counter();retired=[]
    placements={r['id']:r for r in C.authority()['packing']['placements']}
    for identity in C.RETIRED:retired.append(placements[identity]['new_span'])
    def watch(c):
        m=c.memory;tag,pc=T.point(c)
        if tag==0xb7 and pc in(p['ry']['APIs']['Init'],p['ry']['APIs']['Play']):calls[pc]+=1
        op,mode=c.disassemble[m[pc]];address=data_address(c,op,mode)
        if address is None or address<0x8000:return
        bank=m.rawtags[(address-0x8000)//8192]
        if not bank&128:return
        physical=C.off(bank&127,address)
        assert not any(lo<=physical<hi for lo,hi in retired),('Menu SFX read retired music',tag,pc,bank,address)
    CPU.watch=CPU.recorder=None;pair=[T.Q.P.start(code,'MARIO')for code in(raw,image)]
    for m in pair:T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=19,SoundTestKind=1,SoundTestPlaying=0,VRAM_Buffer1_Offset=0)
    rows=[]
    for index in range(15):
        for side,m in enumerate(pair):
            T.N.put(m,SoundTestIndex=index,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
            CPU.watch=watch if side else None;T.N.invoke(m,'SoundTestInput');CPU.watch=None
            assert T.N.get(m,'SoundTestReserved')==10
        digest=sha256();status_counts=[Counter(),Counter()];frames=0;released=False
        for tick in range(256):
            for side,m in enumerate(pair):
                T.clear(m);CPU.watch=watch if side else None;T.normal_nmi(m);CPU.watch=None
            a,b=pair;left,right=effect_state(a),effect_state(b)
            assert left==right,('Menu SFX state',index,tick,{key:(left[key],right[key])for key in left if left[key]!=right[key]})
            apu=lambda m:[(at,value)for at,value in m.joint_io_writes if (0x4000<=at<=0x4017 or 0x5010<=at<=0x5015)and at!=0x4015]
            assert apu(a)==apu(b),('Menu SFX pulse/noise stores',index,tick,apu(a),apu(b))
            for at,value in apu(b):digest.update(bytes((at&255,value)))
            for side,m in enumerate(pair):
                status=[value for at,value in m.joint_io_writes if at==0x4015];assert all(not value&16 for value in status)
                status_counts[side].update(status)
            frames+=1
            if tick>=1 and not any(T.N.get(b,name)for name in('AvAudioId','AvAudioOldMask','Square1SoundBuffer','Square2SoundBuffer','NoiseSoundBuffer')):
                released=True;break
        assert released,('Menu SFX release bound',index,effect_state(pair[1]))
        rows.append(dict(index=index,frames=frames,release_reached=True,all_AvFX_mixer_and_voice_shadow_exact=True,
            pulse_noise_SHA256=digest.hexdigest(),status_write_histograms=[dict(value)for value in status_counts]))
    assert not calls
    return dict(passed=True,actual_Menu_row19_all15_cues=rows,F6_Init_Play_calls=0,no_retired_score_data_reads=True,
        original_RemainingAudioTick_AvFX_and_mixer_exact=True,physical_voice_and_expansion_stores_exact=True,
        physical4015_bit4_never_started=True,scope='All15 real MenuSFX cues through release; redundant legacy music status-zero stores may be omitted by the SFX-only host.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('menu',),required=True);args=ap.parse_args()
    assert C.H(Path(C.__file__).read_bytes())==SOURCE;raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(source_only=True,Mesen=False,ROM_files=0,stages={})
    assert not q.get('candidate_SHA256')or q['candidate_SHA256']==PIN
    q.update(passed=False,writer_stopped=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN);q.pop('failure',None)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():q['bindings']=LOADED;OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['stages']['MenuSFX']=menu(raw,image)
        assert all(C.H((ROOT/name).read_bytes())==h for name,h in LOADED.items())
        q.update(passed=True,writer_stopped=True,bindings_unchanged_at_end=True,source_review_complete=False)
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('RYU_HOST_LIFETIME '+json.dumps(dict(stage=args.stage,passed=q['passed'],SHA256=C.H(OUT.read_bytes()),bindings=len(LOADED),writer_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
