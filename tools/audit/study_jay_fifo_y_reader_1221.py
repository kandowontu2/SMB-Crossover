"""Unqualified eight-byte header funding child; frozen deadline parents literal.

Typed decode entries have Y0. Index the FIFO from its live count, restore Y0,
and retire the old SMC input-index writes. No new state, allocation or ROM file.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from unittest.mock import patch
import argparse,inspect,json
import study_jay_menu_deadline_1215 as D
import study_jay_bg11_fifo_1215 as BG
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()
M=D.Parent;K=M.K
FROZEN_D='72341f0d23a8afbdc9eaa201d3ae3e709b69c1ae9da34a75731c01ee22c54b57'
ORIGINAL_ASSEMBLE=M.ORIGINAL_ASSEMBLE
ORIGINAL_MARKER_REFERENCE=M.reference.__wrapped__
ORIGINAL_BG_PROGRAM=BG.program


def clone(function,changes):
    text=inspect.getsource(function)
    for before,after in changes:
        assert text.count(before)==1,before
        text=text.replace(before,after)
    scope=dict(function.__globals__);exec(compile(text,__file__+'::'+function.__name__,'exec'),scope)
    return scope[function.__name__]


def assembly(text,*args,**kwargs):
    before='Ready:\nRead:\n lda $bd00\n dec Read+1\n dec $bfc0\n ora #0\n rts'
    if before in text:
        assert text.count(before)==1
        text=text.replace(before,'Ready:\n dey\nRead:\n lda $bd00,y\n sty $bfc0\n ldy #0\n ora #0\n rts')
        for a,b in(
            ('Wait:\n lda $bfc0\n bne Ready','Wait:\n ldy $bfc0\n bne Ready'),
            (' ldx $bfc9\n dex\n stx Read+1\n inx',' ldx $bfc9'),
            (' sta Read+1\n','')):
            assert text.count(a)==1,a
            text=text.replace(a,b)
    return ORIGINAL_ASSEMBLE(text,*args,**kwargs)


@lru_cache(None)
def reference():
    assert H(Path(D.__file__).read_bytes())==FROZEN_D
    bg=clone(ORIGINAL_BG_PROGRAM,[("\"fit['header_used']==1280\"","\"fit['header_used']==1272\"")])
    marker=clone(ORIGINAL_MARKER_REFERENCE,[("info['fit']['header_used']==1280","info['fit']['header_used']==1272")])
    with patch.object(M,'ORIGINAL_ASSEMBLE',assembly),patch.object(BG,'program',bg):
        base,image,info=marker()
    assert len(info['header'])==1280 and info['fit']['header_used']==1272
    assert info['header'][-8:]==b'\xea'*8
    return base,image,info


def compose(raw):
    with patch.object(M,'reference',reference):return D.compose(raw)


def inverse(image,raw):
    with patch.object(M,'reference',reference):return D.inverse(image,raw)


def normalized_input():
    raw,installed_SHA256=Pin.read();installed=D.ROM.read_bytes()
    assert H(installed)==installed_SHA256
    return installed,raw


def layout(output):
    installed,raw=normalized_input()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(K.P.Inputs.S.T,'ROM',Input):
        image=compose(raw);_,_,info=reference();assert inverse(image,raw)==raw
    q=dict(source_only=True,installable=False,Mesen=False,ROM_files=0,layout_only=True,
        parent_SHA256=H(raw),installed_SHA256=H(installed),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        frozen_deadline_source_SHA256=FROZEN_D,header_used=1272,executable_spare=8,mount_bytes=1280,packet_used=10043,inverse_exact=True,
        labels=info['labels'],cookie=info['cookie'].hex(),ready_read_cycle_saving=4,
        notes='No source execution qualification yet. Required: genuine Y0 ReadByte entries, full constructor/skip returns/output and reached FIFO publication ISR/fault checks. Existing stack copies already use SavedSP+1..FF.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['FIFO_Y_reader_layout']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert D.ROM.read_bytes()==installed
    print('FIFO_Y_LAYOUT',H(image),1272,8,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);layout(p.parse_args().output)
