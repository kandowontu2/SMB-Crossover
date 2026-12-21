"""Separate CF472 descendant: keep Elias accumulator in A between refills."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,time
import compose_cf_history_fallthrough_1221 as Parent
import check_cf_literal_batch_positive_1221 as Fixture
import music_source_pin_1221 as Pin

Batch,Stream=Fixture.Batch,Fixture.Stream
H=lambda b:sha256(b).hexdigest()
PARENT_SOURCE_SHA='db1b03c355f3483a8d83a202a837a437d98a478145bf0379bf0ec11928b442b3'


def program():
    assert H(Path(Parent.__file__).read_bytes())==PARENT_SOURCE_SHA
    old,oldlabels=Parent.program()[1]
    _,_,base,symbols=Parent.Frozen.parent();source=Parent.Frozen.sources(base)[0]
    start=source.index('EliasLoop:\n');end=source.index('StreamWrap:\n',start)
    previous=source[start:end]
    refill=previous.split(' bne EliasSkip\n',1)[1].split('EliasSkip:\n',1)[0]
    assert refill.startswith(' lda $2007\n')and refill.endswith(' sta $82\n')
    changed='''GetElias:
 asl $82
GetEliasPost:
 beq EliasRefill
EliasSkip:
 tya
 bcs EliasLoop
 rts
EliasLoop:
 asl $82
 rol
 asl $82
 bne EliasReady
 tay
EliasRefill:
'''+refill+''' tya
EliasReady:
 bcs EliasLoop
 tay
 rts
'''
    source=source[:start]+changed+source[end:]
    dead=' bpl CopyInit\n dex\nLiteral:\n';assert source.count(dead)==1
    source=source.replace(dead,' bpl CopyInit\nLiteral:\n')
    code,labels=Stream.Z.Base.Asm.assemble(source,Stream.ORIGIN,symbols)
    return (old,oldlabels),(code,labels),dict(old_code_bytes=472,new_code_bytes=len(code),budget=480,
        new_storage=0,read_refill_opcodes_literal=True,
        funding='Existing8FF padding plus removal of post-CopyInit DEX: XFF/FE is unread through initial Literal/GetElias/Post/Loop/StreamWrap until PutByte setsXFE. Entry eventually restores publicX; no header/source/directory/atlas changes.',
        algorithm='A retains partial Elias value through nonrefilling prefix/data iterations; saveY only before loop refill, restoreA after refill, publishY at return. Initial GetElias/Post use incomingY; specialized EliasLoop uses existing A==Y seed.',
        source_SHA256=H(source.encode()))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();started=time.monotonic()
    raw,installed=Pin.read();raw=Parent.compose(raw);(old,oldlabels),(code,labels),meta=program()
    assert len(code)==480 and raw[Parent.AT:Parent.AT+480]==old
    image=raw[:Parent.AT]+code+raw[Parent.AT+480:]
    assert image[:Parent.AT]==raw[:Parent.AT]and image[Parent.AT+480:]==raw[Parent.AT+480:]
    original=Batch.Prior.CPU
    class CPU(original):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
    one=Fixture.fixture()
    with patch.object(Batch.Prior,'CPU',CPU):left,ca,before=one(raw,oldlabels);right,cb,after=one(image,labels)
    assert Batch.T.regs(ca)==Batch.T.regs(cb),'Whole115BF38 publicAXYP/SP/PC'
    assert left.ram==right.ram and len(left.ram)==8
    for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000)):
        assert list.__getitem__(left,slice(lo,hi))==list.__getitem__(right,slice(lo,hi)),('Native/SMC/live stack',lo,hi)
    for name in('rawtags','chr_latches','low_bank','vram','ppuctrl','toggle','buffer','ppu_addr','ppu_log','ppu_reads','joint_io_writes','cf_ordered_RAM'):
        assert getattr(left,name)==getattr(right,name),name
    assert right.ram[2][:1280]==bytes([255])*1280
    assert bytes(right.ram[2][0x1fe0:0x1ff0])==Parent.Frozen.Fast.COOKIE
    q=dict(passed=True,positive_only=True,source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_source_SHA256=PARENT_SOURCE_SHA,
        parent_SHA256=H(raw),candidate_SHA256=H(image),installed_input_SHA256=installed,
        old_prefix_SHA256=H(raw[Parent.AT:Parent.AT+512]),new_prefix_SHA256=H(image[Parent.AT:Parent.AT+512]),
        layout=meta,labels=labels,before=before,after=after,saved_cycles=before['cycles']-after['cycles'],
        beneficial=before['cycles']>after['cycles'],
        exact='Whole115BF38 fullpublicAXYP/SP/PC; all8WRAM; native/SMC/live stack; orderedRAM/MMIO; PPUreads/log/address/buffer/toggle; maps/CHR;23296stores+independentcompares; full1280FF retirement/readback; cache07 exact.',
        pending='Positive only. Three Elias entry contracts/raw return flags, refill and overflow/failure boundaries, postCopyInit X lifetime, all four forms/faults/actual reached ISR/native remain pending.',
        seconds=round(time.monotonic()-started,3))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_Elias_accumulator_positive_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/cf-elias-accumulator-positive-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CF_ELIAS_ACCUMULATOR',meta,before['cycles'],after['cycles'],q['saved_cycles'],q['seconds'],flush=True)


if __name__=='__main__':main()
