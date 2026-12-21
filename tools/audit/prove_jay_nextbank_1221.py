"""Typed NextBank=1 source invariant; no optimizer or ROM file."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as C
import qualify_jay_quota_reset_1215 as Q
import study_jay_lives_pending_1215 as P
import study_jay_inner_preserve_1215 as Font
H=lambda b:sha256(b).hexdigest()

def run(output):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(Q.S.T,'ROM',Input):
        _,_,i=C.reference();image=C.compose(raw);assert C.inverse(image,raw)==raw
    L=i['labels'];head=i['header'];front=i['frontend_source']
    first,_=P.Mount.assemble(P.frc(1,L['Entry'],tail=True),0xa027)
    assert len(first)==15 and head[39:54]==first
    calls={}
    for name in('Resume','RestoreOuter'):
        code,_=P.Mount.assemble(P.frc(1,L[name],tail=True),0x4000)
        assert front.count(code)==1
        calls[name]=dict(target=L[name],code=code.hex(),front_offset=front.index(code))
    gate=i['font_gate'];code,_=P.Mount.assemble(P.frc(1,gate),0x4000)
    font=image[1048592+331*1024:1048592+331*1024+257]
    assert font.count(code)==1
    assert font[font.index(code)+len(code):font.index(code)+len(code)+2]==bytes.fromhex('3860')
    quota=Font.old.QUOTA;assert quota==112 and 2240%quota==0
    off=lambda b,p:16+b*8192+(p&8191)
    mapper=raw[off(126,0x80c2):off(126,0x80c2)+7]
    assert mapper==bytes.fromhex('8da17d8d165160')
    save=[0xb800+n for n in range(len(head)-2)if head[n:n+3]==bytes((32,L['Save']&255,L['Save']>>8))]
    assert len(save)==2 and L['Resume']<save[0]<L['Pump']and L['ColdSuspend']<save[1]<L['Save']
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    outer['SMC_NextBank_static_proof']=dict(source_only=True,Mesen=False,ROM_files=0,optimization_applied=False,
        candidate_SHA256=H(image),harness_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed,
        first54_SHA256=H(head[:54]),staged_RAM3_A027_to_RAM1_B850=first.hex(),frontend_bank1_calls=calls,
        font_callback=dict(target=gate,code=code.hex(),source_offset=font.index(code),font_SHA256=H(font),quota=quota,successful_output_bytes=2240,callbacks_before_success=2240//quota),
        context_Save_JSR_sites=save,C_only_mapper=mapper.hex(),
        argument=[
            'The verified literal54-byte bootstrap ends LDA#1/JMP015A to Entry. Native015A starts STA0162. The initial worker therefore starts NextBank1.',
            'Resume and final RestoreOuter each have a literal bank1 FarCall. Resume reaches Save96 and Load0 without another A-bank call.',
            'Before the font, direct-copy/page Yield sites inherit1. Their external80C2 mapper only stores the C shadow/register and never writes0162.',
            'The font is entered in bank3, but every suspension is through its literal bank1 callback. That callback establishes1 before Yield/Save0.',
            'Successful font output is2240 bytes with a callback every112 bytes, including the final byte. After that final callback no A-bank call precedes successful font return. Decode/ReadByte/Quota therefore inherit1.',
            'A font failure before any callback abandons that worker and cannot enter decode or restore its live context. Final frontend restoration, when admitted, is independently bank1.',
            'Both contexts save1. Current Load copies back1, giving induction across resume/yield. Omitting only this field retains1; Save/Load otherwise touch native stack/ZP and the C-only mapper.',
            'Source normal NMI checks and fresh SP/P-aware busy-NMI/IRQ probes preserve all33 SMC bytes. Interrupt temporaries retire before resuming the interrupted code.',
            'Synchronous skips never Save/Load. Exact job1 admission excludes inactive4/2/0. This proof does not admit arbitrary direct callers or corrupted/old savestates.'
        ],
        sources={p:H(Path(p).read_bytes())for p in('src/mmc5.s','tools/audit/study_jay_kernel_space_1215.py','tools/audit/study_jay_lives_pending_1215.py','tools/audit/study_jay_inner_slice_1215.py','tools/audit/study_jay_inner_preserve_1215.py','tools/audit/study_jay_compact_current_1215.py')},
        evidence=['SMC_quota92_value_diagnostic','SMC_quota92_DMA_lifetime','SMC_quota92_fresh_failures','SMC_quota92_ISR_with_reader'],
        not_retired=['016A','016C','016D','0179'],prospective_copy_half_open=[0x16a,0x17a],prospective_bytes=16,prospective_cycle_saving_per_roundtrip=512)
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw
    print('NEXTBANK_STATIC',H(image),first.hex(),calls,gate,quota,save,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
