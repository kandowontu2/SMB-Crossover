"""Read-only cartridge, in-memory cold decoder timing experiment.

This does not grant a carrier edit or replace the typed cold worker. The
sentinel bit reader keeps every entry, SMC operand and byte extent fixed.
Full cold caller/interrupt and final initialized-state qualification remains
necessary before any cartridge composition.
"""
import argparse,json
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU
from compose_quick_empty_work_1214 import assemble

H=lambda b:sha256(b).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
AT=1048592+617*1024+352


def candidate(raw,inline=False):
    old=raw[AT:AT+254]
    assert old[:18]==bytes.fromhex('a20020a9c09deec0e8e010d0f5a9008de6c0')
    before=bytes.fromhex('ade6c0d00b20a9c08de7c0a9088de6c0cee6c04ee7c060')
    assert old[0x92:0xa9]==before
    code,_=assemble('''
lsr $c0e7
bne $c0a8
jsr $c0a9
sec
ror
sta $c0e7
''',0xc092)
    assert len(code)==13
    new=bytearray(old);new[13:18]=bytes.fromhex('a9018de7c0')
    new[0x92:0xa9]=code+b'\xea'*9+b'\x60'
    if inline:
        code,labels=assemble('''
ReadBits:
lsr $c0e7
bne HaveBit
jsr $c0a9
sec
ror
sta $c0e7
HaveBit:
ror $c0e8
dex
bne ReadBits
lda $c0e8
rts
ReadFlag:
ldx #1
jsr ReadBits
asl
rts
''',0xc085)
        assert len(code)==30 and labels['ReadFlag']==0xc09c
        new[0x85:0xa9]=code.ljust(36,b'\xea')
        assert old[0x1a:0x1d]==old[0x1f:0x22]==bytes.fromhex('2092c0')
        new[0x1b]=new[0x20]=0x9c
    assert len(new)==254 and new[0xa9:]==old[0xa9:]
    return old,bytes(new)


def pack(data,backrefs):
    dictionary=bytes(range(16));bits=[]
    def emit(value,count):bits.extend((value>>i)&1 for i in range(count))
    i=0
    while i<len(data):
        n=0
        if backrefs and i:
            while n<18 and i+n<len(data)and data[i+n]==data[i+n-1]:n+=1
        if n>=3:
            emit(1,1);emit(1,8);emit(n-3,8);i+=n
        else:
            v=data[i];emit(0,1);emit(v<16,1);emit(v,4 if v<16 else 8);i+=1
    return dictionary+bytes(sum(v<<b for b,v in enumerate(bits[i:i+8]))for i in range(0,len(bits),8))


def run(code,data,packed,status,source=0x8000):
    memory=[0]*65536;memory[0xc000:0xc0fe]=code
    # Exercise the current native decoder's DC00 -> C280 staged-input wrap.
    addresses=[];at=source
    for value in packed:
        addresses.append(at);memory[at]=value;at+=1
        if at==0xdc00:at=0xc280
    load=0xc0a9;remaining=0xc0ec
    memory[load+1:load+3]=source.to_bytes(2,'little')
    memory[remaining:remaining+2]=len(data).to_bytes(2,'little')
    memory[3:5]=(0x2000).to_bytes(2,'little')
    cpu=MPU(memory=memory,pc=0xc000);cpu.sp=0xd7;cpu.p=status;cpu.y=0
    cpu.stPushWord(0x5aff);minimum=cpu.sp
    for steps in range(4000000):
        if cpu.pc==0x5b00:break
        minimum=min(minimum,cpu.sp)
        assert memory[cpu.pc],('Decoder BRK',hex(cpu.pc))
        cpu.step()
    else:raise AssertionError('Cold decoder bound')
    assert cpu.sp==0xd7 and bytes(memory[0x2000:0x2000+len(data)])==data,('Decode output',len(data),len(packed),status,source,hex(cpu.pc),cpu.sp)
    pointer=int.from_bytes(bytes(memory[load+1:load+3]),'little')
    assert pointer==at,('Encoded source not consumed exactly',hex(pointer),hex(at))
    return dict(cycles=cpu.processorCycles,steps=steps,minimum_SP=minimum,
        output_SHA256=H(bytes(memory[0x2000:0x2000+len(data)])),
        AXYP_SP=[cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp],input_consumed=len(packed))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    raw=ROM.read_bytes();old,new=candidate(raw,inline=True);rows=[]
    # NES decimal mode has no arithmetic effect. The generic MPU is restricted
    # here to real NES arithmetic flags; full native qualification is separate.
    cases=[('dictionary',bytes(i%16 for i in range(4096)),False,0x8000),
        ('raw',bytes(16+(i*73)%240 for i in range(4096)),False,0x8000),
        ('overlapping_distance_one',bytes([7])*8192,True,0x8000),
        ('mixed',bytes((i*31+i//7)%256 for i in range(4096)),False,0x8000),
        ('staged_wrap',bytes(i%16 for i in range(1024)),False,0xdb00)]
    for name,data,refs,source in cases:
        encoded=pack(data,refs)
        for status in(0x20,0x21,0x64,0xe5):
            a=run(old,data,encoded,status,source);b=run(new,data,encoded,status,source)
            assert a['AXYP_SP']==b['AXYP_SP'],(name,status,a,b)
            assert a['output_SHA256']==b['output_SHA256']and b['cycles']<a['cycles']
            rows.append(dict(name=name,status=status,decoded_bytes=len(data),encoded_bytes=len(encoded),
                parent=a,candidate=b,saved_cycles=a['cycles']-b['cycles']))
    import prince_cold_packet_1111 as Packet
    import struct
    pages=(*Packet.PAGES,931,932)
    packet=b''.join(raw[1048592+p*1024:1048592+(p+1)*1024]for p in pages)
    # Current installed compact worker has a446-byte/four-stream envelope. Historical
    #446/450/476 parsers do not describe it; authenticate its actual table and
    #all four decoded streams against the full installed owner cookie.
    config=tuple(struct.iter_unpack('<4H',packet[31706:31738]))
    assert tuple(r[1]for r in config)==(0xa000,0xc800,0xc100,0xa000)
    assert tuple(lo+256*hi for lo,hi in zip(packet[31738:31755],packet[31755:31772],strict=True))==pages[-17:]
    lengths=[r[2]for r in config];head_bytes=31772;used=head_bytes+sum(lengths)
    assert packet[used:]==b'\xff'*(len(packet)-used)
    witnesses=[]
    for order in((0,3,1,2),(0,1,2,3)):
        packed=[None]*4;cursor=head_bytes
        for index in order:packed[index]=packet[cursor:cursor+lengths[index]];cursor+=lengths[index]
        try:chunks=tuple(Packet.decode(data,row[3])for data,row in zip(packed,config,strict=True))
        except AssertionError:continue
        if Packet.cookie(chunks,packet[:used])==raw[Packet.COOKIE:Packet.COOKIE+16]:witnesses.append((packed,chunks))
    assert len(witnesses)==1,'Exactly one complete authenticated current Prince layout required'
    packed,chunks=witnesses[0]
    actual=[]
    for name,data,length,encoded in zip(('runtime','metadata','state','pipe_controls'),chunks,lengths,packed,strict=True):
        assert Packet.decode(encoded,len(data))==data
        a=run(old,data,encoded,0x24);b=run(new,data,encoded,0x24)
        assert a['AXYP_SP']==b['AXYP_SP']and a['output_SHA256']==b['output_SHA256']
        actual.append(dict(name=name,decoded_bytes=len(data),encoded_bytes=length,parent=a,candidate=b,
            encoded_SHA256=H(encoded),saved_cycles=a['cycles']-b['cycles']))
    proof=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,
        cartridge_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        actual_decoder_offset=AT,parent_decoder_SHA256=H(old),candidate_decoder_SHA256=H(new),
        decoder_bytes=254,all_entry_SMC_and_public_worker_operand_addresses_unchanged=True,
        rows=rows,actual_authenticated_Prince_streams=actual,
        scope='Isolated decoder timing including all four authenticated installed Prince streams. Inline flag readers clobber private Value and X, then every genuine successor resets X4/8 and consumes only meaningful Value bits. Complete typed cold worker, finalizer overwrite of private decoder cells, fail-closed readback and all live-state consumers remain unqualified. No cartridge composer or installation.')
    path=args.output/'dispatch.json';aggregate=json.loads(path.read_bytes());aggregate['prince_cold_bit_reader_1215']=proof
    path.write_text(json.dumps(aggregate));print(json.dumps(dict(cases=len(rows),saved_cycles={r['name']:r['saved_cycles']for r in rows},actual_stream_savings={r['name']:r['saved_cycles']for r in actual})),flush=True)


if __name__=='__main__':main()
