"""Unqualified same-envelope WWF resolver carry-descriptor prototype.

Only an in-memory image is made. The initialized typed D7 service domain is
assumed for this cost probe; no arbitrary raw WfResolve offset/near ABI is
qualified. Existing direct-E0 transport savings must not be recounted.
"""
from hashlib import sha256
import json

import study_shared_wwf_constant_routes_1204 as S

H=lambda b:sha256(b).hexdigest()
PARENT=S.PARENT
QUALIFIED=False
OLD=bytes.fromhex('b9deb7c9e0f0183860eaeaeaeaea')
NEW=bytes.fromhex('b9deb76a9005c9e0f0153860eaea')


def compose(raw):
    inputs=S.inputs(raw);image=bytearray(raw)
    at=S.OFF(96,0xa54e);assert raw[at:at+14]==OLD and len(NEW)==len(OLD)
    assert raw[S.OFF(96,0xb639):S.OFF(96,0xb639)+13]==bytes.fromhex('ade85f2907c906b00238601860')
    image[at:at+14]=NEW
    for row,(target,bank)in enumerate(inputs['table']):
        assert bank&128
        cont=int(row not in inputs['constant_No_rows'])
        encoded=((bank&127)<<1)|cont
        assert (0x80|(encoded>>1))==bank and encoded&1==cont
        image[S.OFF(96,0xb7dc+row*3+2)]=encoded
    return bytes(image)


def main():
    raw=S.Point.ROM.read_bytes();image=compose(raw);rows=[]
    with S.P.T.context():
        models=[S.P.T.Q.P.start(b,'HULK HOGAN')for b in(raw,image)]
        for step,pad in enumerate([0]*17+[1]):
            traces=[]
            for m in models:
                S.P.T.clear(m);tr=S.Trace();S.P.T.B.main_step(m,pad,tr);traces.append(tr)
            if step<16:continue
            a,z=models;ends=[t.end for t in traces]
            assert ends[0]==ends[1]
            assert S.P.T.J.state(a)==S.P.T.J.state(z),('Nonstack state',step)
            assert S.P.T.peek(a,0x100,0x17b)==S.P.T.peek(z,0x100,0x17b),('Native page1 globals+all33SMC',step)
            sp=ends[0][4];assert S.P.T.peek(a,0x101+sp,0x200)==S.P.T.peek(z,0x101+sp,0x200)
            assert a.ram_writes==z.ram_writes and a.ppu_log==z.ppu_log and a.joint_oam_dma==z.joint_oam_dma
            assert a.joint_reads==z.joint_reads
            dead=[i for i in range(0x17b,0x101+sp)if list.__getitem__(a,i)!=list.__getitem__(z,i)]
            before,after=a.joint_io_writes,z.joint_io_writes
            rows.append(dict(phase='idle'if not pad else'Right',source_Main_cycles=[t.cycles for t in traces],
                saving=traces[0].cycles-traces[1].cycles,exact_Main_AXYP_SMC33_all_nonstack_state=True,
                unqualified_retired_cells=dead,ordered_IO_identical=before==after,
                mapper_writes=[len([q for q in r if q[0]==0x5115])for r in(before,after)],
                old_constant_rows=[(r['row'],r['source_cycles_including_nested'])for r in traces[0].services if r['row']in S.inputs(raw)['constant_No_rows']],
                new_constant_rows=[(r['row'],r['source_cycles_including_nested'])for r in traces[1].services if r['row']in S.inputs(raw)['constant_No_rows']]))
    result=dict(passed=True,qualified=False,source_CPU_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),prototype_SHA256=H(image),helper_owned_bytes=14,new_helper_used=12,
        actual_changed_bytes=sum(a!=b for a,b in zip(raw,image)),samples=rows,
        carry_precondition='B639 valid returnsC1. Only LDA/STA/JMP intervene before A54E ROR; all36 initialized typed descriptors reconstruct exact original rawROM bank. Non-Noop follows existing E0 direct exit/foreign return.',
        exclusions='No arbitrary detached WfResolve A/Y/C, no public/reader/ISR/future-stack qualification, no native performance claim.')
    print('WWF_RESOLVER_FLAG_PROTOTYPE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
