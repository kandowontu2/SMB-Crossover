"""Private same512B CF source-reader inlining; no ROM writer or emulator.

Two remaining GetByte callers inline the original nonwrapping PPU read.
StreamWrap remains shared. Move the existing failure tail to fall through,
funding the exact476->480-byte change before the unchanged A1E0 directory.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,re,time
import compose_cf_cold_batch_1215 as Parent
import study_cf_cold_batch_1215 as Batch

H=lambda b:sha256(b).hexdigest()
Stream,Prior=Parent.Stream,Parent.Prior
AT=Parent.AT


def sources():
    source=Stream.SOURCE.split('PutByte:\n',1)[0]+Prior.LOOPS.split('HistoryRun:\n',1)[0]+Parent.Prototype.HISTORY
    start=source.index('HistoryDone:\n');end=source.index('HistoryBad:\n',start)
    source=source[:start]+Parent.Prototype.INLINE_SUCCESS+source[end:]
    assert source.count('GetByte:\n txa\n bpl History\n')==1
    source=source.replace('GetByte:\n txa\n bpl History\n','GetByte:\n')
    start=source.index('History:\n');end=source.index('PutByte:\n',start)
    source=source[:start]+source[end:]
    assert source.count(' inc $86\n pha\n')==1
    source=source.replace(' inc $86\n pha\n','StreamWrap:\n inc $86\n pha\n')
    old=source
    assert source.count(' jsr GetByte\n')==2
    for i in range(2):
        source=source.replace(' jsr GetByte\n',f''' lda $2007
 inc $85
 bne SourceInline{i}
 jsr StreamWrap
SourceInline{i}:
''',1)
    fast='GetByte:\n lda $2007\n inc $85\n bne GetExit\n'
    assert source.count(fast)==1;source=source.replace(fast,'')
    failure='VerifyFailure:\n clv\n pla\n pla\n clc\n rts\n'
    assert source.count(failure)==1;source=source.replace(failure,'')
    target='HistoryFailed:\n txa\n tay\n ldx #254\n jmp VerifyFailure\n'
    assert source.count(target)==1
    source=source.replace(target,target.replace(' jmp VerifyFailure\n',failure))
    return old,source


def programs():
    original=Parent.program()[0][1];prefixes=[];layouts=[]
    symbols=dict(Directory=Stream.DIRECTORY,Mode=Stream.MODE,SavedC=Stream.SAVED_C,
        BankIndex=Stream.BANK,Page=Stream.PAGE,Result=Stream.RESULT,Init=Stream.INIT)
    for source,size in zip(sources(),(476,480)):
        text=re.sub(r'\b(Init|Directory)\+(\d+)',lambda m:'$%04x'%(symbols[m[1]]+int(m[2])),source)
        code,labels=Stream.Z.Base.Asm.assemble(text,Stream.ORIGIN,symbols)
        assert len(code)==size and size<=480,(len(code),size)
        prefix=bytearray(original);prefix[:480]=code.ljust(480,b'\xff')
        assert prefix[480:]==original[480:]
        prefixes.append(bytes(prefix));layouts.append(dict(labels=labels,code_bytes=size))
    assert prefixes[0]==original
    return tuple(prefixes),tuple(layouts)


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168
    (old,new),_=programs();actual=raw[AT:AT+512]
    assert actual in(old,new),'Exact current CF476 or proposed CF480 prefix'
    assert H(raw[AT+512:AT+24576])==Parent.TAIL_SHA
    assert all(raw[at:at+16]==Parent.COOKIE for at in Parent.COOKIE_SITES)
    target=old if reverse else new
    return raw if actual==target else raw[:AT]+target+raw[AT+512:]


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)


def run(output):
    started=time.monotonic();raw=Batch.T.ROM.read_bytes()
    (old,new),(before,after)=programs();image=compose(raw)
    assert inverse(image)==raw and compose(image)==image and inverse(raw)==raw
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,source_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        code_bytes_before_after=[476,480],prefix_bytes=512,directory_state_init_fixed=[0xa1e0,0xa200],
        new_storage=0,new_SMC=False,stream_body_shot_cookie_literal=True,
        old_prefix_SHA256=H(old),new_prefix_SHA256=H(new),labels=after['labels'],
        ownership='Only current existing512B prefix, codebeforeA1E0; no prefix768/expandedmount/newbank lease.',
        local_inverse_without_installed_parent=True)
    outer['CF_cold_source_fast_positive_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();print('CF_SOURCE_FAST_FIT',json.dumps({k:q[k]for k in('code_bytes_before_after','new_prefix_SHA256','candidate_SHA256')},separators=(',',':')),flush=True)
    a,ca,left=Batch.one(raw,before['labels']);b,cb,right=Batch.one(image,after['labels'])
    assert Batch.T.regs(ca)==Batch.T.regs(cb),'Whole actual115BF38 raw return'
    indices=[i for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000))for i in range(lo,hi)]
    assert all(list.__getitem__(a,i)==list.__getitem__(b,i)for i in indices),'Native/SMC/live stack'
    assert a.ram==b.ram and len(a.ram)==8
    for name in('rawtags','chr_latches','low_bank','vram','ppuctrl','toggle','buffer','ppu_addr','ppu_log','ppu_reads','joint_io_writes','cf_ordered_RAM'):
        assert getattr(a,name)==getattr(b,name),('Whole constructor state/order',name)
    saved=left['cycles']-right['cycles'];assert saved>0
    q.update(passed=True,whole_constructor_positive=True,parent=left,candidate=right,saved_cycles=saved,
        exact='Whole actual115BF38 rawAXYP/SP/PC, all8WRAM/native live33SMC/stack, all23296 stores and independentreadbacks, orderedprivate/MMIO/PPU traffic/cursors/maps exact. Mounted executable bytes normalized only duringtemporaryprefixcopy; all1280FF restoration/headercommit retained.',
        scope='Positivefit/wholecost only; privateleaf flags/firstfailure/retire/retry/ISR and rootnative remain pending.',
        seconds=round(time.monotonic()-started,3))
    save();print('CF_SOURCE_FAST_POSITIVE',json.dumps({k:q[k]for k in('passed','saved_cycles','parent','candidate','seconds')},separators=(',',':')),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);run(ap.parse_args().output)
