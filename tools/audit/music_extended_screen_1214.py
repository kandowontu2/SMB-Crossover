"""Static graphics bounds and in-memory cold load test. No live allocation."""
import json
import random
import re
from screen_music_suffixes_1214 import S, source, record
from pack_music_suffixes_1214 import place, I

def screen(raw, max_start=896):
    ff=source('final_fantasy_art.inc')
    art=(S.ROOT/'chr/characters/final-fantasy.chr').read_bytes()
    prg=raw[16:S.CHR]
    records={int(i):record(ff,'FfRecord'+i) for i in re.findall(r'^FfRecord(\d+):',ff,re.M)}
    if set(records)!=set(range(80)):
        raise ValueError('Review changed FF record set')
    rows={}
    for page in range(32):
        body=art[page*1024:(page+1)*1024]
        start=(len(body.rstrip(b'\0'))+31)//32*32
        if start>max_start or page==31:
            continue
        at=S.CHR+(756+page)*1024
        if len(body)!=1024 or raw[at:at+1024]!=body:
            raise ValueError(page)
        owners=[i for i,b in records.items() if b[0]&31==page]
        if not owners or any(records[i][0]!=128+page for i in owners):
            continue
        tiles=set()
        for i in owners:
            b=records[i]
            if b not in prg:
                raise ValueError(i)
            cursor=2
            for _ in range(b[1]):
                end=cursor+1+2*b[cursor]
                tiles.update(t&31 for t in b[cursor+1:end:2])
                cursor=end
            if cursor!=len(b):
                raise ValueError(i)
        limit=max(start,32*(max(tiles)+1))
        if limit<1024:
            rows[756+page]=dict(owners=owners,offset=limit,size=1024-limit,art=S.H(body))
    return rows

def shared(raw):
    text=source('parodius_art.inc')
    art=(S.ROOT/'chr/characters/parodius.chr').read_bytes()
    prg=raw[16:S.CHR]
    rows={}
    for v,page in enumerate((835,850,859),1):
        labels=set(re.findall(r'^(PnRecordV'+str(v)+r'N\w+):',text,re.M))
        body=raw[S.CHR+1024*page:S.CHR+1024*(page+1)]
        copies=[i for i in range(len(art)//1024) if body==art[1024*i:1024*(i+1)]]
        tiles=set()
        missing=[]
        for name in sorted(labels):
            b=record(text,name)
            if len(b)!=1+b[0] or b[0]%4 or b not in prg:
                missing.append(name)
            tiles.update(x&62 for x in b[1::4] if (x>>6)+4*(x&1)==7)
        if missing or len(labels)!=(79,81,72)[v-1] or copies!=list(range((3,67,131)[v-1],(36,80,148)[v-1],4)):
            raise ValueError((page,missing,copies))
        limit=max((max(tiles)+2)*16,(len(body.rstrip(b'\0'))+31)//32*32)
        rows[page]=dict(records=len(labels),copies=copies,offset=limit,size=1024-limit,art=S.H(body))
    return rows


def main():
    raw=S.ROM.read_bytes()
    if S.H(raw)!='6074f145eb60d3b1b4de25dc04e5da471e9607044dc4a77ad5710a28d1d6476f':
        raise ValueError('Recheck source cartridge')
    rows=screen(raw)|shared(raw)
    old=json.loads((S.ROOT/'docs/qa/music-packing-screened-1214.json').read_bytes())
    pages=[(p,v['offset']) for p,v in rows.items()]+list(map(tuple,old['pages']))
    capacity=sum(1024-start for _,start in pages)
    gen=random.Random(1214)
    banks=[gen.randbytes(3500).ljust(8192,bytes([i])) for i in range(2)]
    payload=b''.join(S.encode(b) for b in banks)
    if len(payload)<=capacity-1024+pages[-1][1]:
        raise ValueError(len(payload))
    fixture=place(raw,pages,payload)
    result=I.run(I.machine(fixture,I.assemble([(2,pages)])),8)
    if result['banks'][5:7]!=list(map(S.H,banks)) or set(result['pages'])!={493,*rows,*(p for p,_ in old['pages'])}:
        raise ValueError('Cold loader mismatch')
    report=dict(parent=S.H(raw),additional=rows,capacity=capacity,compressed=len(payload),
                cycles=result['cycles'],scope='Static records and synthetic cold load only. Pending runtime PPU checks.')
    out=S.ROOT/'build/music-extended-screen-1214/proof.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(capacity,len(payload),result['cycles'])


if __name__=='__main__':
    main()
