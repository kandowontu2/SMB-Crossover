"""Observe the current normal menu's reads of the existing A81 name table."""
from pathlib import Path
from unittest.mock import patch
import run_roster_empty_cadence_1122 as R

def inspect(raw):
    bundle=dict(R.Authority.scoped_load(R.Authority.AUTHORITY),raw=raw)
    F=R.Census.I.UI.F
    invoke=F.invoke
    reads=set()
    def observe(c):
        if c.pc<0xa000 or c.pc>=0xc000:return
        m=c.memory
        if m.rawtags[1]!=209:return
        if m[c.pc:c.pc+2] if False else False:pass
        if m[c.pc]==0xb1 and m[c.pc+1]==5:
            a=m[5]+256*m[6]+c.y
            if 0xb840<=a<0xbb10:reads.add(a)
    def wrapped(m,name,**kwargs):
        assert 'watch'not in kwargs
        return invoke(m,name,watch=observe,**kwargs)
    with patch.object(R.Census.W,'bundle',lambda image:bundle if image is raw else None),patch.object(F,'invoke',wrapped):
        roster=R.Census.inventory(raw)
    menu={int((a-0xb840)//16)for a in reads}
    bgm=set()
    at=lambda p:16+81*8192+(p&8191)
    base=16+99*8192
    for i in range(75):
        lo=raw[base+0x676+i];hi=raw[base+0x6c1+i]
        if hi>>5==5:
            p=((hi&31)|0xa0)*256+lo
            for a in range(p,p+16):
                if 0xb840<=a<0xbb10:bgm.add((a-0xb840)//16)
    def text(i):
        return ''.join(' 'if v==36 else chr(v+55)if 10<=v<=35 else '?'for v in raw[at(0xb840+16*i):at(0xb840+16*i)+16]).strip()
    return dict(menu_entries=roster['distinct_named_entries'],menu_slots=sorted(menu),BGM_slots=sorted(bgm),
                unobserved=[dict(index=i,name=text(i))for i in range(45)if i not in menu|bgm],
                all_names={i:text(i)for i in range(45)},scope='Finite menu execution and conservative complete BGM remote-pointer inventory. Other data readers and caller closure still require proof before retirement.')

if __name__=='__main__':
    raw=Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print(inspect(raw),flush=True)
