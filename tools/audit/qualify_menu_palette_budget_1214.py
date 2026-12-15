"""Coupled initialized menu publishers for the source-funded queue budget."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from unittest.mock import patch
import audit_character_select_nmi_budget_1214 as Probe
import compose_menu_palette_budget_1214 as Budget
import qualify_shared_ui_preview_1214 as ISR

H=lambda b:sha256(b).hexdigest()
T=Probe.T
N=Probe.N

def compare(a,b):
    assert a.vram==b.vram,'Entire final PPU VRAM/palette'
    assert a.chr_latches==b.chr_latches,'Entire hardware CHR'
    assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300),'Entire OAM'
    assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram)),'All8 physical WRAM banks'
    assert a.rawtags==b.rawtags and a.upper==b.upper,'PRG maps'
    # The queue and the retired stack are private scratch. Generic NMI's
    # command pointer/count scratch differs with the normalized command count.
    ranges=((0x0b,0x100),(0x145,0x17b),(0x200,0x4ae),(0x504,0x2000),(0x5c00,0x8000))
    differences=[i for start,end in ranges for i in range(start,end)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not differences,('Persistent native state',differences[:20])

def matrix(raw,image,checkpoint):
    rows={};identities=Probe.I.Current.Cadence.Previous.roster(raw)
    by_slot={}
    for name,identity in identities.items():by_slot.setdefault(identity['slot'],[]).append((identity['cycle'],name))
    class Bus(Probe.I.Hot.Bus64):
        def __init__(self,*args,**kw):self.budget_tail_reads=0;super().__init__(*args,**kw)
        def __getitem__(self,at):
            if isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0xc2 and 0x1cb1<=at&8191<0x1ccc:
                self.budget_tail_reads+=1
            return super().__getitem__(at)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),\
         patch.object(N,'NesMPU',Probe.Names.Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Probe.Names.Fixture.CurrentAuditCPU):
        for slot,entries in sorted(by_slot.items()):
            machines=[]
            for data in(raw,image):
                m=N.fresh(dict(T.W.Symbols.bundle(),raw=data))
                N.put(m,AreaType=1);N.invoke(m,'GetAreaPalette');Probe.I.Hot.normal_nmi(m)
                N.put(m,CrossoverMenuIndex=slot,CrossoverMenuState=1,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255)
                result=N.invoke(m,'CrossoverMenuInput');machines.append((m,result))
            old,new=machines
            for cycle,name in sorted(entries):
                if cycle:
                    for m in(old[0],new[0]):N.put(m,NmiDisable=255)
                    old=(old[0],T.Q.P.O.UI.key(old[0],32));new=(new[0],T.Q.P.O.UI.key(new[0],32))
                assert T.Q.P.O.UI.menu_name(old[0])[0]==name and T.Q.P.O.UI.menu_name(new[0])[0]==name,(slot,cycle,name,'Actual identity')
                lengths=[m[0x4ae]for m in(old[0],new[0])]
                queues=[T.peek(m,0x4af,0x4af+length+1).hex()for m,length in zip((old[0],new[0]),lengths)]
                assert all(old[1][k]==new[1][k]for k in('A','X','Y','P')),(name,'Public menu AXYP',old[1],new[1],queues)
                for m in(old[0],new[0]):Probe.I.Hot.normal_nmi(m)
                compare(old[0],new[0])
                assert list(old[0].vram[0x3f19:0x3f1c])==[22,48,39],(name,'Initialized P2 lifetime')
                assert not new[0].budget_tail_reads,(name,'Released DROP tail has no instruction/data/alias reads')
                rows[name]=dict(slot=slot,cycle=cycle,queue_bytes=lengths,queues=queues,
                    exact='PublicAXYP/fullVRAM/palette/OAM/CHR/8WRAM/maps/persistentnative',new_DROP_tail_alias_reads=0)
                checkpoint(rows)
            print('PALETTE_BUDGET_SLOT',slot,len(rows),flush=True)
    assert set(rows)==set(identities)
    return rows

def interrupts(raw,image,checkpoint):
    rows={};drop_end=0xbc33+len(Budget.program()['drop'])
    for slot in(0,1,4):
        reached=set();counts={'IRQ':0,'NMI':0,'IRQ_masked':0};minimum=255
        def watch(c):
            nonlocal minimum
            tag,pc=T.point(c)
            if tag!=0xc2 or not(0xbb5f<=pc<0xbb70 or 0xbc33<=pc<drop_end or 0xbccc<=pc<0xbdb0):return
            if pc in reached:return
            assert N.get(c.memory,'NmiDisable')==255,('Actual Main busy control',slot,hex(pc))
            reached.add(pc);c.memory.budget_isr_arena=True
            try:
                for kind in('IRQ','NMI'):
                    result=ISR.interrupt_pair(c,kind,raw)
                    counts[kind+'_masked'if result['masked']else kind]+=1
                    minimum=min(minimum,result['minimum_SP'])
            finally:c.memory.budget_isr_arena=False
        result,changed=Probe.one(image,slot,watch=watch,capture=True)
        baseline,original=Probe.one(raw,slot,capture=True);compare(original,changed)
        assert counts['IRQ']and counts['NMI']and not counts['IRQ_masked']
        rows[str(slot)]=dict(reached_heads=len(reached),vectors=counts,minimum_SP=minimum,
            target=result['target_slot'],baseline=baseline,candidate=result,
            mask_cycles_saved=baseline['mask_enable_worst_with_DMA']-result['mask_enable_worst_with_DMA'],
            exact='Real IRQ/busyNMI rawAXYP/liveframe/all33SMC/ZP/native8WRAM/maps/PPU and identical inherited standardISR effect; entire final old/new PPU/OAM/CHR/8WRAM/persistentnative exact')
        checkpoint(rows);print('PALETTE_BUDGET_ISR',slot,len(reached),counts,minimum,flush=True)
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--matrix',action='store_true');ap.add_argument('--isr',action='store_true');a=ap.parse_args()
    raw=Probe.I.ROM.read_bytes();image=Budget.compose(raw)
    assert Budget.inverse(image)==raw and Budget.compose(image)==image
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        composer_source_SHA256=H(Path(Budget.__file__).read_bytes()),probe_source_SHA256=H(Path(Probe.__file__).read_bytes()),
        DROP_SHA256=H(Budget.program()['drop']),MERGE_SHA256=H(Budget.program()['merge']),
        source_only=True,Mesen=False,ROM_files=0,rows={},source_qualified=False)
    if a.matrix or a.isr:
        outer['menu_palette_budget_actual_ISR_1214'if a.isr else'menu_palette_budget_all101_1214']=q
        def checkpoint(rows):
            q['rows']=rows;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        if a.isr:
            q['rows']=interrupts(raw,image,checkpoint);q['actual_reached_ISR_cuts_passed']=True
            q['scope']='Real current IRQ and busyNMI at every reached new predicate/drop/merge instruction for genuine blankBuildScreen+Up0/1/4, initialized full8WRAM audio. Original normalISR effect is the oracle; no arbitrary corrupted palettes/tuples or physical timing claim.'
            path.write_text(json.dumps(outer,separators=(',',':'))+'\n');return
        q['rows']=matrix(raw,image,checkpoint);q['all101_coupled_producers_passed']=True
        q['unused_tail']=dict(start=0xbcb1,end_exclusive=0xbccc,bytes=27,all101_instruction_data_alias_reads=0,
            code='DROP is126B, all executable heads/endRTS beforeBCB1. No constants/tables in tail. All101 actual publishers and normalNMI perform zero reads through any rawC2 PRG alias.')
        q['scope']='Actual full32 title palette initializer then actual blankBuildScreen and authoredSelectcycles for all101 current identities. Exact publicAXYP/complete finalPPU/OAM/CHR/all8WRAM/maps/persistentnative. Native timing and ISR are separate gates.'
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n');return
    outer['menu_palette_budget_actual_targets_1214']=q
    for slot in(0,1,4):
        old,m=Probe.one(raw,slot,capture=True);new,n=Probe.one(image,slot,capture=True)
        compare(m,n)
        q['rows'][str(slot)]=dict(old=old,new=new,entire_PPU_OAM_CHR_8WRAM_persistent_native_exact=True,
            mask_cycles_saved=old['mask_enable_worst_with_DMA']-new['mask_enable_worst_with_DMA'])
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('PALETTE_BUDGET_TARGET',slot,old['mask_enable_worst_with_DMA'],new['mask_enable_worst_with_DMA'],flush=True)
    q['three_reproduced_targets_passed']=True
    q['scope']='Three actual initialized BuildScreen/Up/normal-NMI producer targets; complete output preservation. All101 producer, real ISR and native physical deadline controls remain separate gates.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')

if __name__=='__main__':main()
