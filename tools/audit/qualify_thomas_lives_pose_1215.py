"""Paired initialized menu/lives/BGM/stage checks of one UI-origin byte."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_thomas_lives_pose_1215 as C
import compose_ready_ui_checkpoint_1215 as Full
import qualify_lives_ready_1215 as Q
import qualify_menu_preview_alignment_1214 as Menu
import qualify_bgm_pictures_1214 as Bgm

T,N,F=Q.T,Q.N,Q.F
H=lambda b:sha256(b).hexdigest()


def canonical_menu(data,name):
    row=Menu.inventory()['rows'][name]
    m=Menu.full_menu(data,row['slot']);F.P.normal_nmi(m)
    for _ in range(row['select_cycle']):T.Q.P.O.UI.key(m,32);F.P.normal_nmi(m)
    return m,Q.I.pixel_summary(m)


def menu_pair(parent,image,name):
    with T.context(),patch.object(T.W,'ControllerBus',F.P.Bus64),patch.object(N,'Bus',F.P.Bus64),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        a,old=canonical_menu(parent,name);b,new=canonical_menu(image,name)
    assert old==new,('Final normalized colored menu art/position/palette exact',name,old['pixel_bounds'],new['pixel_bounds'])
    assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)and a.vram==b.vram
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    assert new['pixel_bounds']['bottom_inclusive']==199
    return dict(passed=True,name=name,bounds=new['pixel_bounds'],all_OAM_VRAM_palettes_CHR_maps_actor_music_exact=True)


def bgm_pair(parent,image):
    rows=Bgm.UI.Huff.Five.semantic(C.Ready.Parent.P.ROM.read_bytes())[0]
    index,= [i for i,row in enumerate(rows)if Bgm.Audit.text(row['name'])=='THOMAS']
    pair=[]
    with T.context(),patch.object(T.W,'ControllerBus',F.P.Bus64),patch.object(N,'Bus',F.P.Bus64),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for data in(parent,image):
            m,_=canonical_menu(data,'THOMAS')
            N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,
                NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
            m[0x2ff]=255;m[0x2fb]=0
            before=tuple(map(bytes,m.ram[1:8]));N.invoke(m,'SoundTestQueue');F.P.normal_nmi(m)
            assert tuple(map(bytes,m.ram[1:8]))==before
            pair.append((m,Q.I.pixel_summary(m)))
    (a,old),(b,new)=pair
    assert old['normalized_indexed_pixels_SHA256']==new['normalized_indexed_pixels_SHA256']and old['sprite_palette']==new['sprite_palette']
    assert new['pixel_bounds']['top']==old['pixel_bounds']['top']+8 and new['pixel_bounds']['bottom_inclusive']==old['pixel_bounds']['bottom_inclusive']+8
    assert 81<=new['pixel_bounds']['top']<=new['pixel_bounds']['bottom_inclusive']<=128
    assert a.vram==b.vram and a.chr_latches==b.chr_latches and a.rawtags==b.rawtags
    return dict(passed=True,canonical_browser_row=index,old_bounds=old['pixel_bounds'],new_bounds=new['pixel_bounds'],
        intentional_BGM_image_Y_delta=8,within_existing_81_128_image_window=True,shape_colors_VRAM_maps_actor_music_exact=True)


def lives_stage(parent,image):
    old,a=Q.capture(parent,'THOMAS');new,b=Q.capture(image,'THOMAS')
    assert a.ready_A1==b.ready_A1 and a.ready_return==b.ready_return
    assert old['pixels']['normalized_indexed_pixels_SHA256']==new['pixels']['normalized_indexed_pixels_SHA256']
    assert new['pixels']['pixel_bounds']['top']==89 and new['pixels']['pixel_bounds']['bottom_inclusive']==127
    assert old['pixels']['pixel_bounds']['top']==81 and old['pixels']['pixel_bounds']['bottom_inclusive']==119
    for at in range(0x200,0x300,4):
        if a[at]<239:assert b[at]==a[at]+8
        else:assert a[at]==b[at]
        assert T.peek(a,at+1,at+4)==T.peek(b,at+1,at+4)
    assert a.vram==b.vram and a.chr_latches==b.chr_latches and a.rawtags==b.rawtags
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
    with T.context(),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for step in range(260):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine'))==(1,3,8)for m in(a,b)):break
        else:raise AssertionError('Thomas standing UI nextstage bound')
        for _ in range(4):
            for m in(a,b):T.B.main_step(m,0,Q.I.Hot.Main.Calls())
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
    assert a.vram==b.vram and a.chr_latches==b.chr_latches and a.rawtags==b.rawtags
    visible=lambda m:[T.peek(m,at,at+4)for at in range(0x200,0x300,4)if m[at]<239]
    assert visible(a)==visible(b)
    return dict(passed=True,old_bounds=old['pixels']['pixel_bounds'],new_bounds=new['pixels']['pixel_bounds'],WORLD_y=[80,87],
        exact_A1_packet_and_public_AXYP=True,only_visible_Thomas_OAM_Y_moves8=True,lives_palette_unchanged_here=True,
        first4_stage_OAM_VRAM_CHR_maps_actor_music_exact=True,natural_updates_to_stage=step+5)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=C.Ready.Parent.P.ROM.read_bytes();parent=Full.compose(raw);image=C.compose(parent)
    assert C.inverse(image,H(parent))==parent
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),component_source_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),
        binding=C.ownership(parent),menu={});outer['Thomas_standing_UI_origin_qualification_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    q['lives_stage']=lives_stage(parent,image);save();print('THOMAS_UI_LIVES_STAGE_PASS',flush=True)
    for name in('THOMAS','RYU HAYABUSA','SHINOBI','MARIO'):
        q['menu'][name]=menu_pair(parent,image,name);save();print('THOMAS_UI_MENU_PASS',name,flush=True)
    q['BGM']=bgm_pair(parent,image);q['passed']=True;save();print('THOMAS_UI_ORIGIN_PASS',flush=True)


if __name__=='__main__':main()
