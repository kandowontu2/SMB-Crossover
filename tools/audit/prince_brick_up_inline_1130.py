"""Admit running Up at exposed brick lips through the original standing reach.

Real floor, exposure and two-row clearance precede BD06/AAB8/A413. The fixed
private span owns its hold latch; no action result or native coordinate is forced.
"""
import argparse,json
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import prince_brick_climb_combined_1130 as Base
import check_prince_near_floor_up_1129 as Check
import compose_prince_near_floor_up_1129 as Near
import prince_packet_optimal_1129 as Optimal

Contact,Loader,H=Base.Contact,Base.Loader,Base.H
PARENT=Base.CANDIDATE
CANDIDATE='0a6efa461bdd74c75c885e9d198e1597627f3189e0f99ed988861208a6cbecd9'
HOLD_LATCH=0xABA9
PROBE='''Facing:
 lda $c615
 beq Left
Right:
 lda $c615
 bpl OriginalTrampoline
 ldx #0
 lda #14
 bne Probe
Left:
 ldx #$ff
 lda #$f8
Probe:
 ; The immediately preceding real-floor LSR/BCS proof retained C1.
 adc Player_X_Position
 sta CapColumn
 txa
 adc Player_PageLoc
 sta CapPage
'''
BRICK='''BrickCap:
 lda $c615
 jne Higher
 ; FindCap can reach this leaf only with X4,3,2,1. Four-high is X1.
 dex
 jne Ordinary
 tya
 pha
 jsr CeilingClear
 bcs BrickFailure
 lda CapColumn
 clc
 adc #16
 sta CapColumn
 bcc BrickNextPage
 inc CapPage
BrickNextPage:
 jsr ColumnAddress
 pla
 tay
 jsr SolidTile
 jcs Ordinary
 jsr CeilingClear
 jcs Ordinary
 jmp StandingInitializer
BrickFailure:
 pla
 jmp Ordinary
'''
@lru_cache(maxsize=8)
def recipe(gap=None):
    if gap is None:
        variants=[recipe(0)]
        selected=min(variants,key=lambda q:q[1]['mixed_packed'])
        return selected[0],dict(selected[1],layout_measured=[dict(gap=q[1]['layout_gap'],
            private_packed=q[1]['mixed_packed'])for q in variants])
    placement,direct_resume='Ordinary',True
    parent,parts,_,_,_,_,near,bundle,*_=Contact.context()
    private=parts[3]
    hook,_,grab,_=Contact.Cache.Admit.context(parent)
    fields={n:Loader.Pipe.Cold.W.address(bundle,n)for n in('Player_X_Position','Player_PageLoc')}
    fields.update({n:grab[n]for n in('CapColumn','ColumnAddress','CeilingClear','SolidTile','ReadTile')})
    fields.update(CapPage=grab['CapColumn']+1,StandingRow=grab['CapColumn']+2,
        FlushUpLatch=HOLD_LATCH)
    fields.update({n:Loader.Pipe.Cold.W.address(bundle,n)for n in Contact.Cache.Admit.Grab.Play.CONTROL_SYMBOLS})
    ordinary_at=near['Ordinary']-0xA000
    assert private[ordinary_at]==0x4C
    fields['OriginalResume']=int.from_bytes(private[ordinary_at+1:ordinary_at+3],'little')
    old_guard_resume=int.from_bytes(private[-2:],'little')
    old_guard=old_guard_resume-3
    assert private[-3]==0x4C and private[old_guard-0xA000]==0x4C
    recovery=int.from_bytes(private[old_guard-0xA000+1:old_guard-0xA000+3],'little')
    fields['ExistingRecovery']=recovery
    recovery_fields={n:Loader.Pipe.Cold.W.address(bundle,n)for n in('Player_State','Player_Y_Position')}
    recovery_fields.update(StandingRow=fields['StandingRow'],GroundedReach=near['GroundedReach'],
        GuardResume=old_guard_resume)
    recovery_old,_=Loader.Pipe.Cold.Lift.assemble(Contact.Parent.SOURCE,recovery_fields,recovery)
    assert private[recovery-0xA000:]==recovery_old
    recovery_source=Contact.Parent.SOURCE
    source=Near.SOURCE.replace('FlushUpLatch:\n','')
    old_probe='''Facing:
 lda $c615
 beq Left
Right:
 lda $c615
 jpl Ordinary
 lda #15
 bne Probe
Left:
 lda #0
Probe:
 clc
 adc Player_X_Position
 sta CapColumn
 lda Player_PageLoc
 adc #0
 sta CapPage'''
    new_probe=PROBE.strip().replace('bpl OriginalTrampoline','jpl Ordinary')
    assert source.count(old_probe)==1
    source=source.replace(old_probe,new_probe)
    # The floor owns its temporary column until its query finishes. Compute
    # the hand afterward, avoiding a save/restore of the same two bytes.
    assert source.count(new_probe)==1
    source=source.replace(' cmp #8\n beq Facing\n cmp #9\n beq Right',
        ' cmp #8\n beq FloorStart\n cmp #9\n beq InputRight')
    source=source.replace(' jmp Left\n'+new_probe,
        ''' jmp FloorStart
InputRight:
 lda $c615
 jpl Ordinary
FloorStart:''')
    save_column=''' lda CapColumn
 pha
 lda CapPage
 pha
'''
    restore_column=''' pla
 sta CapPage
 pla
 sta CapColumn
 jcc Ordinary'''
    assert source.count(save_column)==1 and source.count(restore_column)==1
    source=source.replace(save_column,'').replace(restore_column,
        ' jcc Ordinary\n'+new_probe.replace('Facing:','HandFacing:').replace('Right:\n lda $c615\n',''))
    old_input=''' lda SavedJoypad1Bits
 cmp #8
 beq FloorStart
 cmp #9
 beq InputRight
 cmp #10
 jne Ordinary
 lda $c615
 jne Ordinary
 jmp FloorStart
InputRight:
 lda $c615
 jpl Ordinary
FloorStart:'''
    new_input=''' lda SavedJoypad1Bits
 cmp #8
 beq FloorStart
 lda $c615
 clc
 adc #10
 cmp SavedJoypad1Bits
 jne Ordinary
FloorStart:'''
    assert source.count(old_input)==1
    source=source.replace(old_input,new_input)
    old_near=''' lda CapColumn
 and #15
 ldx $c615
 bne RightNear
 cmp #12
 jcc Ordinary
 bcs Near
RightNear:
 cmp #4
 jcs Ordinary
Near:
 lda CapColumn
 and #$f0
 sta CapColumn
 jsr ColumnAddress
 lda StandingRow
 sec
 sbc #16
 tay
 ldx #4'''
    new_near=''' lda $c615
 beq Near
 lda CapColumn
 and #15
 cmp #4
 jcs Ordinary
Near:
 jsr ColumnAddress
 lda StandingRow
 sbc #15
 tay
 ldx #4'''
    assert source.count(old_near)==1
    source=source.replace(old_near,new_near)
    old_material='''FindCap:
 jsr ReadTile
 and #$fd'''
    assert source.count(old_material)==1
    source=source.replace(old_material,'''FindCap:
 jsr ReadTile
 cmp #$51
 jeq BrickCap
 and #$fd''')
    # Newly usable left-hand pipe fractions must pass the same actual room
    # proof as the new brick path. Right-hand controls remain unchanged.
    left_pipe=' lda $c615\n beq Initialize\n bne Higher'
    assert source.count(left_pipe)==1
    source=source.replace(left_pipe,' lda $c615\n beq BrickCap\n bne Higher')
    assert source.count('Initialize:\n')==1
    source=source.replace('Initialize:\n',BRICK+'Initialize:\n')
    action_gate=' lda $c616\n beq GroundedReach'
    assert source.count(action_gate)==1
    source=source.replace(action_gate,'StandingInitializer:\n'+action_gate)
    source=source.replace('StandingInitializer:\n lda $c616',
        'StandingInitializer:\n jmp ExistingRecovery\nRecoveryResume:')
    native_import=''' lda Player_X_Position
 clc
 adc #8
 sta $c60f
 lda Player_PageLoc
 adc #0
 sta $c610'''
    assert source.count(native_import)==1
    # The preceding unchanged eligibility gate admits only0/1/30/32.
    # Thus the existing action10-only host mirror is inert and its authentic
    # native-to-source import performs these exact same sixteen bytes.
    source=source.replace(native_import,' jsr $a033')
    if placement!='Initialize':
        assert source.count(BRICK)==1
        source=source.replace(BRICK,'')
        anchor=placement+':\n'
        assert source.count(anchor)==1
        source=source.replace(anchor,BRICK+anchor)
    if direct_resume:
        final='Ordinary:\n jmp OriginalResume'
        assert source.count(final)==1
        source=source.replace(final,'').replace('Ordinary','OriginalResume')
        source=source.replace(' bne FindCap\n beq OriginalResume',
            ' bne FindCap\n jmp OriginalResume')
    gate=' jmp OriginalResume\nHeldUp:'
    assert source.count(gate)==1
    source=source.replace(gate,' jmp OriginalResume\n'+(' brk\n'*gap)+'HeldUp:')
    # Shorten only proven in-range branches, optionally through an existing
    # JMP to the same destination. Every source label and ingress is emitted
    # again; the fixed final latch address remains unchanged.
    inverse={'jeq':'bne','jne':'beq','jcc':'bcs','jcs':'bcc','jpl':'bmi','jmi':'bpl'}
    direct={'jeq':'beq','jne':'bne','jcc':'bcc','jcs':'bcs','jpl':'bpl','jmi':'bmi'}
    for pseudo,branch in tuple(direct.items()):
        inverse[branch]=inverse[pseudo]
        direct[branch]=branch
    lines=source.splitlines(); choices={}; branches={};stubs={}
    for i,line in enumerate(lines):
        words=line.strip().split()
        if words and words[0] in inverse:branches[i]=words
        if len(words)==2 and words[0]=='jmp':stubs[i]=words[1]
    def emit():
        out=[]
        for i,line in enumerate(lines):
            if i in branches:
                op,target=branches[i]
                out.append(f'Branch{i}:')
                if i in choices:out.append(f' {direct[op]} {choices[i]}')
                else:out.extend((f' {inverse[op]} Skip{i}',f'LongJump{i}:',f' jmp {target}',f'Skip{i}:'))
            else:
                if i in stubs:out.append(f'Jump{i}:')
                out.append(line)
        return '\n'.join(out)
    start=near['FlushUpControls']
    active_private=Base.components(parent)[0][3]
    old_latch=near['FlushUpLatch'].to_bytes(2,'little')
    absolute_ops={0x0D,0x0E,0x19,0x1D,0x1E,0x20,0x2C,0x2D,0x2E,0x39,0x3D,0x3E,
        0x4C,0x4D,0x4E,0x59,0x5D,0x5E,0x6C,0x6D,0x6E,0x79,0x7D,0x7E,
        0x8C,0x8D,0x8E,0x99,0x9D,0xAC,0xAD,0xAE,0xB9,0xBC,0xBD,0xBE,
        0xCC,0xCD,0xCE,0xD9,0xDD,0xDE,0xEC,0xED,0xEE,0xF9,0xFD,0xFE}
    latch_readers=[]
    for at in range(len(active_private)-2):
        if not start<=at+0xA000<=near['FlushUpLatch'] and active_private[at]in absolute_ops and active_private[at+1:at+3]==old_latch:
            latch_readers.append(at+0xA000)
    assert not latch_readers,latch_readers
    for _ in range(len(branches)+1):
        code,labels=Loader.Pipe.Cold.Lift.assemble(emit(),fields,start)
        changed=False
        for i,(_,target)in branches.items():
            if i in choices:continue
            candidates=[target]+[f'Jump{j}'for j,t in stubs.items()if t==target]
            for candidate in candidates:
                if -128<=labels.get(candidate,fields.get(candidate,0))-labels[f'Branch{i}']-2<=127:
                    choices[i]=candidate;changed=True;break
        if not changed:break
    end=near['FlushUpLatch']+1
    def measured():
        body,names=Loader.Pipe.Cold.Lift.assemble(emit(),fields,start)
        if len(body)>end-start-1:return None
        padded=body.ljust(end-start,b'\0')
        blob=active_private[:start-0xA000]+padded+active_private[end-0xA000:]
        adapted=dict(recovery_fields,GroundedReach=names['GroundedReach'],GuardResume=names['RecoveryResume'])
        helper,_=Loader.Pipe.Cold.Lift.assemble(recovery_source,adapted,recovery)
        helper=helper.ljust(len(recovery_old),b'\0')
        spot=recovery-0xA000
        blob=blob[:spot]+helper+blob[spot+len(helper):]
        return len(Loader.Pipe.Packet.encode(blob)),body,names
    best=measured();assert best
    initial_packed=best[0]
    # Freeze the measured winner: repeated long JMPs encode better for these
    # two conditions. Locate them semantically rather than by source row.
    frozen=[]
    for previous,op in(('cmp #32','jne'),('cmp #6','jeq')):
        found=[i for i,words in branches.items()if words==[op,'OriginalResume']
            and lines[i-1].strip()==previous]
        assert len(found)==1
        choices.pop(found[0]);frozen+=found
    best=measured();assert best
    mixed_changes=[(i,None)for i in frozen]
    for _ in range(4):
        if best[0]<=2600:break
        winner=None
        for i,(_,target)in branches.items():
            if i in frozen:continue
            prior=choices.get(i)
            for candidate in[None,target]+[f'Jump{j}'for j,t in stubs.items()if t==target]:
                if candidate==prior:continue
                if candidate is None:choices.pop(i,None)
                else:choices[i]=candidate
                try:trial=measured()
                except AssertionError:trial=None
                if prior is None:choices.pop(i,None)
                else:choices[i]=prior
                if trial and trial[0]<best[0]and(winner is None or trial[0]<winner[0]):
                    winner=(trial[0],i,candidate,trial)
        if winner is None:break
        _,i,candidate,best=winner
        if candidate is None:choices.pop(i,None)
        else:choices[i]=candidate
        mixed_changes.append((i,candidate))
    _,code,labels=best
    assert len(code)<=end-start-1,(len(code),end-start)
    emitted=len(code)
    assert start+emitted<=HOLD_LATCH<near['FlushUpLatch']
    assert code[-3:]==bytes((0x4C,fields['OriginalResume']&255,fields['OriginalResume']>>8))
    # All branches use emitted labels; no label falls in this interval. The
    # only data reference there is the separate final zero latch. Existing
    # external ingresses are checked below against actual code, not padding.
    padding=end-start-emitted-1
    candidates={'zero':bytes(padding)}
    padded=[]
    adapted=dict(recovery_fields,GroundedReach=labels['GroundedReach'],GuardResume=labels['RecoveryResume'])
    helper,_=Loader.Pipe.Cold.Lift.assemble(recovery_source,adapted,recovery)
    helper=helper.ljust(len(recovery_old),b'\0')
    for name,tail in candidates.items():
        body=code+tail+bytes(1)
        blob=active_private[:start-0xA000]+body+active_private[end-0xA000:]
        spot=recovery-0xA000;blob=blob[:spot]+helper+blob[spot+len(helper):]
        padded.append((len(Loader.Pipe.Packet.encode(blob)),name,body))
    _,padding_name,code=min(padded,key=lambda q:q[0])
    at=Loader.Pipe.Cold.W.location(bundle,'BlockBufferAddr')
    assert parent[at:at+2]==bytes((0,208))
    recovery_fields.update(GroundedReach=labels['GroundedReach'],GuardResume=labels['RecoveryResume'])
    recovery_new,_=Loader.Pipe.Cold.Lift.assemble(recovery_source,recovery_fields,recovery)
    recovery_new=recovery_new.ljust(len(recovery_old),b'\0')
    assert len(recovery_old)==len(recovery_new)
    expected=recovery_old
    for old,new in((near['GroundedReach'],labels['GroundedReach']),
                    (old_guard_resume,labels['RecoveryResume'])):
        before=bytes((0x4C,old&255,old>>8));after=bytes((0x4C,new&255,new>>8))
        assert expected.count(before)==1
        expected=expected.replace(before,after)
    assert recovery_new==expected
    return ((start-0xA000,private[start-0xA000:end-0xA000],code),
        (recovery-0xA000,recovery_old,recovery_new)),dict(
        origin=start,limit=end,worker_bytes=emitted,fixed_bytes=end-start,placement=placement,layout_gap=gap,
        direct_resume=direct_resume,
        shortened_branches=len(choices),added_private_bytes=0,labels=labels,
        hold_latch=HOLD_LATCH,old_hold_latch=near['FlushUpLatch'],outside_latch_readers=latch_readers,
        unreachable_padding=dict(bytes=padding,selected=padding_name,
            measured=[dict(mode=name,private_packed=cost)for cost,name,_ in padded]),
        all_short_packed=initial_packed,mixed_packed=best[0],mixed_changes=mixed_changes,
        new_material=0x51,original_four_high_gate_retained=True,
        supported_recovery49=dict(entry=recovery,retargeted_only=True,exact_equality_opcode=False,
            original_guard=old_guard,guard_resume=labels['RecoveryResume'],
            grounded_reach=labels['GroundedReach']),
        brick_clearance='existing CeilingClear twice, exposed native outside column via SolidTile',
        native_00_D0_column_carry_clear=True,original_standing_projection_and_reach=True)


def components(raw,base_parts=None,reverse=False):
    core,metadata,state,private=Loader.extract(raw)[0]if base_parts is None else base_parts
    edits,proof=recipe()
    for at,a,b in edits:
        before,after=(b,a)if reverse else(a,b)
        assert private[at:at+len(before)]==before,(hex(at+0xA000),before.hex())
        private=private[:at]+after+private[at+len(before):]
    return (core,metadata,state,private),proof


def compose(parent):
    assert H(parent)==PARENT
    image=repack(parent,components(parent)[0])
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def repack(raw,parts):
    """Portable mount, retaining native banks and the unchanged real decoder."""
    metadata=parts[1]
    packed,proof=Optimal.encode_with_proof(metadata)
    assert Optimal.decode(packed,len(metadata))==metadata
    original=Loader.Pipe.Packet.encode
    def encode(data):
        data=bytes(data)
        if data==metadata:return packed
        return original(data)
    with patch.object(Loader.Pipe.Packet,'encode',encode):
        return Loader.repack(raw,parts,Loader.extract(raw)[1])


def inverse(image):
    image=Loader.repack(image,components(image,reverse=True)[0],Loader.extract(image)[1])
    assert H(image)==PARENT
    return image


def static_extents(image):
    private=Loader.extract(image)[0][3]
    return tuple((1,at,private[at:at+len(b)])for at,_,b in recipe()[0])


def block(xx,yy):
    return 0x300+((xx//256)&1)*208+((yy-32)//16)*16+((xx//16)&15)


def control_labels():
    return dict(Contact.context()[6],FlushUpLatch=HOLD_LATCH)


def step(parts,*,x=1280,side=2,edge=1280,top=144,covered=False,
         extended=False,tile=0x51,action=1,pad=8,edits=(),ground=0,hp=4,
         mode=1,pose=5,y=176,foot=208,source_y=128):
    N,mem=Contact.model(parts,edge=edge,top=top,covered=covered,extended=extended)
    if tile!=0x51:
        mem[block(edge-16,top)]=tile
    for xx,yy,value in edits:mem[block(xx,yy)]=value
    mem.ram[2][0x6CF]=hp;N.put(mem,Player_State=ground)
    return Check.step(N,mem,control_labels(),side,action=action,mode=mode,
        y=y,foot=foot,source_y=source_y,pose=pose,pad=pad,x=x)


def check(parent,parts):
    admitted=[];blocked=[];pipe=[]
    for x in(1279,1280,1283):
        q=step(parts,x=x)
        assert q['admitted']and q['final_action']==8,q
        assert q['calls']==['0xbd06','0xaab8']and q['final_foot']==208,q
        admitted.append(q)
    for options in(dict(covered=True),dict(extended=True),dict(tile=0),dict(tile=0x50)):
        q=step(parts,**options)
        assert q['final_action']not in(8,10,24),q
        blocked.append(q)
    old=Loader.extract(parent)[0]
    for side in(1,2):
        for x in((897,896,898)if side==1 else(943,944,946)):
            N,mem=Contact.Parent.Motion.Geometry._model(parent,parts,left=912,top=144,layout='pipe')
            q=Check.step(N,mem,control_labels(),side,action=1,mode=1,
                y=176,foot=208,source_y=128,pose=5,pad=8,x=x)
            if q['admitted']:assert q['final_action']in(8,24),q
            pipe.append(q)
    return dict(passed=True,brick=admitted,blocked_no_grab=blocked,pipe_admissions=pipe,
        scope='Actual original standing initializer/reach under declared terrain; root owns Mesen',Mesen=False)


def qualify(parent,parts):
    proof=check(parent,parts);positive=[];negative=[];pipe_room=[]
    for edge in(1280,512,496):
        for delta in(-1,0,3,6):
            q=step(parts,edge=edge,x=edge+delta)
            assert q['admitted']and q['final_action']==8 and q['SP']==222,q
            positive.append(q)
    for edits in(((1264,128,0x51),),((1264,112,0x51),),
                  ((1280,144,0x51),),((1280,128,0x51),),
                  ((1280,112,0x51),),((1280,208,0),)):
        q=step(parts,edits=edits)
        assert not q['admitted']and not q['calls']and q['SP']==219,(edits,q)
        negative.append(dict(edits=edits,result=q))
    for options in(dict(pad=0),dict(pad=2),dict(pad=9),dict(pad=128),
                   dict(pad=136),dict(action=7),dict(action=13),dict(action=20),
                   dict(action=28),dict(action=47),dict(x=1300),dict(top=160)):
        q=step(parts,**options)
        assert not q['admitted']and not q['calls']and q['SP']==219,(options,q)
        negative.append(dict(options=options,result=q))
    for options in(dict(),dict(ground=2),dict(hp=0),dict(foot=209),
                   dict(y=174,foot=206,source_y=126)):
        q=step(parts,action=49,mode=255,pose=112,**options)
        assert q['admitted']==(not options),q
        if q['admitted']:positive.append(q)
        else:negative.append(dict(options=options,result=q))
    guard_pairs=0
    for y in range(256):
        for foot in range(256):
            for row in range(256):
                assert (y==row and((foot-32)&255)==row)==(((foot-32)&255)==y and((foot-32)&255)==row)
                guard_pairs+=1
    recovery_pipes=[]
    for side in(1,2):
        for ground,hp in((0,4),(2,4),(0,0)):
            N,mem=Contact.Parent.Motion.Geometry._model(parent,parts,left=912,top=144,layout='pipe')
            N.put(mem,Player_State=ground);mem.ram[2][0x6CF]=hp
            q=Check.step(N,mem,control_labels(),side,action=49,mode=255,
                y=176,foot=208,source_y=128,pose=112,pad=8)
            assert q['admitted']==(ground==0 and hp>0),q
            recovery_pipes.append(q)
    q=step(parts,pad=10)
    assert q['admitted']and q['final_action']==8,q
    positive.append(q)
    for xx,yy in((928,128),(928,112),(944,144),(944,128),(944,112)):
        N,mem=Contact.Parent.Motion.Geometry._model(parent,parts,left=912,top=144,layout='pipe')
        mem[block(xx,yy)]=0x51
        q=Check.step(N,mem,control_labels(),2,action=1,mode=1,
            y=176,foot=208,source_y=128,pose=5,pad=8,x=944)
        assert not q['admitted']and not q['calls'],((xx,yy),q)
        pipe_room.append(dict(blocked=(xx,yy),result=q))
    N,mem=Contact.model(parts);mem.ram[2][0x6CF]=4
    def held(pad):return Check.step(N,mem,control_labels(),2,action=1,mode=1,
        y=176,foot=208,source_y=128,pose=5,pad=pad,x=1280)
    sequence=[held(8),held(8),held(0),held(8)]
    assert [q['admitted']for q in sequence]==[True,False,False,True],sequence
    assert [q['latch']for q in sequence]==[1,1,0,1],sequence
    for facing in(0,255):
        for pad in range(256):
            original=pad==8 or pad==(9 if facing else 10)
            compact=pad==8 or pad==((facing+10)&255)
            assert original==compact,(facing,pad)
    for y in range(256):
        for row in range(256):assert (y==row)==((y^row)==0)
    start,end=recipe()[1]['origin'],recipe()[1]['limit']
    extra=recipe()[1]['supported_recovery49']['entry']
    absolute=[];far=[];private=parts[3]
    for at in range(len(private)-2):
        target=int.from_bytes(private[at+1:at+3],'little')
        if not start<=0xA000+at<end and private[at]in(0x20,0x4C)and start<=target<end:
            assert target<start+recipe()[1]['worker_bytes'],(hex(at+0xA000),hex(target))
            assert target==start or extra<=0xA000+at<extra+len(recipe()[0][1][2]),(hex(at+0xA000),hex(target))
            absolute.append((at+0xA000,target))
    for bank,blob in enumerate((*Loader.extract(parent)[0],parent[16:16+128*8192])):
        for at in range(len(blob)-14):
            if blob[at]==blob[at+5]==0xA9 and blob[at+2:at+5]==bytes.fromhex('8d6c01')and blob[at+7:at+10]==bytes.fromhex('8d6d01')and blob[at+10:at+12]==bytes((0xA9,1))and blob[at+12]in(0x20,0x4C)and blob[at+13:at+15]==bytes.fromhex('5a01'):
                target=blob[at+1]+256*blob[at+6]
                if start<=target<end:
                    assert target==start,(bank,hex(at),hex(target))
                    far.append((bank,at,target))
    old=Loader.extract(parent)[0]
    assert old[:3]==parts[:3] and len(old[3])==len(parts[3])
    at,last=start-0xA000,end-0xA000
    restored=components(parent,base_parts=parts,reverse=True)[0]
    assert restored==old
    proof.update(page_cross_original_grabs=positive,protected=negative,
        recovery49_pipe_controls=recovery_pipes,recovery49_guard_equivalence=guard_pairs,
        blocked_left_pipe_room=pipe_room,hold_release_repress=sequence,
        valid_facing_input_equivalence=512,absolute_ingresses=absolute,
        direct_FarCall_ingresses=far,unchanged_other_three_decoded_streams=True,
        fixed_private_span=True,owned_hold_latch=HOLD_LATCH)
    return proof


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--verify-only',action='store_true')
    ap.add_argument('--qualify',action='store_true')
    args=ap.parse_args()
    parent=Path('build/prince-brick-climb-combined-1130/candidate.nes').read_bytes()
    assert H(parent)==PARENT
    parts,proof=components(parent)
    proof['CPU']=(qualify if args.qualify else check)(parent,parts)
    proof['metadata_encoding']=Optimal.encode_with_proof(parts[1])[1]
    proof.update(parent_SHA256=H(parent),source_SHA256=H(Path(__file__).read_bytes()),Mesen=False)
    args.output.mkdir(exist_ok=True)
    try:image=compose(parent)
    except AssertionError as error:
        proof['carrier_bound']=str(error);proof['buildable_ROM']=False
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
        print(json.dumps(proof),flush=True);return
    assert inverse(image)==parent
    proof.update(candidate_SHA256=H(image),payload_bytes=Loader.extract(image)[3],inverse_exact=True)
    if args.verify_only:assert (args.output/'candidate.nes').read_bytes()==image
    else:(args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()if k not in('labels','CPU')}),flush=True)


if __name__=='__main__':main()
