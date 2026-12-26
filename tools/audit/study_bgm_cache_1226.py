"""Test a fixed 64/128-byte refill as an alternative to staging full banks.

No cartridge addresses assigned. The cache, input cursor and code all live
in synthetic test memory. The caller selects each contiguous fragment.
"""
from pathlib import Path
from collections import Counter
import json
from py65.devices.mpu6502 import MPU
import study_bgm_burst_1226 as base

ASM = """
.segment "TEST"
Fetch:
 stx $10
 ldx $11
 cpx #64
 bcc Cached
Refill:
 bit $2002
Wait:
 bit $2002
 bpl Wait
 lda $12
 sta $5130
 lda $13
 sta $5127
 sta $512b
 lda $14
 sta $2006
 lda $15
 sta $2006
 lda $2007
 ldx #0
Copy:
 lda $2007
 sta $6000,x
 inx
 cpx #64
 bne Copy
""" + base.SOURCE[base.SOURCE.index('UpperA:'):base.SOURCE.index(' rts')] + """
 clc
 lda $15
 adc #64
 sta $15
 bcc Same
 inc $14
Same:
 ldx $16
 lda #0
 sta $16
Cached:
 lda $6000,x
 inx
 stx $11
 ldx $10
 rts
"""


class Bus(base.Bus):
    def __getitem__(self,key):
        if key==0x2002:
            self.toggle=0
            self.waiting=not self.waiting
            if self.waiting:
                return 0
            self.start=self.cpu.processorCycles
            return 128
        return super().__getitem__(key)

    def __setitem__(self,key,value):
        if 16<=key<=22:
            list.__setitem__(self,key,value)
            return
        super().__setitem__(key,value)
        if key==0x2005 and not self.toggle:
            assert self.scroll==[19,27] and self.last==self.expected
            assert self.pages=={0x5127:521,0x512b:298} and self.upper==3
            self.scroll.clear()
            self.windows.append(self.cpu.processorCycles+4-self.start)


def run(size,ledger):
    source=ASM if size==64 else ASM.replace(' cpx #64\n bcc Cached',' bpl Cached').replace(' cpx #64\n bne Copy',' bpl Copy').replace(' adc #64',' adc #128')
    obj=base.assemble(source,{'TEST':(0x9000,160)})
    z=obj['symbols']
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert base.fit.H(raw)==base.fit.PIN
    rom=raw[base.fit.V1.CHR:]
    counts=Counter()
    windows=[]
    calls=0
    for last in (0x5127,0x512b):
        bus=Bus(rom)
        code=bytearray(obj['images']['TEST'])
        for name,value in dict(UpperA=2,LowA=9,UpperB=1,LowB=42,OldUpper=3,
                               OldControl=32,ScrollX=19,ScrollY=27).items():
            code[z[name]-0x9000+1]=value
        if last==0x5127:
            a,b=z['UpperA']-0x9000,z['UpperB']-0x9000
            code[a:b],code[b:b+10]=code[b:b+10],code[a:b]
        list.__setitem__(bus,slice(0x9000,0x9000+len(code)),code)
        bus.expected=bus.last=last
        bus.windows=windows
        bus.waiting=False
        cpu=bus.cpu=MPU(memory=bus,pc=0x9000)
        list.__setitem__(bus,0x1fe,0xff)
        list.__setitem__(bus,0x1ff,0x8f)
        def fetch(at,n):
            nonlocal calls
            assert 0<n<=1024-(at%1024)
            addr=0x1c00+(at&(1024-size))
            list.__setitem__(bus,slice(17,23),[size,at>>18,(at>>10)&255,addr>>8,addr&255,at&(size-1)])
            values=bytearray()
            for i in range(n):
                cpu.sp=0xfd
                cpu.x=x=i&255
                cpu.y=y=(i+53)&255
                cpu.pc=0x9000
                for _ in range(700):
                    cpu.step()
                    if cpu.pc==0x9000: break
                assert cpu.pc==0x9000 and cpu.sp==255 and cpu.x==x and cpu.y==y
                values.append(cpu.a)
            calls+=n
            assert values==rom[at:at+n]
            return values
        for tag in range(16):
            start=len(windows)
            # Include the extension and all four-byte chain descriptors.
            ext=fetch(493*1024+512,512) if tag else None
            if tag==0:
                cursor=743*1024+613+413+225+2077+100+255

            elif tag<6:
                cursor={1:308,2:111}.get(tag,476)*1024
            else:
                idx=ext[509-(tag-6)]&127
                lower=list(ext[210:234])
                meta=list(ext[467:491][::-1])
            results=[r for r in ledger if r['tag']==tag]
            block=bytearray()
            remaining=sum(r['encoded_bytes'] for r in results)
            for row in results:
                if tag in (3,4,5) and row['bank']==6:
                    i=tag-3
                    cursor=(256+ext[499-i])*1024+256*ext[496-i]+ext[493-i]
                    block.clear()
                target=row['encoded_bytes']
                while len(block)<target:
                    if tag<6:
                        n=min(1024-cursor%1024,target-len(block))
                        block.extend(fetch(cursor,n))
                        cursor+=n
                    else:
                        m=meta[idx]
                        pos=(lower[idx]+256*(m&3))*1024+(m>>5)*256+(m&28)*8
                        if idx>=16:
                            lo,hi,lower[idx],meta[idx]=fetch(pos,4)
                            pos+=4
                            n=lo+256*hi
                        else:
                            n=1024-pos%1024
                            idx+=1
                        block.extend(fetch(pos,min(n,remaining-len(block))))
                assert base.fit.H(block[:target])==row['encoded_SHA256']
                del block[:target]
                remaining-=target
            counts[tag]+=len(windows)-start
    assert max(windows)+128<2273
    print(len(code),len(windows),max(windows),calls)
    result=dict(nightly=base.fit.PIN,worker_bytes=len(code),windows=len(windows),
                max_cycles_to_scroll_restore=max(windows),byte_calls=calls,
                windows_both_orders=dict(counts),
                scope='Synthetic cache and register shadows. CPU fetch, host fragment parser. No allocation, mounted ROM or native test.')
    return result


if __name__=='__main__':
    ledger=json.loads(Path('docs/qa/bgm-bank-fit-1226.json').read_bytes())['rows']
    results={size:run(size,ledger) for size in (64,128)}
    Path('docs/qa/bgm-cache-1226.json').write_text(json.dumps(results,indent=2)+'\n')
