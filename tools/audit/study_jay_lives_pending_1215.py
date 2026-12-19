"""Source-only first pending return and correct early-ROM lives frontend.

Still a private staged experiment. The actual scheduler/pump/native NMI
interfaces are not hooked here, so this is not a deliverable loading job.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import study_jay_lives_coroutine_1215 as Mount
import study_jay_constructor_inputs_1215 as Inputs

H=lambda b:sha256(b).hexdigest()
ORIGIN=0xaf32
GRANT=Mount.ROOT/'docs/qa/allocations/jay-lives-c108-tail-1215.json'


def frc(tag,target,tail=False,safe=False):
    return ('sta $016a\n'if safe else'')+f'''lda #{target&255}
 sta $016c
 lda #{target>>8}
 sta $016d
 lda #{tag}
 {'jmp'if tail else'jsr'} $015a
'''


def program():
    context,labels=Mount.assemble(Mount.CONTEXT,Mount.CORE)
    extra='''BootOrContinue:
 cpx #48
 beq AllMounted
 pla
 pla
 cpx #8
 bne ContinueCold
 lda #1
 sta $bfcb
 jsr FirstYield
ContinueCold:
 jmp $b859
AllMounted:
 rts
FirstYield:
 php
 pha
 txa
 pha
 tya
 pha
 ldy #0
 jsr Save
 jmp $b9b4
Complete:
 bcc ReturnCold
 lda #128
 sta $bfcb
ReturnCold:
 lda #2
 jsr $b9e1
 rts
RestoreOuter:
 ldy #96
 jmp Load
'''
    code,more=Mount.assemble(extra,Mount.CORE+len(context),labels);labels|=more;core=context+code
    source='''SceneGate:
 php
 pha
 jsr Identity
 bcc ForeignScene
 lda $0757
 bne ForeignScene
 lda $0753
 cmp #3
 beq Eligible
 lda $076e
 bne ForeignScene
Eligible:
 lda $7da1
 pha
 lda #1
 jsr $80c2
 lda #0
 sta $dfcb
 pla
 jsr $80c2
 pla
 plp
 jsr OriginalScene
AfterScene:
 php
 pha
 lda $7da1
 pha
 lda #1
 jsr $80c2
 lda $dfcb
 bmi Completed
 pla
 jsr $80c2
 pla
 plp
 rts
Completed:
 pla
 jsr $80c2
 pla
 plp
'''+frc(1,labels['RestoreOuter'],tail=True,safe=True)+'''ForeignScene:
 pla
 plp
OriginalScene:
'''+frc(0xd4,0xbe00)+'''rts
Identity:
 lda $6002
 cmp #16
 bne No
 lda $730b
 and #96
 cmp #32
 beq CheckMode
 cmp #64
 bne No
CheckMode:
 lda $0771
 cmp #1
 bne No
 rts
No:
 clc
 rts
'''
    front,fl=Mount.assemble(source,ORIGIN)
    assert len(front)<=206,('Resident frontend funding',len(front),206)
    assert len(core)<=248,('Kernel funding',len(core),248)
    return core,labels,front,fl,dict(core=len(core),core_spare=248-len(core),resident=len(front),resident_spare=206-len(front))


def prototype(raw):
    image,info=Mount.prototype(raw);head=bytearray(info['header']);core,labels,front,fl,fit=program()
    head[1032:]=core.ljust(248,b'\xea')
    head[0xbf:0xc3]=bytes((0x20,labels['BootOrContinue']&255,labels['BootOrContinue']>>8,0xea))
    head[0x1db:0x1e1]=bytes((0x4c,labels['Complete']&255,labels['Complete']>>8,0xea,0xea,0xea))
    import compose_jay_steve_byte_group_1215 as P
    provisional=bytes.fromhex('aa102014')+sha256(b'Jay genuine pending prototype1215\0'+bytes(head)+front+info['encoded']).digest()[:12]
    head[0x3a5:0x3b5]=provisional
    carrier=(bytes(head)+info['encoded']).ljust(P.P.CAPACITY,b'\xff');result=bytearray(raw)
    for index,page in enumerate(P.P.PAGES):
        at=P.P.CHR+page*1024;result[at:at+1024]=carrier[index*1024:(index+1)*1024]
    at=P.P.CHR+P.P.WAVE*1024+192;result[at:at+832]=carrier[9216:]
    for at in P.P.COOKIE_SITES[:2]:result[at:at+16]=provisional
    lease=json.loads(GRANT.read_bytes());lo,hi=lease['file_half_open']
    assert H(raw[lo:hi])==lease['required_preimage_SHA256'] and len(raw[lo:hi])==206
    result[lo:hi]=front.ljust(206,b'\xff')
    # Exact existing InitScreen farcall operands; all subsequent NT setup is literal.
    base=16+3*8192
    assert raw[base+0x124a:base+0x125c]==bytes.fromhex('8d6a01a9008d6c01a9be8d6d01a9d4205a01')
    for at,value in ((base+0x124e,fl['SceneGate']&255),(base+0x1253,fl['SceneGate']>>8),(base+0x1258,0xec)):
        result[at]=value
    # The live player entry already calls the native sprite clear directly.
    gate = bytes.fromhex('ad7107f05ec903f04dad5707d055ac5307c003f005ad6e07d049')
    clear = bytes.fromhex('8d6a01a9258d6c01a9a38d6d01a984205a01')
    at = base + 0x13f0
    assert raw[at:at+len(gate+clear)] == gate+clear
    assert result[at:at+len(gate+clear)] == gate+clear
    return bytes(result),dict(info,header=bytes(head),cookie=provisional,labels=labels,frontend_labels=fl,fit=fit,
        stage6_macro_file=at,frontend_source=front,grant_SHA256=H(GRANT.read_bytes()))


def early(image, name):
    S=Inputs.S
    class Card(Exception):
        pass
    hits=[]
    eligible=[]
    eligible_pc=program()[3]['Eligible']
    from collections import deque
    recent=deque(maxlen=18)
    class CPU(S.CPU):
        def step(self):
            m=self.memory
            if isinstance(m,S.Bus):
                recent.append((hex(self.pc),self.sp))
                if self.pc==ORIGIN and m.rawtags[1]==0xec:
                    hits.append([m[i] for i in (0x6002,0x730b,0x771,0x757,0x753,0x76e)])
                if self.pc==eligible_pc and m.rawtags[1]==0xec:
                    eligible.append(m[0x730b]&96)
                if self.pc==0x82d9 and m[0x771]==1 and m[0x73f]==7:
                    raise Card(m)
            return super().step()
    try:
        with patch.object(S,'CPU',CPU):
            S.cold(image,name)
    except Card as event:
        m=event.args[0]
        print(name,hits,m.ram[1][0x1fcb],m.jay_cycles,flush=True)
        assert eligible==[32 if name=='JAY MCCRAY' else 64]
        assert hits and m.ram[1][0x1fcb]==1 and not m.jay_passes
        return dict(name=name,gate=hits,cycles=m.jay_cycles,pending=True)
    except Exception as exc:
        print(hits,list(recent),str(exc)[:240],flush=True)
        raise
    raise AssertionError('Did not reach lives card')


def layout(output):
    raw=Inputs.current();image,info=prototype(raw)
    q=dict(passed=True,layout_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        grant_SHA256=info['grant_SHA256'],fit=info['fit'],kernel_labels=info['labels'],frontend_labels=info['frontend_labels'],
        stage6_macro_file=info['stage6_macro_file'],frontend_SHA256=H(info['frontend_source']),
        source_contract='NativeFarCall entry givesA==016A. Identity/C-mapper are near calls and leave016A unchanged; originalA/P is restored before the original scene forwarder. Completion uses full18B because nested original constructor may change016A.',
        scope='Code fit and exact hook/resource preimages only. No pending UI machine, actual timer/Main resume, FIFO/bottom-band transport or NMI qualification yet.')
    q['early']=[early(image,name) for name in ('JAY MCCRAY','STEVE HERMANN')]
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_lives_pending_layout_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_PENDING_LAYOUT',info['fit'],H(image),flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();layout(a.output)
