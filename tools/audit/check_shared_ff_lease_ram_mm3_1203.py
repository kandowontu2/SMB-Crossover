"""Initialized MM3 _read_audio_data pointer closure, source/data only.

The input AY is not assumed to be ROM. It is derived from all64 actual track
roots, their authored music/SFX control flow, and the five private callsites.
No CPU matrix, RAM allocation, cartridge edit or extracted tree is produced.
"""
import argparse
from collections import Counter,deque
from hashlib import sha256
import json
from pathlib import Path
import re

import check_shared_ff_lease_ram_1203 as Base

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'audio/megaman3/imported.s'
GENERATED=ROOT/'build/generated/guest-audio/megaman3.inc'
OUT=ROOT/'build/ff-lease-ram-mm3-source-1203/receipt.json'
PARENT=Base.Lifetime.CURRENT
H=lambda b:sha256(b).hexdigest()
BANK=11
PROTECTED=(0x07EE,0x07EF,0x07F0)


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert H(Path(Base.__file__).read_bytes())=='f194f21ab1198bbca92e91d5319acc549efa9e242a0353efbb90b0dbbfc14f2c'
    w=Base.Readers.C.Study.T.W;bundle=w.Symbols.bundle()
    def sym(name):return w.address(bundle,'Mm3::'+name)
    def get(pc,n):return raw[16+BANK*8192+(pc&8191):16+BANK*8192+(pc&8191)+n]
    source=SOURCE.read_text();generated=GENERATED.read_text()
    assert H(SOURCE.read_bytes())=='6c3d2497607740b8b01ed766919e6fe35adcf756828ac95e1dd083c770a7f1c3'
    # The APU buffering generator does not alter pointer handling or data.
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    import prepare_guest_audio as Prepare
    assert generated==Prepare.megaman3()
    assert sym('_read_audio_data')==0xA03A
    assert get(sym('_read_audio_data'),9)==bytes.fromhex('84c185c2a000b1c160')
    # Pin the complete current native bank in addition to every producer
    # fragment below. Historical function labels alone are not provenance.
    bank_bytes=get(0xA000,8192)
    checks={}
    def exact(name,value):
        pc=sym(name);data=bytes.fromhex(value)
        assert get(pc,len(data))==data,(name,hex(pc),get(pc,len(data)).hex())
        checks[name]=dict(PC=pc,bytes=data.hex(),SHA256=H(data))
    exact('_read_sfx_data','a4d0a5d1e6d0d002e6d14c3aa0')
    exact('_read_music_data','bca869bdac69fea869d003feac694c3aa0')
    exact('_branch_audio_track_queue','c9f090034c85a1cdfaa9900638edfaa9b0f5')
    exact('_read_track_pointers','0aaabcfea9981dfda9f04bbdfda9203aa0')
    exact('_cmd_music_jump','2071a59da869a5c39dac6960')
    exact('_skip_2bytes','a902187da8699da8699003feac6960')
    assert get(sym('no_of_track_pointers'),1)==b'\x40'
    body=source.split('\ntrack_pointers:\n',1)[1].split('\ntrack_pointers_end:',1)[0]
    labels=re.findall(r'^\s*\.DBYT\s+([^;\n]+)',body,re.M)
    assert len(labels)==64
    targets=[0 if x.strip()=='$0000'else sym(x.strip())for x in labels]
    table=b''.join(p.to_bytes(2,'big')for p in targets)
    assert get(sym('track_pointers'),128)==table
    assert sym('track_pointers_end')-sym('track_pointers')==128
    # All256 external A requests: <F0 modulo64; F0..FF select only a
    # sound-command row. SoundTest/queue/SsAudioRequest cannot inject AY.
    requests=[(a,a%64)for a in range(0xF0)]
    assert set(i for _,i in requests)==set(range(64))
    sound_cmd=['_init_audio','_init_sfx_pointers','_init_music_pointers','_pause_music',
               '_play_music','_fade_in','_fade_out','_sfx_pitch_tune']
    music_cmd=['_cmd_triplet_note_set','_cmd_connect_note_set','_cmd_dotted_note_set',
      '_cmd_octave_jump','_cmd_channel_flags','_cmd_tempo','_cmd_note_ads','_cmd_volume',
      '_cmd_instrument','_cmd_octave','_cmd_global_transpose','_cmd_channel_transpose',
      '_cmd_pitch_tune','_cmd_pitch_slide','_cmd_loop_1','_cmd_loop_2','_cmd_loop_3',
      '_cmd_loop_4','_cmd_break_1','_cmd_break_2','_cmd_break_3','_cmd_break_4',
      '_cmd_music_jump','_cmd_music_end','_cmd_duty_cycle']
    sfx_cmd=['_cmd_instrument','_cmd_duty_cycle','_cmd_volume','_cmd_pitch_slide','_cmd_pitch_tune']
    dispatch=[]
    for start,end,names in(('_is_sound_cmd','_init_audio',sound_cmd),
      ('_music_cmd','_cmd_triplet_note_set',music_cmd),('_sfx_cmd','_sfx_cmd_done',sfx_cmd)):
        payload=b''.join(sym(n).to_bytes(2,'little')for n in names)
        at=sym(end)-len(payload)
        assert get(at,len(payload))==payload
        assert sym('_read_audio_data')not in[sym(n)for n in names]
        dispatch.append(dict(owner=start,PC=at,targets=[sym(n)for n in names],SHA256=H(payload)))
    # Actual near helper calls, before the immutable track/instrument tables.
    actual=[]
    for pc in range(0xA000,sym('no_of_track_pointers')-2):
        q=get(pc,3)
        if q[0]in(0x20,0x4C)and int.from_bytes(q[1:],'little')==sym('_read_audio_data'):
            actual.append((pc,q[0]))
    expected=[(0xA0FD,0x20),(0xA16A,0x20),(0xA17A,0x20),
              (sym('_read_sfx_data')+10,0x4C),(sym('_read_music_data')+14,0x4C)]
    assert actual==expected,actual
    # Derive all possible immutable byte reads, not merely a min/max claim
    # about ordinary songs. Both outcomes of finite loop/break state are
    # followed; zero-count SFX loops are unconditionally taken in real code.
    reads=set();edges=set();kinds=Counter();music_nodes=set();sfx_nodes=set()
    def byte(at,role):
        assert 0xA000<=at<0xC000,(role,hex(at),'MM3 initialized pointer escaped ROM view')
        assert all((at&0x7FF)!=(q&0x7FF)or at>=0x2000 for q in PROTECTED)
        reads.add(at);return get(at,1)[0]
    def word(at,role):return(byte(at,role)<<8)|byte(at+1,role)
    music_roots=[];sfx_roots=[];root_rows=[]
    for i,at in enumerate(targets):
        if not at:continue
        marker=byte(at,'track type/priority')
        if marker==0:
            lanes=[word(at+1+2*j,'music header')for j in range(4)]
            for p in lanes:
                if p:assert 0xA000<=p<0xC000;music_roots.append(p)
            root_rows.append(dict(index=i,label=labels[i].strip(),PC=at,kind='music',channels=lanes))
        else:
            sfx_roots.append(at+1)
            root_rows.append(dict(index=i,label=labels[i].strip(),PC=at,kind='SFX',priority=marker))
    queue=deque(music_roots)
    while queue:
        pc=queue.popleft()
        if pc in music_nodes:continue
        music_nodes.add(pc);op=byte(pc,'music byte');nxt=pc+1
        successors=[]
        if op>=0x20:successors=[nxt];kinds['music_note']+=1
        else:
            assert op<len(music_cmd),('uninitialized music command',hex(pc),op)
            kinds['music_cmd_'+str(op)]+=1
            if op>=4:byte(nxt,'music first argument');nxt+=1
            if op==5:byte(nxt,'tempo low');nxt+=1
            if 14<=op<=21:
                target=word(nxt,'music loop/break target');nxt+=2
                assert target
                successors=[target,nxt]
            elif op==22:
                target=word(pc+1,'music jump target');successors=[target]
            elif op==23:
                # Generic >=4 dispatch consumed the following byte before
                # END clears both persistent pointer halves. No next read.
                successors=[];kinds['music_END_lookahead_reads']+=1
            else:successors=[nxt]
        for other in successors:
            assert 0xA000<=other<0xC000,(pc,other)
            edges.add(('music',pc,other));queue.append(other)
    queue=deque(sfx_roots)
    while queue:
        pc=queue.popleft()
        if pc in sfx_nodes:continue
        sfx_nodes.add(pc);flags=byte(pc,'SFX global flags');nxt=pc+1
        kinds['sfx_header']+=1
        if flags&0x80:
            kinds['sfx_end']+=1;continue
        assert flags<=7,('authored SFX global flag bits',hex(pc),flags)
        if flags&1:
            count=byte(nxt,'SFX loop count');nxt+=1
            target=word(nxt,'SFX loop target');nxt+=2
            assert 0xA000<=target<0xC000
            edges.add(('SFX',pc,target));queue.append(target)
            if not(count<<1)&255:
                # ASL count / BEQ loop_z jumps before remaining header args.
                kinds['sfx_unconditional_loop']+=1;continue
        if flags&2:byte(nxt,'SFX ADS');nxt+=1
        if flags&4:byte(nxt,'SFX transpose');nxt+=1
        byte(nxt,'SFX frames');nxt+=1
        channels=byte(nxt,'SFX channel mask');nxt+=1
        assert channels<16
        for channel in(3,2,1,0):
            if not channels&(1<<channel):continue
            command=byte(nxt,'SFX channel commands');nxt+=1
            assert command<32,('authored SFX command mask',hex(nxt-1),command)
            for bit in range(5):
                if command&(1<<bit):byte(nxt,'SFX command parameter');nxt+=1
            byte(nxt,'SFX channel note');nxt+=1
        edges.add(('SFX',pc,nxt));queue.append(nxt)
    assert music_nodes and sfx_nodes and not any(at in PROTECTED for at in reads)
    # All code which can change the persistent pointers is bound explicitly.
    regions=[]
    for left,right in(('_read_track_pointers','_is_sound_cmd'),
      ('_init_audio','_is_sfx'),('_handle_sfx_data','_handle_sfx_channel'),
      ('_set_cmd_loop_pointers','_read_music_data')):
        a,z=sym(left),sym(right);assert a<z
        code=get(a,z-a);regions.append(dict(first=left,last=right,PC=a,bytes=z-a,SHA256=H(code)))
    assert [line.strip()for line in source.splitlines()if line.strip()in(
        'JSR _read_audio_data','JMP _read_audio_data')]==[
        'JSR _read_audio_data']*3+['JMP _read_audio_data']*2
    wrapper=(ROOT/'src/megaman_audio.s').read_text()
    assert 'lda #$f0\n    jsr ::Mm3::_nmi_audio_track_queue'in wrapper
    assert 'lda Effects3-1,y\n  jsr ::Mm3::_nmi_audio_track_queue'in wrapper
    assert 'sbc #1\n    jsr ::Mm3::_nmi_audio_track_queue'in wrapper
    assert 'jsr ::Mm3::_nmi_audio_processing'in wrapper
    assert 'sta Mm3AudioZp,x'in wrapper and 'sta Mm3AudioRam,x'in wrapper
    assert 'lda Mm3AudioZp+I\n  sta $c0+I'in wrapper
    sound=(ROOT/'src/sound_test.s').read_text()
    assert 'sta AreaMusicQueue'in sound and 'sta EventMusicQueue'in sound and 'jsr AudioUpdate'in sound
    assert 'jsr MegaManAudioInit'in sound
    init_at=w.location(bundle,'MegaManAudioInit')
    init=raw[init_at:init_at+19]
    assert init==bytes.fromhex('a900a2009d00699d006ae8d0f7a9ff8da26a60')
    wrapper_at=w.location(bundle,'MegaManAudioNativeUpdate')
    wrapper_bytes=raw[wrapper_at:wrapper_at+1689]
    assert H(wrapper_bytes)=='b8d0f4dec6b995465003253cb83a2db3fa851fcb9bbc57e2884d1aa283e7bc5f'
    map_at=16+12*8192+(0xD454&8191)
    assert raw[map_at:map_at+5]==bytes.fromhex('a98b8d1551')
    # Classify actual pointer mutation statements, not just readers. Array
    # initialization and END write0; subsequent nonzero assignments consume
    # root/loop/jump bytes already checked by the grammar above.
    writes=[]
    for number,line in enumerate(source.splitlines(),1):
        m=re.match(r'^\s*(STA|STX|STY|INC|DEC)\s+(?:z:)?(amusic_(?:lo|hi)(?:\s*\+\s*\$28)?|zsfx_(?:lo|hi))\s*(?:,\s*X)?\s*$',line)
        if m:writes.append((number,m[1],m[2]))
    assert len(writes)==23,writes
    def intervals(values):
        out=[]
        for v in sorted(values):
            if out and v==out[-1][1]:out[-1][1]+=1
            else:out.append([v,v+1])
        return out
    # Informational only: physical64 is a separate driver copy. Identical
    # data bytes allow reuse of this data grammar, not automatic caller proof.
    data_start=sym('no_of_track_pointers');data_end=max(reads)+1
    proto_start=16+64*8192+(data_start&8191)
    same_data=raw[proto_start:proto_start+data_end-data_start]==get(data_start,data_end-data_start)
    paths=[Path(__file__),Path(Base.__file__),Path(Base.Lifetime.__file__),SOURCE,GENERATED,
      ROOT/'tools/prepare_guest_audio.py',ROOT/'tools/reference/import_megaman_audio.py',
      ROOT/'src/megaman_audio.s',ROOT/'src/sound_test.s',ROOT/'src/characters.s',
      ROOT/'src/guest_audio.s',ROOT/'src/protoman_native_audio.inc',ROOT/'src/protoman_audio_kernel.inc',
      Path(w.Symbols.__file__)]
    return dict(passed=True,source_CPU_only=True,CPU_cases=0,input_SHA256=H(raw),
      physical_bank=BANK,helper_PC=sym('_read_audio_data'),indirect_read_PC=0xA040,
      protected_addresses=PROTECTED,initialized_pointer_domain_closed=True,
      helper_bytes=get(sym('_read_audio_data'),9).hex(),current_bank_SHA256=H(bank_bytes),
      symbol_table_text_SHA256=H(bundle['raw']),
      exact_pointer_code_fragments=checks,persistent_pointer_regions=regions,
      actual_private_helper_callers=actual,command_dispatch_tables=dispatch,
      actual_native_initialization=dict(bank=127,PC=w.address(bundle,'MegaManAudioInit'),bytes=init.hex(),
        clears_half_open=[0x6900,0x6B00],CurrentSong_after=255),
      actual_native_wrapper=dict(bank=12,PC=w.address(bundle,'MegaManAudioNativeUpdate'),
        bytes=len(wrapper_bytes),SHA256=H(wrapper_bytes),A_map_literal_PC=0xD454,A_tag=0x8B,
        scope='The genuine C12 source update maps native11 before Driver3 queue/processing; the later MM2 phase uses its separate A bank. Source SoundTest reset calls the same explicit initializer.'),
      source_persistent_pointer_writes=writes,
      actual_track_table=dict(PC=sym('track_pointers'),count=64,bytes=table.hex(),roots=root_rows),
      queue_domain=dict(all256_A_requests_covered=True,regular=[0,239],regular_rule='A mod64',
        sound_commands=[240,255],command_rule='A&7; no AY injection or stream pointer argument',
        SFX_repeat='Stored original odd table-byte index is shifted back to a64-root index; every repeat root is in the same table.'),
      read_address_half_open_intervals=intervals(reads),unique_read_addresses=len(reads),
      music_nodes=len(music_nodes),SFX_nodes=len(sfx_nodes),control_flow_edges=len(edges),
      graph_SHA256=H(json.dumps(sorted(edges),separators=(',',':')).encode()),node_kinds=dict(kinds),
      pointer_range=[min(reads),max(reads)],native_07EE_EF_F0_reads=0,
      induction='Initialization clears persistent music/SFX pointer halves. Nonzero roots come only from the64-row immutable track table. Music headers supply four immutable BE targets; note/command reads advance one, skip2 advances two, and every authored loop/jump target is followed here. END disables both halves after its observed lookahead. SFX roots start after priority, packets consume exact authored mask/args/notes, loop targets remain in the same closed graph; count0 unconditional loops do not fall through. Repeat reselects the same bounded table. No reached pointer arithmetic wraps16bit or reaches a native RAM mirror.',
      source_entry_scope='Genuine initialized queue/processing/pause and source SoundTest/gameplay callers only. Direct fabricated calls to the private ReadAudioData helper with arbitrary AY, corrupted saved audio state/streams, nested overlapping audio drivers, and unvalidated raw code entries are not admitted.',
      SoundTest='Queue bytes can choose any track/command but never provide an address; all256 requests are bounded above, independently of the displayed song/SFX selection.',
      Proto_copy=dict(physical_bank=64,helper_PC=0xA03A,same_data_domain=same_data,
        compared_half_open=[data_start,data_end],caller_closure_claim=False,
        note='Requested theorem is physical11. The separate ProtoMm3 entry and ownership must be bound before using this supplement as an all-copy allocation theorem.'),
      global_07EE_allocation_qualified=False,RAM_reserved=False,ROM_edits=False,
      source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);a=p.parse_args()
    result=qualify(Base.ROM.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=result['passed'],source_SHA256=H(Path(__file__).read_bytes()),
      receipt_SHA256=H(a.output.read_bytes()),music_nodes=result['music_nodes'],SFX_nodes=result['SFX_nodes'],
      unique_read_addresses=result['unique_read_addresses'],range=result['pointer_range'],
      Proto_copy=result['Proto_copy']),separators=(',',':')),flush=True)
