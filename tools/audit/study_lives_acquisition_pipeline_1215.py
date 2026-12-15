"""Read-only current transition/cold-admission census; one existing receipt.

No cartridge mutation, emulator, physical PPU schedule or allocation claim.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter,deque
from unittest.mock import patch
import argparse,json,time
import audit_lives_portraits_1214 as I

T,N=I.T,I.T.N
H=lambda b:sha256(b).hexdigest()
IMAGE='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
TARGETS=('NrFreshGameInit','InitializeArea','ScreenRoutines','SetupIntermediate',
    'GetPlayerColors','WriteTopStatusLine','WriteBottomStatusLine','DisplayTimeUp',
    'ResetSpritesAndScreenTimer','DrawPlayer_Intermediate','DisplayIntermediate',
    'X5PortraitRender','NrColors','SecondaryGameSetup')
EXTRA={(0xc1,0xae00):'CoCold',(0xc1,0xa87f):'JayCold',
    (0xc1,0xa696):'JaySteveTypedScene',(0xce,0xce68):'CfResidentCold'}

def layouts(raw):
    import compose_prince_cold_bit_reader_1215 as Prince
    import compose_jay_steve_cold_bit_reader_1215 as Jay
    import compose_cf_cold_put_loops_1215 as CF
    p,j=Prince.inspect(raw),Jay.inspect(raw)
    prefix=raw[CF.AT:CF.AT+512]
    assert H(prefix)==CF.NEW_PREFIX_SHA
    return dict(passed=True,source_only=True,image_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        Prince=dict(carrier_pages=list(Prince.PAGES),header_bytes=Prince.HEAD,
            stream_rows=[list(v)for v in p['rows']],decoded_bytes=list(map(len,p['chunks'])),
            packed_bytes=list(map(len,p['packed'])),stream_order=list(p['order']),
            decoder_CPU=0xc000,decoder_bytes=len(Prince.NEW),scatter_CPU=0xc100,scatter_bytes=p['code'],
            header_SHA256=H(p['header_bytes'])),
        JaySteve=dict(carrier_pages=list(Jay.PAGES)+[Jay.WAVE],copied_prefix_bytes=2048,
            kernel_origin=0xb800,kernel_header_bytes=len(j['header']),kernel_header_end=0xb800+len(j['header']),
            source_bytes_after_header_in_2048_mount=2048-len(j['header']),
            actual_scatter_rows=[list(v)for v in j['rows']],decoded_bytes=len(j['decoded']),packed_bytes=len(j['packed']),
            header_SHA256=H(j['header']),
            candidate_only='BBAD..<C000 contains original compressed input after the941-byte kernel/header. Not a free-space or writer grant; actual decoder data/alias reads and restoration must be proved before reuse.'),
        CF=dict(prefix_bytes=512,kernel_bytes=440,directory_state_start=0xa1e0,
            temporary_owned_invalid_BSS=[0xa000,0xa500],mounted_prefix=[0xa000,0xa200],
            candidate_only='A200..<A500 is within the existing invalid FF BSS scratch prefix, outside the512-byte executable mount. Existing resident restores/verifies all1280FF bytes before cookie publication. No new lease or visible-load admission is implied.'))

def observe(raw,name):
    started=time.monotonic();models=[];original=I.recorder
    bundle=T.W.Symbols.bundle();points=dict(EXTRA)
    for label in TARGETS:
        if label not in bundle['syms']:continue
        pc=I.address(bundle,label);at=I.location(bundle,label)
        points[((at-16)//8192|128,pc)]=label
    class Bus(I.Hot.Bus64):
        def __init__(self,*args,**kwargs):
            self.trace_clock=0;self.trace_point=None;self.trace_events=[]
            self.trace_reads=Counter();self.trace_writes=Counter();self.trace_calls=deque(maxlen=32)
            self.trace_far=Counter();self.trace_exec=Counter()
            self.trace_palette=None;self.trace_palette_rows=[]
            self.trace_active=[];self.trace_completed=[]
            super().__init__(*args,**kwargs);models.append(self)
        def phase(self):return tuple(list.__getitem__(self,i)for i in(0x771,0x773,0x73f,0x7307))
        def __getitem__(self,at):
            if at==0x2007:self.trace_reads[(self.trace_point,self.phase())]+=1
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if isinstance(at,int)and at in(0x2000,0x2001,0x2005,0x2006,0x2007,0x5113):
                self.trace_writes[(at,self.trace_point,self.phase())]+=1
            return super().__setitem__(at,value)
    def recorder(base):
        Parent=original(base)
        class CPU(Parent):
            def step(self):
                m=self.memory
                if not hasattr(m,'trace_clock'):return super().step()
                p=T.point(self);m.trace_point=p
                if list.__getitem__(m,0x771)==1 and list.__getitem__(m,0x73f)in(1,6):
                    phase=m.phase();m.trace_exec[(phase,p[0])]+=1
                    if self.pc==0x15d:m.trace_far[(phase,m[0x162],m[0x16c]|m[0x16d]<<8)]+=1
                if m.trace_active and(self.pc,self.sp)==m.trace_active[-1]['return']:
                    row=m.trace_active.pop();row['cycles']=m.trace_clock-row['clock'];row['return_clock']=m.trace_clock
                    m.trace_completed.append(row)
                if m.trace_palette and(self.pc,self.sp)==m.trace_palette['return']:
                    row=m.trace_palette;m.trace_palette=None
                    m.trace_palette_rows.append(dict(phase=row['phase'],cycles=m.trace_clock-row['clock'],
                        execution_banks=[dict(tag=k,instructions=v)for k,v in row['exec'].most_common()],
                        far_calls=[dict(tag=k[0],PC=k[1],calls=v)for k,v in row['far'].most_common()]))
                label=points.get(p)
                if label=='GetPlayerColors'and m[0x771]==1:
                    assert m.trace_palette is None
                    ret=(m[0x100+((self.sp+1)&255)]|m[0x100+((self.sp+2)&255)]<<8)+1
                    m.trace_palette=dict(phase=m.phase(),clock=m.trace_clock,
                        **{'return':(ret,(self.sp+2)&255)},exec=Counter(),far=Counter())
                if m.trace_palette:
                    m.trace_palette['exec'][p[0]]+=1
                    if self.pc==0x15d:m.trace_palette['far'][m[0x162],m[0x16c]|m[0x16d]<<8]+=1
                if label:
                    row=dict(name=label,point=p,clock=m.trace_clock,phase=m.phase(),
                        DisableScreenFlag=m[0x775],Mirror_PPUMASK=m[0x77a],Mirror_PPUCTRL=m[0x779],
                        A=self.a,X=self.x,Y=self.y,P=self.p,SP=self.sp)
                    if len(m.trace_events)<160:m.trace_events.append(row)
                    if p in EXTRA:
                        ret=(m[0x100+((self.sp+1)&255)]|m[0x100+((self.sp+2)&255)]<<8)+1
                        m.trace_active.append(dict(row,return_tuple=[ret,(self.sp+2)&255],
                            **{'return':(ret,(self.sp+2)&255)},recent_calls=list(m.trace_calls)))
                op=m[self.pc]
                if op==0x20:
                    m.trace_calls.append(dict(point=p,target=m[(self.pc+1)&65535]|m[(self.pc+2)&65535]<<8,clock=m.trace_clock,phase=m.phase()))
                before=self.processorCycles;result=super().step();m.trace_clock+=self.processorCycles-before
                return result
        return CPU
    with patch.object(I,'recorder',recorder),patch.object(I.Hot,'Bus64',Bus):result=I.observe(raw,name)
    m,=models
    def counts(counter,write=False):
        return [dict(address=k[0],point=k[1],phase=k[2],count=v)if write else dict(point=k[0],phase=k[1],count=v)
            for k,v in counter.most_common()]
    return dict(passed=True,name=name,seconds=round(time.monotonic()-started,3),
        phase_fields=['OperMode','OperMode_Task','ScreenRoutineTask','CrossoverMenuState'],phase_addresses=[0x771,0x773,0x73f,0x7307],
        explicit_source_CPU_cycles=m.trace_clock,events=m.trace_events,cold_spans=m.trace_completed,
        PPU_data_read_sites=counts(m.trace_reads),PPU_write_sites=counts(m.trace_writes,True),
        palette_portrait_exec_banks=[dict(phase=k[0],tag=k[1],instructions=v)for k,v in m.trace_exec.most_common()],
        palette_portrait_far_calls=[dict(phase=k[0],tag=k[1],PC=k[2],calls=v)for k,v in m.trace_far.most_common()],
        actual_GetPlayerColors_spans=m.trace_palette_rows,
        first_lives_pixels=result['pixels'],remaining_active_cold=len(m.trace_active),
        scope='Actual initialized source menu/Select/Start through first lives normalNMI. Includes explicit source NMI calls; no asynchronous cold-loop NMIs or hardware frame cadence are synthesized. Status reads report available vblank as the existing fixture specifies. Native timings remain separate.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--layouts',action='store_true');ap.add_argument('names',nargs='*');args=ap.parse_args()
    raw=I.ROM.read_bytes();assert H(raw)==IMAGE
    path=args.output/'receipt.json';outer=json.loads(path.read_bytes());key='Lives_acquisition_pipeline_study_1215'
    if args.layouts:
        outer['Lives_acquisition_layout_study_1215']=layouts(raw)
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('LIVES_LAYOUT_STUDY',json.dumps(outer['Lives_acquisition_layout_study_1215'],separators=(',',':')),flush=True);return
    q=outer.get(key,{})
    bind=dict(image_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()))
    if any(q.get(k)!=v for k,v in bind.items()):q=dict(rows={})
    q.update(bind,source_only=True,Mesen=False,ROM_files=0,allocation_claim=False,prototype=False)
    outer[key]=q
    for name in args.names or('MARIO','PRINCE PERSIA','JAY MCCRAY','BURNS'):
        if name in q['rows']:continue
        q['rows'][name]=observe(raw,name)
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        r=q['rows'][name];print('LIVES_ACQUISITION',name,r['seconds'],r['explicit_source_CPU_cycles'],
            [(x['name'],x['phase'],x['cycles'])for x in r['cold_spans']],flush=True)

if __name__=='__main__':main()
