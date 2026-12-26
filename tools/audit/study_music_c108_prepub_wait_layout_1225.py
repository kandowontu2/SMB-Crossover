"""DESIGN ONLY: funded prepublisher normal-NMI window, never execute here."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_c108_pair_speed_layout_1225 as F
import study_music_c108_final_wait_layout_1225 as Held

ROOT=F.B.A.ROOT;H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_prepub_wait_layout_1225'

WAIT='''
.segment "HELPER"
MusicPublishWait:
 lda ReadSite0+1
 bpl FinalBlockingPublisher
 sec
 lda $dff0
 sbc #99
 lsr a
 bne FinalBlockingPublisher
 ldx #7
FinalSaveZ:
 lda $00,x
 pha
 dex
 bpl FinalSaveZ
 inc $0775
 lda #0
 sta $0139
 lda $0779
 sta $2000
 jsr NativePublisher
 pha
 lda #0
 sta $0139
FinalNativeWait:
 lda $0139
 bpl FinalNativeWait
 jsr MusicExit
 pla
 tay
 ldx #0
FinalPopZ:
 pla
 sta $00,x
 inx
 cpx #8
 bne FinalPopZ
 tya
 rts
FinalBlockingPublisher:
 jsr NativePublisher
 bit $2002
 clc
 rts
NativePublisher:
 lda #$3d
 sta $016c
 lda #$a0
 sta $016d
 lda #$be
 jsr $015a
 rts
'''


def program():
    assert H(Path(F.__file__).read_bytes())==Held.PARENT_SOURCE
    before=F.program();text=before['source'];replace=Held.replace
    assert text.count(F.B.PULSE)==1;text=replace(text,F.B.PULSE,'')
    text=replace(text,'Refill:\n',F.B.PULSE+'Refill:\n')
    text=replace(text,' sta ReadSite0+1\n cmp #<Pulse\n bne CommonPrepare',' sta ReadSite0+1\n bpl CommonPrepare')
    text=replace(text,' lda ReadSite0+1\n cmp #<Pulse\n bne BlockingExit',' lda ReadSite0+1\n bpl BlockingExit')
    text=replace(text,''' lda #$3d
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
''',''' lda #<MusicPublishWait
 sta $016c
 lda #>MusicPublishWait
 sta $016d
 lda #$ec
 jsr $015a
 pla
 sta $0146
 bcs FinalVblankDone
Vblank:
 bit $2002
 bpl Vblank
 nop
FinalVblankDone:
''')
    source=text+WAIT;asm=F.B.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    obj=asm(source,before['layout']);z=obj['symbols'];sizes={k:len(v)for k,v in obj['images'].items()}
    assert sizes['EXT']==464 and sizes['LOAD']==250 and sizes['HELPER']==206
    assert sizes['AUX']==24 and sizes['SPLIT']==19
    assert z['Fetch']==0xda70 and z['Pulse']==0xda87
    assert z['Fetch']>>8==z['Pulse']>>8==0xda and z['Fetch']&128==0 and z['Pulse']&128
    assert z['MusicPublishWait']==0xaf32+115 and 206-115==91
    old=before['obj'];assert all(obj['images'][s]==old['images'][s]for s in('AUX','SPLIT','BROWSER','GAME','ARTHUR','SUNNY','ORIGINAL','GB'))
    for n in('Browser','Game','Confirm','LoadIfNeeded','Restore','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert z[n]==old['symbols'][n],n
    assert z['Vblank']==old['symbols']['Vblank']-1
    return dict(parent=before['parent'],before=before,obj=obj,source=source,layout=before['layout'],sizes=sizes)


def local_records(raw,p):
    old_records,grant=F.B.local_records(raw,p['before']);parent=F.B.apply(raw,old_records)
    assert H(parent)==Held.PARENT
    full,again=F.B.local_records(raw,p);child=F.B.apply(raw,full);assert again==grant
    changes=[(at,parent[at:at+len(b)],b)for at,_,b in full if parent[at:at+len(b)]!=b]
    assert len(changes)==3
    assert F.B.apply(parent,changes)==child and F.B.apply(child,changes,True)==parent
    assert F.B.apply(child,full,True)==raw
    return changes,grant,parent,child


def contracts(raw,p):
    z=p['obj']['symbols'];rows=p['obj']['instructions']
    writes=[r for r in rows if r['op']=='STA'and r.get('operand')==z['ReadSite0']+1]
    assert len(writes)==1
    assert ' lda #<Pulse\n rts\nMusicRefuse:\n lda #<Fetch\n rts'in p['source']
    assert ' jsr MusicGate\n sta ReadSite0+1\n bpl CommonPrepare'in p['source']
    assert ' lda ReadSite0+1\n bpl BlockingExit'in p['source']
    assert ' sec\n lda $dff0\n sbc #99\n lsr a\n bne FinalBlockingPublisher'in WAIT
    assert ' jsr NativePublisher\n pha\n lda #0\n sta $0139'in WAIT
    assert ' jsr MusicExit\n pla\n tay\n ldx #0'in WAIT
    # Native mapper transport after wrapper RTS contains no carry-changing op.
    c_restore=raw[16+126*8192+0xc2:16+126*8192+0xc9];assert c_restore.hex()=='8da17d8d165160'
    return dict(assembled_only=True,executed=False,positive_low_sign_funding='Move Pulse12B after unconditional RefillCall JMP, before Refill. FetchDA70 is positive; PulseDA87 negative, sameDA high. Initial fresh ReadSite0=Fetch; sole writer stores only MusicGate LDA Pulse/Fetch. Gate LDA definesN, RTS andSTA preserveN. Prepare BPL saves2, Exit LDA/BPL saves2. New guard LDA/BPL saves2 but explicitSEC costs1: total5B.',
        funding=dict(straight_shared_publisher_extra_bytes=96,foreign_wait_routed_to_original_A14_extra_bytes=92,
            original_helper_bytes=119,existing_helpers_saved_bytes=4,new_guard_saved_bytes=1,
            compact_existing_helper_bytes=115,new_wait_helper_bytes=91,total=206,capacity=206,spare=0),
        return_A='Original publisherA PHA remains on genuine stack through next normalNMI and cleanup; PLA/TAY holds it while all8ZPpop, then TYA/RTS supplies identical outerSTA0179. NativeNMI must preserveY; after disable, caller Y is dead until outerRestoreTAY. No0179/state repair.',
        typed_carry='Admitted PopZ CPX8 exitsC1; TYA/RTS, native outerSTA0179/PLA/STA/LDA/RTS and callerPLA/STA0146 preserveC. Foreign BIT2002/CLC/RTS forcesC0 while retaining publisherA. Exact8B A14 BCS+BIT/BPL+NOP skips polling only admitted; foreign initialBIT inhelper discards currentvblank, original A14 loop waitsfresh. Caller finalP remains outerPLP.',
        publisher_input='SaveZ makesXFF before publisher. Actual compact mapper PHP/TXA/PHA echoes inputX then LDX74 defines index before effectiveCHR access; after publishing PLA/TAX returns same inputX. Its effective mapping must be proved independent of inputX. Wrapper outerX is dead until PopZ and finalRestore. No restored callerZP is used as scratch.',
        NMI_phase='INC775 before enable keepsrenderer off. Initial139=0+hardwareon before publisher catches a straddled edge. After publisher, rearm139=0 without togglingPPUCTRL or clearing2002, then await next genuine normalNMI; final rendering resumes after fresh vblank. No duplicate native tick/controller poll.',
        blockers=['NO execution authorization. Old CMP-required scalar/fast proofs remaincorrect for old Pulse34/Fetch7C; this child needs new source/two-value/foreign/public/readers qualification.',
            'Publisher liveA/X/Y/P stack and partially set FarCallSMC must survive full actual Mode0 NMI. Publisher uses no00..07 in measuredSteve path, but all reachable typed Jay/Steve publisher paths and table inputs must close.',
            'NMI must preserve the live5130 upper value between STA5130 and subsequent512x write. Actual header/name/reload gates, bank/CHR/status cursors and queued work require closure; do not infer from mutedpartial-load snapshots.',
            'CurrentMode0 AudioUpdate takes vanilla/menu branch even when Jay scorecookie is complete; bind actual completed-cookie NMI IO/reads, DMC/IRQ/stack/cost rather than assume muted behavior.',
            'Bound publisher608CPU plus genuineNMI timing against frame, exact busy/control edges and late-latched map closure; actual hardware/publicMain/input/PNG verification remains.',
            'Three scoped parent records only; no installation, new ROM/RAM grant or universal responsiveness claim.'])


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==F.B.A.PIN
    p=program();records,grant,parent,child=local_records(raw,p);proof=contracts(raw,p)
    q=dict(source_only=True,layout_only=True,execution_authorized=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        parent_SHA256=H(parent),candidate_SHA256=H(child),source_SHA256=H(Path(__file__).read_bytes()),frozen_parent_source_SHA256=Held.PARENT_SOURCE,
        sizes=p['sizes'],helper_used=206,helper_spare=0,original_source_tail2_literal=True,exact_parent_inverse=True,
        AUX24_SPLIT19_literal=True,public_anchors_fixed=True,Vblank_internal_minus1=True,source=p['source'],static_contracts=proof,
        symbols={n:p['obj']['symbols'][n]for n in('Pulse','Fetch','MusicPrepare','MusicExit','MusicPublishWait','FinalNativeWait','FinalBlockingPublisher','NativePublisher','Vblank','FinalVblankDone')},
        records=[dict(file_start=at,bytes=len(a),before_SHA256=H(a),after_SHA256=H(b))for at,a,b in records])
    path=output/'receipt.json';old=path.read_bytes();d=json.loads(old);assert KEY not in d
    end=old.rfind(b'}');extra=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    temp=path.with_suffix('.tmp');temp.write_bytes(old[:end]+b','+extra+old[end:]);temp.replace(path)
    print('C108_PREPUB_WAIT_LAYOUT',q['candidate_SHA256'],q['helper_used'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
