"""Rejected contiguous/ungated layout control; no composer or ROM output.

EXT488 exceeds the466-byte runtime envelope and must never be mounted.
The unconditional wait is not a qualified producer outside its typed cuts.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_jay_pre_lives_constructors_1215 as Profile
import compose_zelda2_loader_workspace_1214 as W
import study_music_fetch_1215 as F
import study_cf_main_hot_lag_1214 as Hot

H=lambda b:sha256(b).hexdigest()


def replace(text,old,new):
    assert text.count(old)==1,('Expected one source sequence',old,text[text.find('Extended:'):text.find('Fetch:')])
    return text.replace(old,new,1)


def current_source(raw):
    normalized=F.restore(raw);captured=[];original=W.Routes.S.M.assemble
    def take(text,layout):captured.append((text,layout));return original(text,layout)
    with patch.object(W.Routes.S.M,'assemble',take):obj=W.relocated_object(W.directories(normalized,True))
    text,layout=captured[-1]
    text=replace(text,'Fetch:\n lda $da26\n ora $da27\n bne Read\n','Fetch:\n lda $da26\n bne ReadByte\n lda $da27\n bne BorrowHigh\n')
    text=replace(text,'Read:\n lda $2007\n pha\n lda $da26\n bne Skip\n dec $da27\nSkip:\n dec $da26\n pla\n rts','Read:\n lda $da26\n bne ReadByte\nBorrowHigh:\n dec $da27\nReadByte:\n dec $da26\n lda $2007\n rts')
    assembled=original(text,layout)
    assert raw[W.Routes.S.M.off(14,0xa2ec):W.Routes.S.M.off(14,0xa580)]==assembled['images']['HOOK']
    assert raw[W.EXT:W.EXT+512]==(assembled['images']['EXT']+assembled['images']['AUX']).ljust(512,b'\0')
    return text,layout,assembled


def prototype(raw):
    text,layout,before=current_source(raw);a=W.Routes.S.M.assemble
    waiter=a(Profile.WAIT_SOURCE,{'WAIT':(0xd900,225)})
    assert len(waiter['images']['WAIT'])==67
    text=replace(text,'Index: .byte 0\n','')
    text=replace(text,' ldx Index\n','Index:\n ldx #0\n')
    text=text.replace(' sta Index\n',' sta Index+1\n').replace(' inc Index\n',' inc Index+1\n')
    old=''.join(' lda #'+part+'Fetch\n'+''.join(f' sta ReadSite{i}+{off}\n'for i in range(4))for off,part in((1,'<'),(2,'>')))
    text=replace(text,old,' lda #<Fetch\n sta Reader+1\n lda #>Fetch\n sta Reader+2\n')
    for i in range(4):text=replace(text,f'ReadSite{i}:\n jsr $d9e1',f'ReadSite{i}:\n jsr Reader')
    text=replace(text,'StreamStart:','Reader:\n jmp $d9e1\nStreamStart:')
    text=replace(text,'LegacyRoute:\n tax\n lda #0\n sta $da26\n sta $da27\n sta $da2b\n txa\n pha\n','LegacyRoute:\n stx $da26\n stx $da27\n stx $da2b\n tax\n pha\n')
    old='Extended:\n pha\n tax\n lda StreamStart-6,x\n and #$7f\n sta Index+1'
    text=replace(text,old,'Extended:\n pha\n stx $da26\n stx $da27\n tax\n lda StreamStart-6,x\n and #$7f\n sta Index+1')
    # The explicit zero initialization followed the reader-selection writes.
    ext,tail=text.split('Extended:',1);body,rest=tail.split('Fetch:',1)
    body=replace(body,' lda #0\n sta $da26\n sta $da27\n','')
    text=ext+'Extended:'+body+'Fetch:'+rest
    stage='''Dispatch:
 lda #2
 sta $5130
 lda #243
 sta $5127
 sta $512b
 lda #31
 sta $2006
 lda #187
 sta $2006
 lda $2007
 ldx #67
MountWait:
 lda $2007
 sta $d8ff,x
 dex
 bne MountWait
DispatchPacket:
'''
    text=replace(text,'Dispatch:\n',stage)
    text=replace(text,'OldDecode:\n sta $5113\n','OldDecode:\n sta $5113\n sta ActiveBank+1\n')
    text=replace(text,' inc $01\n lda $01\n cmp #$80\n',' inc $01\n jsr WaitNormalNMI\n lda $01\n cmp #$80\n')
    # No source or runtime address is installed by this layout study.
    declarations=''.join(f'{k}=${v:04x}\n'for k,v in waiter['symbols'].items())
    after=a(declarations+text,dict(layout,EXT=(0xda2c,512),AUX=(0xd767,25)))
    return dict(before=before,after=after,source=text,waiter=waiter)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=Profile.Joined.joined.pending.Inputs.S.T.ROM.read_bytes();obj=prototype(raw)
    before,after=obj['before'],obj['after'];sizes=lambda o:{k:len(v)for k,v in o['images'].items()}
    tail=1048592+755*1024+955
    q=dict(layout_only=True,allocation_granted=False,mounted=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        status='REJECTED_CONTIGUOUS_EXT_OVERLAPS_ZELDA_AND_UNGATED_WAIT',
        rejection=['EXT488 exceeds exact466-byte DA2C..<DBFE runtime grant and overlaps live DC00 score.',
            'Page wait lacks explicit Mode0/menu2/empty queue admission; MusicTest/game/nonempty paths are not qualified.'],
        before_sizes=sizes(before),after_sizes=sizes(after),source_payload_bytes=len(after['images']['EXT'])+len(after['images']['AUX']),
        proposed_RAM=[0xd900,0xd943],proposed_source=[755,955,1024],exact_source_preimage=raw[tail:tail+69].hex(),
        waiter_bytes=len(obj['waiter']['images']['WAIT']),waiter_SHA256=H(obj['waiter']['images']['WAIT']),
        symbols=after['symbols'],waiter_symbols=obj['waiter']['symbols'],source=obj['source'],waiter_source=Profile.WAIT_SOURCE)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_page_wait_layout_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('MUSIC_WAIT_LAYOUT',q['before_sizes'],q['after_sizes'],q['source_payload_bytes'],flush=True)


if __name__=='__main__':main()
