"""Observe genuine pendingTask7 software OAM, text and font state only.

No early enable, actor write, emulator or ROM file. Watch actual software
OAM writers until the current initialized cooperative job completes.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import study_jay_compact_current_1215 as C

S=C.pending.Inputs.S
H=lambda b:sha256(b).hexdigest()


def snapshot(m):
    oam=bytes(list.__getitem__(m,slice(0x200,0x300)));pages=list(m.chr_latches[8:12])
    raw=m.bundle['raw'];physical=[H(raw[1048592+p*1024:1048592+(p+1)*1024])for p in pages]
    return dict(phase=[m[a]for a in(0x771,0x773,0x73f,0x7307)],job=m.ram[1][0x1fcb],
        DisableScreenFlag=m[0x775],Mirror_PPUMASK=m[0x77a],PPUCTRL=m.ppuctrl,
        OAM_Y=list(oam[::4]),visible_OAM_rows=[i for i,y in enumerate(oam[::4])if y<239],
        OAM_SHA256=H(oam),CurrentOAMOffset=S.N.get(m,'CurrentOAMOffset'),
        software_queue_head=m[0x4af],software_queue_offset=m[0x4ae],VRAM_Buffer_AddrCtrl=m[0x774],ReloadCHRBank=m[0x146],
        hardware_BG_pages=pages,hardware_BG_page_SHA256=physical,
        logical_CHR_shadow=list(m[0x147:0x153]),direct_CHR_state=list(m[0x73e0:0x73ef]),
        palette=list(m.vram[0x3f00:0x3f20]),
        top_name_tiles=list(m.vram[0x2041:0x2052]),world_line=list(m.vram[0x214b:0x2154]),
        lives_name_line=list(m.vram[0x21c8:0x21d9]),
        nametable0_SHA256=H(m.vram[0x2000:0x2400]))


def observe(image,info,name):
    base_bus,base_cpu=S.Bus,S.Current.CPU;models=[]
    class Bus(base_bus):
        def __init__(self,*a,**kw):
            self.probe_first=None;self.probe_done=None;self.probe_window=False;self.probe_point=None
            self.probe_oam_writers=Counter();self.probe_first_writes=[];self.probe_visible_masks=0
            self.probe_pending_frames=0;self.probe_BG_changes=set()
            super().__init__(*a,**kw);models.append(self)
        def __setitem__(self,address,value):
            if self.probe_window and isinstance(address,int):
                if 0x200<=address<0x300:
                    self.probe_oam_writers[self.probe_point,address&3]+=1
                    if len(self.probe_first_writes)<12:self.probe_first_writes.append([self.probe_point,address,value])
                if address==0x2001 and value&24:self.probe_visible_masks+=1
            super().__setitem__(address,value)
    class CPU(base_cpu):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                m.probe_point=S.T.point(self)
                if self.pc==0x82d9 and m[0x771]==1 and m[0x73f]==7 and m.ram[1][0x1fcb]==1:
                    m.probe_pending_frames+=1
                    if m.probe_first is None:
                        m.probe_first=snapshot(m);m.probe_window=True
                    m.probe_BG_changes.add(tuple(m.chr_latches[8:12]))
                if m.probe_window and m.ram[1][0x1fcb]!=1:
                    m.probe_done=snapshot(m);m.probe_window=False
            return super().step()
    with patch.object(S,'Bus',Bus),patch.object(S.Current,'CPU',CPU):
        m,run=C.compact.source_run(image,info['labels'],name,header=info['header'])
    assert len(models)==1 and m.probe_first is not None and m.probe_done is not None
    final=snapshot(m)
    return dict(name=name,source_run=run,first_pendingTask7=m.probe_first,
        immediately_after_job_leaves_pending=m.probe_done,pending_Main_visits=m.probe_pending_frames,
        pending_OAM_write_sites=[dict(point=list(point),OAM_byte_column=column,writes=count)for(point,column),count in sorted(m.probe_oam_writers.items())],
        pending_first_OAM_writes=m.probe_first_writes,pending_visible_PPUMASK_writes=m.probe_visible_masks,
        BG_pages_at_pending_Main_heads=[list(v)for v in sorted(m.probe_BG_changes)],
        final_stage_BG_pages=final['hardware_BG_pages'],
        first_pending_BG_bytes_equal_final_stage=m.probe_first['hardware_BG_page_SHA256']==final['hardware_BG_page_SHA256'],
        retirement_condition_for_extra_OAM_clear=not m.probe_first['visible_OAM_rows']and not m.probe_oam_writers,
        gate_admission_at_first_pending=(m.probe_first['software_queue_head']|m.probe_first['ReloadCHRBank'])==0)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--persist-docs',action='store_true');a=ap.parse_args()
    raw=S.T.ROM.read_bytes();image=C.compose(raw);_,_,info=C.reference()
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,early_visibility_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        component_source_SHA256=H(Path(C.__file__).read_bytes()),rows=[])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{}
    outer['Jay_early_text_state_1215']=q
    def save():
        a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    for name in('JAY MCCRAY','STEVE HERMANN'):
        row=observe(image,info,name);q['rows'].append(row);save()
        print('JAY_EARLY_TEXT_STATE',name,'visible_OAM',row['first_pendingTask7']['visible_OAM_rows'],'writers',row['pending_OAM_write_sites'],'gate',row['gate_admission_at_first_pending'],flush=True)
    q['passed']=True
    q['scope']='Passive genuine current compact/font menu/Select/Start through full constructor and stage. No early enable performed. Software OAM writes are observed from first pendingTask7 until state leaves1; current source has no such writer only if the recorded site list is empty. New NMI/FIFO code remains outside this receipt.'
    save()
    if a.persist_docs:(C.current.pending.Mount.ROOT/'docs/qa/jay-early-text-state-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
