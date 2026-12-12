"""Relocate four original DW inline vectors, without installing Scrooge.

Root reserved C51 CC3F..<CCCF. Four existing JSRs are retargeted; all old
entry, bridge and source-state addresses remain fixed. Physical49 C044..<C915
is left literal by this journal and is conditional retirement for the caller.
"""
from functools import lru_cache

import compose_pit_fast_1212 as Parent
import component_darkwing_six_cell_mixer_1211 as Dw

ROOT,H,off,ROM=Parent.ROOT,Parent.H,Parent.off,Parent.ROM
PARENT='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
START,STOP=0xcc3f,0xcccf
RETIRED_BANK,RETIRED_START,RETIRED_STOP=49,0xc044,0xc915


@lru_cache(None)
def program():
    old=Dw.program();s=old['symbols'];data=old['source_payload'];blob=old['images']['DW_CORE']
    assert 0xc000+len(blob)==START and Parent.Area.Core.program()['score_placements']
    for r in Parent.Area.Core.program()['score_placements']:
        assert r['bank']!=51 or off(51,STOP)<=r['file'][0]or r['file'][1]<=off(51,START)
    text=['.segment "SC_DW"'];sites=[]
    for site,t in sorted(old['tables'].items()):
        calls=[r for r in old['instructions']if s[f'DwDispatch{site:04X}']<=r['pc']<s[f'DwVectors{site:04X}']
            and r['op']=='JSR'and r.get('operand')==s['DwP802C']]
        assert len(calls)==1
        sites.append(dict(original_site=site,call_PC=calls[0]['pc'],source_start=t['start'],source_stop=t['stop'],slots=len(t['targets'])))
        name=f'ScDwRead{site:04X}';table=f'ScDwVectors{site:04X}'
        text.extend([name+':',f'lda {table}-1,y','pha','iny',f'lda {table}-1,y','sta $df','pla','sta $de','rts',table+':',
            '.byte '+','.join(str(v)for v in data[t['start']-0x8000:t['stop']-0x8000])])
    incoming=[r['pc']for r in old['instructions']if r['op']in('JSR','JMP')and r.get('operand')==s['DwP802C']]
    assert sorted(incoming)==sorted(r['call_PC']for r in sites)
    new=Dw.D.assemble('\n'.join(text)+'\n',{'SC_DW':(START,STOP-START)})
    assert len(new['images']['SC_DW'])==144 and START+len(new['images']['SC_DW'])==STOP
    rows=[];patched=bytearray(blob)
    for row in sites:
        pc=row['call_PC'];before=b'\x20'+s['DwP802C'].to_bytes(2,'little')
        target=new['symbols'][f'ScDwRead{row["original_site"]:04X}'];after=b'\x20'+target.to_bytes(2,'little')
        assert blob[pc-0xc000:pc-0xc000+3]==before
        patched[pc-0xc000:pc-0xc000+3]=after
        rows.append(dict(bank=51,PC=pc,offset=off(51,pc),before=before,after=after,
            role=f'DW original virtual-vector reader {row["original_site"]:04X}'))
        row.update(helper_PC=target,table_PC=new['symbols'][f'ScDwVectors{row["original_site"]:04X}'])
    before=Parent.Area.Core.preimage(51,START,STOP-START)
    rows.append(dict(bank=51,PC=START,offset=off(51,START),before=before,after=new['images']['SC_DW'],
        role='Root-reserved original DW vectors88B and four exact reader helpers56B'))
    native=dict(old);native['symbols']=dict(s,**new['symbols']);native['images']=dict(old['images'],DW_CORE=bytes(patched)+new['images']['SC_DW'])
    native['instructions']=list(old['instructions'])+list(new['instructions'])
    rows.sort(key=lambda r:r['offset']);assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return dict(records=tuple(rows),old=old,native=native,extra=new,sites=sites,
        reserved_C51=[START,STOP],retired_C49=[RETIRED_START,RETIRED_STOP],retired_bytes=RETIRED_STOP-RETIRED_START)


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    rows=program()['records']
    for r in rows:
        at=r['offset'];assert raw[at:at+len(r['before'])]==r['before'],r['role']
    return rows


def apply_rows(image,reverse=False):
    out=bytearray(image)
    for r in program()['records']:
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert out[at:at+len(before)]==before,r['role'];out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):plan(raw);return apply_rows(raw)


def inverse(image):
    raw=apply_rows(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)
