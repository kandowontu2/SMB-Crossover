"""Actual stopped BGM image stage against genuine canonical menu pictures."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import component_bgm_pictures_1214 as UI
import audit_bgm_menu_preview_1214 as Audit
import qualify_lives_portrait_isr_1214 as ISR
from check_tmnt_render_oa import address

T,N=UI.Names.Fixture.T,UI.Names.Fixture.N


def initialized_menu(raw,slot):
    """Use the real full-area palette initializer before title/menu drawing.

    ScreenPalette only writes the background half.  The current title chain
    retains the sprite P2 triple from GetAreaPalette, so a fresh zero-palette
    arena is not an initialized browser producer.
    """
    m=N.fresh(dict(T.W.Symbols.bundle(),raw=raw))
    N.put(m,AreaType=1);N.invoke(m,'GetAreaPalette');UI.Names.Fixture.P.normal_nmi(m)
    assert list(m.vram[0x3f19:0x3f1c])==[0x16,0x30,0x27]
    N.put(m,CrossoverMenuIndex=slot,CrossoverMenuState=1,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255)
    N.invoke(m,'CrossoverMenuInput')
    return m


def one(raw,image,index):
    model=UI.Remote.read_rows(image)[index];name=Audit.ALIAS.get(Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']),Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']))
    identity=Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):
            if getattr(self.memory,'picture_watch',False):
                if self.sp<self.memory.picture_minimum:
                    self.memory.picture_minimum=self.sp;self.memory.picture_lowmarks.append((T.point(self),self.sp))
            if getattr(self.memory,'bgm_publication_watch',False) and bytes(self.memory[self.pc:self.pc+3])==bytes.fromhex('8d0120'):
                self.memory.bgm_mask_writes.append(dict(point=T.point(self),cycles_before=self.processorCycles,value=self.a))
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m=initialized_menu(raw,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        UI.Names.Fixture.P.normal_nmi(m);expected=Audit.Portrait.pixel_summary(m)
        m.bundle=dict(m.bundle,raw=image)
        for window,tag in enumerate(tuple(m.rawtags)):m.raw_page(window,tag)
        N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
        m[0x2ff]=255
        before={at:m[at]for at in UI.EXTRAS};before.update({r['variant_pointer']:m[r['variant_pointer']]for r in UI.Huff.Five.semantic(raw)[0]if r['variant_pointer']})
        ui_before=bytes(m[0x73c5:0x73d1]);maps=tuple(m.rawtags);banks=tuple(map(bytes,m.ram[1:8]))
        m.picture_watch=True;m.picture_minimum=255;m.picture_lowmarks=[]
        try:N.invoke(m,'SoundTestQueue')
        except Exception:
            print('BGM_PICTURE_STACK '+json.dumps(dict(name=name,marks=m.picture_lowmarks)),flush=True);raise
        m.picture_watch=False
        assert all(m[at]==value for at,value in before.items()),(name,'Preferences/audio/context',[(hex(at),value,m[at])for at,value in before.items()if m[at]!=value])
        assert bytes(m[0x73c5:0x73d1])==ui_before and tuple(m.rawtags)==maps
        assert tuple(map(bytes,m.ram[1:8]))==banks,(name,'Actor/musicWRAM1..7')
        queue_size=m[0x4ae];assert queue_size<=84 and m[0x4af+queue_size]==0
        packet=bytes(m[0x4af:0x4b0+queue_size]).hex();chr_selectors=bytes(m[0x147:0x153]).hex();chr_modes=bytes(m[0x73e0:0x73ec]).hex()
        m.bgm_publication_watch=True;m.bgm_mask_writes=[]
        nmi_cycles=UI.Names.Fixture.P.normal_nmi(m);m.bgm_publication_watch=False;actual=Audit.Portrait.pixel_summary(m)
        assert actual['normalized_indexed_pixels_SHA256']==expected['normalized_indexed_pixels_SHA256'],(name,'Canonical shape',expected,actual)
        assert actual['pixel_bounds']is not None and 72<=actual['pixel_bounds']['top']<=actual['pixel_bounds']['bottom_inclusive']<=135,(name,'BGM image region',actual)
        used={p['attributes']&3 for p in actual['parts']}
        assert all(actual['sprite_palette'][4*p+1:4*p+4]==expected['sprite_palette'][4*p+1:4*p+4]for p in used),(name,'Canonical colors',expected,actual)
    return dict(passed=True,name=name,row=index,parts=actual['visible_parts'],bounds=actual['pixel_bounds'],queue_bytes=queue_size,
        image_SHA256=actual['normalized_indexed_pixels_SHA256'],used_colors={str(p):actual['sprite_palette'][4*p+1:4*p+4]for p in used},preferences_audio_8banks_maps_exact=True,
        queue=packet,CHR_selectors=chr_selectors,CHR_modes=chr_modes,normal_NMI_cycles_without_DMA=nmi_cycles,mask_writes=m.bgm_mask_writes)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--emit-only',action='store_true');ap.add_argument('--budget',action='store_true');ap.add_argument('rows',nargs='*',type=int);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();parent=UI.Shared.compose(UI.Names.compose(raw));built=UI.build(parent);image=built['image']
    budget_source=None
    if a.budget:
        import compose_menu_palette_budget_1214 as Budget
        image=Budget.compose(image);budget_source=UI.H(Path(Budget.__file__).read_bytes())
    if a.emit_only:
        rows=[one(raw,image,i)for i in a.rows or range(75)]
        result=dict(passed=len(rows)==75,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),
            source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),
            palette_budget_source_SHA256=budget_source,initialization='Actual GetAreaPalette(normal ground), normal NMI, then actual blankBuildScreen/menu producer',
            actual_rows=[r['row']for r in rows],normalized_pixel_matrix_SHA256=UI.H(json.dumps(rows,sort_keys=True).encode()),
            canonical_pixels_used_colors_preferences_audio4_all7otherWRAMbanks_maps_exact=True,
            maximum_queue_bytes=max(r['queue_bytes']for r in rows),minimum_visible_top=min(r['bounds']['top']for r in rows),maximum_visible_bottom=max(r['bounds']['bottom_inclusive']for r in rows))
        if a.rows:result['timing_rows']=rows
        print('BGM_PICTURE_MATRIX '+json.dumps(result,separators=(',',':')),flush=True);return
    assert a.output is not None;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='BGM_UI_pictures_1214';q=outer.get(key,{})
    if q.get('candidate_SHA256')!=UI.H(image):
        previous=q;q=dict(rows={})
        if previous.get('rows')and previous.get('journal'):
            old=bytearray(parent)
            for r in previous['journal']:
                at=r['offset'];before,after=bytes.fromhex(r['before']),bytes.fromhex(r['after']);assert old[at:at+len(before)]==before
                old[at:at+len(after)]=after
            assert UI.H(old)==previous['candidate_SHA256']
            diffs=[i for i,(x,y)in enumerate(zip(old,image))if x!=y]
            shift=UI.off(99,built['symbols']['TranslateY']+9)
            if diffs==[shift]and(old[shift],image[shift],image[shift-1])==(64,72,0xe9):
                inventory=outer['all_roster_palette_preview_pair_v2_1214'];assert inventory['complete']
                bounds=[r['bounds']for r in inventory['rows'].values()if r['bounds']]
                assert min(r['top']for r in bounds)>=153 and max(r['bottom_inclusive']for r in bounds)<=200
                q['rows']=json.loads(json.dumps(previous['rows']))
                for row in q['rows'].values():row['bounds']['top']-=8;row['bounds']['bottom_inclusive']-=8
                q['translation_lift']=dict(passed=True,prior_candidate_SHA256=previous['candidate_SHA256'],prior_source_SHA256=previous['source_SHA256'],
                    preserved_rows=len(q['rows']),single_changed_byte=shift,old_subtraction=64,new_subtraction=72,
                    source_menu_visible_pixel_range=[153,200],new_visible_pixel_range=[81,128],
                    proof='Only immediateSBC operand differs. All actual visibleOAMY remainnonnegative, C staysset; followingX-loop controls ignoreA/N/Z. Normalizedpixels/colors, text/preferences/maps/audio untouched. Each prior qualified bound shiftsup8 withoutcropping.')
    q.update(parent_SHA256=UI.H(raw),prerequisite_parent_SHA256=UI.H(parent),candidate_SHA256=UI.H(image),source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),metadata=built['metadata'],journal=built['journal'],symbols=built['symbols'],source=built['source']);outer[key]=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    for i in a.rows or range(75):
        if str(i)in q['rows']and q['rows'][str(i)].get('image_SHA256'):continue
        row=one(raw,image,i);q['rows'][str(i)]=row;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('BGM_PICTURE '+json.dumps(row,separators=(',',':')),flush=True)
    q['picture_rows_passed']=len(q['rows'])==75
    q['maximum_observed_queue_bytes']=max(row['queue_bytes']for row in q['rows'].values())
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
