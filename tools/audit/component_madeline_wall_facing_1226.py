"""Flip the opposite-facing supplied wall pose in its existing64CHR bytes."""
from hashlib import sha256
from pathlib import Path
import component_madeline_art_1226 as A
import component_madeline_actor_1226 as Actor
H=lambda b:sha256(b).hexdigest()
PARENT='76cea6c832738d62a6451f1a5fe139ce46b6806fe0ea0c327ce099e9dcae7bb5'
FIXED='2800d2c9f80ed4e35681590a88b6c36359a73886bc1f68dfa128aadf1501e947'

def mirror(blob):
    assert len(blob)==64
    rev=lambda cells:bytes(int(f'{v:08b}'[::-1],2)for v in cells)
    return rev(blob[32:])+rev(blob[:32])

def plan(raw):
    donor=Path("C:/NES/the stash/Celeste Mario's Zap & Dash Deluxe.nes").read_bytes()
    assert H(donor)==A.DONOR_PIN
    page=A.madeline_data(donor)['page']
    assert A._pose(raw,21,'R')[2]==bytes.fromhex('08280010002a001008')
    at=A.chr_at(740,640);before=bytes(raw[at:at+64])
    assert before==page[512:576],'Requires exact original supplied wall frame'
    after=mirror(before)
    assert after!=before and mirror(after)==before
    records=[dict(offset=at,before=before,after=after,role='Madeline wall base faces right')]
    image=A.apply(raw,records)
    assert A.apply(image,records,True)==raw and image[:A.CHR]==raw[:A.CHR]
    controls=[]
    for n in Actor.POSE_FRAMES:
        for face in ('R','L'):
            pose=A._pose(raw,n,face)[2]
            old,new=A._pixels(raw,740,pose),A._pixels(image,740,pose)
            assert new==({(15-x,y):v for(x,y),v in old.items()}if n==21 else old),(n,face)
            controls.append([n,face,'mirror'if n==21 else'literal'])
    assert image[A.chr_at(742):A.chr_at(743)]==raw[A.chr_at(742):A.chr_at(743)]
    return records,dict(passed=True,source_only=True,installed=False,parent_SHA256=H(raw),
        candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        donor_SHA256=H(donor),CHR_page=740,tile_starts=[40,42],bytes=64,
        exact_inverse=True,all_PRG_literal=True,primary_Celeste_page_literal=True,
        original_donor_pixels_only=True,pixel_controls=controls,no_allocation=True,
        scope='Both source renderer faces corrected; other poses literal. Native wall contacts require a separate test.')

apply=A.apply

def source_parent(raw):
    if H(raw)==PARENT:return raw
    assert H(raw)==FIXED,'Unknown wall child; no inferred inverse'
    out=bytearray(raw);at=A.chr_at(740,640)
    out[at:at+64]=mirror(out[at:at+64])
    assert H(out)==PARENT
    return bytes(out)

def qualify_renderer(raw):
    """Execute real host/SMC/Draw for valid wall profiles in both directions."""
    import qualify_madeline_transport_1226 as T
    records,report=plan(raw);image=apply(raw,records);rows=[]
    for face in (1,2):
        for state in (1,3):
            for sp in (0xc0,0xd7,0xf0):
                profile=dict(state=state,wall=10,facing=face,yspeed=1)
                old=T.seed(raw,active=True,profile=profile)
                new=T.seed(image,active=True,profile=profile)
                a,ar=T.call(old,T.HOST_GRAPHICS,sp=sp)
                b,br=T.call(new,T.HOST_GRAPHICS,sp=sp)
                assert T.snapshot(old,a)==T.snapshot(new,b)
                assert bytes(old[n]for n in range(0x800))==bytes(new[n]for n in range(0x800))
                assert old.ram==new.ram
                assert new[0x5c1d]==21 and new[0x6b08]==(740&255)
                rows.append(dict(face=face,state=state,SP=sp,minimum_SP=br['minimum_SP'],
                    same_render_state_and_OAM=True,wall_pose=21,CHR=740))
    report['actual_host_Draw_cases']=rows
    report['scope']='Real CPU host graphics/Ensure/SMC/Draw for both legal wall/climb profiles; same RAM/OAM and corrected source pixels. This does not claim a new controller traversal test.'
    return image,report
