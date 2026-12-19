"""Private size-first Gimmick cache-only lives prewarm; no ROM output.

Reuse the existing guarded HOST and exact clock-cache miss routine. The
new leaf is only a prototype in the Gimmick adapter's decoded padding;
encoded fit/ownership is reported before any production transform exists.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_lives_entry_music_source_1215 as Binding
import compose_gimmick_audio_lag_1214 as G
import compose_kirby_smb3_host_1211 as Joint

H=lambda b:sha256(b).hexdigest()
START,END=0xdac9,0xdc00
PAGES=(22,24,25,23,29,40)
SOURCE='''
 php
 pha
 txa
 pha
 tya
 pha
 lda $0771
 cmp #1
 bne Done
 lda $0773
 cmp #1
 bne Done
 lda $073f
 cmp #7
 bne Done
 lda $de31
 bne Done
 ldx $de50
 cpx #6
 bcs Done
 lda PrimePages,x
 sta $de51
 tay
 lda $deb0,y
 bpl Done
 jsr PrimeRead
 ; Retire this one-shot hook while still inside the guarded host.
 lda $de50
 cmp #6
 bne Done
 lda #$04
 sta $df3d
 lda #$d8
 sta $df3e
Done:
 pla
 tay
 pla
 tax
 pla
 plp
 jmp $d804
PrimeRead:
 php
 jmp $d644
PrimePages:
 .byte 22,24,25,23,29,40
'''


def prototype(raw):
    banks,directory=Binding.current_banks(raw);a,b=banks
    assert b[START-0xc000:END-0xc000]==bytes(END-START)
    built=Joint.Kirby.V1.assemble('.segment "PRIME"\n'+SOURCE,{'PRIME':(START,END-START)})
    helper,labels=bytes(built['images']['PRIME']),built['symbols']
    assert START+len(helper)<=END,len(helper)
    out=bytearray(b);host=out[0x1f00:0x1ff0];call=bytes.fromhex('2004d8')
    assert host.count(call)==1
    at=0x1f00+host.index(call);assert at==0x1f3c
    out[at:at+3]=bytes((0x20,START&255,START>>8))
    out[START-0xc000:START-0xc000+len(helper)]=helper
    target=(a,bytes(out));oldpacked=tuple(map(G.F.encode,banks));newpacked=tuple(map(G.F.encode,target))
    assert sum(map(len,oldpacked))==10933
    return target,dict(source_only=True,Mesen=False,ROM_files=0,qualified=False,
        current_SHA256=H(raw),old_bank_SHA256=list(map(H,banks)),new_bank_SHA256=list(map(H,target)),
        directory=directory,helper_CPU=[START,START+len(helper)],helper_bytes=len(helper),helper_SHA256=H(helper),
        HOST_call_CPU=0xc000+at,old_call=call.hex(),new_call=out[at:at+3].hex(),labels=labels,
        page_ids=list(PAGES),old_encoded_bytes=list(map(len,oldpacked)),new_encoded_bytes=list(map(len,newpacked)),
        existing_fragment_capacity=10936,encoded_growth=sum(map(len,newpacked))-sum(map(len,oldpacked)),
        fits_existing_fragments=sum(map(len,newpacked))<=10936,
        source_SHA256=H(Path(__file__).read_bytes()),
        semantic_intent='Before unchanged Frame, exactAXYP-saving leaf checks actualGame1/Task1/Screen7/Active0; select one missing warm page fromNext0..5; use existingCacheMiss under existingHOST NMI/IRQ guard, thenrestoreAXYP andtailFrame. Existing page-slot lookup prevents duplicate cache aliases. No cue request, GmMusic or source-state initializer is called.',
        pending='Decoded padding ownership and all reader closure, encoded fit/funding, cache-only output/state/ABI/current callers/NMI bounds and native validation. No producer allocation or source-qualified claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    _,q=prototype(Binding.ROM.read_bytes());path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['Gimmick_lives_prewarm_size_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('GIMMICK_LIVES_PREWARM_SIZE',json.dumps({k:q[k]for k in('helper_bytes','HOST_call_CPU','old_encoded_bytes','new_encoded_bytes','encoded_growth','existing_fragment_capacity','fits_existing_fragments')}),flush=True)


if __name__=='__main__':main()
