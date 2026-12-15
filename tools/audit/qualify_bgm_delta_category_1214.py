"""Every SFX row's real Select transitions, canonical alias and two phases."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import qualify_bgm_delta_queue_1214 as Q

UI,Delta,T,N=Q.UI,Q.Delta,Q.T,Q.N


def one(raw,image,index,expected):
    name=Q.Picture.Audit.ALIAS.get(Q.Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']),Q.Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']))
    identity=Q.Picture.Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m=Q.Picture.initialized_menu(raw,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        UI.Names.Fixture.P.normal_nmi(m);expected[index]=Q.Picture.Audit.Portrait.pixel_summary(m)
        m.bundle=dict(m.bundle,raw=image)
        for w,tag in enumerate(tuple(m.rawtags)):m.raw_page(w,tag)
        N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=1,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
        m[0x2ff]=255;N.invoke(m,'SoundTestQueue');rows=[]
        target=UI.Nav.MUSIC_ALIAS.get(index,index)
        for stage,kind,hero in(('initial_SFX',1,index),('Select_to_BGM',0,target),('Select_to_SFX',1,target)):
            if stage!='initial_SFX':
                N.put(m,NmiDisable=255,FamilyMainCommit=1);T.Q.P.O.UI.key(m,32)
            assert (N.get(m,'SoundTestHero'),N.get(m,'SoundTestKind'),N.get(m,'SoundTestIndex'))==(hero,kind,0)
            assert m[0x2ff]==2*hero+kind and m[Delta.PENDING]&128
            packet=Q.commands(m)
            canonical=UI.Names.glyphs(UI.Remote.SHARED[hero]).ljust(16,b'\x24')if not kind and hero in UI.Remote.SHARED else UI.Remote.name16(image,hero)
            assert packet[0x20c8]==canonical and 0x2287 not in packet and 0x222c not in packet,(index,stage,'Atomic canonical name',packet)
            assert m[0x4ae]<=31
            UI.Names.Fixture.P.normal_nmi(m)
            actual=Q.Picture.Audit.Portrait.pixel_summary(m);reference=expected[hero]
            assert actual['normalized_indexed_pixels_SHA256']==reference['normalized_indexed_pixels_SHA256'],(index,stage,'Authored static shape')
            used={p['attributes']&3 for p in actual['parts']}
            assert all(actual['sprite_palette'][4*p+1:4*p+4]==reference['sprite_palette'][4*p+1:4*p+4]for p in used),(index,stage,'Authored used colors')
            N.put(m,NmiDisable=255,FamilyMainCommit=1);T.Q.P.O.UI.key(m,0)
            assert not m[Delta.PENDING]&128 and m[0x4ae]==31
            packet=Q.commands(m);models,music=UI.Remote.semantic(image);label=(models[hero]['common']+models[hero]['native'])[0][2]if kind else music[1][0]
            assert packet[0x2287]==label[:18]and packet[0x222c]==UI.Names.glyphs(('SFX'if kind else'BGM')+' OFF')
            UI.Names.Fixture.P.normal_nmi(m)
            assert bytes(m.vram[0x20c8:0x20d8])==canonical
            N.put(m,NmiDisable=255,FamilyMainCommit=1);T.Q.P.O.UI.key(m,0)
            assert m[0x4ae]==0 and not m[Delta.PENDING]&128,'Clean idle does not requeue'
            rows.append(dict(stage=stage,kind=kind,Hero=hero,cache_key=2*hero+kind,name=UI.Names.words(canonical),picture_and_used_colors_exact=True))
    return dict(passed=True,row=index,name=name,stages=rows,actual_Select_and_idle_input=True,pending_bit7_flush_then_clean_idle=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--emit-only',action='store_true');a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();_,_,_,_,image=Q.models(raw);expected={};rows=[]
    for i in range(75):
        rows.append(one(raw,image,i,expected));print('DELTA_CATEGORY_ROW',i,flush=True)
    q=dict(passed=True,parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(Delta.__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0,rows=len(rows),actual_category_transitions=150,initialized_publications=225,canonical_name_static_pixels_used_colors_exact=True,
        hidden_music_aliases=dict(UI.Nav.MUSIC_ALIAS),matrix_SHA256=UI.H(json.dumps(rows,sort_keys=True).encode()))
    if not a.emit_only:
        assert a.output is not None;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_delta_category_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('DELTA_CATEGORY '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
