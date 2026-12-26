"""Unexecuted fast-only final-wait child. No parent/source/ROM installation."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_c108_pair_speed_layout_1225 as F
import inspect_music_c108_final_wait_1225 as Trace

ROOT=F.B.A.ROOT;H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_final_wait_layout_1225'
PARENT='3172d1925fa36f9b1dc5e19d8251914f01daafbc7a4ddd1c015a7c42dc6836b7'
PARENT_SOURCE='cdbbad30c0dd133c507d14a669d5c0f07228e6651b558c21b9756575f95a972f'
TRACE_SOURCE='1a29e440d6f370974c17f1e4c2ef4e2d7041807cd41cd6c323f98ce4f86ea748'


def replace(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new,1)


def program():
    assert H(Path(F.__file__).read_bytes())==PARENT_SOURCE
    assert H(Path(Trace.__file__).read_bytes())==TRACE_SOURCE
    parent=F.program();text=parent['source']
    original=''' lda #$3d
 sta $016c
 lda #$a0
 sta $016d
 lda #$be
 jsr $015a
 pla
 sta $0146
 bit $2002
Vblank:
 bit $2002
 bpl Vblank
'''
    proposed=''' lda #<MusicPublishWait
 sta $016c
 lda #>MusicPublishWait
 sta $016d
 lda #$ec
 jsr $015a
 pla
 sta $0146
 nop
 nop
 nop
Vblank:
 nop
 nop
 nop
 nop
 nop
'''
    text=replace(text,original,proposed)
    helper=Trace.FINAL_WAIT
    helper=replace(helper,' jsr $015a\n lda ReadSite0+1',' jsr $015a\n pha\n lda ReadSite0+1')
    helper=replace(helper,' jmp MusicExit\nFinalBlockingWait:',' jsr MusicExit\n pla\n rts\nFinalBlockingWait:')
    helper=replace(helper,' bpl FinalBlockingPoll\n rts',' bpl FinalBlockingPoll\n pla\n rts')
    source=text+helper;asm=F.B.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    obj=asm(source,parent['layout']);sizes={k:len(v)for k,v in obj['images'].items()}
    before=parent['obj'];z=obj['symbols'];oldz=before['symbols']
    assert sizes['HELPER']==205 and sizes['LOAD']==250 and sizes['EXT']==464
    assert sizes['AUX']==24 and sizes['SPLIT']==19
    for name,image in before['images'].items():
        if name not in('LOAD','HELPER'):assert obj['images'][name]==image,name
    assert obj['images']['HELPER'][:119]==before['images']['HELPER']
    assert len(obj['images']['HELPER'][119:])==86
    for n in('Browser','Game','Confirm','LoadIfNeeded','Vblank','Restore','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert z[n]==oldz[n],n
    load_base=parent['layout']['LOAD'][0];diff=[i for i,(a,b)in enumerate(zip(before['images']['LOAD'],obj['images']['LOAD']))if a!=b]
    assert len(diff)==11
    assert [load_base+i for i in diff[-8:]]==list(range(z['Vblank']-3,z['Vblank']+5))
    assert all(obj['images']['LOAD'][i]==0xea for i in diff[-8:])
    return dict(parent=parent['parent'],before=parent,obj=obj,source=source,layout=parent['layout'],sizes=sizes,
        helper_source=helper,LOAD_changed_offsets=diff)


def apply(raw,records,reverse=False):return F.B.apply(raw,records,reverse)


def local_records(raw,p):
    parent_records,grant=F.B.local_records(raw,p['before']);parent=apply(raw,parent_records);assert H(parent)==PARENT
    all_records,again=F.B.local_records(raw,p);child=apply(raw,all_records)
    assert again==grant and apply(child,all_records,True)==raw
    # Parent->child journals contain exactly the changed, already leased blocks;
    # unchanged CHR source512 is deliberately not emitted as a third child edit.
    changes=[]
    for at,before,after in all_records:
        old=parent[at:at+len(after)]
        if old!=after:changes.append((at,old,after))
    assert len(changes)==2 and sorted(len(old)for _,old,_ in changes)==[206,660]
    assert apply(parent,changes)==child and apply(child,changes,True)==parent
    assert child[16+108*8192:grant['file_half_open'][0]]==raw[16+108*8192:grant['file_half_open'][0]]
    assert child[grant['file_half_open'][1]:16+109*8192]==raw[grant['file_half_open'][1]:16+109*8192]
    return changes,grant,parent,child


def static_contracts(raw,p):
    z=p['obj']['symbols'];rows=p['obj']['instructions'];helper=p['helper_source']
    assert ' jsr $015a\n pha\n lda ReadSite0+1\n'in helper
    assert ' jsr MusicExit\n pla\n rts\nFinalBlockingWait:'in helper
    assert helper.endswith(' bpl FinalBlockingPoll\n pla\n rts\n')
    assert helper.count(' pha\n')==2 and helper.count(' pla\n')==3
    # The exact native C restore leaf uses only A before saved Y/X/A/P pop.
    at=16+126*8192+0xc2;c_restore=raw[at:at+7];assert c_restore.hex()=='8da17d8d165160'
    afterwait=[r for r in rows if z['Vblank']+5<=r['pc']<z['Restore']]
    assert [(r['op'],r.get('operand'))for r in afterwait]==[
        ('LDA',0x742),('STA',0x2005),('LDA',0x743),('STA',0x2005),
        ('LDA',0x77a),('STA',0x2001),('LDA',0x779),('STA',0x2000)]
    restore=[r for r in rows if z['Restore']<=r['pc']<z['Tags']]
    assert [(r['op'],r.get('operand'))for r in restore]==[
        ('PLA',None),('JSR',0x80c2),('PLA',None),('TAY',None),('PLA',None),('TAX',None),
        ('PLA',None),('PLP',None),('RTS',None)]
    return dict(static_only=True,executed=False,return_A='PHA immediately after original publisher; both admitted cleanup(JSRMusicExit) and foreign blocking wait endPLA/RTS. The same publisherA reaches outer FarCall STA0179 on all paths; no invented0179/SMC repair.',
        FarCall_frame='OuterJSR015A pushes2; nativeCommon PHA saves currentA14(1); targetJSR pushes2 to C108 wrapper. Nested publisher addsits ownJSR015A+bankPHA+targetJSR, retires before publisherA PHA. Admitted wait holds publisherA(1)+eight ZP bytes(8) on genuine hardware stack; allpop before finalRTS. Native NMI/audio depth must be measured separately.',
        transport='Existing native FarCallCommon STA0162/LDA0145/PHA then map and SafecallA operand016A, JSR016C target, STA0179 then bankPLA/restore/LDA0179/RTS. Nested publisher sets NextBankBE and targetA03D itself; SafecallA remains original0. Return-A preservation yields same observable SMC33; no redundant descriptor/transport restoration.',
        X_Y_P_first_use='After outer wrapper FarCall, caller PLA overwritesA before STA0146. Eight paddingNOPs and scroll/mask/control LDA/STA read neitherX norY. Restore popsCbank to A and calls exact A-only80C2 leaf, then PLA/TAY definesY, PLA/TAX definesX, PLA definesA, PLP restoresP beforeRTS. Wrapper transientX/Y/P are not read by caller; complete final ABI still needs execution proof.',
        C_restore_leaf_hex=c_restore.hex(),ZP='All8 callerZP are saved after original publisher and restored before cleanup; no data pointer or ungranted RAM. NMI and IRQ must not alter genuine live stack, SMC, output/header/mappings.',
        remaining=['Root exactlayout review before any6502 execution.',
            'Separate nonadmitted32/foreign/currentC108 readers/fullABI/SMC33 and whole originalMain+nextinput qualification.',
            'Complete-score hotAudio NMI versus former mutedpartial-load path, DMC/IRQ/stack/deepcuts and PPU/CHR publication interactions.',
            'BIT2002 beforeenable deliberately discards currentvblank; this205B design services the nextedge but is NOT proved to remove the measured missed-edgeframe. Earlier enable or immediate-edge alternative needs independent remaining-vblank/publisher proof.',
            'No hardware timing, production, installation or universal zero-input-free-frame claim.'])


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==F.B.A.PIN
    p=program();records,grant,parent,child=local_records(raw,p);contracts=static_contracts(raw,p)
    q=dict(source_only=True,layout_only=True,source_qualified=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(parent),candidate_SHA256=H(child),source_SHA256=H(Path(__file__).read_bytes()),
        frozen_parent_source_SHA256=PARENT_SOURCE,frozen_tail_trace_source_SHA256=TRACE_SOURCE,
        sizes=p['sizes'],helper_parent_bytes=119,helper_extra_bytes=86,helper_total_bytes=205,helper_unused_bytes=1,
        A14_LOAD_bytes=250,A14_changed_byte_count=11,original_wait_padded_bytes=8,public_entry_addresses_fixed=True,
        code_source_512_literal=True,EXT_AUX_SPLIT_literal=True,all_other_PRG_literal=True,exact_parent_inverse=True,
        raw_AEC2_inverse_via_separate_parent=True,helper_prefix119_literal=True,C108_final_FF_reserved=True,
        helper_hex=p['obj']['images']['HELPER'].hex(),source=p['source'],static_contracts=contracts,
        symbols={n:p['obj']['symbols'][n]for n in('MusicPublishWait','FinalNativeWait','FinalBlockingWait','LoadIfNeeded','Vblank','Restore','MusicExit')},
        records=[dict(file_start=at,bytes=len(a),before_SHA256=H(a),after_SHA256=H(b))for at,a,b in records],
        execution_authorized=False)
    path=output/'receipt.json';old=path.read_bytes();d=json.loads(old);assert KEY not in d
    end=old.rfind(b'}');extra=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    t=path.with_suffix('.tmp');t.write_bytes(old[:end]+b','+extra+old[end:]);t.replace(path)
    print('C108_FINAL_WAIT_LAYOUT',q['candidate_SHA256'],q['helper_total_bytes'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
