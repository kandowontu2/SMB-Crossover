"""Source-only admission leaf and actual FarCall ABI qualification.

This deliberately does not compose the unfinished generic page-wait loader.
The synthetic leaf fixture establishes ABI only, not actual Start admission.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_eager_boot_funding_1215 as F

H=lambda b:sha256(b).hexdigest()
SOURCE='''
.segment "GATE"
WaitGate:
 and #$fe
 cmp #10
 bne Refuse
 lda $0771
 ora $04af
 ora $0774
 ora $0146
 ora $0775
 ora $dff0
 bne Refuse
 lda $7307
 cmp #2
 bne Refuse
 bit $02fb
 bmi Refuse
 lda #$08
 rts
Refuse:
 lda #$60
 rts
'''


def program(raw):
    p=F.program();assemble=F.S.Cache.RomBoot.Compact.Base.Prior.Compiler.Joint.Kirby.V1.assemble
    gate=assemble(SOURCE,{'GATE':(0xa248,45)})
    grant=json.loads((F.S.ROOT/'docs/qa/allocations/music-wait-gate-1215.json').read_bytes())
    assert grant['status']=='ROOT_GRANTED_SOURCE_EXPERIMENT_ONLY'
    assert grant['parent_SHA256']==H(raw)
    parent=p['after']['images']['SY_ROM_BOOT'];before=p['before']['images']['SY_ROM_BOOT']
    assert H(parent)==grant['compact_parent']['SHA256']and len(parent)==244
    at=16+62*8192+0x154
    assert raw[at:at+278]==before and raw[at+244:at+289].hex()==grant['child']['original_preimage']
    image=bytearray(raw);image[at:at+289]=(parent+gate['images']['GATE']).ljust(289,b'\xea')
    assert len(gate['images']['GATE'])==44
    assert image[at:at+244]==parent and image[at+288]==234
    return bytes(image),gate


def qualify(raw,image):
    P=F.P;R,T=P.R,P.T
    with T.context():
        seed=R.Bus(dict(T.W.Symbols.bundle(),raw=image));seed[0x5115]=0x8e;seed[0x145]=0x8e
        seed[0x5116]=4;seed[0x7da1]=4;seed[0x5113]=0
        for at in(0x771,0x4af,0x774,0x146,0x775,0x2fb):seed[at]=0
        seed[0x7307]=2;seed.ram[4][0x1ff0]=0
        def run(arg,status,changes=()):
            m=R.Fork.clone(seed)
            for at,v in changes:m[at]=v
            m[0x16a]=arg;m[0x16c]=0x48;m[0x16d]=0xa2
            c=R.CPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=0xbe,0x39,0x67,status,0xd7;c.stPushWord(0x5aff)
            before=([*m.rawtags],m.low_bank,T.peek(m,0,0x100),T.peek(m,0x1d8,0x8000),[bytes(b)for b in m.ram]);start=len(m.writes)
            for _ in range(1000):
                if(c.pc,c.sp)==(0x5b00,0xd7):break
                c.step()
            else:raise AssertionError('FarCall bound')
            after=([*m.rawtags],m.low_bank,T.peek(m,0,0x100),T.peek(m,0x1d8,0x8000),[bytes(b)for b in m.ram])
            assert before==after and[c.x,c.y,c.sp]==[0x39,0x67,0xd7]
            assert[m[0x145],m.rawtags[1],m[0x7da1],m.rawtags[2],m.low_bank]==[0x8e,0x8e,4,4,0]
            io=[(a,v)for a,v in m.writes[start:]if 0x2000<=a<0x6000]
            assert io==[(0x5115,0xbe),(0x5115,0x8e)]
            return c.a,c.processorCycles
        cases=0;cycles=set()
        for status in range(256):
            for arg in range(256):
                result,n=run(arg,status);assert result==(8 if arg in(10,11)else 96)
                cases+=1;cycles.add(n)
        refusals=0
        for arg in(10,11):
            for at in(0x771,0x4af,0x774,0x146,0x775,0xdff0):
                for value in range(1,256):
                    result,_=run(arg,0x71,((at,value),));assert result==96;refusals+=1
            for value in range(256):
                result,_=run(arg,0x71,((0x7307,value),));assert result==(8 if value==2 else 96);refusals+=1
                result,_=run(arg,0x71,((0x2fb,value),));assert result==(96 if value&128 else 8);refusals+=1
        return dict(passed=True,baseline_AXYP_input_cases=cases,single_field_cases=refusals,cycles=sorted(cycles),
            exact_live_ZP_lowRAM_all_WRAM_X_Y_SP=True,exact_A14_C4_low0_restoration=True,
            only_IO='5115 BE then8E; no NMI/PPU/audio/controller access',actual_FarCall_015A=True,
            actual_Start_qualification=False,scope='Initialized coherent detached leaf ABI fixture only. No producer, loader, interrupts or native claim.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=F.S.ROM.read_bytes();image,gate=program(raw)
    receipt=dict(source_only=True,installable=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),
        source_SHA256=H(Path(__file__).read_bytes()),gate_bytes=len(gate['images']['GATE']),gate_hex=gate['images']['GATE'].hex(),
        gate_SHA256=H(gate['images']['GATE']),gate_source=SOURCE,gate_symbols=gate['symbols'],
        original_constructor_and_tail_preimage=raw[16+62*8192+0x154:16+62*8192+0x275].hex(),
        qualified=qualify(raw,image),generic_composer=False,
        remaining=['Exact actual Start producer and queue/deferred/CHR/audio lifetime closure.',
            'Within-budget generic mount and independent worker/split readback.',
            'All actual page NMIs/audio/control preservation and outputs/faults/retry.',
            'Root native cadence and delivery.'])
    a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipt.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    (F.S.ROOT/'docs/qa/music-wait-gate-1215.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    print('WAIT_GATE_ABI',receipt['gate_bytes'],receipt['qualified'],flush=True)


if __name__=='__main__':main()
