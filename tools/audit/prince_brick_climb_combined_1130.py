"""Ground roof, fresh brick anchor and source-owned hoist in one current packet."""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import argparse,json
import inspect
import prince_floating_brick_native_climb_1129 as Base
import prince_climb_host_position_1130 as Host

Contact,Loader,H=Base.Contact,Base.Loader,Base.H
PARENT=Base.PARENT
CANDIDATE='1e780b1f2d79c99a58481a397f687431c59cc95624694ee69ff9893de04d916f'
OPTIONS=dict(alias=True,origin=0xA84C,trim_tail=True,whole_hoist=True,loop_guard=False)
CLASSIFIER='''FloatingBrickCap:
 sta FreshMaterial
 cmp #$51
 bne OriginalMaterial
 lda CapColumn
 ; Equal CMP51 supplies C1, so ADC15 reaches the next native edge.
 adc #15
 sta Target
 jmp OriginalCap
OriginalMaterial:
 cmp #$11
 beq AcceptedPipe
 jmp OriginalNextHalf
AcceptedPipe:
 jmp OriginalCap
Target:
 nop
FreshMaterial:
 nop
'''
ANCHOR='''FreshBrickAlign:
 lda $c0a1
 cmp #58
 bne Done
 lda $c616
 cmp #8
 bne Done
 lda $c618
 cmp #2
 bne Done
 lda $c617
 cmp #78
 bne Done
 lda FreshMaterial
 cmp #$51
 bne Done
 Consume FreshMaterial
 lda Target
 sec
 sbc $c07d
 sta $c0a1
Done:
 rts
'''


@lru_cache(maxsize=8)
def fresh_parts(consume='asl',loop_guard=False):
    parent,old,ref,_,start,limit,*_=Contact.context()
    parts=Base.components(parent)[0]
    classifier,prior_anchor,admission,proof=Base.recipe()
    hook,_,grab,_=Contact.Cache.Admit.context(parent)
    origin=0xA000+len(old[3])
    code,labels=Loader.Pipe.Cold.Lift.assemble(CLASSIFIER,
        dict(CapColumn=grab['CapColumn'],OriginalCap=grab['Cap'],OriginalNextHalf=hook+4),origin)
    code=code[:-2]+bytes(2)
    source=ANCHOR.replace('Consume',consume)
    if loop_guard:
        old_guards=''' lda $c616
 cmp #8
 bne Done
 lda $c618
 cmp #2
 bne Done
 lda $c617
 cmp #78
 bne Done'''
        source=source.replace(old_guards,''' ldx #2
CheckActorFields:
 lda $c616,x
 cmp ExpectedActor,x
 bne Done
 dex
 bpl CheckActorFields''')
        source+='\nExpectedActor:\n nop\n nop\n nop\n'
    anchor,_=Loader.Pipe.Cold.Lift.assemble(source,
        dict(Target=labels['Target'],FreshMaterial=labels['FreshMaterial']),Base.ORIGIN)
    if loop_guard:anchor=anchor[:-3]+bytes((8,78,2))
    private=parts[3]
    assert private[len(old[3]):]==classifier
    private=private[:len(old[3])]+code
    at=Base.ORIGIN-0xA000
    assert private[at:0xEA4]==prior_anchor.ljust(0xAEA4-Base.ORIGIN,b'\0')
    private=private[:at]+anchor.ljust(0xAEA4-Base.ORIGIN,b'\0')+private[0xEA4:]
    return (*parts[:3],private),dict(origin=origin,classifier_bytes=len(code),anchor_bytes=len(anchor),
        target=labels['Target'],fresh=labels['FreshMaterial'],consume=consume,
        fresh_material_each_classifier_visit=True,consumed_once=True,
        retained_actor_mode_pose_operand_guards=(8,2,78,58),
        facing_proof='Original B0C5 loadsY58; B0D3..D8 replaces it with24 iff facing right',
        old_signed_distance_check_removed=True,exact_three_field_loop=loop_guard)


def alias_worker(origin=Host.ORIGIN,compact=False,whole_hoist=False):
    assert not compact
    source=Host.SOURCE.replace('HoistDraw:\n jsr MirrorHoist\n rts\n','HoistDraw:\n')
    if whole_hoist:
        source=source.replace(''' lda $c617
 sec
 sbc #137
 cmp #7
 bcs MirrorDone
''','')
    return Loader.Pipe.Cold.Lift.assemble(source,{},origin)


def host_components(raw,parts,alias=False,reverse=False,reference=None,origin=Host.ORIGIN,whole_hoist=False):
    kwargs=dict(base_parts=parts,reverse=reverse,origin=origin,compact=False)
    if reference is not None:kwargs['reference_parts']=reference
    if alias:
        def owned_worker(origin=Host.ORIGIN,compact=False):return alias_worker(origin,compact,whole_hoist)
        with patch.object(Host,'worker',owned_worker):return Host.components(raw,**kwargs)
    return Host.components(raw,**kwargs)


def components(raw,*,consume='asl',alias=True,origin=0xA84C,trim_tail=True,whole_hoist=True,loop_guard=False):
    before,proof=fresh_parts(consume,loop_guard)
    parts,host=host_components(raw,before,alias,origin=origin,whole_hoist=whole_hoist)
    if whole_hoist:host['predicate']='original action10 / mode1; exact original hoist poses135..147,149'
    if trim_tail:
        private=parts[3]
        tail_end=0x33+len(Host.IMPORT)
        assert private[0x33]==0x4C and private[0x36:tail_end]==Host.IMPORT[3:]
        for at in range(len(private)-2):
            target=int.from_bytes(private[at+1:at+3],'little')
            if private[at]in(0x20,0x4C):assert not 0xA036<=target<0xA000+tail_end,(hex(at+0xA000),hex(target))
        for index,blob in enumerate((*parts,raw[16:16+128*8192])):
            for at in range(len(blob)-12):
                if blob[at]==blob[at+5]==0xA9 and blob[at+2:at+5]==bytes.fromhex('8d6c01')and blob[at+7:at+10]==bytes.fromhex('8d6d01')and blob[at+10:at+12]==bytes((0xA9,1)):
                    target=blob[at+1]+256*blob[at+6]
                    assert not 0xA036<=target<0xA000+tail_end,(index,at,hex(target))
        parts=(*parts[:3],private[:0x36]+bytes(tail_end-0x36)+private[tail_end:])
    return parts,dict(proof,host=host,alias_draw=alias,trim_tail=trim_tail,whole_hoist=whole_hoist)


def compose(parent,**options):
    assert H(parent)==PARENT
    image=Loader.repack(parent,components(parent,**options)[0],Loader.extract(parent)[1])
    if not options or all(options.get(k,v)==v for k,v in OPTIONS.items()):assert H(image)==CANDIDATE
    return image


def inverse(image,*,consume='asl',alias=True,origin=0xA84C,trim_tail=True,whole_hoist=True,loop_guard=False):
    before=fresh_parts(consume,loop_guard)[0]
    parts=Loader.extract(image)[0]
    if trim_tail:
        tail_end=0x33+len(Host.IMPORT)
        private=parts[3];assert private[0x36:tail_end]==bytes(tail_end-0x36)
        parts=(*parts[:3],private[:0x36]+Host.IMPORT[3:]+private[tail_end:])
    restored,_=host_components(image,parts,alias,True,before,origin,whole_hoist)
    assert restored==before
    # Authenticate exact complete candidate before restoring the known source
    # transforms; no historical native graph is recursively rehydrated.
    assert components(image,consume=consume,alias=alias,origin=origin,trim_tail=trim_tail,
                      whole_hoist=whole_hoist,loop_guard=loop_guard)[0]==Loader.extract(image)[0]
    parent=Contact.Cache.baseline()[0]
    assert H(parent)==PARENT
    original=Loader.extract(parent)[0]
    restored=Loader.repack(image,original,Loader.extract(image)[1])
    assert restored==parent
    return restored


def static_extents(image):
    core,_,_,private=Loader.extract(image)[0]
    _,proof=components(image,**OPTIONS)
    draw=Host.recipe()[3]-0xA000
    admission=Base.recipe()[2][0]
    return (*Base.Bank.static_extents(image),
        (1,admission,private[admission:admission+4]),
        (1,Base.ORIGIN-0xA000,private[Base.ORIGIN-0xA000:Base.ORIGIN-0xA000+proof['anchor_bytes']]),
        (1,0x33,private[0x33:0x33+len(Host.IMPORT)]),
        (1,OPTIONS['origin']-0xA000,private[OPTIONS['origin']-0xA000:OPTIONS['origin']-0xA000+proof['host']['worker_bytes']]),
        (3,Host.GATE-0xA000,core[Host.GATE-0xA000:Host.GATE-0xA000+15]),
        (3,draw,core[draw:draw+16]))


def original_trajectory():
    import sys
    sys.path.insert(0,'tools/reference')
    import prince_original_cpu_1101_v1 as Original
    import check_prince_core_1101_v1 as Core
    rows=[]
    for facing in(0,255):
        ram=bytearray((Core.O/'state-899.bin').read_bytes())
        ram[0x69]=0;ram[0x615]=facing;ram[0x616]=0
        cpu=Core.original(ram)
        current=Contact.context()[1][0]
        assert current[0x1400:0x1AE5]==bytes(cpu.memory[0x96AE:0x9D93])
        Original.call(cpu,0x8730,a=10,x=31,y=0,p=0x21)
        seen=set();sequence=[]
        for tick in range(64):
            pointer=cpu.memory[0x613]+256*cpu.memory[0x614]
            if pointer in seen:break
            seen.add(pointer)
            cpu.a,cpu.x,cpu.y,cpu.p=85,0,0,0x21;cpu.sp=253;cpu.stPushWord(0x5FFE);cpu.pc=0xF158
            for _ in range(6000):
                if cpu.pc==0xF1A2:break
                assert cpu.memory[cpu.pc],hex(cpu.pc)
                cpu.step()
            else:raise AssertionError('Original action10 advance bound')
            cpu.pc=(cpu.stPopWord()+1)&65535
            sequence.append([cpu.memory[0x617],cpu.memory[0x618],
                cpu.memory[0x60F]+256*cpu.memory[0x610],cpu.memory[0x611]])
        assert [row[0]for row in sequence if row[1]==1]==list(range(135,148))+[149]
        assert sequence[-1][0:2]==[15,0]
        rows.append(dict(facing=facing,trajectory=sequence))
    return dict(current_original_scripts_byte_exact=True,actual_original_action10=rows,
        entire_mode1_is_original_hoist=True,final_pose15_is_mode0=True)


def anchor_check(image):
    parts=Loader.extract(image)[0];proof=components(image,**OPTIONS)[1]
    results=[]
    for edge,changed in ((1280,{}),(512,{}),(496,{}),(1280,dict(action=28)),
                         (1280,dict(mode=6)),(1280,dict(pose=15)),(1280,dict(tag=0))):
        N,mem=Contact.model(parts,edge=edge)
        mem.raw_page(1,3);N.put(mem,CurrentBank=3)
        values={0x611:125,0x615:0,0x616:changed.get('action',8),0x617:changed.get('pose',78),
            0x618:changed.get('mode',2),0x78:(edge-32)&255,0x79:(edge-32)>>8,
            0x7A:9,0x4B1:19,0x7F:208,0x80:0,0x81:1,0x82:0,0x89:77,0x8A:0,0x6D1:5}
        for at,v in values.items():mem.ram[2][at]=v
        mem.ram[2][0x60F:0x611]=(edge+2).to_bytes(2,'little')
        mem.ram[1][proof['target']-0xA000]=edge&255
        mem.ram[1][proof['fresh']-0xA000]=changed.get('tag',0x51)
        cpu=N.NesMPU(memory=mem,pc=0xC40B);cpu.y=58;cpu.sp=224;cpu.stPushWord(0x5AFF)
        for _ in range(10000):
            if cpu.pc==0x5B00:break
            assert mem[cpu.pc],(hex(cpu.pc),mem.rawtags)
            cpu.step()
        else:raise AssertionError('Fresh anchor CPU bound')
        x=int.from_bytes(mem.ram[2][0x60F:0x611],'little')
        expected=((edge-32)&0xFFE0)+58 if changed else edge
        assert x==expected and mem.ram[2][0x611]==128 and cpu.sp==224,(edge,changed,x,expected)
        tag=mem.ram[1][proof['fresh']-0xA000]
        assert (tag!=0x51)if not changed else(tag==changed.get('tag',0x51))
        results.append(dict(edge=edge,options=changed,source_x=x,source_y=128,tag=tag))
    return dict(passed=True,actual_C40B_cases=results)


def host_check(parent,image):
    source=inspect.getsource(Host.check)
    source=source.replace('dict(pose=15),dict(pose=136),dict(pose=144)',
                          'dict(pose=15,mode=0),dict(pose=136,mode=0),dict(pose=144,mode=0)')
    source=source.replace('    protected=[]','''    for pose in list(range(135,148))+[149]:
        b=case(new,x=1274,side=2,facing=0,pose=pose)
        clean=case(old,x=1274,native=1274,side=2,facing=0,pose=pose,do_import=False)
        assert b['imported']==dict(native=1274,source=1282),pose
        assert b['after_draw_native']==1274 and b['source']==1282,pose
        assert b['OAM']==clean['OAM'],pose
        rows.append(dict(x=1274,side=2,facing=0,pose=pose,new=1274,
            source=1282,exact_original_emitted_pose=True))
    protected=[]''')
    source=source.replace('        assert a==b,opts','''        # The independent ground fix intentionally changes this live RAM2
        # instruction. Compare data/SMC/OAM exactly after that owned code delta.
        assert a['state'][0x41d:0x420]==bytes.fromhex('20ffc4')
        assert b['state'][0x41d:0x420]==bytes.fromhex('207aa6')
        normalized=dict(b)
        normalized['state']=b['state'][:0x41d]+a['state'][0x41d:0x420]+b['state'][0x420:]
        assert a==normalized,(opts,[k for k in a if a[k]!=normalized[k]])''')
    scope=dict(Host.__dict__)
    scope['inverse']=lambda raw:inverse(raw,**OPTIONS)
    exec(compile(source,__file__+':whole-original-hoist-check','exec'),scope)
    return scope['check'](parent,image)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--full-check',action='store_true')
    args=ap.parse_args();parent=Contact.Cache.baseline()[0]
    image=compose(parent,**OPTIONS)
    assert inverse(image,**OPTIONS)==parent
    parts,proof=components(parent,**OPTIONS)
    proof.update(candidate_SHA256=H(image),parent_SHA256=H(parent),payload_bytes=Loader.extract(image)[3],
        inverse_exact=True,source_SHA256=H(Path(__file__).read_bytes()),installed=False,Mesen=False,
        original_trajectory=original_trajectory(),anchor_CPU=anchor_check(image))
    if args.full_check:proof['host_CPU']=host_check(parent,image)
    args.output.mkdir(exist_ok=True)
    candidate=args.output/'candidate.nes'
    if not candidate.exists()or candidate.read_bytes()!=image:candidate.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('COMBINED_READY '+json.dumps(proof),flush=True)
    return


if __name__=='__main__':main()
