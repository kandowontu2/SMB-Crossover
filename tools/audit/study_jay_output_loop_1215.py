"""Count13 plus pass-owned Y=0 in the existing Jay1KiB cold kernel.

The public private-kernel entries BA61/BABF remain fixed. The owned PutByte
body shifts by2; all reached internal references and its history SMC move
together. No new pages/RAM/helper span or encoded data change.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
import study_jay_output_counter_1215 as Count

P,B,S=Count.Parent,Count.B,Count.S
H=lambda b:sha256(b).hexdigest()
START,END=0xba61,0xbabf

def graph(header):
    memory=[0]*65536;memory[0xb800:0xbc00]=header;d=Disassembler(MPU(memory=memory))
    todo=[0xb800,0xb850];heads={}
    while todo:
        pc=todo.pop()
        if pc in heads:continue
        assert 0xb800<=pc<0xbc00
        n,text=d.instruction_at(pc);data=bytes(memory[pc:pc+n]);assert data[0]and '???'not in text
        heads[pc]=data
        if data[0]in(0x60,0x40):continue
        if data[0]in(0x20,0x4c):
            target=int.from_bytes(data[1:],'little')
            if 0xb800<=target<0xbc00:todo.append(target)
            if data[0]==0x4c:continue
        elif data[0]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            todo.append(pc+2+int.from_bytes(data[1:],'little',signed=True))
        todo.append(pc+n)
    return heads

def prototype(raw):
    counted,info=Count.prototype(raw);data=bytearray(P.P.carrier(counted));header=bytes(data[:1024]);heads=graph(header)
    assert header[START-0xb800:START-0xb800+2]==bytes.fromhex('a000')
    moved=lambda a:a-2 if START+2<=a<END else a
    body=bytearray();references=[]
    for pc,original in sorted(heads.items()):
        if not START+2<=pc<END:continue
        assert pc==START+2+len(body),'Complete contiguous PutByte instruction ownership'
        code=bytearray(original)
        if len(code)==3:
            operand=int.from_bytes(code[1:],'little');target=moved(operand)
            if target!=operand:code[1:]=target.to_bytes(2,'little');references.append((pc,operand,target))
        elif len(code)==2 and code[0]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
            old=pc+2+int.from_bytes(code[1:],'little',signed=True)
            delta=moved(old)-(pc-2+2);assert -128<=delta<128
            code[1]=delta&255
        body.extend(code)
    assert len(body)==END-START-2
    data[START-0xb800:END-0xb800]=body+b'\xea\xea'
    external=[]
    for pc,original in sorted(heads.items()):
        if START<=pc<END or len(original)!=3:continue
        operand=int.from_bytes(original[1:],'little');target=moved(operand)
        if target!=operand:
            data[pc-0xb800+1:pc-0xb800+3]=target.to_bytes(2,'little');external.append((pc,operand,target))
    assert sorted(external)==sorted(((0xb8fa,0xba72,0xba70),(0xb8ff,0xba73,0xba71),
        (0xb91b,0xba9a,0xba98),(0xb975,0xba72,0xba70),(0xb97f,0xba73,0xba71)))
    init,labels=B.Assemble.assemble('lda #0\ntay\nsta $bad3\ninc $07\njmp $ba36',0xb9ff)
    assert len(init)==11;data[0x1ff:0x20c]=init.ljust(13,b'\xea')
    # All source byte/token/history/scatter paths preserveY between this
    # initializer and the terminal16-byte cookie writer. NMI is a later gate.
    updated=graph(bytes(data[:1024]))
    y_writers=[]
    for pc,op in updated.items():
        if pc in(0xb9ca,0xb9d7)or pc<0xb8f0:continue
        if op[0]in(0xa0,0xa4,0xac,0xb4,0xbc,0xa8,0x88,0xc8):y_writers.append(pc)
    assert y_writers==[0xba01],y_writers
    data[0x39d:0x3ad]=P.NEW_COOKIE
    cookie=bytes.fromhex('aa102012')+sha256(b'Jay counted Y0 output loop1215\0'+P.NEW_COOKIE+bytes(data[:9787])).digest()[:12]
    data[0x39d:0x3ad]=cookie
    image=P.mount(raw,data,cookie)
    return image,dict(cookie=cookie,body_half_open=[START,END],counter_half_open=[0xbabf,0xbacc],
        relocated_internal_operands=references,relocated_external_operands=external,
        Y_initialization=0xba01,body_bytes=len(body),encoded=info['encoded'],decoded=info['decoded'])

def whole(output,names):
    raw=P.Codec.ROM.read_bytes();image,info=prototype(raw)
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,prototype=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),counter_source_SHA256=H(Path(Count.__file__).read_bytes()),
        cookie=info['cookie'].hex(),packet_used=9787,capacity=10048,spare=261,no_new_allocations=True,
        lifetime={k:v for k,v in info.items()if k not in('cookie','encoded','decoded')},rows=[])
    outer['Jay_output_loop_whole_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    for name in names or('JAY MCCRAY','STEVE HERMANN'):
        a,old=S.cold(raw,name);b,new=S.cold(image,name)
        for bank in(1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie'];b.ram[bank][0x1fe0:0x1ff0]=P.NEW_COOKIE
        assert bytes(b.ram[1][0x1b9d:0x1bad])==info['cookie'];b.ram[1][0x1b9d:0x1bad]=P.NEW_COOKIE
        differences=[(k,i)for k in range(8)for i,(x,y)in enumerate(zip(a.ram[k],b.ram[k]))if x!=y]
        assert all(k==1 and 0x1800<=i<0x1c00 for k,i in differences),differences[:40]
        native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,native[:32]
        assert(a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert a.ppu_reads==b.ppu_reads and a.ppu_log==b.ppu_log
        assert old['returns'][0]['AXYP_SP']==new['returns'][0]['AXYP_SP']
        assert not a.jay_after_private and not b.jay_after_private
        row=dict(name=name,passed=True,parent=old,candidate=new,cycles_saved=old['total_CPU']-new['total_CPU'],
            initialized_native_8WRAM_actor_music_PPU_CHR_maps_public_AXYP_SP_exact_except_retired_kernel_and_cookies=True)
        assert row['cycles_saved']>0;q['rows'].append(row);save()
        print('JAY_OUTPUT_LOOP',name,old['total_CPU'],new['total_CPU'],row['cycles_saved'],flush=True)
    q['passed']=True;save()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('names',nargs='*');a=ap.parse_args()
    whole(a.output,a.names)

if __name__=='__main__':main()
