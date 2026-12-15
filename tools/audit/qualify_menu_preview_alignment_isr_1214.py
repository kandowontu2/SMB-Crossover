"""Real initialized menu IRQ/busy-NMI cuts across alignment's new heads."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import qualify_menu_preview_alignment_1214 as Q
import qualify_shared_ui_preview_1214 as ISR

C,I,F,T,N=Q.C,Q.I,Q.F,Q.T,Q.N
H=lambda b:sha256(b).hexdigest()


def one(raw,image,name):
    row=Q.inventory()['rows'][name];reached=set();counts=Counter();minimum=255
    original_clone=ISR.ISR.clone
    def probe(c,kind):
        clones=[];scratch=T.peek(c.memory,3,13)
        def clone(m):
            result=original_clone(m);result.align_isr_arena=True;clones.append(result);return result
        with patch.object(ISR.ISR,'clone',clone):result=ISR.interrupt_pair(c,kind,raw)
        for m in clones:
            assert T.peek(m,3,13)==scratch,("Alignment R0 and parent's full native scratch preserved",name,kind,T.point(c))
            assert T.peek(m,0x200,0x300)==T.peek(c.memory,0x200,0x300),('No partial OAM DMA/edit during busy NI',name,kind)
            if kind=='NMI':assert not any(at in(0x2006,0x2007,0x4014)for at,value in m.joint_io_writes),('Actual busy NI does not publish partial OAM/queue',name,T.point(c))
        return result
    class CPU(F.CurrentAuditCPU):
        def step(self):
            nonlocal minimum
            m=self.memory;tag,pc=T.point(self)
            if getattr(m,'align_isr_active',False)and not getattr(m,'align_isr_arena',False)and tag==0xc2 and(C.START<=pc<C.END or C.EXTRA<=pc<C.EXTRA_END):
                if pc not in reached:
                    reached.add(pc);assert N.get(m,'NmiDisable')==255,('Genuine menu Main busy contract',name,hex(pc))
                    for kind in('IRQ','NMI'):
                        result=probe(self,kind);counts[kind+'_masked'if result['masked']else kind]+=1
                        minimum=min(minimum,result['minimum_SP'])
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',F.P.Bus64),patch.object(N,'Bus',F.P.Bus64),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),row['slot']);selected=T.Q.P.O.UI.menu_name(m)[0];F.P.normal_nmi(m)
        for _ in range(row['select_cycle']):
            T.Q.P.O.UI.key(m,32);selected=T.Q.P.O.UI.menu_name(m)[0];F.P.normal_nmi(m)
        assert selected==name
        m.align_isr_active=True;N.invoke(m,'QueueSelection');m.align_isr_active=False
    assert counts['IRQ']and counts['NMI']and not counts['IRQ_masked'],(name,'Actual unmasked IRQ and busy NI',counts)
    return dict(passed=True,heads=sorted(reached),reached_heads=len(reached),vectors=dict(counts),minimum_SP=minimum,
        exact='Raw AXYP/live caller frame/all33SMC/maps and exact inherited ISR effect in all8 physicalWRAM/PPU/APU. R0..M1 and all OAM additionally unchanged across each vector.',
        publication='Actual main NmiDisableFF; interrupts never consume the partially translated OAM or change the helper scratch.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('names',nargs='*');a=p.parse_args()
    raw=C.Budget.compose(I.ROM.read_bytes());image=C.compose(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,rows={},source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()))
    outer['Menu_preview_alignment_ISR_1214']=q
    names=a.names or('MARIO','QUICK MAN','SYPHA','SMB1 BOWSER','CHIP','RAPHAEL','SMB2 MARIO','LINA','FF WHITE MAGE','BURNS','MR GIMMICK')
    for name in names:
        q['rows'][name]=one(raw,image,name);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('MENU_ALIGN_ISR',name,q['rows'][name]['reached_heads'],q['rows'][name]['vectors'],q['rows'][name]['minimum_SP'],flush=True)
    q['passed']=True;q['distinct_reached_heads']=len(set(pc for row in q['rows'].values()for pc in row['heads']))
    q['scope']='Actual initialized selected producers with every reached new core/exception instruction cut. All101 foreground/publication matrix is separate. No arbitrary corrupt tuples, nested NMI, physical frame timing or delivery claim.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
