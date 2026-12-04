"""Capacity-only field0 LZ escape; no decoder/ROM/RAM mutation.

The unchanged2 KiB distance and eight-token flags remain. Two-byte copies
encode lengths4..34. Length-field0 consumes a third byte:0 means length3;
32..252 means length35..255. Existing LSR flags select this escape, avoiding
the extra CMP required by the field31 capacity proposal.
"""
from array import array
from collections import defaultdict,deque
import ctypes
import json
import os
from pathlib import Path
import time

import study_music_storage_long_match_1204 as V1

ROOT=V1.ROOT;PARENT=V1.PARENT;H=V1.H;off=V1.off
BASE_SHA='e1fe0a4c4f9b73a1dd057669e48a6069e84e14a2f089ab5df3ef5a8c9326eebb'
OUT=ROOT/'build/music-storage-capacity-next-v2-1204/receipt.json'


def decode(encoded,count):
    out=bytearray();pos=bits=flags=remaining=distance=0
    while len(out)<count:
        if not remaining:
            if not bits:flags=encoded[pos];pos+=1;bits=8
            match=flags&1;flags>>=1;bits-=1
            if not match:out.append(encoded[pos]);pos+=1;continue
            lo,hi=encoded[pos:pos+2];pos+=2
            distance=1+lo+((hi&7)<<8);length=hi>>3
            if length==0:
                length=encoded[pos];pos+=1
                assert length==0 or 32<=length<=252
            remaining=length+3
            assert distance<=min(len(out),2048)and 3<=remaining<=255
        out.append(out[-distance]);remaining-=1
    assert pos==len(encoded)and remaining==0
    return bytes(out)


def repack(data):
    n=len(data);maximum=array('H',[0])*n;distances=array('H',[0])*n
    positions=defaultdict(deque)
    for i in range(n):
        prior=positions[data[i:i+3]]
        while prior and i-prior[0]>2048:prior.popleft()
        limit=min(255,n-i);best=distance=0
        if limit>=3:
            for pos in reversed(prior):
                if best and data[pos:pos+best+1]!=data[i:i+best+1]:continue
                k=max(3,best+1)
                while k<limit and data[pos+k]==data[i+k]:k+=1
                if k>best:best=k;distance=i-pos
                if best==limit:break
        maximum[i]=best;distances[i]=distance;prior.append(i)
    costs=[array('I',[0])*(n+1)for _ in range(8)]
    for i in range(n-1,-1,-1):
        m=maximum[i]
        for phase in range(8):
            f=costs[(phase+1)&7];c=1+f[i+1]
            if m>=4:c=min(c,2+min(f[i+4:i+min(m,34)+1]))
            if m>=3:c=min(c,3+f[i+3])
            if m>=35:c=min(c,3+min(f[i+35:i+m+1]))
            costs[phase][i]=c+(phase==0)
    encoded=bytearray();i=phase=extended=escaped_three=0
    while i<n:
        if not phase:flag_at=len(encoded);encoded.append(0)
        f=costs[(phase+1)&7];m=maximum[i];choice=1;best=1+f[i+1]
        for k in range(3,m+1):
            value=(2 if 4<=k<=34 else 3)+f[i+k]
            if value<=best:choice=k;best=value
        if choice==1:encoded.append(data[i])
        else:
            distance=distances[i]-1;assert 0<=distance<2048
            encoded[flag_at]|=1<<phase
            encoded.extend((distance&255,(((choice-3)if 4<=choice<=34 else 0)<<3)|(distance>>8)))
            if choice==3 or choice>=35:
                encoded.append(choice-3);extended+=1;escaped_three+=choice==3
        i+=choice;phase=(phase+1)&7
    assert len(encoded)==costs[0][0]and decode(encoded,n)==data
    return bytes(encoded),extended,escaped_three


def macro_funding(raw,records):
    """Typed command reachability, not an opcode/padding free-space scan."""
    b=raw[off(38,0xc000):off(38,0xc000)+8192]
    pointers=[x|y<<8 for x,y in zip(b[0x2f4:0x3d2],b[0x3d2:0x4b0])]
    assert len(pointers)==222 and pointers==sorted(set(pointers))and pointers[0]==0xc4b0
    chunks=[b[a&8191:z&8191]for a,z in zip(pointers,pointers[1:]+[0xc858])]
    assert all(q[-1]==31 for q in chunks)
    def calls(data):
        i=0;out=set()
        while i<len(data):
            op=data[i];i+=1
            if op>=32 and op not in(254,255):out.add(op-32)
            elif op<16 or op in(21,29):i+=1
            elif op in(28,31,255):assert i==len(data);break
            else:assert op==254
        assert i==len(data)
        return out
    reached=set()
    for row in records:
        if row['codec']!='legacy':continue
        stream,_=V1.Old.parse(raw,row['old_file_half_open'][0],'legacy')
        reached.update(calls(stream.output))
    todo=list(reached)
    while todo:
        n=todo.pop();assert n<222
        for child in calls(chunks[n]):
            if child not in reached:reached.add(child);todo.append(child)
    unused=[(n+32,pointers[n],len(chunks[n]),chunks[n].hex())for n in range(222)if n not in reached]
    assert len(reached)==221 and unused==[(248,0xc83f,4,'2f00b31f')]
    assert raw[off(38,0xcb71):off(38,0xcb78)]==bytes.fromhex('c974b003186908')
    assert raw[off(38,0xcb5e):off(38,0xcb67)]==bytes.fromhex('8a4a4a4a18690385e2')
    assert raw[off(38,0xcb1d):off(38,0xcb26)]==bytes.fromhex('85e9a6eaa4eb090060')
    return dict(typed_legacy_macro_records=222,transitively_reachable=221,
        sole_unreached_macro=dict(id=248,physical_bank=38,CPU=['C83F','C843'],bytes=4,data='2f00b31f'),
        unused_macro_reason='Actual66 top-level streams and recursive typed macro call graph never select248. Exactdecoded tokens retain this graph.',
        candidate_arithmetic_funder=dict(physical_bank=38,PC='CB75',bytes='18',bytes_reclaimed=1,
            predecessor='CMP#74/BCC below-range path already establishes C0 before ADC#8.'),
        total_conditional_source_bytes=5,required_extra_bytes=5,
        code_reflow_and_reader_qualification_pending=True,
        E9_store_preserved=dict(physical_bank=38,PC='CB1D',bytes='85e9'),
        CBC4_KbAudioFamily_is_live_and_preserved=True,
        scope='Funding geometry only. Caller/interior/readers, A/P/SP/IRQ/NMI and actual code reflow remain future gates.')


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    assert H(Path(V1.__file__).read_bytes())==BASE_SHA
    b=raw[off(38,0xc000):off(38,0xc000)+8192];records=[];started=time.monotonic()
    for identity in range(66):
        bank=b[0xfc+identity];pc=b[0x13e+identity]|b[0x180+identity]<<8;begin=off(bank,pc)
        kind='ground'if identity==39 else('mask'if bank>=100 else'legacy')
        stream,parsed=V1.Old.parse(raw,begin,kind);data=bytes(stream.output)
        encoded,extended,three=repack(data)
        records.append(dict(id=identity,old_physical_bank=bank,old_CPU=f'{pc:04X}',codec=kind,
            old_file_half_open=[begin,stream.pos],old_bytes=stream.pos-begin,new_bytes=len(encoded),
            saving=stream.pos-begin-len(encoded),decoded_bytes=len(data),escaped_copies=extended,
            escaped_length3_copies=three,old_SHA256=H(raw[begin:stream.pos]),
            encoded_SHA256=H(encoded),decoded_SHA256=H(data),complete_token_roundtrip=True,**parsed))
        if identity%16==15:print('FIELD0_PROGRESS '+json.dumps(dict(records=identity+1,elapsed=round(time.monotonic()-started,2))),flush=True)
    old=sum(r['old_bytes']for r in records);new=sum(r['new_bytes']for r in records)
    assert old==267425 and sum(r['decoded_bytes']for r in records)==1046729
    print('FIELD0_TOTAL '+json.dumps(dict(old=old,new=new,saving=old-new,
        decoded=sum(r['decoded_bytes']for r in records))),flush=True)
    try:geometry=V1.chip_geometry(raw,records)
    except AssertionError as error:
        geometry=dict(capacity_fit=False,lease_granted=False,
            packing_failure=str(error),remaining_external_source_fragments_bytes=None,
            limitation='The unchanged conservative V1 packing heuristic did not place all records. No two-bank capacity claim is made.')
    names=['src/expanded_audio.s','src/expanded_music.inc','src/full_roster_music.inc',
        'smb1base-mmc5-expanded.cfg','docs/qa/music-storage-repack-proposal-1203.json',
        'docs/qa/music-storage-repack-component-1203.json','docs/qa/parodius-music-placement-source-1203.json',
        'docs/qa/chip-dale-original-music-component-1203.json','docs/qa/music-storage-capacity-next-1204.json']
    names +=[f'audio/expanded/playlist-{i:02x}.bin'for i in range(20)]
    names +=[f'audio/full-roster/full-{i:02x}.bin'for i in range(16)]
    paths=[ROOT/name for name in names]+[Path(__file__),Path(V1.__file__),Path(V1.Old.__file__),
        Path(V1.Current.__file__),Path(V1.Current.V3.__file__),Path(V1.Current.Data.__file__)]
    return dict(passed=True,study_only=True,pure_data_model_only=True,source_CPU_only=False,
        runtime_funding_lease_qualified=False,decoder_changed=False,ROM_files=0,Mesen=False,
        parent_SHA256=PARENT,records=records,actual_song_roots=66,
        current_compressed_bytes=old,new_compressed_bytes=new,new_savings=old-new,
        decoded_token_bytes=1046729,all66_roundtrips_exact=True,
        codec=dict(history_bytes=2048,flag_group_tokens=8,distance_range=[1,2048],
            ordinary_match_lengths=[4,34],escape_length_field=0,
            escape_third_byte_values='0 or32..252',escaped_length_formula='third_byte+3',
            escaped_match_lengths='3 or35..255',all_existing66_records_must_recode=True,new_RAM_bytes=0),
        decoder_proposal=dict(current_bank=38,current_PC_half_open=['CB5E','CB67'],
            current_bytes='8a4a4a4a18690385e2',extra_code_bytes=5,
            assembly='TXA; LSR; LSR; LSR; BNE Known; JSR RawByte; Known: CLC; ADC#3; STA e2',
            contract='Existing thirdLSR sets Z for field0 before BNE. Distance e7/e8 already published; RawByte X dead until CopyLz TAX, Y0. Extra byte<=252 keeps ADC#3 carry0 for following SBC(distance+1). Runtime equivalence and branch/reflow checks pending.'),
        conditional_funding=macro_funding(raw,records),chip_geometry=geometry,
        bindings={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths},
        elapsed_seconds=round(time.monotonic()-started,2))


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result=qualify(raw);OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('FIELD0_CAPACITY '+json.dumps(dict(passed=True,saving=result['new_savings'],
        new_bytes=result['new_compressed_bytes'],Chip_two_bank_fit=result['chip_geometry']['capacity_fit'],
        extra_external_bytes=result['chip_geometry']['remaining_external_source_fragments_bytes'],
        receipt=str(OUT.relative_to(ROOT)),SHA256=H(OUT.read_bytes()))),flush=True)


if __name__=='__main__':main()
