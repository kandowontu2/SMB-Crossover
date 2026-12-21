"""Bind the exact Karnov data repair to preserved source and fresh native gates.

Root runs this after EB delivery, future Pin journal preparation and the Karnov
before/after probe. No Mesen, ROM output or installation occurs here.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import prepare_karnov_header_hint_1221 as Source
import probe_karnov_header_hint_native_1221 as Native
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PROOF='karnov-header-hint-nightly-qualification-1221.json'


def run(out,native_path):
    import census_roster_lives_costs_1221 as Census
    assert H(Path(Source.__file__).read_bytes())==Native.SOURCE_SHA256
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=installed.read_bytes()
    assert H(raw)==Native.PARENT==Source.PARENT
    image,spans=Source.plan(raw);assert H(image)==Native.CHILD and Source.inverse(image,raw)==raw
    assert len(raw)==len(image)==2097168 and len(spans)==3
    assert [(at,len(old))for at,old,new in spans]==[(244437,16),(1465328,16),(2093173,1)]
    assert spans[0][1:]==spans[1][1:]and spans[0][1][:4]==spans[0][2][:4]
    assert spans[2][1:]==(b'\x4a',b'\x30')and sum(a!=b for a,b in zip(raw,image))==25
    assert all(len(old)==len(new)for at,old,new in spans)
    allowed={i for at,old,new in spans for i in range(at,at+len(old))}
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(raw,image)))
    assert image[Source.HINT-16:Source.HINT+20]==Source.PACKET[:16]+b'\x30'+Source.PACKET[17:]
    regions=[(0x2023,12),(0x2030,7),(0x2037,2),(0x2057,2)]
    assert all(a+n<=b or b+m<=a for j,(a,n)in enumerate(regions)for b,m in regions[j+1:])
    assert all(a+n<=0x2040 or a>=0x2052 for a,n in regions)
    proofs={};sources={}
    def read(name,path=None):
        target=ROOT/'docs/qa'/name
        source=path if path and path.is_absolute()else ROOT/path if path else target
        blob=source.read_bytes();proofs[target.relative_to(ROOT).as_posix()]=H(blob)
        return json.loads(blob),blob
    source,source_blob=read('karnov-header-hint-source-1221.json')
    assert(source['parent_SHA256'],source['candidate_SHA256'])==(Native.PARENT,Native.CHILD)
    assert source['source_SHA256']==Native.SOURCE_SHA256
    assert source['restore_spans']==[dict(file_start=at,before_hex=a.hex(),after_hex=b.hex())for at,a,b in spans]
    assert source['changed_bytes']==25 and source['native_qualified']is False and source['ROM_outputs']==0
    # The original source plan was made on4e79, with private EB as its parent.
    assert (source['pending_parent_is_private'],source['actual_installed_SHA256'])in(
        (True,'4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7'),
        (False,Native.PARENT))
    parent,_=read('music-literal-batch-nightly-qualification-1221.json')
    delivery,_=read('music-literal-batch-nightly-delivery-1221.json')
    assert parent['qualified']is True and parent['image_SHA256']==Native.PARENT
    assert delivery['passed']is True and delivery['installed']is True and delivery['installed_SHA256']==Native.PARENT
    native,blob=read('karnov-header-hint-native-1221.json',native_path)
    assert native['schema']=='karnov-header-hint-native-1221/v1'and native['passed']is True
    index=native['successful_attempt'];assert isinstance(index,int)and 0<=index<len(native['attempts'])
    attempt=native['attempts'][index]
    assert attempt['passed']is True and(attempt['parent_SHA256'],attempt['candidate_SHA256'])==(Native.PARENT,Native.CHILD)
    assert attempt['source_SHA256']==H(Path(Native.__file__).read_bytes())and attempt['component_SHA256']==Native.SOURCE_SHA256
    assert attempt['controller_restored']and attempt['queue_ROM_restored']and attempt['installed_unchanged']
    assert attempt['ROM_outputs']==0 and attempt['PNG_files_retained']in(0,1)and attempt['script_RAM_writes']is False
    assert attempt['historical_census']==Native.historical_case()
    assert set(attempt['controls'])=={'before','after'}
    for key,payload,name in(('before',raw,'KARNSELECT'),('after',image,'KARNOV')):
        control=attempt['controls'][key];receipt=control['receipt'];execution=control['execution'];qm=receipt['qm']
        assert control['passed']is True and not control['errors']and control['stage_name']==name
        assert execution['passed']is True and execution['returncode']==0 and execution['ROM_SHA256']==H(payload)
        assert execution['script_SHA256']==control['expected_Lua_SHA256']==control['actual_Lua_SHA256']
        assert execution['capture_watchdog']and execution['shared_Mesen_queue']and execution['outputs_written']==0
        assert receipt['passed']is True and receipt['script_RAM_writes']==0 and len(control['image_hashes'])==3
        assert control['canonical_name_exact']==(key=='after')
        k=qm['karnov_hint'];expected=list(payload[Source.COOKIE:Source.COOKIE+16])
        assert k['callback']=='endFrame'and k['cookie_RAM2']==k['cookie_RAM3']==expected==control['cache_cookie_expected']
        assert k['packet_RAM2']==list(payload[Source.HINT-16:Source.HINT+20])
        assert Native.glyph_text(qm['menu_name_tiles'])==Native.glyph_text(qm['lives']['top_name_row'][:18])=='KARNOV'
        assert Native.glyph_text(qm['stage_top_name_row'][:18])==name
        assert len(qm['stage_Main_costs'])>=16 and k['frame']>=qm['first_stage_frame']+24
        assert k['hint_2030'if key=='after'else'old_hint_204A']==Native.HINT
        Census.check_dependencies(control['dependencies'])
        for path,digest in control['dependencies'].items():
            if path in sources:assert sources[path]==digest,path
            sources[path]=digest
    comparison=attempt['comparison']
    for key in('menu_picture_exact','lives_picture_exact','menu_name_exact','lives_name_exact','card_interval_exact','confirm_to_lives_exact'):
        assert comparison[key]is True,key
    pixels=comparison['stage_pixels']
    assert pixels['passed']is True and pixels['dimensions']==[256,240]
    assert pixels['excluded_rectangles_half_open']==[list(q)for q in Native.RECTANGLES]
    assert pixels['compared_pixels']==60544 and pixels['changed_outside_rectangles']==0 and pixels['changed_inside_rectangles']>0
    assert pixels['outside_RGB_SHA256'][0]==pixels['outside_RGB_SHA256'][1]
    before,after=(attempt['controls'][k]for k in('before','after'))
    assert before['image_hashes'][:2]==after['image_hashes'][:2]
    if attempt['PNG_files_retained']:
        preview=attempt['stage_preview'];assert preview['path']=='after-stage.png'and preview['unaltered_native_capture']is True
        assert H((native_path.parent/preview['path']).read_bytes())==preview['SHA256']==after['image_hashes'][2]
    operational=(Path(__file__),ROOT/'tools/audit/install_karnov_header_hint_nightly_1221.py',Path(Native.__file__),
        Path(Source.__file__),Path(Pin.__file__),ROOT/'tools/audit/profile_boot_native_1214.py',
        ROOT/'tools/audit/nightly_patch_guard_v1.py',ROOT/'tools/audit/capture_budget.py',
        ROOT/'tools/audit/mesen_session_guard_v1.py',ROOT/'tools/audit/run_stdout_mesen_1110.py',
        ROOT/'tools/audit/run_bounded_build_v1.py',ROOT/'tools/audit/build_storage_guard_v1.py')
    for path in operational:
        name=path.relative_to(ROOT).as_posix();digest=H(path.read_bytes())
        if name in sources:assert sources[name]==digest,name
        sources[name]=digest
    result=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=Native.PARENT,image_SHA256=Native.CHILD,
        sources=[dict(path=name,SHA256=digest)for name,digest in sorted(sources.items())],proofs=proofs,
        operational_helpers=[p.relative_to(ROOT).as_posix()for p in operational],
        restore_spans=source['restore_spans'],exact_inverse=True,changed_bytes=25,
        executable_instructions_and_assets_literal=True,all_other_bytes_literal=True,new_allocation=False,
        hint_data=dict(file_offset=Source.HINT,CHR_page=1020,CHR_offset=101,WRAM2_address=0xcd65,
            PPU_before=0x204a,PPU_after=0x2030,text_glyphs=Native.HINT,packet_bytes=36,regions_after=regions),
        physical_cache_cookies=dict(banks=[2,3],offset=0x1fe0,bytes=16,prefix_literal=True,
            value=after['cache_cookie_expected'],actual_endFrame_both_exact=True),
        verification=dict(historical_failed_census=attempt['historical_census'],fresh_parent_stage_name='KARNSELECT',
            child_canonical_stage_name='KARNOV',full_lives_picture_exact=True,full_menu_picture_exact=True,
            stage_pixels=pixels,real_stage_Main_completions=16,minimum_physical_stage_frames=24,
            script_RAM_writes=0,successful_native_attempt=index,earlier_attempts_preserved=len(native['attempts'])-1),
        delivery_pending='Actual same-name Downloads cold boot and Karnov repetition against the exact tested child.',
        inherited_scope='EB source17/native576-BGM and earlier proofs retain their original image hashes. This data-only repair has its own fresh Karnov comparison; no old result relabelled.',
        limitations='Initial Karnov header repair only. Full1-1 completion, remaining lives loading/exit/stage lag and all-roster regressions remain open. No release/patch/backup/public tester action.')
    assert Pin.JOURNALS[0]==PROOF and Pin.JOURNALS[1]=='music-literal-batch-nightly-qualification-1221.json'
    normalized=Pin.normalize(raw);assert H(normalized)==Pin.PIN and Pin.reverse(image,result)==raw
    assert installed.read_bytes()==raw and attempt['historical_census']==Native.historical_case()
    # Retain only after every gate passes; preserve the source plan and census.
    (ROOT/'docs/qa/karnov-header-hint-native-1221.json').write_bytes(blob)
    out.mkdir(parents=True,exist_ok=True);data=(json.dumps(result,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(data);(ROOT/'docs/qa'/PROOF).write_bytes(data)
    assert Pin.normalize(image)==normalized and installed.read_bytes()==raw
    print('KARNOV_HINT_NIGHTLY_QUALIFIED',Native.CHILD,25,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--native',type=Path,default=Path('build/karnov-header-hint-native-1221/receipt.json'))
    a=p.parse_args();run(a.output,a.native)
