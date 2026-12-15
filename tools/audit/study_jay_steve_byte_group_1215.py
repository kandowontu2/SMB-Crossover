"""Owned Jay/Steve byte-group cold-codec experiment, no ROM producer."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from unittest.mock import patch
import study_cold_byte_codecs_1215 as Codec
import compose_jay_steve_cold_bit_reader_1215 as Packet
import study_prince_byte_group_1215 as Assemble
import study_jay_steve_cold_bit_reader_1215 as Current

H=lambda b:sha256(b).hexdigest()

def program(header_bytes):
    assert header_bytes in(0,1024)
    fields=dict(Short=0xb957,Extended=0xb935,Long=0xb9e8)
    source='''
Control:
lda $bad2
bne HaveControl
jsr $ba0c
sta $bad1
lda #4
sta $bad2
HaveControl:
dec $bad2
lsr $bad1
bcs Odd
lsr $bad1
bcs ShortGate
jsr $ba0c
jmp $b951
Odd:
lsr $bad1
bcs ExtendedGate
lda $bad3
bmi Cached
jsr $ba0c
pha
lsr a
lsr a
lsr a
lsr a
ora #128
sta $bad3
pla
and #15
tax
jmp Lookup
Cached:
and #15
tax
asl $bad3
Lookup:
lda $bad7,x
jmp $b951
ShortGate:
jmp Short
ExtendedGate:
jmp Extended
'''
    control,labels=Assemble.assemble(source,0xbbad,fields)
    short='''
jsr $ba0c
sta $bad4
jsr $ba0c
pha
and #15
clc
adc #3
sta $bad6
pla
lsr a
lsr a
lsr a
lsr a
sta $bad5
jmp $b975
'''
    extended='''
jsr $ba0c
bmi LongGate
clc
adc #1
sta $bad6
Run:
jsr $ba0c
jsr $ba61
dec $bad6
bne Run
jmp $b91e
LongGate:
jmp Long
'''
    long='''
and #127
clc
adc #19
sta $bad6
jsr $ba0c
sta $bad4
jsr $ba0c
sta $bad5
jmp $b975
'''
    init='''
lda #0
sta $bad3
inc $07
jmp $ba36
'''
    edits={}
    for pc,text,size in((0xb935,extended,28),(0xb957,short,30),(0xb9e8,long,23),(0xb9ff,init,13)):
        code,z=Assemble.assemble(text,pc,fields);assert len(code)<=size,(hex(pc),len(code),size)
        edits[pc]=code.ljust(size,b'\xea');labels.update(z)
    assert len(control)==83 and 0xbbad+len(control)==0xbc00
    labels.update(Control=0xbbad,InitInput=0xb9ff)
    return control,labels,dict(append=source,short=short,extended=extended,long=long,init=init),edits

def prototype(raw):
    old=Packet.inspect(raw);encoded,metrics,_=Codec.encode(old['decoded'],old['packed'][:16])
    assert len(encoded)==8763
    code,_,_,_=program(0);head=len(old['header'])+len(code);code,labels,source,edits=program(head)
    header=bytearray(old['header'])
    assert header[0x10b:0x10e]==bytes.fromhex('2036ba')and header[0x132:0x135]==bytes.fromhex('20ffb9')
    header[0x10c:0x10e]=labels['InitInput'].to_bytes(2,'little')
    header[0x132:0x135]=bytes((0x4c,labels['Control']&255,labels['Control']>>8))
    header[0x103]=header[0x107]=0
    for pc,data in edits.items():header[pc-0xb800:pc-0xb800+len(data)]=data
    header.extend(code);assert len(header)==head<=2048
    assert old['cookie'][:4]==bytes.fromhex('aa10200f') and raw.count(old['cookie'])==3
    normalized=bytes(header)+encoded
    cookie=bytes.fromhex('aa102010')+sha256(b'Jay Steve byte-group1215\0'+old['cookie']+normalized).digest()[:12]
    header[0x39d:0x3ad]=cookie
    payload=bytes(header)+encoded;assert len(payload)<=Packet.CAPACITY
    carrier=payload.ljust(Packet.CAPACITY,b'\xff');image=bytearray(raw)
    for index,page in enumerate(Packet.PAGES):
        at=Packet.CHR+page*1024;image[at:at+1024]=carrier[index*1024:(index+1)*1024]
    at=Packet.CHR+Packet.WAVE*1024+192;image[at:at+832]=carrier[9216:]
    for at in Packet.COOKIE_SITES:
        assert raw[at:at+16]==old['cookie'];image[at:at+16]=cookie
    assert Codec.decode(encoded,len(old['decoded']))==old['decoded']
    assert Packet.carrier(image)==carrier
    return bytes(image),dict(old=old,header=bytes(header),encoded=encoded,decoded=old['decoded'],cookie=cookie,
        program=code,labels=labels,source=source,metrics=metrics,used=len(payload),spare=Packet.CAPACITY-len(payload))

def whole(output,names):
    raw=parent();image,info=prototype(raw)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,production=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),shared_encoder_SHA256=H(Path(Codec.__file__).read_bytes()),
        helper=[0xbbad,0xbbad+len(info['program'])],header_bytes=len(info['header']),packed_bytes=len(info['encoded']),
        packet_used=info['used'],spare=info['spare'],cookie=info['cookie'].hex(),rows=[])
    outer['Jay_Steve_byte_group_whole_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    for name in names or('JAY MCCRAY','STEVE HERMANN'):
        a,old=Current.cold(raw,name);b,new=Current.cold(image,name)
        for bank in(1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie']
            b.ram[bank][0x1fe0:0x1ff0]=info['old']['cookie']
        assert bytes(b.ram[1][0x1b9d:0x1bad])==info['cookie']
        b.ram[1][0x1b9d:0x1bad]=info['old']['cookie']
        differences=[(bank,i,x,y)for bank in range(8)for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank]))if x!=y]
        assert all(bank==1 and 0x1800<=i<0x2000 for bank,i,x,y in differences),('Non-retired actor/music RAM',differences[:40])
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,('Initialized native state',native[:32])
        assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert old['returns'][0]['AXYP_SP']==new['returns'][0]['AXYP_SP'],('Public return',old['returns'],new['returns'])
        assert not a.jay_after_private and not b.jay_after_private
        q['rows'].append(dict(name=name,passed=True,parent=old,candidate=new,cycles_saved=old['total_CPU']-new['total_CPU'],
            initialized_actor_music_8WRAM_native_PPU_CHR_maps_exact_except_retired_kernel=True,
            retired_RAM1_difference_count=len(differences),public_AXYP_SP_exact=True))
        save();print('JAY_BYTE_GROUP_WHOLE',name,old['total_CPU'],new['total_CPU'],q['rows'][-1]['cycles_saved'],q['packet_used'],q['spare'],flush=True)
    q['passed']=True;save()

def parent():
    raw=Codec.ROM.read_bytes()
    if H(raw)!=Codec.INSTALLED:
        import compose_cold_speed_bundle_1215 as Bundle
        raw=Bundle.inverse(raw)
    assert H(raw)==Codec.INSTALLED
    return raw

def inspect(output):
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    raw=parent();q=Packet.inspect(raw);m=[0]*65536;m[0xb800:0xb800+len(q['header'])]=q['header']
    d=Disassembler(MPU(memory=m));pc=0xb800;lines=[]
    while pc<0xbad1:
        n,t=d.instruction_at(pc);lines.append([pc,bytes(m[pc:pc+n]).hex(),t]);pc+=n
    result=dict(source_only=True,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),
        header_bytes=len(q['header']),rows=q['rows'],decoded_bytes=len(q['decoded']),packed_bytes=len(q['packed']),
        disassembly=lines)
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Jay_Steve_byte_group_layout_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    for row in lines:print(hex(row[0]),row[1],row[2])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--inspect',action='store_true');ap.add_argument('names',nargs='*');a=ap.parse_args()
    inspect(a.output)if a.inspect else whole(a.output,a.names)

if __name__=='__main__':main()
