"""Narrow current Rogue span ingress/reader and scratch-lifetime audit.

Raw patterns are leads until classified against actual instruction/data
ownership. No archive extraction, CPU matrix, runtime or ROM output.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from py65.devices.mpu6502 import MPU

import check_shared_rogue_coin_walk_1204 as Q
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Private

C,T,H=Q.C,Q.T,Q.H
FIXED=(119,120,125,126,127)
READS={'LDA','LDX','LDY','CMP','CPX','CPY','BIT','AND','ORA','EOR','ADC','SBC','INC','DEC','ASL','LSR','ROL','ROR'}

def get(raw,bank,pc,n):
    at=16+(bank&127)*8192+(pc&8191);return raw[at:at+n]

def inventory(raw):
    C.guard(raw);inside=lambda v:C.START<=v<C.END
    rows={k:[]for k in('near','relative','indexed','fixed','C_alias','E_alias','tagged','canonical_far','public144','private4','RDA224','words')}
    for bank in range(128):
        data=get(raw,bank,0xa000,8192)
        for i in range(8190):
            pc=0xa000+i;op=data[i];mn,mode=MPU.disassemble[op];v=int.from_bytes(data[i+1:i+3],'little')
            if bank in(95,*FIXED)and op in(0x20,0x4c,0x6c)and inside(v):rows['near'].append((bank,pc,op,v))
            if bank==95 and mode=='rel'and not inside(pc):
                target=pc+2+(data[i+1]-256 if data[i+1]&128 else data[i+1])
                if inside(target):rows['relative'].append((pc,mn,target))
            if bank==95 and mn in READS and mode in('abs','abx','aby','ind'):
                if inside(v)or mode in('abx','aby')and v<C.END and v+255>=C.START:
                    rows['indexed'].append((pc,mn,mode,v))
            if bank in FIXED and mode in('abs','abx','aby','ind')and (inside(v)or mode in('abx','aby')and v<C.END and v+255>=C.START):
                rows['fixed'].append((bank,pc,op,mode,v))
            if op in(0x20,0x4c,0x6c):
                for delta,key in((8192,'C_alias'),(16384,'E_alias')):
                    if inside(v-delta):rows[key].append((bank,pc,op,v))
            if data[i+2]==C.BANK and inside(data[i]|data[i+1]<<8):rows['tagged'].append((bank,pc,data[i]|data[i+1]<<8))
        for i in range(8176):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and data[i+2:i+5]==bytes.fromhex('8d6c01')
               and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==C.BANK
               and inside(data[i+1]|data[i+6]<<8)):rows['canonical_far'].append((bank,0xa000+i,data[i+1]|data[i+6]<<8))
        if bank==95:rows['words']=[0xa000+i for i in range(8191)if inside(int.from_bytes(data[i:i+2],'little'))]
    pub=get(raw,79,0xa000,8192)
    for row in range(144):
        ix=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+ix]<<8
        if pub[0x1a33+ix]==C.BANK and inside(target):rows['public144'].append(row)
    chunks=Private.extract(raw)[0]
    rows['private4']=[(n,i)for n,chunk in enumerate(chunks)for i in range(len(chunk)-2)
        if chunk[i+2]==C.BANK and inside(chunk[i]|chunk[i+1]<<8)]
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for row in range(n):
            if raw[bo+row]&127==95 and raw[ho+row]&31 in(20,21):rows['RDA224'].append((kind,row))
    return rows

def qualify(raw,image=None):
    image=C.compose(raw)if image is None else bytes(image)
    assert image==C.compose(raw)
    rows=inventory(raw);bundle=T.W.Symbols.bundle();sources={}
    import compose_shared_parodius_music_v5_1204 as Music
    Storage=Music.Data.Storage
    def stream_view(bank,path):
        payload=(C.ROOT/path).read_bytes();expected=bytearray(payload);start=16+bank*8192
        for at,before,after in Storage.static_extents():
            lo=max(start,at);hi=min(start+8192,at+len(after))
            if lo<hi:
                assert expected[lo-start:hi-start]==before[lo-at:hi-at]
                expected[lo-start:hi-start]=after[lo-at:hi-at]
        sources[path]=H(payload)
        return bytes(expected)
    def source(path):
        text=(C.ROOT/path).read_text();sources[path]=H((C.ROOT/path).read_bytes());return text
    assert not any(rows[key]for key in('canonical_far','public144','private4','RDA224'))
    assert rows['near']==[(95,0xb494,0x4c,0xb4a1),(95,0xb4ca,0x4c,0xb4df),(95,0xb507,0x4c,0xb46d)]
    # Only the true pre-loop BEQ enters NoHead. Four raw relative patterns
    # start in an old operand; they are not unclassified branch heads.
    assert rows['relative']==[(0xb439,'BEQ',0xb468),(0xb45f,'BCS',0xb481),
        (0xb532,'BEQ',0xb4c4),(0xb54c,'BCS',0xb4fb),(0xb558,'BPL',0xb4df)]
    assert get(raw,95,0xb436,9)==bytes.fromhex('5cc9fff02d29f01869')
    assert get(raw,95,0xb45d,6)==bytes.fromhex('20a5b020f59e')
    assert get(raw,95,0xb52e,6)==bytes.fromhex('4c7fb5c9f090')
    assert get(raw,95,0xb54a,6)==bytes.fromhex('2081b0ad375c')
    assert get(raw,95,0xb556,6)==bytes.fromhex('b5a9108504ad')
    assert rows['indexed']==[(0xaec9,'LDX','abs',0xb48d),(0xaf09,'LDX','abs',0xb48d),
                              (0xb9e6,'LDX','abs',0xb4ad),(0xbe04,'LDX','abs',0xb4ad)]
    for pc,part in((0xaec7,'2046ae8db45f'),(0xaf07,'2020ae8db45f'),
                    (0xb9e4,'2082aeadb45f'),(0xbe02,'2082aeadb45f')):
        assert get(raw,95,pc,6)==bytes.fromhex(part)
    assert rows['fixed']==[(126,0xaeb4,0x0d,'abs',0xb506)]
    assert get(raw,126,0x8eb0,8)==bytes.fromhex('9d0b069d0d06b565')
    assert rows['tagged']==[(104,0xb367,0xb501),(109,0xb5e8,0xb4b2)]
    for bank,path in((104,'audio/full-roster/full-04.bin'),(109,'audio/full-roster/full-09.bin')):
        assert get(raw,bank,0xa000,8192)==stream_view(bank,path)
    # Numeric C addresses belong to their actual code/data window. There is
    # no claim that a raw near JMP establishes its own mapper bank.
    assets={40:'audio/expanded/playlist-01.bin',41:'audio/expanded/playlist-02.bin',
        55:'audio/expanded/playlist-10.bin',56:'audio/expanded/playlist-11.bin',57:'audio/expanded/playlist-12.bin',
        101:'audio/full-roster/full-01.bin',110:'audio/full-roster/full-0a.bin'}
    allowed={6,19,21,22,25,36,40,41,55,56,57,60,95,97,101,110,118}
    assert {r[0]for r in rows['C_alias']}==allowed
    for bank,path in assets.items():
        payload=stream_view(bank,path);length=0x174d if bank==57 else 8192
        assert get(raw,bank,0xa000,length)==payload[:length]
        assert all(pc-0xa000+3<=length for b,pc,op,target in rows['C_alias']if b==bank)
    from check_shared_ff_hot_draw_ingress_1203 import bytes_of_source,e_domain
    orbit=source('src/bill_flare_lifetime.inc').split('.segment "BILL_ORBIT_4"',1)[1].split('.popseg',1)[0]
    data=bytes_of_source(orbit);at=16+21*8192+(0xcf8a&8191)
    assert len(data)==4096 and raw[at:at+len(data)]==data
    assert all(at<=16+21*8192+(pc&8191)<at+len(data)for b,pc,op,target in rows['C_alias']if b==21)
    for bank,pc,part in((6,0xa446,'7db16c9dd47d'),(25,0xbb4b,'bdcf6c9dd47d'),
        (22,0xbc83,'c919d04cadd47f'),(60,0xa292,'fed96cbdd47d'),(95,0xa03b,'2920d0d4a9')):
        assert get(raw,bank,pc,len(bytes.fromhex(part)))==bytes.fromhex(part)
    source('src/remaining_weapons.s');source('src/advanced_bill.s') if (C.ROOT/'src/advanced_bill.s').exists()else source('src/bill_native_rare.s')
    # Bill's raw6C8ED4 is three low pointer bytes in its generated144-row
    # parallel array. Reproduce that exact table from its real source labels.
    bill=source('src/bill_metasprites.inc');line=bill.split('RgBILLLeftLo:',1)[1].splitlines()[1]
    names=re.findall(r'<(\w+)',line);assert len(names)==144
    lo=bytes(T.W.address(bundle,n)&255 for n in names)
    pc=T.W.address(bundle,'RgBILLLeftLo');assert pc==0xcbb0 and get(raw,19,pc,len(lo))==lo
    assert pc<=0xcc32<pc+len(lo)
    sophia=source('src/sophia_math.s');assert '.segment "XG_SOPHIA_GFX"'in sophia and 'jmp SquareBit'in sophia
    assert get(raw,36,0xd4b2,4)==bytes.fromhex('4c83d460')
    assert T.W.location(bundle,'SophiaRatioSelect')==16+36*8192+(0xd4b6&8191)
    rda=source('src/rogue_dawn_audio_reader_v6.s')
    assert '.segment "ROGUE_AUDIO_DRIVER_C97"'in rda and '$5116'not in rda
    assert T.W.location(bundle,'RdaUpperStart')==16+97*8192+0x480
    s2=source('src/smb2_roster_render.s');assert 'lda #80|$80\n sta CurrentBankC\n sta $5116'in s2
    assert get(raw,118,0xbfe4,6)==bytes.fromhex('201fb64cbbd4')
    assert T.W.location(bundle,'S2MenuNameC')==16+80*8192+(0xd4bb&8191)
    # Start from exact current V5 inverse; old source E publication is proved
    # by its retained byte-bound checker. The four new actual publishers are
    # all immediateAB/FF, and every old E alias remains unchanged.
    base=Music.inverse(raw);legacy=e_domain(base);new_publishers=[]
    mp=Music.V3.program()
    for key,bank in(('helpers',103),('universal',42)):
        program=mp[key];instructions=program['instructions']
        for i,row in enumerate(instructions):
            if row.get('operand')!=0x5117:continue
            prior=instructions[i-1];assert row['op']=='STA'and row['mode']=='abs'
            assert prior['op']=='LDA'and prior['mode']=='imm'and prior['operand']in(0xab,0xff)
            assert get(raw,bank,prior['pc'],5)==bytes((0xa9,prior['operand'],0x8d,0x17,0x51))
            new_publishers.append((bank,row['pc'],prior['operand']))
    assert len(new_publishers)==4 and {x[2]for x in new_publishers}=={0xab,0xff}
    assert C.inverse(image)==raw
    return dict(passed=True,scope='Initialized registered native/public/private/RDA source call paths; not arbitrary forged SFC/mapper/pointer or execution of data.',
        current_conservative_inventory=rows,sole_true_external_relative_entry=[0xb439,0xb468],
        all_full255_indexed_and_direct_reader_leads_are_operand_aliases=True,
        C_alias_domains={'6/25/60/22/95':'Bound actual native instruction operands/displacements',
          '19':'Exact generated144 low-pointer table bytes','21':'Exact4096B orbit data',
          '36':'Native code in its own C36 mapping','97':'Rogue C97 driver; virtual source readers remap only A',
          '118':'S2GraphicsBank establishesC80','other':'Exact immutable source music assets'},
        old_E_residency=legacy,new_E_publisher_constants=new_publishers,admitted_E_views=[43,119,120,125,127],
        changed_bank95_not_an_initialized_E_view=True,
        public144_private4_canonical_far_RDA_interiors=[],source_bindings=sources,
        raw_words_are_leads_not_an_indirect_pointer_absence_theorem=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--qualify',action='store_true');args=ap.parse_args()
    raw=C.ROM.read_bytes()
    if args.qualify:
        data=json.loads(Q.OUT.read_text());assert 'readers'not in data['stages']
        data['stages']['readers']=qualify(raw);Q.save(data)
    else:print('ROGUE_READER_LEADS '+json.dumps(inventory(raw),separators=(',',':')),flush=True)
