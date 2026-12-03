"""Independent source-owned ingress/reader review of the 53-byte proxy prefix.

No runtime, receipt, ROM or emulator writer.  Callback/interrupt admission and
atomicity are separate obligations; arbitrary corrupt pointers are not inputs.
"""
from hashlib import sha256
from pathlib import Path

from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

import compose_shared_wwf_proxy_empty_1203 as C
import check_shared_ff_side_transport_1202 as Census
import check_shared_tail_residency_1130 as Residency

ROOT=Path(__file__).resolve().parents[2]
H=lambda q:sha256(q).hexdigest()
SOURCES=(
 'tools/audit/compose_shared_wwf_proxy_empty_1203.py',
 'tools/reference/wwf_native_proxy_lab_v1.s','tools/reference/wwf_hogan_runtime_v13.s',
 'tools/reference/wwf_first_hogan_owner_v2.s','tools/audit/prepare_wwf_hogan_natural_source_v13.py',
 'tools/reference/steve_shatterhand_pose_guard_1111.s','tools/audit/check_steve_shatterhand_pose_guard_1111.py',
 'tools/audit/steve_armor_live_1113.py','src/parodius_hud_queue.s','src/roster_weapons.s',
 'src/smb3_mario_render.s','tools/audit/prepare_smb3plus_body_host_1030_v2.py',
 'tools/reference/karnov_cache_resident_1101_v1.inc','tools/reference/thomas_resident_1031_v3.s',
 'tools/audit/prepare_thomas_physical_host_1031_v3.py','tools/prepare_smb2_roster_audio_v1.py')


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    get=lambda bank,pc,n:raw[16+(bank&127)*8192+(pc&8191):16+(bank&127)*8192+(pc&8191)+n]
    lo,hi=C.START,C.SLOW
    assert (lo,hi,C.END)==(0xAEC2,0xAEF7,0xB02A)
    assert get(96,lo,hi-lo)==C.OLD
    assert C.program()['code']==bytes.fromhex('8e21c80848a9008d10c88d1fc88d31c8e006b01db510f01930178d22c88a489848a207b50348ca10faae21c8b5104cf7ae68281860')
    assert image[C.off(0xE0,hi):C.off(0xE0,C.END)]==get(96,hi,C.END-hi)
    assert C.inverse(image)==raw and image[1048592:]==raw[1048592:]
    # These are genuine current JSR heads, matching the guarded owner API
    # and Movement::FindEnemy in the retained source, not interior operands.
    assert get(96,0xAC8A,3)==get(96,0xB346,3)==bytes.fromhex('20c2ae')
    source=(ROOT/'tools/reference/wwf_hogan_runtime_v13.s').read_text()
    assert 'FindEnemy:\n jsr WfRawProxySnapshot\n bcs EnemyFound\n inx\n cpx #6\n bcc FindEnemy' in source
    near=[];far=[];reads=[];indexed=[];tagged=[];aliases=[];relative=[]
    read_ops={0xAD,0xAE,0xAC,0xBD,0xB9,0xBE,0xBC,0x2C,0x6D,0x2D,0x0D,0x4D,0xED,0xCD,0xEC,0xCC}
    idx={0xBD,0xB9,0xBE,0xBC,0x1D,0x19,0x3D,0x39,0x5D,0x59,0x7D,0x79,0xDD,0xD9,0xFD,0xF9,0x9D,0x99}
    branch={0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0}
    for bank in range(128):
        q=get(bank,0xA000,8192)
        for i in range(8190):
            at=q[i+1]|q[i+2]<<8
            if bank in(96,119,120,125,126,127):
                if lo<=at<hi:
                    if q[i]in(0x20,0x4C,0x6C):near.append((bank,i,q[i],at))
                    if q[i]in read_ops:reads.append((bank,i,q[i],at))
                if q[i]in idx and 0xA000<=at<0xC000 and at<hi and at+255>=lo:indexed.append((bank,i,q[i],at))
            if(q[i+2]==0xE0 and lo<=(q[i]|q[i+1]<<8)<hi)or(q[i]==0xE0 and lo<=at<hi):tagged.append((bank,i,q[i:i+3].hex()))
            if q[i]in(0x20,0x4C,0x6C)and at>=0xC000 and lo<=0xA000+(at&8191)<hi:aliases.append((bank,i,q[i],at))
            if bank==96 and q[i]in branch:
                target=0xA000+i+2+(q[i+1]-256 if q[i+1]&128 else q[i+1])
                if lo<=target<hi:relative.append((0xA000+i,q[i],target))
        for i in range(8180):
            if(q[i]==q[i+5]==q[i+10]==0xA9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
                and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xE0):
                at=q[i+1]|q[i+6]<<8
                if lo<=at<hi:far.append((bank,i,at))
    assert near==[(96,0xC8A,0x20,lo),(96,0x1346,0x20,lo)] and not far
    assert reads==[(120,0x153B,0xEC,0xAED5)]
    # Thirteen actual SaveOwner loops and one Restore loop have bounded X.
    saves=(0xA9B7,0xA9E3,0xAA27,0xAABC,0xAB0D,0xAB6A,0xABB9,0xAC08,0xAC57,0xACA6,0xACF5,0xAD44,0xAD93)
    for pc in saves:assert get(96,pc-2,15)==bytes.fromhex('a200bcd0adb95a0148e8e00590f4ad')
    assert get(96,0xAB3D,14)==bytes.fromhex('a20468bcd0ad995a01ca10f6a207')
    assert get(96,0xADD0,5)==bytes.fromhex('081012131f')
    producer=(ROOT/'tools/audit/prepare_wwf_hogan_natural_source_v13.py').read_text()
    assert 'ldy WfMutableOffsets,x' in producer and 'cpx #5' in producer and 'ldx #4' in producer
    # Remaining raw indexed matches begin inside unchanged real operands.
    false=((96,0xB0B4,'8d1dc8ad'),(96,0xB0E4,'8d19c8ad'),(96,0xB602,'f01998ae'),
           (96,0xB6B2,'4c34b9aeae04'),(96,0xBBBE,'8dbedead'),
           *((k,0xE3FA,'205df0ad4501')for k in(119,120,125,127)))
    for bank,pc,enc in false:assert get(bank,pc,len(bytes.fromhex(enc)))==bytes.fromhex(enc)
    assert len(indexed)==23 and {(k,i)for k,i,op,at in indexed if k==96 and at==0xADD0}=={(96,pc&8191)for pc in(*saves,0xAB40)}
    # The sole raw absolute reader is within the declared SMB2 DPCM overlay,
    # not a CPU function. The recipe clones only data into F140..FE10.
    assert 'all_callable_bytes_outside_F140_FE10_exact=True' in (ROOT/'tools/prepare_smb2_roster_audio_v1.py').read_text()
    # Tagged-word leads are STA DFE0 operands followed by LDX CurrentBankC,
    # in source Karnov/Thomas retirement/publication, not dispatch vectors.
    assert tagged==[(29,0x16BE,'e0dfae'),(85,0x14E6,'e0dfae'),(85,0x16BF,'e0dfae')]
    for bank,pc in((29,0xB6BD),(85,0xB4E5),(85,0xB6BE)):assert get(bank,pc,7)==bytes.fromhex('8de0dfaea17dca')
    # Numeric C aliases have explicit other C-bank ownership.
    steve=bytes.fromhex('a0039820c280ade0dfc9aad00f88c001d0f0adcfcec98ad0034ccfcea9e120c280a9dca00060')
    assert get(96,0xA23F,38)==steve # maps C3, then C2 before JMP CECF
    assert 'jmp $cecf' in (ROOT/'tools/reference/steve_shatterhand_pose_guard_1111.s').read_text()
    assert "OLD_POSE_GUARD.replace(b'\\xc9\\xa8', b'\\xc9'+bytes((MARKER,)))" in (ROOT/'tools/audit/steve_armor_live_1113.py').read_text()
    assert get(4,0xBBD1,3)==bytes.fromhex('20d8ce') # mapped Bill C19 art ABI
    assert get(91,0xAE6F,3)==bytes.fromhex('4ce1ce') # source MbOriginalPaletteIndex C91
    for pc in(0xAE8C,0xAE96,0xAEA0,0xAEA7,0xAEB2,0xAEC0):assert get(116,pc,3)==bytes.fromhex('4ccfce')
    assert 'sta MMC5_PRG_BANK_C\n jmp PnHudCancelWork' in (ROOT/'src/parodius_hud_queue.s').read_text()
    music=(ROOT/'audio/full-roster/full-09.bin').read_bytes();assert get(109,0xA000,len(music))==music
    assert len(aliases)==10
    # Raw relative aliases after AEF7 are high bytes of JMP B00D. The four
    # genuine prefix branches are internal to this replaced function.
    memory=[0]*65536;memory[0xA000:0xC000]=get(96,0xA000,8192)
    decode=Disassembler(MPU(memory=memory));pc=lo;heads=set()
    while pc<C.END:
        heads.add(pc);n,_=decode.instruction_at(pc);pc+=n
    assert pc==C.END and all(pc>=lo for pc,op,target in relative)
    assert all(pc in heads or get(96,pc-2,3)==bytes.fromhex('4c0db0')for pc,op,target in relative)
    public=get(79,0xA000,8192);targets=[]
    for row in range(144):
        ix=public[0x1975+row];at=public[0x18E5+row]|public[0x1A05+ix]<<8
        if public[0x1A33+ix]==0xE0 and lo<=at<hi:targets.append((row,at))
    assert not targets
    parts,rows,_,_=Census.Header.extract(raw);private=[];private_tagged=[]
    for part,q in enumerate(parts):
        for i in range(len(q)-2):
            at=q[i+1]|q[i+2]<<8
            if q[i]in(0x20,0x4C,0x6C)and lo<=at<hi:private.append((part,i,q[i:i+3].hex()))
            if(q[i+2]==0xE0 and lo<=(q[i]|q[i+1]<<8)<hi)or(q[i]==0xE0 and lo<=at<hi):private_tagged.append((part,i))
    assert private==[(0,0xEC3,'4ce1ae')] and not private_tagged and rows[0][1]==0xA000
    rda=[(kind,i)for kind,n,bo,ho in Residency.RDA_TABLES for i in range(n)
         if(raw[bo+i]&127)==96 and(raw[ho+i]&31)==0xE]
    assert not rda
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        bindings={p:H((ROOT/p).read_bytes())for p in SOURCES},extent=(790226,53),
        unchanged_occupied_bytes=307,unchanged_occupied_SHA256=C.BODY_SHA256,
        true_entry_callers=[(0xE0,0xAC8A),(0xE0,0xB346)],near=near,far=far,public144=targets,
        relative=relative,indexed=indexed,true_indexed_source='13 SaveOwner X0..4 and one Restore X4..0; ADD0..ADD4 only',
        tagged=tagged,C_aliases=aliases,private_numeric=private,private_scope='Prince core row0 maps RAM3 at A000; no E0-tagged entry',RDA_page_matches=rda,
        numeric_C_ownership={'Steve':'source C3/C2 pose cookie bracket ends C2','Parodius':'A77 bracket maps C116',
         'Bill':'source mapped C19 art ABI','Mario3':'source relocated C91 palette helper','physical109':'exact full-09 music'},
        new_branches='29/25/23 to AEF3, -6 to AEE5; no moved occupied-body branch',
        limits='Source-owned native/public/private/RDA and typed table/mapper domains only; caller admission, interrupt atomicity, runtime equivalence and corrupt-pointer cases are not inferred.')
