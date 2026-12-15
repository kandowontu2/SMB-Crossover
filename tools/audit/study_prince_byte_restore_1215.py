"""Five-stage Prince byte-codec prototype retaining the exact last decoder.

First3 outputs use byte groups. A fifth source row then copies and independently
rereads the installed254B decoder into C000. Original compressed state decodes
last, so it may overwrite the temporary helper without executing it again.
No production composer, source lease, ROM file or delivery qualification.
"""
from pathlib import Path
from hashlib import sha256
from contextlib import contextmanager
from unittest.mock import patch
import argparse,json,struct
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import study_prince_byte_group_1215 as G
import qualify_prince_cold_bit_reader_1215 as Current

C=G.Codec;P=C.Prince
H=lambda b:sha256(b).hexdigest()
OLD_START,OLD_END=0xc100,0xc25d
CONFIG,OLD_TABLE=0xc21b,0xc23b


def worker():
    code=P.Packet.NEW_CODE;needle=bytes.fromhex('a0102030c1')
    assert code.count(needle)==1
    insertion=OLD_START+code.index(needle)
    def moved(pc):return pc+5*(pc>=insertion)+8*(pc>=OLD_TABLE)
    memory=[0]*65536;memory[OLD_START:OLD_START+len(code)]=code;d=Disassembler(MPU(memory=memory))
    out=bytearray();pc=OLD_START;references=[];special=[]
    while pc<OLD_START+len(code):
        if pc==insertion:out+=bytes((0xa0,32,0x20,moved(0xc130)&255,moved(0xc130)>>8))
        size,text=d.instruction_at(pc);b=bytearray(memory[pc:pc+size])
        if size==3:
            address=int.from_bytes(b[1:],'little');target=moved(address)if OLD_START<=address<OLD_END else address
            if b[0]==0x9d and address==0xc115:
                # Authored XFC..FF scatter writes Dest/Count atC211..C214.
                target=moved(address+252)-252;special.append((pc,address,target))
            if target!=address:b[1:]=target.to_bytes(2,'little');references.append((pc,address,target))
        elif size==2 and b[0]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            target=pc+2+int.from_bytes(b[1:],'little',signed=True)
            target=moved(target)if OLD_START<=target<OLD_END else target
            delta=target-(moved(pc)+2);assert -128<=delta<128
            b[1]=delta&255
        out+=b;pc+=size
    assert len(out)==277 and len(special)==1
    return bytes(out),moved,dict(insertion=insertion,indexed_scatter=special,absolute_references=references)


def prototype(raw):
    before=G.CURRENT_INSPECT(raw);code,move,proof=worker()
    p=G.program(move(G.EXTRA));encoded=[]
    for i,(data,old)in enumerate(zip(before['chunks'],before['packed'])):
        encoded.append(old if i==2 else C.encode(data,old[:16])[0])
    mounted_decoder=bytearray(before['decoder']);assert mounted_decoder==P.NEW
    # StageAgain initializes these four mutable decoder fields before *each*
    # copy/readback pass. The serialized mount must agree with that initializer.
    # The following state Stage replaces them withC300/1607 before execution.
    mounted_decoder[0xaa:0xac]=(0xc000).to_bytes(2,'little')
    mounted_decoder[0xec:0xee]=(254).to_bytes(2,'little')
    mounted_decoder=bytes(mounted_decoder)
    rows=[list(r)for r in before['rows']]
    for i in range(4):rows[i][2]=len(encoded[i])
    rows[1][0]=0xe100-len(encoded[1]);rows[3][0]=p['wrap']
    rows.append([0xc000,0xc000,254,254])
    header=bytearray(before['header_bytes'][:P.Packet.WORKER]);header.extend(code)
    header.extend(bytes(8)+bytes(3))
    header.extend(struct.pack('<20H',*(v for row in rows for v in row)))
    header.extend(before['header_bytes'][P.TABLE:P.HEAD]);header.extend(p['extra'])
    assert len(header)==P.HEAD+13+len(p['extra'])
    assert p['extra_origin']==0xc100+P.HEAD+13-P.Packet.WORKER
    at=P.DECODER;header[at:at+169]=p['main'].ljust(169,b'\xea')
    assert header[at+0xbc:at+0xc1]==bytes.fromhex('a9808daac0');header[at+0xbd]=p['wrap']&255
    tail=P.Packet.WORKER+len(code);header[tail+8:tail+11]=P.Packet.cursor(len(header))
    marker=bytes.fromhex('a9808503a9c28504');start=P.Packet.WORKER
    assert header[start:start+len(code)].count(marker)==1
    at=header.index(marker,start,start+len(code));header[at+1]=p['wrap']&255
    payload=bytes(header)+encoded[0]+encoded[3]+encoded[1]+mounted_decoder+encoded[2]
    assert len(payload)<=48128 and max(map(len,encoded))<=0xdc00-p['wrap']
    assert rows[2][0]+rows[2][2]<=0xc800,'Last input cannot overwrite decoded metadata'
    assert len(header)-P.Packet.WORKER<=512,'Unchanged complete bootstrap source copy'
    cookie=P.Packet.Packet.cookie(before['chunks'],payload)
    image=bytearray(raw);image[P.COOKIE:P.COOKIE+16]=cookie
    for i,page in enumerate(P.PAGES):
        at=P.CHR+page*1024;image[at:at+1024]=payload[i*1024:(i+1)*1024].ljust(1024,b'\xff')
    info=dict(program=p,header=bytes(header),encoded=tuple(encoded),chunks=before['chunks'],rows=tuple(map(tuple,rows[:4])),
        mount_row=rows[4],cookie=cookie,used=len(payload),relocation=proof,restored_decoder=mounted_decoder)
    return bytes(image),info


def inspect_packet(raw):
    raw=bytes(raw);data=P.Packet.carrier(raw);code,move,proof=worker();p=G.program(move(G.EXTRA))
    if data[P.DECODER:P.DECODER+len(p['main'])]!=p['main']:return G.CURRENT_INSPECT(raw)
    head=P.HEAD+13+len(p['extra']);config=P.CONFIG+5;table=P.TABLE+13
    expected=bytearray(code);needle=bytes.fromhex('a9808503a9c28504');pos=expected.index(needle);expected[pos+1]=p['wrap']&255
    assert data[P.Packet.WORKER:P.Packet.WORKER+len(code)]==expected
    assert data[head-len(p['extra']):head]==p['extra']
    assert data[table:table+34]==bytes(page&255 for page in P.PAGES[-17:])+bytes(page>>8 for page in P.PAGES[-17:])
    rows=tuple(struct.iter_unpack('<4H',data[config:table]));assert len(rows)==5 and rows[4]==(0xc000,0xc000,254,254)
    packed=[None]*4;at=head
    for index in(0,3,1):packed[index]=data[at:at+rows[index][2]];at+=rows[index][2]
    restored=data[at:at+254];at+=254;canonical=bytearray(restored)
    assert canonical[0xaa:0xac]==bytes.fromhex('00c0')and canonical[0xec:0xee]==bytes.fromhex('fe00')
    canonical[0xaa:0xac]=P.NEW[0xaa:0xac];canonical[0xec:0xee]=P.NEW[0xec:0xee]
    assert canonical==P.NEW,'Exact installed instructions plus four declared mutable initializer bytes'
    packed[2]=data[at:at+rows[2][2]];at+=rows[2][2]
    chunks=tuple(P.Packet.Packet.decode(packed[i],rows[i][3])if i==2 else C.decode(packed[i],rows[i][3])for i in range(4))
    cookie=P.Packet.Packet.cookie(chunks,data[:at]);assert cookie==raw[P.COOKIE:P.COOKIE+16]and data[at:]==b'\xff'*(len(data)-at)
    return dict(header_bytes=data[:head],rows=rows[:4],packed=tuple(packed),chunks=chunks,cookie=cookie,used=at,
        compact=True,decoder=data[P.DECODER:P.DECODER+254],carrier=data,order=P.ORDER,code=277,
        tail=P.Packet.WORKER+277,prototype=True)


@contextmanager
def compatibility():
    # This prototype has a new explicitly parsed five-row header. Do not send
    # it through the historical four-row marker recognizer.
    with patch.object(Current.Cold.C.Pipe,'extract',lambda raw:Current.Cold.C.extract(raw)):
        yield


def run(output):
    raw=C.ROM.read_bytes();assert H(raw)==C.INSTALLED
    image,info=prototype(raw);parsed=inspect_packet(image)
    assert parsed['chunks']==G.CURRENT_INSPECT(raw)['chunks']and parsed['used']==info['used']
    with patch.object(G,'prototype',prototype),patch.object(G,'inspect_packet',inspect_packet),\
         patch.object(Current.Cold.C,'compatibility',compatibility):
        result=G.whole(output)
    result.update(source_SHA256=H(Path(__file__).read_bytes()),
        sources={p.name:H(p.read_bytes())for p in(Path(__file__),Path(G.__file__),Path(C.__file__))},
        protocol='3byte-group streams, independently copied/readback254B exact original decoder, original compressed state last',
        extra_mount=dict(row=info['mount_row'],source_decoder_SHA256=H(info['restored_decoder']),independent_readback=True,
            installed_instruction_bytes_exact=True,serialized_initialized_fields={'C0AA_C0AB':'00C0','C0EC_C0ED':'FE00'}),
        relocation=info['relocation'],state_input_end=info['rows'][2][0]+info['rows'][2][2],decoded_metadata_start=0xc800)
    path=output/'receipt.json';q=json.loads(path.read_bytes());q['Prince_byte_restore_whole_1215']=result
    # The generic namespace was a construction checkpoint. Its named variant
    # prevents confusing it with the rejected raw-last-state experiment.
    q['Prince_byte_group_whole_1215']['variant']='five-stage decoder restore; see Prince_byte_restore_whole_1215'
    path.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PRINCE_BYTE_RESTORE_WHOLE',result['cycles_saved'],result['footprint'],flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args();run(args.output)
