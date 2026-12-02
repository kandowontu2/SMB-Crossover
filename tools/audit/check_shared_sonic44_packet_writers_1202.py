"""Static Sonic packet writer domains for the44 omitted rollback bytes.

Raw legal-write opcode scans are supersets of actual instructions. Every
potential indexed/indirect writer is classified using current machine bytes
and source dataflow, not a dynamic zero observation. Native/foreign writes,
header lifetime and interrupt borrowers remain explicit external obligations.
"""
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reference'))
import compose_shared_sonic_snapshot_activation_1202 as C
import check_shared_sonic_snapshot_ingress_1202 as Ingress
import sonic_sms_relocated_core_1110 as Core
import sonic_sms_native_shape_contact_1110 as Shape
import sonic_sms_native_sweep_witness_1110 as Witness
from sonic_sms_compact_cold_worker_1110 import assemble

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
ABS={0x8D,0x8E,0x8C,0xEE,0xCE,0x0E,0x4E,0x2E,0x6E}
INDEXED={0x9D,0x99,0xFE,0xDE,0x1E,0x5E,0x3E,0x7E}


def planes(raw):
    return (('kernel',0xA000,C.kernel(raw)),('metadata',0xD000,C.page(raw,328)),
            ('ring',0xD400,C.page(raw,333)),('feedback',0xD800,C.page(raw,334)))


def census(raw,targets):
    direct=[];indexed=[]
    for name,base,data in planes(raw):
        for i in range(len(data)-2):
            address=data[i+1]|data[i+2]<<8
            if data[i]in ABS and address in targets:direct.append((name,base+i,data[i],address))
            if data[i]in INDEXED and any(address<=at<=address+255 for at in targets):
                indexed.append((name,base+i,data[i],address))
    return direct,indexed


def qualify(raw,candidate=None):
    assert C.H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    Ingress.qualify(raw,image)
    kernel=C.kernel(raw);meta=C.page(raw,328);ring=C.page(raw,333)
    assert H(Core.SOURCE.read_bytes())==Core.SOURCE_PIN
    original=Core.assemble(Core.SOURCE.read_text(),relocated=True)
    assert len(original['image'])==5526
    assert all(a==b for i,(a,b)in enumerate(zip(original['image'],kernel))if not 0x283<=i<0x4E6)
    core_bounds=Shape.census(original)
    # Rebuild this source-only witness directly, without recovering its
    # historical source/build tree. It owns the only WPositionIndex writes.
    fields={n:0xC0BC+i for i,n in enumerate(Witness.FIELDS)}
    defs=dict(fields,Mode=0xC0B4,BodyWidth=0xC041,BodyHeight=0xC042,
              XVelocity=0xC020,XPosition=0xC070)
    text='\n'.join(f'{n}=${value:04x}'for n,value in defs.items())+'\n'+Witness.SOURCE
    witness=assemble(text,{'WITNESS':(0xB8BC,0xBC00-0xB8BC)})
    block=witness['images']['WITNESS']
    assert kernel[0x18BC:0x18BC+len(block)]==block
    assert not any(i['op']in('STA','STX','STY')and i['mode']in('inx','iny','ind')for i in witness['instructions'])
    assert fields['PositionIndex']==0xC0C4
    position=[]
    for name,base,data in planes(raw):
        for i in range(len(data)-2):
            if data[i]in ABS and data[i+1:i+3]==bytes.fromhex('c4c0'):
                position.append((name,base+i,data[i]))
    assert position==[('kernel',0xB8D2,0x8D),('kernel',0xB8E1,0x8D)]
    assert ' lda #0\n sta Axis\n sta PositionIndex\n sta VelocityIndex' in Witness.SOURCE
    assert ' lda #3\n sta PositionIndex\n lda #$40\n sta VelocityIndex' in Witness.SOURCE
    assert kernel[0x1B4D:0x1B5F]==bytes.fromhex('acc4c0add3c09971c0add4c09972c04c47b8')
    selector=(ROOT/'tools/reference/sonic_sms_native_swept_selector_1110.py').read_text()
    assert ' jsr PreflightH\n bcs Begin' in selector and ' jsr PreflightV\n bcs Begin' in selector
    assert ' ldy WPositionIndex\n lda WSumLo\n sta XLo,y\n lda WSumHi\n sta XHi,y' in selector
    # The other indexed destinations have immediate counters in unchanged
    # code. These exact loops do not modify their own index before each store.
    assert kernel[0x1596:0x15A0]==bytes.fromhex('a900a2119d04c1ca10fa')
    assert kernel[0x1D34:0x1D3F]==bytes.fromhex('a205bd01c39d70c0ca10f7')
    assert ring[0x2D2:0x2E3]==bytes.fromhex('a202bd54c39d20c0bd57c39d60c0ca10f1')
    assert kernel[0x1CE3:0x1D02]==C.RESTORE
    assert kernel[0x1CD1:0x1CE3]==C.SAVE_SMC

    live={0xC000+i for i in C.OMITTED};snapshot={0xC200+i for i in C.OMITTED}
    ready={0xC119,0xC11A}
    # All actual or opcode-looking indexed stores that could name Live44.
    bounds={
        0xA684:(0,3),0xA68C:(0,3),
        0xA6D8:(0,0x40),0xA6E1:(0,0x40),0xA6EA:(0,0x40),
        0xBB53:(0,3),0xBB59:(0,3),0xBD39:tuple(range(6)),
        0xD6D7:tuple(range(3)),0xD6DD:tuple(range(3)),
        0xB59A:tuple(range(18)),0xB8C1:tuple(range(6))}
    ordinary_live={0xA684,0xA68C,0xA6D8,0xA6E1,0xA6EA,0xBB53,0xBB59,0xBD39,0xD6D7,0xD6DD}
    ordinary_ready=(ordinary_live|{0xB59A,0xB8C1})
    rows=[]
    for label,code in(('parent',raw),('candidate',image)):
        direct,indexed=census(code,live)
        assert not direct
        assert {pc for _,pc,_,_ in indexed}==ordinary_live|{0xBCE8}
        for name,pc,op,base in indexed:
            indices=tuple(range(180))if pc==0xBCE8 else bounds[pc]
            touched={base+i for i in indices}&live
            assert not touched or pc==0xBCE8
            rows.append(dict(image=label,domain='Live44',pc=pc,base=base,
                indices=list(indices)if len(indices)<20 else[0,179],
                touched_omitted=len(touched),role='equality-preserving RestoreFrame'if touched else'bounded outside Live44'))
        direct,indexed=census(code,snapshot)
        assert not direct
        expected={0xB59A,0xBCC9,0xDA15,0xDA1B,0xDA21}if label=='parent'else{0xB59A,0xBCCB,0xDA15,0xDA1B,0xDA8D,0xDA93,0xDA99}
        assert {pc for _,pc,_,_ in indexed}==expected
        touched=set()
        for name,pc,op,base in indexed:
            if pc==0xB59A:indices=bounds[pc];role='PointRead clear17..0 outside snapshot'
            elif pc==0xBCC9:indices=();role='unreachable old loop residue; Ingress proves no entry'
            elif pc==0xBCCB:indices=tuple(range(180));role='activation-only complete synchronization'
            elif label=='parent':indices=tuple(range(45));role='old full180 snapshot'
            else:indices=tuple(range(6 if pc<0xDA88 else 24));role='partial snapshot outside omitted bytes'
            hit={base+i for i in indices}&snapshot
            if label=='candidate':assert not hit or pc==0xBCCB
            touched|=hit
            rows.append(dict(image=label,domain='Snapshot44',pc=pc,base=base,
                indices=list(indices)if len(indices)<50 else[0,179],
                touched_omitted=len(hit),role=role))
        assert touched==snapshot
        literal,indexed=census(code,ready)
        assert {pc for _,pc,_,_ in indexed}==ordinary_ready
        for _,pc,_,base in indexed:assert not({base+i for i in bounds[pc]}&ready)
        assert literal==[('kernel',0xBD6E,0x8D,0xC11A),('kernel',0xBD82,0x8D,0xC11A),
            ('kernel',0xBD93,0x8D,0xC11A),('kernel',0xBDD0,0x8D,0xC11A),
            ('kernel',0xBF13,0x8D,0xC119),('kernel',0xBF54,0x8D,0xC11A),
            ('ring',0xD58F,0x8D,0xC119)]

    # Every raw STA-indirect byte is classified. The rebuilt source core
    # has no actual indirect write; twelve patterns occur in operands.
    indirect=[]
    for name,base,data in planes(raw):
        for i in range(len(data)-1):
            if data[i]in(0x81,0x91):indirect.append((name,base+i,data[i]))
    expected_core=[0xA5FE,0xA682,0xA7D5,0xA7E0,0xA802,0xA812,
                   0xAF92,0xB02B,0xB030,0xB052,0xB057,0xB477]
    assert indirect==[('kernel',pc,kernel[pc-0xA000])for pc in expected_core]+[
        ('kernel',0xB87F,0x81),('kernel',0xBDCC,0x81),('metadata',0xD270,0x91)]
    starts=set(original['boundaries'].values());cells=set(original['data_cells'].values())
    for pc in expected_core:assert pc not in starts and pc not in cells
    assert not any(item['kind']=='instruction'and item['op']=='STA'and '('in item['operand']for item in original['items'])
    assert kernel[0x187E:0x1881]==bytes.fromhex('8d81c0')
    assert kernel[0x1DCB:0x1DCE]==bytes.fromhex('2081da')
    assert meta[0x25E:0x26B]==bytes.fromhex('a90085038505a9a0850420b6d2')
    assert meta[0x26B:0x284]==bytes.fromhex('a204ad07209103c8f00ac0e0d0f4a504c9bfd0eee604cad0e9')
    assert meta[0x31F:0x330]==bytes.fromhex('c90ab00bc908d004a9d485044c68d23860')
    # Warm packet code never directly changes A/C/E PRG mapping. Native
    # far calls and the cold A=WRAM3 entry retain their separate contracts.
    assert not any(data[i]in ABS and 0x5114<=int.from_bytes(data[i+1:i+3],'little')<=0x5117
        for _,_,data in planes(raw)for i in range(len(data)-2))

    assert kernel[0x1D69:0x1D73]==bytes.fromhex('4c8ad5eaea8d1ac13860')
    assert ring[0x18A:0x195]==bytes.fromhex('20bcd5a9008d19c14c6ebd')
    assert kernel[0x1F0E:0x1F18]==bytes.fromhex('a9018db4c08d19c1a900')
    for pc in(0xBD82,0xBD93,0xBF54):assert kernel[pc-0xA000-2:pc-0xA000]==bytes.fromhex('a900')
    assert kernel[0x1DCE:0x1DD3]==bytes.fromhex('a9018d1ac1')
    sources=(__file__,C.__file__,Ingress.__file__,Core.__file__,str(Core.SOURCE),Shape.__file__,Witness.__file__,
        'tools/reference/sonic_sms_native_swept_selector_1110.py',
        'tools/reference/sonic_sms_native_frame_bridge_1110.py',
        'tools/reference/sonic_sms_native_point_read_1110.py',
        'tools/reference/sonic_sms_native_host_services_1110.py',
        'tools/reference/sonic_sms_ring_contact_1110.s',
        'tools/reference/sonic_sms_ring_live_1110.py','tools/reference/sonic_sms_ring_feedback_1110.py',
        'tools/audit/prepare_mini_owner_payload_1103_v19.py')
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        omitted_offsets=list(C.OMITTED),writer_domains=rows,
        core_contact_bounds=core_bounds,indexed_WPositionIndex_values=[0,3],
        actual_indirect_packet_store=[0xD270,0x03],indirect_raw_patterns=indirect,
        indirect_cold_destination_half_open=[[0xA000,0xBFE0],[0xD400,0xDC00]],
        indirect_cold_entry_ABI='C=WRAM2,A=WRAM3,forcedblank/SEI,headers invalid. Therefore A000 code writes target RAM3 and D400..DBFF writes RAM2 offsets1400..1BFF; neither Live44 nor Snapshot44/Ready/HaveEpoch.',
        Ready_literal_writers=[dict(pc=0xBF13,value=1,role='constructor'),dict(pc=0xD58F,value=0,role='Fresh')],
        HaveEpoch_literal_writers=[dict(pc=pc,value=value)for pc,value in((0xBD6E,0),(0xBD82,0),(0xBD93,0),(0xBDD0,1),(0xBF54,0))],
        Fresh_contract='BD69 JMPD58A; RingClear thenLDA0/STAReady0/JMPBD6E; STAHaveEpoch0 beforeSEC/RTS. Ready0/Have1 may be transient insideFresh; no HostMain ISR reentry is assumed.',
        induction='Activation copies arbitrary Live44 to Snapshot44. Ordinary packet writers cannot change either omitted domain; unchanged Restore copies equal Snapshot44 to Live44. Ready0 Fresh forces the constructor sync before the next source snapshot. This proves the packet part given the external contracts below, not a standalone global invariant.',
        external_obligations=['Native/foreign valid-Sonic physicalRAM2 writer and mapper/borrower closure, including callbacks/IRQ/NMI.',
            'Authenticated cold A=3/C=2 entry and no arbitrary interior/control-pointer entry.',
            'First snapshot after constructor completion, supported service entry domains and no asynchronous HostMain reentry duringFresh/sync.'],
        source_CPU_only=True,Mesen=False,ROM_copies=0,files_written=0,
        source_SHA256={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in sources})


qualify_packet_writers=qualify


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if H(raw)==C.CANDIDATE:raw=C.inverse(raw)
    print('SONIC44_PACKET_WRITERS '+json.dumps(qualify(raw),separators=(',',':')),flush=True)
