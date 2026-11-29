"""Original Up/climb at a real floating brick lip, with supported completion.

Composes the independent ground-bank source repair. No emulator is launched.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import prince_floating_brick_anchor_1129 as Cache
import prince_ground_bank_grab_1129 as Bank
import compose_prince_grounded_contact_1129 as Grounded
import compose_prince_climb_cap_1129 as Cap
import prince_stable_contact_1129 as Assemble

Parent,Loader,H=Cache.Parent,Cache.Loader,Cache.H
PARENT=Cache.PARENT
CANDIDATE=None
COMPLETED_ORIGIN=0xAE4C
CLASSIFIER='''FloatingBrickCap:
 cmp #$51
 bne OriginalMaterial
 lda CapColumn
 clc
 adc #16
 sta Target
 lda CapPage
 adc #0
 sta TargetHigh
 lda #$51
 jmp OriginalCap
OriginalMaterial:
 cmp #$11
 beq AcceptedPipe
 jmp OriginalNextHalf
AcceptedPipe:
 jmp OriginalCap
Target:
 nop
TargetHigh:
 nop
'''
COMPLETE='''BrickCompletedMaterial:
 lda $c615
 and #1
 eor ProbeX
 and #$fd
 cmp #$11
 beq MaterialReturn
 lda ProbeX
 cmp #$51
 bne MaterialReturn
 lda $c615
 bne MaterialReturn
 lda CapColumn
 clc
 adc #16
 tax
 lda CapPage
 adc #0
 cmp TargetHigh
 bne MaterialReturn
 txa
 cmp Target
MaterialReturn:
 rts
BrickCompletedPair:
 ldx ProbeX
 cpx #$51
 beq MaterialReturn
 eor #1
 cmp ProbeX
 rts
'''
EARLY='''BrickLipControls:
 php
 txa
 pha
 tya
 pha
 lda SavedJoypad1Bits
 cmp #8
 beq UpReady
 cmp #10
 jne OriginalControls
UpReady:
 lda $c615
 jne OriginalControls
 lda FlushUpLatch
 jne OriginalControls
 lda $c6cf
 jeq OriginalControls
 lda $c616
 beq ActionReady
 cmp #1
 beq ActionReady
 cmp #13
 jne OriginalControls
ActionReady:
 jsr GroundedFloor
 jcc OriginalControls
 lda Player_X_Position
 and #15
 cmp #7
 bcc NearEdge
 cmp #12
 jcc OriginalControls
NearEdge:
 lda Player_X_Position
 sec
 sbc #7
 and #$f0
 sta CapColumn
 lda Player_PageLoc
 sbc #0
 jcc OriginalControls
 sta CapPage
 jsr ColumnAddress
 lda $c093
 sec
 sbc #16
 tay
 ldx #4
ScanBrick:
 jsr ReadTile
 cmp #$51
 beq CheckBrick
 tya
 sec
 sbc #16
 jcc OriginalControls
 tay
 dex
 bne ScanBrick
 jmp OriginalControls
CheckBrick:
 sty StandingRow
 jsr CeilingClear
 jcs OriginalControls
 lda CapColumn
 clc
 adc #16
 sta CapColumn
 lda CapPage
 adc #0
 jcs OriginalControls
 sta CapPage
 jsr ColumnAddress
 ldy StandingRow
 jsr SolidTile
 jcs OriginalControls
 jsr CeilingClear
 jcs OriginalControls
 ; The proven physical floor, not the overhead cap, initializes standing Up.
 lda $c093
 sta StandingRow
 jmp GroundedReach
OriginalControls:
 pla
 tay
 pla
 tax
 plp
 jmp PreviousControls
'''


def compact_early(text,fields,origin):
    restore=text[text.index('OriginalControls:\n'):]
    text=text[:text.index('OriginalControls:\n')]
    text=text.replace('NearEdge:\n',' jmp NearEdge\n'+restore+'\nNearEdge:\n')
    for a,b in (('jeq','beq'),('jne','bne'),('jcc','bcc'),('jcs','bcs')):
        text=text.replace(' '+a+' ',' '+b+' ')
    lines=[];branches=[]
    for i,line in enumerate(text.splitlines()):
        words=line.strip().split()
        if words and words[0]in('beq','bne','bcc','bcs','bpl','bmi'):
            label='VerifiedBranch'+str(i)
            lines.append(label+':');branches.append((label,words[1]))
        lines.append(line)
    code,labels=Loader.Pipe.Cold.Lift.assemble('\n'.join(lines),fields,origin)
    for site,target in branches:
        delta=labels[target]-labels[site]-2
        assert -128<=delta<=127,(site,target,delta)
    return code,labels


@lru_cache(maxsize=1)
def context():
    parent,parts=Cache.baseline()
    # Assemblers need the unchanged native symbol binding and displaced export
    # prefix, not a recursively rehydrated historical whole-ROM ancestry.
    state=parts[2];at=0xC3CF-0xC0B0
    original=Grounded.Sweep.OLD
    binding_state=state[:at]+original+state[at+len(original):]
    ref=Loader.repack(parent,(*parts[:2],binding_state,parts[3]),Loader.extract(parent)[1])
    _,_,_,ground=Grounded.workers(ref)
    old_start=ground['sweep']['ExportPipeSweep']
    old_end=old_start+ground['sweep_bytes']
    # The appended PreviousFloor26B was referenced solely by this old sweep.
    import compose_prince_export_first_crossing_1129 as Cross
    cross=Cross.worker(ref,old_end)[0]
    assert parts[3][old_end-0xA000:old_end-0xA000+len(cross)]==cross
    expected=bytearray(Grounded.workers(ref)[0][ground['stable_bytes']:])
    assert expected[-3:]==bytes.fromhex('4cdfc3')
    expected[-3:]=bytes.fromhex('60eaea')
    floor=ground['stable']['GroundedFloor']
    needle=bytes((0x20,floor&255,floor>>8))
    positions=[i for i in range(len(expected)-2)if expected[i:i+3]==needle]
    assert len(positions)==1
    i=positions[0];expected[i:i+3]=bytes((0x20,old_end&255,old_end>>8))
    assert parts[3][old_start-0xA000:old_end-0xA000]==expected
    limit=old_end+len(cross)
    # Authenticate all direct/private and mapper gateway ingresses.
    for at in range(len(parts[3])-2):
        target=int.from_bytes(parts[3][at+1:at+3],'little')
        if parts[3][at]in(0x20,0x4C)and old_start<=target<limit:
            assert old_start<=0xA000+at<limit,(hex(at+0xA000),hex(target))
    for index,blob in enumerate(parts):
        for at in range(len(blob)-11):
            if blob[at]==blob[at+5]==0xA9 and blob[at+2:at+5]==bytes.fromhex('8d6c01')and blob[at+7:at+10]==bytes.fromhex('8d6d01')and blob[at+10:at+12]==bytes((0xA9,1)):
                target=blob[at+1]+256*blob[at+6]
                assert not old_start<=target<limit,(index,hex(at),hex(target))
    cap_origin=limit
    near_origin=int.from_bytes(parts[3][0x536:0x538],'little')
    _,near,bundle,_=Parent.Near.worker(ref,near_origin,cap_origin+5)
    cap_code,cap_labels,_,_,cap_fields=Cap.worker(ref,cap_origin)
    assert parts[3][cap_origin-0xA000:cap_origin-0xA000+len(cap_code)]==cap_code
    return parent,parts,ref,ground,old_start,limit,near,bundle,cap_code,cap_fields,cap_origin


@lru_cache(maxsize=2)
def workers(early_controls=True):
    parent,parts,ref,ground,start,limit,near,bundle,cap_code,fields,cap_origin=context()
    origin=0xA000+len(parts[3])
    admit_hook,admit_old,grab,_=Cache.Admit.context(parent)
    classifier,cache_labels=Loader.Pipe.Cold.Lift.assemble(CLASSIFIER,
        dict(CapColumn=grab['CapColumn'],CapPage=grab['CapColumn']+1,
             OriginalCap=grab['Cap'],OriginalNextHalf=admit_hook+4),origin)
    classifier=classifier[:-2]+bytes(2)
    names={name:Loader.Pipe.Cold.W.address(bundle,name)for name in Cache.Admit.Grab.Play.CONTROL_SYMBOLS}
    names.update({name:grab[name]for name in('ColumnAddress','ReadTile','SolidTile','CeilingClear','CapColumn')})
    names.update(CapPage=grab['CapColumn']+1,StandingRow=grab['CapColumn']+2,
        GroundedFloor=ground['stable']['GroundedFloor'],FlushUpLatch=near['FlushUpLatch'],
        GroundedReach=near['GroundedReach'],PreviousControls=int.from_bytes(parts[3][0x536:0x538],'little'))
    early,early_labels=compact_early(EARLY,names,start)
    assert start+len(early)<=limit,('Early Up space',len(early),limit-start)
    complete,complete_labels=Loader.Pipe.Cold.Lift.assemble(COMPLETE,
        dict(ProbeX=fields['ProbeX'],CapColumn=grab['CapColumn'],CapPage=grab['CapColumn']+1,
             Target=cache_labels['Target'],TargetHigh=cache_labels['Target']+1),COMPLETED_ORIGIN)
    assert COMPLETED_ORIGIN+len(complete)<=0xAEA4
    first=bytes.fromhex('ad15c629014d')+fields['ProbeX'].to_bytes(2,'little')+bytes.fromhex('29fdc911')
    second=bytes.fromhex('4901cd')+fields['ProbeX'].to_bytes(2,'little')
    assert cap_code.count(first)==cap_code.count(second)==1
    first_at=cap_origin+cap_code.index(first)-0xA000
    second_at=cap_origin+cap_code.index(second)-0xA000
    def jsr(address,length):return bytes((0x20,address&255,address>>8)).ljust(length,b'\xea')
    edits=[(admit_hook-0xA000,admit_old,bytes((0x4C,origin&255,origin>>8,0xEA))),
        (first_at,first,jsr(complete_labels['BrickCompletedMaterial'],len(first))),
        (second_at,second,jsr(complete_labels['BrickCompletedPair'],len(second)))]
    if early_controls:
        edits.append((0x535,parts[3][0x535:0x53A],bytes((0x4C,start&255,start>>8,0xEA,0xEA))))
    return classifier,early,complete,edits,dict(classifier_origin=origin,cache=cache_labels['Target'],
        early_origin=start,early_bytes=len(early),early_limit=limit,
        completed_origin=COMPLETED_ORIGIN,completed_bytes=len(complete),
        original_reach=near['GroundedReach'],retired_earlier_sweep=(start,limit),early_controls=early_controls)


def components(raw,reverse=False,early_controls=True):
    parent,old,ref,_,start,limit,*_=context()
    classifier,early,complete,edits,proof=workers(early_controls)
    if not early_controls:early=b''
    parts=Loader.extract(raw)[0]
    if reverse:
        private=parts[3]
        assert private[len(old[3]):]==classifier
        private=private[:len(old[3])]
        for at,a,b in edits:
            assert private[at:at+len(b)]==b,(hex(at),b.hex())
            private=private[:at]+a+private[at+len(b):]
        assert private[start-0xA000:limit-0xA000]==early.ljust(limit-start,b'\x00')
        private=private[:start-0xA000]+old[3][start-0xA000:limit-0xA000]+private[limit-0xA000:]
        at=COMPLETED_ORIGIN-0xA000
        assert private[at:0xEA4]==complete.ljust(0xAEA4-COMPLETED_ORIGIN,b'\x00')
        private=private[:at]+old[3][at:0xEA4]+private[0xEA4:]
        parts,_=Bank.components(raw,base_parts=(*parts[:3],private),reverse=True,reference83=ref)
    else:
        assert H(raw)==PARENT
        Bank.retirement(parent,ref)
        parts,proof['ground']=Bank.components(raw,reference83=ref)
        private=parts[3]
        private=private[:start-0xA000]+early.ljust(limit-start,b'\x00')+private[limit-0xA000:]
        at=COMPLETED_ORIGIN-0xA000
        private=private[:at]+complete.ljust(0xAEA4-COMPLETED_ORIGIN,b'\x00')+private[0xEA4:]
        for at,a,b in edits:
            assert private[at:at+len(a)]==a,(hex(at),a.hex())
            private=private[:at]+b+private[at+len(a):]
        parts=(*parts[:3],private+classifier)
    return parts,proof


def compose(parent,early_controls=True):
    assert H(parent)==PARENT
    image=Loader.repack(parent,components(parent,early_controls=early_controls)[0],Loader.extract(parent)[1])
    assert inverse(image)==parent
    return image


def inverse(image):
    private=Loader.extract(image)[0][3]
    early_controls=int.from_bytes(private[0x536:0x538],'little')==context()[4]
    image=Loader.repack(image,components(image,reverse=True,early_controls=early_controls)[0],Loader.extract(image)[1])
    assert H(image)==PARENT
    return image


def static_extents(image):
    core,_,state,private=Loader.extract(image)[0]
    early_controls=int.from_bytes(private[0x536:0x538],'little')==context()[4]
    _,_,_,edits,_=workers(early_controls)
    return (*Bank.static_extents(image),*((1,at,private[at:at+len(b)])for at,_,b in edits))


def model(parts,edge=1280,top=144,adjacent=0xC4,covered=False,extended=False):
    parent=context()[0]
    N,mem=Parent.Motion.Geometry._model(parent,parts,layout='empty')
    mem.raw_page(1,1);mem.raw_page(2,2)
    N.put(mem,CurrentBank=1,CurrentBankC=2)
    mem[0x300:0x4A0]=bytes(416)
    def block(x,y):return 0x300+((x//256)&1)*208+((y-32)//16)*16+((x//16)&15)
    for x in range(edge-160,edge+160,16):mem[block(x,208)]=0x54
    mem[block(edge-16,top)]=0x51
    mem[block(edge-32,top)]=adjacent
    if covered:mem[block(edge-16,top-16)]=0x51
    if extended:mem[block(edge,top)]=0x51
    N.put(mem,ScreenLeft_X_Pos=(edge-144)&255,ScreenLeft_PageLoc=(edge-144)>>8)
    return N,mem


def completion(parts,*,edge=1280,adjacent=0xC4,covered=False,valid=1,
               action=10,pose=15,mode=0,cache_delta=0):
    N,mem=model(parts,edge=edge,adjacent=adjacent,covered=covered)
    x=edge-3
    N.put(mem,Player_X_Position=x&255,Player_PageLoc=x>>8,
        Player_Y_Position=113,Player_Y_HighPos=1)
    mem.ram[2][0x60F:0x611]=(x+8).to_bytes(2,'little')
    mem.ram[2][0x611]=65
    mem.ram[2][0x615:0x619]=bytes((0,action,pose,mode))
    mem.ram[2][0x84:0x86]=(145).to_bytes(2,'little')
    cache=workers()[4]['cache']-0xA000
    if len(parts[3])>len(context()[1][3]):
        mem.ram[1][cache:cache+2]=((edge+cache_delta)if valid else 0).to_bytes(2,'little')
    cap_origin=context()[10]
    entry=Cap.worker(context()[2],cap_origin)[1]['SnapCompletedClimb']
    before=bytes(mem.ram[2])
    c=N.NesMPU(memory=mem,pc=entry);c.sp=224;c.stPushWord(0x5AFF)
    for count in range(5000):
        if c.pc==0x5B00:break
        assert mem[c.pc],('Completed brick BRK',hex(c.pc),mem.rawtags)
        c.step()
    else:raise AssertionError(('Completed brick CPU bound',hex(c.pc)))
    assert c.sp==224 and mem.rawtags[1]==1 and mem.rawtags[2]==2
    assert bytes(mem.ram[2][0x611:0x619])==before[0x611:0x619]
    after=mem[0x75]+256*mem[0x5C]
    return dict(before=x,native_x=after,source_x=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),
        feet=(after+2,after+13),edge=edge,adjacent=adjacent,action=action,pose=pose,mode=mode,
        cache_valid=valid,covered=covered,instructions=count)


def early(parts,*,edge=1280,x=None,action=1,pose=5,pad=8,covered=False,extended=False):
    import check_prince_near_floor_up_1129 as Check
    N,mem=model(parts,edge=edge,covered=covered,extended=extended)
    mem.ram[2][0x6CF]=4
    return Check.step(N,mem,context()[6],2,action=action,mode=0 if action==13 else 1,
        y=176,foot=208,source_y=128,pose=pose,pad=pad,x=edge if x is None else x)


def check(parts,include_early=True):
    old=context()[1];completed=[];controls=[];reaches=[]
    for edge in (1280,512,496):
        for adjacent in (0,0xC4,0xC1):
            a,b=completion(old,edge=edge,adjacent=adjacent),completion(parts,edge=edge,adjacent=adjacent)
            assert a['native_x']==edge-3 and b['native_x']==edge-14,(a,b)
            assert b['source_x']==b['native_x']+8 and edge-16<=b['feet'][0]<=b['feet'][1]<edge,b
            completed.append(b)
    for options in (dict(valid=0),dict(covered=True),dict(action=0),dict(pose=78),dict(mode=2),dict(cache_delta=16)):
        a,b=completion(old,**options),completion(parts,**options)
        assert a['native_x']==b['native_x'] and a['source_x']==b['source_x'],(options,a,b)
        controls.append(b)
    for x,action,pose in (((1279,13,15),(1280,1,5),(1283,1,5))if include_early else ()):
        q=early(parts,x=x,action=action,pose=pose)
        assert q['admitted'] and q['calls']==['0xbd06','0xaab8'],q
        assert q['final_source_y']==128 and q['final_foot']==208,q
        reaches.append(q)
    return dict(passed=True,current_completed_single_tile_cases=len(completed),
        rejected_completion_cases=len(controls),early_real_Up_cases=len(reaches),
        completed=completed,controls=controls,early=reaches,
        scope='Explicit native geometry and actual source/mapper calls; root owns played route and OAM',Mesen=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--completion-only',action='store_true')
    args=ap.parse_args();parent=Cache.baseline()[0]
    parts,proof=components(parent,early_controls=not args.completion_only)
    print('CONTACT_LAYOUT '+json.dumps(proof),flush=True)
    proof['CPU']=check(parts,include_early=not args.completion_only)
    print('CONTACT_CPU '+json.dumps(proof['CPU']),flush=True)
    image=compose(parent,early_controls=not args.completion_only)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),inverse_exact=True,
        payload_bytes=Loader.extract(image)[3],source_SHA256=H(Path(__file__).read_bytes()),
        installed=False,Mesen=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
