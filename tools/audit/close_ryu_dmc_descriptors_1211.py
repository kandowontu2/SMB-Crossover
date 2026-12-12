"""Bounded original NG command-graph/DMC study; no frame replay or host mount."""
from collections import Counter,defaultdict,deque
from pathlib import Path
import argparse
import json
import traceback

import optimize_ryu_original_music_1211 as F

B,ROOT,H=F.B,F.ROOT,F.H
OUT=ROOT/'build/ryu-dmc-closure-1211/receipt.json'
FAST_SHA='a3feeb745a02d074479c0ba5834011cda702ca8f7eb1372b0477be765f95c2fd'
FAST_RECEIPT_SHA='78b8fcef2b95f21d5bd68a0e433fe08d610b613e2eb6c619bcab78fa104282fc'
TARGETS=(0x83cb,0x8568,0x84c3,0x83e6,0x8499,0x84f2,0x8568,0x8568,
    0x83fa,0x8407,0x8431,0x8448,0x8471,0x8500,0x8568,0x850d,
    0x856a,0x8568,0x8568,0x8568,0x8568,0x8568,0x8568,0x8568,
    0x8516,0x851c,0x8525,0x8535,0x8568,0x8568,0x8557,0x84d7)


def graph(raw,tracks):
    byte=lambda at:B.source_byte(raw,at)
    word=lambda at:byte(at)|byte(at+1)<<8
    _,tables=B.cfg(raw);assert tuple(tables[0x8388]['targets'])==TARGETS
    roots=[]
    for track in tracks:
        song=byte(0xbff0+track-1);assert 1<=song<=0x80
        root=word(0x877d+(song-1)*2);at=root;channels=[]
        for _ in range(9):
            channel=byte(at)
            if channel&128:break
            assert 0<=channel<=7
            pointer=word(at+1);assert 0x8044<=pointer<=0xc03f
            channels.append((channel,pointer));at+=3
        else:raise AssertionError(('Root channel bound',track,root))
        roots.append(dict(track=track,root=root,song_code=song,channels=channels,terminator=byte(at)))
    domains=defaultdict(set);todo=deque();command_sites=defaultdict(set);descriptors=defaultdict(set)
    visited=set();edges=0;reads=set();opcodes=Counter();maximum_depth=0
    for row in roots:
        for channel,pointer in row['channels']:todo.append(((pointer,0,()),(row['track'],channel)))
    while todo:
        state,owner=todo.popleft()
        if(state,owner)in visited:continue
        visited.add((state,owner));assert len(visited)<=150000,'Finite command-graph node budget'
        base,y,stack=state;at=(base+y)&65535
        assert 0x8044<=at<=0xc03f,('Command graph escaped original streams',hex(base),y,stack,owner)
        domains[state].add(owner);reads.add(at);op=byte(at);opcodes[op]+=1;maximum_depth=max(maximum_depth,len(stack));assert len(stack)<=8
        def operand(offset):
            address=(base+((y+offset)&255))&65535
            assert 0x8044<=address<=0xc03f,('Command parameter domain',hex(address),hex(at))
            reads.add(address);return byte(address)
        def push(next_state):
            nonlocal edges
            edges+=1;todo.append((next_state,owner))
        if op<0x80:push(((base+((y+1)&255))&65535,0,stack));continue
        if op<0xb0:push((base,(y+1)&255,stack));continue
        if op<0xe0:operand(1);push((base,(y+2)&255,stack));continue
        index=op&31;command_sites[index].add(at)
        if index==31:continue
        if index in(8,9):
            target=operand(1)|operand(2)<<8
            new_stack=stack+(('C',(base+((y+3)&255))&65535),)if index==9 else stack
            push((target,0,new_stack));continue
        if index==10:
            assert stack and stack[-1][0]=='C',('Unmatched software return',hex(at),stack,owner)
            push((stack[-1][1],0,stack[:-1]));continue
        if index==11:
            count=operand(1);target=(base+((y+2)&255))&65535
            push((target,0,stack+(('R',target,count),)));continue
        if index==12:
            assert stack and stack[-1][0]=='R',('Unmatched software repeat',hex(at),stack,owner)
            # The body has already run once. Every count has the same CFG
            # closure; non-one counts also take this exact back edge.
            if stack[-1][2]!=1:push((stack[-1][1],0,stack))
            push((base,(y+1)&255,stack[:-1]));continue
        parameters=0 if index in(13,15,24,25)else 3 if index in(16,26,27)else 1
        values=tuple(operand(i+1)for i in range(parameters))
        if index in(26,27):descriptors[(index,*values)].add((owner[0],owner[1],at))
        push((base,(y+1+parameters)&255,stack))
    configs=[];physical=set();virtual=set()
    for (command,control,start,length),owners in sorted(descriptors.items()):
        first=0xc000+64*start;count=16*length+1;last=first+count
        sample=bytes(byte((first+i)&65535)for i in range(count))
        for i in range(count):
            address=(first+i)&65535;virtual.add(address)
            physical.add(raw[112+(address-0x8000)//4096]*4096+(address&4095))
        configs.append(dict(command=command,command_source_entry=TARGETS[command],control4010=control,address4012=start,
            length4013=length,source_CPU_half_open=[first,last],bytes=count,sample_SHA256=H(sample),
            loop=bool(control&64),IRQ=bool(control&128),sites=sorted({at for track,channel,at in owners}),
            tracks=sorted({track for track,channel,at in owners})))
    return dict(passed=True,tracks=tracks,roots=roots,typed_graph_states=len(domains),states_times_root_channel=len(visited),
        graph_edges=edges,maximum_software_stack_frames=maximum_depth,source_data_half_open=B.D.ranges(reads),
        command_sites={str(k):sorted(v)for k,v in sorted(command_sites.items())},DMC_descriptors=configs,
        sample_physical_half_open=B.D.ranges(physical),sample_CPU_half_open=B.D.ranges(virtual),sample_union_bytes=len(physical),
        closure='Finite command graph, exact original dispatch grammar, jump/call/return and repeat edges. No frame/timer replay. Repeat counts abstracted after first body to exit and applicable back edge.')


def status_fragments(raw,p,descriptors):
    old=B.SourceMemory(raw,0);new=F.Memory(raw,p,0);new.low_bank=p['tags'][0]&127;new.bank=p['tags'][1]
    cases=0;stores=0;expected_splits=Counter();source_reads=Counter();costs=Counter();zero_counterexample=None
    # Three parameter bytes begin one byte after each FA/FB opcode.
    sites=sorted({at+1 for row in descriptors for at in row['sites']});assert sites
    selected=sites[0]
    for command in(0x8525,0x8535):
        for lock in(0,1,15,255):
            inputs=[(status,flags)for status in(0,16)for flags in range(256)]
            inputs += [(status,flags)for status in range(256)for flags in(0,0xff,0x20,0xcf)]
            for status,flags in inputs:
                for m in(old,new):
                    for at in B.STATE:
                        list.__setitem__(m,B.private(at)if m is new else at,0)
                    for at,native in F.ZP.items():list.__setitem__(new,native,0)
                    ptr=F.ZP[0xf4]if m is new else 0xf4
                    list.__setitem__(m,ptr,selected&255);list.__setitem__(m,ptr+1,selected>>8)
                    list.__setitem__(m,B.private(0x6df)if m is new else 0x6df,lock)
                    m.status=status;m.events=[];m.io_reads.clear()
                new[3],new[4]=0xa7,0x76
                a=B.fragment_execute(old,p,command,(0xa7,0x59,0,flags))
                b=B.fragment_execute(new,p,p['symbols'][f'RyP{command:04X}'],(0xa7,0x59,0,flags))
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('DMC source flags',command,lock,status,flags)
                assert old.events==new.events and old.io_reads==new.io_reads
                assert all(old[at]==new[F.ZP[at]]for at in F.ZP)
                assert all(old[at]==new[B.private(at)]for at in range(0x600,0x700))
                assert(new[3],new[4])==(0xa7,0x76)
                allowed=(lock==0 and(command==0x8535 or not(status&16)))
                expected=[(0x4015,15),(0x4010,B.source_byte(raw,selected)),(0x4012,B.source_byte(raw,selected+1)),
                    (0x4013,B.source_byte(raw,selected+2)),(0x4015,31)]if allowed else[]
                assert old.events==expected
                assert old.io_reads[0x4015]==int(command==0x8525 and lock==0)
                expected_splits[(command,allowed)]+=1;source_reads.update(old.io_reads);costs[b.processorCycles]+=1
                cases+=1;stores+=len(old.events)
                if command==0x8525 and lock==0 and status==16 and flags==0x20:
                    zero_counterexample=dict(actual_status16_events=[],fabricated_status0_events=[list(v)for v in expected]if expected else
                        [[0x4015,15],[0x4010,B.source_byte(raw,selected)],[0x4012,B.source_byte(raw,selected+1)],
                         [0x4013,B.source_byte(raw,selected+2)],[0x4015,31]],changes_future_sample_playback=True)
    return dict(passed=True,cases=cases,ordered_APU_stores=stores,all256P_two_status_bit_classes=True,
        all256_actual_status_four_flag_patterns=True,lock_values=[0,1,15,255],source4015_reads=dict(source_reads),
        command_splits={str(k):v for k,v in expected_splits.items()},fast_fragment_cycles=dict(costs),
        exact270_source_state_AXYP_SP_APU_status_consumption=True,borrowed03_04_restored=True,
        status_zero_counterexample=zero_counterexample,physical4015_must_be_read=True,force_command_ignores_status=True)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,owner_granted=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        assert H(Path(F.__file__).read_bytes())==FAST_SHA
        receipt=ROOT/'build/ryu-original-fast-1211/receipt.json';assert H(receipt.read_bytes())==FAST_RECEIPT_SHA
        F.seal();path,raw,plan=B.source();p=F.program()
        tracks=sorted({plan['types'][role]['track']for role in B.ROLES}-{None})
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(F.__file__),Path(B.__file__),receipt,path)}
        q['registered']=graph(raw,tracks);save();print('RYU_REGISTERED_DMC_GRAPH_PASS',flush=True)
        q['all65_original_songs']=graph(raw,list(range(1,raw[6]+1)));save();print('RYU_ALL65_DMC_GRAPH_PASS',flush=True)
        q['status_fragments']=status_fragments(raw,p,q['registered']['DMC_descriptors']);save();print('RYU_DMC_STATUS_PASS',flush=True)
        q['proposal']=dict(sample_source_image_bytes=1024,sample_source_CPU_half_open=[0xfc00,0x10000],
            proposed_E110_half_open=[0xf980,0xfd80],address4012_add_mod256=0xf6,
            actual_family_domain='Every raw SelectedCharacter10 alternate, including Ryu and Thomas; FmAlts does not exclude any.',
            prospective_typed_owner='New F6 tag AND RgAudioCharacter10 AND current raw10 admission, lifecycle phase and source-owned E110 mapping; no actual allocation or hook.',
            old_untyped_status_not_qualified=True,
            outstanding=['Actual mixer masks, guest/native/SFX DMC arbitration and old-owner retirement.',
                'E110 byte ownership/SMB3 samples/code/vectors and all sample-lifetime E publishers.',
                'Acquisition/release/reset/pause/Silence/music-browser/IRQ/NMI host proofs and native timing/audio.'])
        for name,digest in q['bindings'].items():assert H((ROOT/name).read_bytes())==digest
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_DMC_CLOSURE_PASS',flush=True)


if __name__=='__main__':main()
