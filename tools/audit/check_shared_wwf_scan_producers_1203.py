"""Current WWF produced-OAM scan lineage; read-only supporting source proof.

The internal LateCore is reached after a complete native DrawAll, not as an
unrestricted raw function.  Paint must still visit all64 slots: stale unused
attributes are deliberately allowed.  No CPU matrix, candidate, receipt, ROM
or emulator writer is provided here.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_empty_sfx_mix_1202 as T
import check_shared_ff_body_readers_1203 as Graph
import check_shared_wwf_oam_writer_domains_1202 as Imported
import prince_cold_header_compact_1130 as Private

ROOT = Path(__file__).resolve().parents[2]
PARENT = 'daac7f71a55ccaa8d63235e0ea5698adeff9a6339e62b2040f06cc7c2212d925'
H = lambda q: sha256(q).hexdigest()
FIELDS = {0x6c08, 0x6c0a, 0x6c0b}
STORES = {'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
SOURCES = (
    'src/metasprite_engine.s','src/meta_knight.s','src/world_firebars.s',
    'src/z2_platform_late_render.s','src/z2_platform_late_legacy.inc',
    'src/sprite_render.s','src/object.s','src/megaman_weapons.s',
    'src/native_goomba_draw.s','src/game.s',
    'tools/reference/wwf_hogan_runtime_v13.s',
    'tools/reference/wwf_hogan_palette_v4.s',
    'tools/audit/prepare_wwf_hogan_natural_source_v13.py',
    'tools/audit/compose_wwf_pose_reuse_1130.py',
    'tools/audit/check_shared_wwf_oam_tag_ingress_1202.py',
    'tools/audit/check_shared_ff_body_readers_1203.py',
    'tools/audit/check_shared_wwf_audio_native_writers_1203.py',
    'tools/audit/check_shared_wwf_normal_video_1203.py',
    'tools/audit/check_shared_wwf_oam_writer_domains_1202.py')


def off(bank, pc):
    return 16 + (bank & 127)*8192 + (pc & 8191)


def get(raw, bank, pc, n):
    at = off(bank, pc)
    return bytes(raw[at:at+n])


def route(raw):
    # Source-owned selected29/31 shared route.  The real JSR at B3EB cannot
    # reach the following late dispatcher until native84:A000 has returned.
    assert get(raw,62,0xb3c5,17) == bytes.fromhex('ad0260491f29fdf01aadf77ff0128d6a01')
    assert get(raw,62,0xb3e8,13) == bytes.fromhex('adf77f2012ae8d6a01a9e8d0e3')
    assert get(raw,62,0xb3d8,13) == bytes.fromhex('8d6c01a9b98d6d01a9e04c2cfe')
    assert get(raw,62,0xae12,18) == bytes.fromhex('8d6a01a9008d6c01a9a08d6d01a9844c5a01')
    assert get(raw,96,0xba34,18) == bytes.fromhex('2079a9900dad29ddc9a7d0062020df4c41b9')
    assert get(raw,96,0xb9e8,10) == bytes.fromhex('0848ad0260c91df01568')
    recipe = (ROOT/'tools/audit/prepare_wwf_hogan_natural_source_v13.py').read_text()
    assert 'CF:\n lda SmFreezeRenderState\n jsr FfMuxNativeTail\n sta SafecallA_SMC+1\n lda #<WfP1LateDispatch' in recipe
    runtime = (ROOT/'tools/reference/wwf_hogan_runtime_v13.s').read_text()
    assert 'Target WfP1LateDispatch' not in runtime
    palette = (ROOT/'tools/reference/wwf_hogan_palette_v4.s').read_text()
    assert 'SaveRuntime\n jsr WfAuthC2' in palette
    assert 'lda WfHostReady\n cmp #$a7\n bne InvalidLate\n jsr WfP1LateCore' in palette
    # Complement the source-edge proof with actual near, literal tagged,
    # full-immediate far, public144 and retained-private entry censuses.
    near=[]; far=[]; tagged=[]
    for bank in range(128):
        q=get(raw,bank,0xa000,8192)
        for i in range(8190):
            at=q[i+1]|q[i+2]<<8
            if bank in (96,119,120,125,126,127) and at==0xb9e8 and q[i] in (0x20,0x4c,0x6c):
                near.append((bank,i,q[i]))
            if q[i:i+3]==bytes.fromhex('e8b9e0'):tagged.append((bank,i))
        for i in range(8180):
            if (q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
                and q[i+7:i+10]==bytes.fromhex('8d6d01') and q[i+11]==0xe0
                and (q[i+1]|q[i+6]<<8)==0xb9e8):far.append((bank,i))
    p=get(raw,79,0xa000,8192); public=[]
    for row in range(144):
        ix=p[0x1975+row];at=p[0x18e5+row]|p[0x1a05+ix]<<8
        if p[0x1a33+ix]==0xe0 and at==0xb9e8:public.append(row)
    parts,_,_,_=Private.extract(raw)
    private=[(k,i)for k,q in enumerate(parts)for i in range(len(q)-2)
             if q[i:i+3]==bytes.fromhex('e8b9e0')]
    assert not (near or far or tagged or public or private)
    return dict(passed=True,real_source_entry='BE:B3E8 -> JSR AE12 -> native84:A000 complete return -> E0:B9E8 -> BA40 JSR WRAM2:DF20',
        near=near,full_immediate_far=far,tagged_words=tagged,public144=public,retained_private_tagged=private,
        note='The factored B3F1 low-byte route is explicitly bound above; a zero full-macro census is not used to claim it absent.')


def produced_span(raw):
    assert get(raw,4,0xa003,7)==bytes.fromhex('ad0260c903b00d')
    assert get(raw,4,0xa017,5)==bytes.fromhex('a9018d0b6c')
    assert get(raw,4,0xa02e,10)==bytes.fromhex('a200a9f8202ca34cf2a0')
    clear=b'\xa9\xf8'+b''.join(b'\x8d'+(0x200+4*i).to_bytes(2,'little')for i in range(64))
    assert get(raw,4,0xa32a,195)==clear+b'\x60'
    assert get(raw,4,0xa0f2,3)==bytes.fromhex('8ede06')
    assert get(raw,4,0xa239,4)==bytes.fromhex('688d0a6c')
    # The current priority routine deliberately masks physical alignment,
    # independently of old RgOamFirst. Meta's clamp is owner13 only.
    assert get(raw,72,0xad19,27)==bytes.fromhex('ae0260e00dd008aee95ff0032074ada90038ed096c29fc8d086c60')
    source=(ROOT/'src/metasprite_engine.s').read_text()
    assert 'and #3\n    beq :+' in source and 'adc CurrentOAMOffset\n  bcs HeaderRejected' in source
    assert 'sbc RgOamRotation\n  :\n  sta CurrentOAMOffset' in source
    assert 'lda CurrentOAMOffset\n  pha' in source and 'pla\n      sta RgOamUsed' in source
    wf=(ROOT/'tools/reference/wwf_hogan_runtime_v13.s').read_text()
    assert 'sta ObjectMetasprite\n lda #<(BlankPalette+7)\n sta SmPosePtr' in wf
    assert 'WfFar MetaspriteRenderLoop' in wf and 'WfTagBody:\n cpy CurrentOAMOffset' in wf
    fire=(ROOT/'src/world_firebars.s').read_text()
    lift=(ROOT/'src/z2_platform_late_render.s').read_text()
    assert 'farcall MetaspriteRenderLoop' in fire and 'farcall MetaspriteRenderLoop' in lift
    return dict(passed=True,guest_rotation_active=1,physical_rotation_multiple=4,
        complete_Y_clear=dict(bank=4,entry=0xa32c,bytes=192,stores=64,Y=248,SHA256=H(clear)),
        logical_cursor='Starts0; immutable valid headers are four-byte counts. Empty/misaligned/carry256 rejection precedes writes. Accepted and clipped parts consume4; terminal cursor subtracts physical rotation.',
        used_publication='A239 PLA / A23A STA6C0A publishes the pushed total logical cursor. Final CurrentOAMOffset may differ and is NOT a substitute.',
        body='WWF body is an early allocator emission; ordinary WWF graphics sets native ObjectMetasprite0 and an empty reservation. No extra unbudgeted owning-body emission follows used publication.',
        specials=dict(enemies='Generic/validated Goomba allocator',projectiles='Owning WWF body and native object records; foreign shot dispatchers retain their owner gates',
            floaters='FloateyNumberRender tail-jumps generic allocator',firebars='Cached source parts render through generic allocator in the shuffled world turn',
            helpers='Late small-lift rows and brick debris use generic allocator; earlier native direct physics draws are hidden by the full entry clear'),
        predicate='Every source-produced visible qualifying tag (attribute&18 equal08/10) belongs to the current rotated logical used span. Stale attributes outside it are permitted and remain subject to Paint64.',
        catchup='ShouldSkipDrawSprites gates the whole shared draw call; a skipped catchup does not independently call LateDispatch.',
        limits='Admitted initialized same-call DrawAll lineage. Not arbitrary direct LateCore input, corrupt descriptor/index/SMC state, or a manufactured mid-frame header repair.')


def field_isr_domains(raw):
    def check(rows):
        count=0;bad=[]
        for row in rows:
            if row['op']not in STORES or row['mode']=='acc':continue
            count+=1;mode=row['mode'];at=row['operand']
            assert mode not in ('inx','iny','ind'),row
            domain=range(256)if mode in ('zpx','zpy')else range(at,at+(256 if mode in ('abx','aby')else 1))
            if any((v&65535)in FIELDS for v in domain):bad.append(row)
        assert not bad,bad
        return count
    audio,derived=Graph.graph(Graph.Audio,raw,'heads',29)
    heads=audio.pop('_heads')
    ac=check([dict(PC=pc,op=mn,mode=mode,operand=v)for pc,(op,mn,mode,v)in heads.items()])
    video=Graph.Video.qualify(raw);vc=check(video['writers'])
    built=[];original=Imported.Asm.assemble
    def capture(*args,**kwargs):
        result=original(*args,**kwargs);built.append(result);return result
    with patch.object(Imported.Asm,'assemble',capture):imported=Imported.qualify_imported(raw)
    assert len(built)==1;ic=check(built[0]['instructions'])
    assert H(get(raw,126,0x8000,68))=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    pins={**audio['source_SHA256'],
          'tools/audit/check_shared_wwf_normal_video_1203.py':video['source_SHA256'],
          'docs/qa/shared-wwf-oam-tag-source-1203.json':H(Graph.WWF.read_bytes())}
    return dict(passed=True,fields=sorted(FIELDS),all_indexed_values=256,
        actual_native_audio_writers=ac,native_video_writers=vc,imported_audio_writers=ic,
        possible_field_writes=[],audio_heads=len(heads),audio_graph_AST=derived,
        imported_bytes=imported['compiled_bytes'],imported_SHA256=imported['compiled_SHA256'],
        bindings=pins,
        OAM='The same native/imported/video domains exclude CPU shadow-OAM writes; DMA only reads it. IRQ68B has no OAM/span-field writer.',
        scope='Selected29 accepted initialized audio plus complete native video graph and ordinary nonwrapped IRQ. Frozen noise induction is source/hash-reused, not replayed.')


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==PARENT
    if candidate is not None:
        candidate=bytes(candidate);assert len(candidate)==len(raw)
        # Only prove the producer dependencies unchanged, not the new Core.
        for bank in (4,72):assert get(candidate,bank,0xa000,8192)==get(raw,bank,0xa000,8192)
        for bank,pc,n in ((62,0xb3c5,59),(62,0xae12,18),(96,0xb9e8,108),(96,0xb941,46)):
            assert get(candidate,bank,pc,n)==get(raw,bank,pc,n)
    entry=route(raw);producer=produced_span(raw);interrupts=field_isr_domains(raw)
    paths=(*SOURCES,Path(__file__).resolve().relative_to(ROOT).as_posix())
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=None if candidate is None else H(candidate),
        admitted_post_DrawAll_tagged_scan_bound=True,Paint_must_remain_all64=True,
        entry=entry,producer=producer,interrupt_fields=interrupts,
        excluded='Invented direct Core/stale field or raw interior calls; arbitrary corrupted pointers/indices/SMC; this is not a standalone Core AXYP or candidate ISR proof.',
        bindings={**{p:H((ROOT/p).read_bytes())for p in paths},**interrupts['bindings']})


qualify_producers=qualify
