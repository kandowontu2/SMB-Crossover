"""Four-driver MMC5 music staging using the two authenticated graphics repacks."""
from pathlib import Path
import json
from unittest.mock import patch
import music_dual_1214 as D
from music_dual_1214 import S, G, A, I, Host, Jay, Art
import mega_music_repack_1214 as Mega
import silius_events_1214 as Events
import music_chain_1214 as Chain

OUT=S.ROOT/'build/music-four-1214'
NAMES=('GETSU FUMA','SHINOBI','JAY MCCRAY','STEVE HERMANN')
# Preserve the original coverage fixture in Events. Source 13 belongs to
# Game Over. Use the 210-tick jingle for victory and level clear.
JAY_CUES=Events.TRACKS[:7]+(1,13,3,12,13,3,3)


def mount(image,z,gb=False,full=False):
    src=f"""
.segment "GATE"
 cpx #9
 bcs New
 jmp {z['ArthurEntry']}
New:
 bne Solo
 jsr $c4d5
 beq Old
 adc #$62
 bne Match
Solo:
 txa
 adc #$56
Match:
 ldx $0771
 dex
 bne Old
 ldx #4
 stx $5116
 cmp $dff0
 bne Old
 and #1
 adc #4
 sta $5116
 jmp $db00
Old:
 lda #$a6
 jmp $9a06
.segment "MIKE"
 beq $c4e3
 lda $730b
 and #96
 beq End
 lsr
 lsr
 lsr
 lsr
 lsr
End:
 rts
"""
    if gb:
        src=src.replace('Solo:\n txa\n adc #$56',f'''Solo:
 cpx #12
 bcc OtherSolo
 jmp {z['GbEntry']}
OtherSolo:
 txa
 adc #$57''').replace('Old:\n lda #$a6\n jmp $9a06',f"Old:\n jmp {z['GbOld']}")
    if full:
        # The expanded search is a subroutine. Thomas alone arrives after
        # a failed search (X=$ff) and has already consumed its return address.
        src=src.replace(' cpx #9\n bcs New\n',' inx\n beq Classic\n pla\n pla\n cpx #10\n bcs New\nClassic:\n')
        src=src.replace(' beq Old\n adc #$62\n','\n').replace(' cpx #12',' cpx #13')
        src=src.replace(' adc #$57',' adc #$56')
        src=src.replace(' lsr\n'*5,' asl\n rol\n rol\n rol\n adc #$62\n')
    images=S.M.assemble(src,{'GATE':(0xa140,58),'MIKE':(0xc4d3,16)})['images']
    data=bytearray(image)
    for bank,pc,old,new in [(50,0xc13b,b'\x08',b'\x0b'),
            (50,0xc150,b'\xf0\xdd\x4c',bytes((16,42,36))),
            (50,0xc4d3,b'\xea'*16,images['MIKE']),
            (14,0xa140,b'\x4c'+z['ArthurEntry'].to_bytes(2,'little'),images['GATE'])]:
        pos=S.M.off(bank,pc)
        assert image[pos:pos+len(old)]==old
        data[pos:pos+len(new)]=new
    if gb:
        for bank,addr,old,new in ((102,0xbee8,2,1),(50,0xc13b,8,12),(50,0xc153,0xb7,6)):
            pos=S.M.off(bank,addr)
            assert image[pos]==old
            data[pos]=new
    return bytes(data)


def gb_route(src):
    # Both rejected alternate checks can reach the shared confirmation tail.
    src=src.replace('bne Miss16_64','bne Confirm').replace('Miss16_64:\n jmp Confirm','')
    src=src.replace('bne Miss6_1','bne Confirm').replace('Miss6_1:\n jmp Confirm','')
    return Chain.linked(src)+"""
.segment "HOOK"
GbEntry:
 ldx #1
 cpx $5fe0
 bne GbOld
 cpx $0771
 bne GbOld
 lda $7307
 cmp #8
 bne GbRun
 lda $73ca
 bne GbOld
GbRun:
 lda #4
 sta $5116
 lda $dff0
 cmp #$65
 bne GbOld
 jmp Arthur
GbOld:
 lda #$a6
 jmp $9a06
"""


def build(raw,gb=False,*,buster=False,sonic=False,full=False):
    OUT.mkdir(exist_ok=True)
    assert S.H(raw)==Jay.receipt('silius-package')['parent']
    with patch.object(G,'OUT',OUT):
        base=G.prior(raw)
    art,special=Art.build(raw)
    if buster:
        import mega_buster_repack_1214 as Buster
        import darkwing_graphics_music_repack_1214 as Dark
        if full:
            import darkwing_last_page_music_repack_1214 as Dark
        art,mega=Buster.build(art)
        art,dark=Dark.build(art)
    else:
        art,mega=Mega.build(art,parent_sha=special['candidate'])
    image=bytearray(art)
    pages=list(map(tuple,Jay.receipt('silius-package')['pages']))
    pages.extend(tuple(x) for x in Jay.receipt('music-small-probe')['accepted'] if tuple(x) not in pages)
    pages.extend((p,0) for p in (*Art.FREED,*mega['freed_pages']))
    if buster:
        pages.extend((p,0) for p in dark['freed_pages'])
        pages.extend((row['page'],32*row['patterns']) for pack in (dark,mega)
                     for row in pack['groups'] if row['patterns']<32)
    names=NAMES
    if gb:
        import parodius_music_repack_1214 as Para
        art,info=Para.build(art)
        image=bytearray(art)
        names=NAMES+('GB PIT',)
        pages.extend((p,0) for p in info['freed_pages'])
        pages.extend((row['page'],row['patterns']*32) for row in special['groups'])
    assert len({p for p,_ in pages})==len(pages)
    spans=[(p,s,1024) for p,s in sorted(pages,key=lambda pair:pair[1])]
    scores={name:Host.component(name)[0] for name in Host.TRACKS}
    ev=Jay.receipt('silius-events')
    scores[NAMES[2]]=Events.component(Path('C:/NES/Journey to Silius (USA).nes').read_bytes(),ev)
    assert list(map(S.H,scores[NAMES[2]]))==ev['hashes']
    if full:
        # Jay writes directly to the APU. Keep the mixer's enable and
        # last-published masks synchronized without retriggering DPCM.
        host=Events.HOST.replace(' jsr $bc00',' jsr $bc00\n lda #15\n sta $72e5\n sta $72e6').replace(
            ' sta $4015',' sta $4015\n sta $72e5\n sta $72e6')
        import jay_bass_1214 as Bass
        old_table='.byte '+','.join(map(str,Events.TRACKS))
        assert host.count(old_table)==1
        host=host.replace(old_table,'.byte '+','.join(map(str,JAY_CUES)))
        source=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
        host=host.replace(' sta $4015',' sta $5004\n sta $5015\n sta $4015')
        with patch.object(Events,'HOST',host):
            scores[NAMES[2]]=Bass.adapt(Events.component(source,ev),source)
    dirs={}
    report={}
    if gb:
        import gbpit_music_1214 as Pit
        scores['GB PIT']=[Pit.component()[0]]
    if full:
        assert gb and sonic and buster
        import gimmick_host_1214 as Gm
        import gimmick_graphics_gaps_1214 as Carriers
        low=Jay.receipt('music-gaps-low')
        assert low['parent']==S.H(raw)
        # Unused Mac roster 8x16 slots. Do not touch the repacked flight pages.
        high=[(672,544,1024),(669,768,1024),(676,800,1024),(670,896,1024)]
        assert set(high)<=set(Carriers.validate_carriers(bytes(image)))
        spans.extend(map(tuple,low['spans']))
        spans.extend(high)
        assert len({p for p,a,b in spans})==len(spans)
        spans.sort(key=lambda v:v[1])
        # A page-cache miss can span multiple vblanks. Re-entry would restore
        # PRG38 while the decoder is still executing in the WRAM6 window.
        # Consume saved P without enabling pending IRQs until the outer RTI.
        source=Gm.addon_source
        def nonreentrant(*args):
            s=source(*args)
            assert s.count('.segment "HOST"')==s.count('HostReturn:')==1
            return s.replace('.segment "HOST"','.segment "HOST"\n php\n sei\n lda $0779\n and #$7f\n sta $2000').replace(
                'HostReturn:','HostReturn:\n bit $2002\n lda $0779\n sta $2000\n pla')
        with patch.object(Gm,'addon_source',nonreentrant):
            scores['MR GIMMICK']=Gm.package()['banks']
        names=names+('MR GIMMICK',)
    for name in names:
        dirs[name],parts=Chain.store(image,spans,scores[name])
        del spans[:len(parts)]
        p,start,length=parts[-1]
        rest=(start+length+4+31)//32*32
        if rest<1024:spans.insert(0,(p,rest,1024))
        report[name]=dict(parts=parts)
    if sonic:
        import music_sonic_route_1214 as U
        extra_dirs,extra_scores,parts=U.store(image,raw)
        dirs.update(extra_dirs)
        scores.update(extra_scores)
        names=tuple(n for n in A.NAMES if n in dirs)
        for name,key in [('SONIC','sonic'),('SUPER SONIC','super')]:
            report[name]=dict(parts=parts[key]+parts['common'])
    obj=A.routes(dirs,transform=U.route if sonic else gb_route if gb else Chain.linked)
    with patch.object(I,'PIN',S.H(image)):
        image,z=G.R.L.build(bytes(image),obj)
    rows,extra=A.P.proposed(base)
    active=rows+[r for r in extra if A.P.label(r) in scores]
    assert tuple(map(A.P.label,active[len(rows):]))==tuple(n for n in names if n!='GB PIT')
    image=bytes(A.P.M.apply(image,A.P.M.make(image,active)['records']))
    assert list(A.P.M.read_rows(image))==active
    image=U.mount(image,z,full) if sonic else mount(image,z,gb)
    if full:
        image=Bass.mixer(image)
    m=I.machine(image,obj)
    for i in (*range(len(names)),0):
        result=I.run(m,8+i)
        banks=scores[names[i]]
        assert result['banks'][5:5+len(banks)]==list(map(S.H,banks))
        report[names[i]]['cycles']=result['cycles']
    return image,dict(parent=S.H(raw),image=S.H(image),tracks=report,remaining=spans,
        scope='Combined cold load test. Native playback and repacked graphics pending.')


if __name__=='__main__':
    image,report=build(S.ROM.read_bytes())
    print(report['image'],report['remaining'])
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
