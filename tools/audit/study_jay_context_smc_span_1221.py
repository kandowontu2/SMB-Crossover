"""Private middle-SMC context child funded by the Y-reader's eight bytes.

Copy all mutable FarCall fields in0162..<017A. The fixed015A..<0162 prefix
and final017A RTS remain resident literal. Qualification must prove that
constant-byte invariant; the constructor and interrupt gates stay separate.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import study_jay_fifo_y_reader_1221 as Parent

H=lambda b:sha256(b).hexdigest()
ORIGINAL_REFERENCE=Parent.reference.__wrapped__
ORIGINAL_ASSEMBLE=Parent.ORIGINAL_ASSEMBLE


def assembly(text,*args,**kwargs):
    before=' ldx #32\nSaveSmc:'
    if before in text:
        for a,b in(
            (before,' ldx #23\nSaveSmc:'),
            (' lda $015a,x',' lda $0162,x'),
            (' ldx #32\nLoadSmc:',' ldx #23\nLoadSmc:'),
            (' sta $015a,x',' sta $0162,x')):
            assert text.count(a)==1,a;text=text.replace(a,b)
    return ORIGINAL_ASSEMBLE(text,*args,**kwargs)


@lru_cache(None)
def reference():
    with patch.object(Parent,'ORIGINAL_ASSEMBLE',assembly):return ORIGINAL_REFERENCE()


def compose(raw):
    with patch.object(Parent,'reference',reference):return Parent.compose(raw)


def inverse(image,raw):
    with patch.object(Parent,'reference',reference):return Parent.inverse(image,raw)


def layout(output):
    installed,raw=Parent.normalized_input()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(Parent.K.P.Inputs.S.T,'ROM',Input):
        image=compose(raw);_,_,info=reference();assert inverse(image,raw)==raw
    assert info['fit']['header_used']==1272 and info['header'][-8:]==b'\xea'*8
    q=dict(source_only=True,installable=False,Mesen=False,ROM_files=0,layout_only=True,
        parent_SHA256=H(raw),installed_SHA256=H(installed),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        header_used=1272,executable_spare=8,mount_bytes=1280,packet_used=10043,inverse_exact=True,
        labels=info['labels'],cookie=info['cookie'].hex(),copied_SMC_half_open=[0x162,0x17a],mutable_fields=[0x162,0x16a,0x16c,0x16d,0x179],
        omitted_constant_half_open=[[0x15a,0x162],[0x17a,0x17b]],expected_saving_per_SMC_loop=144,
        notes='Unqualified first layout. Actual stack ranges remain SavedSP+1..FF. Need constant-SMC-byte invariant, inactive-context reader closure, constructor/failure/retry/ISR/native gates.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['SMC_middle_context_layout']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Parent.D.ROM.read_bytes()==installed
    print('SMC_CONTEXT_LAYOUT',H(image),1272,8,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);layout(p.parse_args().output)
