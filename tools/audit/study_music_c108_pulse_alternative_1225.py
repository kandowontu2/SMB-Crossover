"""C108 source-only alternative: assemble and bind, never execute/install.

This consumes the existing206B cooperative-loading child instead of the
private coroutine frontend. It must never be composed over that frontend.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_awindow_outputs_1225 as A
import study_music_continuous_pulse_layout_1225 as PulseLayout

H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_pulse_alternative_layout_1225'
PULSE='''Pulse:
 sty $0139
 lda $0779
 sta $2000
 jmp Fetch
'''
HELPER='''
.segment "HELPER"
MusicPrepare:
 txa
 jsr MusicGate
 sta ReadSite0+1
 cmp #<Pulse
 bne CommonPrepare
 inc $0775
CommonPrepare:
 lda #0
 sta $da26
 sta $da27
 lda StreamStart-6,x
 pha
 and #$7f
 sta Index+1
 lda #<Refill
 sta RefillCall+1
 lda #>Refill
 sta RefillCall+2
 pla
 ldx #$8e
 rts
MusicExit:
 lda ReadSite0+1
 cmp #<Pulse
 bne BlockingExit
 lda $0779
 and #$7b
 sta $2000
 lda #$ff
 sta $0139
 dec $0775
 lda #$1e
 sta $077a
BlockingExit:
 ldx #$8e
 stx $0145
 rts
'''
ENTRY='''Extended:
 pha
 tax
 lda #$ec
 sta $5115
 jsr MusicPrepare
 stx $5115
SelectorSave:
 pha
 lda #5
'''
EXIT='''Single:
 lda #$ec
 sta $0145
 sta $5115
 jsr MusicExit
 stx $5115
Loaded:
'''


def replace(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new,1)


def program():
    parent=A.program();text=parent['source'];asm=A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    text=replace(text,'''Copy:
 lda ($06),y
 sta ($04),y
 iny
 dex
 beq Advance
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Copy
''','''Copy:
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Copy
''')
    text=replace(text,'NewTag:\nExtended:\n',PULSE+'NewTag:\nExtended:\n')
    old='''Extended:
 pha
 stx $da26
 stx $da27
 tax
 lda StreamStart-6,x
SelectorSave:
 pha
 and #$7f
 sta Index+1
 lda #<Refill
 sta RefillCall+1
 lda #>Refill
 sta RefillCall+2
 lda #5
'''
    text=replace(text,old,ENTRY);text=replace(text,'Single:\nLoaded:\n',EXIT)
    gate=PulseLayout.GATE.replace('.segment "GATE"\nPulseGate:','MusicGate:').replace('Refuse','MusicRefuse')
    source=text+HELPER+gate;layout=dict(parent['layout'],HELPER=(0xaf32,206));obj=asm(source,layout);z=obj['symbols']
    sizes={k:len(v)for k,v in obj['images'].items()}
    assert sizes['EXT']==463 and sizes['AUX']==24 and sizes['SPLIT']==19 and sizes['HELPER']<=206
    assert z['MusicPrepare']==0xaf32 and z['Pulse']>>8==z['Fetch']>>8
    for label in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert z[label]==parent['after']['symbols'][label],label
    assert z['MusicGate']+45==0xaf32+sizes['HELPER']
    assert [r['op']for r in obj['instructions']if z['Next']<=r['pc']<z['ReadSite0']]==['LDY']
    return dict(parent=parent,obj=obj,source=source,layout=layout,sizes=sizes)


def local_records(raw,p):
    grant=json.loads((A.ROOT/'docs/qa/allocations/jay-lives-c108-tail-1215.json').read_bytes())
    start,end=grant['file_half_open'];before=raw[start:end]
    assert len(before)==206 and before==bytes([255])*206 and H(before)==grant['required_preimage_SHA256']
    assert (start,end)==(16+108*8192+0xf32,16+108*8192+0x1000)
    hook_start=16+14*8192+0x2ec;hook=bytearray(raw[hook_start:hook_start+660])
    for name,(pc,size)in p['parent']['layout'].items():
        if name in('EXT','AUX','SPLIT'):continue
        data=p['obj']['images'][name];at=pc-0xa2ec;hook[at:at+size]=data.ljust(size,b'\xea')
    source_at,expected,_=p['parent']['record'];assert raw[source_at:source_at+512]==expected
    obj=p['obj']['images']
    packet=(obj['EXT'].ljust(466,b'\0')+obj['AUX'].ljust(25,b'\0')[::-1]+obj['SPLIT'][::-1]).ljust(512,b'\0')
    assert len(packet)==512 and packet[510:]==raw[source_at+510:source_at+512]
    records=[(hook_start,raw[hook_start:hook_start+660],bytes(hook)),
        (start,before,obj['HELPER'].ljust(206,b'\xff')),(source_at,expected,packet)]
    return sorted(records),grant


def apply(raw,records,reverse=False):
    result=bytearray(raw)
    for at,old,new in records:
        before,after=(new,old)if reverse else(old,new)
        assert len(before)==len(after)and result[at:at+len(before)]==before
        result[at:at+len(after)]=after
    return bytes(result)


def append(path,q):
    old=path.read_bytes();outer=json.loads(old);assert KEY not in outer
    end=old.rfind(b'}');assert end>=0 and not old[end+1:].strip()
    extra=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    new=old[:end]+(b','if outer else b'')+extra+old[end:]
    temp=path.with_name('receipt.c108.tmp');temp.write_bytes(new);temp.replace(path)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==A.PIN
    p=program();records,grant=local_records(raw,p);image=apply(raw,records);assert apply(image,records,True)==raw
    at,end=grant['file_half_open'];bank=16+108*8192
    assert image[bank:at]==raw[bank:at]and image[end:bank+8192]==raw[end:bank+8192]
    z=p['obj']['symbols'];s=p['sizes']
    q=dict(source_only=True,layout_only=True,source_qualified=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        parent_layout_source_SHA256=H(Path(A.__file__).read_bytes()),gate_source_module_SHA256=H(Path(PulseLayout.__file__).read_bytes()),
        sizes=s,EXT_unused=466-s['EXT'],helper_used=s['HELPER'],helper_unused=206-s['HELPER'],source_used=510,source_reserved_literal=2,
        helper_entry_bytes=z['MusicExit']-z['MusicPrepare'],helper_exit_bytes=z['MusicGate']-z['MusicExit'],gate_bytes=45,
        helper_hex=p['obj']['images']['HELPER'].hex(),helper_SHA256=H(p['obj']['images']['HELPER']),
        exact_full206_FF_preimage=True,required_preimage_SHA256=grant['required_preimage_SHA256'],
        exact_local_inverse=True,C108_core_below_CF32_literal=True,C108_raw_D000_up_literal=True,
        mutually_exclusive_with_private_coroutine_frontend=True,all_public_entry_addresses_fixed=True,
        A62_original_full_constructor_unchanged=True,D800_unchanged=True,
        C4_entry_loan_bytes=11,C4_exit_loan_bytes=14,Pulse_bytes=12,scalar_Copy_bytes=8,
        symbols={k:z[k]for k in('Dispatch','NewTag','Extended','SelectorSave','SelectorPop','Single','Loaded','Pulse','Fetch','Refill','Index','RefillCall','Next','ReadSite0','MusicPrepare','CommonPrepare','MusicExit','BlockingExit','MusicGate','MusicRefuse')},
        images_SHA256={k:H(v)for k,v in p['obj']['images'].items()},
        records=[dict(file_start=x,before_SHA256=H(b),after_SHA256=H(c),bytes=len(b))for x,b,c in records],
        pulse_first_use='Next LDY#0 immediately precedes ReadSite0 JSR; only admitted targetPulse uses STY0139. JSR does not alterY. Native IRQ/NMI preservation between these heads remains unqualified.',
        common_prep='Xtag indexes rawSelector before return; DA26/27 zero, Index lower7 and RefillCall target initialized. ArawSelector returned for C4 PHA. X8E restores physicalA14 and is only preserved by TXA/PHA/PLA/TAX in first Refill before tokenTAX overwrites it. Source proof only.',
        entry_map='C4 executes initial physicalA108 loan while hardwareNMIoff/I1 and nativeAshadow8E unchanged. Helper restoresX8E; C4 STX5115 restoresphysicalA14 beforeDecode/firstPulse.',
        exit_map='C4 publishesCurrentBankEC then physicalA108 beforeMusicExit. If admitted, helper disableshardwareNMI first, restores0139FF/Disable0/Mirror1E, then publishesCurrentBank8E and returnsX8E for C4 physicalA14 restoration. Every transient reached-head cut pending.',
        source=p['source'],pending=['Root layout review before any execution. Refreshed current full C108 reader closure.',
            'Common Extended preparation and all foreign blocking-call equivalence, live selector/stack/X/Y/flags/SMC lifetimes.',
            'Real score10/11 Start producer admission and all normal NMI/IRQ heads, including shadow/physical map transitions.',
            'Full split/source remount verification, failures/retries, public return/post-load A62 behavior, native cadence and visible output.'])
    append(a.output/'receipt.json',q)
    print('C108_PULSE_ALTERNATIVE_LAYOUT',H(image),s,{k:z[k]for k in('Pulse','Fetch','MusicPrepare','MusicExit','MusicGate')},flush=True)


if __name__=='__main__':main()
