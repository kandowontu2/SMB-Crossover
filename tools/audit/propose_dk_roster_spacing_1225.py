"""Source-only roster spacing in the exact existing 440-byte menu stream.

Pure parsers/encoders and in-memory byte comparisons only. No CPU, Mesen,
ROM output, artwork change, new storage allocation or runtime qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
KEY='DK_roster_spacing_source_1225'
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
STREAM_AT=off(66,0xae1b)
CAPACITY=440
LOW_AT=off(124,0xa060)
STREAM_SHA='eb0cda481745918384fb02da08694e794d2a06feb5170ba54f104acccbdf7627'
NT_SHA='44828d8deb3b807cc081fd8a4b554bde9aab5f9093ced8da5918b068533c0abf'


def decode(blob):
    out=bytearray();i=0
    while True:
        token=blob[i];i+=1
        if token==0:break
        if token&128:
            n=token&127;assert n
            out.extend(blob[i:i+n]);i+=n
        else:
            out.extend([blob[i]]*token);i+=1
        assert len(out)<=1024
    assert len(out)==1024
    return bytes(out),i


def encode_minimum(data):
    """Exact shortest stream for this unchanged literal/repeat grammar."""
    n=len(data);cost=[10**9]*(n+1);choice=[None]*n;cost[n]=1
    for i in range(n-1,-1,-1):
        options=[]
        for count in range(1,min(127,n-i)+1):
            options.append((1+count+cost[i+count],1,-count,'literal'))
        run=1
        while run<min(127,n-i)and data[i+run]==data[i]:run+=1
        for count in range(1,run+1):
            options.append((2+cost[i+count],0,-count,'repeat'))
        best=min(options);cost[i]=best[0];choice[i]=(best[3],-best[2])
    out=bytearray();i=0;tokens=[]
    while i<n:
        kind,count=choice[i]
        if kind=='repeat':out.extend((count,data[i]))
        else:out.append(128|count);out.extend(data[i:i+count])
        tokens.append((kind,count));i+=count
    out.append(0);assert len(out)==cost[0]and decode(out)==(bytes(data),len(out))
    return bytes(out),tokens


def attr(nt,row,col):
    b=nt[960+(row//4)*8+col//4]
    return(b>>(((row%4)//2)*4+((col%4)//2)*2))&3


def cursor_rows(raw,nt):
    lows=raw[LOW_AT:LOW_AT+33]
    # Actual helper derives the high byte from Y and preserves its caller P.
    assert raw[off(124,0xa091):off(124,0xa0a0)]==bytes.fromhex('08984a4a4a1869014a092028090060')
    out=[]
    for slot,lo in enumerate(lows):
        hi=0x20|((slot//8+1)//2);address=hi*256+lo;index=address-0x2000
        assert 0<=index<960
        out.append(dict(slot=slot,address=f'{address:04X}',tile=nt[index],row=index//32,col=index%32))
    return out


def records(raw):
    assert H(raw)==PIN
    before=raw[STREAM_AT:STREAM_AT+CAPACITY]
    assert H(before)==STREAM_SHA
    old,consumed=decode(before);assert consumed==440 and H(old)==NT_SHA
    assert raw[off(66,0xafd3):off(66,0xafec)]==bytes.fromhex('0878ad0220a9208d0620a9008d0620a91b8503a9ae8504a000')
    assert raw[off(66,0xb020):off(66,0xb02e)]==bytes.fromhex('a9b08504a0a4a20028a9004cb9a5')
    assert raw[off(124,0xaca5):off(124,0xaccf)]==bytes.fromhex('48ac0973b960a0aeae049db0042091a09daf04a9019db104689db2048a186904aa8eae04a9009daf0460')
    new=bytearray(old);allowed=set();moves=[]
    for slot in range(28,32):
        col=4+(slot%8)*3;top=4+(slot//8)*4
        assert(top,col)==(16,16+(slot-28)*3)
        for row in range(top,top+3):
            assert old[row*32+col+2]==36
            for x in range(3):new[row*32+col+x]=36;allowed.add(row*32+col+x)
            for x in range(2):
                assert attr(old,row,col+x)==attr(old,row,col+x+1)
                new[row*32+col+x+1]=old[row*32+col+x]
        moves.append(dict(slot=slot,old_top=top,old_left=col,new_top=top,new_left=col+1,
            old_pixel_left=col*8,new_pixel_left=(col+1)*8,translation_pixels=8,width_tiles=2,height_tiles=3))
    assert new[960:]==old[960:]
    assert all(i in allowed for i,(a,b)in enumerate(zip(old,new))if a!=b)
    assert all(new[y*32+x]==old[y*32+x]for y in range(16,19)for x in range(13,16))
    stream,tokens=encode_minimum(new)
    result=dict(parent_SHA256=PIN,source_SHA256=H(Path(__file__).read_bytes()),source_only=True,CPU=False,Mesen=False,
        ROM_files=0,new_allocation=False,installed=False,qualified=False,passed=False,
        current_stream=dict(physical_PRG=66,start='AE1B',end_exclusive='AFD3',bytes=440,SHA256=H(before),decoded_SHA256=H(old)),
        minimum_stream_bytes=len(stream),capacity=440,moves=moves,old_cursor_cells=cursor_rows(raw,old),
        old_cursor_collision=[r for r in cursor_rows(raw,old)if r['tile']!=36],
        source_reader_contract='A66:AFD3 initializes03/04=AE1B, unchanged literal/repeat reader ends on0; B020 resetsR1/Y/X before native return. Source-only timing/caller qualification remains open.',
        cursor_reader_contract='A124:ACA5 NrQueueCursor reads A060,Y; A091 high-byte helper and 33rd low-byte alias stay literal. Source only X5MenuCursorLo references are NrQueueCursor and the compiled-out original QueueCursor body.',
        source_bindings={p:H((ROOT/p).read_bytes())for p in('src/new_roster_dispatch.s','src/character_select.s','tools/audit/prepare_roster_visual_fixes_1030_v1.py')})
    if len(stream)>440:
        result['blocker']='Exact shortest legal stream exceeds the existing440-byte source envelope.'
        return [],result
    out=bytearray(raw);out[STREAM_AT:STREAM_AT+440]=stream.ljust(440,b'\0')
    old_lows=raw[LOW_AT+28:LOW_AT+32];assert old_lows==bytes.fromhex('2f323538')
    new_lows=bytes(v+1 for v in old_lows);out[LOW_AT+28:LOW_AT+32]=new_lows
    cursors=cursor_rows(out,new);assert all(r['tile']==36 for r in cursors)
    rows=[dict(offset=STREAM_AT,before=before,after=stream.ljust(440,b'\0'),role='Existing440B menu stream'),
        dict(offset=LOW_AT+28,before=old_lows,after=new_lows,role='Existing slot28..31 cursor lows')]
    allowed_rom={i for row in rows for i in range(row['offset'],row['offset']+len(row['before']))}
    assert all(i in allowed_rom for i,(a,b)in enumerate(zip(raw,out))if a!=b)
    assert bytes(out[:16])==raw[:16]and bytes(out[1048592:])==raw[1048592:]
    inverse=bytearray(out)
    for row in reversed(rows):
        at=row['offset'];assert inverse[at:at+len(row['after'])]==row['after'];inverse[at:at+len(row['before'])]=row['before']
    assert inverse==raw and decode(out[STREAM_AT:STREAM_AT+440])[0]==bytes(new)
    result.update(passed=True,candidate_SHA256=H(out),exact_inverse_SHA256=H(inverse),
        new_stream_SHA256=H(stream),padded_source_SHA256=H(out[STREAM_AT:STREAM_AT+440]),new_NT_SHA256=H(new),
        new_cursor_cells=cursors,all33_cursor_cells_blank=True,attributes_literal=True,all_CHR_literal=True,header_literal=True,
        DK24px_tiles_literal=True,foreign_NT_bytes_literal=True,initializer_code_literal=True,low_helper_and_alias_literal=True,
        low_table_change=dict(physical_PRG=124,start='A07C',end_exclusive='A080',before=old_lows.hex(),after=new_lows.hex()),
        page_inventories={name:dict(pages=[lo,hi],SHA256=H(raw[1048592+lo*1024:1048592+hi*1024]))for name,lo,hi in(
            ('gray_roster',4,8),('selected_previews',700,704),('DK_body',820,824))},
        token_counts={kind:sum(k==kind for k,n in tokens)for kind in('repeat','literal')},
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in rows],
        remaining=['Root review source proposal and exact current readers','Actual initializer/caller/IRQ/NMI and complete navigation lifecycle','Root native display and installation qualification'])
    return rows,result


def save(path,value):
    old=path.read_bytes();text=old.decode();end=text.rfind('}')
    assert KEY not in json.loads(old)
    suffix=(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(value,separators=(',',':'))
    new=text[:end]+suffix+text[end:]
    assert new[:end]==text[:end]and new[end+len(suffix):]==text[end:]
    temp=path.with_name('receipt.dk-spacing.tmp');temp.write_bytes(new.encode('utf-8'))
    assert path.read_bytes()==old;temp.replace(path)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    _,result=records(raw);save(a.output/'receipt.json',result)
    print('DK_ROSTER_SPACING',result['passed'],result['minimum_stream_bytes'],result.get('candidate_SHA256'),H(json.dumps(result,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
