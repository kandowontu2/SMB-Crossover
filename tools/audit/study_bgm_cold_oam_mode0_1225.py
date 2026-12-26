"""Separate Mode0-DMA child; retain unconditional6009 as layout-only."""
from pathlib import Path
from unittest.mock import patch
import argparse
import study_bgm_cold_oam_1225 as B

ROOT,H,PIN,off=B.ROOT,B.H,B.PIN,B.off
KEY='BGM_Mode0_cold_OAM_layout_1225'


def program(raw):
    old=B.program(raw)
    source=B.Prior.replace(old['source'],B.Prior.DMA+' lda $077a',
        ' lda $0771\n bne SkipColdDMA\n'+B.Prior.DMA+'SkipColdDMA:\n lda $077a')
    source=B.Prior.replace(source,' .byte 234,234,234,234,234\nRestore:','Restore:')
    asm=B.Prior.Observe.Joined.F.B.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    obj=asm(source,old['parent']['layout'])
    assert len(obj['images']['LOAD'])==250
    assert all(obj['images'][k]==v for k,v in old['obj']['images'].items()if k!='LOAD')
    assert all(obj['symbols'][k]==old['obj']['symbols'][k]for k in('LoadIfNeeded','Cold','Restore','Tags','Route','More','PageOne','PageMeta'))
    row=dict(old['records'][0],after=obj['images']['LOAD'])
    return dict(old,parent=old['parent'],obj=obj,source=source,records=[row],unconditional=old)


def records(raw):return program(raw)['records']
def apply(raw,rows,reverse=False):return B.apply(raw,rows,reverse)
def compose(raw):return apply(raw,records(raw))
def inverse(image):
    raw=bytearray(image);at=off(14,B.LOAD_PC);raw[at:at+250]=B.LOAD_BEFORE;raw=bytes(raw)
    assert H(raw)==PIN and compose(raw)==image
    return raw


def main(output):
    from qualify_bgm_cold_oam_and_colors_1225 import current
    raw,binding=current();p=program(raw);image=apply(raw,p['records']);assert inverse(image)==raw
    q=dict(passed=True,source_only=True,layout_only=True,CPU_executed=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=PIN,candidate_SHA256=H(image),input_binding=binding,
        source_packet_C108_palette_literal=True,LOAD_bytes=250,publisher_bytes=[31,16],OAM_bytes=10,Mode0_gate_bytes=5,reserved_NOPs=0,
        labels={k:p['obj']['symbols'][k]for k in('LoadIfNeeded','Cold','Restore','Vblank','SkipColdDMA','Tags','More')},
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in p['records']],
        scope='Only actualOperMode0 Cold refreshes OAM. Includes initializedMode0/Menu8Browser andMode0/Menu2Start; Mode1 skipsnewOAMIO. ResidentCHR publication factoring appliesallCold callers; actualcallerSMC retirement requiresqualification.',
        retained_layout_only_predecessor=dict(source_SHA256=H(Path(B.__file__).read_bytes()),candidate_SHA256='60096b4fdc48ce3ae0a48a2d392c0307bc54d1a34bec07e7e7335b37d4a36e8a'),
        pending='Bounded sourcepublic32/Colors and actualsourcecallerSMC; rootnative allnecessarycontexts.')
    with patch.object(B.Prior.Store,'KEY',KEY):B.Prior.Store.save(output/'receipt.json',q)
    print('BGM_MODE0_OAM_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
