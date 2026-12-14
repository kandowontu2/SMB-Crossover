"""Consolidate the three initialized Metroid score views into physical A17.

build(raw)->bytes and plan(raw) are pure in-memory APIs. Logical bank IDs
15/16/17 and their restart semantics remain untouched. This component does
not erase the newly unused A15/A16 upper halves or write a ROM.
"""
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='628ad089935a946cec4f77a37324abff123339550868633cc01c9919da13124b'
H=lambda value:sha256(value).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
E_BANKS=(43,109,110,119,120,125,127)
MAP_PC=0xe924
OLD_MAP=bytes.fromhex('adf66b0980')
NEW_MAP=bytes.fromhex('a9910900ea') # Same5B/6cycles; exact old finalNZCV.
ADMITTED={15:(1,2,7,8,9),16:(4,),17:(3,)}
SCORES=((15,7,0xa000,555),(16,4,0xa300,395))
FREED=((15,0xb000,0xc000),(16,0xb000,0xc000))


def bank(raw,physical):return raw[off(physical,0xa000):off(physical,0xa000)+8192]


def header(data,index):
    pc=0xbd31+data[0x1bfa+index]
    return pc,data[pc-0xa000:pc-0xa000+13]


def merged_bank(raw):
    sources={number:bank(raw,number)for number in (15,16,17)}
    assert H(sources[17])=='004303db7eee58da524a3e2ed5902c34c6aeee4abf4dacbbb707c3c1c78613ff'
    for start,stop in ((0xb200,0xbd31),(0xbe77,0xbf56)):
        assert len({data[start-0xa000:stop-0xa000]for data in sources.values()})==1
    result=bytearray(sources[17])
    for physical,index,dest,count in SCORES:
        data=sources[physical]
        result[dest-0xa000:dest-0xa000+count]=data[0x1000:0x1000+count]
        _,original=header(data,index);pc,_=header(result,index);row=bytearray(original)
        for at in (5,7,9,11):
            pointer=int.from_bytes(row[at:at+2],'little')
            if pointer:
                assert 0xb000<=pointer and pointer+255<0xb000+count
                row[at:at+2]=(dest+pointer-0xb000).to_bytes(2,'little')
        result[pc-0xa000:pc-0xa000+13]=row
    return bytes(result)


def view_proof(raw,merged):
    """Every channel byte offset in every admitted original header."""
    cases=0;roots=[]
    for physical,indices in ADMITTED.items():
        data=bank(raw,physical)
        for index in indices:
            _,before=header(data,index);_,after=header(merged,index)
            assert before[:5]==after[:5]
            for at in (5,7,9,11):
                p=int.from_bytes(before[at:at+2],'little');q=int.from_bytes(after[at:at+2],'little')
                assert bool(p)==bool(q)
                if p:
                    for y in range(256):
                        assert data[p+y-0xa000]==merged[q+y-0xa000],(physical,index,at,y)
                        cases+=1
            roots.append((physical,index))
    return dict(channel_byte_cases=cases,all256_Y=True,headers=roots,
        native_code_SFX_tables_volume_and_note_tables_literal=True)


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    merged=merged_bank(raw);view_proof(raw,merged);rows=[]
    def add(physical,pc,after,role):
        at=off(physical,pc);after=bytes(after);before=raw[at:at+len(after)]
        rows.append(dict(bank=physical,CPU=pc,offset=at,before=before,after=after,role=role))
    for _,index,pc,n in SCORES:
        add(17,pc,merged[pc-0xa000:pc-0xa000+n],f'Header{index} source view, all256Y and original page-cross timing')
    for index in (4,7):
        pc,row=header(merged,index);add(17,pc,row,f'Merged native header{index}')
    for physical in E_BANKS:
        assert raw[off(physical,MAP_PC):off(physical,MAP_PC)+5]==OLD_MAP
        add(physical,MAP_PC,NEW_MAP,'PhysicalA17 publication; retain logical bank/current IDs')
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def build(raw):
    raw=bytes(raw);result=bytearray(raw)
    for row in plan(raw):result[row['offset']:row['offset']+len(row['after'])]=row['after']
    return bytes(result)


def inverse(image):
    """Exact standalone inverse; preimages live in the retained linked source."""
    from check_metroid_reclaim_1213 import W
    frozen=W.Symbols.bundle()['raw'];result=bytearray(image)
    for pc,n in ((0xa000,555),(0xa300,395),(0xbd4b,13),(0xbdb3,13)):
        at=off(17,pc);result[at:at+n]=frozen[at:at+n]
    for physical in E_BANKS:
        at=off(physical,MAP_PC);assert result[at:at+5]==NEW_MAP
        result[at:at+5]=OLD_MAP
    restored=bytes(result);assert H(restored)==PARENT and build(restored)==bytes(image)
    return restored
