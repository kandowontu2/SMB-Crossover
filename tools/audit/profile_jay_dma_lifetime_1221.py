"""Read-only reached DMA/OAM and NextBank provenance on the frozen child."""
from pathlib import Path
from hashlib import sha256
from collections import Counter,deque
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as C
import qualify_jay_quota_reset_1215 as Q

S=Q.S;H=lambda b:sha256(b).hexdigest()


def run(output,name):
    raw,installed=Pin.read();BaseBus,BaseCPU=S.Bus,S.Current.CPU
    class Input:
        @staticmethod
        def read_bytes():return raw
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw);self.tp=None;self.cpu_clock=0;self.recent=deque(maxlen=8);self.last_bank=None
            self.contexts={};self.dma=[];self.previous_dma=None;self.oam_writes=Counter();self.visible_oam_changed=Counter();self.nmi_on=False;self.nmi_index=0;self.nmi_masks=[]
        def __setitem__(self,at,value):
            if getattr(self,'tp',None)is not None:
                active=(list.__getitem__(self,0x771),list.__getitem__(self,0x73f),self.ram[1][0x1fcb],list.__getitem__(self,0x775),list.__getitem__(self,0x722))
                if at==0x162:
                    self.last_bank=dict(point=self.tp,value=value,target=list.__getitem__(self,0x16c)+256*list.__getitem__(self,0x16d),recent=list(self.recent))
                if isinstance(at,int)and 0x200<=at<0x300:
                    changed=list.__getitem__(self,at)!=(value&255)
                    self.oam_writes[(active,changed,self.tp)]+=1
                    if active==(1,7,1,0,0)and changed:self.visible_oam_changed[(at,self.tp)]+=1
                if at==0x4014:
                    data=bytes(self[(value&255)*256:(value&255)*256+256]);digest=H(data)
                    self.dma.append(dict(index=self.nmi_index,normal_NMI=self.nmi_on,point=self.tp,source_page=value,state=active,
                        OAM_SHA256=digest,unchanged_since_previous_DMA=digest==self.previous_dma,all_sprite_Y_hidden=all(y>=240 for y in data[::4]),clock=self.cpu_clock))
                    self.previous_dma=digest
                if at==0x2001 and self.nmi_on:self.nmi_masks.append((self.nmi_index,value,self.cpu_clock))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        cycletime=list(BaseCPU.cycletime);cycletime[0xce]=6
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                point=S.T.point(self);m.tp=point;m.cpu_clock=self.processorCycles
                if point[0]==1 and point[1]in(L['Save'],L['Load']):
                    key=('Save'if point[1]==L['Save']else'Load',self.y)
                    r=m.contexts.setdefault(key,dict(entries=0,NextBank_values=Counter(),first_provenance=None))
                    r['entries']+=1;r['NextBank_values'][m[0x162]]+=1
                    if r['first_provenance']is None:r['first_provenance']=m.last_bank
                m.recent.append((point,bytes(m[self.pc:self.pc+3]).hex(),self.a))
            return super().step()
    normal_original=S.Profile.normal_nmi
    def normal(m):
        if isinstance(m,Bus):m.nmi_on=True;m.nmi_index+=1
        try:return normal_original(m)
        finally:
            if isinstance(m,Bus):m.nmi_on=False
    with patch.object(S.T,'ROM',Input):
        _,_,info=C.reference();L=info['labels'];image=C.compose(raw)
        with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU),patch.object(S.Profile,'normal_nmi',normal):m,result=Q.source(C,name)
    typed=[r for r in m.dma if tuple(r['state'])==(1,7,1,0,0)]
    groups=Counter((tuple(r['state']),r['all_sprite_Y_hidden'],r['unchanged_since_previous_DMA'],r['OAM_SHA256'],tuple(r['point']))for r in m.dma)
    row=dict(name=name,result=result,all_DMA_count=len(m.dma),partial_visible_DMA_count=len(typed),
        partial_visible_unchanged=sum(r['unchanged_since_previous_DMA']for r in typed),partial_visible_hidden=sum(r['all_sprite_Y_hidden']for r in typed),
        partial_visible_OAM_hashes=sorted({r['OAM_SHA256']for r in typed}),partial_first=typed[:2],partial_last=typed[-2:],
        DMA_groups=[dict(state=k[0],hidden=k[1],unchanged=k[2],OAM_SHA256=k[3],point=k[4],count=v)for k,v in groups.items()],
        partial_changed_OAM_writes=[dict(address=k[0],point=k[1],count=v)for k,v in m.visible_oam_changed.items()],
        all_OAM_writers=[dict(state=k[0],changed=k[1],point=k[2],count=v)for k,v in m.oam_writes.items()],
        context_NextBank=[dict(kind=k[0],base=k[1],entries=v['entries'],values=dict(v['NextBank_values']),first_provenance=v['first_provenance'])for k,v in m.contexts.items()],
        source_clock_note='CPU model omits hardware DMA stall. Actual OAM DMA is513/514 CPUcycles;514 is the existing conservative budget. Controller GET/PUT alignment and physical timing need native qualification.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault('SMC_quota92_DMA_lifetime',dict(rows=[]))
    q.update(source_only=True,Mesen=False,ROM_files=0,no_code_or_state_patch=True,candidate_SHA256=H(image),harness_SHA256=H(Path(__file__).read_bytes()),installed_input_SHA256=installed)
    q['rows'].append(row);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert Pin.read()[0]==raw
    print('DMA_LIFETIME',name,len(typed),row['partial_visible_unchanged'],row['partial_visible_hidden'],len(row['partial_changed_OAM_writes']),row['context_NextBank'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--name',required=True,choices=('JAY MCCRAY','STEVE HERMANN'))
    a=p.parse_args();run(a.output,a.name)
