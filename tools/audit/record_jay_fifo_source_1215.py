"""Retain compact source/native loading studies; installed bytes unchanged."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def retained(name):
    generated=ROOT/'build'/name/'receipt.json'
    return (generated if generated.exists() else ROOT/'docs/qa'/(name+'.json')).read_bytes()


def main(output):
    docs=ROOT/'docs/qa'
    installed=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    parent='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
    assert H(installed.read_bytes())==parent
    data=(ROOT/'build/jay-fifo-transport-1215/receipt.json').read_bytes()
    fifo=json.loads(data)
    assert fifo['passed'] and fifo['source_only'] and not fifo['installable']
    assert fifo['source_SHA256']==H((ROOT/'tools/audit/study_jay_fifo_transport_1215.py').read_bytes())
    assert fifo['parent_SHA256']==parent and len(fifo['cases'])==6
    assert all(r['emitted']==8763 and r['invalid_source_page_cases']==247 for r in fifo['cases'])
    (docs/'jay-fifo-transport-1215.json').write_bytes(data)
    for name,script in (('jay-kernel-space-1215','study_jay_kernel_space_1215'),
                        ('jay-compact-current-1215','study_jay_compact_current_1215')):
        blob=(ROOT/'build'/name/'receipt.json').read_bytes()
        q=json.loads(blob)
        expected=H((ROOT/'tools/audit'/(script+'.py')).read_bytes())
        if q['source_SHA256']!=expected:
            # The shared unfinished source-study root may now contain its
            # descendant. Use the exact retained parent receipt, not its path.
            blob=(docs/(name+'.json')).read_bytes()
            q=json.loads(blob)
        assert q['passed'] and q['source_only'] and not q['Mesen']
        assert q['source_SHA256']==expected
        (docs/(name+'.json')).write_bytes(blob)
    identity=(ROOT/'build/jay-screen-identity-1215/receipt.json').read_bytes()
    iq=json.loads(identity)
    assert iq['passed'] and iq['source_SHA256']==H((ROOT/'tools/audit/study_jay_screen_identity_1215.py').read_bytes())
    (docs/'jay-screen-identity-1215.json').write_bytes(identity)
    failures=(ROOT/'build/jay-cooperative-faults-1215/receipt.json').read_bytes()
    fq=json.loads(failures)
    assert fq['passed'] and fq['source_SHA256']==H((ROOT/'tools/audit/check_jay_cooperative_failures_1215.py').read_bytes())
    (docs/'jay-cooperative-faults-1215.json').write_bytes(failures)
    proofs={}
    for name in ('jay-fifo-transport-1215','jay-nmi-funding-1215','jay-font-nonactor-readers-1215',
                 'jay-kernel-space-1215','jay-compact-current-1215','jay-nmi-compact-callers-1215'):
        path=docs/(name+'.json')
        proofs[name]=dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(path.read_bytes()))
    result=dict(private_research=True,installable=False,goal_complete=False,FIFO_Mesen=True,compact_control_Mesen=True,
        installed_ROM_unchanged_SHA256=parent,proofs=proofs,recorder_SHA256=H(Path(__file__).read_bytes()),
        scope='Connected private FIFO has actual native controls. Smaller32-byte refills preserve stable exact early text;64-byte refills overrun rendering and distort it. No installation qualification or goal-complete claim.')
    native=(ROOT/'build/jay-compact-native-1215/receipt.json').read_bytes()
    measured=json.loads(native)
    assert measured['installed_unchanged'] and measured['parent_SHA256']==parent
    assert measured['candidate_SHA256']=='73e4250890cd7a332fc46b514b552e320d60561f6d72863ba2c5c75d9d9bc08b'
    (docs/'jay-compact-native-1215.json').write_bytes(native)
    result['private_compact_native_control']=dict(
        candidate_SHA256=measured['candidate_SHA256'],
        image_hashes=measured['image_hashes'],
        phases=measured['receipt']['qm']['controller_frame_phases'],
        note='Correct cards/stage, but five loading missed-input frames regress from the initial private scheduler. Not qualified or delivered. This control contains no FIFO or NMI bridge.')
    result['native_controls']={}
    for directory in ('jay-fifo-native-1215','jay-stage-installed-1215','jay-fifo32-native-1215',
                      'jay-fifo-visible-1215','jay-fifo-budget-native-1215','jay-fifo-quanta-1215'):
        data=retained(directory);item=json.loads(data)
        assert item['installed_unchanged'] and item['parent_SHA256']==parent
        (docs/(directory+'.json')).write_bytes(data)
        metrics=item['receipt']['qm']
        result['native_controls'][directory]=dict(candidate_SHA256=item['candidate_SHA256'],
            phases=metrics['controller_frame_phases'],checks=item.get('checks'),
            loading_crop_hashes=metrics.get('loading_crop_hashes'),
            source=directory+'.json',SHA256=H(data))
    result['native_findings']=[
        'Settled8-frame32-byte control: early image equals final image at every pixel outside hidden16x32 portrait. Portrait area is black;749 observed loading crop frames share one hash.',
        'Initial black early screenshot was framebuffer latency. Do not infer a persistent black display from that first screenshot.',
        '64-byte88-output control: zero loading missed inputs, but13 loading crop states; rejected for rendering distortion. One correct screenshot does not qualify stability.',
        'Extended24-frame stage controls expose10 missed inputs in23 classified stage frames on both installedA146 and privateFIFO. Existing idle lag, not a new FIFO-only regression.',
        'Pre-card27 missed inputs remain. Actual largest pre-cardMain is704879 inclusive CPU cycles for music; initial loader mount136522. No remaining-lag completion claim.'
    ]
    source=(ROOT/'build/jay-joined-source-1215/receipt.json').read_bytes()
    source_proof=json.loads(source)
    assert source_proof['passed'] and not source_proof['logical_service_callback']
    assert source_proof['source_SHA256']==H((ROOT/'tools/audit/audit_jay_joined_source_1215.py').read_bytes())
    (docs/'jay-joined-source-1215.json').write_bytes(source)
    result['actual_joined_source']=dict(path='docs/qa/jay-joined-source-1215.json',SHA256=H(source),
        rows=[r['name']for r in source_proof['rows']],note='Real normal NMI provides all refills. Both complete decoded passes and all three final cache headers match; no physical-frame assertion.')
    menu_rows={}
    for name in ('jay-fifo-menu-1215','jay-fifo-menu-installed-1215','jay-fifo-menu-v3-1215'):
        blob=retained(name);q=json.loads(blob)
        (docs/(name+'.json')).write_bytes(blob)
        menu_rows[name]=dict(candidate_SHA256=q['candidate_SHA256'],checks=q['checks'],indicators=q['indicators'])
    result['menu_regression_controls']=menu_rows
    result['native_findings'].append('V2 NMI bridge adds8 header pixel changes during retained Mini Left transitions; same16-pulse installed control has0. Do not deliver V2. Mode-gated V3 passes all16 native cases with0 changes, as well as49 source full-NMI comparisons. These are component controls, not final delivery qualification.')
    native=retained('jay-bg11-native-1215');bg=json.loads(native)
    assert bg['installed_unchanged'] and bg['parent_SHA256']==parent
    assert bg['checks']['loading_crop_stable'] and bg['checks']['loading_text_pixels_exact']
    (docs/'jay-bg11-native-1215.json').write_bytes(native)
    result['BG11_native_control']=dict(candidate_SHA256=bg['candidate_SHA256'],checks=bg['checks'],
        phases=bg['receipt']['qm']['controller_frame_phases'],
        loading_crop_hashes=bg['receipt']['qm']['loading_crop_hashes'],
        note='64-byte refill/88-output quanta with V3 gate.503 loading crops stable, zero loading/display misses,589 loading frames. Exact final card. All-domain state/fallback/lifecycle proof and remaining before/stage lag still open.')
    output.mkdir(parents=True,exist_ok=True)
    blob=(json.dumps(result,indent=2)+'\n').encode()
    (output/'receipt.json').write_bytes(blob)
    (docs/'jay-fifo-source-milestone-1215.json').write_bytes(blob)
    path=docs/'continuation-current.json';continuation=json.loads(path.read_bytes())
    revision=continuation['current_revision_1215']
    revision['bg11_live_control_1215']=result['BG11_native_control']
    revision['menu_v3_live_control_1215']=menu_rows['jay-fifo-menu-v3-1215']
    revision['fifo_integration_current_1215']=(
        'Still private; installed/Drive A146 unchanged. Native joined32 FIFO keeps settled early text pixel-exact/stable across749 observed loading frames and finalJay portrait exact. Loading835frames with0 missed inputs; before27 remain. Larger64/88-output control has0 loading misses but13 text-crop states from raster overrun: rejected. Extended24-frame stage controls expose10 missed inputs in23 classified frames on BOTH installed and private; old4-update checks undercounted ongoing idle lag. Actual pre-cardMain music704879 and actor mount136522 inclusive CPU cycles. Joined32 source now runs actual normal-NMI producer (no logical callback),979 Task7 visits/835 Pump calls, both10855-byte outputs and three headers exact forJay. V2 bridge introduces8 header changes in16 Mini phase pulses vs installed0; do not install. Root V3 Mode1 gate funded within307B plus fixed19B is being qualified. Font agent pursues header-localBG11 restore; kernel agent circular FIFO; NMI agent generic music cold scheduler. See lives-screen-goal-current.md and jay-fifo-source-milestone-1215.json. Goal unfinished; no private ROM delivered.')
    revision['storage_cooperative_1215']=(
        'Build remains about3.0GB under20k files. Exact duplicate cleanup retained every unique private image and byte-identical QA receipts, then removed14 generated duplicates (344338 bytes). See jay-private-duplicate-cleanup-1215.json. Native receipts retained in docs/qa may outlive their disposable build copy; never assume old generated paths exist. All new runs remain bounded, no videos/frame forests.')
    path.write_text(json.dumps(continuation,indent=2)+'\n')
    assert H(installed.read_bytes())==parent
    print('JAY_FIFO_SOURCE_SAVED',parent,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    main(p.parse_args().output)
