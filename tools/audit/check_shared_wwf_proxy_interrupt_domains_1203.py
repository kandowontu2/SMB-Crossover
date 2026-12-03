"""Independent scratch/consumer review of the empty WWF proxy prefix.

This is a source-domain lemma, not the callback/IRQ/NMI execution matrix or
the complete public/raw-entry census. No output, ROM writer or emulator API.
"""
import ast
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import compose_shared_wwf_proxy_empty_1203 as C
import check_shared_ff_body_readers_1203 as Graph
import check_shared_wwf_audio_native_writers_1203 as Native
import check_shared_wwf_normal_video_1203 as Video
import check_shared_wwf_oam_writer_domains_1202 as Imported
import check_shared_wwf_readmapped_extent_1203 as Extent

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
COMPOSER_SHA='4f553862e7629fc8ac38b9e437241c0da7c29be2f088ba92c3697187a7cd16c8'
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
PROXY=(0x810,0x81f,0x821,0x831)


def domain(mode,at):
    assert mode not in('inx','iny','ind'),('Unbounded store domain',mode,at)
    return range(256)if mode in('zpx','zpy')else range(at,at+(256 if mode in('abx','aby')else 1))


def protected(at):
    return at<0x2000 and(at&0x7ff in range(3,11)or at&0x7ff in range(0x10,0x16))or at>=0x8000 and at&8191 in PROXY


def qualify(raw,candidate=None):
    assert H(Path(C.__file__).read_bytes())==COMPOSER_SHA
    raw=C.current_parent(raw);image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert raw[C.off(C.BANK,C.SLOW):C.off(C.BANK,C.SLOW)+4]==bytes.fromhex('b517c915')
    audio,protocol=Graph.graph(Native,raw,'heads',29);heads=audio.pop('_heads')
    native_hits=[];native_indirect=[]
    for pc,(op,mn,mode,at)in heads.items():
        if mode in('inx','iny','ind'):native_indirect.append((pc,mn,mode,at))
        if mn in WRITES and mode!='acc'and any(protected(v)for v in domain(mode,at)):
            native_hits.append((pc,mn,mode,at))
    assert not native_hits and not native_indirect
    program,imported=Extent.reconstruct(raw);instructions=program['instructions'];symbols=program['symbols']
    roots=(symbols['WfAudioRead4'],symbols['WfAudioRead7']);assert roots==(0xa6a2,0xa6a9)
    low,high=0xa6a2,0xa6ee
    writer_hits=[];entries=[];indirect=[]
    for q in instructions:
        pc,mn,mode,at=(q[k]for k in('pc','op','mode','operand'))
        if mn in WRITES and mode!='acc'and any(protected(v)for v in domain(mode,at)):
            writer_hits.append((pc,mn,mode,at))
        if mode in('inx','iny','ind'):indirect.append((pc,mn,mode,at))
        if mn in('JSR','JMP')or mode=='rel':
            if low<=at<high and not low<=pc<high:
                assert mn=='JSR'and at in roots,q
                entries.append((pc,at))
    assert writer_hits==[(0xa6c1,'STA','zpg',3),(0xa6c8,'STA','zpg',4),
        (0xa6d3,'STA','zpg',3),(0xa6da,'STA','zpg',4),
        (0xa6e2,'STA','zpg',4),(0xa6e5,'STA','zpg',3)]
    assert indirect==[(0xa40c,'JMP','ind',0xbfae),(0xa6dc,'LDA','iny',3)]
    code=program['images']['AUDIO']
    assert code[0x6a2:0x6b4]==bytes.fromhex('088a48a204d005088a48a207a50348a50448')
    assert code[0x6dc:0x6ee]==bytes.fromhex('b1038db0bf68850468850368aa28adb0bf60')
    helper=[q for q in instructions if low<=q['pc']<high]
    assert not any(q['op']in('JSR','RTI','BRK')for q in helper)
    assert [q['pc']for q in helper if q['op']=='RTS']==[0xa6ed]
    assert not any(low<=at<high for at in imported['command_dispatch_targets'])
    extent=Extent.qualify(raw)
    assert extent['high_branch_all_baseptr_and_Y_bound']==[0xa6ac,0xbfaa]
    assert extent['actual_mapped_read_range'][1]<0xbfa7
    # Retain every original wrapper-source assertion and add only a field
    # domain check to its existing resolved-store census.
    tree=ast.parse(Path(Imported.__file__).read_text())
    node=next(q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='native_source_domains')
    assignment=next(q for q in ast.walk(node)if isinstance(q,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='dom'for t in q.targets))
    loop=next(q for q in ast.walk(node)if isinstance(q,ast.For)and assignment in q.body)
    loop.body.insert(loop.body.index(assignment)+1,ast.parse('if any(proxy_protected(v) for v in dom): proxy_hits.append((f,ln,expr,at))').body[0])
    derived=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    namespace=dict(vars(Imported),proxy_protected=protected,proxy_hits=[])
    exec(compile(derived,str(Path(__file__).resolve())+'::wrapper_protected_fields','exec'),namespace)
    wrappers=namespace['native_source_domains']()
    wrapper_hits=namespace['proxy_hits']
    assert all(f=='src/remaining_audio.s'and at in(3,4)for f,ln,expr,at in wrapper_hits),wrapper_hits
    remaining=(ROOT/'src/remaining_audio.s').read_text()
    assert 'jsr RemainingAudioSupported\n  jcc Done' in remaining
    assert 'lda R0\n  pha\n  lda R1\n  pha' in remaining
    assert '::RemainingAudioFrameReady:\n  pla\n  sta R1\n  pla\n  sta R0' in remaining
    video,vprotocol=Graph.graph(Video,raw,'seen');vh=video.pop('_heads')
    controller=bytes.fromhex('a9028d1440ad7a078d0120a20186dc8e1640ca8e1640ad17402903c90136ddad16402903c90126dc90ec60')
    at=16+127*8192
    assert raw[at:at+len(controller)]==controller
    controller_entries=[]
    for(bank,pc),(mn,mode,encoded)in vh.items():
        data=bytes.fromhex(encoded)
        if mn in('JSR','JMP')and mode=='abs':
            target=int.from_bytes(data[1:],'little')
        elif mode=='rel':target=(pc+2+(data[1]if data[1]<128 else data[1]-256))&65535
        else:continue
        if 0xe000<=target<0xe02a and not 0xe000<=pc<0xe02a:
            assert mn=='JSR'and target==0xe000,(bank,pc,mn,target)
            controller_entries.append((bank,pc,target))
    video_hits=[]
    for(bank,pc),(mn,mode,encoded)in vh.items():
        if mn not in WRITES or mode=='acc':continue
        data=bytes.fromhex(encoded);at=int.from_bytes(data[1:],'little')
        ds=domain(mode,at)
        if(bank,pc)==(127,0xe01d):
            assert mn=='ROL'and mode=='zpx'and at==0xdd
            # Sole normal controller entry starts LDX1, DEX before the
            # loop. Its loop neither changes X nor calls another routine.
            ds=(0xdd,)
        if any(v<0x2000 and(3<=v&0x7ff<=10 or 0x10<=v&0x7ff<=0x15)for v in ds):
            video_hits.append((bank,pc,mn,mode,at))
    assert not video_hits,video_hits
    assert video['mapper_owned_video_windows']['temporaryC']==[70,93,116,117]
    assert video['mapper_owned_video_windows']['publisherA']==62
    irq=raw[16+126*8192:16+126*8192+68]
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    source=(ROOT/'src/reset.s').read_text().split('.proc IrqScrollSplit',1)[1].split('.else',1)[0]
    assert 'bit R0' in source and source.index('bit R0')<source.index('  txa')<source.index('  rti')
    paths=(__file__,C.__file__,Graph.__file__,Native.__file__,Video.__file__,Imported.__file__,Extent.__file__,
        ROOT/'tools/reference/wwf_audio_virtual_read_v2.s',ROOT/'tools/reference/wwf_native_proxy_lab_v1.s',ROOT/'src/reset.s')
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=COMPOSER_SHA,
        native_audio=audio,native_audio_derived_graph_AST_SHA256=protocol,
        imported_driver=imported,balanced_R0_R1_helpers=dict(roots=list(roots),external_direct_calls=len(entries),
            entry_heads=entries,sole_return=0xa6ed,temporary_and_restoration_writers=writer_hits,
            R0_R1_saved_before_all_four_temporary_stores_and_restored_in_reverse_order=True,
            no_other_R0_R7_or_EnemyFlag_or_proxy_field_store=True),
        imported_stream_extent=extent,wrapper_source=wrappers,
        broad_wrapper_source_R0_R1_hits=wrapper_hits,
        broad_wrapper_source_scope='RemainingAudioTick has a separate supported-owner gate and balanced R0/R1 frame. These broad source hits are not silently treated as absent. Actual selected29 native begin/finish graph has no such reached writes.',
        wrapper_derived_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        normal_video=video,video_derived_graph_AST_SHA256=vprotocol,
        controller_index_bound=dict(PC=0xe01d,X=0,actual_address=0xdd,
            entrypoints=controller_entries,code=controller.hex(),
            scope='Only exact ROLDD,X site: full native controller entry and loop bound; every other indexed writer retains all256 values'),
        IRQ=dict(bytes=68,SHA256=H(irq),R0_read='BIT for native delay only; hardware RTI restores P; no scratch/flag/proxy store'),
        unchanged_tail_first_bytes='b517c915',
        contract='The four existing proxy publications remain Arg=entryX,Result=0,Valid=0,HitKind=0. Occupied full12B saved frame and ReturnC stay intact. Empty path returns unchangedAXY and rawP exceptC0 under the existing PHP/PLP representation.',
        scope='Genuine selected29 initialized/complete-world full-cookie/ReadyA7 audio admission, original non-nested AudioUpdate and non-wrapped hardware stack; actual public/raw-entry ownership remains an external proof obligation.',
        excluded_claims=['No arbitrary corrupt audio pointer/command state','No detached foreign-owner raw Snapshot admission','Not the changed-cut CPU ISR matrix','Not a complete callsite/interior-reader census'],
        source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in paths})
