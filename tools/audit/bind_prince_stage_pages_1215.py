"""Verify Prince validator and qualification receipts before nightly delivery."""
import json,sys
from pathlib import Path
import install_verified_nightly_v1 as d
import check_prince_stage_recovery_1215 as recovery
import audit_prince_byte_restore_lifetime_1215 as validator

gate=recovery.gate
build=gate.build
out=gate.OUT.parent
proof='prince-stage-qualification-1215.json'

def validate(raw,image):
    old,new=build.inspect(raw),build.inspect(image)
    before,after=old['cookie'],new['cookie']
    assert before[:3]==after[:3]==bytes.fromhex('a72602') and before[3]!=after[3]
    assert new['chunks']==old['chunks'] and new['packed']==old['packed']
    assert old['rows']==new['rows'] and new['used']==old['used']==48053
    start=build.P.COOKIE
    assert raw[:start]==image[:start] and raw[start+16:1048592]==image[start+16:1048592]
    assert image[validator.off(65,0xaf23):validator.off(65,0xaf4f)]==bytes.fromhex(
        'ada17d48a2038ea17d8e1651a003b9e0dfd108d01288b9e0dfd108d00a8810eecae001d0e1b00118684cc280')
    assert image[validator.off(65,0xae8a):validator.off(65,0xaea4)]==bytes.fromhex(
        'a2038ea17d8e1651a00fb10899e0df8810f8cae001d0eb2097af')
    assert any(bytes.fromhex('adabc0c9a7') in chunk for chunk in new['chunks'])
    for status in range(256):
        assert validator.leaf(image,(after,after),status)
        assert not validator.leaf(image,(before,before),status)
        for bank in (0,1):
            for index in range(4):
                pair=[bytearray(after),bytearray(after)]
                pair[bank][index]^=1
                assert not validator.leaf(image,pair,status)
    return dict(cases=2560,previous=before.hex(),current=after.hex())

def qualify():
    raw=d.T.B.ROM.read_bytes()
    image=build.compose(raw)
    key=d.H(image)
    assert key=='8af0efdcf440797ed04345a06db0559fb0d260c47973b8891a961791e1168426'
    assert build.inverse(image)==raw
    auth=validate(raw,image)
    data=json.loads(gate.OUT.read_bytes())
    q=data['prince_stage_pages_1215']
    assert q['parent']==d.H(raw) and q['image']==key
    assert q['source']==d.H(Path(build.__file__).read_bytes()) and q['test']==d.H(Path(gate.__file__).read_bytes())
    assert q['checks']==168 and q['saved']==1162640
    for name in ('lifetime','mount','faults'):
        rec=q[name]
        assert rec['passed'] and rec['candidate_SHA256']==key and rec['parent_SHA256']==d.H(raw)
        assert rec['source_SHA256']==d.H(Path(getattr(recovery,name).__file__).read_bytes())
        assert rec['composer_source_SHA256']==q['source']
    assert q['lifetime']['no_retired_helper_execution'] and q['lifetime']['remount_bytes']==254
    assert q['lifetime']['restored_actor_instructions_and_operands_exact']
    assert len(q['mount']['rows'])==6 and all(r['events']['no_decoder_execution_after_fault'] for r in q['mount']['rows'])
    f=q['faults']
    assert len(f['faults'])==6 and len(f['transitions'])==len(f['warm'])==2
    assert f['legacy_private_stream_read_fault']['unchanged']
    name='PRINCE PERSIA'
    r=data['lives_native_foot'][key][name]['receipt']
    state=r['qm']
    assert r['menu_foot_pixels']['floor_matches_blue'] and r['menu_foot_pixels']['bounds'][3]==199
    assert state['confirm_to_lives_frames']==q['timings'][1]['delay']==159
    candidate=dict(confirm_to_lives_frames=159,lives_to_stage_frames=state['lives_to_stage_frames'],
        stage_Main_costs=state['stage_Main_costs'],native_execution=r['native_execution'],
        canonical_menu_lives_HUD_and_bottom199_passed=True)
    files=[Path(__file__),d.ROOT/'docs/qa/allocations/prince-byte-codec-1215.json',
        *(Path(m.__file__) for m in (d,d.Lives,build,build.codec,build.codec.Build,build.isr,
                                    gate,recovery,recovery.lifetime,recovery.mount,recovery.faults,validator))]
    record=dict(qualified=True,installed=False,parent_SHA256=d.H(raw),image_SHA256=key,
        sources=[dict(path=p.resolve().relative_to(d.ROOT).as_posix(),SHA256=d.H(p.read_bytes())) for p in files],
        private_native_controls={name:dict(candidate=candidate)},checks=q,validator=auth)
    (out/proof).write_text(json.dumps(record,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        d.install(d.ROOT/'docs/qa'/proof,build,out,'prince-stage-delivery-1215.json')
    else:
        qualify()
