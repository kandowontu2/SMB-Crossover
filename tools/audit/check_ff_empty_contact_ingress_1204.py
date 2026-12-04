"""Read-only registered-entry complement for the fixed FF Target envelope.

The exported guarded B008->B700 entry is retained. This is an initialized
source-API census, not fabricated target/tag/SMC or wrong-owner raw admission.
No matrix, generated receipt or ROM is written.
"""
from pathlib import Path

import compose_shared_ff_empty_contact_1204 as C
import check_shared_ff_empty_contact_1204 as Q
import compose_shared_parodius_music_v5_1204 as V5
import compose_shared_metroid_mask_selector_v2_1203 as Rogue
import compose_shared_ff_frame_cache_1203 as Cache
import study_shared_ff_gate_dispatch_1203 as Gates
import prince_cold_header_compact_1130 as Prince
import check_shared_tail_residency_1130 as Residency

ROOT=C.ROOT
COMPOSER='e66551399cae95c03a919062fd33cb8f394c9cd857fc52fd6b87cf23903524de'
inside=lambda pc:0xb700<=pc<0xb7ac


def qualify(raw,candidate=None):
    raw=bytes(raw);assert C.H(raw)==C.PARENT
    assert C.H(Path(C.__file__).read_bytes())==COMPOSER
    local=Q.ownership(raw)
    b278=V5.inverse(raw);old4163=Rogue.inverse(b278);ddfd=Cache.inverse(old4163)
    bank=lambda r,n:r[16+n*8192:16+(n+1)*8192]
    assert bank(raw,62)==bank(old4163,62)
    gates=Gates.gate_rows(ddfd);assert len(gates)==34
    entries=[dict(head=q['head'],names=q['names'],target=q['target'])
             for q in gates if inside(q['target'])]
    assert entries==[dict(head=0xb008,names=['FwHostTarget'],target=0xb700)]
    chunks,rows,cookie,used=Prince.extract(raw)
    domains=[('current_PRG',raw[16:1048592]),('current_CHR',raw[1048592:])]
    domains += [(f'Prince_role{i}',q)for i,q in enumerate(chunks)]
    far=[]
    for name,blob in domains:
        for i in range(len(blob)-14):
            if(blob[i]==blob[i+5]==blob[i+10]==0xa9
                and blob[i+2:i+5]==bytes.fromhex('8d6c01')
                and blob[i+7:i+10]==bytes.fromhex('8d6d01')
                and blob[i+11]==3 and blob[i+12]in(0x20,0x4c)
                and blob[i+13:i+15]in(bytes.fromhex('5a01'),bytes.fromhex('2cfe'))):
                pc=blob[i+1]|blob[i+6]<<8
                if inside(pc):far.append((name,i,pc))
    assert not far
    table=bank(raw,79);public=[]
    for row in range(144):
        index=table[0x1975+row];tag=table[0x1a33+index]
        pc=table[0x18e5+row]|table[0x1a05+index]<<8
        if tag==3:public.append((row,pc))
    assert not public
    rda=[(name,i,raw[bo+i],raw[ho+i])for name,n,bo,ho in Residency.RDA_TABLES for i in range(n)]
    assert len(rda)==224 and not any(tag==3 for _,_,tag,_ in rda)
    if candidate is not None:
        assert bytes(candidate)==C.compose(raw)
        assert C.kernel(candidate)[0x1700:0x17ac]==C.program()['new']
        assert C.kernel(candidate)[0x17ac:0x17ae]==bytes.fromhex('1860')
    paths=[Path(q.__file__)for q in(C,Q,V5,Rogue,Cache,Gates,Prince,Residency)]
    paths += [Path(__file__),ROOT/'tools/reference/final_fantasy_host_combat_v1.s']
    return dict(passed=True,parent_SHA256=C.PARENT,source_only=True,CPU_cases=0,output_files=0,
        current_BE_fullbank_SHA256=C.H(bank(raw,62)),BE_8KiB_equals_frozen4163=True,
        registered_FF_gate_count=34,registered_entries_in_envelope=entries,
        retired_interior_registered_entries=0,local_kernel_review=local,
        all_PRG_CHR_decoded_Prince_canonical_RAM3_far_entries=far,
        public_descriptor_count=144,public_raw_RAM3_entries=public,
        RDA_descriptor_count=224,RDA_raw_RAM3_entries=0,
        decoded_Prince_chunk_SHA256=[C.H(q)for q in chunks],
        initialized_cross_owner_registered_indirect_entry_review_complete=True,
        scope='Current initialized registered A-window APIs with coherent owner/header mappings. FwHostTarget B008 is the guarded public source entry to retained B700; B85E is only the local near caller. Foreign private-owner code executes its own authenticated packet, and positive RDA values are ROM tags after OR80. Arbitrary synthesized target/tag/SMC, malformed descriptors and wrong-owner detached interior execution are excluded.',
        local_pending_field_note='The inherited local ownership object retains its historical pending flag verbatim; this separate registered-source complement closes that named domain only.',
        bindings={p.relative_to(ROOT).as_posix():C.H(p.read_bytes())for p in paths})
