"""Keep generic cold-music scratch away from the live Zelda II score.

Source-only local composer. No ROM file or emulator output. The workspaces
remain provisional until the separate lifetime qualifier grants their use.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import incremental_music_1214 as Routes
import music_sonic_route_1214 as Sonic

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
EXT=Routes.S.EXT
MAIN=0xDA2C
AUX=0xD767
MAIN_BYTES=466
AUX_BYTES=25

def directories(raw,relocated=False):
    tracks=json.loads((ROOT/'docs/qa/music-eight-1214.json').read_bytes())['tracks']
    dirs={n:(1 if n in ('SHINOBI','GB PIT')else 2,[tuple(tracks[n]['parts'][0][:2])])for n in Routes.NAMES if n in tracks}
    o=Routes.routes(dirs,transform=Sonic.route);z=o['symbols']
    count=sum(len(p)for _,p in Routes.C.I.FIXED)
    for i,n in enumerate([n for n in Routes.NAMES if n in tracks],count):
        meta_at=EXT+MAIN_BYTES+1+i if relocated else EXT+z['Meta']-0xDC00+i
        # Compile the new label position from the original immutable directory.
        lo_at=EXT+relocated_object(dirs)['symbols']['Lower']-MAIN+i if relocated else EXT+z['Lower']-0xDC00+i
        meta=raw[meta_at];lo=raw[lo_at]
        dirs[n]=(dirs[n][0],[(lo+256*(meta&3),(meta&252)<<3)])
    return dirs

def current(raw):
    obj=Routes.routes(directories(raw),transform=Sonic.route)
    at=Routes.S.M.off(14,Routes.S.START)
    assert raw[at:at+len(obj['images']['HOOK'])]==obj['images']['HOOK']
    assert raw[EXT:EXT+512]==obj['images']['EXT'].ljust(512,b'\0')
    return obj

def source(raw):
    assemble=Routes.S.M.assemble;captured=[]
    def take(text,layout):
        captured.append(text)
        return assemble(text,layout)
    with patch.object(Routes.S.M,'assemble',take):
        obj=Routes.routes(directories(raw),transform=Sonic.route)
    text=captured[-1]
    assert len(captured)>=1 and obj['images']==current(raw)['images']
    return text,obj

def relocate(text):
    """Only routing, copy destinations and source placement change."""
    assert text.count('CacheExit:\n jmp Restore\nCold:')==1
    text=text.replace(' bne CacheExit',' bne Restore')
    text=text.replace(' bne Cold\nCacheExit:\n jmp Restore\nCold:',' beq Restore\nCold:')
    assert 'CacheExit:'not in text
    text=text.replace(' tax\n bne More\n jmp RestoreSunny\nMore:',' tax\n beq RestoreSunny\nMore:',1)
    old='''PageOne:
 lda $2007
 sta $dc00,x
 inx
 bne PageOne
PageTwo:
 lda $2007
 sta $dd00,x
 inx
 bne PageTwo
 pla
 cmp #6
 bcs NewTag
 jmp LegacyRoute
NewTag:
 jmp Extended
ArthurEntry:'''
    # X=46..255 stores precisely the remaining210 main bytes; X then wraps
    # to0 for the25-byte directory. Neither loop touches the score atDC00.
    new='''PageOne:
 lda $2007
 sta $da2c,x
 inx
 bne PageOne
 ldx #46
PageTwo:
 lda $2007
 sta $dafe,x
 inx
 bne PageTwo
PageMeta:
 lda $2007
 sta $d767,x
 inx
 cpx #25
 bne PageMeta
 jmp Dispatch
 .byte 234
ArthurEntry:'''
    assert text.count(old)==1;text=text.replace(old,new)
    start='''.segment "EXT"
Extended:'''
    dispatch='''.segment "EXT"
Dispatch:
 pla
 cmp #6
 bcs NewTag
 jmp LegacyRoute
NewTag:
 jmp Extended
Extended:'''
    assert text.count(start)==1;text=text.replace(start,dispatch)
    loaded='''Loaded:
 pla
 tax
 lda Tags,x
 sta $dff0
 lda #0
 sta $5113
 rts
'''
    assert text.count(loaded)==1;text=text.replace(loaded,'')
    # LegacyRoute has no public/callable ingress: Dispatch alone reachesit,
    # afterMore already invalidatedDFF0. Fund its explicit Loaded edge by
    # removing precisely that duplicated invalidation store.
    needle='LegacyRoute:\n tax\n lda #0\n sta $dff0\n'
    assert text.count(needle)==1;text=text.replace(needle,'LegacyRoute:\n tax\n lda #0\n')
    needle='Score:\n lda #6\n jsr OldDecode\nDecode:'
    assert text.count(needle)==1;text=text.replace(needle,'Score:\n lda #6\n jsr OldDecode\n jmp Loaded\nDecode:')
    assert text.count('Single:\n jmp Loaded')==1
    text=text.replace('Single:\n jmp Loaded','Single:\n'+loaded.rstrip())
    before,tail=text.split('Index: .byte 0\n')
    table,tail=tail.split('Lower: .byte ',1)
    assert table.startswith('Meta: .byte ')and len(table.split(' ',2)[2].strip().split(','))==24
    text=before+'Lower: .byte '+tail
    text+='\n.segment "AUX"\nIndex: .byte 0\n'+table
    return text

def relocated_object(dirs):
    assemble=Routes.S.M.assemble
    def compile_(text,layout):
        assert layout['EXT']==(0xDC00,512)
        return assemble(relocate(text),dict(layout,EXT=(MAIN,468),AUX=(AUX,AUX_BYTES)))
    with patch.object(Routes.S.M,'assemble',compile_):
        return Routes.routes(dirs,transform=Sonic.route)

def program(raw,relocated=False):
    dirs=directories(raw,relocated)
    old=Routes.routes(dirs,transform=Sonic.route);new=relocated_object(dirs)
    assert len(new['images']['EXT'])==MAIN_BYTES and len(new['images']['AUX'])==AUX_BYTES
    assert len(old['images']['HOOK'])==len(new['images']['HOOK'])==660
    for label in ('Browser','Game','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert old['symbols'][label]==new['symbols'][label],label
    at=Routes.S.M.off(14,Routes.S.START)
    records=((at,bytes(old['images']['HOOK']),bytes(new['images']['HOOK'])),
             (EXT,old['images']['EXT'].ljust(512,b'\0'),(new['images']['EXT']+new['images']['AUX']).ljust(512,b'\0')))
    for start,before,after in records:
        assert raw[start:start+len(before)]==(after if relocated else before),(hex(start),'Current local preimage')
    return dict(old=old,new=new,records=records)

def transform(raw,reverse=False,*,grant=False):
    assert grant,'Workspace lifetime/owner grant required before composition'
    # Exactfullrecord validation follows the discriminator; bothdirections
    # remain locallyidempotent afterinstallation and preserve disjointlayers.
    assert raw[EXT]in(0x48,0x68),'Unexpected generic extension ingress'
    relocated=raw[EXT]==0x68
    p=program(raw,relocated)
    if relocated==(not reverse):return bytes(raw)
    out=bytearray(raw)
    for at,before,after in p['records']:
        out[at:at+len(before)]=before if reverse else after
    return bytes(out)

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=Routes.S.ROM.read_bytes();text,obj=source(raw);z=obj['symbols'];provisional=program(raw)
    report=dict(passed=False,source_only=True,current_SHA256=H(raw),allocation_granted=False,
        sizes={k:len(v)for k,v in obj['images'].items()},symbols=z,
        source=text,new_sizes={k:len(v)for k,v in provisional['new']['images'].items()},
        proposed_workspaces=[[MAIN,MAIN+MAIN_BYTES],[AUX,AUX+AUX_BYTES]],
        exact_external_entries_preserved=True,source_SHA256=H(Path(__file__).read_bytes()))
    path=a.output/'receipt.json';q=json.loads(path.read_bytes());q['ZeldaII_loader_workspace_1214']=report
    path.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('ZELDA_WORKSPACE_SOURCE',json.dumps(dict(sizes=report['sizes'],symbols={k:z[k]for k in ('Meta','Lower','Index','Loaded','Extended','Fetch','StreamStart')})),flush=True)

if __name__=='__main__':main()
