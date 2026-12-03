"""Source/compiled-entry closure for the 91-byte native parser reflow.

This is a static admission supplement, not the interrupt lifetime proof for
the omitted intermediate offset write or acceptance of the BB batch worker.
"""
from pathlib import Path
from hashlib import sha256
import re
import compose_shared_parser_native_funding_1203 as C
import prince_cold_header_compact_1130 as Header
import check_shared_tail_residency_1130 as Residency

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
START,END=0xa679,0xa6d4


def data_block(text,label,next_label):
    body=text.split(label+':',1)[1].split(next_label+':',1)[0]
    values=[]
    for line in body.splitlines():
        line=line.split(';')[0]
        if '.byte' in line:
            values.extend(int(v.strip().replace('$','0x'),0)
                for v in line.split('.byte',1)[1].split(','))
    return bytes(values)


def qualify(raw):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image,proposal=C.prototype(raw,True)
    page=raw[C.off(2,0xa000):C.off(2,0xa000)+8192]
    assert H(page)=='45ad07f1baf883dcf058b42b0e1c954b95ad4f457bd8336e7628b4536122f3b6'
    near=[]
    for bank in(2,119,120,125,126,127):
        q=raw[C.off(bank,0xa000):C.off(bank,0xa000)+8192]
        for i in range(8190):
            target=q[i+1]|q[i+2]<<8
            if q[i]in(0x20,0x4c,0x6c)and START<=target<END:
                near.append((bank,i,q[i],target))
    assert not near,('Unexpected native/fixed direct ingress',near)
    relative=[]
    for pc in range(START-128,END+128):
        i=pc&8191
        if page[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            target=pc+2+int.from_bytes(page[i+1:i+2],'little',signed=True)
            if START<=target<END:relative.append((pc,target))
    assert relative==[(0xa674,0xa679),(0xa67b,0xa691),(0xa681,0xa690),
        (0xa68a,0xa68d),(0xa695,0xa6c0),(0xa6a5,0xa6b2),(0xa6aa,0xa6b2)]
    assert page[0x694:0x696]==bytes.fromhex('6930')
    # A695 is an ADC immediate operand, not an executable BMI edge.
    assert raw[C.off(2,0xa674):C.off(2,0xa676)]==bytes.fromhex('d003')
    assert image[C.off(2,0xa674):C.off(2,0xa679)]==raw[C.off(2,0xa674):C.off(2,0xa679)]
    assert image[C.off(2,END):C.off(2,0xa6fc)]==raw[C.off(2,END):C.off(2,0xa6fc)]
    assert raw[C.off(2,0xa6fc):C.off(2,0xa6fe)]==bytes.fromhex('9041')
    assert image[C.off(2,0xa6fc):C.off(2,0xa6fe)]==bytes.fromhex('908f')
    code,labels=C.front_program()
    assert image[C.off(2,START):C.off(2,END)]==code
    assert code[-3:]==raw[C.off(2,0xa6d1):C.off(2,END)]==bytes.fromhex('4ce6a5')

    words=[]
    for i in range(8191):
        t=page[i]|page[i+1]<<8
        if START<=t<END:words.append((0xa000+i,t))
    assert words==[(0xa143,0xa6a5),(0xa14d,0xa6a5),(0xa160,0xa6a5),
        (0xa37c,0xa6a3),(0xabc4,0xa686),(0xba3f,0xa6ba),(0xba88,0xa6bc),
        (0xba92,0xa6a5),(0xbaee,0xa6a5),(0xbc41,0xa6a5),(0xbd46,0xa6a5),(0xbe07,0xa6a8)]
    source=(ROOT/'src/level_tiles.s').read_text()
    scenery=data_block(source,'BackSceneryData','BackSceneryMetatiles')
    enemy=data_block(source,'E_GroundArea19','E_GroundArea20')
    assert len(scenery)==144 and page[0x105:0x105+len(scenery)]==scenery
    # This literal lies in the byte-coded 8-2 enemy stream, not a word table.
    start=0xabcc-len(enemy)
    assert page[start&8191:(start&8191)+len(enemy)]==enemy
    assert start<=0xabc4<0xabcc
    for pc,guard in((0xa37a,'2095a3a60d'),(0xba3d,'4c89baa60a'),
        (0xba86,'4ce7bca60a'),(0xba90,'2058a5a60a'),(0xbaec,'2049a5a60a'),
        (0xbc3f,'2058a5a60a'),(0xbd44,'2058a5a60a'),(0xbe07,'a8a60a')):
        blob=bytes.fromhex(guard);assert page[pc&8191:(pc&8191)+len(blob)]==blob
    # Remaining apparent words straddle real JSR/JMP operands and following
    # LDX opcodes, or TAY/LDX. No genuine pointer-word entry remains.
    public=raw[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for row in range(144):
        ix=public[0x1975+row];target=public[0x18e5+row]|public[0x1a05+ix]<<8
        assert not(public[0x1a33+ix]==130 and START<=target<END)
    for _,count,bo,ho in Residency.RDA_TABLES:
        assert all(raw[bo+i]&127!=2 for i in range(count))
    chunks=Header.extract(raw)[0]
    assert Header.extract(image)==Header.extract(raw)
    far=[]
    for label,data in [('PRG',raw[16:1048592]),('CHR',raw[1048592:])]+[
        ('private'+str(i),q)for i,q in enumerate(chunks)]:
        for i in range(len(data)-12):
            if(data[i]==data[i+5]==data[i+10]==0xa9
                and data[i+2:i+5]==bytes.fromhex('8d6c01')
                and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==130):
                target=data[i+1]|data[i+6]<<8
                if START<=target<END:far.append((label,i,target))
    assert not far
    paths=(__file__,C.__file__,Header.__file__,Residency.__file__,ROOT/'src/level_tiles.s')
    return dict(passed=True,source_CPU_only=True,Mesen=False,
        parent_SHA256=H(raw),partial_native_proposal_SHA256=H(image),
        span=[START,END],bytes=91,external_relative_entry=[0xa674,START],
        moved_internal_entries=labels,all_native_fixed_near_public144_and_canonical_far_entries=[],
        twelve_literal_word_aliases_classified=words,RDA224_native2_views=0,
        retained_ProcLoopCommand_JMP=True,unchanged_PositionEnemyObj=END,
        source_first_distant_branch=[0xa6fc,0xa68d],
        pending='IRQ/NMI lifetime of the omitted intermediate073C store; jointBBworker and all gameplay/cadence acceptance.',
        outputs=0,ROM_files=0,
        source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in paths})
