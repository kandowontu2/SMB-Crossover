"""Isolated ordered-music adapter fixture and current4163 storage plan.

No route, bank lease, RAM allocation, ROM producer or emulator entry exists.
The mixer seam is a proposal: run after fresh shared-SFX ownership is known,
before ordinary commit, then retain release-channel replay.  ABI fixtures here
do not qualify that seam, acquisition/release, frame cadence or hardware audio.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import check_shared_callback_joint_1130 as Strict
import compose_shared_ff_frame_cache_1203 as Current
import port_parodius_ordered_music_1203 as P
from check_shared_ff_lease_ram_1203 import Readers

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
H=lambda data:sha256(data).hexdigest()
PARENT=Current.CANDIDATE
AUDIT=ROOT/'docs/qa/character-music-audit-components-1203.json'
AUDIT_SHA='d730f44f0ff67a543cd5afbe886f2d27d4f4f7695b41b8102724e81cd15e4866'
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'
FIELDS=('GuestNativeApu','GuestNativeDirty','GuestApuLast','GuestMixMask',
        'GuestNativeEnable','GuestCombinedEnable','XgAudioSelection','XgAudioBank',
        'XgAudioPtr','XgAudioDelay','XgLzSavedX','XgLzSavedY','XgLzValue',
        'XgLzBits','XgLzRemaining','XgLzPosition','XgLzFlags','XgLzDistance','XgLzCopy','XgLzHistory')

WRITER='''
.segment "OM23_WRITER"
OM23WriteApu:
php
pha
txa
pha
tya
pha
tsx
lda $0103,x
ldy $0102,x
cpy #$18
bcs OM23WriteDone
cpy #$10
bcs OM23Special
sta GuestNativeApu,y
cpy #$0c
bcc OM23EmitVoice
lda GuestMixMask
and #8
bne OM23MaskedNoise
lda $0103,x
OM23EmitVoice:
sta $4000,y
sta GuestApuLast,y
lda #0
sta GuestNativeDirty,y
jmp OM23WriteDone
OM23MaskedNoise:
lda #1
sta GuestNativeDirty,y
jmp OM23WriteDone
OM23Special:
cpy #$15
beq OM23Status
cpy #$14
beq OM23WriteDone
cpy #$16
beq OM23WriteDone
cpy #$12
bne OM23EmitSpecial
clc
adc #OM23DmcAddressDelta
OM23EmitSpecial:
sta $4000,y
jmp OM23WriteDone
OM23Status:
sta GuestNativeEnable
lda GuestMixMask
and #8
ora $0103,x
sta GuestCombinedEnable
sta $4015
OM23WriteDone:
pla
tay
pla
tax
pla
plp
rts
'''

BACKEND='''
.segment "OM23_BACKEND"
OM23ResetDecoder:
lda XgAudioBank
ora #$80
sta CurrentBank
sta $5115
lda #0
sta XgLzBits
sta XgLzRemaining
sta XgLzPosition
lda #>XgLzHistory
sta XgLzPosition+1
lda #0
rts
OM23SourceByte:
stx XgLzSavedX
sty XgLzSavedY
jsr OM23LzByte
sta XgLzValue
ldx XgLzSavedX
ldy XgLzSavedY
lda XgLzValue
rts
OM23LzByte:
lda XgLzRemaining
bne OM23CopyLz
lda XgLzBits
bne OM23LzToken
jsr OM23RawByte
sta XgLzFlags
lda #8
sta XgLzBits
OM23LzToken:
dec XgLzBits
lsr XgLzFlags
bcs OM23LzMatch
jsr OM23RawByte
jmp OM23WriteHistory
OM23LzMatch:
jsr OM23RawByte
sta XgLzDistance
jsr OM23RawByte
pha
and #7
sta XgLzDistance+1
pla
lsr
lsr
lsr
clc
adc #3
sta XgLzRemaining
clc
lda XgLzPosition
sbc XgLzDistance
sta XgLzCopy
lda XgLzPosition+1
sbc XgLzDistance+1
cmp #>XgLzHistory
bcs OM23CopyInRange
clc
adc #8
OM23CopyInRange:
sta XgLzCopy+1
OM23CopyLz:
ldy #0
lda (XgLzCopy),y
tax
inc XgLzCopy
bne OM23CopyNoPage
inc XgLzCopy+1
lda XgLzCopy+1
cmp #>XgLzHistory+8
bne OM23CopyNoPage
lda #>XgLzHistory
sta XgLzCopy+1
OM23CopyNoPage:
dec XgLzRemaining
txa
OM23WriteHistory:
ldy #0
sta (XgLzPosition),y
tax
inc XgLzPosition
bne OM23HistoryNoPage
inc XgLzPosition+1
lda XgLzPosition+1
cmp #>XgLzHistory+8
bne OM23HistoryNoPage
lda #>XgLzHistory
sta XgLzPosition+1
OM23HistoryNoPage:
txa
rts
OM23RawByte:
ldy #0
lda (XgAudioPtr),y
pha
inc XgAudioPtr
bne OM23RawDone
inc XgAudioPtr+1
lda XgAudioPtr+1
cmp #$c0
bne OM23RawDone
lda #$a0
sta XgAudioPtr+1
inc XgAudioBank
lda XgAudioBank
ora #$80
sta CurrentBank
sta $5115
OM23RawDone:
pla
rts
'''


def player_source():
    """Mechanically flatten the sealed ca65 scopes; no command change."""
    text=(ROOT/'src/parodius_music_ordered_1203.s').read_text()
    blocks=[]
    for name,body in re.findall(r'\.proc (\w+)\n(.*?)\.endproc',text,re.S):
        local=set(re.findall(r'(?m)^\s*(\w+):',body))
        for label in local:
            body=re.sub(r'\b'+label+r'\b',name+'_'+label,body)
        blocks.append(name+':\n'+body)
    assert len(blocks)==4
    return '.segment "OM23_PLAYER"\n'+('\n'.join(blocks)).replace('Pa23','OM23')+'\n'


def program(bundle):
    symbols={name:int(bundle['syms'][name]['val'],0)for name in FIELDS}
    symbols['CurrentBank']=0x145
    symbols['OM23DmcAddressDelta']=0xc4  # C040 -> F140 fixture, not a bank grant.
    for i,name in enumerate(('OM23IntroBanks','OM23IntroLo','OM23IntroHi',
                             'OM23LoopBanks','OM23LoopLo','OM23LoopHi')):
        symbols[name]=0xdf00+3*i
    prefix='\n'.join(f'{name}=${value:04x}'for name,value in symbols.items())+'\n'
    layout={'OM23_PLAYER':(0xc600,256),'OM23_BACKEND':(0xc800,384),'OM23_WRITER':(0xca00,256)}
    p=assemble(prefix+player_source()+BACKEND+WRITER,layout)
    return dict(p,fixture_layout=layout,external_symbols=symbols)


class Bus(list):
    def __init__(self):
        super().__init__([0]*65536);self.events=[]
    def __setitem__(self,key,value):
        if isinstance(key,int)and 0x4000<=key<=0x4017:self.events.append((key,value&255))
        return list.__setitem__(self,key,value)


class StreamBus(Bus):
    def __init__(self,banks):
        super().__init__();self.banks=banks;self.current_bank=None;self.mapping=[]
    def __getitem__(self,key):
        if isinstance(key,int)and 0xa000<=key<0xc000:
            assert self.current_bank in self.banks,('Initial decoder mapping missing',self.current_bank)
            return self.banks[self.current_bank][key-0xa000]
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        if key==0x5115:
            self.current_bank=value&127;self.mapping.append(value)
        return super().__setitem__(key,value)


def pentarou_player_fixture(p,pent):
    """Actual assembled LZ/player/writer, entire intro and two complete loops.

    The fixture maps two symbolic A banks and keeps code in C.  This is not a
    chosen current bank, E mirror, real DMC fetch, source cadence or mixer run.
    """
    frames=[];banks={};parts={}
    for bank,stream in enumerate(pent['compiled_streams']):
        data=bytes.fromhex(stream['data']);assert len(data)<=8192
        banks[bank]=data+b'\xff'*(8192-len(data))
        parts[stream['kind']]=P.decode(P.unlz(data,stream['raw_bytes']))[0]
    expected=parts['intro']+parts['loop']*2
    m=StreamBus(banks);f=p['external_symbols']
    for name,code in p['images'].items():
        at=p['fixture_layout'][name][0];list.__setitem__(m,slice(at,at+len(code)),code)
    for name,value in (('OM23IntroBanks',0),('OM23IntroLo',0),('OM23IntroHi',0xa0),
                       ('OM23LoopBanks',1),('OM23LoopLo',0),('OM23LoopHi',0xa0)):
        at=f[name]
        for i in range(3):list.__setitem__(m,at+i,value)
    cpu=NesMPU(memory=m);minimum=255;costs=[];stores=0;trace=sha256()
    def run(pc,a,x,y,status):
        nonlocal minimum
        cpu.pc=pc;cpu.a=a;cpu.x=x;cpu.y=y;cpu.p=status;cpu.sp=0xfd
        list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e)
        m.events=[];before=cpu.processorCycles
        for _ in range(40000):
            if cpu.pc==0x7f00:break
            assert MPU.disassemble[m[cpu.pc]][0]not in('???','BRK'),hex(cpu.pc)
            cpu.step();minimum=min(minimum,cpu.sp)
        else:raise AssertionError('Player frame bound')
        return cpu.processorCycles-before
    run(p['symbols']['OM23HeroStart'],3,0,0,0x24)
    assert cpu.p&1 and m.current_bank==0 and m[f['XgAudioSelection']]==2
    for tick,row in enumerate(expected):
        cost=run(p['symbols']['OM23Tick'],0xa5,6,0x87,0x65)
        assert(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp)==(0xa5,6,0x87,0x75,0xff)
        oracle=[(a,(v+0xc4)&255 if a==0x4012 else v)for a,v in row]
        assert m.events==oracle,('Ordered full player frame',tick,m.events,oracle)
        costs.append(cost);stores+=len(m.events)
        for a,v in m.events:trace.update(bytes((a&255,a>>8,v)))
    assert m.mapping==[0x80,0x81,0x81],m.mapping
    return dict(passed=True,frames=len(expected),intro_frames=len(parts['intro']),
        complete_loop_iterations=2,ordered_APU_stores=stores,trace_SHA256=trace.hexdigest(),
        actual_assembled_decoder_player_and_writer=True,
        no_source_event_coalescing=True,source4012_translation_delta=0xc4,
        fixture_mapper_sequence=m.mapping,minimum_fixture_SP=minimum,
        mean_fixture_cycles=sum(costs)/len(costs),peak_fixture_cycles=max(costs),
        hardware_DMC_sample_fetches_and_mixer_effects_not_modeled=True)


def writer_fixtures(p):
    """Compact typed-writer ABI fixtures; no mixer seam/native claim."""
    f=p['external_symbols'];rows=0;minimum=255;maxcost=0
    for mask in(0,8):
        for register in range(24):
            for value in(0,127,255):
                for flags in(0x20,0x65,0xe9):
                    m=Bus()
                    for name,code in p['images'].items():
                        at=p['fixture_layout'][name][0];list.__setitem__(m,slice(at,at+len(code)),code)
                    for i in range(16):
                        list.__setitem__(m,f['GuestNativeApu']+i,(i*17+3)&255)
                        list.__setitem__(m,f['GuestApuLast']+i,(i*19+5)&255)
                        list.__setitem__(m,f['GuestNativeDirty']+i,7)
                    list.__setitem__(m,f['GuestMixMask'],mask)
                    original=bytes(m);cpu=NesMPU(memory=m);cpu.pc=p['symbols']['OM23WriteApu']
                    cpu.a=value;cpu.x=register;cpu.y=0xa5;cpu.p=flags;cpu.sp=0xfd
                    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e)
                    localmin=cpu.sp
                    for step in range(100):
                        if cpu.pc==0x7f00:break
                        assert MPU.disassemble[m[cpu.pc]][0]not in('???','BRK')
                        cpu.step();localmin=min(localmin,cpu.sp)
                    else:raise AssertionError('Writer bound')
                    assert(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp)==(value,register,0xa5,flags|0x30,0xff)
                    expected=[];allowed=set(range(0x100,0x200))
                    if register<16:
                        allowed|={f['GuestNativeApu']+register,f['GuestNativeDirty']+register}
                        assert m[f['GuestNativeApu']+register]==value
                        masked=register>=12 and mask&8
                        assert m[f['GuestNativeDirty']+register]==int(bool(masked))
                        if not masked:
                            expected=[(0x4000+register,value)]
                            allowed|={f['GuestApuLast']+register,0x4000+register}
                            assert m[f['GuestApuLast']+register]==value
                    elif register not in(20,22):
                        written=(value+0xc4)&255 if register==18 else value|(mask&8)if register==21 else value
                        expected=[(0x4000+register,written)];allowed.add(0x4000+register)
                        if register==21:
                            allowed|={f['GuestNativeEnable'],f['GuestCombinedEnable']}
                            assert m[f['GuestNativeEnable']]==value and m[f['GuestCombinedEnable']]==written
                    assert m.events==expected,(mask,register,value,m.events,expected)
                    assert all(a in allowed or a==f['GuestMixMask']for a,(old,new)in enumerate(zip(original,m))if old!=new)
                    rows+=1;minimum=min(minimum,localmin);maxcost=max(maxcost,cpu.processorCycles)
    return dict(passed=True,typed_writer_pairs=rows,minimum_fixture_SP=minimum,
        writer_private_push_bytes=4,caller_return_bytes=2,maximum_fixture_cycles=maxcost,
        AXYP_preserved_under_PHP_PLP_B_U_normalization=True,
        exact_ordered_single_APU_event_or_declared_noise_mask=True,
        no_mixer_seam_or_actual_IRQ_audio_qualification=True)


def qualify(raw):
    assert H(raw)==PARENT
    data=AUDIT.read_bytes();assert H(data)==AUDIT_SHA
    q=json.loads(data);bundle=Readers.C.Study.T.W.Symbols.bundle();p=program(bundle)
    original=P.SOURCE.read_bytes();assert H(original)==P.EXPECTED
    prg=raw[16:16+1048576]
    samples=[]
    for reg,length in((1,36),(10,20),(15,20),(20,4)):
        payload=original[16+14*8192+reg*64:16+14*8192+reg*64+length*16+1]
        assert len(payload)==length*16+1
        samples.append(dict(source4012=reg,source4013=length,bytes=len(payload),SHA256=H(payload),
            no_current_PRG_contiguous_duplicate=prg.find(payload)<0,
            proposed_relocated4012=(reg+0xc4)&255,
            proposed_persistent_CPU=0xc000+((reg+0xc4)&255)*64))
    pent=next(r for r in q['components']['Parodius']['themes']if r['name']=='PENTAROU')
    used={r['source4012']for r in pent['samples']};assert used=={r['source4012']for r in samples}
    # No decoded source event can become sprite DMA or controller I/O.
    allowed=set(range(0x4000,0x4014))|{0x4015,0x4017}
    for stream in pent['compiled_streams']:
        decoded=P.unlz(bytes.fromhex(stream['data']),stream['raw_bytes'])
        frames,_=P.decode(decoded)
        assert all(a in allowed for frame in frames for a,v in frame)
    with Strict.strict_context():
        fixtures=writer_fixtures(p)
        player_fixture=pentarou_player_fixture(p,pent)
    sizes={name:len(code)for name,code in p['images'].items()}
    paths=[Path(__file__),Path(P.__file__),Path(Current.__file__),Path(Strict.__file__),
        ROOT/'src/parodius_music_ordered_1203.s',ROOT/'src/guest_audio.s',ROOT/'src/expanded_audio.s',
        ROOT/'src/gradius_audio.s',ROOT/'smb1base-mmc5-expanded.cfg',
        ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py',AUDIT]
    return dict(passed=True,study_only=True,host_integration_qualified=False,parent_SHA256=PARENT,
        program={name:dict(fixture_PC=p['fixture_layout'][name][0],bytes=len(code),SHA256=H(code),data=code.hex())for name,code in p['images'].items()},
        new_namespace_assembly=p['source'],existing_state_symbols=p['external_symbols'],
        writer_fixtures=fixtures,pentarou_player_fixture=player_fixture,
        first_wave=dict(proposed_identity='PENTAROU',actual_Selected=18,actual_VvVariant=3,
            source_request=0x5a,scope='Original hero-theme only. Source scene/event roles remain separate; current placeholder list is not marked complete.',
            packed_music_bytes=3192,source_sample_union_bytes=1281,exact_prospective_core_bytes=sum(sizes.values()),
            logical_three_theme_pointer_tables_bytes=18,source_sample_descriptors_bytes=0,
            route_acquire_pause_silence_release_and_finish_seam_code_not_yet_budgeted=True),
        sample_plan=samples,
        persistent_E_plan=dict(no_lease_granted=True,additional_whole_PRG_bank_bytes=8192,
            all_actual_current_fixed_E_code_islands_and_vectors_must_be_preserved=True,
            old_Bass_linker_DPCM_domain_is_NOT_an_ownership_lease=[0xf140,0xffc1],
            proposed_source_sample_copy_half_open=[0xf140,0xf641],
            proposed_code_and_tables_follow_sample=True,
            proposed_1496B_loop_end_if_no_intervening_code_islands=0xfdeb,
            proposed_1696B_intro_in_separate_source_dead_A_data=True,
            proposed_total_PRG_capacity_bytes=8192+1696,
            actual_E_interval_ingress_and_reader_ownership_not_yet_closed=True,
            forbid_changing_E_back_while_sample_active=True,
            fixed_code_alias_ingress_and_DMC_IRQ_DMA_timing_require_new_qualification=True),
        comparison=dict(Chip_Dale_shared_original_core_and_data=14714,Chip_source_music_DMC_starts=0,
            Chip_also_requires_ordered_mixer_seam_and_exclusive_history=True,
            Chip_existing_Pit_music_not_reclaimable_as_Chip_only=True,
            preferred_smallest_storage_wave='Pentarou only if a persistent E mirror and1696B intro placement are actually funded; otherwise Chip has simpler DMC ownership but requires about15KiB.',
            no_current_PRG_blank_run_512_or_larger=not any(b'\xff'*512 in prg[i*8192:(i+1)*8192]for i in range(128))),
        RAM=dict(new_allocations=0,proposed_reused_history_bytes=2048,proposed_reused_persistent_ZP_bytes=14,
            uses_existing_Xg_selection_bank_delay_and_guest_image_fields_only=True,
            whole_existing_audio_owner_domain_must_be_revalidated=True,no_07EB_through07F0_access=True),
        mixer_seam=dict(proposed_only=True,required_phase='After current shared-SFX update and fresh GuestMixMask/GuestMixChanged, before NativeFlush/MixedChannels.',
            ordinary_MMC5_pulse_effects_on_separate_expansion_voices=True,
            mask_only_noise_source_events_while_shared_noise_owns_channel=True,
            repeated_unmasked_source_writes_and_4017_are_never_coalesced=True,
            updates_GuestApuLast_and_clears_unmasked_dirty_to_prevent_duplicate_normal_commit=True,
            existing_noise_release_replay_must_remain=True,
            source4015_full_DMC_bit_retained_and_ordinary_world_noise_enable_ORed=True,
            no_call_to_old_GuestDmcStatus_that_clears_source_DMC_bit=True,
            owner_begin_must_revoke_prior_Bass_Cv3_DMC_owner_before_new_acquire=True,
            source_stop_pause_and_music_event_priority_not_implemented=True),
        no_existing_route_or_global_edits=True,ROM_files=0,Mesen=False,
        bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in paths})


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=Current.Begin.ROM.read_bytes();assert H(raw)==PARENT
    q=qualify(raw);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('ORDERED_ADAPTER_STUDY '+json.dumps(dict(passed=True,host_integration_qualified=False,
        bytes=args.output.stat().st_size,receipt_SHA256=H(args.output.read_bytes()),
        code={k:v['bytes']for k,v in q['program'].items()},fixtures=q['writer_fixtures']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
