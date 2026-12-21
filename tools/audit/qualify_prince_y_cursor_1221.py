"""One bounded source receipt for Prince's aligned output-Y child."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,traceback
import music_source_pin_1221 as Input
import study_prince_y_cursor_1221 as C

Parent=C.Parent
Base=Parent.I.Base
Cold=Parent.I.Cold
T,N,W=Base.T,Base.N,Base.W
H=lambda b:sha256(b).hexdigest()

class TimedCPU(Base.CPU):
    cycletime=list(Base.CPU.cycletime)
    cycletime[0xce]=6

def cold(image,candidate=False):
    proof=dict(entries=[],puts=0,tokens=0,GetByte_calls=0,GetByte_returns=0,
        carry_first_overwrites=Counter(),final_C1=0)
    labels=C.program()['labels'];base_transport=Parent.I.Transport
    class Transport(base_transport):
        def decoder(self,c):
            super().decoder(c)
            a=self.active
            if a['index']!=2:
                assert a['dst']&255==c.memory[3]==c.y==0,('Aligned native producer',a,c.y,c.memory[3])
                assert a['size']>0
                proof['entries'].append(dict(stream=a['index'],destination=a['dst'],size=a['size'],
                    AXYP_SP=[c.a,c.x,c.y,c.p,c.sp],R3=c.memory[3]))
    class CPU(TimedCPU):
        def step(self):
            mon=Cold.monitor;m=self.memory
            if candidate and mon and mon.active and mon.active['index']!=2 and m.rawtags[2]==2:
                a=mon.active;pc=self.pc
                watch=getattr(m,'cursor_get_watch',None)
                if watch and(pc,self.sp)==watch['return']:
                    assert self.y==watch['Y'],('Actual scalar GetByte changed Y',watch,self.y)
                    m.cursor_get_watch=None;proof['GetByte_returns']+=1
                if pc==0xc0a9:
                    assert getattr(m,'cursor_get_watch',None)is None
                    ret=(m[0x101+self.sp]+256*m[0x102+self.sp]+1)&65535
                    m.cursor_get_watch=dict(Y=self.y,return_ignored=False,**{'return':(ret,self.sp+2)})
                    proof['GetByte_calls']+=1
                if pc==0xc0c8:
                    assert m[3]==0 and self.y==a['writes']&255
                    assert m[4]==(a['dst']+a['writes'])>>8
                    proof['puts']+=1
                if getattr(m,'cursor_C_pending',False)and pc!=labels['Token']:
                    op=m[pc]
                    readers={0x08,0x90,0xb0,0x69,0x65,0x75,0x6d,0x7d,0x79,0x61,0x71,
                        0xe9,0xe5,0xf5,0xed,0xfd,0xf9,0xe1,0xf1,0x2a,0x26,0x36,0x2e,0x3e,
                        0x6a,0x66,0x76,0x6e,0x7e}
                    assert op not in readers,('Token carry consumed before overwrite',hex(pc),hex(op))
                    writers={0x18,0x38,0xc9,0xc5,0xd5,0xcd,0xdd,0xd9,0xc1,0xd1,0xe0,0xe4,0xec,
                        0xc0,0xc4,0xcc,0x0a,0x06,0x16,0x0e,0x1e,0x4a,0x46,0x56,0x4e,0x5e}
                    if op in writers:
                        proof['carry_first_overwrites'][str([pc,op])]+=1;m.cursor_C_pending=False
                    if pc==labels['Done']+7:
                        assert self.p&1 and m[3]==a['size']&255 and self.y==0
                        proof['final_C1']+=1;m.cursor_C_pending=False
                if pc==labels['Token']:
                    assert m[3]==0;proof['tokens']+=1;m.cursor_C_pending=True
            return super().step()
    with patch.object(Base,'CPU',CPU),patch.object(Base,'Transport',Transport),\
        patch.object(Base.Change,'inspect',C.inspect),patch.object(Cold.C,'compatibility',Parent.parent.parent.codec.Build.compatibility):
        m,row=Base.cold(image)
    proof['carry_first_overwrites']=dict(proof['carry_first_overwrites'])
    if candidate:
        assert proof['GetByte_calls']==proof['GetByte_returns']and proof['final_C1']==3
        assert proof['puts']==sum(v['size']for v in proof['entries'])
    return m,dict(cold=row,proof=proof)

def layout(raw,image):
    p=C.program();old,new=C.Parent.inspect(raw),C.inspect(image)
    assert old['chunks']==new['chunks']and old['packed']==new['packed']and old['rows']==new['rows']
    assert p['wrap']==0xc2c0 and len(p['main'])==169 and p['extra_used']==79
    # The remounted original decoder is serialized after all three byte streams.
    restore=len(old['header_bytes'])+sum(len(old['packed'][i])for i in(0,3,1))
    a,b=C.P.Packet.carrier(raw),C.P.Packet.carrier(image)
    assert a[restore:restore+254]==b[restore:restore+254]
    assert a[C.P.DECODER+0xe0:C.P.DECODER+0xfe]==b[C.P.DECODER+0xe0:C.P.DECODER+0xfe]
    assert C.inverse(image,raw)==raw
    return dict(passed=True,main_bytes=169,helper_used=79,helper_owner=80,wrap=0xc2c0,
        output_destinations=[old['rows'][i][1]for i in(0,3,1)],all_byte_stream_sizes_nonzero=all(old['rows'][i][3]>0 for i in(0,3,1)),
        final_original254_decoder_literal=True,serialized_decoder_SHA256=H(a[restore:restore+254]),
        old4PLA_CLC_failure_tail_literal=True,put_RTS=0xc0d3,fault_adapter=[0xc0d4,0xc0db],
        packet_used_unchanged=old['used'],no_new_banks_pages_or_arena=True,labels=p['labels'],
        local_cycle_table=dict(original_CE=Base.CPU.cycletime[0xce],owned_CE=TimedCPU.cycletime[0xce],
            global_table_not_mutated=TimedCPU.cycletime is not Base.CPU.cycletime))

def run(a):
    raw,installed=Input.read();image=C.compose(raw);path=a.output/'receipt.json'
    q=json.loads(path.read_text())if path.exists()else{}
    source=H(Path(__file__).read_bytes())
    if q.get('whole'):assert q['source_SHA256']==source
    q.update(source_only=True,Mesen=False,ROM_files=0,installable=False,source_SHA256=source,
        composer_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(raw),installed_input_SHA256=installed,
        candidate_SHA256=H(image),cookie=C.inspect(image)['cookie'].hex())
    def save():a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    try:
        q['layout']=layout(raw,image);save();print('PRINCE_Y_LAYOUT',H(image),flush=True)
        if a.stage=='whole':
            before,x=cold(raw);after,y=cold(image,True)
            Base.compare(before,after,C.inspect(raw),C.inspect(image))
            q['whole']=dict(passed=True,parent=x,child=y,complete_native8WRAM_PPU_CHR_maps_equal=True,
                cycles_saved=x['cold']['total_source_CPU_cycles']-y['cold']['total_source_CPU_cycles'])
            save();print('PRINCE_Y_WHOLE',q['whole']['cycles_saved'],y['proof'],flush=True)
        q.pop('failure',None);save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--stage',choices=('layout','whole'),default='layout');run(p.parse_args())
