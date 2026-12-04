"""Isolated authentic SMB3 music component for both Mario/Luigi identities.

Uses the supplied, named original NSFE driver/data. Retains complete ordered
APU events and explicit source-physical DMC tokens; never dropsDMC to fit the
old frame-mask codec. No current mapping/global/ROM/source tree is modified.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct

import port_parodius_ordered_music_1203 as Shared
from mike_parodius_music_probe import Bus

ROOT=Shared.ROOT;H=Shared.H;OUT=Shared.OUT
SOURCE=ROOT/'reference/new-roster-audio/mario3/crossover-named.nsf'
NSFE=ROOT/'reference/crossover2/extracted/binaryData/254_com.explodingRabbit.cross.games.GameSuperMarioBros3_Nsfe.bin'
EXPECTED='4f22166e5baf4db867564b57c3d152dacb85b6365f7bf94cf0883d612e7f915c'
ROLES=dict(normal=9,water=11,underground=12,castle=23,bonus=13,intro=1,star=14,
           die=43,game_over=42,win=38,win_castle=39,hurry=27)


def program():
    source=(ROOT/'src/parodius_music_ordered_1203.s').read_text().replace('Pa23','B323')
    start=source.index('; Genuine Parodius');end=source.index('; X is a validated',start)
    source=source[:start]+source[end:]
    source=source.replace('.export B323HeroStart,B323Start,B323Tick','.export B323Start,B323Tick')
    source=source.replace('.import B323SourceByte,B323ResetDecoder,B323WriteApu',
        '.import B323SourceByte,B323ResetDecoder,B323WriteApu,B323SelectSample')
    source=source.replace(' cmp #$1a\n beq Stop',' cmp #$1b\n beq Sample\n cmp #$1a\n beq Stop')
    source=source.replace('Loop:jsr B323Loop','Sample:jsr B323SourceByte\n jsr B323SelectSample\n jmp Read\nLoop:jsr B323Loop')
    source=source.replace('PA23_MUSIC_CODE','B323_MUSIC_CODE')
    return '; SMB3 original ordered music; Mario/Luigi intentionally share all12 named roles.\n'+source


class SourceBus(Bus):
    def __init__(self,raw,samples):
        self.commands=[];self.samples=samples;self.sample_maps=[]
        super().__init__(raw)
    def __setitem__(self,address,value):
        super().__setitem__(address,value)
        if 0x4000<=address<=0x4017:
            if address==0x4015 and value&16:
                pc=0xc000+self.apu[18]*64;n=self.apu[19]*16+1
                physical=[self.physical((pc+i)&65535)for i in range(n)]
                payload=bytes(self.image[p]for p in physical)
                key=(tuple(self.apu[16:20]),tuple(physical),payload)
                if key not in self.samples:self.samples[key]=len(self.samples)
                token=self.samples[key];assert token<256
                self.commands.append((0x401b,token))
                self.sample_maps.append(tuple(self.maps[4:]))
            self.commands.append((address,value&255))


def encode(frames):
    out=bytearray();i=0
    while i<len(frames):
        if not frames[i]:
            n=1
            while n<128 and i+n<len(frames)and not frames[i+n]:n+=1
            out.append(0x80+n-1);i+=n;continue
        for address,value in frames[i]:
            assert 0x4000<=address<=0x4017 or address==0x401b
            out.extend((address-0x4000,value))
        out.append(0x18);i+=1
    out.append(0x19);return bytes(out)


def decode(data):
    rows=[];row=[];i=0
    while i<len(data):
        tag=data[i];i+=1
        if tag<0x18 or tag==0x1b:row.append((0x4000+tag,data[i]));i+=1
        elif tag==0x18:rows.append(tuple(row));row=[]
        elif tag==0x19:
            assert not row and i==len(data);return rows
        else:
            assert tag>=0x80 and not row;rows.extend([()]*(1+(tag&127)))
    raise AssertionError('Missing loop control')


def track(raw,role,song,label,samples):
    memory=SourceBus(raw,samples);cpu=Shared.NesMPU(memory=memory)
    load,init,play=struct.unpack_from('<HHH',raw,8);assert(load,init,play)==(0x8000,0x9000,0xa000)
    memory.commands=[];initial,init_cycles,_=Shared.call(cpu,init,song-1)
    commands=tuple(memory.commands);seen={};frames=[];events=[];costs=[];first=None
    for tick in range(18001):
        key=Shared.state(memory)
        if key in seen:first=seen[key];break
        seen[key]=tick;memory.commands=[]
        original,cost,_=Shared.call(cpu,play)
        assert tuple((a,v)for a,v in memory.commands if a!=0x401b)==original
        frames.append(tuple(memory.commands));events.append(original);costs.append(cost)
    assert first is not None,(role,'No complete source-state repeat within declared18k bound')
    loop=frames[first:]
    for row,oracle in zip(loop,events[first:]):
        memory.commands=[];got,_,_=Shared.call(cpu,play)
        assert tuple(memory.commands)==row and got==oracle
    assert Shared.state(memory)==key
    intro=list(frames[:first])
    if not intro:intro=[frames[0]];loop=frames[1:]+frames[:1]
    intro[0]=commands+intro[0]
    data=[encode(intro),encode(loop)];packed=[Shared.lz(q)for q in data]
    for raw_stream,z,rows in zip(data,packed,(intro,loop)):
        assert Shared.unlz(z,len(raw_stream))==raw_stream and decode(raw_stream)==rows
    return dict(role=role,one_based_track=song,original_NSFE_label=label,
      source_first_repeat_frame=first,period=len(frames)-first,verified_second_period=True,
      complete_source_state_and_APU_mapping_repeat=True,source_play_calls=len(frames)+len(loop),
      source_init_cycles=init_cycles,source_play_mean_cycles=sum(costs)/len(costs),
      source_play_peak_cycles=max(costs),ordered_APU_stores=sum(map(len,events))+len(initial),
      logical_init_ordered_APU=initial,
      compiled_streams=[dict(kind=k,raw_bytes=len(d),packed_bytes=len(z),data=z.hex(),SHA256=H(z),exact_ordered_APU_and_sample_token_roundtrip=True)
        for k,d,z in zip(('intro','loop'),data,packed)],
      DMC_source_maps_at_enable=sorted(set(memory.sample_maps)),
      source_state_SHA256=H(key))


def sample_rows(samples):
    rows=[]
    for (apu,addresses,payload),index in sorted(samples.items(),key=lambda q:q[1]):
        spans=[]
        for value in addresses:
            if spans and spans[-1][1]==value:spans[-1][1]+=1
            else:spans.append([value,value+1])
        rows.append(dict(index=index,source_APU4010_through4013=apu,source_physical_half_open_spans=spans,
            bytes=len(payload),SHA256=H(payload),data=payload.hex(),
            before_4015_enable_callback_required=True))
    return rows


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--roles',nargs='+',choices=ROLES,default=list(ROLES));p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    raw=SOURCE.read_bytes();assert H(raw)==EXPECTED
    nsfe=NSFE.read_bytes();at=4;chunks={}
    while at<len(nsfe):
        n,kind=struct.unpack_from('<I4s',nsfe,at);chunks[kind]=nsfe[at+8:at+8+n];at+=8+n
    assert raw[128:]==chunks[b'DATA']
    labels=chunks[b'tlbl'].rstrip(b'\0').decode().split('\0')
    # Keep the already completed Parodius object byte-for-byte as a nested
    # immutable stage; never overwrite it with only a new partial soundtrack.
    prior=json.loads(args.output.read_bytes())
    if 'components'not in prior:
        assert prior['passed'] and prior['component_only'] and len(prior['themes'])==3
        result=dict(passed=False,component_only=True,Mesen=False,ROM_files=0,
          components=dict(Parodius=prior,SMB3=dict(passed=False,roles={},samples=[])))
    else:result=prior
    current=result['components']['SMB3'];assert not current.get('roles'),'Fresh source-unit run only; do not silently change sampletoken numbering in a partial rerun.'
    samples={}
    with Shared.Strict.strict_context():
        for role in args.roles:
            row=track(raw,role,ROLES[role],labels[ROLES[role]-1],samples)
            current['roles'][role]=row;current['samples']=sample_rows(samples)
            current.update(passed=set(current['roles'])==set(ROLES),source_NSF_SHA256=EXPECTED,
              source_NSFE_SHA256=H(nsfe),original_driver_data_preserved=True,
              shared_Mario_Luigi_12_role_playlist=ROLES,source_only=True,ROM_files=0,new_RAM_allocations=0,
              emitted_namespace_assembly=program(),
              status='Isolated source component; existing mapping/globals unchanged. Samplecallback/ownedstorage/IRQ/mixer/native/waveform remain unqualified.',
              total_packed_music_bytes=sum(s['packed_bytes']for r in current['roles'].values()for s in r['compiled_streams']),
              bindings={str(p.relative_to(ROOT)):H(p.read_bytes())for p in(Path(__file__),Path(Shared.__file__),SOURCE,NSFE)})
            result['passed']=all(q['passed']for q in result['components'].values())
            args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
            print('SMB3_MUSIC_ROLE '+json.dumps(dict(role=role,track=ROLES[role],label=row['original_NSFE_label'],period=row['period'],packed_bytes=current['total_packed_music_bytes'],receipt_SHA256=H(args.output.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
