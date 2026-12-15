"""Bind BGM hero labels to their actual canonical menu string producers.

ROM reads are tracked through each genuine selected name's VRAM stores.
Only a contiguous, exact16-glyph authored read is accepted as a remote
string pointer. Exceptional constructed/reversed names remain explicit.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_bgm_menu_preview_1214 as Audit
import component_music_menu_packed_1213 as Menu
import compose_roster_canonical_names_1214 as Names
from check_tmnt_render_oa import address

T,N=Names.Fixture.T,Names.Fixture.N
H=lambda b:sha256(b).hexdigest()


def one(raw,index,model):
    name=Audit.ALIAS.get(Audit.text(model['name']),Audit.text(model['name']))
    identity=Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    class Bus(Names.Fixture.P.Bus64):
        def __init__(self,*a,**k):
            self.source_watch=False;self.instruction_bytes=set();self.last_data=None;self.write_source=None;self.name_sources={};self.taints={};super().__init__(*a,**k)
        def source_key(self,at):
            if at<0x2000:return('native',at&0x7ff)
            if 0x6000<=at<0x8000:return('WRAM',self.low_bank,at&8191)
            if at>=0x8000:
                tag=self.rawtags[(at-0x8000)//8192]
                if not tag&128:return('WRAM',tag&7,at&8191)
            return('native',at)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.source_watch and isinstance(at,int)and at not in self.instruction_bytes:
                tag=self.rawtags[(at-0x8000)//8192]if at>=0x8000 else 0
                self.last_data=(tag&127,at&8191,value)if tag&128 else self.taints.get(self.source_key(at))
            return value
        def __setitem__(self,at,value):
            if isinstance(at,int)and(at<0x2000 or 0x5c00<=at<=0xffff):
                source=self.write_source if self.source_watch else None
                source=source if source is not None and source[2]==value else None
                self.taints[self.source_key(at)]=source
                if self.source_watch and 0x4af<=at<0x5af:self.name_sources[at]=source
            return super().__setitem__(at,value)
    class CPU(Names.Fixture.CurrentAuditCPU):
        def step(self):
            m=self.memory;m.source_watch=False
            opcode=m[self.pc];mn,mode=self.disassemble[opcode];size=Names.Inventory.SIZES.get(mode,1)
            if not hasattr(self,'register_sources'):self.register_sources=dict(A=None,X=None,Y=None)
            m.write_source=self.register_sources.get({'STA':'A','PHA':'A','STX':'X','STY':'Y'}.get(mn,''));m.last_data=None
            m.instruction_bytes=set(range(self.pc,self.pc+size));m.source_watch=True
            try:
                result=super().step()
                if mn in('LDA','LDX','LDY','PLA'):
                    self.register_sources['A'if mn=='PLA'else mn[-1]]=m.last_data if mode!='imm'else None
                elif mn in('TAX','TAY','TXA','TYA'):
                    self.register_sources[mn[-1]]=self.register_sources[mn[1]]
                elif mn in('ADC','SBC','AND','ORA','EOR')or mn in('ASL','LSR','ROL','ROR')and mode=='acc':self.register_sources['A']=None
                elif mn in('INX','DEX'):self.register_sources['X']=None
                elif mn in('INY','DEY'):self.register_sources['Y']=None
                return result
            finally:m.source_watch=False
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Names.Fixture.P.normal_nmi):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        actual,cells=T.Q.P.O.UI.menu_name(m);assert actual==name and len(cells)==16
        p=address(m.bundle,'VRAM_Buffer1');end=p+m[0x4ae]
        while p<end:
            hi,lo,n=m[p:p+3]
            if(hi,lo)==(0x23,0x28):break
            p+=3+(n&63)
        else:raise AssertionError((name,'Actual canonical menu16 command'))
        assert bytes(m[p+3:p+19])==bytes(cells)
        sources=[m.name_sources.get(p+3+i)for i in range(16)]
    contiguous=all(s is not None for s in sources)and all(s==(sources[0][0],sources[0][1]+i,cells[i])for i,s in enumerate(sources))
    q=dict(name=name,row=index,slot=identity['slot'],canonical16=bytes(cells).hex(),contiguous_authored_source=contiguous,
        actual_per_glyph_sources=sources)
    if contiguous:
        bank,offset,_=sources[0];at=16+bank*8192+offset;assert raw[at:at+16]==bytes(cells)
        q.update(physical_PRG=bank,bank_offset=offset,canonical16_SHA256=H(raw[at:at+16]))
    return q


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--count',type=int,default=75);a=ap.parse_args()
    raw=Menu.ROM.read_bytes();models=Menu.read_rows(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='BGM_canonical_remote_name_sources_1214';q=outer.get(key,{})
    if q.get('parent_SHA256')!=H(raw)or q.get('source_schema')!=2:q=dict(rows={})
    q.update(parent_SHA256=H(raw),source_schema=2,source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0);outer[key]=q
    for i,model in enumerate(models[:a.count]):
        if str(i)in q['rows']:continue
        row=one(raw,i,model);q['rows'][str(i)]=row;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('BGM_CANONICAL_SOURCE '+json.dumps(dict(row=i,name=row['name'],remote=row['contiguous_authored_source'],source=[row.get('physical_PRG'),row.get('bank_offset')]),separators=(',',':')),flush=True)
    q['complete']=len(q['rows'])==75;q['remote_rows']=sum(r['contiguous_authored_source']for r in q['rows'].values())
    q['scope']='Actual current genuine menu name stores and their immediately preceding ROM data reads; only exact contiguous16 glyph spans accepted. No remote reader/runtime allocation is granted by this inventory.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
