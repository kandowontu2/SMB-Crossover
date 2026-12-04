"""Only-new-E-mirror28B status guard; no old E/ROM/hook writer.

program() is a placement recipe for the separately owned layout component.
The old-rest fallback requires prior CV3 retirement before mapping this
mirror.  The explicit incompatible-priority negative is retained.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import study_parodius_music_reset_1203 as Reset
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import check_shared_callback_joint_1130 as Strict

Phase=Reset.Phase;ROOT=Reset.ROOT;H=lambda data:sha256(data).hexdigest()
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'


def program(*,owner_tag=0xf0,helper_bank=0xb3,helper=0xb400,old_rest=0xfdf7):
    assert helper&255==0 and 0<=owner_tag<256 and 0x80<=helper_bank<=0xff
    source=f'''XgAudioCharacter=$6f37
.segment "OM23_MIRROR_STATUS"
OM23MirrorStatus:
pha
lda XgAudioCharacter
eor #${owner_tag:02x}
bne OM23MirrorForeign
sta $016c
pla
sta $016a
lda #${helper>>8:02x}
sta $016d
lda #${helper_bank:02x}
jmp $015a
OM23MirrorForeign:
jmp OM23MirrorOldRest
.segment "OM23_MIRROR_OLD_REST"
OM23MirrorOldRest:
lda $7c0b
beq OM23MirrorOff
lda $4015
and #$10
beq OM23MirrorEnded
pla
ora #$10
rts
OM23MirrorEnded:
jsr $9a10
OM23MirrorOff:
pla
and #15
rts
'''
    p=Phase.Core.assemble(source,{'OM23_MIRROR_STATUS':(0xed0a,29),
        'OM23_MIRROR_OLD_REST':(old_rest,26)})
    assert len(p['images']['OM23_MIRROR_STATUS'])==28
    assert len(p['images']['OM23_MIRROR_OLD_REST'])==23
    return p


def linked_core(bundle,*,intro_banks,intro_pointers,loop_banks,loop_pointers):
    """Expose frozen485B fragments plus exact18B three-hero descriptors.

    This does not choose or allocate banks. Pointers are A-window stream
    views even when their bytes physically share the persistent E mirror.
    """
    assert all(len(row)==3 for row in(intro_banks,intro_pointers,loop_banks,loop_pointers))
    assert all(0<=bank<128 for bank in tuple(intro_banks)+tuple(loop_banks))
    assert all(0xa000<=pc<0xc000 for pc in tuple(intro_pointers)+tuple(loop_pointers))
    e=Phase.program(bundle)['E'];fragments=[]
    for name in ('OM23_PLAYER','OM23_BACKEND','OM23_WRITER','OM23_MAP_WRAPPERS'):
        first=next(row['pc']for row in e['instructions']if row['segment']==name)
        fragments.append(dict(name=name,CPU=first,data=e['images'][name]))
    assert sum(len(row['data'])for row in fragments)==485
    tables=bytes(tuple(intro_banks)+tuple(pc&255 for pc in intro_pointers)+tuple(pc>>8 for pc in intro_pointers)+
                 tuple(loop_banks)+tuple(pc&255 for pc in loop_pointers)+tuple(pc>>8 for pc in loop_pointers))
    assert len(tables)==18
    fragments.append(dict(name='OM23_THREE_HERO_TABLES',CPU=0xf826,data=tables))
    return dict(fragments=fragments,symbols=e['symbols'],source=e['source'],
                descriptor_index_order=['OCTOPUS','TWINBEE','PENTAROU'])


class Bus(list):
    def __init__(self,raw,p,helper,new):
        super().__init__([0]*65536);self.writes=[];self.apu=[];self.status=0
        self.banks={29:bytearray(raw[Phase.off(29,0xa000):Phase.off(29,0xa000)+8192]),
                    51:bytearray([255]*8192)}
        self.banks[51][0x1400:0x1400+len(helper)]=helper
        self.Es={127:bytearray(raw[Phase.off(127,0xe000):Phase.off(127,0xe000)+8192])}
        self.Es[43]=bytearray(self.Es[127])
        for name,code in p['images'].items():
            at=0xed0a if name=='OM23_MIRROR_STATUS'else 0xfdf7
            self.Es[43][at&8191:(at&8191)+len(code)]=code
        list.__setitem__(self,slice(0x8000,0xa000),raw[Phase.off(126,0x8000):Phase.off(126,0x8000)+8192])
        template=bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
        list.__setitem__(self,slice(0x15a,0x17b),template)
        self.bank=29;self.E=43 if new else 127;list.__setitem__(self,0x145,0x9d)
    def __getitem__(self,key):
        if isinstance(key,int):
            if key==0x4015:return self.status
            if 0xa000<=key<0xc000:return self.banks[self.bank][key&8191]
            if key>=0xe000:return self.Es[self.E][key&8191]
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        if key==0x5115:self.bank=value&127
        if key==0x5117:self.E=value&127
        if isinstance(key,int):
            self.writes.append((key,value))
            if 0x4000<=key<=0x4017:self.apu.append((key,value))
        return list.__setitem__(self,key,value)


def call(m,value,flags=0x65,negative=False):
    c=NesMPU(memory=m);c.pc=0xa572;c.sp=0xfd;c.a=value;c.x=0x17;c.y=0x59;c.p=flags
    for _ in range(500):
        if c.pc==0xa575:return c
        if negative and m.E==127 and 0xfdf7<=c.pc<0xfe0e:return c
        assert MPU.disassemble[m[c.pc]][0]not in('???','BRK'),(hex(c.pc),m.E)
        c.step()
    raise AssertionError(('Status bound',hex(c.pc),m.E))


def qualify(raw):
    assert H(raw)==Phase.Core.PARENT
    b=Phase.Core.Readers.C.Study.T.W.Symbols.bundle();phase=Phase.program(b);p=program()
    linked=linked_core(b,intro_banks=(0x2c,0x2a,0x43),intro_pointers=(0xa000,0xb16c,0xb17c),
        loop_banks=(0x2a,0x2a,0x2b),loop_pointers=(0xa819,0xa819,0xb838))
    a=phase['A'];layout=dict(OM23_PHASE=(0xb400,320),OM23_TRANSITION=(0xb600,128),OM23_DISPATCHES=(0xb700,64))
    relink=Phase.Core.assemble(a['source'],layout);helper=relink['images']['OM23_PHASE']
    count=0;deltas=set()
    for marker in(0,6,0xfd):
        for active in(0,1,2,3):
            for status in(0,16):
                for value in(0,15,31,255):
                    for flags in(0x20,0x65,0xe9):
                        models=[];ends=[]
                        for changed in(False,True):
                            m=Bus(raw,p,helper,changed);m.status=status
                            list.__setitem__(m,0x6f37,marker);list.__setitem__(m,0x7c0b,active)
                            list.__setitem__(m,0x715d,0)
                            c=call(m,value,flags);models.append(m);ends.append(c)
                        assert[(c.a,c.x,c.y,c.p,c.sp,c.pc)for c in ends][0]==[(c.a,c.x,c.y,c.p,c.sp,c.pc)for c in ends][1]
                        assert models[0].apu==models[1].apu
                        assert bytes(list.__getitem__(models[0],slice(0,0x100)))==bytes(list.__getitem__(models[1],slice(0,0x100)))
                        assert bytes(list.__getitem__(models[0],slice(0x200,0x8000)))==bytes(list.__getitem__(models[1],slice(0x200,0x8000)))
                        # Both complete public callbacks retain the same live
                        # frame. Retired guard/completion history is not waived.
                        assert bytes(list.__getitem__(models[0],slice(0x100+ends[0].sp+1,0x200)))==bytes(list.__getitem__(models[1],slice(0x100+ends[1].sp+1,0x200)))
                        deltas.add(ends[1].processorCycles-ends[0].processorCycles);count+=1
    negative=Bus(raw,p,helper,True);list.__setitem__(negative,0x6f37,6)
    list.__setitem__(negative,0x7c0b,3);list.__setitem__(negative,0x715d,5)
    c=call(negative,15,negative=True)
    assert negative.E==127 and 0xfdf7<=c.pc<0xfe0e
    return dict(passed=True,source_fixture_only=True,host_integration_qualified=False,
       parent_SHA256=H(raw),source=p['source'],
       images={k:dict(bytes=len(v),data=v.hex(),SHA256=H(v))for k,v in p['images'].items()},
       proposed_link_fixture=dict(descriptor_hex=linked['fragments'][-1]['data'].hex(),
           algorithm_code_hashes={r['name']:H(r['data'])for r in linked['fragments'][:-1]},
           stream_pointers_are_A_views_not_E_CPU_addresses=True,no_bank_or_address_grant=True),
       fixture_helper_PC=0xb400,fixture_helper_bank=0xb3,owner_tag_not_reserved=0xf0,
       old_E119_120_125_127_unchanged=True,all_other_character_default_status_tax=0,
       coherent_new_mirror_foreign_queries=count,new_mirror_foreign_guard_cycles=sorted(deltas),
       explicit_negative=dict(Cv3_priority=5,tag=6,old_DMC_active=3,
          source_restore_E127_returns_into_old_sample_bytes=True,observed_PC=c.pc,
          outside_valid_new_mirror_domain=True),
       required_invariant='Retire oldCV3(priority0) andoldS2 beforemappingnewmirror; tagfalse fallback inside newmirror cannot haveanE-restoringcompletion. ReleasechangesEbeforeerasingtag.',
       no_retired_stack_future_lifetime_or_actual_NMI_qualification=True,
       original_source_status_XYP_SP_APU_and_lowRAM_exact_for_coherent_foreign_cases=True,
       reset_source_plan=Reset.qualify(raw),ROM_files=0,Mesen=False,
       bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in
                 (Path(__file__),Path(Reset.__file__),Path(Phase.__file__),Path(Phase.Core.__file__))})


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=Phase.Core.Current.Begin.ROM.read_bytes();origin=H(raw)
    if origin!=Phase.Core.PARENT:
        import compose_shared_metroid_mask_selector_v2_1203 as Rogue
        raw=Rogue.inverse(raw)
    with Strict.strict_context():q=qualify(raw)
    q['actual_input_SHA256']=origin
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_MIRROR_STATUS '+json.dumps(dict(passed=True,host_integration_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()),bytes=args.output.stat().st_size,
        cases=q['coherent_new_mirror_foreign_queries'],default_tax=0,
        mirror_only_tax=q['new_mirror_foreign_guard_cycles']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
