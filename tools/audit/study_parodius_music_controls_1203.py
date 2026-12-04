"""Unmounted Pre/acquire/pause/release bodies and measured status-hook tax.

Imports the frozen phase plan.  All owner/bank constants remain symbolic
fixture choices, and reset/first-init/public/IRQ hooks are NOT qualified.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import study_parodius_music_lifecycle_1203 as Phase
from verify_native_relocation import NesMPU
from py65.devices.mpu6502 import MPU
import check_shared_callback_joint_1130 as Strict

ROOT=Phase.ROOT;H=lambda data:sha256(data).hexdigest()
PHASE_SHA='9e13bb3ddf018d827285f716752e60b473b290df591ef4f3674546664f7ad47c'
PHASE_DOC=ROOT/'docs/qa/parodius-music-lifecycle-plan-1203.json'
PHASE_DOC_SHA='2dd7b0f4999da4288938e15d33b78aa5e99b918dd6b00211df03d8194cc08f24'
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'

CONTROL='''
.segment "OM23_CONTROLS"
OM23Pre:
lda SelectedCharacter
cmp #18
beq OM23PreVariant
jmp OM23Decline
OM23PreVariant:
lda VvVariant
beq OM23Decline
cmp #4
bcs OM23Decline
lda OperMode
cmp #1
bne OM23Decline
lda EventMusicQueue
bne OM23Decline
lda AreaMusicQueue
cmp #1
beq OM23Acquire
cmp #0
bne OM23Decline
lda XgAudioCharacter
cmp #OM23FixtureOwnerTag
bne OM23Legacy
lda VvVariant
sec
sbc #1
cmp XgAudioSelection
bne OM23Acquire
jmp OM23Ready
OM23Decline:
jsr OM23Release
OM23Legacy:
lda SelectedCharacter
cmp #18
bne OM23LegacyOld
lda VvVariant
bne OM23LegacyOld
lda #0
sta $016c
lda #$a0
sta $016d
lda #$fa
jmp $fe2c
OM23LegacyOld:
jmp $99fe
OM23Acquire:
jsr OM23RetirePrior
lda #OM23FixtureMirrorBank
sta $5117
lda #OM23FixtureOwnerTag
sta XgAudioCharacter
lda #0
sta XgAudioStatus
sta XgAudioEvent
sta OM23SavedDac
ldx #15
OM23ClearNative:
sta GuestNativeApu,x
sta GuestNativeDirty,x
dex
bpl OM23ClearNative
lda VvVariant
sec
sbc #1
tax
jsr OM23StableStart
OM23Ready:
lda GamePauseStatus
and #1
beq OM23Unpaused
lda GuestNativeEnable
and #15
sta XgAudioStatus
lda #1
sta XgAudioEvent
jmp OM23ClearQueues
OM23Unpaused:
lda XgAudioEvent
beq OM23Pending
lda XgAudioStatus
and #15
sta GuestNativeEnable
lda OM23SavedDac
sta $4011
lda #0
sta XgAudioEvent
OM23Pending:
lda XgAudioStatus
ora #$80
sta XgAudioStatus
OM23ClearQueues:
lda #0
sta AreaMusicQueue
sta EventMusicQueue
sta Square1SoundQueue
sta Square2SoundQueue
sta NoiseSoundQueue
rts
OM23Release:
lda XgAudioCharacter
cmp #OM23FixtureOwnerTag
bne OM23ReleaseDone
lda #0
sta XgAudioStatus
sta XgAudioEvent
sta GuestNativeEnable
lda GuestMixMask
and #8
sta GuestCombinedEnable
sta $4015
lda #0
sta $4011
lda #$ff
sta $5117
sta XgAudioCharacter
OM23ReleaseDone:
rts
OM23RetirePrior:
lda #0
sta $016a
lda #$c3
sta $016c
lda #$bf
sta $016d
lda #$9d
jsr $015a
rts
'''

RESIDENT='''
.segment "OM23_VG_RESIDENT"
lda SelectedCharacter
cmp #18
bne OM23VgLegacy
sta $016c
lda #>OM23Pre
sta $016d
lda #OM23FixturePreBank
jmp $015a
OM23VgLegacy:
jmp $99fe
'''


def program(bundle):
    assert H(Path(Phase.__file__).read_bytes())==PHASE_SHA
    p=Phase.program(bundle);symbols=dict(p['fixture_symbols'])
    for name in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','XgMusicApu'):
        symbols[name]=int(bundle['syms'][name]['val'],0)
    symbols.update(OM23FixturePreBank=0xc3,OM23FixtureMirrorBank=0xab,
                   OM23StableStart=p['E']['symbols']['OM23StableStart'],
                   OM23SavedDac=symbols['XgMusicApu']+1)
    source='\n'.join(f'{k}=${v:04x}'for k,v in symbols.items())+'\n'+CONTROL+RESIDENT
    q=Phase.Core.assemble(source,{'OM23_CONTROLS':(0xb812,424),'OM23_VG_RESIDENT':(0xdfe8,23)})
    assert q['symbols']['OM23Pre']&255==18
    assert len(q['images']['OM23_VG_RESIDENT'])==23
    return p,q


class BankBus(list):
    def __init__(self,raw,phase,new):
        super().__init__([0]*65536);self.mapping=[];self.apu=[]
        self.banks={29:bytearray(raw[Phase.off(29,0xa000):Phase.off(29,0xa000)+8192]),
                    43:bytearray([0xff]*8192)}
        at=phase['A']['symbols']['OM23ScopedStatus']&8191
        code=phase['A']['images']['OM23_PHASE'];self.banks[43][at:at+len(code)]=code
        list.__setitem__(self,slice(0xe000,0x10000),raw[Phase.off(127,0xe000):Phase.off(127,0xe000)+8192])
        template=bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
        list.__setitem__(self,slice(0x15a,0x17b),template)
        if new:
            code=phase['A']['images']['OM23_DISPATCHES'][:18]
            list.__setitem__(self,slice(0xed0a,0xed0a+18),code)
        self.bank=29;list.__setitem__(self,0x145,0x9d)
    def __getitem__(self,key):
        if isinstance(key,int)and 0xa000<=key<0xc000:return self.banks[self.bank][key&8191]
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        if key==0x5115:self.bank=value&127;self.mapping.append(value)
        if isinstance(key,int)and 0x4000<=key<=0x4017:self.apu.append((key,value))
        return list.__setitem__(self,key,value)


def foreign_status_tax(raw,phase):
    rows=[]
    for owner in(0,17,22,43):
        for value in(0,15,31):
            costs=[];endpoints=[];maps=[]
            for changed in(False,True):
                m=BankBus(raw,phase,changed)
                s=phase['fixture_symbols']
                for name,v in(('SelectedCharacter',owner),('XgAudioCharacter',6),('BassDmcActive',0)):
                    list.__setitem__(m,s[name],v)
                cpu=NesMPU(memory=m);cpu.a=value;cpu.x=0x17;cpu.y=0x59;cpu.p=0x65;cpu.sp=0xfd;cpu.pc=0xa572
                for _ in range(300):
                    if cpu.pc==0xa575:break
                    assert MPU.disassemble[m[cpu.pc]][0]not in('???','BRK')
                    cpu.step()
                else:raise AssertionError('Status fixture bound')
                costs.append(cpu.processorCycles);maps.append(m.mapping)
                endpoints.append([cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc])
                assert not m.apu
            assert endpoints[0][:3]==endpoints[1][:3] and endpoints[0][4:]==endpoints[1][4:]
            assert(endpoints[0][3]^endpoints[1][3])&0xcf==0
            rows.append(dict(owner=owner,input=value,old=costs[0],unconditional_SFC_proposal=costs[1],
                             added=costs[1]-costs[0],old_maps=maps[0],new_maps=maps[1]))
    return dict(passed=True,cases=rows,scope='Current genuine9D:A572→A575 caller, inactive oldDMC. Source API banked fixture only; no Main/interrupt/public-active DMC acceptance.',
        nonstack_SMC_publication_and_retired_stack_differences_NOT_qualified=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    assert H(PHASE_DOC.read_bytes())==PHASE_DOC_SHA
    raw=Phase.Core.Current.Begin.ROM.read_bytes();assert H(raw)==Phase.Core.PARENT
    bundle=Phase.Core.Readers.C.Study.T.W.Symbols.bundle();phase,controls=program(bundle)
    with Strict.strict_context():tax=foreign_status_tax(raw,phase)
    q=dict(passed=True,source_plan_only=True,host_integration_qualified=False,
       phase_plan_SHA256=PHASE_DOC_SHA,parent_SHA256=H(raw),source=controls['source'],
       code={k:dict(bytes=len(v),data=v.hex(),SHA256=H(v))for k,v in controls['images'].items()},
       inactive_status_tax=tax,
       scope='Actual Pre/acquire/pause/resume/release A bodies plus fixed-entry proposal. Symbolic F0 owner tag, C3 helper and AB mirror are NOT allocations or authorized hooks.',
       preserved_world_SFX='No GuestWorldQueues, GuestFxApu/Dirty or expansion state is cleared. Before consumes legacy rawqueues only after GuestAudioBegin captures them. Post runsafterfreshmask.',
       exact_foreign_Vg_dispatch_cost_preserved=True,
       source_scene_scope='Only Ground1 hero theme52/56/5A. Allotherarea/event queues release and fallthrougholdcurrentrole playback; never claimed complete authentic area/event soundtrack.',
       remaining=['Actual conditional reset and SoundTest force-release wrapper bodies/entry ownership.',
         'Owner-tag publication/first-init dominance and old-owner/currentpublic boundary review.',
         'Default public status tax is measured, not accepted; fastguard has2residentbyte deficit plus18B source-owned new-E stub.',
         'Strict fullcallback/Main/ISR and sourcephysicalDMC/mixer acceptance after grants.'],
       new_RAM_allocations=0,bank_or_hook_grants=False,ROM_files=0,Mesen=False,
       bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in
                 (Path(__file__),Path(Phase.__file__),Path(Phase.Core.__file__),PHASE_DOC)})
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_CONTROLS '+json.dumps(dict(passed=True,host_integration_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,
        code={k:v['bytes']for k,v in q['code'].items()},tax=sorted({r['added']for r in tax['cases']})),separators=(',',':')),flush=True)


if __name__=='__main__':main()
