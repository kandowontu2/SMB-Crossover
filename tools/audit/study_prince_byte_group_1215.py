"""Prince byte-group CPU/layout prototype; no production transform or files.

The final state overwrites C100 upward. It therefore uses a raw loop wholly
below C100; the other streams use a temporary helper appended to the old
header, already covered by the unchanged512-byte bootstrap copy.
"""
from pathlib import Path
from hashlib import sha256
from py65.devices.mpu6502 import MPU
from py65.assembler import Assembler
import argparse,json,re
import struct
from unittest.mock import patch
from collections import deque
import study_cold_byte_codecs_1215 as Codec
import study_prince_cold_bit_reader_1215 as Old

H=lambda b:sha256(b).hexdigest()
EXTRA=0xc25d
GET,PUT=0xc0a9,0xc0c8
CURRENT_INSPECT=Codec.Prince.inspect


def assemble(source,origin,fields=None):
    lines=[line.strip()for line in source.splitlines()if line.strip()]
    labels={line[:-1]:origin for line in lines if line.endswith(':')};labels.update(fields or {})
    asm=Assembler(MPU())
    for _ in range(4):
        code=bytearray()
        for line in lines:
            if line.endswith(':'):labels[line[:-1]]=origin+len(code);continue
            line=re.sub(r'\b[A-Za-z_]\w*\b',lambda m:f'${labels[m[0]]:04x}'if m[0]in labels else m[0],line)
            line=re.sub(r'\$([0-9a-fA-F]+)\+(\d+)',lambda m:f'${int(m[1],16)+int(m[2]):04x}',line)
            line=re.sub(r'#(\d+)\b',lambda m:f'#${int(m[1]):02x}',line)
            code.extend(asm.assemble(line,pc=origin+len(code)))
    return bytes(code),labels


def program(extra_origin=EXTRA):
    fields=dict(GetByte=GET,PutByte=PUT,Remaining=0xc0ec,BitsLeft=0xc0e6,Flags=0xc0e7,
        Value=0xc0e8,OffsetLow=0xc0e9,OffsetHigh=0xc0ea,MatchLeft=0xc0eb,Dict=0xc0ee,Token=0xc013)
    extra='''
ShortMatch:
jsr GetByte
sta OffsetLow
jsr GetByte
pha
and #15
clc
adc #3
sta MatchLeft
pla
lsr a
lsr a
lsr a
lsr a
sta OffsetHigh
jmp Setup
LongMatch:
jsr GetByte
sta OffsetLow
jsr GetByte
sta OffsetHigh
Setup:
lda $03
sec
sbc OffsetLow
sta Back+1
lda $04
sbc OffsetHigh
sta Back+2
Copy:
Back:
lda $ffff
jsr PutByte
inc Back+1
bne Next
inc Back+2
Next:
dec MatchLeft
bne Copy
jmp Token
'''
    ext,labels=assemble(extra,extra_origin,fields)
    main='''
Entry:
ldx #240
Dictionary:
jsr GetByte
sta $bffe,x
inx
bne Dictionary
lda #0
sta BitsLeft
sta Value
Token:
lda Remaining
ora Remaining+1
beq Done
Control:
lda BitsLeft
bne HaveControl
jsr GetByte
sta Flags
lda #4
sta BitsLeft
HaveControl:
dec BitsLeft
lsr Flags
bcs Odd
lsr Flags
bcs Match
jsr GetByte
jsr PutByte
BackToToken:
bcs Token
Odd:
lsr Flags
bcs Extended
lda Value
bmi Cached
jsr GetByte
pha
lsr a
lsr a
lsr a
lsr a
ora #128
sta Value
pla
and #15
tax
jmp Lookup
Cached:
and #15
tax
lda #0
sta Value
Lookup:
lda Dict,x
jsr PutByte
bcs Token
RawEntry:
jsr GetByte
jsr PutByte
lda Remaining
ora Remaining+1
bne RawEntry
Done:
ldx #0
clv
rts
Match:
jmp ShortMatch
Extended:
jsr GetByte
cmp #128
bcs Long
clc
adc #1
sta MatchLeft
RawRun:
jsr GetByte
jsr PutByte
dec MatchLeft
bne RawRun
beq BackToToken
Long:
and #127
clc
adc #19
sta MatchLeft
jmp LongMatch
'''
    code,names=assemble(main,0xc000,dict(fields,**labels))
    assert names['Token']==fields['Token']
    assert len(code)<=0xa9,('First fixed decoder region',len(code),169)
    wrap=(extra_origin+len(ext)+15)&~15
    assert wrap<=0xc300 and extra_origin+len(ext)<=0xc300
    return dict(main=code,extra=ext,extra_origin=extra_origin,labels=dict(labels,**names),wrap=wrap,
        main_source=main,extra_source=extra)


def run(current,prog,data,packed,raw=False,status=0x24,source=0x8000):
    memory=[0]*65536;memory[0xc000:0xc0fe]=current
    memory[0xc000:0xc000+len(prog['main'])]=prog['main']
    memory[prog['extra_origin']:prog['extra_origin']+len(prog['extra'])]=prog['extra']
    # Keep the current public source-SMC and per-byte store/readback routine.
    at=source
    for value in packed:
        memory[at]=value;at+=1
        if at==0xdc00:at=prog['wrap']
    memory[GET+1:GET+3]=source.to_bytes(2,'little')
    assert bytes(memory[0xc0bc:0xc0c1])==bytes.fromhex('a9808daac0')
    memory[0xc0bd]=prog['wrap']&255
    memory[0xc0ec:0xc0ee]=len(data).to_bytes(2,'little')
    memory[3:5]=(0x2000).to_bytes(2,'little')
    cpu=MPU(memory=memory,pc=prog['labels']['RawEntry']if raw else 0xc000);cpu.sp=0xd7;cpu.p=status;cpu.y=0
    cpu.stPushWord(0x5aff);minimum=cpu.sp
    for steps in range(4000000):
        if cpu.pc==0x5b00:break
        minimum=min(minimum,cpu.sp);assert memory[cpu.pc],('Byte-group BRK',hex(cpu.pc),cpu.sp)
        cpu.step()
    else:raise AssertionError('Byte-group decoder bound')
    assert cpu.sp==0xd7 and bytes(memory[0x2000:0x2000+len(data)])==data
    assert int.from_bytes(bytes(memory[GET+1:GET+3]),'little')==at
    return dict(cycles=cpu.processorCycles,instructions=steps,minimum_SP=minimum,
        AXYP_SP=[cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp],input_consumed=len(packed),decoded_SHA256=H(data))


def prototype(raw):
    """Hypothetical owned-packet image for CPU measurement, never an installer.

    Existing three-byte cache prefix plus the normal13-byte digest is retained.
    Production prefix/validator and cold execution-range review is separate.
    """
    before=CURRENT_INSPECT(raw);p=program();encoded=[]
    for i,(data,old)in enumerate(zip(before['chunks'],before['packed'])):
        encoded.append(data if i==2 else Codec.encode(data,old[:16])[0])
    header=bytearray(before['header_bytes']);header.extend(p['extra'])
    at=Codec.Prince.DECODER
    header[at:at+169]=p['main'].ljust(169,b'\xea')
    assert header[at+0xbc:at+0xc1]==bytes.fromhex('a9808daac0')
    header[at+0xbd]=p['wrap']&255
    worker=Codec.Prince.Packet.WORKER
    old=bytes.fromhex('a9808503a9c28504');assert header[worker:worker+272].count(old)==1
    pos=header.index(old,worker,worker+272);header[pos+1]=p['wrap']&255
    old=bytes.fromhex('4c00c0');assert header[worker:worker+272].count(old)==1
    pos=header.index(old,worker,worker+272);header[pos+1:pos+3]=p['labels']['RawEntry'].to_bytes(2,'little')
    rows=[list(r)for r in before['rows']]
    for i in range(4):rows[i][2]=len(encoded[i])
    rows[1][0]=0xe100-len(encoded[1]);rows[3][0]=p['wrap']
    struct.pack_into('<16H',header,Codec.Prince.CONFIG,*(v for row in rows for v in row))
    header[before['tail']+8:before['tail']+11]=Codec.Prince.Packet.cursor(len(header))
    payload=bytes(header)+b''.join(encoded[i]for i in Codec.Prince.ORDER)
    assert len(payload)<=len(before['carrier'])
    assert EXTRA==0xc100+Codec.Prince.HEAD-worker and len(header)<=worker+512
    cookie=Codec.Prince.Packet.Packet.cookie(before['chunks'],payload)
    image=bytearray(raw);image[Codec.Prince.COOKIE:Codec.Prince.COOKIE+16]=cookie
    payload=payload.ljust(len(before['carrier']),b'\xff')
    for index,page in enumerate(Codec.Prince.PAGES):
        at=Codec.Prince.CHR+page*1024;image[at:at+1024]=payload[index*1024:(index+1)*1024]
    return bytes(image),dict(program=p,header=bytes(header),encoded=tuple(encoded),chunks=before['chunks'],
        rows=tuple(map(tuple,rows)),cookie=cookie,used=len(header)+sum(map(len,encoded)))


def inspect_packet(raw):
    data=Codec.Prince.Packet.carrier(raw);p=program()
    if data[Codec.Prince.DECODER:Codec.Prince.DECODER+len(p['main'])]!=p['main']:return CURRENT_INSPECT(raw)
    head=Codec.Prince.HEAD+len(p['extra']);rows=tuple(struct.iter_unpack('<4H',data[Codec.Prince.CONFIG:Codec.Prince.TABLE]))
    assert data[Codec.Prince.HEAD:head]==p['extra']
    packed=[None]*4;at=head
    for i in Codec.Prince.ORDER:packed[i]=data[at:at+rows[i][2]];at+=rows[i][2]
    chunks=tuple(packed[i]if i==2 else Codec.decode(packed[i],rows[i][3])for i in range(4))
    assert all(len(chunk)==row[3]for chunk,row in zip(chunks,rows))
    cookie=Codec.Prince.Packet.Packet.cookie(chunks,data[:at]);assert raw[Codec.Prince.COOKIE:Codec.Prince.COOKIE+16]==cookie
    assert data[at:]==b'\xff'*(len(data)-at)
    return dict(header_bytes=data[:head],rows=rows,packed=tuple(packed),chunks=chunks,cookie=cookie,
        used=at,compact=True,decoder=data[Codec.Prince.DECODER:Codec.Prince.DECODER+254],
        carrier=data,order=Codec.Prince.ORDER,code=272,tail=Codec.Prince.HEAD-77,prototype=True)


def whole(output):
    import qualify_prince_cold_bit_reader_1215 as Current
    raw=Codec.ROM.read_bytes();assert H(raw)==Codec.INSTALLED
    image,info=prototype(raw);new_cookie=info['cookie'];p=info['program'];T,N=Current.T,Current.N
    old_inspect=inspect_packet(raw);new_inspect=inspect_packet(image)
    assert old_inspect['chunks']==new_inspect['chunks']
    trackers=[]
    class Transport(Current.Transport):
        def __init__(self,*args):
            super().__init__(*args);self.last=deque(maxlen=48);trackers.append(self)
        def decoder(self,c):
            m=c.memory;index=Codec.Prince.ORDER[len(self.completed)];start,dst,count,size=self.rows[index]
            wrap=p['wrap']if self.cookie==new_cookie else 0xc280
            direct=min(count,0xdc00-start);addresses=list(range(start,start+direct))+list(range(wrap,wrap+count-direct))
            assert len(addresses)==count==len(set(addresses))
            assert bytes(m[k]for k in addresses)==self.packed[index],('Complete independently reread packed input',index)
            assert m.rawtags[1]==(1 if index==3 else 3)and N.get(m,'CurrentBank')==m.rawtags[1]
            assert c.p&4 and N.get(m,'NmiDisable')&128 and N.get(m,'DisableScreenFlag')
            assert not N.get(m,'Mirror_PPUMASK')&0x18 and m.ram[2][0x1fe0]==m.ram[3][0x1fe0]==0
            ret=(m[0x100+((c.sp+1)&255)]+256*m[0x100+((c.sp+2)&255)]+1)&65535
            self.active=dict(index=index,dst=dst,size=size,cursor=0,writes=0,addresses=addresses,
                indices={v:i for i,v in enumerate(addresses)},ret=(ret,(c.sp+2)&255),bank=m.rawtags[1])
        def step(self,c):
            if self.cookie==new_cookie:self.last.append((T.point(c),c.sp,c.a,c.x,c.y,c.p))
            if self.cookie==new_cookie and c.pc==p['labels']['RawEntry']and c.memory.rawtags[2]==2 and self.active is None and len(self.completed)==3:
                self.decoder(c)
            return super().step(c)
    models=[];results=[]
    with patch.object(Current.Change,'inspect',inspect_packet),patch.object(Current,'Transport',Transport):
        for label,data in(('installed',raw),('prototype',image)):
            try:m,result=Current.cold(data)
            except Exception:
                last=trackers[-1];active={k:v for k,v in(last.active or {}).items()if k not in('addresses','indices')}
                print('PRINCE_BYTE_GROUP_DIAGNOSTIC',label,last.completed,active,list(last.last),flush=True);raise
            models.append(m);results.append(result)
            print('PRINCE_BYTE_GROUP_WHOLE_ONE',label,result['total_source_CPU_cycles'],flush=True)
    a,b=models
    for bank in(2,3):b.ram[bank][0x1fe0:0x1ff0]=old_inspect['cookie']
    diffs=[(bank,i,x,y)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
    native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not diffs and not native,('Initialized whole state',diffs[:32],native[:32])
    assert(a.rawtags,a.chr_latches,a.vram,a.ppuctrl)==(b.rawtags,b.chr_latches,b.vram,b.ppuctrl)
    result=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,production_edits=False,
        installed_SHA256=H(raw),prototype_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        parent=results[0],prototype=results[1],cycles_saved=results[0]['total_source_CPU_cycles']-results[1]['total_source_CPU_cycles'],
        exact_initialized_native_all8WRAM_PPU_CHR_maps_after_cookie_normalization=True,
        footprint=dict(used=info['used'],capacity=48128,spare=48128-info['used'],helper=[p['extra_origin'],p['extra_origin']+len(p['extra'])],wrap=p['wrap']),
        cookie_prefix_validator_review_pending=True,remaining=['Explicit existing cold execution/staging lifetime review','Coherent format and prefix/validator review','Actual faults/readback rejection/retirement/IRQ/NMI qualification','Root native controls'],
        scope='Actual complete current typed cold worker/constructor CPU comparison in memory, no injected interrupts. Input payload/source-cursor I/O changes with format; store/readback protocol and per-byte mismatch checks retained. Production/shared bytes untouched.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Prince_byte_group_whole_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('PRINCE_BYTE_GROUP_WHOLE',result['cycles_saved'],flush=True)
    return result


def study(output):
    raw=Codec.ROM.read_bytes();assert H(raw)==Codec.INSTALLED
    packet=Codec.Prince.inspect(raw);p=program();encoded=[];rows=[]
    for i,(data,old)in enumerate(zip(packet['chunks'],packet['packed'])):
        payload=data if i==2 else Codec.encode(data,old[:16])[0]
        encoded.append(payload)
        controls=[]
        for status in(0x20,0x21,0x64,0xe5):
            before=Old.run(packet['decoder'],data,old,status)
            after=run(packet['decoder'],p,data,payload,raw=i==2,status=status)
            assert before['AXYP_SP']==after['AXYP_SP'],('Actual stream decoder ABI',i,status,before,after)
            controls.append(dict(input_P=status,AXYP_SP_exact=True))
        rows.append(dict(stream=i,raw=i==2,parent=before,prototype=after,cycles_saved=before['cycles']-after['cycles']))
        rows[-1]['flags_controls']=controls
    head=Codec.Prince.HEAD+len(p['extra']);used=head+sum(map(len,encoded))
    assert used<=len(packet['carrier']),(used,len(packet['carrier']))
    assert max(map(len,encoded))<=0xdc00-p['wrap']
    result=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,production_edits=False,
        installed_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),rows=rows,
        footprint=dict(main_bytes=len(p['main']),fixed_main_capacity=169,helper_bytes=len(p['extra']),helper_start=EXTRA,
            helper_end_exclusive=EXTRA+len(p['extra']),staging_wrap=p['wrap'],old_header=Codec.Prince.HEAD,new_header=head,
            packed_bytes=list(map(len,encoded)),packet_used=used,capacity=len(packet['carrier']),spare=len(packet['carrier'])-used),
        isolated_decode_cycles_saved=sum(r['cycles_saved']for r in rows),labels=p['labels'],
        lifetime='Last state takes RawEntry belowC100 and never executes the temporary helper it overwrites. Unchanged bootstrap already copiesC100..C2FF. Runtime source ring must use the new wrap and all Stage rows must honor it.',
        scope='Actual6502 decoder CPU and Python-authenticated data only. Complete worker staging/readback/header/cookie/failure/ISR integration remains pending; no new execution/storage grant inferred.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Prince_byte_group_decoder_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('PRINCE_BYTE_GROUP',json.dumps(result),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--whole',action='store_true');args=p.parse_args()
    (whole if args.whole else study)(args.output)
