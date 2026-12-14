"""Measure field-zero music coding with ADC #2 on the installed 52 streams."""
from pathlib import Path
import json
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PIN='874ba2268036e6ab17498ac765b84dcefde1d3f64b80f38508cc8c2a92058ac7'
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
OUT=ROOT/'build/music-bias-1213'

def optimal(data):
    # The earlier field-31 encoder has the same prices and chosen lengths.
    import study_music_storage_long_match_1204 as v1
    src,_=v1.repack(data)
    b=bytearray(src)
    i=0
    while i<len(src):
        flags=src[i]
        i+=1
        for j in range(8):
            if i>=len(src):break
            if not flags&(1<<j):
                i+=1
                continue
            count=src[i+1]>>3
            b[i+1]=(src[i+1]&7)|(((count+1)&31)<<3)
            i+=2
            if count==31:
                b[i]+=1
                i+=1
    return bytes(b)

def convert(src,n,bias,exact=True):
    output=bytearray()
    encoded=bytearray()
    i=0
    while len(output)<n:
        flags=src[i]
        encoded.append(flags)
        i+=1
        for j in range(8):
            if len(output)>=n:break
            if not flags&(1<<j):
                output.append(src[i])
                encoded.append(src[i])
                i+=1
                continue
            lo,hi=src[i:i+2]
            i+=2
            distance=1+lo+((hi&7)<<8)
            length=hi>>3
            if not length:
                length=src[i]
                i+=1
            length+=bias
            assert 3<=length<=255 and distance<=len(output)
            for _ in range(length):output.append(output[-distance])
            v=length-(5-bias)
            encoded.extend((lo,hi&7|((v if 1<=v<=31 else 0)<<3)))
            if not 1<=v<=31:encoded.append(v)
    assert len(output)==n and (not exact or i==len(src))
    return bytes(encoded),bytes(output)

def records(raw):
    assert H(raw)==PIN
    qa=ROOT/'docs/qa'
    old=json.loads((qa/'music-storage-capacity-next-v2-1204.json').read_bytes())['records']
    pack=json.loads((qa/'kirby-bank-lease-review-1211.json').read_bytes())['packing']
    desc=off(38,0xc0fc)
    assert raw[off(38,0xcb63):off(38,0xcb68)]==bytes.fromhex('18690385e2')
    roots={i:off(raw[desc+i],raw[desc+66+i]|raw[desc+132+i]<<8) for i in range(66)}
    assert roots[29]==roots[0] and roots[47]==roots[38]
    result=[]
    for item in pack['placements']:
        i=item['id']
        if i in (29,47):continue
        a,z=item['new_span']
        row=old[i]
        src=raw[a:z]
        assert roots[i]==a and H(src)==row['encoded_SHA256']==item['SHA256'],i
        blob,decoded=convert(src,row['decoded_bytes'],3)
        assert H(decoded)==row['decoded_SHA256']
        assert convert(blob,len(decoded),2)==(src,decoded)
        if len(blob)>len(src):
            blob=optimal(decoded)
            assert len(blob)<=len(src) and convert(blob,len(decoded),2)[1]==decoded
        result.append((i,a,z,blob,decoded))
    assert len(result)==52
    return result

def pack(raw):
    rows=records(raw)
    image=bytearray(raw)
    image[off(38,0xcb65)]=2
    cursor=423260
    roots={}
    for i,a,z,blob,decoded in sorted(rows,key=lambda r:r[1]):
        at=a
        if 423260<=a<472922:
            assert cursor<=a and z<=472922
            at=cursor
            cursor+=len(blob)
        assert at+len(blob)<=z
        image[at:at+len(blob)]=blob
        roots[i]=(at,blob,decoded)
        for slot in ([i,33] if i==12 else [i,37] if i==61 else [i]):
            p=off(38,0xc0fc)+slot
            assert off(raw[p],raw[p+66]+256*raw[p+132])==a
            image[p]=(at-16)//8192
            image[p+66]=(at-16)&255
            image[p+132]=0xa0|(((at-16)>>8)&31)
    assert cursor==off(57,0xb0a8)
    return bytes(image),roots

def cpu(image,roots):
    import check_shared_music_long_match_1204 as check
    for i,(a,blob,decoded) in roots.items():
        mem=check.Memory(image)
        c=check.NesMPU(memory=mem)
        check.seed(mem,(a-16)//8192,0xa000+((a-16)&8191),position=0x7400)
        mem[0xe1]=0
        for j,v in enumerate(decoded):
            mem.writes.clear()
            check.call(c,0xcaff,x=0x85,y=0x6a)
            assert c.a==v and (c.x,c.y)==(0x85,0x6a),(i,j,c.a,v)
        assert mem.reads==list(range(a,a+len(blob))) and not mem.bad_reads,i
    print('CPU all streams passed',len(roots),flush=True)

def main():
    raw=ROM.read_bytes()
    rows=records(raw)
    image,roots=pack(raw)
    print('Repacked',H(image),flush=True)
    cpu(image,roots)
    gaps=sorted((a+len(b),z)for i,a,z,b,_ in rows if a+len(b)<z)
    spans=[]
    for i,a,z,b,d in sorted(rows,key=lambda r:r[1]):
        if spans and a==spans[-1][1]:spans[-1][1]=z
        else:spans.append([a,z])
    print('streams',len(rows),'decoded',sum(len(t[-1])for t in rows),
          'saved',sum(z-a-len(b)for i,a,z,b,_ in rows),'gaps',len(gaps),'largest',max(z-a for a,z in gaps))
    print('contiguous',[(a,z,z-a)for a,z in spans if z-a>2000])
    OUT.mkdir(exist_ok=True,parents=True)
    report=dict(parent=PIN,candidate=H(image),scope='In-memory CPU and round trips. No ROM produced.',spans=spans,
                rows=[dict(id=i,start=a,end=z,bytes=len(b),saved=z-a-len(b),encoded=H(b),decoded=H(d))for i,a,z,b,d in rows])
    (OUT/'receipt.json').write_text(json.dumps(report)+'\n')

if __name__=='__main__':main()
