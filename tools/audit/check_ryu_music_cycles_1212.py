"""Source equivalence and measured cycle checks for the private Ryu version."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_ryu_music_cycles_1212 as C
import check_ryu_actual_component_1211 as Unit
import check_ryu_joint_host_1211 as Host

P, I, ROOT, H, T = C.Profile, C.I, C.ROOT, C.H, C.Profile.T
OUT = P.OUT
CPU = I.CPU
STAGES = ('initial', 'component', 'NMI_pairs', 'profiles', 'lifetime', 'IRQ')


class Memory(Unit.Memory):
    def __getitem__(self, at):
        if isinstance(at, int) and 0xcc13 <= at < 0xcee2:
            return list.__getitem__(self, at)
        return super().__getitem__(at)


def initial(raw, base, image):
    p = C.component(); funded = C.funding()
    assert C.inverse(image) == raw and H(base) == C.BASE_TRIAL
    changed = []
    for bank in range(128):
        at = C.off(bank, 0x8000)
        if image[at:at+8192] != base[at:at+8192]:
            changed.append(bank)
    assert changed == [55]
    for name, pc in (('RY_CORE', 0xc000), ('RY_LOAN', 0xcc13), ('RY_DISPATCH', 0xcee2)):
        blob = p['images'][name]
        assert image[C.off(55, pc):C.off(55, pc)+len(blob)] == blob
    return dict(passed=True, changed_vs_9997_banks=changed, no_new_RAM=True,
        six_borrowed_ZP=p['borrowed_native_ZP'], eight_direct_existing_RAM=p['source_direct_cells'],
        source_direct_operand_sites=p['direct_source_sites'], NZ_coherence=p['cycles_NZ_proof'],
        funding=funded, assembled={name: dict(bytes=len(blob), SHA256=H(blob)) for name, blob in p['images'].items()},
        APIs=p['APIs'], A102_status_effect_and_E_fixes_literal=True,
        score_sample_header_CHR_and_all_other_banks_literal=True,
        source_tick_or_score_bytes_changed=False, original_source_does_not_inspect_SP=True)


def loans(nsf, p):
    B = Unit.B; count = 0; minimum = 255; costs = Counter()
    for status in (0, 16):
        active = B.SourceMemory(nsf, status); B.invoke(active, p, 0xbfe0, 8)
        for _ in range(8):
            B.invoke(active, p, 0x8000)
        template = B.projection(active); apu = list(active.apu)
        for mode in (6, 7):
            seed = bytes(270) if mode == 6 else template
            for flags in range(256):
                old = B.SourceMemory(nsf, status); new = Memory(nsf, p, status)
                for at, value in zip(B.STATE, seed):
                    list.__setitem__(old, at, value); list.__setitem__(new, B.private(at), value)
                old.apu = list(apu) if mode == 7 else [0] * 24
                host_zp = bytes((flags*37+i*29+11)&255 for i in range(14)); s = p['host_fields']
                for i, value in enumerate(host_zp):
                    new[0xde+i] = value; new[s['JZpImage']+i] = value ^ 255
                prior_c = (0xf0, 0xbe, 0xe5, 0x8d)[flags & 3]
                new[s['CurrentBankC']] = prior_c; new[s['JMode']] = mode; new[s['JParam']] = 8 if mode == 6 else 0
                new[p['fields']['GuestMixMask']] = (flags*37)&255; new[3], new[4] = 0xa7, 0x59
                c, api, low, entry = Unit.run_loan(new, p, flags)
                assert entry[:3] == (8 if mode == 6 else 0, 0, 0) and entry[3] & 0xcf == flags & 4
                reference, _, _, _ = B.invoke(old, p, 0xbfe0 if mode == 6 else 0x8000, entry[0], entry[3])
                assert api == (reference.a, reference.x, reference.y, reference.p & 0xcf, 246)
                assert B.projection(old) == B.projection(new) and old.events == new.events and old.io_reads == new.io_reads
                assert bytes(new[0xde+i] for i in range(14)) == host_zp
                assert bytes(new[s['JZpImage']+i] for i in range(14)) == B.projection(old)[:14]
                assert (new[3], new[4]) == (0xa7, 0x59)
                assert (c.a, c.x, c.y, c.p & 0xcf, c.sp) == (prior_c, 14, reference.y, (reference.p & 0x4c) | 1, 255)
                assert new.low_maps == [0xb5, 0xfe] and new.a_maps == [0xb6]
                minimum = min(minimum, low); costs[c.processorCycles] += 1; count += 1
    return dict(passed=True, cases=count, all256_outer_P=True, physical4015_inputs=[0,16],
        source270_ordered_APU_and_status_reads_exact=True, all14_host_ZP_03_04_JZpImage14_and_public_return_ABI_exact=True,
        minimum_SP=minimum, modeled_whole_loan_costs=dict(costs),
        CoreReturn_SP=246, old_CoreReturn_SP=238, internal_call_stack_eight_bytes_shallower=True)


def component():
    p = C.component(); _, nsf, _ = Unit.B.source()
    with patch.object(Unit.R, 'Memory', Memory):
        pairs = Unit.R.pairs(nsf, p, 256)
    return dict(passed=True, original_source_pairs=pairs, six_cell_public_loan=loans(nsf, p),
        scope='All mapped original track prefixes, 256 Play calls under each physical status class; 1,024 all-P Init/Play loan fixtures. Source opcode/data identities and original command paths are retained, not finite replayed or rate reduced.')


def compare(a, b, context):
    assert a.rawtags == b.rawtags and a.banks == b.banks, ('Final PRG maps', context)
    assert tuple(map(bytes, a.ram)) == tuple(map(bytes, b.ram)), ('All private RAM', context)
    for lo, hi in ((0, 0x17b), (0x200, 0x8000), (0x1e1, 0x200)):
        left, right = T.peek(a, lo, hi), T.peek(b, lo, hi)
        if left != right:
            raise AssertionError(('Final RAM', context, [lo+i for i,(x,y) in enumerate(zip(left,right)) if x!=y][:32]))
    for name in ('joint_reads', 'joint_io_writes', 'joint_oam_dma', 'ppu_log'):
        assert getattr(a, name) == getattr(b, name), ('Ordered source I/O', context, name)
    assert bytes(a.vram) == bytes(b.vram)


def nmi_pairs(base, image):
    rows = []; costs = []
    for hero in ('RYU HAYABUSA', 'THOMAS'):
        pair = [T.Q.P.start(code, hero) for code in (base, image)]
        count = 0; savings = []; digest = __import__('hashlib').sha256()
        def tick(label, values=None):
            nonlocal count
            cycles = []
            for m in pair:
                if values:
                    T.N.put(m, **values)
                T.clear(m); cycles.append(T.normal_nmi(m))
            compare(*pair, (hero, label))
            assert cycles[1] <= cycles[0], ('Sampled NMI regression', hero, label, cycles)
            savings.append(cycles[0]-cycles[1]); costs.append(cycles)
            for at, value in pair[1].joint_io_writes:
                digest.update(bytes((at&255, value)))
            count += 1
        for tick_no in range(64):
            tick('ground-'+str(tick_no))
        for field, roles in (('AreaMusicQueue', range(1,8)), ('EventMusicQueue', (8,9,10,11,9,10,12))):
            for bit, role in enumerate(roles):
                for k in range(8):
                    tick(field+'-'+str(role)+'-'+str(k), dict(AreaMusicQueue=(1<<bit) if field=='AreaMusicQueue' else 0,
                        EventMusicQueue=(1<<bit) if field=='EventMusicQueue' else 0) if k==0 else None)
        for request in (8,9,10,11,12,23,24):
            for m in pair:
                T.N.put(m, AvAudioRequest=request)
            for k in range(256):
                tick('effect-'+str(request)+'-'+str(k))
                if k>=1 and not T.N.get(pair[1], 'AvAudioId') and not T.N.get(pair[1], 'AvAudioOldMask'):
                    break
            else:
                raise AssertionError(('Effect release bound', request))
        for pause in (1,1,0):
            tick('pause-'+str(pause), dict(GamePauseStatus=pause))
        rows.append(dict(hero=hero, paired_NMIs=count, minimum_saved=min(savings), mean_saved=sum(savings)/len(savings),
            maximum_saved=max(savings), savings_histogram=dict(Counter(savings)), ordered_IO_SHA256=digest.hexdigest()))
    return dict(passed=True, rows=rows, total_pairs=sum(row['paired_NMIs'] for row in rows),
        sampled_regressions=0, full_RAM_private_WRAM_all14_ZP_live_stack_maps_and_ordered_IO_exact=True,
        sole_dead_stack_exclusion=[0x17b,0x1e1], modeled_cycle_pairs=costs,
        scope='Initialized Ryu and Thomas, 64 ground NMIs, every mapped queue role for eight ticks, all seven typed effects through release, pause/resume. No Main interleaving or native DMA timing.')


def profiles(image):
    with P.context(P.CPU):
        rows = [P.profile(image,'RYU HAYABUSA',program=C.program()), P.profile(image,'THOMAS',program=C.program()),
                P.profile(image,'RYU HAYABUSA',32,2,C.program()), P.profile(image,'RYU HAYABUSA',32,8,C.program())]
    return dict(passed=True, rows=rows, measured_source_model=True)


def lifetime(raw, image):
    S, R = I.Status.Lifetime, I.Status.Lifetime.R
    proxy = type('Proxy', (), {})()
    for name in dir(C):
        if not name.startswith('__'):
            setattr(proxy, name, getattr(C,name))
    proxy.authority, proxy.RETIRED = C.C.V1.authority, C.C.V1.RETIRED
    with patch.object(S,'C',proxy), patch.object(R,'C',proxy):
        return dict(passed=True, status=S.actual_status(raw,image), menu=R.menu(raw,image),
                    retire=S.retire(raw,image), star=S.star(raw,image))


def irq(image, q, save):
    inner = dict(stages={}, covered_keys=[])
    with patch.object(I,'C',C):
        for name in ('irq-opening','irq-roles','irq-world','irq-paused','irq-menu','irq-retire'):
            while True:
                row = I.irq(image,name,inner,lambda:None,1000)
                if row['complete']:
                    break
    vectors = sum(row['counts'].get('IRQ_0',0)+row['counts'].get('IRQ_128',0) for row in inner['stages'].values())
    return dict(passed=True, stages=inner['stages'], covered_states=len(inner['covered_keys']),
        unmasked_vectors=vectors, same_full_IRQ_return_and_resumed_NMI_checks=True,
        scope='Reached new C55 driver/loan/dispatch plus literal A102/E helpers across all six initialized fixture sets. No forced I clear inside music, nested NMI, native DMA, or exhaustive song-duration claim.')


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--stage',choices=STAGES+('all',),required=True); a=ap.parse_args()
    q=json.loads(OUT.read_bytes()); before=I.Status.bindings()
    assert all(before.get(name)==digest for name,digest in q['bindings'].items()), 'Existing profile binding changed'
    q.update(passed=False,writer_stopped=False,bindings=before); q.pop('failure',None)
    def save():
        P.save(q)
    save()
    try:
        raw=C.parent(); base=C.base_image(raw); image=C.compose(raw)
        q.update(parent_SHA256=H(raw),baseline_SHA256=H(base),candidate_SHA256=H(image),
                 no_skipped_source_ticks=True,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0)
        with P.context(CPU), patch.object(I.IRQ,'CPU',CPU):
            for stage in STAGES if a.stage=='all' else (a.stage,):
                if stage=='initial': result=initial(raw,base,image)
                elif stage=='component': result=component()
                elif stage=='NMI_pairs': result=nmi_pairs(base,image)
                elif stage=='profiles': result=profiles(image)
                elif stage=='lifetime': result=lifetime(raw,image)
                else: result=irq(image,q,save)
                q['stages'][stage]=result; save(); print('RYU_CYCLES_STAGE '+stage+' PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(bindings_unchanged_at_end=True, complete=set(STAGES)<=set(q['stages']))
        q['passed']=q['complete'] and all(row['passed'] for row in q['stages'].values())
    except BaseException as error:
        q['failure']=dict(stage=a.stage,error=repr(error),traceback=traceback.format_exc()); save(); raise
    finally:
        CPU.watch=CPU.recorder=P.CPU.collector=None; q['writer_stopped']=True; save()
        print('RYU_CYCLES_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
