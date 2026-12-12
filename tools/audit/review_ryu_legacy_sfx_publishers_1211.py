"""Actual raw10 world/Menu SFX port callers on accepted DW; no Ryu mount.

One aggregate and memory-only cohorts. This inventory is not a future F6
sample-lifetime qualification; that requires the concrete typed host.
"""
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_v3_1211 as C
import review_darkwing_joint_host_1211 as B

T,CPU=B.T,B.CPU
ROOT=C.ROOT;OUT=ROOT/'build/ryu-legacy-sfx-status-review-1211/receipt.json'
PIN='c3baa9a4dca418dd47deede61682484ad99a563925013885f3aa304f12fda260'
SOURCES=(__file__,C.__file__,B.__file__,ROOT/'src/guest_audio.s',ROOT/'src/remaining_audio.s',
    ROOT/'src/sound_test.s',ROOT/'src/sound_test_tables.inc',ROOT/'src/bass_audio.s',
    ROOT/'src/cv3_dmc_owner.inc',ROOT/'src/cv3_dmc_completion.inc',ROOT/'src/cv3_dmc_complete.s')
LOADED={Path(x).resolve().relative_to(ROOT).as_posix():C.H(Path(x).read_bytes())for x in SOURCES}


def entry_bank_matches(name,bank):
    bank&=127
    if name in('JUniversal','JStatus','JPoll'):return bank==102
    if name.startswith('RemainingAudio'):return bank==7
    if name in('GuestAudioBegin','GuestAudioFinish','Cv3DmcResetOwner'):return bank==29
    if name in('SoundTestInput','SoundTestReset'):return bank==99
    if name=='SoundTestAudioTick':return bank==5
    return bank in(43,109,110,119,120,125,127)


def main():
    raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    p=C.program();s=p['symbols'];bundle=T.W.Symbols.bundle()
    symbols=dict(s)
    wanted=('AudioUpdate','GuestAudioBegin','GuestAudioFinish','GuestNativeStatusSTA','GuestDmcStatus',
        'RemainingAudioBegin','RemainingAudioTick','RemainingAudioTick::RemainingAudioFrameReady',
        'SoundTestAudioTick','SoundTestInput','SoundTestReset','Cv3DmcOwnerWrite','Cv3DmcResetOwner')
    for name in wanted:
        try:symbols[name]=T.W.address(bundle,name)
        except (AssertionError,KeyError):pass
    active=None;port_rows=Counter();entry_rows=Counter();cohorts=[];typed_requests={}
    entry_names={value:name for name,value in symbols.items()if name in wanted or name in('JUniversal','JStatus','JPoll')}
    def watch(c):
        if active is None:return
        m=c.memory;tag,pc=T.point(c);op,mode=c.disassemble[m[pc]]
        ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
        if pc in entry_names and entry_bank_matches(entry_names[pc],tag):
            entry_rows[(active,tag,pc,entry_names[pc],ret,c.a,T.N.get(m,'SelectedCharacter'),T.N.get(m,'OperMode'),T.N.get(m,'SoundTestKind'))]+=1
        if mode not in('abs','abx','aby'):return
        target=m[pc+1]|m[pc+2]<<8
        if mode=='abx':target=(target+c.x)&65535
        elif mode=='aby':target=(target+c.y)&65535
        if target not in(0x4015,0x5117):return
        if op in('STA','STX','STY'):kind='write';value={'STA':c.a,'STX':c.x,'STY':c.y}[op]
        elif target==0x4015 and op in('LDA','LDX','LDY','BIT'):kind='read';value=None
        else:return
        port_rows[(active,kind,tag,pc,op,target,value,m.rawtags[3],ret,
            T.N.get(m,'SelectedCharacter'),T.N.get(m,'OperMode'),T.N.get(m,'CrossoverMenuState'),T.N.get(m,'SoundTestKind'))]+=1
    prior=json.loads(OUT.read_bytes())if OUT.exists()else{}
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,host_qualified=False,candidate_SHA256=PIN,
        bindings=LOADED,writer_stopped=False,fixture_versions=prior.get('fixture_versions',[]))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            CPU.recorder=CPU.watch=None;m=T.Q.P.start(image,'MARIO')
            T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=19,SoundTestKind=1,
                SoundTestPlaying=0,VRAM_Buffer1_Offset=0)
            CPU.watch=watch
            for index in range(15):
                active=f'MenuSFX_{index}'
                T.N.put(m,SoundTestIndex=index,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
                T.N.invoke(m,'SoundTestInput')
                assert T.N.get(m,'SoundTestReserved')==10
                kind,value=T.N.get(m,'SoundTestCueKind'),T.N.get(m,'SoundTestCueValue')
                if kind==4:typed_requests[value]=index
                for _ in range(2):T.normal_nmi(m)
                cohorts.append(dict(name=active,cue_kind=kind,cue_value=value,Reserved=10,NMIs=2))
            active=None;CPU.watch=None;m=T.Q.P.start(image,'RYU HAYABUSA');CPU.watch=watch
            for field in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
                for bit in range(8):
                    active=f'World_{field}_{bit}'
                    queues=dict(Square1SoundQueue=0,Square2SoundQueue=0,NoiseSoundQueue=0);queues[field]=1<<bit
                    T.N.put(m,**queues)
                    for _ in range(2):T.normal_nmi(m)
                    cohorts.append(dict(name=active,queue=field,value=1<<bit,NMIs=2))
            for request,index in sorted(typed_requests.items()):
                active=f'World_AvAudioRequest_{request}'
                T.N.put(m,AvAudioRequest=request)
                for _ in range(2):T.normal_nmi(m)
                cohorts.append(dict(name=active,AvAudioRequest=request,original_Menu_index=index,NMIs=2))
        q['symbols']={name:value for name,value in symbols.items()if name in wanted or name in('JUniversal','JStatus','JPoll','JStatusOld')}
        q['cohorts']=cohorts
        q['port_callers']=[dict(context=ctx,kind=kind,bank=tag&127 if tag>=0 else tag,PC=pc,op=op,port=port,value=value,
            E_before=e&127,stack_top_return=ret,Selected=selected,OperMode=mode,MenuState=menu,MenuKind=menukind,count=count)
            for(ctx,kind,tag,pc,op,port,value,e,ret,selected,mode,menu,menukind),count in sorted(port_rows.items())]
        q['entry_callers']=[dict(context=ctx,bank=tag&127 if tag>=0 else tag,PC=pc,name=name,stack_top_return=ret,A=a,
            Selected=selected,OperMode=mode,MenuKind=kind,count=count)
            for(ctx,tag,pc,name,ret,a,selected,mode,kind),count in sorted(entry_rows.items())]
        q['JPoll_actual_source']=[row for row in p['a']['instructions']if s['JPoll']<=row['pc']<s['JStatusOld']]
        q['Menu_SFX_Ryu_raw10_exception_observed']=all(row.get('Reserved',10)==10 for row in cohorts)
        q['scope']='Current accepted DW baseline raw10 legacy world/Menu SFX publisher/caller inventory. Ryu F6 not mounted; no no-retrigger/no-E-switch lifetime claim.'
        assert all(C.H((ROOT/name).read_bytes())==h for name,h in LOADED.items())
        q.update(passed=True,writer_stopped=True,bindings_unchanged_at_end=True)
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());q['writer_stopped']=True;save();raise
    finally:CPU.watch=CPU.recorder=None
    save();print('RYU_LEGACY_PUBLISHERS '+json.dumps(dict(passed=q['passed'],SHA256=C.H(OUT.read_bytes()),bindings=len(LOADED),cohorts=len(cohorts),writers_stopped=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
