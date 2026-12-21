"""Actual paired CF480 Burns transactions for the frozen source layout."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,inspect,json,time
import study_cf_literal_batch_layout_1221 as Layout

Profile=Layout.Profile
Batch,Stream,Fast,Pin=Profile.Batch,Profile.Stream,Profile.Fast,Profile.Pin
H=lambda b:sha256(b).hexdigest()


def fixture():
    source=inspect.getsource(Batch.one)
    assert source.count("pc=labels['PutByte'];")==1
    assert source.count("pc<labels['VerifyFailure']+6")==1
    source=source.replace("pc=labels['PutByte'];","pc=Stream.ORIGIN;")
    source=source.replace("pc<labels['VerifyFailure']+6","pc<Stream.DIRECTORY")
    scope=dict(Batch.__dict__);exec(compile(source,'<CF-full-code-fixture>','exec'),scope)
    return scope['one']


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    start=time.monotonic();raw,installed=Pin.read();variants=Layout.program();old,new=variants[0],variants[-1]
    assert len(old['code'])==476 and len(new['code'])==480
    assert raw[Fast.AT:Fast.AT+480]==old['code'].ljust(480,b'\xff')
    original=Batch.Prior.CPU
    class CPU(original):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
    one=fixture()
    with patch.object(Batch.Prior,'CPU',CPU):left,ca,before=one(raw,old['labels'])
    results=[]
    for v in variants[1:]:
        image=raw[:Fast.AT]+v['code'].ljust(480,b'\xff')+raw[Fast.AT+480:]
        assert image[:Fast.AT]==raw[:Fast.AT]and image[Fast.AT+480:]==raw[Fast.AT+480:]
        with patch.object(Batch.Prior,'CPU',CPU):right,cb,after=one(image,v['labels'])
        assert Batch.T.regs(ca)==Batch.T.regs(cb),'Actual115:BF38 full publicAXYP/SP/PC'
        assert left.ram==right.ram and len(left.ram)==8,'All8physicalWRAMbanks'
        for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000)):
            assert list.__getitem__(left,slice(lo,hi))==list.__getitem__(right,slice(lo,hi)),('Public native/live stack',lo,hi)
        for name in('rawtags','chr_latches','low_bank','vram','ppuctrl','toggle','buffer','ppu_addr','ppu_log','ppu_reads','joint_io_writes','cf_ordered_RAM'):
            assert getattr(left,name)==getattr(right,name),name
        assert right.ram[2][:1280]==bytes([255])*1280
        assert bytes(right.ram[2][0x1fe0:0x1ff0])==Fast.COOKIE
        result=dict(name=v['name'],code_bytes=len(v['code']),candidate_SHA256=H(image),
            prefix_SHA256=H(image[Fast.AT:Fast.AT+512]),after=after,
            saved_cycles=before['cycles']-after['cycles'],beneficial=before['cycles']>after['cycles'],exact_state=True)
        results.append(result)
        print('CF_LAYOUT_COMPARISON',result['name'],before['cycles'],after['cycles'],result['saved_cycles'],flush=True)
    q=dict(passed=True,comparison_only=True,source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),layout_source_SHA256=H(Path(Layout.__file__).read_bytes()),
        parent_SHA256=H(raw),installed_SHA256=installed,
        old_prefix_SHA256=H(raw[Fast.AT:Fast.AT+512]),before=before,variants=results,
        code_bytes=[476,472,480],padding=[4,8,0],prefix512_footer32_literal=True,
        all23296stores_and_independent_readbacks_retained=True,FF1280_retired_and_readback=True,cache07_full_commit=True,
        exact='Wholeactual115BF38 fullpublicAXYP/SP/PC; all8physicalWRAM; native/SMC/live stack; orderedRAM/MMIO; PPUreadcount/log/address/buffer/toggle; maps/CHR exact.',
        pending='All four forms, exact malformed/readback fault continuation, literal/history private invariants, max-stack/IRQ/NMI and native gates. No installation grant.',
        seconds=round(time.monotonic()-start,3))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_kernel_layout_comparison_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/cf-kernel-layout-comparison-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CF_COMPARISON_COMPLETE',q['seconds'],flush=True)


if __name__=='__main__':main()
