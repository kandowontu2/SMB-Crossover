"""Verify one composed physical-body/held-Up candidate; two bounded outputs."""
import argparse
import json
from pathlib import Path

import compose_prince_body_reach_1129 as Fix
import check_prince_near_floor_up_1129 as UpCheck
import check_prince_pipe_only_hold_1129 as PhaseCheck
import compose_prince_export_bank_return_1129 as Render


def up_case(image, parent, reference, side, *, bob):
    N, mem = Fix.Near.Combined._model(image)
    private = Fix.Loader.extract(parent)[0][3]
    origin = int.from_bytes(private[0x536:0x538], 'little')
    resume = int.from_bytes(private[-3:-1], 'little')
    code, labels, _, _ = Fix.Near.worker(reference, origin, resume)
    assert Fix.Loader.extract(image)[0][3][origin - 0xA000:origin - 0xA000 + len(code)] == code
    options = {} if bob else dict(action=1, mode=1, y=176, foot=208, pose=5, source_y=128)
    q = UpCheck.step(N, mem, labels, side, **options)
    q.update(source_x=int.from_bytes(mem.ram[2][0x60F:0x611], 'little'),
             actor=list(mem.ram[2][0x616:0x619]),
             script=int.from_bytes(mem.ram[2][0x613:0x615], 'little'))
    assert q['admitted'] and (q['final_source_y'], q['final_foot']) == (128, 208), q
    return q


def own_checks(parent, image, *, quick=False):
    reference = Fix.reference83(parent)
    scoped = Fix.Scope.compose(parent)
    cases = {}
    up_rows = []
    for side in (1, 2):
        for bob in ((True,) if quick else (False, True)):
            old = up_case(scoped, parent, reference, side, bob=bob)
            new = up_case(image, parent, reference, side, bob=bob)
            assert {k:v for k,v in old.items() if k != 'instructions'} == {
                k:v for k,v in new.items() if k != 'instructions'}, (old, new)
            up_rows.append(dict(bob=bob, exact_state_vs996a=True, old=old, new=new))
    cases['Up'] = up_rows
    phases = []
    for left, tile in ((448, 0x14), (2144, 0x61)):
        for side in ((1,) if quick else (1, 2)):
            old = PhaseCheck.phase(scoped, left=left, tile=tile, side=side)
            new = PhaseCheck.phase(image, left=left, tile=tile, side=side)
            assert old == new, (old, new)
            phases.append(new)
    cases['pipe_and_stair_phases'] = phases
    caps = []
    for side in (1, 2):
        old = Fix.Near.Combined.control_fixture(scoped, side, completed_climb=True)
        new = Fix.Near.Combined.control_fixture(image, side, completed_climb=True)
        assert old == new, (old, new)
        caps.append(new)
    cases['completed_cap'] = caps
    renders = []
    for x, scroll, pose in (((897, 800, 6),) if quick else
                           ((433, 320, 15), (479, 320, 13), (897, 800, 6), (943, 800, 15))):
        old = Render.cpu_case(scoped, x, scroll, pose)
        new = Render.cpu_case(image, x, scroll, pose)
        assert old['native_OAM'] == new['native_OAM'] and old['RAM3_cache'] == new['RAM3_cache']
        assert new['cache_correct'] and new['visible_native_OAM_cells'] > 0
        assert new['RAM1_cache'] == [170, 187, 204, 221]
        renders.append(new)
    cases['native_render'] = renders
    assert Fix.inverse(image) == parent
    return dict(passed=True, cases=cases, inverse996a_exact=True,
        real_mapper_and_FarCallCommon=True, real_native_export_and_emitter=True,
        native_Mesen=False, scope='Explicit assembled component comparisons; root owns actual input-only route and video qualification')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--quick', action='store_true')
    args = ap.parse_args()
    parent = Path('build/prince-near-floor-up-1129/candidate.nes').read_bytes()
    assert Fix.H(parent) == Fix.PARENT
    image = Fix.compose(parent)
    proof = own_checks(parent, image, quick=args.quick)
    if not args.quick:
        scoped = Fix.Scope.compose(parent)
        proof['geometry'] = Fix.Geometry.check(Fix.reference83(parent),
            Fix.Loader.extract(scoped)[0], Fix.Loader.extract(image)[0])
        import check_prince_complete_contact_cold_1129 as Cold
        proof['cold'] = Cold.check(image)
    proof.update(parent_SHA256=Fix.H(parent), candidate_SHA256=Fix.H(image),
        components=Fix.components(parent)[1], payload_bytes=Fix.Loader.extract(image)[3],
        source_SHA256={str(Path(m.__file__).name):Fix.H(Path(m.__file__).read_bytes())
            for m in (Fix, Fix.Geometry, Fix.Scope, Fix.Near)}, installed=False)
    args.output.mkdir(exist_ok=True)
    candidate = args.output / 'candidate.nes'
    if not candidate.exists() or candidate.read_bytes() != image:
        candidate.write_bytes(image)
    (args.output / 'receipt.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({k:v for k,v in proof.items() if k != 'cases'}), flush=True)


if __name__ == '__main__':
    main()
