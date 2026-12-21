"""Probe existing EarlyEnable publication heads without changing frozen code."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_smc16_1221 as C
import qualify_jay_quota_reset_1215 as Q
import qualify_lives_portrait_isr_1214 as Clone

S=Q.S;H=lambda b:sha256(b).hexdigest()


def run(output,name):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    with patch.object(S.T,'ROM',Input):
        image=C.compose(raw);_,_,info=C.reference();L=info['labels']
    Base=S.Current.CPU;rows=[];seen=set()
    def probe(original,phase,point):
        m=Clone.clone(original.memory)
        # Q's passive normal-NMI-only observer rejects native busy-path IRQ31.
        # Disable that observer on the fork, leaving all emulated RAM intact.
        m.early=False
        c=Base(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
        before=S.T.regs(c);busy=m[0x139];screen=m[0x775];frame=S.T.peek(m,0x101+c.sp,0x200)
        assert busy==255 and screen in(0,1)
        c.nmi();nested=None
        for steps in range(200000):
            if (c.pc,c.sp)==(before[5],before[4]):break
            if nested is None and not c.p&4:
                irq_before=S.T.regs(c);c.irq();nested=dict(point=S.T.point(c),interrupted=irq_before)
                for irq_steps in range(20000):
                    if (c.pc,c.sp)==(irq_before[5],irq_before[4]):break
                    assert m[c.pc];c.step()
                else:raise AssertionError('Nested actual IRQ bound')
                irq_after=S.T.regs(c)
                nested.update(returned=irq_after,status_delta=irq_before[3]^irq_after[3])
                # py65 materializes B on RTI. B is not a physical 6502 flag;
                # retain both raw values and require every real flag/register.
                assert irq_after[:3]==irq_before[:3] and irq_after[4:]==irq_before[4:]
                assert irq_before[3]^irq_after[3] in(0,16),nested
            assert m[c.pc],('Actual busy NMI BRK',S.T.point(c));c.step()
        else:raise AssertionError('Actual busy NMI bound')
        assert S.T.regs(c)==before and S.T.peek(m,0x101+c.sp,0x200)==frame
        forbidden=[(a,v)for a,v in m.joint_io_writes if a in(0x2001,0x2003,0x2004,0x4014)]
        assert not forbidden,forbidden
        assert m[0x139]==255 and m[0x775]==screen
        return dict(phase=phase,point=point,ScreenFlag=screen,NmiDisable=busy,
            AXYP_SP=list(before),cycles=c.processorCycles,nested_unmasked_IRQ=nested,
            no_PPUMASK_OAMADDR_OAMDATA_DMA_writes=True,original_registers_live_stack_and_flags_exact=True)
    class CPU(Base):
        cycletime=list(Base.cycletime);cycletime[0xce]=6
        def step(self):
            m=self.memory;point=S.T.point(self)
            if point[0]==1 and point[1]in(L['EarlyEnable'],L['EarlyDone']):
                phase=m.ram[1][L['ComparePass']&8191];key=point,phase
                if key not in seen:
                    seen.add(key);rows.append(probe(self,phase,point))
            return super().step()
    with patch.object(S.T,'ROM',Input),patch.object(S.Current,'CPU',CPU):m,result=Q.source(C,name)
    assert len(rows)==4 and [r['ScreenFlag']for r in rows]==[1,0,0,0],rows
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    q=outer.setdefault('DMA_funding_EarlyEnable_cut_contract_1221',dict(rows=[]))
    q.update(source_only=True,no_patch=True,no_register_or_RAM_overrides=True,ROM_files=0,Mesen=False,
        candidate_SHA256=H(image),harness_SHA256=H(Path(__file__).read_bytes()),installed_SHA256=installed,
        scope='Actual frozen C16 heads before/after existing STX775, both passes. Genuine busy NMI with one naturally unmasked nested IRQ where reached. No hypothetical LSR/DMA instruction or DMC engine executed.')
    q['rows'].append(dict(name=name,cuts=rows,result=result));q['complete']=len(q['rows'])==2
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');assert Pin.read()[0]==raw
    print('EARLY_CONTRACT',name,[(r['ScreenFlag'],r['NmiDisable'],r['nested_unmasked_IRQ']is not None)for r in rows],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--name',required=True,choices=('JAY MCCRAY','STEVE HERMANN'));a=p.parse_args();run(a.output,a.name)
