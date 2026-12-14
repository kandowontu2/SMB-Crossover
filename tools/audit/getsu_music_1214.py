"""Getсу Fuma source player and a private-state, two-bank MMC5 component.

No ROM files are produced. The component supports the original multi-channel
music requests, not the lower single-channel gameplay SFX request table.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('C:/NES/Getsu Fuuma Den (Japan).nes')
SOURCE_SHA='a413567542aab4cf27ff835fd390773455bb61f2af9711ad85043e0a9196033e'
MUSIC=(81,83,86,88,91,95,98,101,104,107,110,113,116,119,122,125,128,131,134)
AREAS=(98,107,110,113,122)
STATE=0xbe00
ENTRY=0xbf00
TABLE=0x8d00
TABLE_DELTA=TABLE-0x8759


def source():
    raw=SOURCE.read_bytes()
    assert sha256(raw).hexdigest()==SOURCE_SHA,'Unexpected Getsu source revision'
    return raw


class Bus(list):
    def __init__(self,*args):
        super().__init__(*args)
        self.events=bytearray()
        self.reads=bytearray(65536)
        self.writes=Counter()

    def __getitem__(self,k):
        if isinstance(k,int):self.reads[k]=1
        return super().__getitem__(k)

    def __setitem__(self,k,v):
        if isinstance(k,int):
            self.writes[k]+=1
            if 0x4000<=k<=0x4017:self.events.extend((k&255,v))
        return super().__setitem__(k,v)


def machine(raw):
    b=Bus([0]*65536)
    b[0x8000:0xc000]=raw[16:16400]
    return MPU(memory=b)


def call(c,pc,a=0):
    c.pc=pc;c.a=a;c.stPushWord(0x5fff)
    start=c.processorCycles
    while c.pc!=0x6000:
        if not 0x8000<=c.pc<0xc000 or c.processorCycles-start>50000:
            raise ValueError(('Getсу call escaped',hex(c.pc),a))
        c.step()
    assert c.sp==255
    return c.processorCycles-start


def instructions(raw):
    m=machine(raw)
    d=Disassembler(m)
    pc=0x8002
    result=[]
    while pc<0x8759:
        if pc==0x8147:pc=0x814c
        n,_=d.instruction_at(pc)
        result.append((pc,bytes(m.memory[pc:pc+n]),m.disassemble[m.memory[pc]]))
        pc+=n
    assert pc==0x8759
    return result


def component(raw=None):
    """Return bank5, bank6 and ABI metadata; construction is memory-only.

    Map the images at $8000/$A000. A=0 ticks; other supported IDs reset and
    select a cue, then tick once. $BE00..$BEFF is private persistent state.
    $BF80/$BF81 preserve caller $00/$01. Call with a normal 6502 stack.
    All other CPU RAM is preserved. A/X/Y/P are clobbered.
    """
    raw=source() if raw is None else raw
    assert sha256(raw).hexdigest()==SOURCE_SHA
    ops=instructions(raw)
    labels={}
    outpc=0x8000
    inverse={0x10:0x30,0x30:0x10,0x50:0x70,0x70:0x50,
             0x90:0xb0,0xb0:0x90,0xd0:0xf0,0xf0:0xd0}
    for pc,data,(mn,mode) in ops:
        labels[pc]=outpc
        outpc+=(5 if mode=='rel' else 16 if mode=='iny' else
                8 if (mn,mode)==('STY','zpx') else len(data)+(mode in ('zpg','zpx')))
    assert outpc<0x8cf0,hex(outpc)
    def word(n):return n.to_bytes(2,'little')
    def opcode(mn,mode):return MPU.disassemble.index((mn,mode))
    mem=bytearray(65536)
    # Retain short music and complete BGM score region. Native game code begins
    # at $B2CB; the final score and unused suffix are bounded by that entry.
    mem[0x937c:0xb2cb]=raw[16+0x137c:16+0x32cb]
    mem[TABLE:TABLE+0x27c]=raw[16+0x759:16+0x9d5]
    frequency=int.from_bytes(mem[TABLE:TABLE+2],'little')
    assert 0x8759<=frequency<0x87ed
    mem[TABLE:TABLE+2]=word(frequency+TABLE_DELTA)
    source_table=int.from_bytes(raw[16:18],'little')
    mem[0x8cf0:0x8cf2]=word(source_table+TABLE_DELTA)
    mem[0x8cf8:0x8cfd]=raw[16+0x147:16+0x14c]
    # The stop cue's score moved with the tables.
    for cue in (1,2,3,*range(139,143)):
        stop=source_table+cue*3+TABLE_DELTA
        pointer=int.from_bytes(mem[stop+1:stop+3],'little')
        assert 0x899a<=pointer<0x89d5
        mem[stop+1:stop+3]=word(pointer+TABLE_DELTA)
    # Request $74 starts the original pulse-effect request $17 first.
    # Keep its short score beside the moved table instead of game code.
    mem[0x8f7c:0x8fb1]=raw[16+0xc85:16+0xcba]
    effect=source_table+23*3+TABLE_DELTA
    assert int.from_bytes(mem[effect+1:effect+3],'little')==0x8c85
    mem[effect+1:effect+3]=word(0x8f7c)
    for pc,data,(mn,mode) in ops:
        op=data[0]
        if mode=='rel':
            target=pc+2+(data[1] if data[1]<128 else data[1]-256)
            blob=bytes([inverse[op],3,0x4c])+word(labels[target])
        elif mode=='iny':
            # Lift the pointer itself into the private page, materializing it
            # in the caller's two saved zero-page bytes only for this access.
            ptr=STATE+data[1]
            blob=(b'\x08\x48\xad'+word(ptr)+b'\x85\x00\xad'+word(ptr+1)
                  +b'\x85\x01\x68\x28'+bytes([op,0]))
        elif (mn,mode)==('STY','zpx'):
            blob=b'\x08\x48\x98\x9d'+word(STATE+data[1])+b'\x68\x28'
        elif mode in ('zpg','zpx'):
            blob=bytes([opcode(mn,'abs' if mode=='zpg' else 'abx')])+word(STATE+data[1])
        elif len(data)==3:
            addr=int.from_bytes(data[1:],'little')
            if mn in ('JSR','JMP'):
                addr=labels[addr]
            elif addr in (0x8000,0x8001):addr=0x8cf0+addr-0x8000
            elif addr==0x8147:addr=0x8cf8
            elif 0x8759<=addr<0x89b5:addr+=TABLE_DELTA
            blob=bytes([op])+word(addr)
        else:blob=data
        at=labels[pc]
        mem[at:at+len(blob)]=blob
    # In-memory assembler with no temporary files.
    from py65.assembler import Assembler
    c=MPU(memory=list(mem));asm=Assembler(c)
    code=[];fix=[];gate_labels={}
    def mark(s):gate_labels[s]=ENTRY+len(code)
    def emit(s):code.extend(asm.assemble(s,pc=ENTRY+len(code)))
    def jump(op,label):
        fix.append((ENTRY+len(code),len(code),op,label));emit(op+' $0000')
    mark('Start')
    emit('PHA')
    for p in (0,1):emit(f'LDA ${p:02x}');emit(f'STA ${0xbf80+p:04x}')
    emit('PLA');jump('BEQ','Play')
    emit('PHA');emit('LDA #$00');emit('LDX #$00')
    mark('Clear');emit('STA $BE00,X');emit('INX');jump('BNE','Clear')
    emit('LDA #$8B');emit(f'JSR ${labels[0x8002]:04x}')
    emit('PLA');emit(f'JSR ${labels[0x8002]:04x}')
    mark('Play');emit(f'JSR ${labels[0x815f]:04x}')
    for p in (0,1):emit(f'LDA ${0xbf80+p:04x}');emit(f'STA ${p:02x}')
    emit('RTS')
    for pc,at,op,label in fix:
        encoded=asm.assemble(f'{op} ${gate_labels[label]:04x}',pc=pc)
        code[at:at+len(encoded)]=encoded
    assert ENTRY+len(code)<=0xbf80
    mem[ENTRY:ENTRY+len(code)]=bytes(code)
    return [bytes(mem[p:p+8192])for p in (0x8000,0xa000)],dict(
        entry=ENTRY,state=STATE,init=labels[0x8002],play=labels[0x815f],
        driver_bytes=outpc-0x8000,gate_bytes=len(code),supported=list(MUSIC),
        stop=139,areas=list(AREAS),source=SOURCE_SHA)


def probe(raw,song,frames=36000):
    c=machine(raw);b=c.memory
    call(c,0x8002,139);call(c,0x8002,song)
    digest=sha256();seen={};pitches=set();peak=0
    for i in range(frames):
        b.events.clear()
        peak=max(peak,call(c,0x815f))
        digest.update(bytes(b.events)+b'\xff')
        pitches.add(tuple(b[0x4002:0x400b:4]))
        state=bytes(b[0x70:0xe0])
        if not any(b[j]for j in (0x72,0x82,0x92,0xa2,0xb2)):
            status='ended';repeat=None;break
        if state in seen:
            status='repeated driver state';repeat=[seen[state]+1,i-seen[state]];break
        seen[state]=i
    else:status='limit';repeat=None
    return dict(status=status,frames=i+1,repeat=repeat,peak_cycles=peak,
        pitch_tuples=len(pitches),apu_write_hash=digest.hexdigest()),c


def compare(raw,song,expected):
    banks,meta=component(raw)
    c=machine(raw);b=c.memory;b[0x8000:0xc000]=b''.join(banks)
    digest=sha256();peak=0
    for i in range(expected['frames']):
        caller=bytes(((i*17+song)&255,(i*31+7)&255))
        b[0:2]=caller;b.events.clear()
        elapsed=call(c,ENTRY,song if i==0 else 0)
        # Init/stop requests precede the original first tick. Keep comparison
        # events only from Play by obtaining a separate first-frame reference.
        if i==0:
            initial=elapsed
            ref=machine(raw);call(ref,0x8002,139);call(ref,0x8002,song)
            init_events=bytes(ref.memory.events)
            assert bytes(b.events).startswith(init_events),(song,init_events.hex(),bytes(b.events).hex())
            events=bytes(b.events)[len(init_events):]
        else:events=bytes(b.events);peak=max(peak,elapsed)
        assert bytes(b[0:2])==caller
        digest.update(events+b'\xff')
    assert digest.hexdigest()==expected['apu_write_hash'],(song,'APU mismatch')
    assert all(0x100<=a<0x200 or STATE<=a<STATE+256 or a in (0,1,0xbf80,0xbf81)
        or 0x4000<=a<=0x4017 for a in b.writes),[hex(a)for a in b.writes]
    return dict(frames=expected['frames'],peak_cycles=peak,initial_cycles=initial,
        apu_write_hash=digest.hexdigest())


def main():
    raw=source();banks,meta=component(raw)
    rows={}
    for song in MUSIC:
        expected,c=probe(raw,song)
        actual=compare(raw,song,expected)
        rows[song]=dict(original=expected,ported=actual,
            source_read_low=hex(next(i for i,v in enumerate(c.memory.reads)if v and i>=0x937c)))
        print(song,expected['status'],expected['frames'],actual['peak_cycles'],flush=True)
    report=dict(**meta,bank_hashes=[sha256(b).hexdigest()for b in banks],rows=rows,
        scope='Original CPU driver versus lifted-state component through full endings/repeated state. No mapper host, IRQ, DMA or emulator qualification.')
    out=ROOT/'build/getsu-music-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
