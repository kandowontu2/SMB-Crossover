"""Compose independently qualified far-tail and NMI stages on current0b731.

No ROM output is written. A root qualification receipt is produced only after
both frozen component receipts and the combined source-CPU checks pass.
"""
from hashlib import sha256
import json
from pathlib import Path

import compose_shared_dmc_funding_1130 as Funding

PARENT = Funding.PARENT
TAIL_PROOF = Path('build/shared-naked-tail-1130/receipt.json')
NMI_PROOF = Path('build/shared-nmi-admission-1130/receipt.json')
OUTPUT = Path('build/shared-tail-audio-current-1130/receipt.json')
H = lambda raw: sha256(raw).hexdigest()


def component_proofs():
    proofs = [json.loads(path.read_text()) for path in (TAIL_PROOF, NMI_PROOF)]
    for proof in proofs:
        assert proof['passed'] and proof['source_CPU_only'] and not proof['Mesen']
        assert proof['bindings']
        for filename, digest in proof['bindings'].items():
            assert H(Path(filename).read_bytes()) == digest, ('Frozen source', filename)
    assert proofs[0]['parent_SHA256'] == PARENT
    return proofs


def compose(raw):
    import compose_shared_naked_tail_1130 as Tail
    import compose_shared_nmi_admission_1130 as Nmi
    assert H(raw) == PARENT
    tail_proof, nmi_proof = component_proofs()
    funded = Funding.compose(raw)
    assert H(funded) == nmi_proof['parent_SHA256']
    main = Tail.compose(raw)
    audio = Nmi.compose(funded)
    assert H(main) == tail_proof['candidate_SHA256']
    assert H(audio) == nmi_proof['candidate_SHA256']
    main_delta = {i for i, (a, b) in enumerate(zip(funded, main)) if a != b}
    audio_delta = {i for i, (a, b) in enumerate(zip(funded, audio)) if a != b}
    assert main_delta and audio_delta and main_delta.isdisjoint(audio_delta)
    combined = Nmi.compose(main)
    alternate = bytearray(audio)
    for i in main_delta:
        assert alternate[i] == funded[i]
        alternate[i] = main[i]
    assert combined == bytes(alternate), 'Both independent stage orders'
    assert Nmi.inverse(combined) == main
    assert Tail.inverse(main) == raw and Funding.inverse(funded) == raw
    return combined


def inverse(image):
    import compose_shared_naked_tail_1130 as Tail
    import compose_shared_nmi_admission_1130 as Nmi
    raw = Tail.inverse(Nmi.inverse(image))
    assert H(raw) == PARENT and compose(raw) == image
    return raw


def qualify(raw):
    import check_shinobi_shared_epoch_1130 as E
    import profile_current_cpu_pages_1130 as Profile
    import check_shared_nmi_admission_1130 as NmiChecks
    import check_shared_nmi_mapper_gap_1130 as GapChecks
    from unittest.mock import patch
    image = compose(raw)
    assert inverse(image) == raw
    N, B = E.N, E.B
    original_cpu = N.NesMPU
    helper_entries = 0

    class Strict(original_cpu):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.combined_image = getattr(self.memory, 'bundle', {}).get('raw') == image

        def step(self):
            nonlocal helper_entries
            if self.combined_image and self.pc in (0xfe2c, 0xfe2f):
                m = self.memory
                word = m[0x100+((self.sp+1)&255)] + 256*m[0x100+((self.sp+2)&255)]
                assert word == 0x16d and m.rawtags[3] in (247, 248, 253, 255)
                helper_entries += 1
            return super().step()

    class Returned(E.Cold):
        def run(self, cpu, stop):
            super().run(cpu, stop)
            self.registers = (cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, cpu.pc)
            self.live_stack = bytes(cpu.memory[0x101+cpu.sp:0x200])

    names = ('MARIO', 'BASS', 'MINI MARIO', 'HULK HOGAN', 'MR GIMMICK',
             'ARTHUR', 'SMB2 MARIO', 'ROGUE DAWN', 'SAMUS ARAN', 'FF FIGHTER',
             'KARNOV', 'SIMON BELMONT')
    rows, seed_pairs = [], {}
    with patch.object(N, 'NesMPU', Strict):
        for name in names:
            pair = [Profile.start(payload, name) for payload in (raw, image)]
            E.equal(*pair, (name, 'combined actual cold/menu/Start'))
            seed_pairs[name] = tuple(N.fork(model) for model in pair)
            # B.main_step creates a fresh foreground CPU after its NMI.
            # Check NMI foreground registers/stack explicitly as well.
            direct_nmi_saved = [NmiChecks.paired_nmi(pair,
                (name, 'combined NMI ABI', lag), lag) for lag in (False, True)]
            main_saved, nmi_saved = [], []
            for pad in (0, 1, 129, 0, 2, 64)*3:
                for model in pair:
                    E.Shared.clear(model)
                traces = [Returned(), Returned()]
                costs = [B.main_step(model, pad, trace)
                         for model, trace in zip(pair, traces)]
                assert traces[0].registers == traces[1].registers
                assert traces[0].live_stack == traces[1].live_stack
                E.equal(*pair, (name, 'combined Main+NMI', pad))
                ports = [[(a, v) for a, v in model.writes
                          if 0x4000 <= a <= 0x4017 or 0x5000 <= a <= 0x5015]
                         for model in pair]
                assert ports[0] == ports[1], (name, 'ordered native/MMC5 APU')
                main_saved.append(costs[0][0]-costs[1][0])
                nmi_saved.append(costs[0][1]-costs[1][1])
            row = dict(character=name, updates=len(main_saved),
                Main_min_saved=min(main_saved), Main_max_saved=max(main_saved),
                NMI_min_saved=min(nmi_saved), NMI_max_saved=max(nmi_saved),
                explicit_normal_lag_NMI_ABI_saved=direct_nmi_saved,
                source_main_and_nmi_cycles_saved=sum(main_saved)+sum(nmi_saved))
            rows.append(row)
            print('COMBINED_CPU '+json.dumps(row, separators=(',', ':')), flush=True)
        mapper_gaps = GapChecks.mapper_gap_pairs(raw, image, seeds=seed_pairs)
    assert helper_entries > 0
    proof = dict(passed=True, source_CPU_only=True, Mesen=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image),
        component_receipts={str(path): H(path.read_bytes()) for path in (TAIL_PROOF, NMI_PROOF)},
        component_proofs=component_proofs(),
        both_orders_and_inverse_exact=True, actual_cold_and_Main_pairs=rows,
        strict_naked_SFC_and_E_entries=helper_entries,
        mapper_gaps=mapper_gaps,
        full_Main_NMI_AXYP_live_stack_native_SMC_physical_WRAM_OAM_PPU_and_ordered_APU_exact=True,
        scope='Combined normal NMI and18 Main inputs per12 actual menu identities. Individual component receipts retain broader domains; no native cadence or full stage claim.')
    proof['bindings'] = {str(path): H(path.read_bytes()) for path in (
        Path(__file__), Path(Funding.__file__), TAIL_PROOF, NMI_PROOF,
        Path(NmiChecks.__file__), Path(Profile.__file__), Path(E.__file__),
        Path(GapChecks.__file__),
        Path('tools/audit/compose_shared_naked_tail_1130.py'),
        Path('tools/audit/compose_shared_nmi_admission_1130.py'))}
    return proof


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', action='store_true')
    args = parser.parse_args()
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    proof = qualify(raw)
    if args.receipt:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        assert not OUTPUT.exists(), 'Keep the single completed component receipt immutable'
        OUTPUT.write_text(json.dumps(proof, indent=2)+'\n')
    print('COMBINED_PASS '+json.dumps(dict(passed=proof['passed'],
        parent_SHA256=proof['parent_SHA256'], candidate_SHA256=proof['candidate_SHA256'],
        actual_cohorts=len(proof['actual_cold_and_Main_pairs']),
        strict_naked_SFC_and_E_entries=proof['strict_naked_SFC_and_E_entries'],
        receipt=str(OUTPUT) if args.receipt else None), separators=(',', ':')), flush=True)
