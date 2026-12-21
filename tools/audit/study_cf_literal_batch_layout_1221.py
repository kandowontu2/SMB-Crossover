"""Bounded current-CF literal batch layout; source-only, no ROM writer."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import profile_cf480_cold_1221 as Profile

Current,Stream,Fast,Pin=Profile.Current,Profile.Stream,Profile.Fast,Profile.Pin
H=lambda b:sha256(b).hexdigest()


def parent():
    captured=[];original=Stream.Z.Base.Asm.assemble
    def capture(*args,**kwargs):
        captured.append((args,kwargs));return original(*args,**kwargs)
    with patch.object(Stream.Z.Base.Asm,'assemble',capture):code,labels=Current.program()
    assert len(captured)==1
    args,kwargs=captured[0]
    return code,labels,args[0],args[2]


def once(source,old,new):
    assert source.count(old)==1,(old,source.count(old))
    return source.replace(old,new)


def sources(source):
    # Place the success-only history block at its sole direct entry and
    # continuation, eliminating both JMPs. Keep the full-page test local.
    lo=source.index('HistoryRun:\n');hi=source.index('HistoryBad:\n',lo)
    history=source[lo:hi]
    history=once(history,' tya\n beq HistoryFullPage\n',
        ' tya\n bne HistoryPartial\n inc $84\n bne HistoryInlineFinish\nHistoryPartial:\n')
    history=once(history,' jmp CopyDone\n','')
    history=once(history,'HistoryFullPage:\n inc $84\n jmp HistoryInlineFinish\n','')
    # Failure remains beside the literal loop; expand its now-distant edge.
    history=once(history,' bne HistoryBad\n',
        ' beq HistoryMatched\n jmp HistoryBad\nHistoryMatched:\n')
    moved=source[:lo]+source[hi:]
    moved=once(moved,' jmp HistoryRun\nCopyDone:\n',history+'CopyDone:\n')
    # Literal count is X; Y is an ascending output index. Source wrap is
    # unchanged. Both success and mismatch commit the exact destination.
    result=once(moved,'PutByte:\n ldx #254\n','PutByte:\n tya\n tax\n ldy #0\n')
    result=once(result,' bpl CopyInit\n dex\nLiteral:\n',' bpl CopyInit\nLiteral:\n')
    # Successful literals publish the next Elias seed directly. History
    # continues to enter NewOffset with Y0 and takes its original INY.
    result=once(result,'LiteralDone:\n bcs NewOffset\n iny\n',
        'LiteralDone:\n bcs NewOffsetReady\n')
    result=once(result,'NewOffset:\n iny\n','NewOffset:\n iny\nNewOffsetReady:\n')
    for op,kind in(('sta','Store'),('cmp','Compare')):
        result=once(result,f' {op} ($85,x)\n',f' {op} ($83),y\n')
        result=once(result,f' inc $83\n bne Literal{kind}Next\n inc $84\nLiteral{kind}Next:\n dey\n',
            f'Literal{kind}Next:\n iny\n dex\n')
    result=once(result,' bne VerifyFailure\n',' bne LiteralBad\n')
    assert result.count(' jmp PutExit\n')==2
    result=result.replace(' jmp PutExit\n',' jmp LiteralCommit\n')
    result=once(result,'HistoryBad:\n','LiteralBad:\n jsr LiteralAdvance\n jmp HistoryFailed\nHistoryBad:\n')
    result=once(result,'HistoryFailed:\n txa\n tay\n ldx #254\n','HistoryFailed:\n txa\n tay\n')
    advance=''' tya
 clc
 adc $83
 sta $83
 bcc HistoryDst
 inc $84
HistoryDst:
'''
    result=once(result,'HistoryAdvance:\n'+advance,
        'HistoryAdvance:\n jsr LiteralAdvance\nHistoryDst:\n')
    literal_advance=advance.replace('HistoryDst','LiteralAdvanced')+' rts\n'
    result=once(result,'PutExit:\n asl $82\n jmp LiteralDone\n',
        'LiteralAdvance:\n'+literal_advance+'''LiteralCommit:
 tya
 bne LiteralPartial
 inc $84
LiteralPartial:
 jsr LiteralAdvance
 ldy #1
 asl $82
 jmp LiteralDone
''')
    return moved,result


def program():
    old,oldlabels,source,symbols=parent();variants=[]
    for name,text in zip(('current','history_fallthrough','literal_batch'),(source,*sources(source))):
        code,labels=Stream.Z.Base.Asm.assemble(text,Stream.ORIGIN,symbols)
        variants.append(dict(name=name,code=code,labels=labels,source=text))
    assert old==variants[0]['code'].ljust(480,b'\xff')
    return variants


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw,installed=Pin.read();variants=program()
    assert raw[Fast.AT:Fast.AT+480]==variants[0]['code'].ljust(480,b'\xff')
    assert H(raw[Fast.AT+512:Fast.AT+24576])==Fast.TAIL_SHA
    rows=[dict(name=v['name'],code_bytes=len(v['code']),padding=480-len(v['code']),
        fits=len(v['code'])<=480,code_SHA256=H(v['code']),source_SHA256=H(v['source'].encode()),labels=v['labels'])for v in variants]
    q=dict(passed=all(v['fits']for v in rows),layout_only=True,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),installed_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),variants=rows,
        prefix=512,footer=[0xa1e0,0xa200],temporary_RAM2=[0xc000,0xc500],new_allocation=0,
        source_read_wrap_unchanged=True,compressed_streams_art_cookies_unchanged=True,
        pending='Actual constructor/fault/interrupt comparisons. Changed temporary X/Y and batched destination cursors need typed continuation proof; helper stack depth grows two bytes during cursor commit.')
    receipt=a.output/'receipt.json';outer=json.loads(receipt.read_bytes());outer['CF_literal_batch_layout_1221']=q
    receipt.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/cf-literal-batch-layout-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('CF_LITERAL_LAYOUT',[(v['name'],v['code_bytes'],v['padding'])for v in rows],flush=True)


if __name__=='__main__':main()
