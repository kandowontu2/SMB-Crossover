"""Actual proposed helper links and acquire/publication/clear ordering.

No ROM writer, host hook or RAM/tag/bank allocation.  Fixed fixture algorithms
are imported unchanged; intentional control fixes are explicit source edits.
Only source assembly/order and small pause-store ABI fixtures are qualified.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import study_parodius_music_controls_1203 as Controls
import study_parodius_music_reset_1203 as Reset
import study_parodius_music_mirror_status_1203 as Mirror
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import check_shared_callback_joint_1130 as Strict

ROOT=Controls.ROOT;Phase=Controls.Phase
H=lambda data:sha256(data).hexdigest()
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'
PINS={Controls.__file__:'06b3929827cb0dd39c16ac5f067cf571ebeb3add7d99ee5cbbee40aac9987a57',
      Reset.__file__:'ab8514b2caae4888efe8a8f310356decd92c34dd317b8d9a286c2759e4ff408a',
      Mirror.__file__:'c190fda4163d5e43d64dd0862e95121253379724cebbfb526d00bc9958c591b8'}


def segment(source,name):
    return source.split('.segment "'+name+'"\n',1)[1].split('.segment ',1)[0]


def program(bundle,*,owner_tag=0xf0):
    for path,digest in PINS.items():assert H(Path(path).read_bytes())==digest,path
    phase,old=Controls.program(bundle);reset=Reset.program(bundle)
    s=dict(phase['fixture_symbols']);s['OM23FixtureOwnerTag']=owner_tag
    s.update(OM23FixturePreBank=0xe7,OM23FixtureHelperBank=0xb3,
             OM23FixtureMirrorBank=0xab,
             OM23StableStart=phase['E']['symbols']['OM23StableStart'],
             OM23StableTick=phase['E']['symbols']['OM23StableTick'])
    for name in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','XgMusicApu'):
        s[name]=int(bundle['syms'][name]['val'],0)
    s['OM23SavedDac']=s['XgMusicApu']+1
    pre=Controls.CONTROL
    assert pre.count('jsr OM23RetirePrior')==1
    pre=pre.replace('jsr OM23RetirePrior','jsr OM23AcquireRetireV2')
    old_acquire='''OM23Acquire:
jsr OM23AcquireRetireV2
lda #OM23FixtureMirrorBank'''
    new_acquire='''OM23Acquire:
lda GuestNativeEnable
and #15
sta GuestNativeEnable
lda GuestCombinedEnable
and #15
sta GuestCombinedEnable
sta $4015
jsr OM23AcquireRetireV2
lda #$ff
sta XgAudioCharacter
lda #OM23FixtureMirrorBank'''
    assert old_acquire in pre;pre=pre.replace(old_acquire,new_acquire)
    publish='lda #OM23FixtureOwnerTag\nsta XgAudioCharacter\n'
    assert pre.count(publish)==1;pre=pre.replace(publish,'')
    pre=pre.replace('jsr OM23StableStart\nOM23Ready:',
                    'jsr OM23StableStart\n'+publish+'OM23Ready:')
    # Silent now retains the actual DAC via the typed13B gate. Do not add a
    # DAC rewrite on resume, nor restart the sample interrupted by pause.
    assert pre.count('lda OM23SavedDac\nsta $4011')==1
    pre=pre.replace('lda OM23SavedDac\nsta $4011\n','')
    pre=pre.replace('and #15\nsta XgAudioStatus\nlda #1',
                    'and #15\nsta XgAudioStatus\nsta GuestNativeEnable\nlda #1')
    # Omit the now-unused old21B retire procedure, replacing its calls above.
    pre=pre.split('OM23RetirePrior:',1)[0]
    retire=segment(reset['source'],'OM23_ACQUIRE_RETIRE_V2')
    helpers=segment(reset['source'],'OM23_RESET_HELPERS')
    # The existing cross-release body had a fixture bankC3. Actual Pre lives
    # in physical0x67=103, ROM tagE7; no other instruction is substituted.
    assert helpers.count('lda #$c3\njsr $015a')==1
    helpers=helpers.replace('lda #$c3\njsr $015a','lda #$e7\njsr $015a')
    source='\n'.join(f'{k}=${v:04x}'for k,v in s.items())+'\n'
    source+='.segment "OM24_PRE"\n'+pre+retire
    source+='.segment "OM24_STATUS"\n'+Phase.STATUS
    source+='.segment "OM24_RESETS"\n'+helpers
    # Nested segment names in frozen fragments are flattened only; instructions
    # and labels remain exact except the separately documented control fixes.
    source=source.replace('.segment "OM23_CONTROLS"','')
    source=source.replace('.segment "OM23_PHASE"','')
    source+='.segment "OM24_VG_RESIDENT"\n'+segment(old['source'],'OM23_VG_RESIDENT')
    source+='.segment "OM24_RESET_RESIDENT"\n'+segment(reset['source'],'OM23_RESET_RESIDENT')
    source+='.segment "OM24_SOUND_RESIDENT"\n'+segment(reset['source'],'OM23_SOUND_RESIDENT')
    source+='''.segment "OM24_PAUSE_DAC_GATE"
OM24PauseDacGate:
php
ldx XgAudioCharacter
cpx #OM23FixtureOwnerTag
beq OM24KeepDac
sta $4011
OM24KeepDac:
plp
rts
'''
    # Status source re-opens its own original segment; strip that directive.
    source=source.replace('.segment "OM23_PHASE"','')
    layout={'OM24_PRE':(0xb812,424),'OM24_STATUS':(0xb400,182),
            'OM24_RESETS':(0xb4b6,124),'OM24_VG_RESIDENT':(0xdfe8,23),
            'OM24_RESET_RESIDENT':(0xbfc3,23),'OM24_SOUND_RESIDENT':(0xa4da,23),
            'OM24_PAUSE_DAC_GATE':(0xa920,13)}
    p=Phase.Core.assemble(source,layout)
    assert len(p['images']['OM24_PAUSE_DAC_GATE'])==13
    assert p['symbols']['OM23Pre']==0xb812 and p['symbols']['OM23ScopedStatus']==0xb400
    assert len(p['images']['OM24_STATUS'])==182
    return dict(p,layout=layout,owner_tag_not_reserved=owner_tag)


def pause_gate(p):
    rows=0
    for marker in(0,6,0xf0,0xfd):
        for flags in range(256):
            m=[0]*65536;at=0xa920;code=p['images']['OM24_PAUSE_DAC_GATE'];m[at:at+len(code)]=code
            m[0x6f37]=marker;m[0x4011]=127;m[0x1fe]=255;m[0x1ff]=0x7e
            c=NesMPU(memory=m,pc=at);c.a=0;c.x=0x77;c.y=0x55;c.p=flags;c.sp=0xfd
            for _ in range(20):
                if c.pc==0x7f00:break
                assert MPU.disassemble[m[c.pc]][0]not in('???','BRK');c.step()
            else:raise AssertionError('Pause gate bound')
            assert c.a==0 and c.y==0x55 and c.sp==255 and c.p==(flags|0x30)
            assert m[0x4011]==(127 if marker==0xf0 else 0)
            rows+=1
    return dict(passed=True,cases=rows,A0_Y_P_and_SP_preserved=True,
        X_intentionally_dead_until_current_A517_LDX15=True,
        initialized_newowner_DAC_retained_all_foreign_DAC0=True,
        abstract_gate_only_no_ISR_callback_acceptance=True)


def qualify(raw):
    assert H(raw)==Phase.Core.PARENT
    b=Phase.Core.Readers.C.Study.T.W.Symbols.bundle();p=program(b)
    assert raw[Phase.off(29,0xa920):Phase.off(29,0xa920)+13]==b'\xea'*13
    assert raw[Phase.off(29,0xa4f8):Phase.off(29,0xa517)]==bytes.fromhex('a90020c3bf8d11408d15408dde728de6728d56018d57018d59018d1550a9ffa20f')[:31]
    assert raw[Phase.off(29,0xa4fd):Phase.off(29,0xa4fd)+3]==bytes.fromhex('8d1140')
    with Strict.strict_context():gate=pause_gate(p)
    instructions=p['instructions'];acq=p['symbols']['OM23Acquire'];ready=p['symbols']['OM23Ready']
    acquired=[r for r in instructions if r['segment']=='OM24_PRE'and acq<=r['pc']<ready]
    stop=next(r['pc']for r in acquired if r['op']=='STA'and r['operand']==0x4015)
    retire=next(r['pc']for r in acquired if r['op']=='JSR'and r['operand']==p['symbols']['OM23AcquireRetireV2'])
    newmap=next(r['pc']for r in acquired if r['op']=='STA'and r['operand']==0x5117)
    start=next(r['pc']for r in acquired if r['op']=='JSR'and r['operand']==0xf808)
    tags=[r['pc']for r in acquired if r['op']=='STA'and r['operand']==0x6f37]
    assert stop<retire<tags[0]<newmap<start<tags[-1] and len(tags)==2
    release=p['symbols']['OM23Release'];end=p['symbols']['OM23ReleaseDone']
    released=[r for r in instructions if r['segment']=='OM24_PRE'and release<=r['pc']<end]
    E=next(r['pc']for r in released if r['op']=='STA'and r['operand']==0x5117)
    tag=next(r['pc']for r in released if r['op']=='STA'and r['operand']==0x6f37)
    assert E<tag
    return dict(passed=True,source_link_only=True,host_integration_qualified=False,
        parent_SHA256=H(raw),source=p['source'],symbols=p['symbols'],
        images={k:dict(bytes=len(v),data=v.hex(),SHA256=H(v))for k,v in p['images'].items()},
        proposed_banks=dict(Pre=dict(physical_hex='67',physical_decimal=103,ROM_tag='E7'),
            StatusReset=dict(physical_hex='33',physical_decimal=51,ROM_tag='B3'),
            E=dict(physical_hex='2B',physical_decimal=43,ROM_tag='AB')),
        acquire_order=dict(software_native_and_combined_bit4_clear=True,
            hardware_stop_4015=stop,old_S2_Cv3_retire=retire,tag_revoke=tags[0],
            new_E_map=newmap,decoder_initialize=start,positive_tag_publish=tags[-1],
            no_hardware4015_enable_latch_inference=True,
            no_instantaneous_DMA_quiescence_claim=True),
        release_E_before_owner_tag_clear=True,pause_gate=gate,
        proposed_source_budgets={k:len(v)for k,v in p['images'].items()},
        owner_tag_F0_NOT_reserved_or_granted=True,
        no_new_RAM=True,new_byte_07EE_untouched=True,ROM_files=0,Mesen=False,
        remaining=['All linkedcallers/fullABI/liveframes/SMC/IRQ/normalandbusyNMI.',
            'ActualallEpublisher/oldowner/coldinitdomain closure.',
            'RootasynchronousDMCfetchtrace acrossstop/retire/newmap andpause/owner exits.',
            'Independentfullfragmentownership/publicinterior/readercheck beforemount.'],
        bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in
                 (Path(__file__),Path(Controls.__file__),Path(Reset.__file__),Path(Phase.__file__),Path(Mirror.__file__))})


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=Phase.Core.Current.Begin.ROM.read_bytes();origin=H(raw)
    if origin!=Phase.Core.PARENT:
        import compose_shared_metroid_mask_selector_v2_1203 as Rogue
        raw=Rogue.inverse(raw)
    q=qualify(raw);q['actual_input_SHA256']=origin
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_ACTUAL_HELPERS '+json.dumps(dict(passed=True,host_integration_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,
        sizes=q['proposed_source_budgets'],pause=q['pause_gate']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
