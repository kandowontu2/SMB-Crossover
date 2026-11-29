"""Lossless dictionary search using the existing Prince17-bit match codec.

For each fixed16-byte dictionary the token parse is exact dynamic programming.
The dictionary search is deterministic and bounded; it does not claim a global
optimum over every possible16-byte dictionary. Decoder and decoded bytes stay
unchanged. No existing packet encoder is modified.
"""
from collections import Counter,defaultdict
from functools import lru_cache
import hashlib


def _matches(data):
    positions=defaultdict(list);result=[]
    for i in range(len(data)):
        best=(0,0)
        for at in reversed(positions[data[i:i+3]]):
            distance=i-at
            if distance>4095:break
            size=0
            while size<18 and i+size<len(data)and data[at+size]==data[i+size]:size+=1
            if size>best[0]:best=(size,distance)
            if size==18:break
        result.append(best);positions[data[i:i+3]].append(i)
    return result


def _parse(data,matches,dictionary):
    lookup=set(dictionary);n=len(data);cost=[0]*(n+1);choice=bytearray([1])*n
    for i in range(n-1,-1,-1):
        value=(6 if data[i]in lookup else 10)+cost[i+1];step=1
        for size in range(3,matches[i][0]+1):
            candidate=17+cost[i+size]
            if candidate<value:value,step=candidate,size
        cost[i]=value;choice[i]=step
    literals=Counter();i=0
    while i<n:
        step=choice[i]
        if step==1:literals[data[i]]+=1
        i+=step
    return cost[0],choice,literals


def _dictionary(counts):
    result=[v for v,n in counts.most_common(16)]
    for v in range(256):
        if len(result)==16:break
        if v not in result:result.append(v)
    return tuple(result)


def _emit(data,matches,dictionary,choice):
    lookup={v:i for i,v in enumerate(dictionary)};bits=[]
    def emit(value,size):bits.extend((value>>bit)&1 for bit in range(size))
    i=0
    while i<len(data):
        size=choice[i]
        if size==1:
            value=data[i];emit(0,1)
            if value in lookup:emit(1,1);emit(lookup[value],4)
            else:emit(0,1);emit(value,8)
        else:
            distance=matches[i][1];emit(1,1);emit(distance&255,8)
            emit(((distance>>8)<<4)|(size-3),8)
        i+=size
    return bytes(dictionary)+bytes(sum(value<<bit for bit,value in enumerate(bits[start:start+8]))for start in range(0,len(bits),8))


@lru_cache(maxsize=8)
def encode_with_proof(data,swaps=0):
    import measure_prince_lzdict_1102_v9 as Previous
    data=bytes(data);matches=_matches(data)
    incumbent=Previous.encode(data);best=(len(incumbent)*8,incumbent,None)
    seeds=[_dictionary(Counter(data)),tuple(incumbent[:16])]
    # Different prefixes can expose literal frequencies hidden by the initial
    # greedy dictionary. Every candidate still parses the whole exact input.
    for split in(1,2,3):seeds.append(_dictionary(Counter(data[split*len(data)//4:(split+1)*len(data)//4])))
    seen=set();attempts=0;dict_attempts=0
    for seed in seeds:
        dictionary=seed
        for _ in range(24):
            key=frozenset(dictionary)
            if key in seen:break
            seen.add(key);dict_attempts+=1
            cost,choice,literals=_parse(data,matches,dictionary);attempts+=1
            encoded=_emit(data,matches,dictionary,choice)
            if (len(encoded),cost)<(len(best[1]),best[0]):best=(cost,encoded,dictionary)
            following=_dictionary(literals)
            if set(following)==set(dictionary):break
            dictionary=following
    for _ in range(swaps):
        dictionary=tuple(best[1][:16]);cost,choice,literals=_parse(data,matches,dictionary)
        outs=sorted(dictionary,key=lambda value:(literals[value],value))[:8]
        ins=[v for v,n in literals.most_common()if v not in dictionary][:16]
        improved=None
        for remove in outs:
            for add in ins:
                candidate=tuple(add if v==remove else v for v in dictionary)
                key=frozenset(candidate)
                if key in seen:continue
                seen.add(key);bits,steps,_=_parse(data,matches,candidate);attempts+=1
                if bits<cost and(improved is None or bits<improved[0]):improved=(bits,steps,candidate)
        if improved is None:break
        bits,steps,dictionary=improved
        encoded=_emit(data,matches,dictionary,steps)
        if (len(encoded),bits)<(len(best[1]),best[0]):best=(bits,encoded,dictionary)
    encoded=best[1]
    assert decode(encoded,len(data))==data
    return encoded,dict(input_bytes=len(data),original_bytes=len(incumbent),optimized_bytes=len(encoded),
        saved_bytes=len(incumbent)-len(encoded),dictionary_trials=dict_attempts,parse_trials=attempts,
        fixed_dictionary_parse_optimal=True,global_dictionary_optimum_claimed=False,
        decoder_unchanged=True,decoded_SHA256=hashlib.sha256(data).hexdigest())


def encode(data):return encode_with_proof(bytes(data))[0]


def decode(packed,size):
    dictionary=packed[:16];bit=0;body=packed[16:];output=bytearray()
    def read(count):
        nonlocal bit
        value=0
        for n in range(count):value|=((body[bit//8]>>(bit%8))&1)<<n;bit+=1
        return value
    while len(output)<size:
        if read(1):
            low,high=read(8),read(8);distance=low+((high>>4)<<8);length=(high&15)+3
            assert 0<distance<=min(4095,len(output))
            for _ in range(length):output.append(output[-distance])
        else:output.append(dictionary[read(4)]if read(1)else read(8))
    assert len(output)==size and(16+(bit+7)//8)==len(packed)
    return bytes(output)
