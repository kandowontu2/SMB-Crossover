"""Five-field proxy publication consumer supplement; no CPU matrix/output.

Adds moved WpFlag822 to the frozen 197a scratch lemma without changing it.
"""
from hashlib import sha256
from pathlib import Path
import check_shared_wwf_proxy_interrupt_domains_1203 as Prior

C,Graph,Native,Video,Extent,Imported=(getattr(Prior,n)for n in('C','Graph','Native','Video','Extent','Imported'))
H=lambda data:sha256(data).hexdigest()
FIELDS=(0x810,0x81f,0x821,0x822,0x831)
MEMORY={'LDA','LDX','LDY','BIT','CMP','CPX','CPY','ADC','SBC','AND','ORA','EOR',
        'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


def scan(rows):
    hits=[];indirect=[]
    for bank,pc,mn,mode,at in rows:
        if mn not in MEMORY or mode in('imp','acc','imm','rel'):continue
        if mode in('inx','iny','ind'):
            indirect.append((bank,pc,mn,mode,at));continue
        for target in Prior.domain(mode,at):
            if target>=0x8000 and target&8191 in FIELDS:
                hits.append((bank,pc,mn,mode,at,target))
    return hits,indirect


def qualify(raw,candidate=None):
    assert H(Path(Prior.__file__).read_bytes())=='197a862d6bfa09c03611cdc93c343ed6946ab8964b127d26bed4d3a93af402b6'
    raw=C.current_parent(raw);image=C.compose(raw)
    if candidate is not None:assert image==bytes(candidate)
    audio,ap=Graph.graph(Native,raw,'heads',29);ah=audio.pop('_heads')
    audio_hits,audio_ind=scan((29 if 0xa000<=pc<0xc000 else 126 if pc<0xa000 else 127,
        pc,mn,mode,at)for pc,(op,mn,mode,at)in ah.items())
    assert not audio_hits and not audio_ind,(audio_hits,audio_ind)
    p,imported=Extent.reconstruct(raw)
    imported_hits,imported_ind=scan((1,q['pc'],q['op'],q['mode'],q['operand'])for q in p['instructions'])
    assert not imported_hits
    assert imported_ind==[(1,0xa6dc,'LDA','iny',3)]
    extent=Extent.qualify(raw)
    # Actual C3 acquisition publishes physical RAM1 into A before invoking
    # the source driver. Its initialized indirect stream remains in this A
    # image; A8xx numeric addresses therefore are not RAM2:C8xx aliases.
    kernel=Imported.C.packet(raw)[2]
    publish=bytes.fromhex('a9018d45018d1551')
    assert kernel.count(publish)==1
    publish_pc=0xc000+kernel.index(publish)
    assert publish_pc==0xde2e
    support=(Prior.ROOT/'tools/reference/wwf_roster_native_support_v1.s').read_text()
    assert 'WfAudioAcquiredC:\n lda #1\n sta CurrentBank\n sta $5115\n SmcImage 0\n AudioFar GuestAudioBegin' in support
    assert extent['actual_mapped_read_range'][1]<0xbfa7
    video,vp=Graph.graph(Video,raw,'seen');vh=video.pop('_heads')
    video_hits,video_ind=scan((bank,pc,mn,mode,int.from_bytes(bytes.fromhex(encoded)[1:],'little'))
        for(bank,pc),(mn,mode,encoded)in vh.items())
    assert not video_hits,video_hits
    assert len(video_ind)==13 and all(row[4]==0 for row in video_ind)
    assert video['mapper_owned_video_windows']['temporaryC']==[70,93,116,117]
    assert video['mapper_owned_video_windows']['publisherA']==62
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),physical_fields=dict(bank=2,offsets=list(FIELDS)),
        native_audio=dict(heads=len(ah),read_or_write_hits=audio_hits,indirect_memory=audio_ind,derived_AST_SHA256=ap),
        imported_audio=dict(instructions=len(p['instructions']),direct_read_or_write_hits=imported_hits,
            indirect_memory=imported_ind,actual_acquire_PC=publish_pc,actual_acquire_bytes=publish.hex(),
            A_physical_RAM_bank=1,initialized_stream=extent,
            physical_alias='Source stream/scratch data are physicalRAM1 A000..BFFF, not proxy physicalRAM2 C810/81F/821/822/831.'),
        normal_video=dict(heads=len(vh),direct_read_or_write_hits=video_hits,indirect_memory=video_ind,
            derived_AST_SHA256=vp,temporary_C_ROM_banks=[70,93,116,117],publisher_A_ROM_bank=62),
        conclusion='No reached selected29 guest/imported/normal-video code observes or alters the five proxy publications during the moved-write window under the retained initialized pointer and bank ownership contracts.',
        limits=['Actual public/raw entry admission and full IRQ/callback matrices remain separate gates.',
            'Original non-nested/non-wrapped initialized source music/SFX contracts; no arbitrary malformed pointer/mapper state.',
            'This supplements197a; its four-field result and executed source remain unchanged.'],
        source_SHA256={Path(p).resolve().relative_to(Prior.ROOT).as_posix():H(Path(p).read_bytes())
            for p in(__file__,Prior.__file__,C.__file__,Graph.__file__,Native.__file__,Video.__file__,Extent.__file__,Imported.__file__,
                Prior.ROOT/'tools/reference/wwf_roster_native_support_v1.s')})
