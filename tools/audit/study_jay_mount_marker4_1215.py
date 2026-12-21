"""Zero-growth inactive pre-mount marker child of the frozen quota reset."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
import argparse,json
import study_jay_quota_reset_1215 as Parent
import study_jay_screen_identity_1215 as Screen

K=Parent.K
H=lambda b:sha256(b).hexdigest()
PARENT_SOURCE='aa05e7e4dc4561684e6f57fc1e3015b9b6678f6f6ae6bf62acd0de3c90c958e5'
ORIGINAL_REFERENCE=Parent.reference.__wrapped__
ORIGINAL_ASSEMBLE=K.assemble_relaxed
ORIGINAL_SCREEN_SOURCE=Screen.source

def assembly(text,*args,**kwargs):
    before=' inc $bfcb\n jmp Failed'
    if before in text:
        assert text.count(before)==1
        text=text.replace(before,' lsr $bfcb\n jmp Failed')
    return ORIGINAL_ASSEMBLE(text,*args,**kwargs)

def screen_source(text):
    text=ORIGINAL_SCREEN_SOURCE(text)
    before='Eligible:\n lda #2\n sta $dfcb\n sta $dfc3'
    assert text.count(before)==1
    return text.replace(before,'Eligible:\n lda #4\n sta $dfcb\n sta $dfc3')

@lru_cache(None)
def reference():
    assert H(Path(Parent.__file__).read_bytes())==PARENT_SOURCE
    with patch.object(K,'assemble_relaxed',assembly),patch.object(Screen,'source',screen_source):
        base,image,info=ORIGINAL_REFERENCE()
    labels=info['labels'];head=info['header']
    assert info['fit']['header_used']==1280 and len(head)==1280
    assert bytes.fromhex('4ecbbf4c')in head[labels['ColdSuspend']-0xb800:labels['RestoreOuter']-0xb800]
    return base,image,info

def compose(raw):
    with patch.object(Parent,'reference',reference):return Parent.compose(raw)

def inverse(image,raw):
    with patch.object(Parent,'reference',reference):return Parent.inverse(image,raw)

def layout(output):
    raw=K.P.Inputs.S.T.ROM.read_bytes();image=compose(raw);_,_,info=reference()
    assert inverse(image,raw)==raw
    parent=Parent.compose(raw);_,_,old=Parent.reference()
    assert info['labels']==old['labels'],'No relocation: only the context opcode and frontend immediate change'
    expected=old['labels']['Expected']-0xb800
    changes=[i for i,(a,b)in enumerate(zip(old['header'],info['header']))if a!=b and not expected<=i<expected+16]
    assert len(changes)==1 and(old['header'][changes[0]],info['header'][changes[0]])==(0xee,0x4e)
    p=output/'receipt.json';outer=json.loads(p.read_bytes())
    q=dict(passed=True,layout_only=True,source_only=True,Mesen=False,installable=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_component_SHA256=PARENT_SOURCE,
        parent_candidate_SHA256=H(parent),candidate_SHA256=H(image),inverse_exact=True,header_used=1280,
        packet_used=10043,packet_spare=5,labels=info['labels'],frontend_labels=info['frontend_labels'],
        kernel_non_cookie_changed_offsets=changes,no_label_relocation=True,
        change='Initial request/quota4; existing INC job becomes same-size LSR job in initial-even ColdSuspend.',
        semantics='Native pre-entry rejection retains inactive4; pre-first-Yield kernel failure4,C0 ->inactive2; intentional first even Yield4->2 then Complete ->active1; active1 and sync0/success128 unchanged.')
    outer['BG64_mount_marker4']=q;p.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_MOUNT_MARKER4_LAYOUT',H(image),H(Path(__file__).read_bytes()),flush=True)
    return q

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();layout(a.output)
