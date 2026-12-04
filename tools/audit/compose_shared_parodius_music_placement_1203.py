"""Isolated Parodius data/core/new-E placement, strict delivered b278 parent.

No host hook, A-helper body, owner publisher, RAM allocation or ROM writer.
The new E image is unreachable through existing initialized runtime routes.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_music_storage_repack_1203 as Storage
import compose_shared_metroid_mask_selector_v2_1203 as Rogue
import study_parodius_music_mirror_status_1203 as Producer

ROOT=Storage.ROOT;H=lambda b:sha256(b).hexdigest()
PARENT=Rogue.CANDIDATE
CANDIDATE='7fe564c6d6ab04c80331fd8c3f847426078cc63b1a32fd074999c70d2fb777bf'
QUALIFIED=False
MIRROR_BANK=43 # decimal43 = hexadecimal2B; rawROM tagAB.
PAYLOAD=(0xf140,0xfe11)
GUARD=(0xed0a,0xed26)
PINS={
 'tools/audit/compose_shared_music_storage_repack_1203.py':'276e22c406259da999d2c601129d4f802c6725e17e8628270da970a96615f039',
 'tools/audit/compose_shared_metroid_mask_selector_v2_1203.py':'ca48d3c3f3dc95793460654d7da6491eba10e5c28811128b14a682c966bbbed3',
 'tools/audit/study_parodius_music_mirror_status_1203.py':'c190fda4163d5e43d64dd0862e95121253379724cebbfb526d00bc9958c591b8',
 'tools/audit/study_parodius_music_lifecycle_1203.py':'9e13bb3ddf018d827285f716752e60b473b290df591ef4f3674546664f7ad47c',
 'tools/audit/study_music_ordered_adapter_1203.py':'84e204cfa6742ebbd1c115e0ac2551f17a281583f2b9fd66d3ea865f14b34071',
 'tools/audit/study_parodius_music_controls_1203.py':'06b3929827cb0dd39c16ac5f067cf571ebeb3add7d99ee5cbbee40aac9987a57',
 'tools/audit/link_parodius_music_helpers_1204.py':'46b86e0d5285070124df0e267c6a97153ea88231967ddbed9720bb158542c588',
 'src/parodius_music_ordered_1203.s':'717798272faa3d2a8fdb7f0ce0669575ad16d5c606958f03e27ab52861b21ac2',
 'docs/qa/parodius-ordered-adapter-component-1203.json':'8fb6d9e9aa50dc49f8fcce0f46e57370a208bb3ff29e4fb17892dcb0b597d346',
 'docs/qa/character-music-audit-components-1203.json':'d730f44f0ff67a543cd5afbe886f2d27d4f4f7695b41b8102724e81cd15e4866',
 'docs/qa/parodius-music-mirror-reset-component-1203.json':'0385df146d3707e481a10ccbc39917de3942f1d062306a24d1fb63240a270ee1'}


def off(bank,pc):return 16+8192*bank+(pc&8191)


@lru_cache(None)
def inputs():
    for name,digest in PINS.items():
        actual=H((ROOT/name).read_bytes())
        assert actual==digest,('Changed placement source',name,actual,digest)
    audit=json.loads((ROOT/'docs/qa/character-music-audit-components-1203.json').read_bytes())
    guard=json.loads((ROOT/'docs/qa/parodius-music-mirror-reset-component-1203.json').read_bytes())
    assert guard['passed']and not guard['host_integration_qualified']
    return audit['components']['Parodius'],guard


def source4163(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    base=Rogue.inverse(raw);assert H(base)==Storage.PARENT and Rogue.compose(base)==raw
    return base


def local_storage(raw,base):
    image=bytearray(raw)
    for at,before,after in Storage.static_extents(base):
        assert raw[at:at+len(before)]==before
        image[at:at+len(before)]=after
    compact=Storage.compose(base)
    at=Rogue.off(Rogue.BANK,Rogue.START);code=Rogue.program()['code']
    assert compact[at:at+62]==Rogue.OLD and raw[at:at+62]==code
    reverse_order=bytearray(compact);reverse_order[at:at+62]=code
    assert bytes(image)==bytes(reverse_order),'Both exact local composition orders'
    return bytes(image)


@lru_cache(None)
def new_streams():
    component,_=inputs();out={}
    for theme in component['themes']:
        for row in theme['compiled_streams']:
            old=bytes.fromhex(row['data']);assert len(old)==row['packed_bytes']and H(old)==row['SHA256']
            z=Storage.S.LZ(old,0);plain=bytes(z.byte()for _ in range(row['raw_bytes']))
            assert z.pos==len(old)and not z.remaining
            packed=Storage.S.repack(plain)
            key=(theme['name'],row['kind']);out[key]=(packed,plain,row)
    assert out['OCTOPUS','loop'][0]==out['TWINBEE','loop'][0]
    assert {k:len(v[0])for k,v in out.items()}=={
        ('OCTOPUS','intro'):2316,('OCTOPUS','loop'):2387,
        ('TWINBEE','intro'):2485,('TWINBEE','loop'):2387,
        ('PENTAROU','intro'):1662,('PENTAROU','loop'):1471}
    return out


def actual_program():
    inputs();bundle=Producer.Phase.Core.Readers.C.Study.T.W.Symbols.bundle()
    core=Producer.linked_core(bundle,intro_banks=(44,42,103),intro_pointers=(0xa000,0xb16c,0xb17c),
        loop_banks=(42,42,43),loop_pointers=(0xa819,0xa819,0xb838))
    guard=Producer.program(owner_tag=0xf0,helper_bank=0xb3,helper=0xb400,old_rest=0xfdf7)
    instructions=Producer.Phase.program(bundle)['E']['instructions']+guard['instructions']
    return core,guard,instructions


def placement_parts(raw):
    component,_=inputs();core,guard,instructions=actual_program();streams=new_streams()
    samples=component['sample_data'];assert len(samples)==1
    sample=samples[0];data=bytes.fromhex(sample['data'])
    assert sample['start']==0x1c040 and sample['end']==0x1c541 and len(data)==1281 and H(data)==sample['SHA256']
    E=bytearray(raw[off(127,0xe000):off(127,0xe000)+8192])
    original=bytes(E);shield=(ROOT/'audio/bass/water-shield.dmc').read_bytes()
    assert len(shield)==3281 and E[0x1140:0x1e11]==shield
    spans=[]
    def put(cpu,value,name):
        begin=cpu&8191;end=begin+len(value)
        assert end<=8192
        assert not any(max(begin,lo)<min(end,hi)for lo,hi,_ in spans),(name,'Overlap')
        if name=='OM23_MIRROR_STATUS':assert(cpu,len(value))==(0xed0a,28)
        else:assert PAYLOAD[0]<=cpu and cpu+len(value)<=PAYLOAD[1],name
        E[begin:end]=value;spans.append((begin,end,name))
    put(0xf140,data,'OriginalParodiusSampleUnion')
    for row in core['fragments']:put(row['CPU'],row['data'],row['name'])
    put(0xf838,streams['PENTAROU','loop'][0],'PENTAROU_LOOP')
    put(0xfdf7,guard['images']['OM23_MIRROR_OLD_REST'],'OM23_MIRROR_OLD_REST')
    put(0xed0a,guard['images']['OM23_MIRROR_STATUS'],'OM23_MIRROR_STATUS')
    assert len(E)==8192 and E[0x1ffa:]==original[0x1ffa:]
    assert all(a==b or PAYLOAD[0]-0xe000<=i<PAYLOAD[1]-0xe000 or GUARD[0]-0xe000<=i<GUARD[1]-0xe000
        for i,(a,b)in enumerate(zip(original,E)))
    outside=[
        (42,0xa819,streams['OCTOPUS','loop'][0],'OCTOPUS_TWINBEE_SHARED_LOOP'),
        (42,0xb16c,streams['TWINBEE','intro'][0],'TWINBEE_INTRO'),
        (44,0xa000,streams['OCTOPUS','intro'][0],'OCTOPUS_INTRO'),
        (103,0xb17c,streams['PENTAROU','intro'][0],'PENTAROU_INTRO')]
    for bank,pc,blob,name in outside:assert pc+len(blob)<=0xc000,(name,'A-window crossing')
    return dict(E=bytes(E),original_E=original,E_spans=sorted(spans),outside=outside,core=core,guard=guard,
        instructions=instructions,sample=sample)


def construction(raw):
    raw=bytes(raw);base=source4163(raw);compact=local_storage(raw,base)
    assert raw[off(127,0xe000):off(127,0xe000)+8192]==base[off(127,0xe000):off(127,0xe000)+8192]
    parts=placement_parts(raw);image=bytearray(compact)
    edits=[dict(offset=at,before=before,after=after,role='InheritedStorage')for at,before,after in Storage.static_extents(base)]
    edits.append(dict(offset=off(43,0xa000),before=compact[off(43,0xa000):off(43,0xa000)+8192],after=parts['E'],role='NewE43Mirror'))
    for bank,pc,blob,name in parts['outside']:
        at=off(bank,pc);edits.append(dict(offset=at,before=compact[at:at+len(blob)],after=blob,role=name))
    edits.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['before'])<=b['offset']for a,b in zip(edits,edits[1:]))
    for row in edits:
        assert len(row['before'])==len(row['after'])and raw[row['offset']:row['offset']+len(row['before'])]==row['before']
        image[row['offset']:row['offset']+len(row['before'])]=row['after']
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    return image,parts,edits


def compose(raw):return construction(raw)[0]


def inverse(image,expected_parent=PARENT):
    image=bytes(image)
    if CANDIDATE is not None:assert H(image)==CANDIDATE
    # Every preimage is available from frozen source music assets. No
    # installed ROM read or historical expanded output is needed to invert.
    before=bytearray(image)
    core,guard,_=actual_program();component,_=inputs()
    spans=[(off(43,0xa000),Storage.source_bytes(off(43,0xa000),off(43,0xa000)+8192))]
    for bank,pc,name,kind in((42,0xa819,'OCTOPUS','loop'),(42,0xb16c,'TWINBEE','intro'),
                           (44,0xa000,'OCTOPUS','intro'),(103,0xb17c,'PENTAROU','intro')):
        at=off(bank,pc);n=len(new_streams()[name,kind][0]);spans.append((at,Storage.source_bytes(at,at+n)))
    for at,blob in spans:before[at:at+len(blob)]=blob
    for at,old,new in Storage.static_extents():
        assert image[at:at+len(new)]==new
        before[at:at+len(old)]=old
    before=bytes(before);assert H(before)==PARENT==expected_parent
    assert compose(before)==image
    return before


def transform(raw,reverse=False):return inverse(raw)if reverse else compose(raw)


def static_extents(raw):return[(q['offset'],q['before'],q['after'])for q in construction(raw)[2]]


def describe(raw):
    image,parts,edits=construction(raw)
    def address(bank,window,begin,end):
        return dict(physical_bank_decimal=bank,physical_bank_hex=f'{bank:02X}',raw_ROM_tag=bank|128,
            CPU_window=window,CPU_half_open=[begin,end],body_mounted=False)
    def views(offset,size,window):
        out=[];limit=offset+size;base={'A':0xa000,'C':0xc000,'E':0xe000}[window]
        while offset<limit:
            bank=(offset-16)//8192;inside=(offset-16)&8191;n=min(limit-offset,8192-inside)
            row=address(bank,window,base+inside,base+inside+n);row.pop('body_mounted')
            out.append(row);offset+=n
        return out
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),isolated_only=True,
        patches=[dict(offset=q['offset'],bytes=len(q['before']),old_hex=q['before'].hex(),new_hex=q['after'].hex(),role=q['role'],
            native_views=views(q['offset'],len(q['before']),'E'if q['role']=='NewE43Mirror'else('C'if(q['offset']-16)//8192==38 else'A')))for q in edits],
        E43_cpu_half_open=[0xe000,0x10000],E43_allowed_changes=[list(PAYLOAD),list(GUARD)],
        new_mirror_namespace=dict(physical_bank_decimal=43,physical_bank_hex='2B',raw_ROM_tag=0xab,
            code_CPU_window='E',code_CPU_half_open=[0xe000,0x10000],
            simultaneous_stream_CPU_window='A',stream_loop_PC=0xb838,DMC_sample_CPU=0xf140),
        core_symbols=parts['core']['symbols'],E_spans=[dict(CPU=[lo+0xe000,hi+0xe000],role=name)for lo,hi,name in parts['E_spans']],
        external_unmounted_links=dict(status=address(51,'A',0xb400,0xb4b6),
            Pre=address(103,'A',0xb812,0xb958),owner_tag=0xf0,owner_publisher_mounted=False),
        actual_helper_reservations_not_mounted=dict(Status=address(51,'A',0xb400,0xb4b6),Reset=address(51,'A',0xb4b6,0xb532),
            Pre_and_retire=address(103,'A',0xb812,0xb958),PauseDAC=address(29,'A',0xa920,0xa92d),
            producer='link_parodius_music_helpers_1204.py46b86e0d; notimportedormountedbythisisolateddatarecipe'),
        existing127_and_all_other_E_aliases_unchanged=True,no_hosthook_or_RAM_or_ROMfile=True,
        runtime_qualified=False)
