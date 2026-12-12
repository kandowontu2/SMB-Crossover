"""Exact footprint/fixture bridge for unchanged foreign native controls.

Only new-owner C108 code and its two E caller operands changed after the
21-cohort native run. Reconstruct both images from source and retain that
run as its actual old-image evidence, rather than relabeling its ROM hash.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import types

import compose_kirby_smb3_host_1211 as Current
import run_kirby_smb3_music_controls_native_1211 as Native

ROOT=Current.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/kirby-legacy-controls-reuse-1211/receipt.json'
OLD='70f25376c4970a3e8d0cb0438d50a89c7c89be2c20c658927c1da6c54ec13bb4'
NEW='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'
PROOF=ROOT/'docs/qa/kirby-smb3-legacy-controls-native-1211.json'
PROOF_SHA='a71a1a174d6f035d53141c224f99200cdeb3cdd4220cb750cbbed888b9158ff3'


def main():
    source=subprocess.check_output(['git','show','dada7e40:tools/audit/compose_kirby_smb3_host_1211.py'],cwd=ROOT)
    assert H(source)=='fa3e6e6c72c992aff40d13d9624fcc38986b8fca16a3283540ca9da84d87b78f'
    old=types.ModuleType('retained_joint_70f_constructor')
    old.__file__=str(Path(Current.__file__).resolve())
    exec(compile(source,old.__file__,'exec'),old.__dict__)
    raw=Current.parent();before=old.compose(raw);after=Current.compose(raw)
    assert H(before)==OLD and H(after)==NEW
    changed=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b]
    banks=sorted({(at-16)//8192 for at in changed})
    assert banks==[108,109,110]
    assert old.program()['a']['images']==Current.program()['a']['images']
    assert old.program()['gate']['images']==Current.program()['gate']['images']
    e_caller=[]
    for bank in (109,110):
        base=16+bank*8192
        slots=[at-base for at in changed if base<=at<base+8192]
        assert len(slots)<=2
        jsr=Current.program()['e']['symbols']['JCallBridge']
        prior_pc=old.program()['symbols']['JDispatch'];now_pc=Current.program()['symbols']['JDispatch']
        opcode=b'\x20'+prior_pc.to_bytes(2,'little')
        view=before[base:base+8192];at=view.index(opcode,jsr&8191,(jsr&8191)+64)
        assert set(slots)<={at+1,at+2}
        assert after[base+at:base+at+3]==b'\x20'+now_pc.to_bytes(2,'little')
        e_caller.append(dict(bank=bank,PC=0xe000+at,old_dispatch=prior_pc,new_dispatch=now_pc))
    assert H(PROOF.read_bytes())==PROOF_SHA
    proof=json.loads(PROOF.read_bytes());assert proof['passed'] and proof['candidate_SHA256']==OLD
    assert [r['name'] for r in proof['cases']]==list(Native.NAMES)
    roster=Native.Base.O.G.Current.Cadence.Previous.roster(raw);rows=[]
    for row in proof['cases']:
        name=row['name'];identity=roster[name]
        assert identity['raw'] not in (13,17)
        if identity['raw']==27:assert identity['variants']['FmAlts']&8
        assert row['passed']
        for result in row['results']:
            image=raw if result['mode']=='parent' else before
            text=Native.controller(image,identity,H(image))
            assert H(text.encode())==result['result']['script_SHA256'],('Actual foreign controller',name,result['mode'])
        a=Native.controller(before,identity,OLD)
        b=Native.controller(after,identity,NEW)
        assert a.count(OLD)==b.count(NEW)==1
        assert a.replace(OLD,'ROM_HASH')==b.replace(NEW,'ROM_HASH')
        rows.append(dict(name=name,raw=identity['raw'],native_compared_frames=row['native_APU_prefix_frames']))
    q=dict(passed=True,source_CPU_bridge_only=True,Mesen=False,ROM_files=0,
        original_native_image=OLD,candidate_SHA256=NEW,changed_banks=banks,
        A102_and_C38_dispatch_bytes_literal=True,only_E_changes_are_dispatch_relocations=e_caller,
        actual_foreign_fixture_bytes_reconstructed=True,rows=rows,
        old_native_receipt=dict(path=PROOF.relative_to(ROOT).as_posix(),SHA256=PROOF_SHA),
        reconstructed_old_constructor_git='dada7e40',
        cold_ingress_domain='21 actual cold menu/controller inputs exclude raw13/raw17; SMB1 Bowser raw27 has FmAlts.bit8 set. Literal C38/A102 admission enters C108 only for raw13/raw17/raw27-bit8clear, with OperMode1. No target music started in those foreign cold/menu profiles.',
        scope='Retains the exact executed21-cohort old-image native results through a literal unchanged foreign-byte/input projection. Does not claim21 fresh Mesen reruns on the new image or foreign-after-owner lifecycle from these cold openings.',
        bindings={str(p.resolve()):H(p.read_bytes()) for p in (Path(__file__),Path(Current.__file__),Path(Native.__file__),PROOF)})
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JOINT_LEGACY_REUSE '+json.dumps(dict(passed=True,rows=len(rows),changed_banks=banks,SHA256=H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':main()
