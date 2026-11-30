"""Qualify the scoped D9/CF transport in memory; no ROM or fixture writer."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import re

import compose_shared_d9_side_admission_1130 as C
import check_shared_side_prefix_1130 as Prefix
import check_shared_naked_tail_1130 as Tail
import check_shared_header_pair_1130 as Shared
import profile_current_cpu_pages_1130 as P

N, W, B = P.N, P.W, P.B
BOUND = {(0xD9, 0xAB9C), (0xD9, 0xBD60), (0x9D, 0xB42A),
         (0xCF, 0xB6E0), (0xDA, 0xAE79), (0xFC, 0xA8C7), (-1, 0x5B00)}
NAMES = ('MARIO', 'SAMUS ARAN', 'BASS', 'HULK HOGAN', 'FF FIGHTER',
         'FF WHITE MAGE', 'FF BLACK MAGE', 'FF THIEF', 'PRINCE PERSIA',
         'MINI MARIO', 'MARIO THE TANK', 'KARNOV', 'GETSU FUMA',
         'LEONARDO', 'LITTLE MAC', 'DOC LOUIS', 'QUICK MAN')


def point(cpu):
    return (cpu.memory.rawtags[(cpu.pc-0x8000)//8192]
            if cpu.pc >= 0x8000 else -1, cpu.pc)


def run(cpu, stop, watch=None):
    for _ in range(2500000):
        if (cpu.pc, cpu.sp) == stop:
            return
        if watch:
            watch(cpu)
        assert cpu.memory[cpu.pc], ('D9 BRK', point(cpu), cpu.sp)
        cpu.step()
    raise AssertionError(('D9 bound', point(cpu), stop))


def equal(a, z, label):
    left, right = Tail.state(a), Tail.state(z)
    assert left == right, (label, 'state sections',
        [i for i, (x, y) in enumerate(zip(left, right)) if x != y],
        [(hex(i), list.__getitem__(a, i), list.__getitem__(z, i))
         for i in range(0x800) if (i < 0x100 or 0x140 <= i < 0x17B or i >= 0x200)
         and list.__getitem__(a, i) != list.__getitem__(z, i)][:12],
        [(b, hex(i), x, y) for b in range(4)
         for i, (x, y) in enumerate(zip(a.ram[b], z.ram[b])) if x != y][:12])
    assert a.ppu_log == z.ppu_log, (label, 'ordered PPU')


def seeded_pair(raw, image):
    with patch.object(N, 'Bus', W.ControllerBus):
        pair = [Prefix.Q.seed(code, W.Symbols.bundle()) for code in (raw, image)]
    for m in pair:
        m.controller_pad, m.serial_index = 0xA5, [2, 4]
        m.ppu_addr, m.toggle, m.buffer, m.ppuctrl = 0x2345, 1, 0xA7, 0x84
    return pair


def side_entry(m, owner, seed, watch=None):
    arg, p, x, y, ff = seed
    N.put(m, SelectedCharacter=owner, CurrentBank=129, CurrentBankC=156,
          CrossoverBehaviorVersion=1)
    m.raw_page(1, 129); m.raw_page(2, 156); m.raw_page(3, 255)
    m[0x5FE5] = ff
    m[0x16A] = arg
    m[0x16C:0x16E] = (0xBC58).to_bytes(2, 'little')
    Shared.clear(m)
    c = N.NesMPU(memory=m, pc=0x15A)
    c.a, c.x, c.y, c.p, c.sp = 0xD9, x, y, p, 224
    c.stPushWord(0x5AFF)
    for _ in range(2000):
        if point(c) in BOUND:
            return c
        if watch:
            watch(c)
        assert m[c.pc], ('D9 side BRK', owner, point(c))
        c.step()
    raise AssertionError(('D9 side bound', owner, point(c)))


def finite(raw, image):
    pair = seeded_pair(raw, image)
    hist, targets = Counter(), Counter()
    for owner in range(256):
        for seed in Prefix.SEEDS:
            a, z = [side_entry(m, owner, seed) for m in pair]
            assert Prefix._state(a) == Prefix._state(z), ('side entry', owner, seed)
            app = lambda m: [(at, v) for at, v in m.writes
                if at not in Prefix.TRANSPORT_WRITES and not 0x100 <= at < 0x200]
            assert app(a.memory) == app(z.memory), ('retained application writes', owner)
            delta = z.processorCycles-a.processorCycles
            expect = 0 if owner in (15, 19, 34) else 18 if owner == 41 else -132 if owner >= 27 else 14
            assert delta == expect, ('side cost', owner, delta, expect)
            hist[delta] += 1
            targets[point(a)] += 1
    funder_hist = Counter()
    for start, low in C.FUNDER:
        for shape in ('near', 'far'):
            for flags in range(256):
                for arg, _, x, y, ff in Prefix.SEEDS:
                    ends = []
                    for m in pair:
                        N.put(m, SelectedCharacter=0, CurrentBank=0xD9, CurrentBankC=156)
                        m.raw_page(1, 0xD9); m.raw_page(2, 156); m.raw_page(3, 255)
                        m[0x16A] = arg
                        Shared.clear(m)
                        c = N.NesMPU(memory=m, pc=start)
                        c.a, c.x, c.y, c.p, c.sp = 0x37, x, y, flags, 224
                        c.stPushWord(0x5AFF)
                        if shape == 'far':
                            c.stPush(129); c.stPushWord(0x16D)
                        for _ in range(100):
                            if point(c) == (0xCF, 0xA700+low):
                                break
                            assert m[c.pc], ('Funder BRK', start, point(c))
                            c.step()
                        else:
                            raise AssertionError(('Funder bound', start, point(c)))
                        ends.append(c)
                    a, z = ends
                    assert Prefix._state(a) == Prefix._state(z), ('funder', start, shape, flags, arg)
                    assert bytes(list.__getitem__(a.memory, slice(0x100, 0x200))) == bytes(list.__getitem__(z.memory, slice(0x100, 0x200)))
                    assert z.processorCycles-a.processorCycles == 3
                    funder_hist[start, shape] += 1
    return dict(passed=True, all_raw_side_pairs=1024,
        side_cycle_delta_hist=dict(hist), side_targets={str(k):v for k,v in targets.items()},
        funding_pairs=sum(funder_hist.values()), funding_cycle_delta=3,
        funder_rows={str(k):v for k,v in funder_hist.items()}, all256_P_and_near_far=True,
        AXYP_SP_live_stack_all33SMC_native_WRAM_maps_peripherals_exact=True,
        funding_full_page1_exact=True, owning_15_19_34_retained=True, Mini41_retained=True)


class Trace:
    def __init__(self, cuts=None):
        self.count, self.end, self.cuts = Counter(), None, cuts
        self.entry = None
    def run(self, c, stop):
        def watch(z):
            at = point(z)
            if at == (0xD9, 0xBC58):
                self.count['side'] += 1
                owner = z.memory[0x6002]
                self.count['side_owner_'+str(owner)] += 1
                if self.cuts is not None and self.entry is None:
                    self.entry = Shared.clone(z), stop
            for pc, _ in C.FUNDER:
                if at == (0xD9, pc): self.count['funder_foreign'] += 1
            if at == (0xD9, 0xA93B): self.count['common_CF_emitter'] += 1
            if self.cuts is not None and at[0] == 0xD9 and (
                    any(pc <= at[1] < pc+15 for pc, _ in C.FUNDER) or
                    0xBC6C <= at[1] <= 0xBC7B or 0xA93B <= at[1] < 0xA948):
                key = at, z.p & 4
                if key not in self.cuts:
                    self.cuts[key] = Shared.clone(z), stop
        run(c, stop, watch)
        self.end = c.a, c.x, c.y, c.p, c.sp


def profiles(raw, image, names=NAMES, frames=4, exact_cost=True):
    original, roster, lookup = Tail.cached_rosters(raw, image)
    rows, cuts = [], {}
    with patch.object(P.Current.Cadence.Previous, 'roster', lookup), patch.object(N, 'NesMPU', Tail.Strict):
        for name in names:
            old, new = [P.start(code, name) for code in (raw, image)]
            equal(old, new, (name, 'cold/menu/Start'))
            tests = []
            for phase, pad in (('idle', 0), ('right', 1), ('release', 0)):
                total, calls, nmi_cost = 0, Counter(), []
                for age in range(frames):
                    traces = [Trace(), Trace(cuts)]
                    values = [B.main_step(m, pad, t) for m,t in zip((old,new),traces)]
                    equal(old, new, (name, phase, age))
                    assert traces[0].end == traces[1].end, (name, 'Main AXYP/SP')
                    assert bytes(list.__getitem__(old,slice(0x1FD,0x200))) == bytes(list.__getitem__(new,slice(0x1FD,0x200)))
                    assert values[0][1] == values[1][1], (name, 'normal NMI cost')
                    assert traces[0].count['side'] == traces[1].count['side']
                    expected = 3*traces[0].count['funder_foreign']
                    for key, count in traces[0].count.items():
                        if key.startswith('side_owner_'):
                            owner=int(key[len('side_owner_'):])
                            expected += count*(0 if owner in (15,19,34) else 18 if owner == 41 else -132 if owner >= 27 else 14)
                    delta = values[1][0]-values[0][0]
                    if exact_cost:
                        assert delta == expected, (name, phase, age, delta, expected, traces[0].count)
                    total += delta; calls.update(traces[0].count); nmi_cost.append(values[0][1])
                tests.append(dict(phase=phase,pad=pad,updates=frames,cycle_delta_per_Main=total/frames,
                                  calls=dict(calls),normal_NMI_cycles=nmi_cost))
            row=dict(name=name,tests=tests); rows.append(row)
            print('D9_MAIN '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,classes=len(rows),rows=rows,actual_cold_menu_Start=True,
        complete_Main_normal_NMI_AXYP_live_stack_global_SMC_WRAM_maps_ordered_PPU_exact=True),cuts


def ownership(raw, image):
    """Rebuild the live envelopes and audit every newly reused interior."""
    import compose_karnov_side_route_1123 as Karnov
    import check_shared_tail_residency_1130 as Residency
    import prince_cold_header_compact_1130 as Header
    bundle = W.Symbols.bundle()
    fields = dict(SelectedCharacter=0x6002, CHARACTER_TMNT=19)
    source = Path('src/tmnt_dispatch.s').read_text()
    names = ('TnMovementDispatch','TnPortraitDispatch','TnWeaponsDispatch','TnInjuryStartDispatch')
    rebuilt = []
    for name in names:
        body = source.split('.proc '+name+'\n',1)[1].split('.endproc',1)[0]
        def far(match):
            target = match.group(1)
            symbol = bundle['syms'][target]
            seg = bundle['segs'][symbol['seg']]
            pc = int(symbol['val'],0)
            bank = ((int(seg['ooffs'],0)-16)//8192)|128
            return ('sta $016a\nlda #$%02x\nsta $016c\nlda #$%02x\n'
                    'sta $016d\nlda #$%02x\njmp $015a' % (pc&255,pc>>8,bank))
        body = re.sub(r'farcall (\w+),jmp',far,body)
        body = re.sub(r'(?m)^(\w+):',r'\1:\n',body)
        for target in re.findall(r'jmp (\w+)',body):
            if target != 'Native': fields[target] = W.address(bundle,target)
        pc = W.address(bundle,name)
        code = C.Asm.Pipe.Cold.Lift.assemble(body,fields,pc)[0]
        at = C.off(C.BANK,pc)
        assert raw[at:at+len(code)] == code, ('Fresh dispatcher source',name)
        rebuilt.append(dict(name=name,pc=pc,bytes=len(code),SHA256=C.H(code)))
    # The current side prefix and head prefix retain the real source-owned
    # saved-P / saved-A ancestry. Karnov's later envelope replaces only the
    # old foreign arm and padding; the original Mac unwind stays live.
    gate = Path('src/tmnt_probe_gates.s').read_text()
    prefix = gate.split('.proc Name\n',1)[1].split(' lda SafecallA_SMC+1',1)[0]
    code = C.Asm.Pipe.Cold.Lift.assemble(prefix,
        dict(SelectedCharacter=0x6002,Own=0xAB9C,IsMac=0xBC7E),0xBC58)[0]
    assert len(code)==16 and raw[C.off(0xD9,0xBC58):C.off(0xD9,0xBC68)]==code
    head = gate.split('.proc TnFastHeadGate\n',1)[1].split(' .res 10',1)[0]
    head = re.sub(r'(?m)^(\w+):',r'\1:\n',head)
    code = C.Asm.Pipe.Cold.Lift.assemble(head,
        dict(SelectedCharacter=0x6002,TnHeadDispatch=0xAAF9,CHARACTER_BASS=9,
             Z2HeadAdmission=0xBF46,BassHeadAdmission=0xBF70,IsMac=0xBCAD),0xBC83)[0]
    assert len(code)==28 and raw[C.off(0xD9,0xBC83):C.off(0xD9,0xBC9F)]==code
    for bank,pc,_,new in Karnov.side_edits():
        if pc==0xBC68:
            assert new[-5:]==bytes.fromhex('4c5a01eaea')
            new=new[:-5]+bytes.fromhex('4c2cfeeaea')
        assert raw[C.off(bank,pc):C.off(bank,pc)+len(new)]==new
    assert raw[C.off(0xD9,0xBC83):C.off(0xD9,0xBCC0)] == image[C.off(0xD9,0xBC83):C.off(0xD9,0xBCC0)]
    assert raw[0xC4F6C:0xC4F78]==image[0xC4F6C:0xC4F78]==bytes.fromhex('180ce783b8b2b2bccec2c2d9')
    # The four changed dispatch tails have no source label inside them.
    # Both Native labels occur immediately after the complete 15-byte tail.
    ranges=[(pc,pc+15)for pc,_ in C.FUNDER]+[(0xBC6C,0xBC78)]
    inside=lambda d:any(a<=d<b for a,b in ranges)
    near,far,literals,readers,labels=[],[],[],[],[]
    read_ops={0xAD,0xAE,0xAC,0xBD,0xB9,0xBE,0xBC,0x2C,0x6D,0x2D,0x0D,0x4D,0xED,0xCD,0xEC,0xCC}
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            d=int.from_bytes(q[i+1:i+3],'little')
            if bank in(89,119,120,125,126,127)and inside(d):
                if q[i]in(0x20,0x4C,0x6C):near.append((bank,i,q[i],d))
                if q[i]in read_ops:readers.append((bank,i,q[i],d))
            if q[i+2]==0xD9 and inside(int.from_bytes(q[i:i+2],'little')):
                literals.append((bank,i,q[i:i+3].hex()))
        for i in range(8180):
            if(q[i]==q[i+5]==q[i+10]==0xA9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xD9):
                d=q[i+1]|q[i+6]<<8
                if inside(d):far.append((bank,i,d))
    assert near==[(bank,0x10E6,0x20,0xAA23)for bank in(119,120,125,127)] and not far,(near,far)
    sample_aliases=[(119,0x1BB2,0xED,0xA913),
                    (120,0x16A3,0x6D,0xA9B5),(120,0x16D9,0x6D,0xA9B5),
                    (120,0x172C,0x6D,0xA96B)]
    assert readers==sorted([(bank,0x1079,0xB9,0xA9B3)for bank in(119,120,125,127)]+sample_aliases),readers
    for bank in(119,120,125,127):
        assert raw[C.off(bank,0xF078):C.off(bank,0xF07D)]==bytes.fromhex('20b9b3a99d')
    # Additional opcode-looking read triples belong to the declared DPCM
    # data window, not instructions in these two fixed-code clones.
    sample=Path('audio/bass/water-shield.dmc').read_bytes()
    fixed=raw[C.off(127,0xE000):C.off(127,0xE000)+8192]
    assert len(sample)==3281 and fixed[0x1140:0x1E11]==sample
    assert all(bank in(119,120)and 0x1140<=i<i+3<=0x1E11 for bank,i,_,_ in sample_aliases)
    banks=raw[C.off(74,0xBC71):C.off(74,0xBC71)+8]
    starts=raw[C.off(74,0xBC79):C.off(74,0xBC79)+8]
    lengths=raw[C.off(74,0xB4CA):C.off(74,0xB4CA)+8]
    assert bytes(banks)==bytes((120,120,120,119,120,120,119,119))
    samples=[(b,0xC000+64*s,0xC000+64*s+16*n+1)for b,s,n in zip(banks,starts,lengths)]
    assert all(any(b==bank and lo<=0xE000+i and 0xE000+i+3<=hi for b,lo,hi in samples)
               for bank,i,_,_ in sample_aliases)
    producer=Path('tools/prepare_smb2_roster_audio_v1.py').read_text()
    assert 'all_callable_bytes_outside_F140_FE10_exact=True'in producer
    # This genuine fixed near call explicitly maps the original SoundEngine
    # bank85, not the D9 combat bank. It cannot enter the new AA23 worker.
    for bank in(119,120,125,127):
        assert raw[C.off(bank,0xF0E1):C.off(bank,0xF0E9)]==bytes.fromhex('a9858d15512023aa')
    assert literals==[(24,0x1D86,'6ba9d9'),(84,0x1360,'6aa9d9'),(84,0x1388,'69a9d9')],literals
    # Bank24's apparent A96B/D9 tuple crosses a real STA $6B06 operand and
    # LDA #$D9; the other two triples are exact signed orb coordinate data.
    assert raw[C.off(24,0xBD84):C.off(24,0xBD8B)]==bytes.fromhex('8d066ba9d98d07')
    orb_path=Path('src/cv3_orb_tables.inc')
    orb=[]
    for line in orb_path.read_text().splitlines():
        if line.strip().startswith('.byte'):
            orb.extend(int(x.strip().replace('$','0x'),0)for x in line.strip()[6:].split(','))
    orb=bytes(orb)
    page=raw[C.off(84,0xA000):C.off(84,0xA000)+8192]
    orb_start=page.find(orb)
    assert orb_start==0x1344 and page[orb_start:orb_start+len(orb)]==orb
    for name,symbol in bundle['syms'].items():
        if 'seg'in symbol and 'val'in symbol:
            seg=bundle['segs'][symbol['seg']]
            if 'ooffs'in seg and (int(seg['ooffs'],0)-16)//8192==89 and inside(int(symbol['val'],0)):
                labels.append(name)
    assert not labels,labels
    private=Header.extract(raw)[0]
    private_near=[]
    for q in private:
        assert not any(q[i+2]==0xD9 and inside(int.from_bytes(q[i:i+2],'little'))for i in range(len(q)-2))
    for part,q in enumerate(private):
        private_near.extend((part,i,q[i:i+3].hex())for i in range(len(q)-2)
            if q[i]in(0x20,0x4C,0x6C)and inside(int.from_bytes(q[i+1:i+3],'little')))
    assert private_near==[(0,1226,'4c70a9'),(0,4344,'4c17a9')],private_near
    # These JMPs belong to the copied Prince core in RAM3. A JMP cannot
    # change its own A-window mapping. Exercise both bytes with real IRQ/NMI
    # returns to distinguish their numeric addresses from D9 ROM interiors.
    ready=P.start(raw,'PRINCE PERSIA')
    private_alias_steps=0
    for _,index,encoded in private_near:
        code=bytes.fromhex(encoded)
        assert bytes(ready.ram[3][index:index+3])==code
        pc=0xA000+index;target=int.from_bytes(code[1:],'little')
        for vector in(None,'irq','nmi'):
            m=N.fork(ready);m.raw_page(1,3)
            N.put(m,CurrentBank=3,NmiDisable=255)
            c=N.NesMPU(memory=m,pc=pc)
            c.a,c.x,c.y,c.p,c.sp=0x55,7,14,0x69,224
            c.stPushWord(0x5AFF)
            before=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),tuple(m.rawtags)
            if vector:
                getattr(c,vector)();run(c,(pc,224-2))
            after=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),tuple(m.rawtags)
            assert before==after,('Private numeric alias ISR',pc,vector)
            assert bytes(m[c.pc:c.pc+3])==code and m.rawtags[1]==3
            c.step()
            assert c.pc==target and m.rawtags[1]==3
            private_alias_steps+=1
    public=raw[C.off(79,0xA000):C.off(79,0xA000)+8192]
    for row in range(144):
        ix=public[0x1975+row];d=public[0x18E5+row]|public[0x1A05+ix]<<8
        assert not(public[0x1A33+ix]==0xD9 and inside(d))
    desc=[]
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for i in range(n):
            if raw[bo+i]&127==89:desc.append((kind,i,raw[ho+i]))
    assert not desc
    changed={i for i,(a,z)in enumerate(zip(raw,image))if a!=z}
    owned={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    assert changed<=owned and raw[1048592:]==image[1048592:]
    assert C.inverse(image,expected_parent=raw)==raw
    return dict(passed=True,source_rebuilt=rebuilt,newly_reused_interiors=ranges,
        live_head_Quick_parallel_vector_and_Karnov_Mac_envelopes_exact=True,
        original_owning_handler_entries_retained=True,native_far_into_interiors=far,
        near_raw_patterns=near,near_alias='all4 fixed E mirrors F0E6 map sound bank85 before JSR AA23',
        raw_tagged_literal_patterns=literals,source_labels_inside_reused_interiors=labels,
        absolute_or_indexed_reader_patterns=readers,
        reader_alias='F079 is the operand of JSR B3B9 followed by LDA #9D; four further triples are DPCM data',
        sample_reader_aliases=sample_aliases,
        current_DMC_sample_fetch_spans=samples,
        literal_aliases=['bank24 STA6B06/LDA#D9 operand overlap','exact CV3 orb tables'],
        public144_private4_internal_targets=0,
        private_numeric_near_aliases=private_near,
        private_core_RAM3_JMP_and_real_IRQ_NMI_returns=private_alias_steps,
        RDA224_whole_bank89_views=desc,all_direct_CHR_bytes_exact=True,
        changed_bytes=len(changed),owned_bytes=len(owned),exact_inverse=True,
        limits='Declared executable/source/pointer domains; arbitrary corrupted indirect pointers excluded.')


def query(c, code, cuts=None):
    c=Shared.clone(c,code)
    m=c.memory
    stop=(0x16E,c.sp+2)
    assert m[0x101+c.sp]|m[0x102+c.sp]<<8==0x16D
    def watch(z):
        if cuts is not None and point(z)[0]==0xD9 and (
                any(pc<=z.pc<pc+15 for pc,_ in C.FUNDER)or
                0xBC6C<=z.pc<=0xBC7B or 0xA93B<=z.pc<0xA948):
            key=z.pc,z.p&5
            if key not in cuts:cuts[key]=(Shared.clone(z),stop)
    run(c,stop,watch)
    return c


def entry_snapshots(raw,names=('HULK HOGAN','FF FIGHTER')):
    rows={}
    roster=P.Current.Cadence.Previous.roster(raw)
    with patch.object(P.Current.Cadence.Previous,'roster',lambda code:roster):
        for name in names:
            m=P.start(raw,name)
            trace=Trace({})
            B.main_step(m,0,trace)
            assert trace.entry,(name,'real D9 entry')
            rows[name]=trace.entry
    return rows


def query_cases(raw,image,snapshots):
    cuts={};sources={};hist=Counter();count=0
    for name,(entry,main_stop)in snapshots.items():
        for status in range(256):
            if not status&32:continue
            seed=Shared.clone(entry);seed.p=status
            new_cuts={}
            a=query(seed,raw)
            z=query(seed,image,new_cuts if status==0x69 else None)
            equal(a.memory,z.memory,(name,'complete owning query',status))
            assert Tail.registers(a)==Tail.registers(z)and a.pc==z.pc
            assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x101+z.sp,0x200)))
            hist[name,z.processorCycles-a.processorCycles]+=1;count+=1
            for key,value in new_cuts.items():
                key=(name,)+key
                cuts[key]=value;sources[key]=(seed,main_stop)
    return dict(passed=True,cases=count,all128_valid_P_bytes=True,
        full_owning_query_and_real_SFC_return=True,
        cycle_hist={str(k):v for k,v in hist.items()}),cuts,sources


def same_cut_vectors(raw,cuts):
    """The vector runs identically even with a new foreground PC/SMC image."""
    totals=Counter()
    for key,(sample,_)in cuts.items():
        for kind in('irq','nmi'):
            cpus=[Shared.clone(sample,code)for code in(raw,sample.memory.bundle['raw'])]
            for c in cpus:
                N.put(c.memory,NmiDisable=255);c.p&=~4
                before=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                stop=c.pc,c.sp
                getattr(c,kind)();run(c,stop)
                after=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                assert before==after,('Vector restore',kind,key)
            equal(cpus[0].memory,cpus[1].memory,('same cut vector',kind,key))
            assert cpus[0].memory.writes==cpus[1].memory.writes
            assert cpus[0].memory.ram_writes==cpus[1].memory.ram_writes
            totals[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(totals),
        same_live_frame_and_all33SMC_AXYP_maps_restored=True,
        old_new_vector_application_WRAM_ordered_bus_effects_exact=True)


BACKUP=(0x1FFA,0x1FFB,0x1FFC)


def equal_after_backup(a,z,label):
    left,right=Tail.state(a),Tail.state(z)
    diffs=[(bank,i)for bank in range(4)for i,(x,y)in enumerate(zip(a.ram[bank],z.ram[bank]))if x!=y]
    assert set(diffs)<={(1,i)for i in BACKUP},(label,'unexpected WRAM differences',diffs[:12])
    if diffs:
        assert N.get(a,'SelectedCharacter')==N.get(z,'SelectedCharacter')==29
        l=[bytearray(q)for q in left[3]];r=[bytearray(q)for q in right[3]]
        for i in BACKUP:l[1][i]=r[1][i]=0
        left=left[:3]+(tuple(map(bytes,l)),)+left[4:]
        right=right[:3]+(tuple(map(bytes,r)),)+right[4:]
    assert left==right,(label,'non-backup state')
    assert a.ppu_log==z.ppu_log,(label,'ordered PPU')
    return bool(diffs)


def backup_continuation(a,z,main_stop):
    """Individually taint the only possible post-NMI transport residues."""
    kind=type(a.memory);get=kind.__getitem__;put=kind.__setitem__
    models=(a.memory,z.memory)
    for m in models:m.d9_footer_events=[];m.d9_footer_written=set()
    def hit(m,key):
        return any(m is q for q in models)and isinstance(key,int)and 0x8000<=key<0x10000 and (key&8191)in BACKUP and m.rawtags[(key-0x8000)//8192]==1
    def read(m,key):
        if hit(m,key):
            m.d9_footer_events.append(('read',key&8191))
            assert key&8191 in m.d9_footer_written,'D9 saved transport read before overwrite'
        return get(m,key)
    def write(m,key,value):
        if hit(m,key):
            m.d9_footer_events.append(('write',key&8191));m.d9_footer_written.add(key&8191)
        return put(m,key,value)
    with patch.object(kind,'__getitem__',read),patch.object(kind,'__setitem__',write):
        for c in(a,z):
            c.p&=~4;pc,sp=c.pc,c.sp;c.irq();run(c,(pc,sp))
            assert not c.memory.d9_footer_events,'Following IRQ read transport backup'
            run(c,main_stop)
            assert not c.memory.d9_footer_events,'Remaining Main read transport backup'
        equal_after_backup(a.memory,z.memory,('D9 remaining Main after NMI'))
        for m in models:B.main_step(m,0,Trace())
        for m in models:
            for at in BACKUP:
                events=[event for event,offset in m.d9_footer_events if offset==at]
                assert events and events[0]=='write'and'read'in events,(at,events)
    equal(a.memory,z.memory,'D9 following NMI/full Main all bytes exact')


def interrupted_queries(raw,image,cuts,sources):
    import check_shared_a1_admission_1130 as A1
    totals=Counter();backups=0;proof=None
    for key,(cut,stop)in cuts.items():
        original,main_stop=sources[key]
        if key[0]=='HULK HOGAN'and proof is None:proof=A1.audio_backup_proof(original)
        for kind in('irq','nmi'):
            a,z=Shared.clone(original,raw),Shared.clone(cut,image)
            for c in(a,z):
                N.put(c.memory,NmiDisable=255);c.p&=~4
                before=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                pc,sp=c.pc,c.sp;getattr(c,kind)();run(c,(pc,sp))
                after=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                assert before==after,('D9 ISR ABI',key,kind)
                run(c,stop)
            assert (a.a,a.x,a.y,a.p&0xEF,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xEF,z.sp,z.pc),('D9 resumed registers',key,kind)
            assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x101+z.sp,0x200)))
            if kind=='nmi'and equal_after_backup(a.memory,z.memory,('D9 resumed query',key,kind)):
                assert proof and proof['passed'];backup_continuation(a,z,main_stop);backups+=1
            else:equal(a.memory,z.memory,('D9 resumed query',key,kind))
            totals[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(totals),
        resumed_complete_owning_queries_AXYP_live_frame_maps_and_application_exact=True,
        individually_tainted_WWF_transport_backup_continuations=backups,backup_source_proof=proof,
        scoped_residue='Only physical1:1FFA/1FFB/1FFC after original WWF save/restore; IRQ and remaining Main read none, next normal NMI overwrites each before read, following full Main exact.')


def funding_interrupts(raw,image):
    """Both legitimate near/far stack forms at each factored emitter."""
    base=P.start(raw,'MARIO')
    cuts={};sources={}
    for start,low in C.FUNDER:
        for shape in('near','far'):
            m=N.fork(base);Tail.remap(m,image)
            N.put(m,CurrentBank=0xD9,CurrentBankC=156)
            m.raw_page(1,0xD9);m.raw_page(2,156);m.raw_page(3,255)
            m[0x16A]=0x55
            c=N.NesMPU(memory=m,pc=start)
            c.a,c.x,c.y,c.p,c.sp=0x37,7,14,0x69,224
            c.stPushWord(0x5AFF)
            if shape=='far':c.stPush(129);c.stPushWord(0x16D)
            original=Shared.clone(c,raw)
            for _ in range(100):
                if point(c)==(0xCF,0xA700+low):break
                if point(c)[0]==0xD9:
                    key=start,shape,c.pc
                    cuts[key]=Shared.clone(c)
                    sources[key]=original,(0xCF,0xA700+low)
                c.step()
            else:raise AssertionError(('Funding ISR capture',start,shape))
    counts=Counter()
    for key,cut in cuts.items():
        for kind in('irq','nmi'):
            seed,boundary=sources[key]
            a,z=Shared.clone(seed,raw),Shared.clone(cut,image)
            for c in(a,z):
                N.put(c.memory,NmiDisable=255);c.p&=~4
                before=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                pc,sp=c.pc,c.sp;getattr(c,kind)();run(c,(pc,sp))
                after=(c.a,c.x,c.y,c.p&0xEF,c.sp,c.pc),bytes(list.__getitem__(c.memory,slice(0x101+c.sp,0x200))),bytes(c.memory[0x15A:0x17B]),tuple(c.memory.rawtags)
                assert before==after,('Funding ISR ABI',key,kind)
                for _ in range(100):
                    if point(c)==boundary:break
                    c.step()
                else:raise AssertionError(('Funding ISR continuation',key,kind))
            assert (a.a,a.x,a.y,a.p&0xEF,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xEF,z.sp,z.pc)
            equal(a.memory,z.memory,('Funding resumed entry',key,kind))
            assert bytes(list.__getitem__(a.memory,slice(0x101+a.sp,0x200)))==bytes(list.__getitem__(z.memory,slice(0x101+z.sp,0x200)))
            counts[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),near_far_both=True,
        every_reached_factored_dispatch_and_shared_emitter_instruction=True,
        same_AXYP_live_stack_global_SMC_WRAM_maps_and_owning_CF_entry=True)


def bindings():
    import compose_shared_a1_admission_1130 as A1
    import check_shared_a1_admission_1130 as A1Check
    paths=[Path(m.__file__)for m in(C,Prefix,Tail,Shared,P,N,W,B,P.E,P.O,
                                   A1,A1Check,C.Asm,C.Asm.Pipe.Cold.Lift)]
    paths += [Path(p)for p in(
        'tools/audit/check_shared_d9_side_admission_1130.py',
        'tools/audit/check_shared_tail_residency_1130.py',
        'tools/audit/prince_cold_header_compact_1130.py',
        'tools/audit/compose_karnov_side_route_1123.py',
        'tools/audit/compose_arthur_side_shortcut_1123.py',
        'tools/audit/prepare_current_quick_cold_v7.py',
        'tools/prepare_smb2_roster_audio_v1.py','tools/smb2_roster_allocator_v1.py',
        'audio/bass/water-shield.dmc',
        'src/tmnt_dispatch.s','src/tmnt_probe_gates.s','src/cv3_orb_tables.inc',
        'src/vic_dispatch.s','src/music_drivers/audio.s',
        'tools/reference/wwf_roster_native_support_v1.s',
        'build/shared-a1-admission-1130/receipt.json',
        'build/shared-naked-tail-1130/receipt.json',
        'build/shared-nmi-admission-1130/receipt.json',
        'build/shared-tail-residency-1130/receipt.json')]
    root=Path(__file__).resolve().parents[2]
    return {str(p.resolve().relative_to(root)).replace('\\','/'):C.H(p.read_bytes())for p in paths}


def qualify(raw):
    import compose_shared_a1_admission_1130 as A1
    assert C.H(raw)==C.PARENT
    image=C.compose(raw)
    assert C.inverse(image,expected_parent=raw)==raw
    before=bindings()
    result=dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image),
        source_CPU_only=True,Mesen=False,component=C.describe(),
        finite=finite(raw,image),ownership=ownership(raw,image),
        admitted_prefix=Prefix.compare_admitted(raw,image))
    print('D9_FINITE_AND_OWNERSHIP_PASS',flush=True)
    result['profiles'],_=profiles(raw,image)
    snapshots=entry_snapshots(raw)
    result['owning_queries'],cuts,sources=query_cases(raw,image,snapshots)
    result['same_cut_vectors']=same_cut_vectors(raw,cuts)
    result['interrupted_queries']=interrupted_queries(raw,image,cuts,sources)
    result['funding_interrupts']=funding_interrupts(raw,image)
    print('D9_INDEPENDENT_CPU_PASS',flush=True)
    a1=A1.compose(raw);joint=A1.transform(image)
    assert joint==C.transform(a1)
    assert C.inverse(A1.inverse(joint,expected_parent=C.H(image)),expected_parent=raw)==raw
    assert A1.inverse(C.inverse(joint,expected_parent=a1),expected_parent=C.H(raw))==raw
    changed={i for at,old,new in C.static_extents()for i in range(at,at+len(old))}
    partner={i for at,old,new in A1.static_extents()for i in range(at,at+len(old))}
    assert not changed&partner
    joint_profiles,_=profiles(raw,joint,frames=2,exact_cost=False)
    result['composition']=dict(passed=True,A1_candidate_SHA256=C.H(a1),
        combined_SHA256=C.H(joint),both_orders_byte_exact=True,both_inverse_orders_exact_parent=True,
        byte_extent_intersection=0,joint_profiles=joint_profiles,
        independent_A1_proof='build/shared-a1-admission-1130/receipt.json')
    result['scope']=dict(
        D9_standalone_Mini_and_Tank_no_cost_change_in_measured_idle_walk_release=True,
        admitted_side_cycles_saved_per_probe=132,legacy_added_cycles_per_probe=14,
        raw41_special_added_cycles_per_direct_probe=18,foreign_funding_added_cycles_per_call=3,
        preserved_public_owning_CF_and_FC_handlers_and_authentication=True,
        no_new_RAM_cache_or_per_frame_token=True,all_direct_CHR_and_Prince_packets_unchanged=True,
        no_native_cadence_claim=True)
    assert bindings()==before,'Source or frozen dependency changed during qualification'
    result.update(passed=True,bindings=before,ROM_copies=0,installed=False)
    return result


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    proof=qualify(args.parent.read_bytes())
    args.output.mkdir(parents=True,exist_ok=True)
    target=args.output/'receipt.json'
    target.write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(dict(passed=True,parent_SHA256=proof['parent_SHA256'],
        candidate_SHA256=proof['candidate_SHA256'],combined_SHA256=proof['composition']['combined_SHA256'],
        receipt_SHA256=C.H(target.read_bytes()),bindings=len(proof['bindings']),files_written=1)),flush=True)


if __name__=='__main__':main()

