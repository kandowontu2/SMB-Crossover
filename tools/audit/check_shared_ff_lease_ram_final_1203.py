"""Merge the exact initialized-domain RAM prerequisites; reserve no RAM.

This is a source/data and candidate-byte prerequisite, not arbitrary corrupt
pointer equivalence, cache lifetime, an ISR matrix or permission to install.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import os
import ctypes

from py65.devices.mpu6502 import MPU
import check_shared_ff_lease_ram_1203 as Base
import compose_shared_ff_frame_cache_1203 as C

ROOT=Base.ROOT
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
H=lambda q:sha256(q).hexdigest()
PARENT='ddfd9faae3921f72f1f1027df7abc594b6fb17bbf05eb5c9d82404000567d4c0'
CANDIDATE='4163414fb60303723f4f65940bf4605416d84728b5ab646ddd35ef9209708a7d'
COMPOSER='1afc8376d2bad04b469ea49c0db26f97406fc49cc057d5a6458b18f57c4cdaeb'
DOCS=(
 ('base','shared-ff-lease-ram-checkpoint-1203.json','5d316ba490e39ce1925d619b77d94f1314ce657836b6bcd96806321dcbe77ac4'),
 ('named','shared-ff-lease-ram-domains-source-1203.json','afd5097060525a505ac6cd6409aa7b2a46d80312bbf0c432b7986fd1c3f09a5a'),
 ('MM3','shared-ff-lease-ram-mm3-source-1203.json','83e2273a8f7613dc3202459621d4d1e430eb1ee4cdc6d3be641a3a968d15abe4'),
 ('ProtoMM3','shared-ff-lease-ram-proto-mm3-source-1203.json','def34c91d317446a9197f53612385a938779a1a933b6fd4ce3db7040bc768e59'),
 ('Metroid','shared-ff-lease-ram-metroid-source-1203.json','dcd51d79abfc54faa4d3fc8803f37a1c6e97fb1cccaffba52ea2fd0077789cc5'),
 ('Konami','shared-ff-lease-ram-konami-source-1203.json','8e81d9892ae8f13d92a6ec189c0f52e9c1671665801ca9c7bd78d4dd5546ad62'))
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


def bind(bindings,path,digest=None):
    path=Path(path)
    if not path.is_absolute():path=ROOT/path
    value=H(path.read_bytes())
    if digest is not None:assert value==digest,('Changed prerequisite source',str(path),digest,value)
    key=path.resolve().as_posix()
    assert key not in bindings or bindings[key]==value
    bindings[key]=value
    return value


def guard(image,bank,pc,hexbytes):
    data=bytes.fromhex(hexbytes)
    assert image[C.off(bank,pc):C.off(bank,pc)+len(data)]==data,(bank,hex(pc))
    return dict(bank=bank,PC=pc,bytes=data.hex(),SHA256=H(data))


def initialization(raw,image):
    """Actual canonical Main/UI path, not an ND-only arbitrary-entry theorem."""
    main=guard(raw,126,0x82d9,'a9ff8d39012059838d6a01a9978d6c01a9a28d6d01a9d6205a01')
    # The raw22 route is independent of A/P/joystick/engine values. Pause and
    # the two X5 maintenance leaves have no FF service call before dispatch.
    route=[guard(raw,86,0xa297,'08488a48984820b8a268a868aa68284ccaa5'),
      guard(raw,86,0xa5ca,'08488a489848208ba668a8ae0260e00d9027e00ff02ee012f02ae014b029'),
      guard(raw,86,0xa7f4,'e029d0034ce8a54c86a7'),
      guard(raw,86,0xa786,'68aa68288d6a01a98d8d6c01a9a88d6d01a9fc4c2cfe'),
      guard(raw,124,0xa88d,'0848ad0260d01b'),
      guard(raw,124,0xa8af,'68280848ad0260c917f056c914f018c915f02868284cc6a4'),
      guard(raw,124,0xa4c6,'088d6a019848a00e4c2aa2'),
      guard(raw,124,0xa22a,'ad02604c90a1'),
      guard(raw,124,0xa190,'c90ad00bade55f2944c940f0dca90a4c30a2'),
      guard(raw,124,0xa230,'c902f07ac909f07fc91af016c916f07e'),
      guard(raw,124,0xa2be,'4ccaa7'),
      guard(raw,124,0xa7ca,'c92ab051c925f04d4cc2a2'),
      guard(raw,124,0xa2c2,'4c79a1'),
      guard(raw,124,0xa179,'9818690f0a0a0a0a8d6c01a9b669008d6d01a9cf4c0da6'),
      guard(raw,124,0xa60d,'8d620168a8284c2ffe'),
      guard(raw,79,0xb7d0,'8d6a01089848a01d4c40b8'),
      guard(raw,79,0xb840,'ad0260c922b0f4c90ad00e'),
      guard(raw,79,0xb859,'4c0bb6c916d0034ccdbf'),
      guard(raw,79,0xbfcd,'a9be48a9b48d6d0168d011'),
      guard(raw,79,0xbfe9,'8d6201c0249002a024988d6c010a6d6c018d6c014cb2b8'),
      guard(raw,79,0xb8b2,'68a8284c5d01')]
    assert ((14+15)<<4)==0x1d0 and 29*3==0x57
    init=guard(image,62,0xb457,'4c98b0')
    first=guard(image,62,0xb098,'0848a9bf8dee0768284c24ae')
    full=guard(image,62,0xae24,'08202daa901420f5b328')
    # Fragmented Internal first tests busy/previous-owner before reading the
    # lease. Disabled explicitly writes0, then the full-check success path
    # may read that initialized0. This matters outside Main/normal-ready.
    p=C.Layout.program(C.LEASE)
    src=p['source'];internal=src.split('Internal:',1)[1].split('.segment "FAIL"',1)[0]
    assert internal.index('lda $0139')<internal.index('lda $727d')<internal.index('lda Lease')
    original=C.Layout.K.program(lease=C.LEASE)['source']
    assert 'Disabled:\n lda #0\n sta Lease' in original
    assert original.index('Disabled:')<original.index('Full:')
    assert original.index('sta Lease',original.index('Disabled:'))<original.index('lda Lease',original.index('Full:'))
    end=guard(image,63,0xb42a,'68288dee078d390160')
    assert image[C.off(127,0xe02b):C.off(127,0xe058)]==raw[C.off(127,0xe02b):C.off(127,0xe058)]
    return dict(passed=True,scope='Genuine initialized native Main and canonical typed source callbacks. No arbitrary raw helper entry with forged139FF before its initializer.',
      actual_Main_busy_before_UI=main,selected22_UI_route=route,UI_row=29,FF_directory_target=0xb457,
      exact_initializer=first,retarget=init,always_full_UI_query=full,
      first_scoped_call_may_not_assume_positive=True,
      disabled_path_writes_zero_before_its_later_lease_read=True,
      Main_end_lease_write_precedes_ready=end,
      no_boot_or_reset_power_zero_assumption=True,
      raw_query_and_loader_hooks_only_revoke_not_read=True,
      fixed_E_bridge_unchanged=True,
      callsite_contract='The pre-OperMode UI farcall runs before the operation tree/GuestGameRoutinesBridge and all ordinary direct/Active gameplay consumers. Source HpPauseCold only updates pause fields; X5 lifecycle/status maintenance has no FF typed-service call. Public calls outside busy Main take Disabled before any lease read; synthetic pre-initialization busy raw callbacks are not in the admitted source API.',
      remaining_runtime_gates=['Full candidate lifetime/writer whitelist and IRQ/future-stack qualification remain separate; this allocation prerequisite is not an ISR or arbitrary injected-state equivalence proof.'])


def candidate_uses(raw,image,construction):
    p=C.Layout.program(C.LEASE);segments=[]
    for name in ('K0','K1','K2','K3','K4','UI'):
        pc,_=p['layout'][name];code=p['images'][name]
        if name=='UI':code=code[:3]+b'\xbf'+code[4:]
        segments.append((62,pc,code,name))
    for name,pc,n in [('REJECT',0xb0c3,12),('INVALIDATE',0xae7f,7)]:
        segments.append((62,pc,image[C.off(62,pc):C.off(62,pc)+n],name))
    segments.append((63,0xb41b,image[C.off(63,0xb41b):C.off(63,0xb448)],'END'))
    rows=[];allheads=set()
    for bank,start,code,name in segments:
        assert image[C.off(bank,start):C.off(bank,start)+len(code)]==code
        i=0
        while i<len(code):
            op=code[i];mn,mode=MPU.disassemble[op];size=SIZES[mode]
            assert mn not in('???','BRK') and i+size<=len(code),(name,i,op)
            pc=start+i;allheads.add((bank,pc))
            at=int.from_bytes(code[i+1:i+size],'little') if size>1 else None
            if mode=='abs' and at==C.LEASE:
                assert mn in('LDA','STA')
                rows.append(dict(bank=bank,PC=pc,op=mn,mode=mode,helper=name,bytes=code[i:i+size].hex()))
            i+=size
    # Every NEW literal reference, including internal-RAM mirrors, must be
    # one of those compiled owned heads. Existing data/operand lookalikes
    # remain the frozen baseline's classification rather than new readers.
    new=[]
    for bank in range(128):
        a=raw[16+bank*8192:16+(bank+1)*8192];z=image[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            if a[i:i+3]==z[i:i+3]:continue
            mn,mode=MPU.disassemble[z[i]]
            if mode!='abs':continue
            at=int.from_bytes(z[i+1:i+3],'little')
            if at<0x2000 and at&0x7ff==C.LEASE:
                pc=0xa000+i
                assert (bank,pc)in allheads and any(q['bank']==bank and q['PC']==pc for q in rows),(bank,hex(pc),mn,at)
                new.append((bank,pc,mn,at))
    assert len(new)==len(rows) and len(rows)>4
    assert any(q['helper']=='UI' and q['op']=='STA' for q in rows)
    assert any(q['helper']=='END' and q['op']=='STA' for q in rows)
    assert all(q['helper'] in ('K0','K1','K2','K3','K4') for q in rows if q['op']=='LDA')
    assert all((q['offset']-16)//8192 in(62,63)for q in construction['edits'])
    return dict(passed=True,candidate_SHA256=H(image),actual_owned_new_references=rows,
      all_new_native_mirror_literal_references_accounted=True,
      only_proposed_byte_07EE_referenced=True,adjacent_07EF_07F0_not_allocated=True,
      public_query_failure_and_loader_invalidations_are_write_only=True,
      compiler_grants='Only the exact4163 helper fragments and Main-end45B; no assumed padding or new runtime arena.',
      candidate_changed_PRG_banks=[62,63],all_other_PRG_CHR_and_imported_audio_bytes_exact=True)


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==PARENT
    bindings={};items={};records=[]
    for key,name,digest in DOCS:
        path=ROOT/'docs/qa'/name;bind(bindings,path,digest)
        item=json.loads(path.read_bytes());assert item['input_SHA256']==PARENT
        for field in ('bindings','source_SHA256'):
            for p,h in item.get(field,{}).items():bind(bindings,p,h)
        items[key]=item;records.append(dict(scope=key,path=path.relative_to(ROOT).as_posix(),SHA256=digest))
    a,n,m,v,k=items['base'],items['named'],items['MM3'],items['ProtoMM3'],items['Konami']
    assert not a['passed'] and a['finite_audit_completed'] and not a['identified_live_conflict']
    assert all(a[x]['passed']for x in('metadata','native_named_indexed_domains','exact_PRG_mirror_operand_census','Metroid_current_source','retained_typed_graphs'))
    assert n['named_closures_passed'] and n['Zelda_physical25']['passed'] and n['native_and_private_descriptor_roots']['passed']
    assert m['passed']and v['passed']and m['initialized_pointer_domain_closed']and v['initialized_pointer_domain_closed']
    assert {q['symbol']for q in a['unresolved_initialized_domains']}=={'Mm3::_read_audio_data','ZeldaNative::lbl_9d2c','MetaspriteRenderLoop'}
    met=items['Metroid'];assert met['passed']and met['initialized_supported_Metroid_roots_closed']and met['initialized_soundtest_all14_music_roots_closed']
    campaign=met['ordinary_water_admission']['authoritative_current_campaign']
    assert campaign['USE_SMB2J_FEATURES']==0 and campaign['discovered_water_records']==3 and campaign['total_area_records']==34
    assert k['passed'] and k['initialized_valid_music_pointer_domain_closed'] and not k['native_07EE_EF_F0_consumer_identified']
    assert k['generated_APU_buffering_source_reconstructed_exactly'] and len(k['Contra_relocated_pointer_fields'])==371 and len(k['CV_relocated_pointer_fields'])==236
    w=Base.Readers.C.Study.T.W;meta=Base.metadata(w.Symbols.bundle());assert meta==a['metadata']
    assert meta['linker_unallocated_half_open']==[0x7eb,0x800] and not meta['reservation_implemented']
    bind(bindings,Path(C.__file__),COMPOSER)
    image,construction=C.construction(raw);assert H(image)==CANDIDATE
    if candidate is not None:assert bytes(candidate)==image
    init=initialization(raw,image);uses=candidate_uses(raw,image,construction)
    for module in (C.Layout,C.Layout.K,C.Layout.L,C.End,C.Begin):bind(bindings,Path(module.__file__))
    for path in ('src/game.s','src/native_helper_pause.s','src/x5_bounce.s','src/new_roster_dispatch.s',
                 'src/roll_dispatch.s','src/final_fantasy.s','src/guest_injury.s',
                 'tools/audit/check_shared_ff_lease_ram_final_1203.py'):
        bind(bindings,ROOT/path)
    scope='Existing initialized valid current music/pose/record and coherent mapper/index/frame ABI, including actual native34-record campaign/3Water and USE_SMB2J_FEATURES0. Authoritative source/data/loader/command or campaign changes require regeneration. Not arbitrary injected pointers/queues/indices, malformed records, overlapping audio or mid-scope unsignalled header corruption.'
    return dict(passed=True,allocation_prerequisite_qualified=True,global_all_owner_07EE_exclusion=True,
      scope=scope,parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,source_CPU_only=True,
      CPU_cases=0,Mesen=False,RAM_reservation_implemented=False,RAM_reserved=False,
      proposed_native_byte=0x7ee,adjacent_bytes_checked_not_reserved=[0x7ef,0x7f0],
      baseline_metadata=meta,immutable_scope_inputs=records,
      completed_named_domains=['Native named/indexed/mirror operands','Zelda','Native/private pose/descriptor/RDA/VRAM','MM3 physical11','ProtoMM3 physical64','Metroid five banks/host campaign','Contra/CV two-window initialized source'],
      historical_partial_passed_false_preserved=True,no_unresolved_named_domains=True,
      candidate_compiled_field_uses=uses,initialization_before_first_admitted_read=init,
      no_reset_power_zero_assumption=True,bootclear_required_in_place_of_initializer=False,
      lease_lifetime_and_full_runtime_qualification_claimed=False,
      remaining_runtime_gates=['Declare/reserve07EE in source BSS before delivery.','Finish candidate routing/header lifetime, IRQ/NMI/future-stack and native qualification; no install approval from this prerequisite.'],
      bindings=bindings)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    result=qualify(Base.ROM.read_bytes())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('FF_RAM_MERGE '+json.dumps(dict(passed=result['passed'],source_SHA256=H(Path(__file__).read_bytes()),receipt_SHA256=H(args.output.read_bytes()),bindings=len(result['bindings']),output=str(args.output)),separators=(',',':')),flush=True)
