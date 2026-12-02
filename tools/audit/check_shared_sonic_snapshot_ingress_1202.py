"""Read-only ownership/ingress supplement for Sonic activation snapshots.

This checks the pinned packet's declared code/table/pointer domains. The
separate lifecycle checker owns activation, header/borrower and ISR closure.
No arbitrary corrupted indirect pointer or foreign mapper state is admitted.
"""
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reference'))

import compose_shared_sonic_snapshot_activation_1202 as C
import check_shared_tail_residency_1130 as Residency
import sonic_sms_relocated_core_1110 as Core

ROOT=Path(__file__).resolve().parents[2]
SPANS=((0xBCC7,0xBCD1),(0xBF18,0xBF1B),(0xDA10,0xDA31),(0xDA88,0xDAAF))
ALIASES=SPANS+((0xDCC7,0xDCD1),(0xDF18,0xDF1B),(0xBA10,0xBA31),(0xBA88,0xBAAF))
inside=lambda value,ranges=SPANS:any(lo<=value<hi for lo,hi in ranges)
H=lambda data:sha256(data).hexdigest()
off=lambda bank,pc:16+(bank&127)*8192+(pc&8191)


def qualify(raw,candidate=None):
    assert C.H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert C.inverse(image,raw)==raw
    kernel=C.kernel(raw)
    parts=(('kernel',0xA000,kernel),('metadata',0xD000,C.page(raw,328)),
           ('ring',0xD400,C.page(raw,333)),('feedback',0xD800,C.page(raw,334)))
    assert kernel[0x1CC4:0x1CD1]==bytes.fromhex('4c10da00c09d00c2e8e0b4d0f5')
    assert kernel[0x1DB8:0x1DBE]==bytes.fromhex('20bbbead1ac1')
    assert kernel[0x1F16:0x1F1C]==bytes.fromhex('a9008d590760')
    assert C.page(raw,334)[0x287:0x2AF]==b'\x60'+b'\xff'*39

    near=[];relative=[];words=[];readers=[];indexed=[]
    reads={0xAD,0xAE,0xAC,0x2C,0x6D,0x2D,0x0D,0x4D,0xED,0xCD,0xEC,0xCC}
    idx={0xBD,0xB9,0xBC,0xBE,0x7D,0x79,0x1D,0x19,0x3D,0x39,0x5D,0x59,0xDD,0xD9,0xFD,0xF9}
    for name,base,q in parts:
        for i in range(len(q)-2):
            address=q[i+1]|q[i+2]<<8
            if inside(address):
                if q[i]in(0x20,0x4C,0x6C):near.append((name,base+i,q[i],address))
                if q[i]in reads:readers.append((name,base+i,q[i],address))
            if inside(q[i]|q[i+1]<<8):words.append((name,base+i,q[i]|q[i+1]<<8))
            if q[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
                address=base+i+2+(q[i+1]if q[i+1]<128 else q[i+1]-256)
                if inside(address):relative.append((name,base+i,q[i],address))
            if q[i]in idx:
                address=q[i+1]|q[i+2]<<8
                if any(address<hi and address+255>=lo for lo,hi in SPANS):
                    indexed.append((name,base+i,q[i],address))
    assert near==[('kernel',0xBCC4,0x4C,0xDA10)]
    assert not readers
    assert words==[('kernel',0xBA5E,0xDA20),('kernel',0xBCC5,0xDA10)]
    assert relative==[('feedback',0xDA2B,0x10,0xDA12),('feedback',0xDA7C,0xB0,0xDA96)]
    assert kernel[0x1A5E:0x1A61]==bytes.fromhex('20dab8')
    feedback=C.page(raw,334);ring=C.page(raw,333)
    assert feedback[0x27A:0x27D]==bytes.fromhex('4c82b0')
    assert ring[0x192:0x198]==bytes.fromhex('4c6ebd20bcd5')
    assert indexed==[('ring',0xD594,0xBD,0xBC20),
        ('feedback',0xD86E,0xBD,0xD9F0),('feedback',0xD87C,0xBD,0xD9F0),
        ('feedback',0xD981,0xBD,0xD9FB),('feedback',0xD987,0xBD,0xD9FA)]
    assert feedback[0x16F:0x181]==bytes.fromhex('ae70c3ad6fc3c906d005ca1002a2058a0aaa')
    # Both digits are masked to four bits even for an invalid BCD byte.
    assert 0xD9F0+15<0xDA10
    # Current DropProjection doubles the owned phase0..5, optionally using
    # phase-1 or5 on reload. RingClear/Hurt initialize it and TickDrop wraps6.
    assert 0xD9FB+2*5==0xDA05
    sources={p:(ROOT/p).read_text()for p in(
        'tools/reference/sonic_sms_ring_adapter_1110.s',
        'tools/reference/sonic_sms_ring_contact_1110.s',
        'tools/reference/sonic_drop_projection_1110.s')}
    assert 'sta DropRecord+18' in sources['tools/reference/sonic_sms_ring_adapter_1110.s']
    assert ' cpx #6\n bcc DropPhase\n ldx #0\nDropPhase:\n stx DropRecord+18' in sources['tools/reference/sonic_sms_ring_contact_1110.s']
    assert 'ldx DropRecord+18' in sources['tools/reference/sonic_drop_projection_1110.s']

    assert H(Core.SOURCE.read_bytes())==Core.SOURCE_PIN
    original=Core.assemble(Core.SOURCE.read_text(),relocated=True)
    bounds=[]
    for lo,hi in(('ShapeLo','ShapeHi'),('AnimationLo','AnimationHi')):
        start=original['symbols'][lo];end=original['symbols'][hi];count=end-start
        low=kernel[start-0xA000:end-0xA000]
        high=kernel[end-0xA000:end-0xA000+count]
        assert low==original['image'][start-0xA000:end-0xA000]
        assert high==original['image'][end-0xA000:end-0xA000+count]
        pointers=[a|b<<8 for a,b in zip(low,high)]
        assert min(pointers)>=0xA000 and max(pointers)+255<0xBCC7
        bounds.append(dict(table=lo,entries=count,min=min(pointers),max=max(pointers),max_with_full_Y=max(pointers)+255))

    far=[]
    for bank in range(128):
        q=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8175):
            if(q[i]==q[i+5]==q[i+10]==0xA9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]in(2,3)):
                address=q[i+1]|q[i+6]<<8
                if inside(address,ALIASES):far.append((bank,i,address,q[i+11]))
    assert not far
    public=raw[off(79,0xA000):off(79,0xA000)+8192]
    for row in range(144):
        index=public[0x1975+row]
        address=public[0x18E5+row]|public[0x1A05+index]<<8
        assert not(public[0x1A33+index]in(2,3)and inside(address,ALIASES))
    metadata=C.page(raw,328);targets=[]
    for row in range(38):
        assert metadata[0x100+row*3]==0x4C
        address=int.from_bytes(metadata[0x101+row*3:0x103+row*3],'little')
        assert not inside(address)and address!=0xBEBB
        targets.append(address)
    assert metadata[0x3A:0x3C]==bytes.fromhex('bbbe')

    fixed=[];fixed_indexed=[];fixed_near=[]
    for bank in(119,120,125,126,127):
        q=raw[off(bank,0xA000):off(bank,0xA000)+8192]
        for i in range(8190):
            address=q[i+1]|q[i+2]<<8
            if q[i]in(0x20,0x4C,0x6C)and inside(address,ALIASES):fixed_near.append((bank,i,q[i],address))
            if q[i]in reads|{0x8D,0x8E,0x8C}and inside(address,ALIASES):fixed.append((bank,i,q[i],address))
            if q[i]in idx|{0x9D,0x99}and any(address<hi and address+255>=lo for lo,hi in ALIASES):
                fixed_indexed.append((bank,i,q[i],address))
    assert not fixed
    assert fixed_near==[(126,0x143E,0x20,0xBA14)]
    assert 'farcall BillBodyDispatch, jmp' in (ROOT/'src/megaman_environment.s').read_text()
    assert 'jsr HeadAdmission' in (ROOT/'src/bill_source_body.s').read_text()
    expected=[(b,0xD34,0xBD,0xBE85)for b in(119,120,125,127)]
    expected += [(b,0x1DFE,0x9D,0xDC64)for b in(125,127)]
    expected += [(126,0x1C28,0x9D,0xB9A8),(126,0x1D0D,0x9D,0xDC8D),
                 (126,0x1DB2,0xBE,0xBED6),(126,0x1EDC,0xF9,0xD98D)]
    assert sorted(fixed_indexed)==sorted(expected)
    outline=bytes.fromhex('08e00db00badff7fd006bd85be4c3ceda90028090060ea')
    for bank in(119,120,125,127):assert raw[off(bank,0xED2A):off(bank,0xED2A)+len(outline)]==outline
    assert 0xBE85+12<0xBF18
    for pc,text in((0x9C26,'4c2b9da8b936ef'),(0x9D0B,'b9299d8ddc06'),
                    (0x9DB1,'d6bed6be'),(0x9EDB,'a9f98dd906')):
        data=bytes.fromhex(text);assert raw[off(126,pc):off(126,pc)+len(data)]==data
    sample=(ROOT/'audio/bass/water-shield.dmc').read_bytes()
    for bank in(125,127):assert raw[off(bank,0xFDFA):off(bank,0xFE11)]==sample[3258:]
    rda=[]
    for kind,count,bank_table,high_table in Residency.RDA_TABLES:
        for i in range(count):
            for at in range(C.COOKIE_AT,C.COOKIE_AT+16):
                physical=(at-16)//8192;page=((at-16)&8191)>>8
                if raw[bank_table+i]&127==physical and raw[high_table+i]&31==page:rda.append((kind,i,at))
    assert not rda

    first={base+x for base in(0x10,0x20,0xAE)for x in range(6)}
    second={base+x for base in(0x30,0x48,0x60,0x80,0x98)for x in range(24)}
    assert first|second==set(range(180))-set(C.OMITTED)
    assert len(C.FIRST)==25 and C.FIRST[-3:]==bytes.fromhex('eb305f')
    assert len(C.SYNC)==8 and C.SYNC_LOOP==bytes.fromhex('cabd00c09d00c28ad0f6')
    assert len(C.SECOND)==39 and C.SECOND[-4:]==bytes.fromhex('384cd1bc')
    paths=(__file__,C.__file__,Residency.__file__,Core.__file__,str(Core.SOURCE),
        *sources,'tools/reference/sonic_sms_fast_snapshot_1111.s',
        'tools/reference/sonic_sms_native_frame_bridge_1110.py',
        'tools/reference/sonic_sms_native_host_services_1110.py',
        'src/expanded.s','src/metasprite_engine.s','src/bill_source_body.s',
        'src/megaman_environment.s','audio/bass/water-shield.dmc')
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        code_lease_bytes=82,constructor_hook_bytes=3,source_CPU_only=True,
        local_control=near,local_relative=relative,local_word_patterns=words,
        indexed_patterns=indexed,source_8C_pointer_domains=bounds,
        native_constant_RAM23_far_lease_entries=[],public144_lease_targets=[],
        Sonic38_service_targets=sorted(set(targets)),fixed_absolute_reader_patterns=[],
        fixed_indexed_patterns=fixed_indexed,fixed_near_patterns=fixed_near,RDA224_cookie_byte_page_views=[],
        loop_contract='FIRST exits XFF/N1 so BMI is unconditional and same-page. SECOND SEC enters unchanged SaveSMC. Sync DEX/TXA/BNE copies179..0, then falls into SaveSMC. All preserve Y/CV; final SaveSMC retains XFF. Constructor A/NZ is killed byBDBB LDAHaveEpoch afterBF1B RTS.',
        copied_unique_indices=136,transfers=138,duplicate_indices=sorted(first&second),
        constructor_metadata_dependency='D03A/B descriptively advertises BEBB but no38 service row calls it. Separate check_shared_sonic44_lifecycle_1202.py must bind cold-only directory verification, the sole BDB8 literal call/BDBB overwrite, firstSnapshot activation and ISR/borrower lifetime.',
        mapped_scope='Coherent authenticated Sonic A=WRAM3/C=WRAM2 plus declared source/native/public pointer domains. Other native A/C code retains its own physical mappings; fixed genuine A-alias BA14 is Bill HeadAdmission on the preexisting A80 owner path. No new mapping or public target is added.',
        indirect_limits='Read8C uses exact shape/animation pointer tables. ReadAE is limited to the declared source16-row/native-world query domain. This helper does not prove arbitrary corrupted pointers, every dynamically synthesized mapper/control target, or foreign data-owner histories; lifecycle/host-write/ISR proofs are separate dependencies.',
        source_SHA256={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in paths},
        Mesen=False,ROM_copies=0,files_written=0)


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print('SONIC_SNAPSHOT_INGRESS '+json.dumps(qualify(raw),separators=(',',':')),flush=True)
