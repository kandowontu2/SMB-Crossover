"""Prototype history batching inside the current owned CF512B prefix.

Keep current literal/PPU loops, Elias/GetByte/wrap and fixed directory/state
literal. Indexed-Y history loops defer both pointer updates until the batch
ends; failure commits exactly the old passed-byte/fetched-byte cursors.
No production composer, extra storage, emulator or ROM file.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json,re

import compose_cf_cold_put_loops_1215 as Installed
import study_cf_cold_put_loops_1215 as Prior

Base,Stream,T,N,W=Prior.Base,Prior.Stream,Prior.T,Prior.N,Prior.W
H=Prior.H
ROOT=Path(__file__).resolve().parents[2]
PIN='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'

HISTORY='''
HistoryRun:
 tya
 tax
 ldy #0
 bit Mode
 bmi HistoryCompare
HistoryStore:
 lda ($87),y
 sta ($83),y
 iny
 dex
 bne HistoryStore
 beq HistoryDone
HistoryCompare:
 lda ($87),y
 cmp ($83),y
 bne HistoryBad
 iny
 dex
 bne HistoryCompare
HistoryDone:
 pha
 tya
 bne HistoryCommit
 inc $84
 inc $88
HistoryCommit:
 jsr HistoryAdvance
 pla
 ldx #254
 ldy #0
 jmp PutExit
HistoryBad:
 jsr HistoryAdvance
 inc $87
 bne HistoryFailed
 inc $88
HistoryFailed:
 txa
 tay
 ldx #254
 jmp VerifyFailure
HistoryAdvance:
 tya
 clc
 adc $83
 sta $83
 bcc HistoryDst
 inc $84
HistoryDst:
 tya
 clc
 adc $87
 sta $87
 bcc HistoryAdvanced
 inc $88
HistoryAdvanced:
 rts
PutExit:
 clv
 asl $82
 rts
VerifyFailure:
 clv
 pla
 pla
 clc
 rts
'''

INLINE_SUCCESS='''HistoryDone:
 tax
 tya
 beq HistoryFullPage
 clc
 adc $83
 sta $83
 bcc HistoryInlineDst
 inc $84
HistoryInlineDst:
 tya
 clc
 adc $87
 sta $87
 bcc HistoryInlineFinish
 inc $88
HistoryInlineFinish:
 txa
 ldx #254
 ldy #0
 jmp PutExit
HistoryFullPage:
 inc $84
 inc $88
 jmp HistoryInlineFinish
'''


def baseline(raw):
    # The old qualifier accepts the prior351B prefix. Normalize that exact
    # prefix in memory only, then regenerate the installed440B parent.
    assert H(raw)==PIN
    normalized=Installed.inverse(raw)
    rebuilt,labels,meta=Prior.program(normalized)
    assert rebuilt==raw and meta['code_bytes']==440
    return labels,normalized,meta


def program(raw,inline=False):
    labels,normalized,parent=baseline(raw)
    loops=Prior.LOOPS.split('HistoryRun:\n',1)[0]+HISTORY
    source=Stream.SOURCE.split('PutByte:\n',1)[0]+loops
    if inline:
        begin=source.index('HistoryDone:\n');end=source.index('HistoryBad:\n',begin)
        source=source[:begin]+INLINE_SUCCESS+source[end:]
        # Once history copying is fully inside the batch loops, every
        # remaining GetByte call is a source/bit-byte call with X=FF or FE.
        # Drop its now-unreachable indexed-history branch/body to fund the
        # inlined success commits. Keep the failure catch-up helper intact.
        assert source.count('GetByte:\n txa\n bpl History\n')==1
        source=source.replace('GetByte:\n txa\n bpl History\n','GetByte:\n')
        begin=source.index('History:\n');end=source.index('PutByte:\n',begin)
        source=source[:begin]+source[end:]
    assert source.count(' inc $86\n pha\n')==1
    source=source.replace(' inc $86\n pha\n','StreamWrap:\n inc $86\n pha\n')
    symbols=dict(Directory=Stream.DIRECTORY,Mode=Stream.MODE,SavedC=Stream.SAVED_C,
        BankIndex=Stream.BANK,Page=Stream.PAGE,Result=Stream.RESULT,Init=Stream.INIT)
    text=re.sub(r'\b(Init|Directory)\+(\d+)',lambda m:'$%04x'%(symbols[m[1]]+int(m[2])),source)
    code,new_labels=Stream.Z.Base.Asm.assemble(text,Stream.ORIGIN,symbols)
    meta=dict(parent_code_bytes=440,candidate_code_bytes=len(code),code_budget=480,inline_success=inline,
        fits=len(code)<=480,first_prefix_literal_bytes=labels['PutByte']-Stream.ORIGIN,
        source=source,labels=new_labels)
    if not inline:
        assert new_labels['PutByte']==labels['PutByte']
        keep=labels['PutByte']-Stream.ORIGIN
        assert code[:keep]==raw[Base.AT:Base.AT+keep],'Original Elias/GetByte/wrap prefix exact'
    else:
        keep=0
        meta['retired_GetByte_history_branch_and_body']=12
        meta['typed_GetByte_X_invariant']='Entry CopyInit endsXFF; every successful PutByte returnsXFE. Elias/NewOffset preserveX. Copy history-address calculation endsX0 then immediately enters batched PutByte, which never calls GetByte. Failure unwinds out of Run. Therefore all remaining GetByte calls haveXFF/FE.'
    if len(code)>480:return None,new_labels,meta
    prefix=bytearray(raw[Base.AT:Base.AT+512]);prefix[:480]=code.ljust(480,b'\xff')
    assert prefix[480:]==raw[Base.AT+480:Base.AT+512]
    image=bytearray(raw);image[Base.AT:Base.AT+512]=prefix;image=bytes(image)
    assert image[:Base.AT]==raw[:Base.AT]and image[Base.AT+512:]==raw[Base.AT+512:]
    meta.update(candidate_prefix_SHA256=H(prefix),literal_prefix_before_PutByte=keep,
        literal_loop_source_retained_with_relocated_return_and_failure_targets=True,
        directory_state_init_literal=True,compressed_art_PRG_cookie_literal=True)
    return image,new_labels,meta


def one(raw,labels):
    with T.context(),patch.object(N,'Bus',Prior.Bus),patch.object(W,'ControllerBus',Prior.Bus),patch.object(N,'NesMPU',Prior.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Prior.CPU):
        m=N.fresh(dict(W.Symbols.bundle(),raw=raw));Prior.Mount.M.fields(m)
        N.put(m,SelectedCharacter=31,FmGroups=0,CurrentPlayer=0,PlayerStatus=0,PlayerSize=1,PlayerFacingDir=1,GamePauseStatus=0)
        m.cf_ordered_RAM=[];m.cf_stores=Counter();m.cf_compares=Counter()
        _,resident=Prior.Mount.program();m.cf_mount_store=(0xce,resident['labels']['Copy']+3)
        m.cf_prefix=raw[Base.AT:Base.AT+512];m.cf_point=None
        from py65.disassembler import Disassembler
        memory=[0]*65536;memory[0xa000:0xa200]=m.cf_prefix
        d=Disassembler(Stream.Z.Base.NesMPU(memory=memory));pc=labels['PutByte'];stores=set();compares=set()
        while pc<labels['VerifyFailure']+6:
            size,text=d.instruction_at(pc)
            if text in('STA ($85,X)','STA ($83),Y'):stores.add(pc)
            if text in('CMP ($85,X)','CMP ($83),Y'):compares.add(pc)
            pc+=size
        assert len(stores)==len(compares)==2
        m.cf_store_labels=stores;m.cf_compare_labels=compares
        Prior.Mount.M.clear(m);m.cf_probe=True;c=Prior.Mount.M.invoke(m,0xbf38,115);m.cf_probe=False
        assert c.p&1 and len(m.ram)==8 and not m.blocked
        assert m.cf_stores==m.cf_compares=={1:8192,2:6912,3:8192}
        return m,c,dict(cycles=c.processorCycles,PPUDATA_reads=m.ppu_reads,AXYP_SP=T.regs(c),
            exact_stores_by_bank=dict(m.cf_stores),exact_readbacks_by_bank=dict(m.cf_compares))


def run(output,inline=False):
    raw=T.ROM.read_bytes();assert H(raw)==PIN
    image,labels,meta=program(raw,inline)
    result=dict(passed=False,source_only=True,production_edits=False,source_qualified=False,
        Mesen=False,ROM_files=0,allocation_granted=False,parent_SHA256=H(raw),program=meta,
        source_SHA256=H(Path(__file__).read_bytes()),CPU_attempted=False)
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_cold_batch_inline_prototype_1215'if inline else'CF_cold_batch_prototype_1215']=result
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();print('CF_BATCH_LAYOUT '+json.dumps({k:meta[k]for k in('parent_code_bytes','candidate_code_bytes','code_budget','fits')}),flush=True)
    if image is None:
        result['constraint']='Exceeds exact480B code arena before fixedA1E0 directory; no extra storage granted'
        save();return result
    old_labels,_,_=baseline(raw)
    a,ca,left=one(raw,old_labels);b,cb,right=one(image,labels)
    assert T.regs(ca)==T.regs(cb),'Whole actual115BF38 public return'
    native=[i for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,('Persistent native/SMC/live stack',native[:32])
    assert a.ram==b.ram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.low_bank==b.low_bank
    assert a.vram==b.vram and a.ppuctrl==b.ppuctrl and a.toggle==b.toggle and a.buffer==b.buffer and a.ppu_addr==b.ppu_addr
    assert a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads and a.joint_io_writes==b.joint_io_writes
    assert a.cf_ordered_RAM==b.cf_ordered_RAM,'All private writes, FF and full header literal; authenticated mounted code only normalized'
    result.update(passed=True,CPU_attempted=True,candidate_SHA256=H(image),parent=left,candidate=right,
        saved_cycles=left['cycles']-right['cycles'],whole115BF38_public_and_persistent_state_exact=True,
        all23296_stores_and_independent_readbacks_retained=True,
        scope='Positive whole constructor only; leaf fullAXYP/privatecursor/failure/IRQ/NMI qualification remains pending. History batched; literals/PPU-wrap unchanged.')
    assert T.ROM.read_bytes()==raw
    save();print('CF_BATCH_POSITIVE '+json.dumps({k:result[k]for k in('passed','saved_cycles','parent','candidate')}),flush=True)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--inline',action='store_true');a=ap.parse_args();run(a.output,a.inline)
