"""Actual selected-preview publishers under initialized stopped BGM mode8.

Models stay in memory; tests carry genuine canonical menu tuples into the
mode8 publisher context. This proves routes/residency, not a completed UI.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_bgm_menu_preview_1214 as Audit
import component_music_menu_packed_1213 as Menu
import compose_roster_canonical_names_1214 as Names
from check_tmnt_render_oa import address

H=lambda b:sha256(b).hexdigest()
T,N=Names.Fixture.T,Names.Fixture.N


def one(raw,index,model):
    name=Audit.ALIAS.get(Audit.text(model['name']),Audit.text(model['name']))
    identity=Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    class Bus(Names.Fixture.P.Bus64):
        def __init__(self,*args,**kwargs):self.route_watch=False;self.route_E=set();self.route_IO=[];super().__init__(*args,**kwargs)
        def __setitem__(self,at,value):
            if self.route_watch and isinstance(at,int)and at in(0x5117,0x5113,0x2000,0x2001,0x2005,0x2006,0x2007):self.route_IO.append((at,value))
            return super().__setitem__(at,value)
    class CPU(Names.Fixture.CurrentAuditCPU):
        def step(self):
            m=self.memory
            if m.route_watch:m.route_E.add(m.rawtags[3])
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Names.Fixture.P.normal_nmi):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        assert T.Q.P.O.UI.menu_name(m)[0]==name
        Names.Fixture.P.normal_nmi(m);expected=Audit.Portrait.pixel_summary(m)
        variants={hex(row['variant_pointer']):m[row['variant_pointer']]for row in Menu.read_rows(raw)if row['variant_pointer']}
        expected_raw=N.get(m,'SelectedCharacter')
        N.put(m,OperMode=0,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestPlaying=0,SoundTestCommand=0,
            NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
        m.route_watch=True
        pending=N.invoke(m,'FmPending')
        if name=='MINI MARIO':
            # Mini's authored selection publisher lives in QueueSelection's
            # wrapper, after the ordinary Mario body and name queue. Merely
            # replaying AAD5 is not its canonical publisher in any menu mode.
            N.invoke(m,'QueueSelection')
            route='Mini existing QueueSelection wrapper'
        elif name=='GETSU FUMA':
            # Exact existing pure body publisher, with a temporary linked
            # symbol only for the source runner's standard FarCall API.
            m.bundle=dict(m.bundle,syms=dict(m.bundle['syms']),segs=dict(m.bundle['segs']))
            m.bundle['segs']['BGM_GetSu']=dict(start='0xa000',ooffs=str(16+91*8192))
            m.bundle['syms']['BGM_GetSu']=dict(val='0xafd4',seg='BGM_GetSu')
            N.invoke(m,'MoveAllSpritesOffscreen');N.invoke(m,'BGM_GetSu')
            route='GetSu pure91:AFD4'
        else:
            if not pending['P']&1:
                task=N.get(m,'ScreenRoutineTask');N.invoke(m,'SetupIntermediate')
                assert N.get(m,'ScreenRoutineTask')==(task+1)&255
                N.put(m,ScreenRoutineTask=task)
            N.invoke(m,'DrawSelectionPreview')
            route='nativeSetup+Draw'if not pending['P']&1 else'DrawOnly'
        m.route_watch=False
        assert m.route_E=={255},(name,'Every actual publisher cut has physicalE127',m.route_E)
        assert not m.route_IO,(name,'No E/WRAM mapper or foreground PPU route I/O',m.route_IO)
        Names.Fixture.P.normal_nmi(m);actual=Audit.Portrait.pixel_summary(m)
        same_shape=actual['normalized_indexed_pixels_SHA256']==expected['normalized_indexed_pixels_SHA256']
        used={part['attributes']&3 for part in actual['parts']}
        same_colors=all(actual['sprite_palette'][4*p+1:4*p+4]==expected['sprite_palette'][4*p+1:4*p+4]for p in used)
    return dict(passed=True,name=name,row=index,slot=identity['slot'],menu_raw=expected_raw,route=route,
        pending_carry=bool(pending['P']&1),actual_E_tags=sorted(m.route_E),E_writes=0,foreground_PPU_writes=0,
        exact_canonical_shape_and_used_palettes=same_shape and same_colors,shape_exact=same_shape,used_colors_exact=same_colors,
        expected_used_colors={str(p):expected['sprite_palette'][4*p+1:4*p+4]for p in used},actual_used_colors={str(p):actual['sprite_palette'][4*p+1:4*p+4]for p in used},
        parts=actual['visible_parts'],image_SHA256=actual['normalized_indexed_pixels_SHA256'],
        canonical_menu_variant_fields=variants)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--count',type=int,default=75);a=ap.parse_args()
    raw=Menu.ROM.read_bytes();models=Menu.read_rows(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='BGM_mode8_picture_routes_1214';q=outer.get(key,{})
    if q.get('parent_SHA256')!=H(raw):q=dict(rows={})
    q.update(parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0);outer[key]=q
    for i,model in enumerate(models[:a.count]):
        if str(i)in q['rows']:continue
        row=one(raw,i,model);q['rows'][str(i)]=row
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('BGM_MODE8_PICTURE '+json.dumps(dict(row=i,name=row['name'],route=row['route'],E=row['actual_E_tags'],completed=len(q['rows'])),separators=(',',':')),flush=True)
    q['residency_passed']=len(q['rows'])==len(models)
    q['passed']=q['residency_passed']and all(r['exact_canonical_shape_and_used_palettes']for r in q['rows'].values())
    q['scope']='Genuine selected menu identities, stopped BGMmode8 direct initialized publishers. All executed publisher cuts retain physicalE127 and have no PPU/5113/5117 writes. No completed UI/ISR or music-state lifetime qualification implied.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
