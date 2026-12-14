"""Stateless empty native actor admission without a merged occupied iterator.

All current world descriptors and every possible late firebar/lift ID are
checked. The original occupied iterators and the completed render tails stay
unchanged. The released RightHi prefix funds the classifier; no cache/state
is allocated. Root owns native qualification and installation.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_attribute_render_1214 as R

ROM=R.ROM
PARENT='6e72d37eaa4140659b842123851a6d41f59d367a19c0b08c7c9b12c3f91cd0db'
START,END=0xb6d2,0xb700
ENTRIES=(0xa04b,0xa168)
off=R.off
H=lambda data:sha256(data).hexdigest()
SOURCE='''
 ldx #0
Slot:
 ldy $17,x
 cpy #$1b
 bcs Occupied
 lda $06e2,x
 ora $06e8,x
 ora $06ee,x
 ora $06f4,x
 bne Occupied
 inx
 cpx #6
 bcc Slot
 ldx #255
 stx $0b
 stx $7eb4
 pla
 pla
 lda $06e0
 jmp $a1ba
Occupied:
 lda $0e
 lsr
 rts
'''


def program():
    code,labels=R.Base.Asm.assemble(SOURCE,START)
    assert len(code)<=END-START,(len(code),END-START)
    return code.ljust(END-START,b'\xea'),labels,len(code)


def transform(raw,reverse=False):
    raw=bytes(raw);code=program()[0]
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    assert raw[off(START):off(END)]==(code if reverse else b'\xff'*(END-START))
    result=bytearray(raw)
    result[off(START):off(END)]=b'\xff'*(END-START)if reverse else code
    for pc in ENTRIES:
        before,after=bytes.fromhex('a50e4a'),bytes((0x20,START&255,START>>8))
        if reverse:before,after=after,before
        assert raw[off(pc):off(pc)+3]==before,('Original iterator frame/parity load',hex(pc))
        result[off(pc):off(pc)+3]=after
    for pc,data in((0xa261,'a206b516c91b900629dc4904d0eecad0f14ca4beea'),
        (0xbea4,'ca8eb47ea51760eaea'),(0xa1ba,'8de0062086a2'),
        (0xa0d9,'b93e05c902bd99b69002e9098503')):
        wanted=bytes.fromhex(data)
        assert raw[off(pc):off(pc)+len(wanted)]==wanted,('Actual admission/tail/typed-cache dependency',hex(pc))
    # The accepted attribute loop and the typed Mini/float/death caches remain exact.
    assert result[off(0xb700):off(0xb7cd)]==raw[off(0xb700):off(0xb7cd)]
    return bytes(result)


def compose(raw):
    assert H(raw)==PARENT
    return transform(raw)


def layout(raw,image):
    assert transform(image,True)==raw
    allowed=set(range(off(START),off(END)))|{off(pc)+i for pc in ENTRIES for i in range(3)}
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b}
    assert changed and changed<=allowed
    assert raw[:16]==image[:16] and raw[1048592:]==image[1048592:]
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        classifier_bytes=program()[2],lease=[START,END],entries=list(ENTRIES),
        changed_bytes=len(changed),inverse_exact=True,new_state=0,
        eligibility='Every Enemy_ID0..5<1B and ObjectMetasprite1..24 allzero; index24 conservatively includes the third bubble.',
        late_noop='Actual native A261 IDs<1B can only publish FirebarSlotFF before returning; it reads no M0 or incoming X/Y.',
        CF_archive_and_art_935_958_exact=raw[1048592+935*1024:1048592+959*1024]==image[1048592+935*1024:1048592+959*1024],
        CF_archive_SHA256=H(image[1048592+935*1024:1048592+950*1024]),
        CF_art_SHA256=H(image[1048592+950*1024:1048592+959*1024]),
        occupied='Original directions, slot order, admission/callees and complete tails remain in place.',
        scope='Normal initialized draw callers. Asynchronous audio M0 consumption requires its own current qualification.')


def world(raw,image):
    return matrix(raw,image,broad=True)


def matrix(raw,image,broad=False):
    """Complete actual returns over every phase and input status, without cold models."""
    import check_ff_white_mushroom_current_1110 as W
    import check_hogan_current_bounded_v1 as N
    bundle=dict(W.Symbols.bundle(),raw=raw)
    template=N.Bus(bundle);template.raw_page(1,0x84)
    N.put(template,CurrentBank=0x84,SelectedCharacter=0,CurrentOAMOffset=16,
        Player_Y_HighPos=1,Player_Y_Position=176,Player_X_Position=40,
        ScreenLeft_X_Pos=0,ScreenLeft_PageLoc=0,ScreenRight_X_Pos=255,ScreenRight_PageLoc=0,
        OperMode=1,OperMode_Task=3,GameEngineSubroutine=8,NmiDisable=255,NumberofLives=2,
        GuestOamRotationActive=1,RgOamRotation=248)
    for slot in range(25):
        for name,value in(('SprObject_X_Position',96),('SprObject_PageLoc',0),
            ('SprObject_Y_Position',112),('SprObject_Y_HighPos',1)):
            template[W.address(bundle,name)+slot]=value
    template[0x17b:0x200]=bytes((i*37+11)&255 for i in range(0x85))
    template[0x200:0x300]=bytes((i*19+7)&255 for i in range(256))
    cases=[]
    for entry in(0xa038,0xa155):
        for phase in range(24):
            for parity in(0,1):
                cases.append((entry,phase,parity,0x31,0,None))
        for flags in range(256):
            for slot in(0,1,23,24):cases.append((entry,7,flags&1,flags,slot,None))
        for slot in range(1,25):
            for parity in(0,1):cases.append((entry,13,parity,0x31,slot,None))
        for ident in range(0x1b):
            for parity in(0,1):cases.append((entry,7,parity,0x31,0,ident))
    cases=[(*row,None)for row in cases]
    if broad:
        cases=[]
        for entry in(0xa038,0xa155):
            for parity in(0,1):
                for count in(0,1,6,23):
                    for pose in(1,0x67,0x6a,0x7d,0x8a):
                        for attr,flip in((0,0),(2,0),(0x83,0),(2,0x80)):
                            for clipped in(False,True):
                                extra=dict(count=count,pose=pose,attr=attr,flip=flip,clipped=clipped)
                                cases.append((entry,7,parity,0x31,0,None,extra))
                for producer in(0x1b,0x1f,0x2b,0x2c):
                    cases.append((entry,7,parity,0x31,0,None,dict(producer=producer)))
    hist=Counter();minimum=255;cuts={}
    for entry,phase,parity,flags,slot,ident,extra in cases:
        outcomes=[]
        for raw_code in(raw,image):
            m=N.fork(template);m.bundle=dict(m.bundle,raw=raw_code);m.raw_page(1,0x84)
            N.put(m,SpriteShuffleOffset=phase,FrameCounter=parity)
            if slot:m[0x6e1+slot]=0x67
            if ident is not None:
                for index in range(6):m[0x17+index]=ident
            if extra:
                for index in range(1,extra.get('count',0)+1):
                    m[0x6e1+index]=extra['pose']
                    m[W.address(bundle,'SprObject_SprAttrib')+index]=extra['attr']
                    if index<7:m[W.address(bundle,'ObjectVerticalFlip')+index]=extra['flip']
                    if extra['clipped']:
                        m[W.address(bundle,'SprObject_X_Position')+index]=253
                        m[W.address(bundle,'SprObject_Y_Position')+index]=250
                if 'producer'in extra:
                    producer=extra['producer'];N.put(m,ObjectOffset=1)
                    for name,value in(('Enemy_Flag',1),('Enemy_ID',producer),('Enemy_State',0),
                        ('Enemy_X_Position',180),('Enemy_PageLoc',0),('Enemy_Y_Position',96),('Enemy_Y_HighPos',1)):
                        m[W.address(bundle,name)+1]=value
                    N.invoke(m,'InitEnemyObject',x=1)
                    if producer<0x23:
                        N.invoke(m,'ProcFirebar',x=1)
                        assert N.get(m,'FirebarPartCount',1)in(6,12)
                    m[W.address(bundle,'Enemy_Y_Position')+2]=144
                    N.put(m,Enemy_Rel_XPos=144);N.invoke(m,'SetupFloateyNumber',a=3,x=2)
                    assert N.get(m,'FloateyNum_Control',2)>0
            c=N.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=83,71,109,flags,224
            c.stPushWord(0x5aff)
            for name in('writes','ram_writes','ppu_log','blocked'):getattr(m,name).clear()
            for _ in range(100000):
                if(c.pc,c.sp)==(0x5b00,224):break
                if raw_code is image and START<=c.pc<END and c.p&0x30==0x30:
                    key=c.pc,c.p&4
                    if key not in cuts or c.sp<cuts[key][0].sp:
                        q=N.NesMPU(memory=N.fork(m),pc=c.pc)
                        q.a,q.x,q.y,q.p,q.sp=c.a,c.x,c.y,c.p,c.sp
                        cuts[key]=(q,(0x5b00,224))
                minimum=min(minimum,c.sp)
                assert m[c.pc]and c.disassemble[m[c.pc]][0]!='???',('Iterator matrix',hex(c.pc))
                c.step()
            else:raise AssertionError(('Iterator matrix bound',hex(c.pc)))
            outcomes.append(c)
        a,b=outcomes;label=entry,phase,parity,flags,slot,ident,extra
        assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(label,'AXYP/SP',
            (a.a,a.x,a.y,a.p,a.sp),(b.a,b.x,b.y,b.p,b.sp))
        for lo,hi in((0,0x17b),(0x101+224,0x8000)):
            assert bytes(list.__getitem__(a.memory,slice(lo,hi)))==bytes(list.__getitem__(b.memory,slice(lo,hi))),(label,'Native state',lo,
                [(hex(i),a.memory[i],b.memory[i])for i in range(lo,hi)if a.memory[i]!=b.memory[i]][:12])
        assert a.memory.ram==b.memory.ram and a.memory.rawtags==b.memory.rawtags,(label,'WRAM/maps')
        assert a.memory.chr_latches==b.memory.chr_latches and a.memory.ppu_log==b.memory.ppu_log,(label,'PPU')
        assert[(at,v)for at,v in a.memory.writes if 0x200<=at<0x300]==[(at,v)for at,v in b.memory.writes if 0x200<=at<0x300],(label,'Ordered OAM')
        assert[(at,v)for at,v in a.memory.writes if 0x5100<=at<0x5130]==[(at,v)for at,v in b.memory.writes if 0x5100<=at<0x5130],(label,'Ordered mapper')
        assert not a.memory.blocked and not b.memory.blocked
        kind='stale_ordinary_ID'if ident is not None else 'empty'if not slot else 'occupied_slot'
        if extra:
            kind='producer_'+format(extra['producer'],'02x')if 'producer'in extra else (
                ('clipped'if extra['clipped']else'visible')+'_'+str(extra['count'])+'_'+str(extra['pose'])+'_'+str(extra['attr']))
        hist[kind,a.processorCycles-b.processorCycles]+=1
    return dict(passed=True,cases=len(cases),minimum_SP=minimum,changed_heads=len(cuts),
        histogram=[dict(kind=k,saved=d,count=n)for(k,d),n in sorted(hist.items())],
        exact_complete_AXYP_SP_native_WRAM_maps_and_ordered_OAM=True,
        M0_intermediate_writes_changed=True,
        scope='Actual complete iterator/renderer returns; all24 initialized phases/all256P/every slot/stale IDs or dense real actor/firebar/lift/floaty cases. No asynchronous audio claim.'),cuts


def interrupts(raw,image):
    import check_hogan_current_bounded_v1 as N
    _,cuts=matrix(raw,image)
    _,extra=world(raw,image)
    for key,row in extra.items():
        if key not in cuts or row[0].sp<cuts[key][0].sp:cuts[key]=row
    counts=Counter();readings=Counter()
    def clone(c,code):
        m=N.fork(c.memory);m.bundle=dict(m.bundle,raw=code)
        for slot,tag in enumerate(m.rawtags[:]):m.raw_page(slot,tag)
        q=N.NesMPU(memory=m,pc=c.pc)
        q.a,q.x,q.y,q.p,q.sp=c.a,c.x,c.y,c.p,c.sp
        return q
    for original,_ in cuts.values():
        for kind in('IRQ','busyNMI'):
            if kind=='IRQ'and original.p&4:continue
            before=(original.pc,original.sp,original.a,original.x,original.y,original.p)
            outcomes=[]
            for code in(raw,image):
                c=clone(original,code);m=c.memory
                for name in('writes','ram_writes','ppu_log','blocked'):getattr(m,name).clear()
                c.irq()if kind=='IRQ'else c.nmi()
                for _ in range(300000):
                    if(c.pc,c.sp)==before[:2]:break
                    assert m[c.pc]and c.disassemble[m[c.pc]][0]!='???',(kind,hex(c.pc),m.rawtags)
                    c.step()
                else:raise AssertionError((kind,'ISR bound',hex(c.pc)))
                assert(c.pc,c.sp,c.a,c.x,c.y,c.p)==before,(kind,'Foreground registers',hex(original.pc),before,(c.pc,c.sp,c.a,c.x,c.y,c.p))
                assert m[0xb]==original.memory[0xb],(kind,'Foreground M0 restore',hex(original.pc))
                assert m[0x15a:0x17b]==original.memory[0x15a:0x17b],(kind,'Foreground SMC restore',hex(original.pc))
                outcomes.append(c)
            a,b=outcomes
            assert list.__getitem__(a.memory,slice(0,0x8000))==list.__getitem__(b.memory,slice(0,0x8000)),(kind,'Native state')
            assert a.memory.ram==b.memory.ram and a.memory.rawtags==b.memory.rawtags,(kind,'WRAM/maps')
            assert a.memory.writes==b.memory.writes and a.memory.ppu_log==b.memory.ppu_log,(kind,'Ordered ISR writes')
            assert a.memory.chr_latches==b.memory.chr_latches
            assert not a.memory.blocked and not b.memory.blocked
            counts[kind]+=1;readings[kind,original.memory[0xb]]+=1
    return dict(passed=True,actual_ISR_cuts=dict(counts),changed_heads=len(cuts),
        foreground_AXYP_SP_M0_and_SMC_restored=True,old_new_ISR_state_and_ordered_writes_exact=True,
        M0_samples=[dict(kind=k,value=v,cuts=n)for(k,v),n in sorted(readings.items())],
        scope='Actual current IRQ and busy NMI, nativeMario renderer with empty audio queues and normal py65 B/U status image30. This proves per-cut restoration/equal ISR effects at the same foreground input, not all-owner initialized music M0 independence.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--stage',choices=('layout','world','matrix','interrupts'),default='layout')
    args=ap.parse_args();raw=ROM.read_bytes();image=compose(raw)
    stage=layout(raw,image)if args.stage=='layout'else world(raw,image)[0]if args.stage=='world'else interrupts(raw,image)if args.stage=='interrupts'else matrix(raw,image)[0]
    path=args.output/'receipt.json';outer=json.loads(path.read_text())
    result=outer.setdefault('empty_actor_1214',dict(stages={}))
    if result.get('candidate_SHA256')not in(None,H(image)):
        previous={key:result[key]for key in('parent_SHA256','candidate_SHA256','source_SHA256','stages')if key in result}
        result=dict(stages={},previous_local_proof=previous);outer['empty_actor_1214']=result
    result.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        qualified=False,installed=False,Mesen=False,ROM_files=0)
    result['stages'][args.stage]=stage
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps(dict(stage=args.stage,passed=True,parent=H(raw),candidate=H(image),
        cases=stage.get('cases'),used=program()[2],receipt_SHA256=H(path.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
