"""Relocate Celeste song sequence vectors and pattern pointers into WRAM5."""
import json
from pathlib import Path
from unittest.mock import patch
import component_celeste_native_1212 as C
from component_fast_music_1214 import encode
ROOT=C.ROOT
OUT=ROOT/'build/celeste-pack-1214'
SONGS=(23,25,54,55,56,58,59,9,10,14,32,35)
def pointers(src,base):
    # Split low/high sequence vectors followed by big endian pattern
    # addresses, optional repeat/transpose and big endian sequence jumps.
    fields={(7+i,i) for i in range(7)}
    seen=set()
    for hi,lo in list(sorted(fields)):
        pc=src[base+hi]*256+src[base+lo]
        while pc not in seen:
            assert 0xa000<=pc<0xc000,hex(pc)
            seen.add(pc)
            v=src[pc]
            if v==0x3e:break
            if 0x3e<v<0x80:
                fields.add((pc+1,pc+2))
                pc=src[pc+1]*256+src[pc+2]
                continue
            if 0x20<=v<0x3e:pc+=1
            if src[pc]<128:pc+=1
            assert src[pc]>=128
            fields.add((pc,pc+1))
            pc+=2
    return {(a if a>=0xa000 else base+a,b if b>=0xa000 else base+b) for a,b in fields}

def profiles():
    return {row['song']:row for label in ('census','long') for row in
        json.loads((ROOT/f'docs/qa/celeste-{label}-1214.json').read_bytes())['rows']}

def assemble():
    ref,raw,*_=C.inputs()
    with patch.object(C,'OUT',OUT/'proof.json'):
        core=C.compile_component(ram=0xdd00)
    data=bytearray()
    code=bytearray(core['image'])
    offsets={}
    shift=core['used']-180
    prof=profiles()
    for song in SONGS:
        row=ref['songs'][song]
        base=row['header_PC']
        at=(row['bank_tag']&127)*8192+16
        src=bytes(40960)+raw[at:at+8192]
        spans=prof[song]['score']
        assert spans[0][0]==at-16+base-40960
        end=spans[-1][1]-at+16+40960
        dst=0xa000+len(data)
        delta=dst-base
        fields=pointers(src,base)
        part=bytearray(src[base:end])
        for h,l in fields:
            addr=src[h]*256+src[l]
            assert base<=addr<end and base<=l<end and base<=h<end
            part[h-base]=(addr+delta)>>8
            part[l-base]=(addr+delta)&255
        assert code[shift+song]==row['bank_tag']
        assert code[shift+song+60]+256*code[shift+song+120]==base
        code[shift+song]=5
        code[shift+song+60]=dst&255
        code[shift+song+120]=dst>>8
        offsets[song]=dict(base=base,dst=dst,length=len(part),fields=len(fields))
        data.extend(part)
    assert len(data)<=8192
    return ref,raw,dict(core,image=bytes(code)),bytes(data).ljust(8192,b'\0'),offsets

class Mapped(C.Bus):
    def __getitem__(self,at):
        if 0xa000<=at<0xc000:
            assert self.tags[1]==5
            assert self.low<=at<self.high,(hex(self.pc),hex(at),hex(self.low),hex(self.high))
            return self.score[at-0xa000]
        if 0xdd00<=at<0xdea7:return self.state[at-0xdd00]
        return super().__getitem__(at)
    def __setitem__(self,at,v):
        if 0xdd00<=at<0xdea7:self.state[at-0xdd00]=v&255
        else:super().__setitem__(at,v)

def compare(limit):
    ref,raw,core,score,offsets=assemble()
    prior=profiles()
    s=core['symbols']
    sizes=[len(encode(bank))for bank in (score,core['image'])]
    print(sizes,offsets[35],flush=True)
    rows=[]
    from hashlib import sha256
    for song,d in offsets.items():
        m=Mapped(raw,ref['music_symbols'],core)
        m.state=bytearray(423)
        m.score=score
        m.low=d['dst']
        m.high=m.low+d['length']
        m.tags[2]=6
        C.invoke(m,s['songinit'],254)
        m.state[2:8]=bytes([255,254,255,255,255,255])
        C.invoke(m,s['songinit'],song)
        m.state[s['v_cursong']-0xdd00]=song
        n=min(limit,prior[song]['ticks'])
        digest=sha256()
        samples=set()
        for tick in range(n):
            C.invoke(m,s['m_play'])
            events=[(a,v-128 if a==0x4012 else v) for a,v in m.events]
            digest.update(json.dumps(events,separators=(',',':')).encode())
            samples.update(m.DMC)
        if n==prior[song]['ticks']:
            assert digest.hexdigest()==prior[song]['ordered_events'],song
            assert samples==set(tuple(k[:4]) for k in prior[song]['samples'])
        print(song,n,flush=True)
        rows.append(dict(song=song,ticks=n,hash=digest.hexdigest()))
    return dict(rows=rows,compressed=sizes,relocation=offsets,scope='CPU with source sample banks and idle DMC status. No physical sample placement or guest mixer.')
if __name__=='__main__':
    import sys
    brief='--brief' in sys.argv
    result=compare(256 if brief else 43200)
    if not brief:(OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
