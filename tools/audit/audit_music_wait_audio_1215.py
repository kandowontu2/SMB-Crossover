"""Bind audio execution and ordered writes at the actual 128 page cuts.

Frozen predecessor supplies actual serial title/select/Start and source cuts.
No loader composition, emulator process, ROM or additional fixture tree.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import json,sys
import audit_jay_pre_lives_constructors_1215 as P
from check_tmnt_render_oa import location

H=lambda b:sha256(b).hexdigest()


def main():
    sources={Path(m.__file__).resolve():H(Path(m.__file__).read_bytes())for m in(P,P.Joined,P.Joined.joined)}
    sources[Path(__file__).resolve()]=H(Path(__file__).read_bytes())
    base=P.R.CPU;busbase=P.R.Bus;rows=[];admissions=[]
    bundle=P.T.W.Symbols.bundle()
    symbols={}
    for name,sym in bundle['syms'].items():
        if not any(t in name.lower()for t in('audio','music','sound','silent'))or 'seg'not in sym:continue
        if 'ooffs'not in bundle['segs'][sym['seg']]:continue
        at=location(bundle,name);pc=int(sym['val'],0)
        if 16<=at<1048592 and pc>=0x8000:symbols.setdefault(((at-16)//8192+128,pc),[]).append(name)
    class Bus(busbase):
        def __getitem__(self,at):
            row=getattr(self,'audio_audit',None)
            if row is not None and isinstance(at,int):
                tag=self.low_bank if 0x6000<=at<0x8000 else self.rawtags[(at-0x8000)//8192]if at>=0x8000 else -1
                if tag in(5,6):row['RAM56_reads'].append([tag,at])
            return super().__getitem__(at)
    class CPU(base):
        def nmi(self):
            m=self.memory
            self.audio_cut=None
            if hasattr(m,'cost_point')and m.cost_point is not None and not m.cost_armed and m.cost_point[0]==4:
                self.audio_cut=dict(stop=(self.pc,self.sp),write_start=len(m.writes),
                    point=m.cost_point,entry_AXYP_SP=[self.a,self.x,self.y,self.p,self.sp],
                    low=m.low_bank,control_before={hex(a):m[a]for a in(0x771,0x775,0x779,0x77a,0x7307,0x6002,0x730b)},
                    calls=[],music_named_entries=[],RAM56_execution=[],RAM56_reads=[],steps=0)
                m.audio_audit=self.audio_cut
            return super().nmi()
        def step(self):
            row=getattr(self,'audio_cut',None);m=self.memory
            if getattr(m,'cost_armed',False)and self.pc==0xda2c and m.rawtags[2]==4:
                assert m[self.pc]==0x68
                argument=m[0x100+((self.sp+1)&255)]
                zero={hex(a):m[a]for a in(0x771,0x4af,0x774,0x146,0x775,0xdff0)}
                admitted=(argument&254)==10 and not any(zero.values())and m[0x7307]==2 and not(m[0x2fb]&128)
                admissions.append(dict(argument=argument,zero_fields=zero,menu=m[0x7307],deferred=m[0x2fb],
                    gate_result=8 if admitted else 96,maps=list(m.rawtags),shadows=[m[0x145],m[0x7da1]],low=m.low_bank,
                    PPUCTRL=m[0x779],Mirror_PPUMASK=m[0x77a],cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex()))
            if row is not None:
                tag=m.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else -1
                if tag in(5,6):row['RAM56_execution'].append([tag,self.pc])
                if(tag,self.pc)in symbols:row['music_named_entries'].append(dict(tag=tag,pc=self.pc,names=symbols[tag,self.pc]))
                if m[self.pc]==0x20:
                    row['calls'].append(dict(tag=tag,pc=self.pc,target=m[(self.pc+1)&65535]+256*m[(self.pc+2)&65535]))
                row['steps']+=1
            result=super().step()
            if row is not None and(self.pc,self.sp)==tuple(row['stop']):
                row['exit_AXYP_SP']=[self.a,self.x,self.y,self.p,self.sp]
                row['audio_IO']=[list(w)for w in m.writes[row['write_start']:]if w[0]in range(0x4000,0x4018)or w[0]in range(0x5000,0x5016)or w[0]in(0x5204,0x5fff)]
                row.pop('stop');row.pop('write_start');rows.append(row);self.audio_cut=None;m.audio_audit=None
            return result
    with patch.object(P.R,'CPU',CPU),patch.object(P.R,'Bus',Bus):P.main()
    out=Path(sys.argv[sys.argv.index('--output')+1]);path=out/'receipt.json';outer=json.loads(path.read_bytes())
    predecessor=outer['Jay_pre_lives_constructors_1215']
    assert len(rows)==128 and predecessor['passed']
    assert len(admissions)==2 and[r['argument']for r in admissions]==[10,11]
    assert all(r['gate_result']==8 and r['maps'][1:3]==[0x8e,4]and r['shadows']==[0x8e,4]and r['low']==0 for r in admissions)
    assert all(not r['RAM56_execution']for r in rows),'Normal NMI executed partly loaded RAM5/6'
    assert all(not r['RAM56_reads']for r in rows),'Normal NMI consumed partly loaded RAM5/6'
    expected=[[0x4014,2],[0x4016,1],[0x4016,0],[0x5fff,1],[0x5015,0],[0x5204,0],[0x4015,0]]
    assert all(r['audio_IO']==expected for r in rows),'Unexpected note or MMC5 writes'
    assert all(r['entry_AXYP_SP']==r['exit_AXYP_SP']for r in rows)
    for cut,row in zip([c for v in predecessor['rows']for c in v['token_normal_NMI_cuts']],rows):
        assert row['entry_AXYP_SP'][-1]==cut['SP']and row['entry_AXYP_SP'][3]==cut['P']
    assert all(H(path.read_bytes())==digest for path,digest in sources.items()),'Source changed during audit'
    receipt=dict(passed=True,source_only=True,installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=predecessor['parent_SHA256'],joined_candidate_SHA256=predecessor['candidate_SHA256'],
        source_SHA256=H(Path(__file__).read_bytes()),predecessor_source_SHA256=H(Path(P.__file__).read_bytes()),
        frozen_sources={path.name:digest for path,digest in sources.items()},
        actual_serial_Start=True,normal_NMI_cuts=128,cuts_per_identity=64,rows=rows,
        actual_Dispatch_gate_inputs=admissions,
        exact_ordered_audio_IO=expected,no_partly_loaded_RAM56_execution_or_read=True,
        scope='Actual initialized Jay/Steve Start cuts under frozen predecessor normal NMI. Not the unfinished mounted wait producer or full64-wait lifecycle.')
    outer['Music_wait_audio_1215']=receipt;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (P.C.ROOT/'docs/qa/music-wait-audio-1215.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    print('WAIT_AUDIO_QUALIFIED',len(rows),expected,flush=True)


if __name__=='__main__':main()
