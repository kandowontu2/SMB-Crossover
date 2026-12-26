"""Two local EB8C source proposals; no C108/source-packet/extra allocation.

Fund a real OAM refresh by using the existing resident CHR bridge; force
the existing Celeste enter path before title/menu palette construction.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import probe_bgm_avatar_lifecycle_1225 as Observe
import qualify_music_c108_nonadmitted_1225 as Store

ROOT,H,PIN=Observe.ROOT,Observe.H,Observe.PIN
KEY='BGM_OAM_and_Celeste_colors_layout_1225'
off=lambda b,p:16+b*8192+(p&8191)
OLD_PUBLISH=''' lda $0146
 pha
 lda #0
 sta $0146
 sta $016a
 lda #$3d
 sta $016c
 lda #$a0
 sta $016d
 lda #$be
 jsr $015a
 pla
 sta $0146
'''
NEW_PUBLISH=''' lda $0146
 pha
 lda #1
 sta $0146
 jsr $8092
 pla
 sta $0146
'''
DMA=''' lda #0
 sta $2003
 lda #2
 sta $4014
'''
COLORS_PC=0xbd10
COLORS_BEFORE=bytes.fromhex('209abb4c35bf')+bytes([234])*15
COLORS_AFTER=bytes.fromhex('ad7107d005a9008dfd5f209abb4c35bf')+bytes([234])*5


def replace(source,a,b):
    assert source.count(a)==1,a
    return source.replace(a,b,1)


def program(raw):
    assert H(raw)==PIN
    labels,binding=Observe.music_labels(raw)
    seal=json.loads((ROOT/'docs/qa/lives-music-nightly-qualification-1225.json').read_bytes())
    before=bytearray(raw)
    for r in seal['record_spans']:
        at=r['offset'];before[at:at+len(bytes.fromhex(r['before_hex']))]=bytes.fromhex(r['before_hex'])
    normalized=Observe.Pin.normalize(bytes(before))
    with patch.object(Observe.Pin,'read',return_value=(normalized,H(raw))):p=Observe.Joined.F.program()
    source=replace(p['source'],OLD_PUBLISH,NEW_PUBLISH)
    source=replace(source,' lda $077a\n sta $2001\n lda $0779\n sta $2000\nRestore:',DMA+' lda $077a\n sta $2001\n lda $0779\n sta $2000\n .byte 234,234,234,234,234\nRestore:')
    asm=Observe.Joined.F.B.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    obj=asm(source,p['layout']);old,new=p['obj']['images']['LOAD'],obj['images']['LOAD']
    assert len(old)==len(new)==250
    assert all(obj['images'][k]==v for k,v in p['obj']['images'].items()if k!='LOAD')
    assert all(obj['symbols'][k]==p['obj']['symbols'][k]for k in ('Browser','Game','LoadIfNeeded','Cold','Restore','Tags','More','PageOne','PageMeta'))
    assert raw[off(14,0xa3e5):off(14,0xa3e5)+250]==old
    assert raw[off(81,COLORS_PC):off(81,COLORS_PC)+21]==COLORS_BEFORE
    assert len(COLORS_AFTER)==21
    assert raw[off(126,0x8092):off(126,0x80af)]==bytes.fromhex('ad4601d0034c2781ad450148a9be8d1551203da0aa688d15518a4c2281')
    assert raw[off(126,0x8122):off(126,0x8128)]==bytes.fromhex('a2008e460160')
    records=[dict(offset=off(14,0xa3e5),before=old,after=new,role='Existing250B Load function; residentCHR bridge funds OAMADDR0/DMA2'),
        dict(offset=off(81,COLORS_PC),before=COLORS_BEFORE,after=COLORS_AFTER,role='Existing21B CelesteColors entry; initialize title/menu borrowed owner before palette')]
    return dict(parent=p,obj=obj,source=source,records=records,binding=binding,
        sizes=dict(p['sizes']),Cold=labels['Cold'],Restore=labels['Restore'])


def apply(raw,records,reverse=False):
    out=bytearray(raw)
    for r in records:
        a,b=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert len(a)==len(b)and out[at:at+len(a)]==a
        out[at:at+len(a)]=b
    return bytes(out)


def records(raw):return program(raw)['records']
def compose(raw):return apply(raw,records(raw))


def inverse(image):
    source=bytearray(image)
    # Reconstruct only the exact two authored preimages, then require EB8C.
    source[off(81,COLORS_PC):off(81,COLORS_PC)+21]=COLORS_BEFORE
    seal=json.loads((ROOT/'docs/qa/lives-music-nightly-qualification-1225.json').read_bytes())
    # Current EB8C remains the immutable local basis; do not replay a parent.
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    source[off(14,0xa3e5):off(14,0xa3e5)+250]=raw[off(14,0xa3e5):off(14,0xa3e5)+250]
    source=bytes(source);assert H(source)==PIN
    p=program(source);assert apply(source,p['records'])==image and apply(image,p['records'],True)==source
    return source


def main(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();p=program(raw);image=apply(raw,p['records'])
    assert inverse(image)==raw and raw[1048592:]==image[1048592:]
    q=dict(passed=True,source_only=True,layout_only=True,CPU_executed=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),binding=p['binding'],
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),source_packet_and_C108_literal=True,
        publisher_bytes=[31,16],OAM_refresh_bytes=10,reserved_NOPs=5,LOAD_bytes=250,
        CelesteColors_bytes=21,CelesteColors_code_bytes=16,CelesteColors_reserved_EAs=5,
        labels={k:p['obj']['symbols'][k]for k in ('LoadIfNeeded','Cold','Restore','Vblank','Tags','More')},
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in p['records']],
        publisher_contract='ForceReload1 solely whileHWNMIoff; exact8092 bridge mapsA62 without foregroundSMC, publishes same current12 windows, restoresphysicalCurrentA, clearsReload, then restore savedReload. PublicAXYP restored by original outer stack. RemovedFarCallSMC residue requires first-use proof in actual callers.',
        OAM_contract='After original fresh-vblank wait and scroll writes, actual0→2003 and2→4014 restore the native foreground OAM image before original077A→2001. No controller reads. Native DMA/raster timing remains root-owned.',
        colors_contract='OnlyMode0 invalidatesCmActive before originalEnsure. CmEnter clears the already borrowed5C arena and startsDashStock1; Mode1 takes originalEnsure path. No shared context/no-variant-sentinel edit.',
        pending=['Finite Colors ABI and allCold/warm loader public state/SMC first-use qualification.','Root native first-enable DMA chronology, portrait transitions, and normal menu/gameplay controls.'])
    with patch.object(Store,'KEY',KEY):Store.save(output/'receipt.json',q)
    print('BGM_REPAIR_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
