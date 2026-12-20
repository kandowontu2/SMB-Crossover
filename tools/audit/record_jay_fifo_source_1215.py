"""Retain the unlinked FIFO proof; installed ROM bytes stay unchanged."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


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
    result=dict(private_research=True,installable=False,goal_complete=False,FIFO_Mesen=False,compact_control_Mesen=True,
        installed_ROM_unchanged_SHA256=parent,proofs=proofs,recorder_SHA256=H(Path(__file__).read_bytes()),
        scope='Six exact8763-byte synthetic FIFO comparisons. Consumer23B, producer167B, mapping32B. Full executable mount/NMI/lifecycle/PPU/native qualification remains open.')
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
    output.mkdir(parents=True,exist_ok=True)
    blob=(json.dumps(result,indent=2)+'\n').encode()
    (output/'receipt.json').write_bytes(blob)
    (docs/'jay-fifo-source-milestone-1215.json').write_bytes(blob)
    assert H(installed.read_bytes())==parent
    print('JAY_FIFO_SOURCE_SAVED',parent,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    main(p.parse_args().output)
