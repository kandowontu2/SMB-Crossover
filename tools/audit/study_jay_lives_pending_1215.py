"""Source-only first pending return and correct early-ROM lives frontend.

Private CPU experiment with output quotas. Visible PPU transport is absent.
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
    # After the mapper call there are no pushes or subroutine calls until
    # the incoming stack is restored. Copy strictly above its SP so interrupt
    # pushes grow away from the copy. This also removes the patched LDX.
    src=Mount.CONTEXT.replace(' ldy #96\n jmp Load','RestoreOuter:\n ldy #96\n jmp Load')
    src=src.replace(' sta SetSp+1\n tax',' tax\n txs').replace('SetSp:\n ldx #0\n txs','SetSp:')
    assert 'SetSp+' not in src and src.count(' txs')==1
    context,labels=Mount.assemble(src,Mount.CORE)
    extra='''BootOrContinue:
 cpx #48
 beq AllMounted
 pla
 pla
 cpx #8
 bne ContinueCold
 lda $bfcb
 cmp #2
 bne ContinueCold
Suspend:
 dec $bfcb
 jsr $b836
 sta $b8a4
 jsr FirstYield
ContinueCold:
 jmp $b859
AllMounted:
 lda #84
 sta ReloadQuota+1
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
ReturnInstruction:
 rts
Quota:
 lda $bfcb
 lsr
 bcc Count
 dec $bfc3
 bne Count
ReloadQuota:
 lda #184
 sta $bfc3
 jsr Yield
Count:
 jmp $babf
'''
    code,more=Mount.assemble(extra,Mount.CORE+len(context),labels);labels|=more;core=context+code
    source='''SceneGate:
 php
 pha
 jsr Identity
 bcc ForeignScene
 lda $7da1
 pha
 lda #1
 jsr $80c2
 lda #0
 sta $dfcb
 lda $0757
 bne SkipCard
 lda $0753
 cmp #3
 beq Eligible
 lda $076e
 bne SkipCard
Eligible:
 lda #2
 sta $dfcb
 sta $dfc3
 pla
 jsr $80c2
 pla
 plp
 jsr OriginalScene
AfterScene:
 php
 pha
 jsr ReadState
 txa
 bmi Completed
 pla
 plp
 rts
ReadState:
 lda $7da1
 pha
 lda #1
 jsr $80c2
 ldx $dfcb
 pla
 jmp $80c2
Completed:
 pla
 plp
'''+frc(1,labels['RestoreOuter'],tail=True,safe=True)+'''SkipCard:
 pla
 jsr $80c2
ForeignScene:
 pla
 plp
OriginalScene:
'''+frc(0xd4,0xbe00,tail=True)+'''
Identity:
 lda $6002
 cmp #16
 bne No
 lda $730b
 and #96
 beq No
 cmp #96
 beq No
CheckMode:
 lda $0771
 cmp #1
 bne No
 rts
No:
 clc
 rts
ScreenGate:
 php
 pha
 lda $073f
 cmp #7
 bne Standard
 jsr Identity
 bcc Standard
 jsr ReadState
 dex
 bne Standard
 pla
 plp
'''+frc(1,labels['Resume'],tail=True)+'''Standard:
 pla
 plp
'''+frc(0x83,0xb21e,tail=True)
    front,fl=Mount.assemble(source,ORIGIN)
    assert len(front)<=206,('Resident frontend funding',len(front),206)
    assert len(core)<=248,('Kernel funding',len(core),248)
    return core,labels,front,fl,dict(core=len(core),core_spare=248-len(core),resident=len(front),resident_spare=206-len(front))


def prototype(raw):
    image,info=Mount.prototype(raw);head=bytearray(info['header']);core,labels,front,fl,fit=program()
    head[1032:]=core.ljust(248,b'\xea')
    assert head[0x28e:0x291]==bytes.fromhex('20bfba')
    head[0x28f:0x291]=labels['Quota'].to_bytes(2,'little')
    # The first direct row mounts the quota code itself. Redirect its
    # counter only after the independent readback of that entire row.
    assert head[0xa2:0xa5]==bytes.fromhex('20bfba')
    init,_=Mount.assemble(f'''lda #{labels['Quota']&255}
 sta $b8a3
 lda #{labels['Quota']>>8}
 rts
''',0xb836)
    head[0x36:0x36+len(init)]=init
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
    hook=0xfc763-13
    assert raw[hook:hook+18]==bytes.fromhex('8d6a01a91e8d6c01a9b28d6d01a9834c5a01')
    result[hook+4]=fl['ScreenGate']&255
    result[hook+9]=fl['ScreenGate']>>8
    result[hook+14]=0xec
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


def early(image, name, variant=None):
    S=Inputs.S
    cards=[]
    from collections import Counter
    hotspots=Counter()
    slow=[]
    hits=[]
    eligible=[]
    suspended=[]
    returns=[]
    suspend_pc=program()[1]['Suspend']
    return_pc=program()[1]['ReturnInstruction']
    eligible_pc=program()[3]['Eligible']
    from collections import deque
    recent=deque(maxlen=18)
    class CPU(S.CPU):
        def step(self):
            m=self.memory
            if isinstance(m,S.Bus):
                recent.append((hex(self.pc),self.sp))
                if self.pc==ORIGIN and m.rawtags[1]==0xec:
                    # Source fixture only. Exercise the real branches after
                    # providing a different level header at InitScreen.
                    if variant:
                        m.ram[1][0x1fcb]=2
                        for address,value in variant.items():
                            m[address]=value
                    hits.append([m[i] for i in (0x6002,0x730b,0x771,0x757,0x753,0x76e)])
                if self.pc==suspend_pc and m.rawtags[1]==1:
                    suspended.append(self.pc)
                if self.pc==return_pc and m.rawtags[1]==1:
                    assert m[self.pc]==0x60
                    returns.append(self.p&1)
                    if self.p&1:
                        m.jay_returns.append(dict(AXYP_SP=S.T.regs(self),carry=self.p&1))
                        m.jay_active=False
                        m.jay_after=True
                if self.pc==eligible_pc and m.rawtags[1]==0xec:
                    eligible.append(m[0x730b]&96)
                if self.pc==0x82d9 and m[0x771]==1 and m[0x73f]==7:
                    if cards and m.jay_cycles-cards[-1][2]>29780:
                        slow.append((len(cards)-1,hotspots.most_common(8)))
                    hotspots.clear()
                    cards.append((m.ram[1][0x1fcb],len(m.jay_passes),m.jay_cycles))
                if cards and cards[-1][0]==1:
                    tag,pc=S.T.point(self)
                    key=f'{tag}:{pc&0xffe0:04x}'
                    before=self.processorCycles
                    out=super().step()
                    hotspots[key]+=self.processorCycles-before
                    return out
            return super().step()
    import inspect
    driver=S.T.Q.P
    fixture=inspect.getsource(driver.start)
    assert fixture.count('range(300)')==1
    scope=dict(vars(driver))
    exec(fixture.replace('range(300)','range(1600)'),scope)
    try:
        with patch.object(S,'CPU',CPU),patch.object(driver,'start',scope['start']):
            m,observed=S.cold(image,name)
    except Exception as exc:
        print(hits,len(cards),cards[-3:],list(recent),str(exc)[:240],flush=True)
        raise
    if not variant:
        assert eligible==[32 if name=='JAY MCCRAY' else 64]
        assert hits and suspended==[suspend_pc] and cards[0][:2]==(1,0)
        assert returns==[0,1] and cards[-1][:2]==(128,2)
        spans=[b[2]-a[2] for a,b in zip(cards,cards[1:]) if a[0]==1]
        assert len(spans)>2
        print(name,len(spans),max(spans),spans[:4],flush=True)
        return dict(name=name,gate=hits,cycles=m.jay_cycles,first=cards[0],last=cards[-1],spans=spans,slow=slow)
    assert hits and not eligible and not suspended and len(m.jay_passes)==2
    assert m.jay_returns[0]['carry']==1
    return dict(name=name,gate=hits,cycles=m.jay_cycles,pending=False)


def layout(output):
    raw=Inputs.current();image,info=prototype(raw)
    q=dict(passed=True,layout_only=False,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        grant_SHA256=info['grant_SHA256'],fit=info['fit'],kernel_labels=info['labels'],frontend_labels=info['frontend_labels'],
        stage6_macro_file=info['stage6_macro_file'],frontend_SHA256=H(info['frontend_source']),
        source_contract='NativeFarCall entry givesA==016A. Identity/C-mapper are near calls and leave016A unchanged; originalA/P is restored before the original scene forwarder. Completion uses full18B because nested original constructor may change016A.',
        scope='CPU start through stage with direct and decode quotas. Two skip cases use injected source header flags. No visible PPU transport, per-frame budget or native qualification.')
    q['early']=[early(image,name) for name in ('JAY MCCRAY','STEVE HERMANN')]
    q['skip']=[early(image,'JAY MCCRAY',{0x76e:1}),early(image,'STEVE HERMANN',{0x757:1})]
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_lives_pending_layout_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_PENDING_LAYOUT',info['fit'],H(image),flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();layout(a.output)
