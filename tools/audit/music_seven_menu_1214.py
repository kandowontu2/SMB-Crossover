"""Sonic and Super Sonic Music Test access through the normal menu."""
from music_five_menu_1214 import ROOT,F,S,Menu,json,patch,WATCH

OUT=ROOT/'build/music-seven-menu-1214'

def check(image,count):
    rows={}
    tracks=json.loads((ROOT/'docs/qa/sonic-music-shared-1214.json').read_bytes())['checks']
    for pos,form in enumerate(('sonic','super'),count-1):
        with patch.object(Menu,'WATCH',WATCH):
            cues=Menu.menu(image,pos,count)
        for i,(r,c) in enumerate(zip(cues,tracks[form]['cues'],strict=True)):
            assert r['songs'].get('s'+str(c['track']),0)>=275 and r['stores'],(form,i,r)
        rows[form]=cues
        print(form,len(cues),flush=True)
    return rows

if __name__=='__main__':
    with patch.object(F,'OUT',OUT):
        image,r=F.build(S.ROM.read_bytes(),gb=True,sonic=True,buster=True)
    rows=check(image,74)
    (OUT/'proof.json').write_text(json.dumps(dict(image=r['image'],rows=rows),indent=2)+'\n')
