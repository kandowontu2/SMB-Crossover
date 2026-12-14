"""Indexed one or two bank music streams. Test pages are RAM-only fixtures."""
import json
from scatter_music_1214 import S,A,share,reader,PIN
OUT=S.ROOT/'build/indexed-loader-1214'
BASE=S.TAGS+(90,71)
EXTRA=tuple(range(0x61,0x6a))
FIXED=[(2,list(S.STARTS.items())),(1,[(421,416),(422,0),(423,0),(424,0)])]

def plan(src,extra):
    assert len(extra)<=len(EXTRA)
    entries=[]
    directory=[]
    starts={}
    for count,pages in FIXED+extra:
        assert count in (1,2) and pages
        key=(count,tuple(map(tuple,pages)))
        if key not in starts:
            starts[key]=len(entries)
            entries.extend(pages)
        directory.append(starts[key]|((count-1)<<7))
    assert len(entries)<=128
    text=reader(share(A.extend(src)),entries)
    before,tail=text.split('NewTag:')
    _,after=tail.split('ArthurEntry:')
    text=before+'NewTag:\n jmp Extended\nArthurEntry:'+after
    tags=','.join(map(str,BASE))
    assert text.count('Tags: .byte '+tags)==1
    text=text.replace('Tags: .byte '+tags,'Tags: .byte '+','.join(map(str,BASE+EXTRA[:len(extra)]))+
                      '\nStreamStart: .byte '+','.join(map(str,directory)))
    text=text.replace('Extended:\n pha','''Extended:
 pha
 tax
 lda StreamStart-6,x
 and #$7f
 sta Index''')
    text=text.replace(' sta Index\n sta $da26',' sta $da26')
    text=text.replace(' jsr Decode\n lda #6\n jsr Decode',''' jsr Decode
 pla
 pha
 tax
 lda StreamStart-6,x
 bpl Single
 lda #6
 jsr Decode
Single:''')
    assert text.count('Single:')==1 and text.count(' sta Index')==1
    return text

def assemble(extra):
    return S.assemble(extend=lambda src:plan(src,extra))

def machine(raw,obj):
    ext=obj['images']['EXT']
    hook=obj['images']['HOOK']
    data=bytearray(raw)
    data[S.EXT:S.EXT+512]=ext.ljust(512,b'\0')
    m=S.D.Bus(bytes(data),raw[S.CHR+743*1024:S.CHR+756*1024])
    list.__setitem__(m,slice(S.START,S.START+len(hook)),hook)
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    m.ram[5][:],m.ram[6][:]=S.originals(raw)
    return m,obj['symbols']['Route']

def run(pair,target):
    m,pc=pair
    m.ppu_reads=0
    m.ppu_pages.clear()
    c=S.D.NesMPU(memory=m,pc=pc)
    c.a=target
    c.sp=0xd7
    c.stPushWord(0x7aff)
    for _ in range(3000000):
        if c.pc==0x7b00:break
        c.step()
    assert c.pc==0x7b00 and c.sp==0xd7 and m.low==0 and m.c==4
    assert m[0xdff0]==(BASE+EXTRA)[target]
    return dict(target=target,cycles=c.processorCycles,reads=m.ppu_reads,pages=sorted(m.ppu_pages),
                banks=[S.H(bytes(b)) for b in m.ram])

def fixture(raw):
    import random
    data=bytearray(raw)
    extra=[]
    expected={}
    # No input art pages are granted. Use scratch bytes only in this simulation.
    for i in range(9):
        pages=[(128+4*i+j,(i+j)*32) for j in range(4)]
        count=1+i%2
        extra.append((count,pages))
        gen=random.Random(100+i)
        banks=[gen.randbytes(2160).ljust(8192,bytes([i]))]
        if count==2:banks.append(gen.randbytes(128).ljust(8192,bytes([i+1])))
        payload=b''.join(S.encode(b) for b in banks)
        expected[8+i]=[S.H(b) for b in banks]
        for p,offset in pages:
            pos=S.CHR+p*1024+offset
            chunk,payload=payload[:1024-offset],payload[1024-offset:]
            data[pos:pos+len(chunk)]=chunk
        assert not payload,i
    return bytes(data),extra,expected

def test(raw):
    assert S.H(raw)==PIN
    data,extra,expected=fixture(raw)
    obj=assemble(extra)
    orig=S.assemble(extend=A.extend)
    for key,pos in [('HOOK',S.M.off(14,S.START)),('EXT',S.EXT)]:
        old=orig['images'][key]
        assert raw[pos:pos+len(old)]==old
    ref=machine(raw,orig)
    candidate=machine(data,obj)
    rows=[]
    for target in (6,7,1,2,3,4,5,0,8,9,10,11,12,13,14,15,16,6,7,0):
        before=[S.H(bytes(b)) for b in candidate[0].ram]
        row=run(candidate,target)
        banks=row.pop('banks')
        for i in (0,1,2,3,7):assert banks[i]==before[i]
        if target<8:
            baseline=run(ref,target)
            assert banks[5]==baseline['banks'][5]
            assert banks[6]==(before[6] if target in (2,7) else baseline['banks'][6])
            assert row['pages']==baseline['pages']
            row['cycle_delta']=row['cycles']-baseline['cycles']
        else:
            values=expected[target]
            assert banks[5:7]==(values if len(values)==2 else values+[before[6]])
            assert set(row['pages'])<={493}|{p for p,_ in extra[target-8][1]}
        rows.append(row)
    return dict(parent=PIN,scope='CPU cold-load only. Nine synthetic streams in memory. No CHR allocation, browser, gameplay routing or playback.',
                sizes={k:len(v) for k,v in obj['images'].items()},rows=rows)
if __name__=='__main__':
    report=test(S.ROM.read_bytes())
    print(report['sizes'])
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
