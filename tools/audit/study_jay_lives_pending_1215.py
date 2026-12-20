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
    src=src.replace('RestoreOuter:', ''' lda $bfcb
 lsr
 bcs RestoreOuter
 dec $bfcb
 jmp $b9b4
RestoreOuter:''')
    context,labels=Mount.assemble(src,Mount.CORE)
    extra='''BootOrContinue:
 lda $bfcb
 beq ContinueCold
Suspend:
 jsr $b836
 sta $b8a4
 jsr Yield
ContinueCold:
 jmp $b859
AllMounted:
 ldy #32
 ldx #12
 jmp $bad0
NextPage:
 inc $bad5
 inc $bad8
 lda $bfcb
 beq NoYield
 jsr Yield
NoYield:
 dex
 rts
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
 dec $bfc3
 bne Count
 lda $bfcb
 lsr
 bcc Count
ReloadQuota:
 lda #191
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


def fast_counts(head, labels, direct, decoded):
    """Round high counters up once. Keep all packet descriptors literal."""
    rows = head[0x2e7:0x317]
    assert list(rows[::8]) == [0]*6 and list(rows[6::8]) == [0]*5+[191]
    assert head[0x5c:0x61] == bytes.fromhex('bde7ba8503')
    assert head[0x87:0x8e] == bytes.fromhex('36baad0720a000')
    # All six direct destinations are page aligned. BA36 preserves Y.
    raw = (bytes.fromhex('a0008403') + head[0x61:0x81] + b'\x0a' +
           head[0x81:0x84] + bytes.fromhex('6900') + head[0x84:0x8c])
    assert len(raw)==0x8e-0x5c
    head[0x5c:0x8e]=raw
    assert head[0xa2:0xa7]==bytes.fromhex('20bfbad0e2')
    head[0xa2:0xa7]=bytes.fromhex('20c3bad0e4')
    assert head[0x291:0x29a]==bytes.fromhex('d02bad d0ba c96e f024')
    head[0x292]=0x2f
    head[0x299]=0x28
    assert head[0x2ad:0x2cc]==bytes.fromhex('bd3abb8505bd3bbb85068a1869058d d0ba60a505d002c606c605a505050660')
    block,_=Mount.assemble('''lda $bb3a,x
 sta $05
 cmp #1
 lda $bb3b,x
 adc #0
 sta $06
 txa
 clc
 adc #5
 sta $bad0
 rts
 dec $05
 bne End
 dec $06
End:
 rts''',0xbaad)
    head[0x2ad:0x2cc]=block.ljust(31,b'\xea')
    i=labels['Count']-0xb800
    assert head[i:i+3]==bytes.fromhex('4cbfba')
    head[i+1]=0xc3
    assert head[0xf1]==92 and head[labels['ReloadQuota']-0xb800+1]==191
    head[0xf1]=decoded
    head[labels['ReloadQuota']-0xb800+1]=direct


def prototype(raw, quotas=None):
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
    assert head[0xa7:0xc3]==bytes.fromhex('aecdbaadcebad006eeceba4c59b8a9008dceba8a186908aa20e1bcea')
    dispatch,_=Mount.assemble('''ldx $bacd
 lsr $bace
 bcs Advance
 inc $bace
 bne $b859
Advance:
 txa
 adc #7
 tax
 cpx #48
 beq $b8c3
 cpx #8
 bne $b859
 jmp BootOrContinue''',0xb8a7,labels)
    assert len(dispatch)==28
    head[0xa7:0xc3]=dispatch
    # Call with C3 mapped after clearing the tail. C3:C400..CFDF
    # aliases A3:A400..AFDF. Retire this loop before decoder init.
    assert head[0x2d0:0x2e7]==bytes(23) and head[0x26e:0x271]==bytes.fromhex('4cb4b9')
    copier,_=Mount.assemble('''CopyPage:
 lda $c3e0,y
 sta $d3e0,y
 cmp $d3e0,y
 bne $ba6e
 iny
 bne CopyPage
 inc $bad2
 jsr NextPage
 bne CopyPage
 rts''',0xbad0,labels)
    assert len(copier)==23
    head[0x2d0:0x2e7]=copier
    assert head[0xd2:0xe6]==bytes.fromhex('a90220e1b9a9c08d6c01a9a78d6d01a903205a01')
    assert head[0xc8:0xd2]==bytes.fromhex('a900a04099bfd38810fa')
    head[0xc8:0xd7]=bytes.fromhex('98a04099bfd38810fa')+Mount.assemble('jsr AllMounted\n jsr ReturnCold',0xb8d1,labels)[0]
    head[0xd8]=0xf1
    assert raw[1048592+222*1024+1009:1048592+222*1024+1012]==bytes.fromhex('4c00d0')
    # Group the existing zero stores at each decode pass to fund the
    # quota change. Pass two enters at B8F0 and must retain BACE.
    assert head[0xf0:0x10b]==bytes.fromhex('a90085078dd2ba8dd0ba8d72baa9a88d73baa900850aa9008dcfba')
    init_pass,_=Mount.assemble('''lda #92
 sta ReloadQuota+1
 lda #168
 sta $ba73
 lda #0
 sta $07
 sta $bad2
 sta $bad0
 sta $ba72
 sta $0a
 tay
 nop''',0xb8f0,labels)
    assert len(init_pass)==27
    head[0xf0:0x10b]=init_pass
    # Establish Y once per pass. The quota switch saves and restores Y.
    assert head[0x261:0x263]==bytes.fromhex('a000')
    assert head[0x1ff:0x20c]==bytes.fromhex('a9008dd3bae607eecfba4c36ba')
    assert [i for i in range(len(head)) if head[i:i+3]==bytes.fromhex('2061ba')]==[0x143,0x151,0x195]
    for call in (0x143,0x151,0x195):
        head[call+1]=0x63
    # A=0 survives the final STA and NOP at the sole InitInput caller.
    assert head[0x10b:0x10e]==bytes.fromhex('20ffb9')
    head[0x1ff:0x20c]=bytes.fromhex('8dd3bae607a9018dcfba4c36ba')
    head[0x1db:0x1e1]=bytes((0x4c,labels['Complete']&255,labels['Complete']>>8,0xea,0xea,0xea))
    if quotas:
        fast_counts(head,labels,*quotas)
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


def early(image, name, variant=None, *, expected=None, inner_fixture=None):
    S=Inputs.S
    cards=[]
    from collections import Counter
    hotspots=Counter()
    slow=[]
    hits=[]
    eligible=[]
    suspended=[]
    returns=[]
    pages=[]
    streams=[bytearray(),bytearray()]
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
                if self.pc==0xba63 and m.rawtags[1]==1:
                    assert self.y==0
                    streams[m.ram[1][0x1ace]].append(self.a)
                if self.pc==0xb8d4 and m.rawtags[1]==1:
                    bank=m.ram[3]
                    assert bytes(bank[0x400:0xfe0])==bytes(bank[0x1400:0x1fe0])
                    pages.append(len(cards))
                if self.pc==return_pc and m.rawtags[1]==1 and (m[0x101+self.sp],m[0x102+self.sp])!=(0xd6,0xb8):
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
    assert len(streams[0])==10855 and streams[0]==streams[1]
    if expected is not None:
        assert streams[0]==expected
    proof=dict(lengths=list(map(len,streams)),SHA256=H(streams[0]),matched_source=expected is not None)
    if not variant:
        assert eligible==[32 if name=='JAY MCCRAY' else 64]
        assert hits and suspended==[suspend_pc] and cards[0][:2]==(1,0)
        assert returns==[0,1] and cards[-1][:2]==(128,2)
        spans=[b[2]-a[2] for a,b in zip(cards,cards[1:]) if a[0]==1]
        assert len(pages)==1 and pages[0]>=13
        assert max(spans[pages[0]-13:pages[0]-1])<29780
        if inner_fixture is None:
            assert [i for i,_ in slow]==[pages[0]-1]
        else:
            inner_fixture(spans, slow, pages)
        print(name,len(spans),max(spans),sum(spans),proof['lengths'],flush=True)
        return dict(name=name,gate=hits,cycles=m.jay_cycles,first=cards[0],last=cards[-1],spans=spans,slow=slow,copy_verified=pages,output=proof)
    assert hits and not eligible and not suspended and len(m.jay_passes)==2 and pages==[0]
    assert m.jay_returns[0]['carry']==1
    return dict(name=name,gate=hits,cycles=m.jay_cycles,pending=False,output=proof)


def layout(output):
    raw=Inputs.current();image,info=prototype(raw)
    q=dict(passed=True,layout_only=False,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        grant_SHA256=info['grant_SHA256'],fit=info['fit'],kernel_labels=info['labels'],frontend_labels=info['frontend_labels'],
        stage6_macro_file=info['stage6_macro_file'],frontend_SHA256=H(info['frontend_source']),
        source_contract='NativeFarCall entry givesA==016A. Identity/C-mapper are near calls and leave016A unchanged; originalA/P is restored before the original scene forwarder. Completion uses full18B because nested original constructor may change016A.',
        scope='CPU start through stage with direct and decode quotas. Two skip cases use injected source header flags. No visible PPU transport, per-frame budget or native qualification.')
    q['early']=[early(image,name,expected=info['decoded']) for name in ('JAY MCCRAY','STEVE HERMANN')]
    q['skip']=[early(image,name,flags,expected=info['decoded']) for name,flags in
        [('JAY MCCRAY',{0x76e:1}),('STEVE HERMANN',{0x757:1})]]
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_lives_pending_layout_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_PENDING_LAYOUT',info['fit'],H(image),flush=True)
    return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();layout(a.output)
