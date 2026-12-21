"""Move Karnov's hint to the equipment row; update both existing cookies."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_music_literal_batch_1221 as Batch
ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PARENT=Batch.CHILD
CHR=1048592
HINT=2093173
COOKIE=CHR+399*1024+0x1fe0
RESIDENT=0x3bad5
ROLES=((399,8),(1019,2),(1021,2),(407,5),(1023,1))
PACKET=bytes((32,35,12))+bytes((36,))*12+bytes((32,74,7,28,14,21,14,12,29,36,32,55,2,36,36,32,87,2,36,36,0))


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert len(PACKET)==36 and raw[HINT-16:HINT+20]==PACKET and raw.count(PACKET)==1
    assert HINT==CHR+1020*1024+101
    old=raw[COOKIE:COOKIE+16]
    assert len(old)==16 and raw[RESIDENT:RESIDENT+16]==old and raw.count(old)==2
    data=bytearray(raw);data[HINT]=0x30
    payload=b''.join(data[CHR+p*1024:CHR+(p+n)*1024]for p,n in ROLES)
    cookie=old[:4]+sha256(b'Karnov name-safe hint 1221\0'+payload).digest()[:12]
    assert cookie!=old
    spans=[(RESIDENT,old,cookie),(COOKIE,old,cookie),(HINT,b'\x4a',b'\x30')]
    image=bytearray(raw)
    for at,a,b in spans:
        assert image[at:at+len(a)]==a
        image[at:at+len(b)]=b
    allowed={i for at,a,_ in spans for i in range(at,at+len(a))}
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(raw,image)))
    return bytes(image),spans


def compose(raw):return plan(raw)[0]


def inverse(image,raw):
    expected,spans=plan(raw);assert image==expected
    restored=bytearray(image)
    for at,a,b in spans:
        assert restored[at:at+len(b)]==b
        restored[at:at+len(a)]=a
    assert bytes(restored)==raw
    return bytes(restored)


def main(out):
    current=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(current) in (Batch.PARENT,PARENT)
    parent=Batch.compose(current) if H(current)==Batch.PARENT else current
    image,spans=plan(parent)
    assert inverse(image,parent)==parent
    regions=[(0x2023,12),(0x2030,7),(0x2037,2),(0x2057,2)]
    assert all(a+n<=b or b+m<=a for j,(a,n)in enumerate(regions)for b,m in regions[j+1:])
    assert all(a+n<=0x2040 or a>=0x2052 for a,n in regions)
    q=dict(parent_SHA256=PARENT,candidate_SHA256=H(image),actual_installed_SHA256=H(current),
        pending_parent_is_private=H(current)!=PARENT,source_SHA256=H(Path(__file__).read_bytes()),
        restore_spans=[dict(file_start=at,before_hex=a.hex(),after_hex=b.hex())for at,a,b in spans],
        hint_PPU_before=0x204a,hint_PPU_after=0x2030,packet_regions_after=regions,
        canonical_name_PPU_half_open=[0x2040,0x2052],CHR_page=1020,WRAM2_address=0xcd65,
        preserved='All executable instructions, packet size/text/icons, body/font/music assets and all other bytes.',
        ownership='Existing Karnov combat packet data and two existing cache cookies; no new allocation or old composer replay.',
        changed_bytes=sum(a!=b for a,b in zip(parent,image)),native_qualified=False,installed=False,ROM_outputs=0)
    out.mkdir(parents=True,exist_ok=True);blob=(json.dumps(q,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(blob);(ROOT/'docs/qa/karnov-header-hint-source-1221.json').write_bytes(blob)
    print('KARNOV_HINT_SOURCE',q['candidate_SHA256'],q['changed_bytes'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);main(p.parse_args().output)
