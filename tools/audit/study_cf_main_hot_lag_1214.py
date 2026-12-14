"""Current four-class ContraForce Main cost census; one aggregate, no ROM."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from collections import deque
from functools import lru_cache
from unittest.mock import patch
import study_shared_main_calls_1203 as Main
import check_zelda2_archive_1213 as Boot

PARENT='d97a43f79298d25f0666b2df50f061d12cda4ae8317644e8f9ac3c10b5d4ed81'
H=lambda b:sha256(b).hexdigest()


@lru_cache(None)
def boot_banks(raw):
    archive=raw[1048592+743*1024:1048592+756*1024]
    m=Boot.Bus(raw,archive);c=Boot.NesMPU(memory=m,pc=0xd900)
    c.sp=0xd7;c.stPushWord(0x7aff)
    for steps in range(8000000):
        if c.pc==0x7b00:break
        assert m[c.pc],('Actual current archive bootstrap BRK',hex(c.pc))
        c.step()
    else:raise AssertionError(('Actual current archive bootstrap bound',hex(c.pc)))
    assert c.sp==0xd7 and m.low==0 and m.a==0xbe
    assert bytes(m.ram[4][0x1ff0:0x1ff4])==bytes((83,89,11,3))
    return tuple(bytes(v)for v in m.ram[4:8]),dict(cycles=c.processorCycles,steps=steps,
        RAM4_7_SHA256=[H(v)for v in m.ram[4:8]],actual_current_PPU_archive=True)


class Bus64(Main.T.AuditBus):
    """Retain established peripherals, with eight physical MMC5 WRAM banks."""
    def __init__(self,*args,**kwargs):
        self.low_bank=0;super().__init__(*args,**kwargs)
        self.ram.extend(bytearray(v)for v in boot_banks(self.bundle['raw'])[0])
    def __getitem__(self,address):
        if address==0x2002:
            self.toggle=0;self.joint_reads.append((address,128));return 128
        if isinstance(address,int)and 0x6000<=address<0x8000 and self.low_bank:
            return self.ram[self.low_bank][address&8191]
        if isinstance(address,int)and 0x8000<=address<=0xffff:
            tag=self.rawtags[(address-0x8000)//8192]
            if not tag&128:
                if tag&7==0:return list.__getitem__(self,0x6000+(address&8191))
                return self.ram[tag&7][address&8191]
        return super().__getitem__(address)
    def __setitem__(self,address,value):
        if isinstance(address,int)and 0x6000<=address<0x8000 and self.low_bank:
            value&=255;self.writes.append((address,value))
            self.ram_writes.append((self.low_bank,address&8191,value))
            self.ram[self.low_bank][address&8191]=value;return
        if isinstance(address,int)and 0x8000<=address<=0xffff:
            tag=self.rawtags[(address-0x8000)//8192]
            if not tag&128:
                value&=255;bank=tag&7;offset=address&8191
                self.writes.append((address,value));self.ram_writes.append((bank,offset,value))
                if self.protection==[2,1]:
                    if bank==0:list.__setitem__(self,0x6000+offset,value)
                    else:self.ram[bank][offset]=value
                else:self.blocked.append((bank,offset,value))
                return
        result=super().__setitem__(address,value)
        if address==0x5113:self.low_bank=value&7
        return result


def normal_nmi(m):
    T=Main.T;T.N.put(m,NmiDisable=0)
    c=T.N.NesMPU(memory=m,pc=0x5b00);c.sp,c.p=224,0x31
    smc=T.peek(m,0x15a,0x17b);c.nmi();history=deque(maxlen=12)
    for _ in range(200000):
        if(c.pc,c.sp)==(0x5b00,224):break
        assert m[c.pc],('CF current normalNMI BRK',T.point(c),T.regs(c),m.rawtags,list(history))
        history.append(T.point(c));c.step()
    else:raise AssertionError(('CF current normalNMI bound',T.point(c)))
    assert T.peek(m,0x15a,0x17b)==smc
    return c.processorCycles


def run(output):
    raw=Main.T.ROM.read_bytes();assert H(raw)==PARENT
    q=dict(passed=False,current_SHA256=H(raw),source_only=True,Mesen=False,ROM_files=0,
           source_SHA256=H(Path(__file__).read_bytes()),rows=[],bootstrap=boot_banks(raw)[1],
           fixture='Actual current RAM4..7 cold archive, then genuine menu/Start; available-vblank status for explicit constructor wait. No physical cadence claim.')
    path=output/'receipt.json';combined=json.loads(path.read_bytes());combined['CF_current_profile']=q
    def save():path.write_text(json.dumps(combined,separators=(',',':'))+'\n')
    with Main.T.context(),patch.object(Main.T.W,'ControllerBus',Bus64),\
         patch.object(Main.T.B.Profile,'normal_nmi',normal_nmi):
        for name in('BURNS','SMITH','IRON','BEANS'):
            m=Main.T.Q.P.start(raw,name)
            for _ in range(4):Main.T.B.main_step(m,0,Main.Calls())
            for phase,pad,warm in(('idle',0,0),('walk',1,4),('attack',64,8),('B+A',192,4)):
                for _ in range(warm):Main.T.B.main_step(m,pad,Main.Calls())
                trace=Main.Calls();main,nmi=Main.T.B.main_step(m,pad,trace)
                row=dict(name=name,phase=phase,Main=main,NMI=nmi,minimum_SP=trace.minimum,
                    banks=dict(trace.banks),
                    top_regions=[dict(tag=t,PC=hex(pc),cycles=n)for(t,pc),n in trace.regions.most_common(24)],
                    completed=Main.summary(trace.closed,40),elided=Main.summary(trace.elided,20),
                    far=[dict(tag=t,PC=hex(pc),calls=n)for(t,pc),n in trace.far.most_common(40)])
                q['rows'].append(row);save()
                print('CF_CURRENT_MAIN',name,phase,main,nmi,
                      json.dumps(row['completed'][:15],separators=(',',':')),flush=True)
    q['passed']=True;save()


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    run(ap.parse_args().output)
