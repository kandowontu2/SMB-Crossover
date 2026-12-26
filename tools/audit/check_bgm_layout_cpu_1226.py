"""Execute the unfunded layout against an isolated CPU test bus only."""
from pathlib import Path
import json
from py65.devices.mpu6502 import MPU
from study_bgm_layout_1226 import plan,H,PIN

class Bus(list):
    def __init__(self,image,obj):
        super().__init__([0]*65536)
        self.chr=bytearray(image[1048592:])
        ext=obj['images']
        packet=ext['EXT'].ljust(466,b'\0')+ext['AUX'].ljust(25,b'\0')[::-1]+ext['SPLIT'][::-1]
        assert len(packet)==510
        self.chr[493*1024+512:493*1024+1022]=packet
        self[0xa3e5:0xa3e5+250]=ext['LOAD']
        self[0xa4f6:0xa4f6+len(ext['SUN'])]=ext['SUN']
        self[0xd800:0xd900]=self.chr[743*1024:743*1024+256]
        self.banks={k:bytearray(8192) for k in (0,5,6)}
        self.windows=[]
        self.high=0
        self.page=7
        self.window=0
        self.toggle=0
        self.bank=0
        self.old=0
        self.scroll=[]
        self.poll=False
        self[0x779]=168

    def __getitem__(self,a):
        if a==0x2002:
            self.toggle=0
            self.poll=not self.poll
            if self.poll:return 0
            self.window=self.cpu.processorCycles
            return 128
        if a==0x2007:
            old=self.old
            self.old=self.chr[self.page*1024+(self.address&1023)] if self.address<8192 else 0
            self.address+=1
            return old
        if isinstance(a,int) and 0x6000<=a<0x8000:
            return self.banks[self.bank][a-0x6000]
        return super().__getitem__(a)

    def __setitem__(self,a,v):
        if isinstance(a,slice):
            super().__setitem__(a,v)
            return
        if 0x6000<=a<0x8000:
            assert self.bank in (5,6)
            self.banks[self.bank][a-0x6000]=v
        elif a==0x5113:self.bank=v
        elif a==0x5130:self.high=v
        elif a==0x512b:self.page=self.high*256+v
        elif a==0x2006:
            self.address=self.address+v if self.toggle else v*256
            self.toggle^=1
        elif a==0x2005:
            self.scroll.append(v)
            self.toggle^=1
        elif a==0x2000:
            assert v==40 and self.scroll==[0,0] and self.page==7 and self.high==0 and not self.toggle
            self.scroll.clear()
            self.windows.append(self.cpu.processorCycles+4-self.window)
        else:
            # $3000 is a synthetic flat scratch array, NOT a hardware mapping.
            assert a<0x800 or 0x3000<=a<0x3080 or 0xd767<=a<0xdc00 or a==0xdff0,hex(a)
            super().__setitem__(a,v)


def test(build=plan,output='bgm-layout-cpu-1226.json',raw=None):
    if raw is None:raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    obj=build(raw)
    ledger=json.loads(Path('docs/qa/bgm-bank-fit-1226.json').read_bytes())
    assert ledger['nightly']==H(raw)==PIN
    z=obj['symbols']
    rows=[]
    for tag in range(16):
        b=Bus(raw,obj)
        c=b.cpu=MPU(memory=b,pc=z['Route'])
        c.sp=0xcf
        c.stPushWord(0x8fff)
        c.a=c.y=tag
        c.x=0
        for _ in range(2000000):
            if c.pc==0x9000:break
            c.step()
        else:raise AssertionError((tag,hex(c.pc),len(b.windows)))
        assert c.sp==0xcf and c.a==0 and b.bank==0 and b[0xdff0]==b[z['Tags']+tag]
        for row in ledger['rows']:
            if row['tag']==tag:
                digest=H(b.banks[row['bank']])
                assert digest==row['output_SHA256'],(tag,row['bank'],digest)
        assert max(b.windows)+128<2273
        rows.append(dict(tag=tag,bursts=len(b.windows),cycles_excluding_wait=c.processorCycles,max_window=max(b.windows)))
        print(rows[-1],flush=True)
    (Path('docs/qa')/output).write_text(json.dumps(dict(
        parent=PIN,rows=rows,layout={k:len(v) for k,v in obj['images'].items()},
        scope='Synthetic unallocated 128-byte cache, Route to RTS, simulated vblank. No ROM file or hardware grant.'),indent=2)+'\n')

if __name__=='__main__':
    test()
