"""Shared attribute-aware carry renderer inside the existing native4 lease.

The existing Atr=0 fast loop keeps its per-cell instructions. A second loop
uses the same signed carry clipping for nonzero attributes. A local forced
palette hands that cell and the remaining record to the original generic
loop. No new state, actor scan, OAM order or music mapping is introduced.
Run CLI stages through the bounded runner; root owns native validation.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from unittest.mock import patch

import compose_shared_metasprite_loop_1129 as Base

ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='5240e50e301e9abf4e8567e41c92a88b6f9cb034ac64561e3215dd18e2bcc610'
START,END=0xb724,0xb7cd
H=lambda b:sha256(b).hexdigest()
off=lambda pc:16+4*8192+(pc&8191)
OLD_FAST=bytes.fromhex('98' '304d' 'a50a490105080506d048'
    '18b103100965079d03029037b00765079d0302b02e'
    '8818b103100965099d00029022b00765099d0002b019'
    '88b10329f39d020288b1039d0102e8e8e8e888d0c04c28bf88b84c62a64ce9a5')
assert len(OLD_FAST)==88
OLD=b'\xff'*4+OLD_FAST+b'\xff'*(END-START-92)

SOURCE='''
 tya
 bmi Clip4
 lda $0a
 eor #1
 ora $08
 bne Slow
 lda $06
 bne Attribute
Zero:
 clc
 lda ($03),y
 bpl ZeroPositiveX
 adc $07
 sta $0203,x
 bcc Clip4
 bcs ZeroContinueX
ZeroPositiveX:
 adc $07
 sta $0203,x
 bcs Clip4
ZeroContinueX:
 dey
 clc
 lda ($03),y
 bpl ZeroPositiveY
 adc $09
 sta $0200,x
 bcc Clip3
 bcs ZeroContinueY
ZeroPositiveY:
 adc $09
 sta $0200,x
 bcs Clip3
ZeroContinueY:
 dey
 lda ($03),y
 and #$f3
 sta $0202,x
 dey
 lda ($03),y
 sta $0201,x
 inx
 inx
 inx
 inx
 dey
 bne Zero
Done:
 clv
 jmp $a648
Clip4:
 dey
Clip3:
 jmp $a662
Slow:
 jmp $a5e9
Attribute:
 clc
 lda ($03),y
 bpl AttributePositiveX
 adc $07
 sta $0203,x
 bcc Clip4
 bcs AttributeContinueX
AttributePositiveX:
 adc $07
 sta $0203,x
 bcs Clip4
AttributeContinueX:
 dey
 clc
 lda ($03),y
 bpl AttributePositiveY
 adc $09
 sta $0200,x
 bcc Clip3
 bcs AttributeContinueY
AttributePositiveY:
 adc $09
 sta $0200,x
 bcs Clip3
AttributeContinueY:
 dey
 lda ($03),y
 bit $a66f
 bne LockedPalette
 ora $06
 and #$f3
 sta $0202,x
 dey
 lda ($03),y
 sta $0201,x
 inx
 inx
 inx
 inx
 dey
 bne Attribute
 beq Done
LockedPalette:
 jmp $a62c
'''


def program():
    code,labels=Base.Asm.assemble(SOURCE,START)
    assert len(code)<=END-START,(len(code),END-START)
    return code.ljust(END-START,b'\xea'),labels,len(code)


def guards(raw,reverse=False):
    code,_,_=program()
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    assert raw[off(START):off(END)]==(code if reverse else OLD),'Entire existing funded lease'
    assert raw[off(0xa5e2):off(0xa5e9)]==bytes.fromhex('c00890034c')+bytes((START&255 if reverse else 0x28,0xb7))
    for pc,data in ((0xa625,'b1032c6fa6f008a50629fc1103d002050629f39d0202'),
                    (0xa648,'8aac0b6cf00638ed086ca0008dde063860'),
                    (0xa662,'8888a9f89d00024c41a6'),(0xbf28,'b84c48a6')):
        wanted=bytes.fromhex(data)
        assert raw[off(pc):off(pc)+len(wanted)]==wanted,('Unchanged actual generic handoff',hex(pc))


def transform(raw,reverse=False):
    raw=bytes(raw);guards(raw,reverse)
    result=bytearray(raw)
    result[off(START):off(END)]=OLD if reverse else program()[0]
    result[off(0xa5e7)]=0x28 if reverse else START&255
    return bytes(result)


def compose(raw):
    assert H(raw)==PARENT
    return transform(raw)


def layout(raw,image):
    assert transform(image,True)==raw
    allowed=set(range(off(START),off(END)))|{off(0xa5e7)}
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b}
    assert changed and changed<=allowed
    assert raw[:16]==image[:16] and raw[1048592:]==image[1048592:]
    bank=raw[off(0xa000):off(0xa000)+8192]
    ingress=[]
    for index in range(len(bank)-2):
        pc=0xa000+index;target=bank[index+1]|bank[index+2]<<8
        if bank[index]in(0x20,0x4c,0x6c)and START<=target<END and not START<=pc<END:
            ingress.append([pc,bank[index],target])
    assert ingress==[[0xa5e6,0x4c,0xb728]]
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        used_bytes=program()[2],lease=[START,END],changed_bytes=len(changed),
        exact_inverse=True,new_state=0,header_and_all_CHR_exact=True,
        native4_literal_external_ingress=ingress,existing_lease_only=True,
        clip_V='A clipped signed low-byte addition has opposite-sign operands, so V=0. Header>=128 skips at least one further cell, which kills V before return.',
        source_SHA256=H(Path(__file__).read_bytes()),labels=program()[1])


def component(raw,image,stage):
    counts=Counter();hist=Counter();worst=[]
    def pair(kind,options,record=None):
        if record is None:
            results=[Base.fixture(q,**options)for q in(raw,image)]
        else:
            class Packet(Base.Memory):
                def __setitem__(self,key,value):
                    if isinstance(key,slice)and key.start==0x8000:value=record+value[len(record):]
                    return super().__setitem__(key,value)
            with patch.object(Base,'Memory',Packet):results=[Base.fixture(q,**options)for q in(raw,image)]
        a,b=results
        for field in('regs','OAM','scratch','cursor','writes'):
            assert a[field]==b[field],(kind,options,field,a[field],b[field])
        delta=a['cycles']-b['cycles'];counts[kind]+=1;hist[kind,delta]+=1
        if delta<0 and len(worst)<12:worst.append(dict(kind=kind,options=options,saved=delta))
    if stage=='attributes':
        for attr in range(256):
            for local in range(256):pair('all_attributes',dict(attr=attr,local_attr=local,count=4,active=1,rotation=248,flags=(attr+local)&255))
    elif stage=='coordinates':
        for attr in(0,0x83):
            for axis in('X','Y'):
                for origin in range(256):
                    for delta in range(256):
                        pair('all_'+axis+'_low_signed_carries_Atr'+str(attr),dict(x=origin if axis=='X'else 120,
                            y=origin if axis=='Y'else 180,dx=delta if axis=='X'else 0,
                            dy=delta if axis=='Y'else 0,attr=attr,count=4,active=delta&1,rotation=origin))
    else:
        for count in(1,2,3,4,8,31,63):
            for attr in(0,1,2,3,8,0x40,0x80,0xc3):
                for local in(0,3,0x20,0x23,0x40,0x80,0xff):
                    for pos in((120,180,0,1),(0,0,0,1),(255,255,0,1),(120,180,1,2)):
                        pair('typed_visible_and_clipped',dict(count=count,attr=attr,local_attr=local,
                            x=pos[0],y=pos[1],xh=pos[2],yh=pos[3],active=1,rotation=248))
        for header in(0,1,2,3,4,8,12,124,128,132,248,252,255):
            for cursor in range(256):
                for active in(0,1):pair('headers_capacity_rotation',dict(header=header,cursor=cursor,
                    count=max(1,header//4),attr=0x83,active=active,rotation=cursor,flags=cursor))
        for flags in range(256):
            for header in(4,8,128,252):
                for attr in(0,0x83):
                    for active in(0,1):pair('all_P_clip_and_high_headers',dict(flags=flags,header=header,
                        count=header//4,attr=attr,x=0,dx=255,y=255,dy=127,active=active,rotation=flags*7&255))
        rng=random.Random(1214)
        for index in range(2048):
            count=rng.choice((1,2,3,12,31,63))
            record=bytes((count*4,))+bytes(rng.randrange(256)for _ in range(count*4))
            pair('mixed_records',dict(count=count,x=rng.randrange(256),y=rng.randrange(256),
                xh=rng.choice((0,0,0,1,255)),yh=rng.choice((1,1,1,0,2)),
                attr=rng.randrange(256),active=index&1,rotation=rng.randrange(256),flags=rng.randrange(256)),record)
    return dict(passed=True,cases=dict(counts),total=sum(counts.values()),
        exact_AXYP_SP_scratch_cursor_and_ordered_writes=True,
        histogram=[dict(kind=k,saved=d,count=n)for(k,d),n in sorted(hist.items())],
        regression_examples=worst,scope='Real current shared renderer component; no Main/native/ISR claim.')


def world(raw,image):
    """Complete actual iterators, actor callees and OAM tails, without cold models."""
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
        for field,value in(('SprObject_X_Position',96),('SprObject_PageLoc',0),
            ('SprObject_Y_Position',112),('SprObject_Y_HighPos',1)):
            template[W.address(bundle,field)+slot]=value
    template[0x17b:0x200]=bytes((i*37+11)&255 for i in range(0x85))
    template[0x200:0x300]=bytes((i*19+7)&255 for i in range(256))
    cases=[]
    for entry in(0xa038,0xa155):
        for parity in(0,1):
            for count in(0,1,6,23):
                for pose in(1,0x67,0x6a,0x7d,0x8a):
                    for attr,flip in((0,0),(2,0),(0x83,0),(2,0x80)):
                        for clipped in(False,True):
                            cases.append((entry,parity,count,pose,attr,flip,clipped,None))
            for producer in(0x1b,0x1f,0x2b,0x2c):
                cases.append((entry,parity,0,0x67,2,0,False,producer))
    hist=Counter();cuts={};minimum=255
    for entry,parity,count,pose,attr,flip,clipped,producer in cases:
        outcomes=[]
        for raw_code in(raw,image):
            m=N.fork(template);m.bundle=dict(m.bundle,raw=raw_code);m.raw_page(1,0x84)
            N.put(m,SpriteShuffleOffset=7,FrameCounter=parity)
            for slot in range(1,count+1):
                m[0x6e1+slot]=pose
                m[W.address(bundle,'SprObject_SprAttrib')+slot]=attr
                if slot<7:m[W.address(bundle,'ObjectVerticalFlip')+slot]=flip
                if clipped:
                    m[W.address(bundle,'SprObject_X_Position')+slot]=253
                    m[W.address(bundle,'SprObject_Y_Position')+slot]=250
            if producer is not None:
                N.put(m,ObjectOffset=1)
                for field,value in(('Enemy_Flag',1),('Enemy_ID',producer),('Enemy_State',0),
                    ('Enemy_X_Position',180),('Enemy_PageLoc',0),('Enemy_Y_Position',96),('Enemy_Y_HighPos',1)):
                    m[W.address(bundle,field)+1]=value
                N.invoke(m,'InitEnemyObject',x=1)
                if producer<0x23:
                    N.invoke(m,'ProcFirebar',x=1)
                    assert N.get(m,'FirebarPartCount',1)in(6,12)
                m[W.address(bundle,'Enemy_Y_Position')+2]=144
                N.put(m,Enemy_Rel_XPos=144)
                N.invoke(m,'SetupFloateyNumber',a=3,x=2)
                assert N.get(m,'FloateyNum_Control',2)>0
            c=N.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x31,224
            c.stPushWord(0x5aff)
            for field in('writes','ram_writes','ppu_log','blocked'):getattr(m,field).clear()
            for _ in range(100000):
                if(c.pc,c.sp)==(0x5b00,224):break
                if raw_code is image and START<=c.pc<END:
                    key=c.pc,c.p&4
                    if key not in cuts or c.sp<cuts[key][0].sp:
                        q=N.NesMPU(memory=N.fork(m),pc=c.pc)
                        q.a,q.x,q.y,q.p,q.sp=c.a,c.x,c.y,c.p,c.sp
                        cuts[key]=(q,(0x5b00,224))
                minimum=min(minimum,c.sp)
                assert m[c.pc]and c.disassemble[m[c.pc]][0]!='???',(entry,producer,hex(c.pc))
                c.step()
            else:raise AssertionError(('World bound',hex(c.pc)))
            outcomes.append(c)
        a,b=outcomes;label=entry,parity,count,pose,attr,flip,clipped,producer
        assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(label,'AXYP/SP')
        for lo,hi in((0,0x17b),(0x101+224,0x8000)):
            assert bytes(list.__getitem__(a.memory,slice(lo,hi)))==bytes(list.__getitem__(b.memory,slice(lo,hi))),(label,'Native state',lo)
        assert a.memory.ram==b.memory.ram and a.memory.rawtags==b.memory.rawtags,(label,'WRAM/maps')
        assert a.memory.chr_latches==b.memory.chr_latches and a.memory.ppu_log==b.memory.ppu_log,(label,'PPU')
        assert[(at,v)for at,v in a.memory.writes if not 0x17b<=at<0x101+224]==[(at,v)for at,v in b.memory.writes if not 0x17b<=at<0x101+224],(label,'Ordered writes')
        assert not a.memory.blocked and not b.memory.blocked
        kind='producer_'+format(producer,'02x')if producer is not None else ('clipped'if clipped else 'visible')
        hist[kind,count,pose,attr,a.processorCycles-b.processorCycles]+=1
    return dict(passed=True,cases=len(cases),minimum_SP=minimum,changed_heads=len(cuts),
        histogram=[dict(kind=k,actors=n,pose=p,attribute=a,saved=d,count=c)for(k,n,p,a,d),c in sorted(hist.items())],
        exact_complete_AXYP_SP_native_WRAM_maps_and_ordered_writes=True,
        scope='Typed complete native world draw, real firebar/lift/floaty producers. No cold/Main/music/NMI claim.'),cuts


def interrupts(raw,image):
    """Actual current IRQ at every reached changed head in the world matrix."""
    import check_hogan_current_bounded_v1 as N
    _,cuts=world(raw,image);count=0
    def clone(c,code):
        m=N.fork(c.memory);m.bundle=dict(m.bundle,raw=code)
        for slot,tag in enumerate(m.rawtags[:]):m.raw_page(slot,tag)
        q=N.NesMPU(memory=m,pc=c.pc)
        q.a,q.x,q.y,q.p,q.sp=c.a,c.x,c.y,c.p,c.sp
        return q
    for original,_ in cuts.values():
        if original.p&4:continue
        outcomes=[];before=(original.pc,original.sp,original.a,original.x,original.y,original.p)
        for code in(raw,image):
            c=clone(original,code);m=c.memory
            for name in('writes','ram_writes','ppu_log','blocked'):getattr(m,name).clear()
            c.irq()
            for _ in range(300000):
                if(c.pc,c.sp)==before[:2]:break
                assert m[c.pc]and c.disassemble[m[c.pc]][0]!='???',('Actual IRQ',hex(c.pc),m.rawtags)
                c.step()
            else:raise AssertionError(('Actual IRQ bound',hex(c.pc)))
            assert(c.pc,c.sp,c.a,c.x,c.y,c.p)==before,('IRQ foreground registers',hex(original.pc))
            assert bytes(list.__getitem__(m,slice(0,0x100)))==bytes(list.__getitem__(original.memory,slice(0,0x100))),('IRQ foreground zero page',hex(original.pc))
            assert m[0x15a:0x17b]==original.memory[0x15a:0x17b],('IRQ foreground SMC',hex(original.pc))
            outcomes.append(c)
        a,b=outcomes
        assert list.__getitem__(a.memory,slice(0,0x8000))==list.__getitem__(b.memory,slice(0,0x8000))
        assert a.memory.ram==b.memory.ram and a.memory.rawtags==b.memory.rawtags
        assert a.memory.writes==b.memory.writes and a.memory.ppu_log==b.memory.ppu_log
        assert a.memory.chr_latches==b.memory.chr_latches
        assert not a.memory.blocked and not b.memory.blocked
        count+=1
    return dict(passed=True,actual_IRQ_cuts=count,changed_heads=len(cuts),
        foreground_AXYP_SP_zero_page_SMC_restored=True,old_new_ISR_state_and_ordered_writes_exact=True,
        scope='Actual current IRQ with initialized native Mario renderer fixture and empty audio queues; no all-owner NMI claim.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--stage',choices=('layout','component','attributes','coordinates','world','irq'),default='layout')
    args=ap.parse_args();raw=ROM.read_bytes();image=compose(raw)
    path=args.output/'receipt.json'
    result=json.loads(path.read_text())if path.exists()else dict(stages={})
    if result.get('candidate_SHA256')not in(None,H(image)):
        result=dict(stages={},previous_prototype=dict(candidate_SHA256=result['candidate_SHA256'],
            passed_case_total=sum(s.get('total',0)for s in result['stages'].values())))
    stage=layout(raw,image)if args.stage=='layout'else world(raw,image)[0]if args.stage=='world'else interrupts(raw,image)if args.stage=='irq'else component(raw,image,args.stage)
    result.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        qualified=False,installed=False,Mesen=False,ROM_files=0)
    result['stages'][args.stage]=stage
    args.output.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(dict(stage=args.stage,passed=True,parent=H(raw),candidate=H(image),
        cases=stage.get('total'),used=program()[2],receipt_SHA256=H(path.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
