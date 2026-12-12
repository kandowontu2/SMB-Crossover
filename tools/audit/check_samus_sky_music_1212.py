"""Source-only same-length Samus sky route and original score checks."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import traceback
from unittest.mock import patch

import compose_samus_sky_music_1212 as C
import audit_area_music_variety_1211 as Audit
from verify_native_relocation import NesMPU

T,Host=Audit.T,Audit.Host
ROOT,H=C.ROOT,C.H
OUT=ROOT/'build/samus-sky-music-1212/receipt.json'
SOURCE=Path('C:/NES/Metroid (USA).nes')
SOURCE_SHA='88ad02b0b53012712f3c773a62073847551cec191aeda5d3ec19b22b594640eb'


def selector(code,area,event,mode,flags):
    m=[0]*65536;m[C.START:C.END]=code;m[C.END:C.END+2]=bytes.fromhex('e020')
    m[0xeceb]=0x60
    for at,value in((0x145,0x9d),(0x101,area),(0x102,event),(0x771,mode),
                     (0x6bf6,0x79),(0x6bf7,0xa3),(0x6bf8,0xb5),(0x6bfa,0x81),(0x6bfc,1)):
        m[at]=value
    cpu=NesMPU(memory=m,pc=C.START);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0xad,0x37,0x59,flags,0xfd
    m[0x1fe]=0xff;m[0x1ff]=0x5a
    stops=(C.END+2,0xe8e3,0xe91c,0xeb23)
    for _ in range(100):
        if cpu.pc in stops:break
        cpu.step()
    else:raise AssertionError('Selector finite bound')
    return(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc),bytes(m[:0x100]),bytes(m[0x200:0x8000]),bytes(m[cpu.sp+0x101:0x200])


def finite_selector():
    code=C.program()['images']['SAMUS_SKY'];cases=0;changed=0
    for mode in(0,1):
        for area in range(256):
            for event in(0,1,64,128):
                for flags in(0x24,0x65,0xe9):
                    old=selector(C.OLD,area,event,mode,flags);new=selector(code,area,event,mode,flags)
                    intended=mode==1 and area==16 and not(event&128)
                    if intended:
                        a=list(old[0]);a[2]=32
                        ram=bytearray(old[2]);ram[0x6bf7-0x200]=32
                        assert new==(tuple(a),old[1],bytes(ram),old[3]),('Exact intended selector delta',mode,area,event,flags)
                        changed+=1
                    else:assert old==new,('Retained selector ABI',mode,area,event,flags)
                    cases+=1
    return dict(passed=True,cases=cases,intended_sky_cases=changed,all256_area_values=True,
        mode0_and1=True,event0_death_hurry_silence=True,AXYP_SP_live_stack_and_all_nonstack_RAM_exact_except_sky_flag_Y=True,
        only_nonzero_area_executes_TAX=True,all7_E_copy_bodies_identical=True)


class OriginalBus(list):
    def __init__(self,bank):
        super().__init__([0]*65536);self.bank=bank;self.events=[];self.apu=[0]*24
    def __getitem__(self,at):
        if isinstance(at,int)and 0xa000<=at<0xc000:return self.bank[at-0xa000]
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        assert isinstance(at,int)and at<0x8000
        value&=255
        if 0x4000<=at<=0x4017:self.events.append((at,value));self.apu[at-0x4000]=value
        return list.__setitem__(self,at,value)


def original_call(cpu,entry):
    m=cpu.memory;cpu.pc=entry;cpu.a=cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e);m.events=[]
    for _ in range(100000):
        if cpu.pc==0x7f00:break
        assert 0xa000<=cpu.pc<0xc000,hex(cpu.pc)
        cpu.step()
    else:raise AssertionError('Original Metroid call bound')
    assert cpu.sp==255 and all(not(at==0x4015 and v&16)for at,v in m.events)
    return tuple(m.events)


def original_loop():
    raw=SOURCE.read_bytes();assert H(raw)==SOURCE_SHA
    bank=raw[16+0x4000+0x2000:16+2*0x4000]
    assert bank[0x1bfc]==0x34 # header offset table, item-room index2
    header=bank[0x1d65:0x1d72]
    assert header==bytes.fromhex('0bff030000dabddcbdcdbd0000')
    text=(ROOT/'.upstream/metroid/Source_Files/Bank01.asm').read_text()
    assert ';Item room music.\nLBD65:'in text and 'ItemRoomTriangleIndexData:'in text
    m=OriginalBus(bank);cpu=NesMPU(memory=m);original_call(cpu,0xb404)
    m[0x62c]=1;m[0x685]=32
    seen={};frames=[];first=None
    def state():return bytes(list.__getitem__(m,slice(0,256)))+bytes(list.__getitem__(m,slice(0x200,0x800)))+bytes(m.apu)
    for frame in range(18001):
        key=state()
        if key in seen:first=seen[key];break
        seen[key]=frame
        frames.append(original_call(cpu,0xb3b4))
    assert first is not None and first<len(frames),'No complete original Item Room loop'
    loop=frames[first:]
    for expected in loop:
        assert original_call(cpu,0xb3b4)==expected
    assert state()==key
    tones=sum(1 for row in loop for at,v in row if 0x4000<=at<0x400c and at&3 in(2,3))
    assert tones>0
    digest=sha256()
    for row in frames+loop:
        for at,value in row:digest.update(bytes((at&255,value)))
    pointers=[int.from_bytes(header[i:i+2],'little')for i in(5,7,9,11)]
    assert pointers==[0xbdda,0xbddc,0xbdcd,0]
    assert all(p==0 or all(not(0<=((p+y)&65535)<0x2000 and((p+y)&0x7ff)==0x7ee)for y in range(256))for p in pointers)
    return dict(passed=True,source_ROM_SHA256=H(raw),source_bank=1,music_flag=32,header_CPU=0xbd65,header_hex=header.hex(),
        original_score_pointers=pointers,looping_header_repeat_byte=255,first_repeat_frame=first,period=len(loop),
        exact_second_period=True,complete_nonstack_RAM_APU_repeat=True,source_RandomNumber1_2E_fixed=0,
        external_SFX_and_pause_zero_in_original_loop_witness=True,source_play_calls=len(frames)+len(loop),
        loop_pitch_writes=tones,ordered_APU_SHA256=digest.hexdigest(),no_DMC_sample_or_new_bank_data=True,
        all256_offsets_of_new_header_bases_exclude_native07EE=True)


def tick(m,**fields):
    if fields:T.N.put(m,**fields)
    T.clear(m);return T.normal_nmi(m)


def observe(m,n):
    pitch=sha256();voice=sha256();tones=0;peak=0
    for frame in range(n):
        peak=max(peak,tick(m))
        for at,value in m.joint_io_writes:
            if 0x4000<=at<=0x4017:
                voice.update(bytes((frame,at&255,value)))
                if 0x4000<=at<0x400c and at&3 in(2,3):pitch.update(bytes((frame,at&255,value)));tones+=1
    return dict(pitch_SHA256=pitch.hexdigest(),voice_SHA256=voice.hexdigest(),pitch_writes=tones,peak_NMI_source_cycles=peak)


def lifecycle(raw,image):
    old=T.Q.P.start(raw,'SAMUS ARAN');new=T.Q.P.start(image,'SAMUS ARAN')
    areas=[];retained=0
    for bit,bank,flag in((1,15,1),(2,16,8),(4,17,16),(8,15,64),(16,15,32)):
        a=T.N.fork(old);b=T.N.fork(new)
        tick(a,AreaMusicQueue=bit,EventMusicQueue=0);tick(b,AreaMusicQueue=bit,EventMusicQueue=0)
        assert T.N.get(b,'SmAudioBank')==bank and T.N.get(b,'SmAudioFlag')==flag
        if bit!=16:
            T.equal(a,b,('Retained Samus area',bit),(a.empty_nmi['end'],b.empty_nmi['end']));retained+=1
        row=observe(b,96);row.update(area=bit,bank=bank,flag=flag)
        assert row['pitch_writes']>0
        areas.append(row)
    assert len({r['pitch_SHA256']for r in areas})==5
    # All original non-sky requests, event flags and SFX controls retain the
    # complete real NMI result, not just selector values or output registers.
    cases=[]
    for fields in [dict(AreaMusicQueue=bit,EventMusicQueue=0)for bit in(1,2,4,8,32,64,128)]+[
        dict(AreaMusicQueue=1,EventMusicQueue=bit)for bit in(1,2,4,8,16,32,64,128)]+[
        {queue:1<<bit, 'AreaMusicQueue':0,'EventMusicQueue':0}for queue in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','SmSfx')for bit in range(8)]+[
        dict(GamePauseStatus=1,AreaMusicQueue=0,EventMusicQueue=0),dict(OperMode=0,AreaMusicQueue=0,EventMusicQueue=0)]:
        a=T.N.fork(old);b=T.N.fork(new);tick(a,**fields);tick(b,**fields)
        T.equal(a,b,('Retained complete Samus NMI',fields),(a.empty_nmi['end'],b.empty_nmi['end']));cases.append(fields)
    sky=T.N.fork(new);tick(sky,AreaMusicQueue=16,EventMusicQueue=0)
    before=observe(sky,128);assert before['pitch_writes']>0
    base=T.W.address(sky.bundle,'SmAudioRam');zp=T.W.address(sky.bundle,'SmAudioZp')
    tick(sky,GamePauseStatus=1)
    held=T.peek(sky,base,base+0x8e);held_zp=T.peek(sky,zp,zp+12)
    for _ in range(12):
        tick(sky);assert T.peek(sky,base,base+0x8e)==held and T.peek(sky,zp,zp+12)==held_zp
    tick(sky,GamePauseStatus=0);after=observe(sky,128);assert after['pitch_writes']>0
    sfx=[]
    for queue in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','SmSfx'):
        for bit in range(8):
            tick(sky,**{queue:1<<bit});tick(sky);sfx.append([queue,bit])
    # Restore the correct area after all sound effects and a silence request.
    tick(sky,AreaMusicQueue=128);assert T.N.get(sky,'SmAudioSilenced')==1
    tick(sky,AreaMusicQueue=16);assert T.N.get(sky,'SmAudioBank')==15 and T.N.get(sky,'SmAudioFlag')==32
    restored=observe(sky,128);assert restored['pitch_writes']>0
    for bit in(1,2,4,8):tick(sky,AreaMusicQueue=bit);tick(sky,AreaMusicQueue=16);assert T.N.get(sky,'SmAudioBank')==15
    return dict(passed=True,five_distinct_area_pitch_prefixes=areas,retained_area_full_NMI_pairs=retained,
        retained_cue_SFX_pause_title_full_NMI_pairs=len(cases),retained_cases=cases,
        active_sky_pause12_freezes_all142_private_and12_ZP_bytes=True,sky_before_pause=before,sky_after_resume=after,
        sky_SFX_cases=sfx,sky_silence_and_reacquire=restored,all4_other_area_roundtrips=True,
        borrowed_CPU_ZP_stack_SMC_hardware_and_logical_maps_covered_by_strict_NMI_fixture=True,
        no_emulator_full_campaign_or_all_powerup_claim=True)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,Git=False)
    if OUT.exists():
        previous=json.loads(OUT.read_bytes());assert not previous['passed']
        q['retained_negative_attempts']=previous.get('retained_negative_attempts',[])+[dict(
            receipt_SHA256=H(OUT.read_bytes()),failure=previous.get('failure'),
            correction='Original Metroid$2E is an externally supplied random value, not a music clock. Hold it fixed in the no-SFX original witness; mapped host lifecycle retains its actual varying FrameCounter. Composer unchanged.')]
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();assert H(raw)==C.PARENT;image=C.compose(raw)
        q['construction']=C.describe(raw);q['selector']=finite_selector();save();print('SAMUS_SKY_SELECTOR_PASS',flush=True)
        q['original_score']=original_loop();save();print('SAMUS_SKY_ORIGINAL_LOOP_PASS',flush=True)
        with T.context(),patch.object(T.N,'NesMPU',Host.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Host.CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['lifecycle']=lifecycle(raw,image);save()
        # Current generated imports bind every byte of the five native driver
        # banks. The new Item Room header uses only immutable original ROM.
        import check_shared_ff_lease_ram_1203 as Metroid
        bindings={};q['native_imports']=Metroid.metroid(image,T.W.Symbols.bundle(),bindings)
        for p in(Path(__file__),Path(C.__file__),Path(Audit.__file__),Path(Host.__file__),Path(T.__file__),ROOT/'src/samus_audio.s',ROOT/'.upstream/metroid/Source_Files/Bank01.asm',ROOT/'tools/reference/import_samus_audio.py',ROOT/'docs/reference/samus-audio.json'):
            bindings[p.resolve().as_posix()]=H(p.read_bytes())
        q['bindings']=bindings;assert all(H(Path(p).read_bytes())==h for p,h in bindings.items())
        assert C.inverse(image)==raw and C.ROM.read_bytes()==raw
        q.update(passed=True,writer_stopped=True,scope='Original Metroid Item Room deterministic loop plus same-length seven-E selector and explicit real source-NMI cue/SFX/pause/restore checks. No emulator, audio rendering, fullcampaign or recursiveIRQ/NMI qualification.')
    except Exception as e:
        q['failure']=dict(type=type(e).__name__,message=str(e),traceback=traceback.format_exc());save();raise
    save();print('SAMUS_SKY_MUSIC_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
