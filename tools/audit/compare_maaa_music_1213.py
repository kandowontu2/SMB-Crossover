"""Compare the supplied Supermaaa and SMB sound engines by ordered APU writes."""
from pathlib import Path
from hashlib import sha256
import json
from verify_native_relocation import NesMPU

class Audio(list):
    def __init__(self,rom,base):
        super().__init__([0]*65536)
        self.events=[]
        self[base:base+len(rom)]=rom
        self[0x770]=1
    def __setitem__(self,k,v):
        if isinstance(k,int) and 0x4000<=k<=0x4017:self.events.append((k-0x4000,v))
        super().__setitem__(k,v)

def player(blob,base,entry):
    m=Audio(blob,base)
    c=NesMPU(memory=m)
    def tick(area,event):
        m.events.clear()
        m[0xfb]=area;m[0xfc]=event
        c.pc=entry;c.sp=0xfd;m[0x1fe]=0xff;m[0x1ff]=0x5f
        for _ in range(8000):
            if c.pc==0x6000:return m.events.copy()
            assert 0x8000<=c.pc and m[c.pc],hex(c.pc)
            c.step()
        raise AssertionError(hex(c.pc))
    return tick

def main():
    d=Path('C:/NES')
    stock=(d/'Super Mario Bros. (World).nes').read_bytes()
    mod=next((d/'the stash').glob('super_maaaa*.nes')).read_bytes()
    assert mod[0x2ce3:0x2cf3]==stock[0x72e0:0x72f0]
    nightly=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert nightly[0xb106:0xb10b]==bytes.fromhex('2058b43c21')
    assert mod[0x3357:0x335c]==bytes.fromhex('20a9b63d21')
    assert nightly[0xb468:0xb4c8]==mod[0x36b9:0x3719]
    corrected=bytearray(mod)
    corrected[0x335a]=nightly[0xb109]
    control=player(corrected[0x2010:0x4010],0xa000,0xacd3)
    corrected_diff=0
    rows=[]
    for i in range(14):
        original=player(stock[16:32784],0x8000,0xf2d0)
        hack=player(mod[0x2010:0x4010],0xa000,0xacd3)
        errors=0;first=None;pitch=0;digest=sha256();effective=0;removed=0
        for frame in range(4096 if i<7 else 1250):
            args=((1<<i if i<7 else 1) if frame==0 else 0,(1<<(i-7)) if i>=7 and frame==36 else 0)
            a=original(*args);b=hack(*args)
            # Collapse only consecutive triangle linear-counter writes.
            # Keep every timer-high, length reload and APU enable in order.
            def normalized(seq):
                return [pair for i,pair in enumerate(seq)
                        if not (pair[0]==8 and i+1<len(seq) and seq[i+1][0]==8)]
            if i==12:corrected_diff+=a!=control(*args)
            effective+=normalized(a)!=normalized(b)
            removed+=len(a)-len(b)
            if a!=b:
                errors+=1
                if first is None:first=(frame,a,b)
            pitch+=sum(reg in (2,6,10) for reg,v in b)
            digest.update(bytes([len(b)]))
            for pair in b:digest.update(bytes(pair))
        rows.append(dict(index=i,frames=frame+1,different=errors,first=first,pitch=pitch,mod_hash=digest.hexdigest(),
                         normalized_differences=effective,extra_stock_writes=removed))
        print(i,errors,pitch,effective,removed,flush=True)
    out=Path('build/maaa-music-1213');out.mkdir(exist_ok=True,parents=True)
    print('Stock differences with nightly triangle offset',corrected_diff)
    (out/'music.json').write_text(json.dumps(dict(stock=sha256(stock).hexdigest(),mod=sha256(mod).hexdigest(),rows=rows,
        nightly=sha256(nightly).hexdigest(),corrected_diff=corrected_diff,
        scope='Native source engines only. Nightly level-clear score and triangle offset inspected statically.'),indent=2)+'\n')
if __name__=='__main__':main()
