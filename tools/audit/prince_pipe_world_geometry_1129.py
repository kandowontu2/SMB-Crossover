"""Portable pipe-wall query adaptation for native16px movement geometry.

Keep genuine reach/hang/climb queries and non-pipe materials unchanged. A
normal movement query at a real nearby native pipe gets the actual exposed
floor under the body, or empty air, while the native swept side probe owns
horizontal solidity. No controller-driven approach or forced climb action.
"""

from functools import lru_cache

import compose_prince_swept_reach_1129 as Combined
import compose_prince_export_pipe_sweep_1129 as Sweep
import prince_stable_contact_1129 as Assemble

Loader,H=Combined.Loader,Combined.H
WORLD=0xBDE5
SHIM=0xA666
WORLD_OLD=bytes.fromhex('088a4898482052c58e8cc08e8ec08e98c0')
SHIM_OLD=bytes((0xEA,))*20
SHIM_NEW=WORLD_OLD+bytes.fromhex('4cf6bd')

SOURCE=r'''
PipeWorldGeometry:
 php
 txa
 pha
 tya
 pha
 lda #OriginalLow
 sta $016c
 lda #OriginalHigh
 sta $016d
 lda #3
 jsr $015a
 sta $c0a0
 cmp #20
 jne Done
 lda $c082
 jne Done
 lda $c07c
 cmp $c083
 jne Done
 lda $c6cf
 jeq Done
 lda $c618
 cmp #2
 jeq Done
 cmp #6
 jeq Done
 lda $c616
 cmp #10
 jeq Done
 cmp #24
 jeq Done
 cmp #28
 jeq Done
 cmp #74
 jcs Done
 ; ReadTile expects a native block-buffer row: (worldY-32)&$f0.
 ; The exact query's physical hand is QueryFoot-24.
 lda $c0a4
 sec
 sbc #56
 sta $c09d
 lda $c0a5
 sbc #0
 jne Done
 lda $c09d
 cmp #208
 jcs Done
 and #$f0
 sta $c09d
 lda $c615
 beq LeftFront
 lda $c60f
 clc
 adc #7
 sta CapColumn
 lda $c610
 adc #0
 jmp FrontReady
LeftFront:
 lda $c60f
 sec
 sbc #8
 sta CapColumn
 lda $c610
 sbc #0
FrontReady:
 sta CapPage
 jsr ColumnAddress
ProbeRow:
 ldy $c09d
 jsr ReadTile
 cmp #$10
 bcc MaybeAhead
 cmp #$16
 bcc Pipe
MaybeAhead:
 ; A non-pipe solid at the actual front keeps its original wall meaning.
 tax
 lda MTileAttribute,x
 lsr
 jcs Done
 lda $c615
 beq LeftAhead
 lda CapColumn
 clc
 adc #16
 sta CapColumn
 lda CapPage
 adc #0
 jmp AheadReady
LeftAhead:
 lda CapColumn
 sec
 sbc #16
 sta CapColumn
 lda CapPage
 sbc #0
AheadReady:
 sta CapPage
 jsr ColumnAddress
 ldy $c09d
 jsr ReadTile
 cmp #$10
 jcc Done
 cmp #$16
 jcs Done
Pipe:
 ; Air movement keeps the original vertical arc. Native side sweeping will
 ; clip the pipe at the actual face without selecting donor recoil47.
 lda $c616
 cmp #3
 beq Empty
 cmp #4
 beq Empty
 cmp #7
 beq Empty
 cmp #14
 beq Empty
 cmp #17
 beq Empty
 cmp #49
 beq Empty
 lda $c085
 bne Empty
 lda $c084
 clc
 adc #3
 bcs Empty
 and #$f0
 cmp #32
 bcc Empty
 cmp #240
 bcs Empty
 sec
 sbc #32
 sta $c09e
 lda $c60f
 sta CapColumn
 lda $c610
 sta CapPage
 jsr ColumnAddress
FloorRow:
 ldy $c09e
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 bcc Empty
 tya
 sec
 sbc #16
 tay
 bcc FloorExposed
 jsr ReadTile
 tax
 lda MTileAttribute,x
 lsr
 bcs Empty
FloorExposed:
 lda $c09e
 clc
 adc #32
 sta $c07f
 lda #0
 sta $c080
 lda #1
 bne Save
Empty:
 ; Recover Prepare's height baseline instead of retaining a remote roof.
 ldx #0
 lda #3
 sec
 sbc $c088
 bpl PositiveBaseline
 dex
PositiveBaseline:
 clc
 adc $c0a4
 sta $c07f
 txa
 adc $c0a5
 sta $c080
 lda #0
Save:
 sta $c0a0
 sta $c09f
Done:
 pla
 tay
 pla
 tax
 plp
Result:
 lda $c0a0
 rts
'''


@lru_cache(maxsize=4)
def worker(reference83,origin):
    _,labels,_,bundle,_,_=Combined.Reach.Up.Grab.worker(reference83)
    W=Loader.Pipe.Cold.W
    fields={n:W.address(bundle,n)for n in ('MTileAttribute',)}
    fields.update({n:labels[n]for n in ('ColumnAddress','ReadTile','CapColumn')})
    fields.update(CapPage=labels['CapColumn']+1,OriginalLow=SHIM&255,OriginalHigh=SHIM>>8)
    code,emitted=Loader.Pipe.Cold.Lift.assemble(Assemble.relaxed(SOURCE),fields,origin)
    return code,emitted,bundle


@lru_cache(maxsize=4)
def sweep_worker(reference83,origin):
    _,_,bundle,fields=Sweep.worker(reference83,origin)
    text=Sweep.SOURCE
    text=text.replace(' lda SavedJoypad1Bits\n',' lda SavedJoypad1Bits\n and #3\n')
    old=''' lda Player_State
 bne Done
 lda Player_Y_HighPos
 cmp #1
 bne Done
 lda GameEngineSubroutine
 cmp #8
 bne Done
 lda $c616
 cmp #2
 bcs Done'''
    new=''' lda Player_Y_HighPos
 cmp #1
 bne Done
 lda GameEngineSubroutine
 cmp #8
 bne Done
 lda $c6cf
 beq Done
 lda $c618
 cmp #2
 beq Done
 cmp #6
 beq Done
 lda $c616
 cmp #10
 beq Done
 cmp #24
 beq Done
 cmp #28
 beq Done
 cmp #74
 bcs Done'''
    assert text.count(old)==1
    text=text.replace(old,new)
    assert text.count(' jmp Resume')==1
    text=text.replace(' jmp Resume',' rts')
    fields.update(SweepLow=0x99,SweepHigh=0xA6)
    code,labels=Loader.Pipe.Cold.Lift.assemble(Sweep._relax_done(text),fields,origin)
    return code,labels,bundle


def scratch_ownership(parts):
    """Exact inherited retired-field reference census, without old builds."""
    fields={0xC09D:'retired World SavedX',0xC09E:'retired World SavedY',
            0xC0A0:'retired World ColumnCount'}
    data_refs=[];active=[]
    for bank,origin,data in ((3,0xA000,parts[0]),(2,0xC800,parts[1]),
                             (2,0xC0B0,parts[2]),(1,0xA000,parts[3])):
        for address,name in fields.items():
            needle=address.to_bytes(2,'little');offset=0
            while True:
                at=data.find(needle,offset)
                if at<0:break
                pc=origin+at;offset=at+1
                row=dict(bank=bank,at=hex(pc),field=hex(address),legacy=name,
                         bytes=data[max(0,at-1):at+3].hex())
                if (bank==3 and 0xB400<=pc<0xBAE5) or (bank==2 and origin==0xC800 and pc<0xD46E):
                    data_refs.append(row)
                else:active.append(row)
    assert not active,('Unexpected active retired World scratch reference',active)
    return dict(fields={hex(k):v for k,v in fields.items()},active_legacy_references=0,
        immutable_script_or_pose_data_references=data_refs,
        initialization='No initial value assumed; every scratch read follows a write on its path',
        original_world_SHA256=H(parts[0][0x1DE2:0x1FA3]),
        original_Prepare_FirstFoot_SHA256=H(parts[2][0xC552-0xC0B0:0xC606-0xC0B0]),
        inherited_retirement_proof='docs/qa/allocations/prince-fitted-worldmaterial-1114.json',
        inherited_census_source='tools/audit/prince_prepare_funding_research_1114.py')


def components(reference83,base_parts):
    assert H(reference83)==Combined.PARENT
    core,metadata,state,private=base_parts
    assert core[WORLD-0xA000:WORLD-0xA000+len(WORLD_OLD)]==WORLD_OLD
    assert core[SHIM-0xA000:SHIM-0xA000+len(SHIM_OLD)]==SHIM_OLD
    query_origin=0xA000+len(private)
    query,qlabels,bundle=worker(reference83,query_origin)
    sweep_origin=query_origin+len(query)
    sweep,slabels,_=sweep_worker(reference83,sweep_origin)
    query_gate=Loader.Pipe.Cold.Lift.gateway(qlabels['PipeWorldGeometry'],bundle).ljust(len(WORLD_OLD),b'\xea')
    sweep_gate=Loader.Pipe.Cold.Lift.gateway(slabels['ExportPipeSweep'],bundle)
    assert sweep_gate[12]==0x4C
    sweep_gate=sweep_gate[:12]+bytes((0x20,))+sweep_gate[13:]+b'\xea'
    at=Sweep.HOOK-0xC0B0
    old_gate=state[at:at+16]
    assert old_gate==bytes.fromhex('a9278d6c01a9a88d6d01a901205a01ea')
    core=core[:WORLD-0xA000]+query_gate+core[WORLD-0xA000+len(WORLD_OLD):]
    core=core[:SHIM-0xA000]+SHIM_NEW+core[SHIM-0xA000+len(SHIM_OLD):]
    state=state[:at]+sweep_gate+state[at+16:]
    parts=core,metadata,state,private+query+sweep
    return parts,dict(query_origin=query_origin,query_bytes=len(query),query_labels=qlabels,
        sweep_origin=sweep_origin,sweep_bytes=len(sweep),sweep_labels=slabels,
        old_private_bytes=len(private),old_sweep_gate=old_gate.hex(),
        query_hook=WORLD,query_preimage=WORLD_OLD.hex(),original_query_shim=SHIM,
        shim_preimage=SHIM_OLD.hex(),shim_after=SHIM_NEW.hex(),
        no_CapColumn_plus2_use=True,mutable_scratch='Retired World fields RAM2:C09D/C09E/C0A0; private code immutable',
        scratch_ownership=scratch_ownership(base_parts),
        preserved_reach_actions=(10,24,28),preserved_hang_modes=(2,6),Mesen=False)


def reverse_components(parts,old_private_bytes):
    """Preimage-local normalization before a parent composer recovers83.

    The integrating composer must then regenerate components(reference83,
    restored_parts) and compare every candidate byte to authenticate the tail.
    """
    core,metadata,state,private=parts
    assert core[SHIM-0xA000:SHIM-0xA000+len(SHIM_OLD)]==SHIM_NEW
    assert core[WORLD-0xA000+12]==0x4C
    gate=core[WORLD-0xA000:WORLD-0xA000+len(WORLD_OLD)]
    assert gate[0]==0xA9 and gate[5]==0xA9
    assert gate[1]+256*gate[6]==0xA000+old_private_bytes
    core=core[:WORLD-0xA000]+WORLD_OLD+core[WORLD-0xA000+len(WORLD_OLD):]
    core=core[:SHIM-0xA000]+SHIM_OLD+core[SHIM-0xA000+len(SHIM_OLD):]
    at=Sweep.HOOK-0xC0B0
    assert state[at+12]==0x20
    state=state[:at]+bytes.fromhex('a9278d6c01a9a88d6d01a901205a01ea')+state[at+16:]
    return core,metadata,state,private[:old_private_bytes]


def _model(reference83,parts,*,left=448,top=176,layout='pipe'):
    import check_hogan_current_bounded_v1 as N
    from check_ff_stdout_controller_source_1110 import W
    core,metadata,state,private=parts
    mem=N.Bus(dict(W.Symbols.bundle(),raw=reference83))
    mem.ram[3][:len(core)]=core
    mem.ram[2][0x800:0x800+len(metadata)]=metadata
    mem.ram[2][0xB0:0xB0+len(state)]=state
    mem.ram[1][:len(private)]=private
    mem.raw_page(1,3);mem.raw_page(2,2)
    N.put(mem,CurrentBank=3,CurrentBankC=2,SelectedCharacter=38,GameEngineSubroutine=8,
          Player_Y_HighPos=1,FrameCounter=16)
    mem.ram[2][0xA9:0xAC]=bytes((16,1,167))
    mem.ram[2][0x6CF]=5
    for page in range(2):
        for row in range(13):
            for col in range(16):
                x,y=page*256+col*16,row*16+32
                tile=0x54 if y>=208 else 0
                if (x-left)%512<32 and top<=y<208:
                    tile=(0x12 if x==left%512 else 0x13) if y==top else (0x14 if x==left%512 else 0x15)
                    if layout=='brick':tile=0x51
                    if layout=='empty':tile=0
                mem[0x300+page*208+row*16+col]=tile
    return N,mem


def query_fixture(reference83,parts,*,x=433,left=448,top=176,side=1,action=1,mode=1,
                  foot=208,query='feet',raw_query=None,row_delta=0,layout='pipe'):
    N,mem=_model(reference83,parts,left=left,top=top,layout=layout)
    sx=x+8;sy=foot-80
    current=max(0,sy-(36 if action in (3,4,14) else 29))//64
    row=current+row_delta
    assert row>=0
    index=row*10+9
    if raw_query is None:raw_query=sx-((20 if side==1 else 31)if query=='feet'else(4 if side==1 else 40))
    N.put(mem,Player_X_Position=x&255,Player_PageLoc=x>>8,Player_Y_Position=foot-32,
          SavedJoypad1Bits=side)
    for at,value in {0x611:sy,0x615:255 if side==1 else 0,0x616:action,0x617:15,
                     0x618:mode,0x88:3,0x89:77,0x8A:0,0x8B:sy,0x4B1:index,0x7A:9}.items():
        mem.ram[2][at]=value
    mem.ram[2][0x60F:0x611]=sx.to_bytes(2,'little')
    mem.ram[2][0x78:0x7A]=raw_query.to_bytes(2,'little')
    mem.ram[2][0x86:0x88]=foot.to_bytes(2,'little')
    c=N.NesMPU(memory=mem,pc=0xBDE2);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x61,224
    c.stPushWord(0x5AFF)
    for _ in range(18000):
        if c.pc==0x5B00:break
        assert mem[c.pc],(hex(c.pc),mem.rawtags)
        c.step()
    else:raise AssertionError(('Pipe world query CPU bound',hex(c.pc),mem.rawtags))
    assert c.sp==224 and c.x==71 and c.y==index and c.p&0x4D==0x61&0x4D,(c.sp,c.x,c.y,c.p,c.a)
    assert mem.rawtags[1]==3 and mem.rawtags[2]==2
    assert int.from_bytes(mem.ram[2][0x60F:0x611],'little')==sx
    return dict(x=x,side=side,action=action,mode=mode,foot=foot,query=query,
        raw_query=raw_query,index=index,material=c.a,stored_material=mem.ram[2][0x9F],
        surface=int.from_bytes(mem.ram[2][0x7F:0x81],'little'),
        row=mem.ram[2][0x7C],current_row=mem.ram[2][0x83],
        cell=int.from_bytes(mem.ram[2][0x7D:0x7F],'little'))


def sweep_fixture(reference83,parts,*,left=448,top=176,side=1,pad=None,action=1,mode=1,foot=208):
    N,mem=_model(reference83,parts,left=left,top=top)
    before=left-18 if side==1 else left+50
    after=left-2 if side==1 else left+28
    scroll=max(0,before-120)
    N.put(mem,Player_X_Position=before&255,Player_PageLoc=before>>8,
          Player_Y_Position=foot-32,SavedJoypad1Bits=side if pad is None else pad,
          ScreenLeft_X_Pos=scroll&255,ScreenLeft_PageLoc=scroll>>8)
    mem.ram[2][0x60F:0x611]=(after+8).to_bytes(2,'little')
    sy=foot-80
    for at,value in {0x611:sy,0x615:255 if side==1 else 0,0x616:action,0x617:8,
                     0x618:mode,0x88:3,0x89:77,0x8A:0,0x8B:sy}.items():mem.ram[2][at]=value
    c=N.NesMPU(memory=mem,pc=0xC383);c.sp,c.p=224,0x31;c.stPushWord(0x5AFF)
    for _ in range(16000):
        if c.pc==0x5B00:break
        assert mem[c.pc],(hex(c.pc),mem.rawtags)
        c.step()
    else:raise AssertionError(('Pipe side sweep CPU bound',hex(c.pc),mem.rawtags))
    assert c.sp==224 and mem.rawtags[1]==3 and mem.rawtags[2]==2
    native=mem[0x75]+256*mem[0x5C]
    sx=int.from_bytes(mem.ram[2][0x60F:0x611],'little')
    assert bytes(mem.ram[3][0x1CFE:0x1D00])==(sx-scroll).to_bytes(2,'little')
    return dict(left=left,side=side,pad=side if pad is None else pad,action=action,mode=mode,
        foot=foot,before=before,exported=after,native=native,source_x=sx,hold=mem.ram[2][0x8D])


def check(reference83,before_parts,after_parts):
    queries=[];preserved=[];sweeps=[]
    for action,mode,foot in ((0,0,208),(1,1,208),(42,1,208),(3,4,200),(4,4,200),(14,4,200)):
        a=query_fixture(reference83,before_parts,action=action,mode=mode,foot=foot)
        b=query_fixture(reference83,after_parts,action=action,mode=mode,foot=foot)
        assert a['material']==20,(a,b)
        expected=1 if action in (0,1,42)else 0
        assert b['material']==expected and b['stored_material']==expected,(a,b)
        if expected:assert b['surface']==208
        queries.append(dict(old=a,new=b))
    for action,mode in ((10,1),(24,255),(28,255),(1,2),(1,6)):
        a=query_fixture(reference83,before_parts,action=action,mode=mode)
        b=query_fixture(reference83,after_parts,action=action,mode=mode)
        assert a==b,(a,b)
        preserved.append(b)
    for raw_query in (893,896):
        a=query_fixture(reference83,before_parts,x=897,left=912,top=144,action=24,mode=255,
                        raw_query=raw_query,row_delta=-1)
        b=query_fixture(reference83,after_parts,x=897,left=912,top=144,action=24,mode=255,
                        raw_query=raw_query,row_delta=-1)
        assert a==b and b['material']==(0 if raw_query==893 else 1),(a,b)
        preserved.append(b)
    a=query_fixture(reference83,before_parts,layout='brick')
    b=query_fixture(reference83,after_parts,layout='brick')
    assert a==b and b['material']==20
    preserved.append(b)
    for left,top in ((448,176),(608,160),(736,144),(912,144)):
        for side in (1,2):
            for action,mode,foot,pad in ((1,1,208,side),(42,1,208,side|64),(3,4,200,side|128),(47,3,208,side)):
                q=sweep_fixture(reference83,after_parts,left=left,top=top,side=side,
                                action=action,mode=mode,foot=foot,pad=pad)
                expected=left-15 if side==1 else left+31
                assert q['native']==expected and q['source_x']==expected+8 and q['hold']==side,q
                sweeps.append(q)
    return dict(passed=True,query_recoil_cases=len(queries),preserved_grab_hang_brick_cases=len(preserved),
        native_sweep_cases=len(sweeps),queries=queries,preserved=preserved,sweeps=sweeps,
        original_native_pipe_still_solid=True,actual_mapper_and_source_CPU=True,Mesen=False,outputs=0)
