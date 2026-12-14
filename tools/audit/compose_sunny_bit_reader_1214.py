"""Replace the current shared D800 bit counter with a sentinel bit buffer.

All compressed scores, dictionary, byte fetch, output stores, cold readback,
full warm cookie and caller constructors remain literal. No lazy loading.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json
import study_boot_phases_1214 as Boot
import compose_lazy_music_boot_1214 as Constructors

H=lambda b:sha256(b).hexdigest()
ROM=Boot.ROM
CHR=1048592
BASE=CHR+743*1024
INIT=bytes.fromhex('a9008de1d8')
NEW_INIT=bytes.fromhex('a9018de2d8')
READER=bytes.fromhex('ade1d8d00b20abd88de2d8a9088de1d8cee1d84ee2d860')
NEW_READER=bytes.fromhex('4ee2d8d00820abd8386a8de2d860')+b'\xea'*9
SOURCE='''
; D80D initializes the sentinel to1 rather than a separate zero bit count.
lda #1
sta $d8e2
; D894, original23-byte span. Exactly the original fetched byte stream.
lsr $d8e2
bne Done
jsr $d8ab
sec
ror a
sta $d8e2
Done:
rts
; Remaining9 bytes stay nonexecuted NOP padding.
'''
RECORDS=((BASE+0x0d,INIT,NEW_INIT),(BASE+0x94,READER,NEW_READER))

def transform(raw,reverse=False):
    result=bytearray(raw)
    for at,old,new in RECORDS:
        before,after=(new,old)if reverse else(old,new)
        actual=bytes(result[at:at+len(before)])
        if actual==after:continue
        assert actual==before,('Shared bit codec exact preimage',at,actual.hex(),before.hex())
        result[at:at+len(after)]=after
    return bytes(result)
def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result

def bit_stream():
    """Actual current byte-reader and both reader leaves, all first bytes."""
    from verify_native_relocation import NesMPU
    from py65.disassembler import Disassembler
    raw=ROM.read_bytes();page=raw[BASE:BASE+256]
    d=Disassembler(NesMPU(memory=[0]*65536))
    positions=[];at=0xd894
    while at<0xd8a2:
        memory=d._mpu.memory;memory[0xd894:0xd8ab]=NEW_READER
        size,text=d.instruction_at(at);positions.append((at,text));at+=size
    assert at==0xd8a2
    cases=0
    for first in range(256):
        stream=bytes((first,(first*71+5)&255,first^255,0x80,0,1,255,0x55))
        models=[]
        for sentinel in(0,1):
            m=[0]*65536;m[0xd800:0xd900]=page;m[0x6000:0x6008]=stream
            if sentinel:m[0xd894:0xd8ab]=NEW_READER
            m[0xd8ac]=0;m[0xd8ad]=0x60;m[0xd8e1]=0;m[0xd8e2]=1 if sentinel else 0
            c=NesMPU(memory=m,pc=0xd894);c.x=0x37;c.y=0x91;c.p=0x74;c.sp=0xe0
            bits=[]
            for index in range(64):
                c.pc=0xd894;c.stPushWord(0x5aff)
                for _ in range(64):
                    if(c.pc,c.sp)==(0x5b00,0xe0):break
                    c.step()
                else:raise AssertionError('bit leaf bound')
                bits.append(c.p&1)
                assert(c.x,c.y,c.p&0x4c,c.sp)==(0x37,0x91,0x44,0xe0)
                assert (m[0xd8ac]|m[0xd8ad]<<8)==0x6001+index//8
            models.append(bits)
        assert models[0]==models[1]==[(byte>>bit)&1 for byte in stream for bit in range(8)]
        cases+=1
    return dict(passed=True,cases=cases,bits=cases*64,exact_input_byte_count=True,
        actual_D8AB_increment_reader=True,retained_XY_IVD=True,
        typed_callers=[dict(PC=0xd81a,next='BCS D83F'),dict(PC=0xd81f,next='BCS D82C'),dict(PC=0xd887,next='ROR D8E3')],
        private_variance='D8E1 no longer read; D8E2 carries sentinel. Refill A/NZ are consumed only through Carry at all3 actual callers.',
        emitted_instructions=positions)

def compare_memory(old,new,scope):
    # Changed code is copied literally from CHR. Only the old count and the
    # new private sentinel differ dynamically; all other code/state is exact.
    allowed=set(range(0x180d,0x1812))|set(range(0x1894,0x18ab))|{0x18e1,0x18e2}
    for bank,(left,right)in enumerate(zip(old.ram,new.ram)):
        assert all(a==b or(bank==4 and i in allowed)for i,(a,b)in enumerate(zip(left,right))),(
            scope,'WRAM',bank,[(hex(i),a,b)for i,(a,b)in enumerate(zip(left,right))if a!=b and not(bank==4 and i in allowed)][:10])
    return dict(all8banks_exact_except_owned_codec_and2private_bit_cells=True,
        RAM4_projected_offsets=sorted(allowed))

def stream_restore(m):
    """Actual current A14 RestoreSunny, using its JMP D9E1 byte fetch."""
    from verify_native_relocation import NesMPU
    raw=m.bundle['raw'];at=16+14*8192+(0xa4f6&8191)
    expected=bytes.fromhex('8df0df8d26da8d27daa9ea8d2adaa9028d2bda')
    assert raw[at:at+len(expected)]==expected
    assert raw[at+0x5b:at+0x69]==bytes.fromhex('8de8d8a9008dcbd88de7d84c00d8')
    m.raw_page(1,0x8e);m.raw_page(2,4);m[0x145]=0x8e;m[0x7da1]=4
    m.ram[5][:]=bytes([0x61])*8192;m.ram[6][:]=bytes([0x97])*8192
    m.ppu_reads=0;m.ppu_log.clear()
    c=NesMPU(memory=m,pc=0xa4f6);c.a=0;c.x=0x31;c.y=0x89;c.p=0x71;c.sp=0xd7;c.stPushWord(0x5aff)
    minimum=c.sp;hits=0
    for steps in range(3000000):
        if(c.pc,c.sp)==(0x5b00,0xd7):break
        minimum=min(minimum,c.sp)
        if c.pc==0xd800:hits+=1
        assert m[c.pc],('actualSunnyRestoreBRK',hex(c.pc),m.rawtags)
        c.step()
    else:raise AssertionError(('actualSunnyRestorebound',hex(c.pc)))
    assert hits==2 and m.low_bank==0 and m.rawtags[1:3]==[0x8e,4]
    assert m.ram[4][0x18ab]==0xad and m.ram[4][0x1ff0]==0x53
    return dict(cycles=c.processorCycles,steps=steps,minimum_SP=minimum,
        result=[c.a,c.x,c.y,c.p,c.sp],PPUDATA_reads=m.ppu_reads,
        RAM5_6_SHA256=[H(v)for v in m.ram[5:7]],
        A14_restore_half_open=[0xa4f6,0xa55f],A14_restore_SHA256=H(raw[at:at+0x69]))

def qualify(raw,image):
    before,bus0=Boot.profile(raw,True);after,bus1=Boot.profile(image,True)
    assert len(before['rows'])==len(after['rows'])==11
    for a,b in zip(before['rows'],after['rows']):
        keys=('index','raw_bytes','destination_CPU','destination_bank','destination_offset','input_CPU',
              'return_PC','return_SP','preceding_stage_PPU_reads','decode_PPU_reads','result_AXYP_SP',
              'decoder_pointers_remaining','output_SHA256')
        assert all(a[k]==b[k]for k in keys),('Actual cold decoder ABI',a,b)
    assert before['PPUDATA_reads']==after['PPUDATA_reads']
    projected=compare_memory(bus0,bus1,'actual11rowcold')
    m0,r0=Constructors.constructor(raw,0);m1,r1=Constructors.constructor(image,0)
    assert r0['result']==r1['result'] and r0['PPUDATA_reads']==r1['PPUDATA_reads']
    assert m0.rawtags==m1.rawtags and m0.chr_latches==m1.chr_latches
    assert(m0.upper,m0.lastset,m0.ppuctrl,m0.ppu_addr,m0.toggle,m0.buffer)==(m1.upper,m1.lastset,m1.ppuctrl,m1.ppu_addr,m1.toggle,m1.buffer)
    assert bytes(m0[:0x100])==bytes(m1[:0x100]) and bytes(m0[0x200:0x8000])==bytes(m1[0x200:0x8000])
    assert m0.ppu_log==m1.ppu_log
    assert bytes(m0[0x1d8:0x200])==bytes(m1[0x1d8:0x200])
    compare_memory(m0,m1,'actualA62fullconstructor')
    s0,s1=stream_restore(m0),stream_restore(m1)
    assert s0['result']==s1['result'] and s0['PPUDATA_reads']==s1['PPUDATA_reads']
    assert s0['RAM5_6_SHA256']==s1['RAM5_6_SHA256']==r0['RAM4_7_SHA256'][1:3]
    assert m0.rawtags==m1.rawtags and m0.chr_latches==m1.chr_latches and m0.ppu_log==m1.ppu_log
    compare_memory(m0,m1,'actualstreamedRestoreSunny')
    return dict(passed=True,bit_stream=bit_stream(),
        cold=dict(before=before,after=after,cycle_saving=before['cycles']-after['cycles'],
                  PPUDATA_reads_exact=True,all11_public_decoder_AXYP_SP_pointers_remaining_outputs_exact=True,**projected),
        constructor=dict(before=r0,after=r1,cycle_saving=r0['cycles']-r1['cycles'],
                         native_RAM_ZP_live_stack_PPU_cursor_latch_buffer_CHR_maps_and_restore_exact=True),
        streamed_restore=dict(before=s0,after=s1,cycle_saving=s0['cycles']-s1['cycles'],
            actual_current_A14_D8AB_JMP_D9E1_path=True,AXYP_SP_twofullscorebanks_and_PPUDATAreads_exact=True),
        scope='Normal initialized real cold bootstrap and all11 actual decompressions plus actualcurrent A14 streamed two-score RestoreSunny. No compressed input/table changes. No lazy loading or menu/score gating. Nativeboot/playback remainrootqualification.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=ROM.read_bytes();image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image
    q=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        source=SOURCE,journal=[dict(offset=at,before=old.hex(),after=new.hex())for at,old,new in RECORDS],
        ROM_files=0,Mesen=False,installed=False,proof=qualify(raw,image))
    path=a.output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Sunny_sentinel_bit_reader_1214']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print(json.dumps(dict(candidate=q['candidate_SHA256'],cold_saving=q['proof']['cold']['cycle_saving'],
        constructor=q['proof']['constructor']),separators=(',',':')),flush=True)
if __name__=='__main__':main()
