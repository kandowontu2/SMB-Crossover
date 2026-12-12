"""Read-only WWF source/routing/variety audit; one small numeric receipt.

No composer, binary output, game asset extraction, source edit or emulator.
The proposed rotation is a recommendation, never applied to the host image.
"""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import wwf_roster_source_review_v1 as Source
import port_wwf_audio_source_bounded_v1 as Driver
import check_mario_native_music_1211 as Flat

ROOT,T,N=Source.R,Flat.T,Flat.N
H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/wrestler-music-audit-1212/receipt.json'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
ORDER=('TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT','HULK HOGAN')
THEMES=(6,7,4,2,5,1)
AREAS=('ground','water','underground','castle','sky')


def cfg(prg):
    bank=prg[65536:98304];word=lambda at:int.from_bytes(bank[at-0x8000:at-0x7ffe],'little')
    pending=[*Driver.ENTRIES,*[word(at)for at in range(0xe5e9,0xe609,2)]];heads={}
    sizes=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
    branches={'BCC','BCS','BEQ','BMI','BNE','BPL','BVC','BVS'}
    while pending:
        pc=pending.pop()
        if pc in heads:continue
        assert Driver.START<=pc<Driver.END
        op,mode=Source.MPU.disassemble[bank[pc-0x8000]];assert op not in('???','BRK')
        size=sizes[mode];v=bank[pc+1-0x8000]if size==2 else word(pc+1)if size==3 else None
        heads[pc]=(op,mode,v,size)
        if op in branches:pending += [pc+size,pc+2+(v if v<128 else v-256)]
        elif op=='JSR':pending += [pc+size,v]
        elif op=='JMP':
            if mode=='abs':pending.append(v)
            else:assert pc==0xe5e6 and v==7
        elif op not in('RTS','RTI'):pending.append(pc+size)
    stores={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
    writes=[];indexed=[]
    for pc,(op,mode,v,size)in heads.items():
        if op not in stores or mode=='acc':continue
        if mode in('zpx','zpy','inx','iny')or mode in('abx','aby')and v<256:indexed.append([pc,op,mode,v])
        if mode in('zpg','abs')and v==1:writes.append([pc,op,mode])
    assert not indexed and sorted(r[0]for r in writes)==[0xe267,0xe28c]
    return dict(passed=True,instruction_heads=len(heads),all7_entry_roots_and16_command_handlers=True,
        scratch01_writers=sorted(writes),low_indexed_or_indirect_writers=indexed,
        source01_after_init_formula='8*(request+1)',source01_stable_through_all_Play_and_SFX_CFG=True,
        safe_restart_request_formula='(WfAudioScratch[1]>>3)-1',
        caveat='Caller must handle cold scratch01=0 separately and preserve the actual paused/reacquire protocol. No new host patch is qualified.')


def track(prg,request):
    m=Source.Bus(prg[65536:98304]);Driver.invoke(m,0xe22e,original=True)
    m.m[1]=request;Driver.invoke(m,0xe249,original=True);encoded=m.m[1]
    assert encoded==8*(request+1)
    pitch=sha256();writes=0;tonal=0;ended=None
    for frame in range(2400):
        m.apu=[];Driver.invoke(m,0xe4de,original=True)
        assert m.m[1]==encoded
        for at,v in m.apu:
            writes+=1
            if at<0x400c and at&3 in(2,3):
                pitch.update(frame.to_bytes(2,'little')+bytes((at&255,v)));tonal+=1
        if ended is None and not any(m.m[0x500+i]for i in(0,4,8,12)):ended=frame+1
    return dict(request=request,frames=2400,ordered_pitch_SHA256=pitch.hexdigest(),
        APU_writes=writes,pitch_writes=tonal,first_all4_music_channels_done=ended,
        encoded01=encoded,source01_unchanged_all_ticks=True)


class CPU(Flat.CurrentCPU):
    enabled=False;symbols={};calls=Counter();requests=[]
    def step(self):
        if type(self).enabled:
            tag,pc=T.point(self)
            if tag==1:
                for name,at in type(self).symbols.items():
                    if pc==at:
                        type(self).calls[name]+=1
                        if name=='InitTrack':type(self).requests.append(list.__getitem__(self.memory,type(self).scratch+1))
        return super().step()


def current(raw,name,request):
    CPU.enabled=False;m=T.Q.P.start(raw,name)
    b=m.bundle;address=lambda k:T.W.address(b,k)
    CPU.symbols={k:address(v)for k,v in(('Native','WfAudioNativeEntry'),('InitTrack','WfAudio_E249'),('Play','WfAudio_E4DE'))}
    CPU.scratch=address('WfAudioScratch');state=address('WfState')
    # These private windows are restored to foreground maps after the NMI.
    # Inspect their backing stores instead of an unrelated current CPU view.
    identity=m.ram[2][(state&8191)+0x2b]
    assert identity==ORDER.index(name),(name,identity,ORDER.index(name))
    assert (m.ram[1][(CPU.scratch&8191)+1]>>3)-1==request
    seed=m;rows=[]
    for i,area in enumerate(AREAS):
        m=Flat.clone(seed,raw);T.N.put(m,AreaMusicQueue=1<<i,EventMusicQueue=0)
        CPU.calls=Counter();CPU.requests=[];CPU.enabled=True;pitch=sha256()
        for frame in range(12):
            T.clear(m);T.normal_nmi(m)
            for at,v in m.joint_io_writes:
                if at<0x400c and at>=0x4000 and at&3 in(2,3):pitch.update(bytes((frame,at&255,v)))
            assert(m.ram[1][(CPU.scratch&8191)+1]>>3)-1==request
        CPU.enabled=False
        assert CPU.calls['Native']==CPU.calls['Play']==12
        assert set(CPU.requests)<={request}
        rows.append(dict(area=area,pitch_SHA256=pitch.hexdigest(),calls=dict(CPU.calls),requests=list(CPU.requests)))
    assert len({r['pitch_SHA256']for r in rows})==1
    return dict(name=name,source_theme=request,source_actor_identity=identity,
        current_all5_areas_same_pitch=True,actual_cold_menu_Start=True,normal_NMI_calls=60,rows=rows,
        current_native_entry=CPU.symbols['Native'],source_init=CPU.symbols['InitTrack'],source_play=CPU.symbols['Play'],scratch=CPU.scratch)


def main():
    q=dict(passed=False,audit_only=True,implementation=False,source_only=True,Mesen=False,Git=False,ROM_files=0,Downloads_writes=0)
    try:
        raw=ROM.read_bytes();prg=Source.raw();q.update(input_SHA256=H(raw),original_ROM_SHA256=Source.SHA)
        records=Source.tables(prg);assert tuple(r['theme']for r in records)==THEMES
        q['source_CFG']=cfg(prg);q['named_original_tracks']=[track(prg,k)for k in THEMES]
        assert all(r['pitch_writes']>0 for r in q['named_original_tracks'])
        assert len({r['ordered_pitch_SHA256']for r in q['named_original_tracks']})==6
        q['current_routes']=[]
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            for name,request in zip(ORDER,THEMES):
                q['current_routes'].append(current(raw,name,request));print('WRESTLER_AUDIT_ROUTE',name,request,flush=True)
        q['recommended']=[dict(name=name,ground=THEMES[i],intro=THEMES[i],
            water=THEMES[(i+1)%6],underground=THEMES[(i+2)%6],castle=THEMES[(i+3)%6],sky=THEMES[(i+4)%6])
            for i,name in enumerate(ORDER)]
        q['feasibility']=dict(existing_shared_audio_contains_all6_themes=True,new_score_assets_or_banks=0,
            additional_mapping_table_bytes=24,additional_persistent_RAM_needed_for_track_choice=0,
            retain_live_WfState_2B_actor_identity=True,retain_original_themes_ground_and_intro=True,
            preserve_existing_star_event_pause_actor_SFX_route=True,
            needed_before_implementation=['Source-owned space for selector/helper in the existing private audio image and its authenticated package must be established.',
                'Use source01 encoded latch for song-end restarts; never mistake it for the raw request after InitTrack.',
                'Qualify immediate area changes, complete periods/restarts, pause, events, common/actor SFX, variant/reacquire and IRQ/live-stack/SMC ABI.'],
            evidence_limit='2400-tick original pitch prefixes distinguish all6 named themes, not full recurrence or phase-independent acoustic identity. Other unnamed source requests are not recommended.')
        paths=[Path(__file__),Path(Source.__file__),Path(Driver.__file__),Path(Flat.__file__),
            ROOT/'tools/reference/wwf_roster_native_support_v1.s',ROOT/'tools/reference/wwf_audio_virtual_read_v2.s']
        q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
        assert H(ROM.read_bytes())==q['input_SHA256'];q['passed']=True
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:
        CPU.enabled=False;OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('WRESTLER_AUDIT_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
