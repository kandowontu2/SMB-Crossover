"""Bind the one-file menu-layout proof to the final reversible source."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_menu_preview_alignment_1214 as Align
import compose_menu_preview_floor_1214 as Floor
import qualify_menu_preview_alignment_1214 as Main
import qualify_menu_preview_alignment_isr_1214 as ISR
import qualify_menu_preview_alignment_bgm_1214 as BGM

H=lambda b:sha256(b).hexdigest()


def run(output):
    path=output/'receipt.json';outer=json.loads(path.read_bytes());raw=Align.ROM.read_bytes()
    parent=Align.Budget.compose(raw);image=Align.compose(parent)
    assert Align.inverse(image)==parent and Align.compose(image)==image and Align.inverse(parent)==parent
    assert Align.Budget.inverse(parent)==raw
    names=('Menu_preview_alignment_all101_1214','Menu_preview_alignment_stage_1214','Menu_preview_alignment_ISR_1214','Menu_preview_alignment_BGM_1214')
    proofs={key:outer[key]for key in names};source_sha=H(Path(Align.__file__).read_bytes())
    for key,q in proofs.items():
        assert q['passed']and q['composer_source_SHA256']==source_sha,(key,'Final source binding')
        if key!=names[-1]:assert(q['parent_SHA256'],q['candidate_SHA256'])==(H(parent),H(image))
    menu,stage,isr,bgm=[proofs[key]for key in names]
    assert len(menu['rows'])==101 and menu['source_SHA256']==H(Path(Main.__file__).read_bytes())
    assert all(row['passed']and row['new_bounds']['bottom_inclusive']==199 and row['external_alias_reads']==0 for row in menu['rows'].values())
    expected={'MARIO','QUICK MAN','SMB1 BOWSER','RAPHAEL','FF WHITE MAGE','BURNS'}
    assert set(stage['rows'])==expected and all(row['passed']for row in stage['rows'].values())
    assert stage['source_SHA256']==H(Path(Main.__file__).read_bytes())
    assert len(isr['rows'])==11 and isr['source_SHA256']==H(Path(ISR.__file__).read_bytes())
    vectors={kind:sum(row['vectors'][kind]for row in isr['rows'].values())for kind in('IRQ','NMI')}
    assert vectors=={'IRQ':603,'NMI':603}
    assert bgm['actual_BGM_state_at_alignment_entries']==[8]and bgm['OAM_scan_calls']==0
    assert bgm['source_SHA256']==H(Path(BGM.__file__).read_bytes())
    floor=Floor.review(raw);assert floor['passed'];outer['Menu_preview_blue_floor_1214']=floor
    source_paths=[Path(module.__file__)for module in(Align,Floor,Main,ISR,BGM)]
    q=dict(source_qualified=True,native_qualified=False,installed=False,source_only=True,Mesen=False,ROM_files=0,
        parent_ROM_SHA256=H(raw),palette_parent_SHA256=H(parent),alignment_candidate_SHA256=H(image),
        finalizer_source_SHA256=H(Path(__file__).read_bytes()),sources={str(p.as_posix()):H(p.read_bytes())for p in source_paths},
        grants=dict(path=Align.GRANT.as_posix(),SHA256=H(Align.GRANT.read_bytes()),keys=['menu_hint_writer_release','menu_hint_text_release','menu_palette_drop_nested_alignment']),
        owned=dict(PRG=66,compact_hint=[0xabc2,0xabec],alignment=[0xabec,0xac7d],exception_leaf=[0xaca5,0xacb5],directory=[0xbcb2,0xbcca],hook=[0xbb70,0xbb73],
            bytes={k:len(v)for k,v in Align.program()['images'].items()},no_new_RAM_or_CHR_allocation=True),
        all101=dict(cases=101,opaque_bottom_inclusive=199,hidden_Y239_255_exact=True,all64_OAM_slots=True,
            pixel_shapes_X_tiles_attributes_palettes_CHR_exact=True,public_AXYP_queue_VRAM_actor_music_notes_exact=True,external_alias_reads=0),
        continuation=dict(names=sorted(expected),actual_Start_lives_first4Main_exact=True,PlayerY_never_borrowed=True),
        interrupts=dict(actual_routes=11,distinct_heads=isr['distinct_reached_heads'],vectors=vectors,minimum_SP=min(row['minimum_SP']for row in isr['rows'].values()),
            exact_raw_AXYP_live_frame_all33SMC_maps_R0_M1=True,no_partial_OAM_or_queue_publication=True),
        BGM=dict(actual_stopped_Sunny=True,state=8,alignment_scan_calls=0,canonical_picture_and_full_returned_result_exact=True),
        floor=dict(changed_bytes=floor['changes'],bottom_inclusive=199,name_row_y200_unchanged=True),
        ordering='UI/Facing before Floor. Budget FIRST, Alignment SECOND; Floor last. Reverse Floor, Alignment, Budget, UI. Private walking worker held; A564 remainsA90060.',
        limits='Normal initialized101 authored character-select producers, cleared OAM before portrait and PlayerStatus0/PlayerSize1 from ScreenPalette. Hidden Y>=239 are ignored. QuickMan has CurrentOAMOffset0, so all64 OAM Y cells are inspected. No arbitrary corrupted tuples, old savestates, campaign, physical frame timing, native pixel or delivery claim.',
        root_native_pending='Actual character-select floor/feet screenshots and normal menu/lives controls on the final UI integration.')
    outer['Menu_preview_layout_final_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('MENU_PREVIEW_LAYOUT_SOURCE_QUALIFIED',H(image),vectors,'minSP',q['interrupts']['minimum_SP'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
