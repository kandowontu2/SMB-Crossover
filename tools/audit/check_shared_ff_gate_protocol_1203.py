"""Integration-only R0/R1 protocol for the twelve compact FF gates.

No CPU replay or runtime edits. Binds the frozen fresh funding/scratch result,
the exact SMB2-retirement delta, and actual menu/world service ancestry. It
does not admit synthesized actor API calls during another SoundTest driver.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import sys

from py65.devices.mpu6502 import MPU
import check_shared_ff_gate_funding_readers_1203 as Frozen
import compose_shared_ff_frame_cache_1203 as C

ROOT=Frozen.ROOT
H=lambda q:sha256(q).hexdigest()
get=Frozen.get
PROOF=ROOT/'docs/qa/shared-ff-frame-cache-funding-source-1203.json'
PROOF_SHA='933aaa1898c2ed6e80f2cfa8d68396b8e4dcd32dccea45225b72e42e1b0b7d8d'
FROZEN_SHA='8308d3136dc205ca3a9c5a970df0803196748a9d49241cd14cd025ecc07d5575'
OUT=ROOT/'build/ff-gate-layout-source-1203/receipt.json'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,ind=3,rel=2,abs=3,abx=3,aby=3)
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


def pin(raw,bank,pc,hexcode,image=None):
    code=bytes.fromhex(hexcode)
    assert get(raw,bank,pc,len(code))==code,('Current integration bytes',bank,hex(pc))
    if image is not None:assert get(image,bank,pc,len(code))==code
    return dict(bank=bank,PC=pc,bytes=code.hex(),SHA256=H(code))


def instructions(code,start):
    at=0;out=[]
    while at<len(code):
        op,mode=MPU.disassemble[code[at]]
        assert op not in('???','BRK')and mode in SIZES,('Unsupported source opcode',hex(start+at),code[at])
        n=SIZES[mode];part=code[at:at+n];assert len(part)==n
        out.append((start+at,op,mode,int.from_bytes(part[1:],'little')if n>1 else None,part.hex()))
        at+=n
    assert at==len(code)
    return out


def saved_facts(raw):
    assert H(Path(Frozen.__file__).read_bytes())==FROZEN_SHA
    blob=PROOF.read_bytes();assert H(blob)==PROOF_SHA
    q=json.loads(blob)
    assert q['passed']and q['funding_reader_ledger_complete']and not q['R0_protocol_complete']
    assert q['input_SHA256']==H(raw)==C.PARENT and q['candidate_SHA256']==C.CANDIDATE
    assert q['ordinary22_scratch']['passed']and q['previous25_retirement']['passed']
    for name,digest in q['bindings'].items():
        path=Path(name)if Path(name).is_absolute()else ROOT/name
        assert H(path.read_bytes())==digest,('Frozen funding dependency',name)
    return q


def retirement_join(raw,image,funding):
    retire=funding['previous25_retirement'];start=retire['C82']['start'];n=retire['C82']['bytes']
    code=get(raw,82,start,n)
    assert len(code)==558 and H(code)==retire['C82']['SHA256']
    assert get(image,82,start,n)==code
    # Whole source C82 is code (the retained assembler reproduced all558B).
    # This extra integration census is conservative over its unused owning
    # paths too; no hidden selected-character or R0/R1 publication is assumed.
    ops=instructions(code,start);selected_writes=[];scratch=[];indirect=[]
    for pc,op,mode,v,encoded in ops:
        if op not in Frozen.READS|WRITES or mode in('imm','imp','acc'):continue
        if mode in('inx','iny','ind'):indirect.append((pc,op,mode,v));continue
        domain=range(256)if mode in('zpx','zpy')else range(v,v+(256 if mode in('abx','aby')else 1))
        if any(a<0x2000 and(a&0x7ff)in(3,4)for a in domain):scratch.append((pc,op,mode,v))
        if op in WRITES and any(a&65535==0x6002 for a in domain):selected_writes.append((pc,op,mode,v))
    assert not scratch and not selected_writes and not indirect
    entry=pin(raw,82,0xdd94,'6828ada17d48a9d28da17d20cade',image)
    selected=pin(raw,82,0xddb4,'ad0260c919f0034cbade',image)
    foreign=pin(raw,82,0xdeba,'688da17da9b448a94748ada17d4cc580',image)
    maybe=pin(raw,82,0xdeca,'ad7d72c919d03dad0773c908f00cad7107f007ad0260c919f02aad450148a9bf8d4501200fdf8d6a01a9588d6c01a9be8d6d01a9ca205a01a9ff8dda72202edf688d450160',image)
    leaves=retire['retire_leaves'];host=next(q for q in leaves if q['name']=='S2HostRetireNmi')
    cancel=next(q for q in leaves if q['name']=='S2AudioCancelInner')
    for q in(host,cancel):pin(raw,q['bank'],q['PC'],q['bytes'],image)
    assert bytes.fromhex(host['bytes'])==bytes.fromhex('08488a489848ad7d72c919d00d20f9bba9008d896fa9ff8d7d724c36bc')
    assert b'\xa9\xff\x8d\x7d\x72'in bytes.fromhex(host['bytes'])
    assert b'\xa9\xff\x8d\xda\x72'in bytes.fromhex(maybe['bytes'])
    assert retire['saved_SMC_fields']==[0x162,0x16a,0x16c,0x16d,0x179]
    assert retire['SMC_backup_start']==0x7278
    # Native physical C restore is an RTS into precisely B448, not a new
    # public call or an inferred same-address alias.
    fixed=pin(raw,126,0x80c5,'8d165160',image)
    tail=bytes.fromhex(foreign['bytes']);assert tail[4:10]==bytes.fromhex('a9b448a94748')
    assert ((tail[5]<<8)|tail[8])+1==0xb448
    # The existing Main-end compaction moved IsActive by2 and compressed
    # the later Rogue-variant test. Selected22 declines before that test in
    # both versions; both early branches target the same CLC/RTS atB446.
    predicate=bytes.fromhex('ad7107f010ad0260c902d009adee5fc901d00238601860')
    new_predicate=bytes.fromhex('ad7107f00ead0260c902d007adee5f4ad001601860')
    assert get(raw,63,0xb431,len(predicate))==predicate
    assert get(image,63,0xb433,len(new_predicate))==new_predicate
    assert get(raw,63,0xb446,2)==get(image,63,0xb446,2)==bytes.fromhex('1860')
    old=pin(raw,63,0xb448,'08ad0773c908d0034c3bb52031b4b0034c3bb5')
    new=get(image,63,0xb448,len(bytes.fromhex(old['bytes'])))
    assert new==bytes.fromhex('08ad0773c908d0034c3bb52033b4b0034c3bb5')
    rds=pin(raw,63,0xb53b,'adff5f29018dff5fadda72c982d010a9ff8dda72a9008d11408d15408d15502868ad7107f018ad0260f013c908f00fc92bf00bc917f007c91cf0034c6ff04cd8f0',image)
    for pc,op,mode,v,encoded in instructions(bytes.fromhex(rds['bytes']),0xb53b):
        if op in Frozen.READS|WRITES and mode not in('imm','imp','acc'):
            assert mode not in('inx','iny','ind')
            assert not(v<0x2000 and(v&0x7ff)in(3,4))
            if op in WRITES:assert v!=0x6002
    return dict(passed=True,whole_C82_official_heads=len(ops),entry=entry,Selected22_reject_branch=selected,
        MaybeRetire=maybe,retire_leaf=host,cancel_leaf=cancel,foreign_tail=foreign,fixed_C_restore=fixed,
        Rds_entry_old=old,Rds_entry_new_bytes=new.hex(),IsActive_Selected22_C0_equivalent=dict(old=predicate.hex(),new=new_predicate.hex(),decline_PC=0xb446),Rds_foreign=rds,
        preserved_Selected=22,C82_Selected_writers=selected_writes,C82_R0_R1_accesses=scratch,C82_indirect_memory=indirect,
        before=dict(RgAudioCharacter=25,GuestAudioCharacter='any existing initialized owner'),
        after=dict(RgAudioCharacter=255,GuestAudioCharacter=255),
        ordinary_graph_precondition='Selected22/previous-owner727D!=25; both exactFF stores establish it. RdsIsActive cannot take the Rogue owning branch for22. NonzeroMode takesF06F; Mode0 takesF0D8 and is bound separately.',
        state_induction='Retire only cancels the old S2 driver/validity and preserves selected22, R0/R1 and live SMC. GuestBegin sees ownerFF, performs its unchanged acquisition/queue reset before the selected22 graph. No sourceS2Tick/Acquire or BorrowBB..C6 executes.',
        frame_contract='C82 entered through the existing fullNMI shim, balances originalP/A and savedC; DEBA emits RdsB448 returnwordB447, restores currentC via80C5 before fetching B448. Existing nonnested/nonoverflowing live-frame ABI, not fabricated rawC82 entry.')


def menu_world_admission(raw,image,funding):
    w=Frozen.Layout.D.Gates.Main.T.W;bundle=w.Symbols.bundle()
    q=funding['fresh12_census'];expected=[0xb497,0xb0d8,0xb31c,0xaeae,0xb056,0xacf4,0xacda,0xad0e,0xad28,
        0xb126,0xb4b9,0xb510,0xb52d,0xb54a,0xb4d6,0xb08a,0xb567,0xad90,0xac47,0xabe2,
        0xb46c,0xb46c,0xb46c,0xb584,0xb0a4,0xacc0,0xb336,0xb5ad,0xb4f3,0xae24,0xad42,0xb5ad,0xb67d,0xb0be,0xb056,0xb46c]
    table=b''.join(b'\x4c'+v.to_bytes(2,'little')for v in expected)
    new_targets=list(expected);new_targets[29]=0xb098
    new_table=b''.join(b'\x4c'+v.to_bytes(2,'little')for v in new_targets)
    assert get(raw,62,0xb400,108)==table and get(image,62,0xb400,108)==new_table
    ui=get(image,62,0xb098,12)
    assert ui==bytes.fromhex('0848a9bf8dee0768284c24ae')
    assert expected[3]==0xaeae and expected[17]==0xad90 and 0xae7a not in expected
    assert not any(q[key]for key in('canonical_SFC_patterns','public144','private4_tagged_patterns','RDA224_BE_views'))
    actual=[(pc,target)for pc,op,target,owner in q['near_BE']if pc not in(0xa338,0xa37e)]
    expected_near=[(0xb40f,0xacf4),(0xb412,0xacda),(0xb415,0xad0e),(0xb418,0xad28),
        (0xb42d,0xb08a),(0xb44b,0xacc0),(0xb463,0xb0be),(0xb672,0xb070)]
    assert actual==expected_near and not any(target==0xae7a for pc,target in actual)
    portrait=pin(raw,62,0xaeae,'08202daab015ad0260c916d00b28ada17d4820d3b24c16ac281860288d6a01a9138d6c01a9b68d6d014c0dac',image)
    draw=pin(raw,62,0xad90,'08488a48984820a7b268a868aa68288d6a01a9f18d6c01a9a38d6d01a9844c5a01',image)
    preview_bank=pin(raw,62,0xb140,'a9dd8da17da9dd8d165160',image)
    assert w.address(bundle,'FwPreviewChunk')==0xb14b
    chunk=pin(raw,62,0xb14b,'c99e90034ca0b2c00490034ca0b248ad0f5cc9036890034ca0b28c0e5c8e0d5c482040b1',image)
    # Source creation of the separate ROMpreview clone is explicit. Retain
    # its current actual callsite toB140, and no cache/Ensure reference.
    recipe=(ROOT/'tools/audit/prepare_ff_wram_host_v13.py').read_text()
    assert "('FfRenderChunk','FwPreviewChunk')"in recipe and '# Clone only authentic ROM preview leaves; no FfEnsure/cache dependency.'in recipe
    assert "replace('jsr FfGraphicsBank','jsr FwPreviewGraphicsBank')"in recipe
    assert ' jsr FwPreviewChunk\n bcc Hide'in recipe
    menu_source=(ROOT/'src/character_select.s').read_text()
    assert '; Dedicated, non-gameplay front end. The title never runs GameCoreRoutine.'in menu_source
    assert 'sta DemoTimer                 ; never enter the native attract demo'in menu_source
    assert 'SoundInput:\n  farcall SoundTestInput\n  jmp MenuIdle'in menu_source
    assert 'MenuIdle:\n  lda #0\n  rts'in menu_source
    rare=(ROOT/'src/bill_native_rare.s').read_text()
    assert 'farcall CrossoverMenuInput\n  cmp #0\n  beq ExitMenu\n  jmp ChkContinue'in rare
    # Actual current implementations differ from stale title comments only
    # in unrelated key construction. Bind the genuine leaf/zero-return and
    # exact native bridge which prevents GameCore for SoundTest's zero.
    sound=pin(raw,66,0xa775,'8d6a01a93e8d6c01a9a18d6d01a9e3205a014c5da7',image)
    idle=pin(raw,66,0xa75d,'a90060',image)
    bridge=pin(raw,9,0xbbfb,'8d6a01a9a88d6c01a9a48d6d01a9c2205a01c900f0334c14bc',image)
    assert get(raw,9,0xbc44,1)==get(image,9,0xbc44,1)==b'\x60'
    # A genuine Mode0 callback outside SoundTest can only take this short
    # vanilla path; it does not call any imported inner driver or read03/04.
    vanilla=pin(raw,5,0xaa23,'ad7107d0044c9fb7ea',image)
    gate=pin(raw,5,0xb79f,'a9008d04522c0452ad0773c908f006a9008d154060',image)
    for pc,op,mode,v,encoded in instructions(bytes.fromhex(gate['bytes']),0xb79f):
        if op in Frozen.READS|WRITES and mode not in('imp','imm','acc'):
            assert mode not in('inx','iny','ind')and not(v<0x2000 and(v&0x7ff)in(3,4))
    return dict(passed=True,service36_PC=0xb400,service36_targets=expected,service36_SHA256=H(table),
        candidate_service36_targets=new_targets,candidate_service36_SHA256=H(new_table),
        only_directory_change=dict(row=29,old_target=0xae24,new_target=0xb098,wrapper_bytes=ui.hex(),
            meaning='UI heartbeat saves/restoresP/A, armsBF, then jumps originalAE24. Original UI still calls fullrawAA2D; this wrapper does not grantpositive80.'),
        genuine_near_funding_heads=actual,raw_RenderChunkAE7A_has_no_registered_caller=True,
        RenderChunk_exposure=dict(native_near=[],canonical_native_far=[],public144=[],private4=[],RDA224=[]),
        menu_portrait_always_raw_header_check=portrait,menu_draw_preview_publish=draw,
        ROMpreview_bank=preview_bank,ROMpreview_chunk_entry=chunk,
        SoundTestInput_foreground=sound,SoundTest_zero_return=idle,actual_native_menu_bridge=bridge,
        Mode0_vanilla_entry=vanilla,Mode0_nonSoundTest_gate=gate,
        world_actor_ABI='Rows5/6/7/8/15/25/33 route injury/death/fresh/power callbacks to preserved publicheads; B672 routes NewEnemy. Private HostTarget/Damage/Contact are native actor-slot adapters, not menu portrait callbacks. Existing source initialized actor slot/caller/mapper ABI is retained.',
        Mode0='Real menu portrait uses the ROMpreview clone and specialized always-raw FwPortrait; exported unused AE7A is not a menu service. Any genuine Mode0 actor setup outside menu8 takes the bound short vanilla gate. Menu8 foreground SoundInput returns0 through BBFB→BC44 without running GameCore/actor APIs.',
        excluded='Externally synthesized validheader actorAPI calls while OperMode0/menu8 is invoking a foreign inner SoundTest driver; rawAA2D remains full/all-mode and never borrowsR0. No claim that every imported SoundTest driver preserves03/04.')


def qualify(raw,candidate=None):
    raw=bytes(raw);funding=saved_facts(raw);image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert H(image)==C.CANDIDATE and C.inverse(image)==raw
    join=retirement_join(raw,image,funding);admission=menu_world_admission(raw,image,funding)
    bindings=dict(funding['bindings']);paths={Path(__file__),PROOF,
        ROOT/'src/character_select.s',ROOT/'src/bill_native_rare.s',ROOT/'src/game.s',
        ROOT/'src/full_roster_menu.s',ROOT/'src/guest_injury.s',ROOT/'src/sound_test.s',
        ROOT/'src/music_drivers/audio.s',ROOT/'src/music_drivers/vanilla_music.s',
        ROOT/'src/smb2_roster_common_audio_v9.s',ROOT/'src/smb2_roster_audio_host_v8.s',ROOT/'src/smb2_roster_audio.s',
        ROOT/'tools/reference/wwf_roster_native_support_v1.s',ROOT/'src/rogue_dawn_audio_scheduler_hooks_v5.s',
        ROOT/'tools/reference/final_fantasy_host_combat_v1.s',ROOT/'tools/reference/final_fantasy_host_pickups_v2.s',
        ROOT/'tools/audit/prepare_ff_wram_host_v13.py',ROOT/'tools/audit/prepare_ff_cold_preview_v3.py'}
    for p in paths:
        key=p.resolve().relative_to(ROOT).as_posix();value=H(p.read_bytes())
        assert key not in bindings or bindings[key]==value,('Binding conflict',key)
        bindings[key]=value
    return dict(passed=True,R0_protocol_complete=True,source_CPU_only=True,CPU_cases=0,Mesen=False,
        input_SHA256=H(raw),candidate_SHA256=H(image),frozen_funding_proof=PROOF.relative_to(ROOT).as_posix(),
        frozen_funding_proof_SHA256=PROOF_SHA,frozen_funding_checker_SHA256=FROZEN_SHA,
        previous25_retirement_to_ordinary22_join=join,genuine_menu_actor_admission=admission,
        inherited_ordinary_selected22_scratch=funding['ordinary22_scratch'],
        protocol='Compact decoder touchesR0/R1 only after successful fullcheckSelected22. Ordinary initialized22 NMI has no observableR0/R1 access; previous25 now joins it after exact non-S2retirement. IRQ BIT03 is explicitly inert withA0. Failure never touchesR0. SavedR0/R1 live stack is separate from resident0100..017A and all indirect pointer domains stay bound.',
        limits=['Initialized genuine current Main/menu/actor source ABI, declared mapper/argument domains and original nonnested/nonoverflowing live stack.',
            'No arbitrary raw/interior entry, pointer corruption, synthesized Mode0/menu8 actorAPI query or all-imported-driver scratch theorem.',
            'Current changed-cut callback/continuation/future-stack CPU matrices and native execution remain separate integration gates.'],
        source_SHA256=H(Path(__file__).read_bytes()),bindings=bindings,output_files=1,ROM_files=0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);a=p.parse_args()
    q=qualify(Frozen.Layout.D.Fixture.ROM.read_bytes());data=json.dumps(q,separators=(',',':'))+'\n'
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(data,encoding='utf-8',newline='\n')
    print('FF_GATE_PROTOCOL '+json.dumps(dict(passed=q['passed'],R0_protocol_complete=q['R0_protocol_complete'],
        source_SHA256=q['source_SHA256'],receipt_SHA256=H(data.encode()),bindings=len(q['bindings'])),separators=(',',':')),flush=True)
