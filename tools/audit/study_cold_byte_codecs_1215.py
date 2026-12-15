"""In-memory byte-token format study for authenticated installed cold packets.

Four 2-bit tokens share a control byte: raw byte, dictionary nibble,
12-bit/3..18-byte match, or extended raw run/19..146-byte match. A dictionary
byte carries two indexed literals, even across control groups. This is a
prototype format, not a production transform or delivery qualification.
"""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import argparse,json,time
import compose_prince_cold_bit_reader_1215 as Prince
import compose_jay_steve_cold_bit_reader_1215 as Jay

H=lambda b:sha256(b).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
INSTALLED='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
W=1<<32


def matches(data,window=4095,maximum=146):
    chains=defaultdict(list);result=[];n=len(data)
    for i in range(n):
        key=data[i:i+3];best=0;distance=0
        if len(key)==3:
            for at in reversed(chains[key][-128:]):
                if i-at>window:break
                size=3
                while size<min(maximum,n-i)and data[at+size]==data[i+size]:size+=1
                if size>best:best,distance=size,i-at
                if best==min(maximum,n-i):break
            chains[key].append(i)
        result.append((best,distance))
    return result


def parse(data,found,dictionary):
    """Exact byte count DP for each control-group/nibble-cache phase.

    Match candidates are bounded to128 nearest occurrences. Thus this is an
    exact parse over that explicit candidate set, not a global codec optimum.
    The small secondary score only selects faster parses at equal byte size.
    """
    indices={v:i for i,v in enumerate(dictionary)};n=len(data)
    costs=[[0]*8 for _ in range(n+1)];choices=[[None]*8 for _ in range(n)]
    for i in range(n-1,-1,-1):
        largest,distance=found[i]
        for phase in range(4):
            flag=1 if phase==0 else 0;following=(phase+1)%4*2
            for parity in range(2):
                state=phase*2+parity;nextstate=following+parity
                best=(flag+1)*W+130+costs[i+1][nextstate];choice=('raw',1,data[i])
                if data[i]in indices:
                    value=(flag+(1 if parity==0 else 0))*W+(153 if parity==0 else 120)+costs[i+1][following+(parity^1)]
                    if value<best:best,choice=value,('dict',1,indices[data[i]])
                for length in range(3,min(18,largest)+1):
                    value=(flag+2)*W+125+96*length+costs[i+length][nextstate]
                    if value<best:best,choice=value,('match',length,distance)
                for length in range(19,largest+1):
                    value=(flag+3)*W+155+96*length+costs[i+length][nextstate]
                    if value<best:best,choice=value,('long',length,distance)
                for length in range(2,min(128,n-i)+1):
                    value=(flag+1+length)*W+60+116*length+costs[i+length][nextstate]
                    if value<best:best,choice=value,('run',length,0)
                costs[i][state]=best;choices[i][state]=choice
    commands=[];i=phase=parity=0
    while i<n:
        command=choices[i][phase*2+parity];commands.append((i,*command))
        i+=command[1];phase=(phase+1)%4
        if command[0]=='dict':parity^=1
    return commands,(costs[0][0]//W)+16


def emit(data,dictionary,commands):
    output=bytearray(dictionary);nibbles=[v for _,kind,length,v in commands if kind=='dict'];nibble=0
    for start in range(0,len(commands),4):
        group=commands[start:start+4]
        codes={'raw':0,'dict':1,'match':2,'run':3,'long':3}
        output.append(sum(codes[kind]<<(2*i)for i,(_,kind,length,value)in enumerate(group)))
        for at,kind,length,value in group:
            if kind=='raw':output.append(value)
            elif kind=='dict':
                if nibble%2==0:output.append(value|((nibbles[nibble+1]if nibble+1<len(nibbles)else 0)<<4))
                nibble+=1
            elif kind=='match':output.extend((value&255,((value>>8)<<4)|(length-3)))
            elif kind=='long':output.extend((0x80+length-19,value&255,value>>8))
            else:output.append(length-1);output.extend(data[at:at+length])
    return bytes(output)


def decode(encoded,size):
    dictionary=encoded[:16];at=16;output=bytearray();cached=None
    def byte():
        nonlocal at
        assert at<len(encoded)
        value=encoded[at];at+=1;return value
    def match(distance,length):
        assert 0<distance<=min(4095,len(output))and len(output)+length<=size
        for _ in range(length):output.append(output[-distance])
    while len(output)<size:
        control=byte()
        for _ in range(4):
            kind=control&3;control>>=2
            if kind==0:output.append(byte())
            elif kind==1:
                if cached is None:
                    value=byte();index=value&15;cached=value>>4
                else:index,cached=cached,None
                output.append(dictionary[index])
            elif kind==2:
                lo,hi=byte(),byte();match(lo+((hi>>4)<<8),(hi&15)+3)
            else:
                extra=byte()
                if extra&128:
                    lo,hi=byte(),byte();match(lo+(hi<<8),(extra&127)+19)
                else:
                    length=extra+1;assert len(output)+length<=size
                    output.extend(byte()for _ in range(length))
            assert len(output)<=size
            if len(output)==size:
                assert control==0 and at==len(encoded)
                return bytes(output)
    raise AssertionError('Empty output not part of typed current streams')


def encode(data,initial,rounds=3):
    data=bytes(data);found=matches(data);dictionary=tuple(initial);seen=set();best=None
    for _ in range(rounds):
        if dictionary in seen:break
        seen.add(dictionary);commands,expected=parse(data,found,dictionary)
        encoded=emit(data,dictionary,commands)
        assert len(encoded)==expected and decode(encoded,len(data))==data
        counts=Counter(kind for at,kind,length,value in commands)
        proof=dict(bytes=len(encoded),commands=dict(counts),tokens=len(commands),control_bytes=(len(commands)+3)//4,
            raw_run_output=sum(length for at,kind,length,value in commands if kind=='run'),
            long_match_output=sum(length for at,kind,length,value in commands if kind=='long'),dictionary=list(dictionary))
        if best is None or len(encoded)<len(best[0]):best=(encoded,proof,commands)
        literals=Counter()
        for at,kind,length,value in commands:
            if kind in('raw','dict','run'):literals.update(data[at:at+length])
        values=[v for v,count in literals.most_common(16)]
        dictionary=tuple(values+[v for v in range(256)if v not in values][:16-len(values)])
    best[1]['dictionary_rounds']=len(seen)
    return best


def run(output):
    raw=ROM.read_bytes();assert H(raw)==INSTALLED,'Exact current delivered parent'
    p=Prince.inspect(raw);j=Jay.inspect(raw)
    result=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,production_edits=False,
        installed_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),rows={},CPU_pending=True,
        format='4x2-bit token groups: byte/dictionary nibble/12-bit shortmatch/extendedrawrun-or-longmatch; dictionary nibble cache persists across groups',
        scope='Compression and Python decode only. No assembled decoder, two-pass transaction, interrupts, native or delivery qualification yet.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['cold_byte_group_size_1215']=result
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    cases=[(f'Prince{i}',data,packed)for i,(data,packed)in enumerate(zip(p['chunks'],p['packed']))]+[('JaySteve',j['decoded'],j['packed'])]
    for name,data,packed in cases:
        start=time.monotonic();encoded,proof,commands=encode(data,packed[:16])
        proof.update(decoded=len(data),current_packed=len(packed),delta=len(encoded)-len(packed),
            encoded_SHA256=H(encoded),decoded_SHA256=H(data),seconds=round(time.monotonic()-start,3))
        result['rows'][name]=proof;save();print('COLD_BYTE_GROUP',name,proof,flush=True)
    prince=sum(result['rows'][f'Prince{i}']['bytes']for i in range(4))
    result.update(passed=True,Prince=dict(new_stream_bytes=prince,current_stream_bytes=sum(map(len,p['packed'])),budget=len(p['carrier'])-Prince.HEAD,
        spare=len(p['carrier'])-Prince.HEAD-prince,code_prefix_growth_not_yet_budgeted=True),
        JaySteve=dict(new_stream_bytes=result['rows']['JaySteve']['bytes'],current_stream_bytes=len(j['packed']),budget=len(j['carrier'])-len(j['header']),
            spare=len(j['carrier'])-len(j['header'])-result['rows']['JaySteve']['bytes'],code_prefix_growth_not_yet_budgeted=True))
    save();print('COLD_BYTE_GROUP_FINAL',result['Prince'],result['JaySteve'],flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args();run(args.output)
