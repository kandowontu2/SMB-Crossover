"""Standalone funded Cold OAM refresh; all palette/C108/source bytes literal."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import study_bgm_oam_and_celeste_colors_1225 as Prior

ROOT,H,PIN,KEY=Prior.ROOT,Prior.H,Prior.PIN,'BGM_cold_OAM_layout_1225'
off=Prior.off
LOAD_PC=0xa3e5
LOAD_BEFORE=bytes.fromhex('0878488a489848ada17d48a90420c280adf1dfc959d077adf2dfc90bd070babc0401adf0dfd97ea4f064ad7907297b8d0020a9008d01208d1540a207b50048ca10fa98208ea4aa689500e8e008d0f8ad460148a9008d46018d6a01a93d8d6c01a9a08d6d01a9be205a01688d46012c02202c022010fbad42078d0520ad43078d0520ad7a078d0120ad79078d00206820c28068a868aa68286053434d3132335a476162636465666768f06648a9008df0df8504a9018d3051a9ed8d27518d2b512c0220a91e8d0620e88e0620ad0720ad07209d2cdae8d0f7a22ead07209dfedae8d0f7a22cad0720e01490059d53d7b0039d42d9cad0ee4c2cda')


def program(raw):
    assert H(raw)==PIN and len(LOAD_BEFORE)==250
    labels,binding=Prior.Observe.music_labels(raw)
    seal=json.loads((ROOT/'docs/qa/lives-music-nightly-qualification-1225.json').read_bytes());base=bytearray(raw)
    for r in seal['record_spans']:
        at=r['offset'];old=bytes.fromhex(r['before_hex']);base[at:at+len(old)]=old
    normalized=Prior.Observe.Pin.normalize(bytes(base))
    with patch.object(Prior.Observe.Pin,'read',return_value=(normalized,H(raw))):p=Prior.Observe.Joined.F.program()
    source=Prior.replace(p['source'],Prior.OLD_PUBLISH,Prior.NEW_PUBLISH)
    source=Prior.replace(source,' lda $077a\n sta $2001\n lda $0779\n sta $2000\nRestore:',
        Prior.DMA+' lda $077a\n sta $2001\n lda $0779\n sta $2000\n .byte 234,234,234,234,234\nRestore:')
    asm=Prior.Observe.Joined.F.B.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    obj=asm(source,p['layout']);assert obj['images']['LOAD']!=LOAD_BEFORE
    assert p['obj']['images']['LOAD']==LOAD_BEFORE and len(obj['images']['LOAD'])==250
    assert raw[off(14,LOAD_PC):off(14,LOAD_PC)+250]==LOAD_BEFORE
    assert all(obj['images'][k]==v for k,v in p['obj']['images'].items()if k!='LOAD')
    assert all(obj['symbols'][k]==p['obj']['symbols'][k]for k in('Browser','Game','LoadIfNeeded','Cold','Restore','Tags','Route','More','PageOne','PageMeta'))
    assert raw[off(126,0x8092):off(126,0x80af)]==bytes.fromhex('ad4601d0034c2781ad450148a9be8d1551203da0aa688d15518a4c2281')
    assert raw[off(126,0x8122):off(126,0x8128)]==bytes.fromhex('a2008e460160')
    record=dict(offset=off(14,LOAD_PC),before=LOAD_BEFORE,after=obj['images']['LOAD'],role='Existing250B Cold function: residentCHR bridge funds OAMADDR0/DMA2')
    return dict(parent=p,obj=obj,source=source,records=[record],binding=binding)


def records(raw):return program(raw)['records']
def apply(raw,rows,reverse=False):return Prior.apply(raw,rows,reverse)
def compose(raw):return apply(raw,records(raw))


def inverse(image):
    raw=bytearray(image);at=off(14,LOAD_PC);raw[at:at+250]=LOAD_BEFORE;raw=bytes(raw)
    assert H(raw)==PIN and compose(raw)==image
    return raw


def main(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();p=program(raw);image=apply(raw,p['records'])
    assert inverse(image)==raw and raw[1048592:]==image[1048592:]
    q=dict(passed=True,source_only=True,layout_only=True,CPU_executed=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),binding=p['binding'],
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),source_packet_C108_palette_literal=True,
        publisher_bytes=[31,16],OAM_refresh_bytes=10,reserved_NOPs=5,LOAD_bytes=250,
        labels={k:p['obj']['symbols'][k]for k in('LoadIfNeeded','Cold','Restore','Vblank','Tags','More')},
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in p['records']],
        contract='Resident8092 publishes same CHR without foregroundSMC; savedReload restored. Original fresh-vblank/scroll writes then0→2003,2→4014, followed by originalmask/control restore. No synthetic controller reads.',
        pending='Public32 outputs/state and actual caller FarCallSMC first-use; root native OAM/DMA/raster and normal callers.')
    with patch.object(Prior.Store,'KEY',KEY):Prior.Store.save(output/'receipt.json',q)
    print('BGM_COLD_OAM_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
