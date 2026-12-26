"""Private layout for interruptible music outputs; interrupts remain disabled.

The first step changes the physical output window and saves all borrowed ZP.
It does not enable NMI, install a ROM, or qualify future interrupt admission.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,re
import study_music_pair_copy_funded_1221 as Parent
import study_music_hook_compaction_1215 as Compact

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
KEY='Music_Awindow_output_layout_1225'


def program():
    previous=Parent.program();before=previous['after'];text=previous['source']
    replace=Parent.Study.S.Token.Reader.L.replace
    text=Compact.split(text)
    changes=(
        (' lda #4\n sta $7da1\n sta $5116',' lda #4\n jsr $80c2'),
        (' pla\n sta $7da1\n sta $5116',' pla\n jsr $80c2'),
        (' tsx\n lda $0104,x\n tay',' tsx\n ldy $0104,x'),
        (' lda $5ffe\n sec\n sbc #3',' lda $5ffe\n sbc #3'),
        ('Route:\n tax\n beq RestoreSunny','Route:\n beq RestoreSunny'),
        (' lda #0\n sta $d8cb\n sta $d8e7',' sty $d8cb\n sty $d8e7'),
        (' tya\n jsr Route\n ldx #0\nPopZ:',' tya\n jsr Route\n tax\nPopZ:'),
        (' lda #$53\n sta $dff0\n lda #0\n sta $5113\n rts',' lda #$53\n sta $dff0\n tya\n sta $5113\n rts'),
        (' ldx #3\nSaveZ:',' ldx #7\nSaveZ:'),
        (' cpx #4\n bne PopZ',' cpx #8\n bne PopZ'))
    for old,new in changes:text=replace(text,old,new)
    start=text.index('StreamStart:');end=text.index('.segment "GB"',start)
    tables=text[start:end].strip();assert tables.count('.byte')==4
    text=text[:start]+text[end:]
    text+='\n.segment "SPLIT"\n'+tables+'\n'
    old=''' ldx #25
PageMeta:
 lda $2007
 sta $d766,x
 dex
 bne PageMeta
 jmp Dispatch
 .byte 234'''
    new=''' ldx #44
PageMeta:
 lda $2007
 cpx #20
 bcc SplitStore
 sta $d753,x
 bcs MetaDone
SplitStore:
 sta $d942,x
MetaDone:
 dex
 bne PageMeta
 jmp Dispatch'''
    text=replace(text,old,new)
    first=text.index('.segment "EXT"');last=text.index('.segment "GB"',first)
    core=text[first:last]
    for old,new in (('$00','$04'),('$01','$05'),('$02','$06'),('$03','$07')):
        core=re.sub(re.escape(old)+r'\b',lambda _:new,core)
    core=replace(core,'OldDecode:\n sta $5113\n','OldDecode:\n sta $0145\n sta $5115\n')
    core=replace(core,' lda #$60\n sta $05',' lda #$a0\n sta $05')
    core=replace(core,' cmp #$80\n bne Next\n rts',' cmp #$c0\n bne Next\n lda #$8e\n sta $0145\n sta $5115\n rts')
    text=text[:first]+core+text[last:]
    layout=dict(Compact.LAYOUT,EXT=(0xda2c,466),AUX=(0xd767,25),SPLIT=(0xd943,22))
    assembler=Parent.Study.S.Token.Reader.L.W.Routes.S.M
    after=assembler.assemble(text,layout)
    sizes={k:len(v)for k,v in after['images'].items()}
    assert sizes['SPLIT']==19 and sizes['EXT']<=466 and sizes['AUX']==24
    for name in ('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert before['symbols'][name]==after['symbols'][name],name
    source=(after['images']['EXT'].ljust(466,b'\0')+
            after['images']['AUX'].ljust(25,b'\0')[::-1]+after['images']['SPLIT'][::-1]).ljust(512,b'\0')
    assert len(source)==512
    at,_,parent_packet=previous['record']
    return dict(before=before,after=after,source=text,sizes=sizes,record=(at,parent_packet,source),layout=layout)


def compose(raw,p):
    assert H(raw)==PIN
    at,old,new=p['record'];assert raw[at:at+512]==old
    image=bytearray(raw)
    for segment,(pc,size)in p['layout'].items():
        if segment in ('EXT','AUX','SPLIT'):continue
        at_prg=16+14*8192+(pc&8191);code=p['after']['images'][segment]
        image[at_prg:at_prg+size]=code.ljust(size,b'\xea')
    image[at:at+512]=new
    return bytes(image)


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    p=program();image=compose(raw,p)
    q=dict(source_only=True,layout_only=True,source_qualified=False,native_qualified=False,installed=False,
        ROM_files=0,Mesen=False,passed=True,parent_SHA256=PIN,candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),sizes=p['sizes'],
        source_packet_bytes=512,live_split_bytes=19,SPLIT_granted_half_open=[0xd943,0xd959],
        all_public_entries_fixed=True,hardware_NMI_enable_unchanged=True,
        intended='RAM5/6 outputs through A000..BFFF with coherent CurrentBank; RAM0 remains low. Save caller ZP00..07, private dest04/05 and history06/07. Restore A14 before Loaded.',
        pending='Layout only. Execute cold/warm public-state and output comparisons, verify scatter/data lifetimes, actual caller and stack bounds. Gated hardware NMI enabling and all native interrupt/rendering/timing remain unimplemented.',
        code_source=p['source'])
    path=output/'receipt.json';outer=json.loads(path.read_bytes()) if path.exists() else {}
    assert KEY not in outer,'Preserve previous experiment'
    outer[KEY]=q;temp=path.with_suffix('.tmp');temp.write_text(json.dumps(outer,separators=(',',':'))+'\n');temp.replace(path)
    (ROOT/'docs/qa/music-awindow-layout-1225.json').write_text(json.dumps(q,indent=2)+'\n')
    assert H((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())==PIN
    print('AWINDOW_LAYOUT',H(image),p['sizes'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);run(a.parse_args().output)
