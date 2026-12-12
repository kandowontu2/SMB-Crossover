"""Private cold-cache composition; physical art retirement is not yet admitted."""
from pathlib import Path
from functools import lru_cache
import json
import component_sunny_rom_boot_1212 as RomBoot
import component_sunny_host_1212 as Host
import run_sunny_archive_bootstrap_1212 as NativeArchive

ROOT,H=RomBoot.ROOT,RomBoot.H
ROM=RomBoot.Compact.ROM
PARENT=RomBoot.Compact.PIN
OUT=ROOT/'build/sunny-cache-1212/receipt.json'
off=lambda bank,pc:16+bank*8192+(pc&8191)


@lru_cache(None)
def archive():
    n=NativeArchive.N;source,*_=n.inputs();p=NativeArchive.Raw.Public.component();host=Host.component()
    decoder,s=NativeArchive.Boot.build_decoder_image();rows=[];payload=bytearray()
    images=[(p['slots'][k][0],bytes(v),k)for k,v in p['images'].items()]
    images.append((Host.HOST_ORIGIN,host['image'],'SY_HOST'))
    for address,blob,name in images:
        packed=NativeArchive.Boot.codec.encode(blob);payload.extend(packed)
        rows.append(dict(address=address,raw_bytes=len(blob),packed_bytes=len(packed),tag=0,name=name,SHA256=H(blob)))
    for bank,tag in((12,5),(11,6)):
        blob=NativeArchive.Boot.codec.prg_bank(source,bank);packed=NativeArchive.Boot.codec.encode(blob);payload.extend(packed)
        rows.append(dict(address=0xa000,raw_bytes=8192,packed_bytes=len(packed),tag=tag,name=f'SCORE_{bank}',SHA256=H(blob)))
    # The frozen diagnostic supplies the exact tested streaming reader.
    templates=[v for v in NativeArchive.archive.__code__.co_consts if isinstance(v,str)and v.startswith('\n.segment "SY_COLD"')]
    assert len(templates)==1;text=templates[0]
    assert text.count('cmp #42\n')==1;text=text.replace('cmp #42\n',f'cmp #{len(rows)*7}\n',1)
    needle='lda #$be\nsta $5115\n';assert text.count(needle)==1
    text=text.replace(needle,'''lda #$53
sta $dff0
lda #$59
sta $dff1
lda #6
sta $dff2
lda #1
sta $dff3
'''+needle,1)
    for r in rows:
        values=(r['address']&255,r['address']>>8,r['raw_bytes']&255,r['raw_bytes']>>8,r['packed_bytes']&255,r['packed_bytes']>>8,r['tag'])
        text+='.byte '+','.join(map(str,values))+'\n'
    constants=dict(s,SyNextPage=744)
    a=n.Mixer.Joint.Kirby.V1.assemble(n.Mixer.Joint.declarations(constants)+text,{'SY_COLD':(0xd900,768)})
    bootstrap=bytearray(1024);bootstrap[:len(decoder)]=decoder;bootstrap[256:256+len(a['images']['SY_COLD'])]=a['images']['SY_COLD']
    packed=bytes(bootstrap)+bytes(payload);assert len(packed)<=13*1024
    return dict(data=packed,rows=rows,code_bytes=len(decoder)+len(a['images']['SY_COLD']),kernel=a,
        source=p,host=host,decoder=s,source_ROM_SHA256=H(source))


@lru_cache(None)
def records():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    p=RomBoot.program();compact=RomBoot.Compact.program();a=archive();rows=[]
    def put(at,before,after,role,bank=None,pc=None):
        assert raw[at:at+len(before)]==before and len(before)==len(after)
        rows.append(dict(offset=at,before=bytes(before),after=bytes(after),role=role,bank=bank,PC=pc))
    put(10,b'\x09',b'\x0a','64KiB WRAM header')
    begin=RomBoot.Compact.START;end=RomBoot.Compact.END
    blob=compact['images']['LOCAL']+p['images']['SY_ROM_BOOT']
    assert begin+len(compact['images']['LOCAL'])==RomBoot.START
    blob=blob.ljust(end-begin,b'\xea')
    put(off(62,begin),compact['before'],blob,'Size-only wide publisher and cold Sunny bootstrap',62,begin)
    # Keep the current Quick boot/fresh-game constructor and all of its clears.
    # Only its inner SunnyGlobalInit call changes; the replacement returns the
    # same Sunny output ABI and skips all PPU work on an authenticated warm cache.
    at=off(70,0xa91f);expected=bytes.fromhex('8d6a01a90b8d6c01a9b28d6d01a9d1205a01')
    assert raw[at:at+len(expected)]==expected
    for relative,value in((4,RomBoot.START&255),(9,RomBoot.START>>8),(14,0xbe)):
        put(at+relative,raw[at+relative:at+relative+1],bytes([value]),'Inner Sunny constructor target',70,0xa91f+relative)
    at=1048592+743*1024;data=a['data']
    put(at,raw[at:at+len(data)],data,'Provisional Celeste tail archive; lease pending')
    rows.sort(key=lambda r:r['offset'])
    assert all(x['offset']+len(x['before'])<=y['offset']for x,y in zip(rows,rows[1:]))
    return tuple(rows)


def apply(raw,reverse=False):
    result=bytearray(raw)
    for r in records():
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert result[at:at+len(before)]==before
        result[at:at+len(after)]=after
    return bytes(result)


def compose(raw):assert H(raw)==PARENT;return apply(raw)
def inverse(image):
    raw=apply(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw


def main():
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    a=archive();q=dict(passed=True,private=True,installed=False,ROM_files=0,allocation_granted=False,
        parent_SHA256=PARENT,candidate_SHA256=H(image),archive_bytes=len(a['data']),archive_SHA256=H(a['data']),
        rows=a['rows'],bootstrap_total_code_bytes=a['code_bytes'],ROM_boot_bytes=len(RomBoot.program()['images']['SY_ROM_BOOT']),
        journal=[dict(role=r['role'],bank=r['bank'],PC=r['PC'],offset=r['offset'],bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in records()],
        bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(RomBoot,Host,NativeArchive,NativeArchive.Boot)},
        source_SHA256=H(Path(__file__).read_bytes()),
        scope='Memory-only boot/cache candidate. Keeps Quick constructor, originalSunnyInit ABI, six complete sourcecues and newC4host221B. No playback ingress, physicalCHRlease, IRQ or native qualification; no installed changes.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Sunny cache candidate',H(image),len(a['data']))


if __name__=='__main__':main()
