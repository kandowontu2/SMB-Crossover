"""Bound current eager archive topology before a visible cached-reader splash."""
from pathlib import Path
from hashlib import sha256
import argparse,json,struct
import component_music_archive_1213 as Archive
import component_zelda2_music_1213 as Zelda
import compose_zelda2_music_1213 as Host
import study_cf_main_hot_lag_1214 as Hot
import audit_cf_current_music_readers_1214 as Readers
import compose_zelda2_loader_workspace_1214 as ZC

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
CHR=1048592
CORE='''
.segment "CORE"
Launch:
 jsr $d900
 rts
Finish:
 lda #0
 sta $2001
 ldx #2
RestoreReader:
 lda Original,x
 sta $d9e1,x
 dex
 bpl RestoreReader
 rts
Fetch:
 stx $dfe8
 lda $da26
 and #127
 tax
 bne Cached
 jsr Fill
 jmp Take
Cached:
 dex
 jsr Take
 jmp $da18
Take:
 lda $df68,x
 ldx $dfe8
 rts
Fill:
WaitOld:
 bit $2002
 bmi WaitOld
WaitNew:
 bit $2002
 bpl WaitNew
 lda $da26
 ora $da27
 beq Original
 sec
 lda #0
 sbc $da26
 pha
 lda #4
 sbc $da27
 ora #$1c
 sta $2006
 pla
 sta $2006
 lda $2007
Original:
 lda $da26
 jsr $d9e4
 pha
 lda $da26
 and #127
 tax
 pla
 sta $df68,x
 dex
 bmi Filled
FillLoop:
 lda $2007
 sta $df68,x
 dex
 bpl FillLoop
Filled:
 lda #$20
 sta $2000
 lda #0
 sta $2005
 sta $2005
 lda $da26
 and #127
 tax
 rts
'''
INIT='''
.segment "INIT"
Setup:
 lda $07c4
 cmp #$a5
 bne Splash
 jmp $d900
Splash:
 lda #$20
 sta $2000
 lda #0
 sta $5130
 sta $5128
 bit $2002
 lda #$20
 sta $2006
 lda #0
 sta $2006
 ldx #4
 ldy #$c0
 lda #$24
ClearName:
 sta $2007
 dey
 bne ClearName
 dex
 bne ClearName
 ldy #64
 txa
ClearAttr:
 sta $2007
 dey
 bne ClearAttr
 lda #$21
 sta $2006
 lda #$cc
 sta $2006
 ldx #0
Text:
 lda Loading,x
 sta $2007
 inx
 cpx #7
 bne Text
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 lda #$0f
 sta $2007
 lda #$30
 sta $2007
 sta $2007
 sta $2007
 lda #$4c
 sta $d9e1
 lda #<FirstFetch
 sta $d9e2
 lda #>FirstFetch
 sta $d9e3
 lda #$20
 sta $2000
 lda #0
 sta $2005
 sta $2005
 jmp Launch
FirstFetch:
 stx $dfe8
 jsr Fill
 lda #<Fetch
 sta $d9e2
 lda #>Fetch
 sta $d9e3
 lda #$0a
 sta $2001
 jmp Take
Loading: .byte $15,$18,$0a,$0d,$12,$17,$10
'''

def prototype():
    obj=Host.assemble(CORE+INIT,{'CORE':(0xDA65,155),'INIT':(0xDB00,256)})
    return dict(sizes={k:len(v)for k,v in obj['images'].items()},symbols=obj['symbols'],
        cold_header_firstfetch_preserved_X=True,
        cache_invalidation='Everyfetch selectsrefill whenSyLeftlow&127==0. ActualsecondaryresetzeroesSyLeft, sooldprefetchedbytes cannot beconsumed. Firstfetch explicitlyforcesinitial27-bytefill.',
        per128byte_direct_loop_cycles=127*14,
        initialization_only_before_secondary_mount=True,
        restore_before_cookie_requires_secondary_Finalize_JSR=True,
        source=CORE+INIT)

def study(raw):
    z=Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    obj=Host.assemble(''.join(f'{k}=${v:04x}\n'for k,v in z['exports'].items())+Host.GATE+Host.HOST+'.byte '+','.join(map(str,Host.INDICES))+'\n',{'GATE':(0xdc00,85),'ZHOST':(0xac8f,136)})
    parts=z['chunks']+[dict(physical_bank=4,origin=0xac8f,data=obj['images']['ZHOST'])]
    archive=Archive.archive_details(parts)
    actual=b''.join(raw[CHR+p*1024:CHR+(p+1)*1024]for p in Archive.PAGES)
    assert actual[:len(archive['payload'])]==archive['payload']
    base=CHR+743*1024;sun=raw[base:base+13312]
    rows=[struct.unpack_from('<HHHB',sun,0x22d+7*i)for i in range(8)]
    assert 0x265+sum(r[2]for r in rows)==13243
    head=sun[0x265:1024];assert len(head)==411
    unused_from=len(archive['payload']);proposed_start=5*1024+613
    # UI bundles may already contain the independently qualified Zelda
    # workspace repair. Its exact local inverse gives the old directory
    # reader an equivalent view while preserving all other bundle bytes.
    view=ZC.transform(raw,True,grant=True)if raw[ZC.EXT]==0x68 else raw
    domain=Readers.generic(view)['chained_domains']
    overlaps={name:pages for name,pages in domain.items()if 933 in pages}
    bank=Hot.boot_banks(raw)[0][0]
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,current_SHA256=H(raw),allocation_granted=False,
        current_Sunny_payload_start_offset=0x265,first_physical_page_compressed_head_bytes=411,head_SHA256=H(head),
        current_Zelda_archive_bytes=len(archive['payload']),current_Zelda_archive_pages=Archive.PAGES,
        current_Zelda_archive_complete_payload_SHA256=H(archive['payload']),secondary_loader_used_bytes=len(archive['assembly']['images']['LOAD']),
        archive_unused_tail_bytes=6144-unused_from,proposed_relocated_head=dict(page=933,offset=613,bytes=411,
            starts_after_complete_Zelda_payload=proposed_start>=unused_from,current_byte_values=sorted(set(actual[proposed_start:]))),
        current_generic_music_933_reader_domains=overlaps,
        proposed_cache=dict(physical_RAM=4,half_open=[0xDF68,0xDFE8],bytes=128,
            Z2_score_end=max((c['origin']&8191)+len(c['data'])for c in z['chunks']if c['physical_bank']==4)+0xC000,
            SaveX=0xDFE8,ungranted_half_open=[0xDFE9,0xDFF0],cookie_half_open=[0xDFF0,0xDFF4]),
        boot_only_code_capacity=dict(persistent_half_open=[0xDA65,0xDB00],persistent_bytes=155,
            initializer_half_open=[0xDB00,0xDC00],initializer_bytes=256,
            initializer_retired_before_fresh_secondary_loader=True),
        current_69B_reader=bank[0x19e1:0x1a26].hex(),
        provisional_assembly=prototype(),
        preimplementation_requirements=['Exact current933tail owner/reader grant, includingactor/nonmusicconsumers, before411Brelocation',
            'Exact RAM4DF68..DFF0 typed currentowner/reader closure beforecachegrant',
            'Persistentreader/refill/three-byteentryrestore mustfit155B; init mayuseDB00 onlybeforeD900',
            'Direct128-byte refills+mapping/address/dummy/scrollrestore mustremaininside2273-cycleNTSCvblank',
            'Invalidatecache atactualD9C2 secondaryreset; restoreoriginalD9E1 ingress beforeD900returns',
            'Preserveoriginal11decodedoutputs, coldpublicABI, postconstructorPPU/maps, fullwarmloaderbehavior'],
        source_bindings={str(Path(f).resolve().relative_to(ROOT)):H(Path(f).read_bytes())for f in(__file__,Archive.__file__,Zelda.__file__,Host.__file__,Readers.__file__)})

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();q=study(Hot.Main.T.ROM.read_bytes())
    path=a.output/'receipt.json';out=json.loads(path.read_bytes());out['Visible_boot_splash_layout_1214']=q
    path.write_text(json.dumps(out,separators=(',',':'))+'\n')
    print('BOOT_SPLASH_LAYOUT',json.dumps({k:q[k]for k in('current_Zelda_archive_bytes','archive_unused_tail_bytes','proposed_relocated_head','current_generic_music_933_reader_domains','proposed_cache')}),flush=True)
if __name__=='__main__':main()
