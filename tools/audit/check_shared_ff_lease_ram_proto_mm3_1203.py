"""Independent actual ProtoMm3 pointer/data roots; no RAM or CPU fixtures.

Reuses the frozen MM3 stream parser AST only after proving the complete
Proto engine code and code-source tokens identical. The physical64 table,
three extra music roots, reachable bytecode and native caller are fresh.
"""
import argparse
import ast
from pathlib import Path
import re
import json

import check_shared_ff_lease_ram_mm3_1203 as Frozen

ROOT=Frozen.ROOT
SOURCE=ROOT/'src/protoman_audio_kernel.inc'
CALLER=ROOT/'src/protoman_native_audio.inc'
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
FROZEN_SHA='59cc8dcfcdf6c17d3dff657b79495617f0098af9615ae49e3193b0355a1adefa'
H=Frozen.H


def parser_protocol():
    """Execute the exact frozen pure stream-graph body with fresh inputs."""
    path=Path(Frozen.__file__);assert H(path.read_bytes())==FROZEN_SHA
    tree=ast.parse(path.read_text())
    qualify=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='qualify')
    first=next(i for i,n in enumerate(qualify.body)if isinstance(n,ast.Assign)
        and isinstance(n.targets[0],ast.Name)and n.targets[0].id=='reads')
    last=next(i for i,n in enumerate(qualify.body[first:],first)if isinstance(n,ast.Assert)
        and ast.unparse(n.test).startswith('music_nodes and sfx_nodes'))
    body=qualify.body[first:last+1]
    digest=H(ast.dump(ast.Module(body=body,type_ignores=[]),include_attributes=False).encode())
    names=('reads','edges','kinds','music_nodes','sfx_nodes','root_rows')
    result=ast.Return(ast.Dict(keys=[ast.Constant(x)for x in names],values=[ast.Name(x,ast.Load())for x in names]))
    fn=ast.FunctionDef(name='parse_streams',args=ast.arguments(posonlyargs=[],
        args=[ast.arg(arg=x)for x in('get','targets','labels','music_cmd')],
        kwonlyargs=[],kw_defaults=[],defaults=[]),body=body+[result],decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    space=dict(Counter=Frozen.Counter,deque=Frozen.deque,PROTECTED=Frozen.PROTECTED)
    exec(compile(module,str(path)+'::frozen_stream_parser','exec'),space)
    lists={}
    for n in qualify.body:
        if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id in('sound_cmd','music_cmd','sfx_cmd'):
            lists[n.targets[0].id]=ast.literal_eval(n.value)
    assert len(lists)==3
    return space['parse_streams'],lists,dict(source_SHA256=FROZEN_SHA,
        reused_function='qualify: reads=set through final music_nodes/sfx_nodes assertion',
        exact_statement_AST_SHA256=digest,statement_count=len(body),new_ROM_inputs=True)


def qualify(raw):
    raw=bytes(raw);assert H(raw)==Frozen.PARENT
    parse,commands,protocol=parser_protocol()
    w=Frozen.Base.Readers.C.Study.T.W;b=w.Symbols.bundle()
    sym=lambda n:w.address(b,'ProtoMm3::'+n)
    get=lambda pc,n:raw[16+64*8192+(pc&8191):16+64*8192+(pc&8191)+n]
    source=SOURCE.read_text();caller=CALLER.read_text()
    assert H(SOURCE.read_bytes())=='beb49da96252117fda9b6e13cae1d33541583885254aa0d33b0199ae3103830c'
    code_end=sym('no_of_track_pointers');assert code_end==0xA9FA
    reference=raw[16+11*8192:16+11*8192+code_end-0xA000]
    current=get(0xA000,code_end-0xA000)
    assert current==reference
    assert get(sym('_read_audio_data'),9)==bytes.fromhex('84c185c2a000b1c160')
    clean=lambda s:'\n'.join(' '.join(line.split(';',1)[0].split())for line in s.splitlines()if line.split(';',1)[0].strip())
    code_source=source.split('\nno_of_track_pointers:',1)[0].replace('PROTO_MM3_AUDIO','MM3_AUDIO').replace('ProtoMm3','Mm3').replace('pm3_','mm3_')
    reference_source=Frozen.GENERATED.read_text().split('\nno_of_track_pointers:',1)[0]
    assert clean(code_source)==clean(reference_source)
    body=source.split('\ntrack_pointers:\n',1)[1].split('\ntrack_pointers_end:',1)[0]
    labels=re.findall(r'^\s*\.DBYT\s+([^;\n]+)',body,re.M);assert len(labels)==64
    targets=[0 if x.strip()=='$0000'else sym(x.strip())for x in labels]
    table=b''.join(p.to_bytes(2,'big')for p in targets)
    assert get(sym('no_of_track_pointers'),1)==b'\x40'
    assert get(sym('track_pointers'),128)==table
    assert labels[:4]==['music_title','music_protoman_whistle','music_ending','music_staff_roll']
    dispatch=[]
    for start,end,key in(('_is_sound_cmd','_init_audio','sound_cmd'),
      ('_music_cmd','_cmd_triplet_note_set','music_cmd'),('_sfx_cmd','_sfx_cmd_done','sfx_cmd')):
        names=commands[key];pointers=[sym(n)for n in names]
        at=sym(end)-len(pointers)*2;data=b''.join(p.to_bytes(2,'little')for p in pointers)
        assert get(at,len(data))==data and sym('_read_audio_data')not in pointers
        dispatch.append(dict(name=start,PC=at,pointers=pointers,SHA256=H(data)))
    graph=parse(get,targets,labels,commands['music_cmd'])
    reads=graph['reads'];edges=graph['edges']
    assert all(at>=0xA000 and at<0xC000 for at in reads)
    actual=[]
    for pc in range(0xA000,code_end-2):
        q=get(pc,3)
        if q[0]in(0x20,0x4C)and int.from_bytes(q[1:],'little')==sym('_read_audio_data'):
            actual.append((pc,q[0]))
    assert actual==[(0xA0FD,0x20),(0xA16A,0x20),(0xA17A,0x20),(0xA367,0x4C),(0xA57F,0x4C)]
    # Own caller, not the old C12 wrapper or a same-address inference.
    at=w.location(b,'ProtoNativeAudioUpdate');code=raw[at:at+1740]
    assert (at-16)//8192==65
    assert H(code)=='d18a1fdc67abfe7cdf61e76d96ab8de17b14a7fdda3314d7c59103f7d7df510e'
    assert code[0xD45A-0xD368:0xD45A-0xD368+5]==bytes.fromhex('a9c08d1551')
    at=w.location(b,'ProtoNativeAudioUpdate::ProtoTracks');songs=raw[at:at+11]
    assert songs==bytes.fromhex('01020303020303010201f0')
    assert 'BankPRGA #.bank(ProtoMm3::_nmi_audio_processing)'in caller
    assert 'lda ProtoTracks,x\n    jsr ::Mm3::_nmi_audio_track_queue'in caller
    assert 'lda #$f0\n    jsr ::Mm3::_nmi_audio_track_queue'in caller
    assert 'lda Effects3-1,y\n  jsr ::Mm3::_nmi_audio_track_queue'in caller
    assert 'sbc #1\n    jsr ::Mm3::_nmi_audio_track_queue'in caller
    assert 'sta Mm3AudioZp,x'in caller and 'sta Mm3AudioRam,x'in caller
    assert 'lda Mm3AudioZp+I\n  sta $c0+I'in caller
    assert 'ora Mm3AudioRam+$50,x'in caller # Reads completed channels, no pointer injection.
    intervals=[]
    for p in sorted(reads):
        if intervals and p==intervals[-1][1]:intervals[-1][1]+=1
        else:intervals.append([p,p+1])
    paths=[Path(__file__),Path(Frozen.__file__),Path(Frozen.Base.__file__),SOURCE,CALLER,
      Frozen.GENERATED,ROOT/'audio/megaman3/imported.s',ROOT/'src/megaman_audio.s',
      ROOT/'src/sound_test.s',ROOT/'src/guest_audio.s',ROOT/'src/characters.s',Path(w.Symbols.__file__)]
    return dict(passed=True,source_CPU_only=True,CPU_cases=0,input_SHA256=H(raw),
      physical_bank=64,helper_PC=0xA03A,indirect_read_PC=0xA040,
      initialized_pointer_domain_closed=True,protected_addresses=Frozen.PROTECTED,native_07EE_EF_F0_reads=0,
      current_native_bank_SHA256=H(get(0xA000,8192)),symbol_table_text_SHA256=H(b['raw']),
      exact_engine_bridge=dict(bytes=len(current),half_open=[0xA000,code_end],
        current_SHA256=H(current),physical11_code_byte_identical=True,
        normalized_own_code_source_token_SHA256=H(clean(code_source).encode()),
        own_code_source_tokens_exact=True,data_NOT_inherited_from_physical11=True),
      reused_parser_protocol=protocol,actual_own_command_tables=dispatch,
      actual_own_track_table=dict(PC=sym('track_pointers'),count=64,bytes=table.hex(),roots=graph['root_rows']),
      actual_private_helper_callers=actual,
      actual_native_caller=dict(bank=65,PC=0xD368,bytes=len(code),SHA256=H(code),
        A_map_literal_PC=0xD45A,A_tag=0xC0,ProtoTracks_PC=w.address(b,'ProtoNativeAudioUpdate::ProtoTracks'),
        ProtoTracks_bytes=songs.hex(),
        initialization='On every new song/start, genuine Proto update clears the complete Mm3AudioRam and saved ZP slabs before queueing initF0 then ProtoTracks. Saved native ZP is restored after the update; pause uses the same no-pointer-injection channel initializer.'),
      music_nodes=len(graph['music_nodes']),SFX_nodes=len(graph['sfx_nodes']),
      unique_read_addresses=len(reads),pointer_range=[min(reads),max(reads)],
      read_address_half_open_intervals=intervals,node_kinds=dict(graph['kinds']),
      graph_SHA256=H(json.dumps(sorted(edges),separators=(',',':')).encode()),control_flow_edges=len(edges),
      queue_domain='All256 A requests have the same proven current byte-identical queue semantics:0..EF reduce modulo64, F0..FF are mask7 sound commands. SoundTest, Effects3, SsAudioRequest and ProtoTracks provide a byte command, never an address.',
      induction='The fresh physical64 graph includes its title/whistle/ending/staff-roll header channels, every authored loop/break/jump and consumed argument, all SFX masks/loops/repeats and END lookahead. All pointer increments/skips/targets remainA000..BFFF; zeros disable channels. Engine equality proves the parser grammar applies, not equality of the different data.',
      scope='Initialized genuine Proto queue/processing/pause callers under existing nonnested audio ownership and saved-state ABI. Arbitrary helper AY calls, corrupted pointer slabs, nested overlapping drivers, and raw private/interior entry are excluded. This closes this actual physical64 read domain, not every unresolved global allocation consumer.',
      global_07EE_allocation_qualified=False,RAM_reserved=False,ROM_edits=False,
      source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);a=p.parse_args()
    result=qualify(Frozen.Base.ROM.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=result['passed'],source_SHA256=H(Path(__file__).read_bytes()),
      receipt_SHA256=H(a.output.read_bytes()),music_nodes=result['music_nodes'],SFX_nodes=result['SFX_nodes'],
      unique_read_addresses=result['unique_read_addresses'],range=result['pointer_range']),separators=(',',':')),flush=True)
