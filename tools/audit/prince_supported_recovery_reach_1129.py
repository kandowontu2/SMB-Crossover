"""Admit genuine tall-pipe reach from the measured supported recovery49.

Follow-on over frozen4c438441. The existing floor/cap/face checks still run
first. Only an alive actor49 at exact native ground/sole height may bypass
the old action whitelist. Original BD06/AAB8/A413 owns the actual reach.
"""

import argparse
from functools import lru_cache
import json
from pathlib import Path

import prince_pipe_motion_geometry_1129 as Motion
import check_prince_near_floor_up_1129 as UpCheck

Body,Loader,H=Motion.Body,Motion.Loader,Motion.H
Near=Body.Near
PARENT=Motion.CANDIDATE
CANDIDATE='5b31c83e27ab9206e7680e3c255b77d3270c6fe03aa7f0a7a344eb3f3e8d9937'
OLD=bytes.fromhex('ad16c6')
SOURCE='''SupportedRecoveryReach:
 lda $c616
 cmp #49
 bne OriginalEligibility
 lda $c6cf
 beq OriginalEligibility
 lda Player_State
 bne OriginalEligibility
 lda Player_Y_Position
 cmp StandingRow
 bne OriginalEligibility
 lda $c084
 sec
 sbc #32
 cmp StandingRow
 bne OriginalEligibility
 jmp GroundedReach
OriginalEligibility:
 lda $c616
 jmp GuardResume
'''


@lru_cache(maxsize=2)
def context(parent):
    assert H(parent)==PARENT
    body=Motion.inverse(parent)
    near=Body.inverse(body)
    reference=Body.reference83(near)
    original=Loader.extract(near)[0][3]
    near_origin=int.from_bytes(original[0x536:0x538],'little')
    resume=int.from_bytes(original[-3:-1],'little')
    near_code,labels,bundle,controls=Near.worker(reference,near_origin,resume)
    private=Loader.extract(parent)[0][3]
    assert private[near_origin-0xA000:near_origin-0xA000+len(near_code)]==near_code
    limit=labels['GroundedReach']-near_origin
    offset=near_code.rfind(OLD,0,limit)
    assert offset>=0 and near_code[offset+3]==0xF0
    return reference,near_origin+offset,labels,bundle


def worker(parent,origin):
    reference,hook,labels,bundle=context(parent)
    fields={name:Loader.Pipe.Cold.W.address(bundle,name)for name in('Player_State','Player_Y_Position')}
    fields.update(StandingRow=labels['StandingRow'],GroundedReach=labels['GroundedReach'],GuardResume=hook+3)
    code,emitted=Loader.Pipe.Cold.Lift.assemble(SOURCE,fields,origin)
    return code,emitted,labels,hook


def components(parent):
    assert H(parent)==PARENT
    core,metadata,state,private=Loader.extract(parent)[0]
    origin=0xA000+len(private)
    code,labels,_,hook=worker(parent,origin)
    at=hook-0xA000
    assert private[at:at+3]==OLD
    jump=bytes((0x4C,origin&255,origin>>8))
    changed=private[:at]+jump+private[at+3:]+code
    return (core,metadata,state,changed),dict(hook=hook,hook_before=OLD.hex(),hook_after=jump.hex(),
        origin=origin,bytes=len(code),worker_SHA256=H(code),source_SHA256=H(SOURCE.encode()),
        old_private_bytes=len(private),new_eligible_action=49,
        physical_requirements='Existing real native floor+four-high cap+face, HP>0, nativeState0, nativeY=standingrow, sourceFoot=standingrow+32',
        no_coordinate_action_pose_health_or_source_clock_writes=True,
        original_reach=(0xBD06,0xAAB8,0xA413),core_metadata_state_unchanged=True,Mesen=False)


def compose(parent):
    image=Loader.repack(parent,components(parent)[0],Loader.extract(parent)[1])
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    core,metadata,state,private=Loader.extract(image)[0]
    assert private[-3]==0x4C
    hook=int.from_bytes(private[-2:],'little')-3
    at=hook-0xA000
    assert private[at]==0x4C
    origin=int.from_bytes(private[at+1:at+3],'little')
    assert 0<=at<origin-0xA000<len(private)
    restored=private[:at]+OLD+private[at+3:origin-0xA000]
    parent=Loader.repack(image,(core,metadata,state,restored),Loader.extract(image)[1])
    assert H(parent)==PARENT
    assert private[origin-0xA000:]==worker(parent,origin)[0]
    assert components(parent)[0]==(core,metadata,state,private)
    return parent


def static_extents(image):
    return Motion.static_extents(image)


def step(parent,image,side,*,ground=0,hp=4,**options):
    N,mem=Near.Combined._model(image)
    N.put(mem,Player_State=ground)
    mem.ram[2][0x6CF]=hp
    labels=context(parent)[2]
    q=UpCheck.step(N,mem,labels,side,**options)
    q.update(native_after=mem[0x75]+256*mem[0x5C],
        source_after=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),
        ground=ground,hp=hp)
    return q


def check(parent,image):
    admitted=[];rejected=[];preserved=[]
    for side in (1,2):
        standing=step(parent,parent,side,action=1,mode=1,y=176,foot=208,pose=5,source_y=128,pad=8)
        assert standing['admitted'] and standing['calls']==['0xbd06','0xaab8']
        for pose in (109,112,115):
            options=dict(action=49,mode=255,y=176,foot=208,pose=pose,source_y=128,pad=8)
            a=step(parent,parent,side,**options)
            b=step(parent,image,side,**options)
            assert not a['admitted'] and a['latch']==0
            assert b['admitted'] and b['calls']==['0xbd06','0xaab8'] and b['latch']==1,b
            assert (b['final_source_y'],b['final_foot'])==(128,208)
            assert b['native_after']==(897 if side==1 else 943)
            for field in ('source_after','final_action','final_source_y','final_foot','queries'):
                assert b[field]==standing[field],(field,standing,b)
            admitted.append(dict(old=a,new=b))
        for changed in (dict(ground=2),dict(ground=1),dict(hp=0),dict(y=174,foot=206,source_y=126),
                        dict(y=176,foot=209),dict(y=177,foot=209,source_y=129),
                        dict(x=894 if side==1 else 946)):
            options=dict(action=49,mode=255,y=176,foot=208,pose=112,source_y=128,pad=8)
            options.update(changed)
            q=step(parent,image,side,**options)
            assert not q['admitted'] and q['latch']==0 and not q['calls'],q
            rejected.append(q)
        for action,mode,y,foot,pose in ((0,0,176,208,15),(1,1,176,208,5),
                                        (30,1,174,206,121),(32,1,174,206,121),
                                        (7,3,176,208,112),(17,3,176,208,112),(20,5,177,209,107)):
            options=dict(action=action,mode=mode,y=y,foot=foot,pose=pose,source_y=foot-80,pad=8)
            a=step(parent,parent,side,**options)
            b=step(parent,image,side,**options)
            assert {k:v for k,v in a.items()if k!='instructions'}=={k:v for k,v in b.items()if k!='instructions'},(a,b)
            preserved.append(b)
    old,new=Loader.extract(parent)[0],Loader.extract(image)[0]
    _,proof=components(parent);at=proof['hook']-0xA000
    restored=new[3][:at]+OLD+new[3][at+3:proof['old_private_bytes']]
    assert old[:3]==new[:3] and restored==old[3]
    assert inverse(image)==parent
    return dict(passed=True,supported49_cases=len(admitted),air_death_residue_and_far_rejections=len(rejected),
        preserved_previous_admission_cases=len(preserved),admitted=admitted,rejected=rejected,preserved=preserved,
        previous_motion_query_and_short_pipe_bytes_unchanged=True,inverse4c_exact=True,
        actual_mapper_FarCall_standing_projection_and_original_reach=True,Mesen=False,outputs=2)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    parent=Path('build/prince-pipe-motion-1129/candidate.nes').read_bytes();assert H(parent)==PARENT
    image=compose(parent);proof=check(parent,image)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        worker=components(parent)[1],payload_bytes=Loader.extract(image)[3],installed=False)
    args.output.mkdir(exist_ok=True)
    rom=args.output/'candidate.nes'
    if not rom.exists()or rom.read_bytes()!=image:rom.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()if k not in('admitted','rejected','preserved')}),flush=True)
