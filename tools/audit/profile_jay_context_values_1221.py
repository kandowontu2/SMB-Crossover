"""Observe current context values and the two decode passes; change no state.

Value equality here is a reached diagnostic, not a copy-retirement proof.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_jay_context_quota92_1221 as C
import study_jay_menu_deadline_1215 as D
import qualify_jay_quota_reset_1215 as Q

S=Q.S;H=lambda b:sha256(b).hexdigest();FIELDS=(0x162,0x16a,0x16c,0x16d,0x179)


def run(output,name):
    raw,installed=Pin.read()
    class Input:
        @staticmethod
        def read_bytes():return raw
    class Clock(S.Current.CPU):
        cycletime=list(S.Current.CPU.cycletime);cycletime[0xce]=6
    groups={};valid={0:False,96:False};pending=None
    reads=Counter();outputs=Counter();stores=Counter();compares=Counter()
    def sample(cpu,kind,base,L):
        m=cpu.memory
        target=base if kind=='Load'else 96-base
        key=f'{kind}_{base}';g=groups.setdefault(key,dict(entries=0,paired=0,fields={hex(a):dict(equal=0,different=0,pairs=Counter(),different_phase_classes=Counter(),first_different=None)for a in FIELDS}))
        g['entries']+=1
        if not valid[target]:return
        g['paired']+=1
        phase=(m.ram[1][L['ComparePass']&8191],m.ram[1][0x1fc6],m.ram[1][L['DirectIndex']&8191])
        for at in FIELDS:
            native=m[at];saved=m.ram[1][0x1f00+target+8+23-(at-0x162)];r=g['fields'][hex(at)]
            r['pairs'][(native,saved)]+=1
            r['equal'if native==saved else'different']+=1
            if native!=saved:
                r['different_phase_classes'][phase]+=1
                if r['first_different']is None:r['first_different']=dict(point=S.T.point(cpu),AXYP_SP=S.T.regs(cpu),phase_page_direct_index=phase,native=native,saved=saved)
    class CPU(Clock):
        def step(self):
            nonlocal pending
            m=self.memory;point=S.T.point(self)
            if point[0]==1:
                pc=point[1];phase=m.ram[1][L['ComparePass']&8191]
                if pc in(L['Save'],L['Load']):
                    kind='Save'if pc==L['Save']else'Load';assert self.y in(0,96)
                    sample(self,kind,self.y,L)
                    if kind=='Save':pending=self.y
                    else:assert valid[self.y]
                if pc==L['SaveStack']and pending is not None:valid[pending]=True;pending=None
                if pc==L['Read']:reads[phase]+=1
                if pc==L['PutByte']:outputs[phase]+=1
                if pc==L['PutByte']+5:stores[phase]+=1
                if pc==L['CompareByte']:compares[phase]+=1
            return super().step()
    with patch.object(S.T,'ROM',Input):
        _,_,info=C.reference();L=info['labels'];image=C.compose(raw);assert C.inverse(image,raw)==raw
        assert info['header'][L['PutByte']-0xb800+5:L['PutByte']-0xb800+7]==bytes((0x91,3))
        with patch.object(S.Current,'CPU',CPU):m,result=Q.source(C,name)
    assert reads=={0:8763,1:8763}and outputs==compares=={0:10855,1:10855}and stores=={0:10855},(reads,outputs,compares,stores)
    for group in groups.values():
        for row in group['fields'].values():
            row['pairs']=[dict(native=k[0],saved=k[1],count=v)for k,v in sorted(row['pairs'].items())]
            row['different_phase_classes']=[dict(compare_pass=k[0],input_page=k[1],direct_index=k[2],count=v)for k,v in sorted(row['different_phase_classes'].items())]
    summary=dict(name=name,groups=groups,result=result,diagnostic_only=True,no_state_changes=True,
        FIFO_reads_by_pass=dict(reads),PutByte_entries_by_pass=dict(outputs),destination_STA_by_pass=dict(stores),destination_CMP_by_pass=dict(compares),
        two_pass_reason='Verification. Pass0 writes and immediately compares10855 destination bytes. At end, Token increments ComparePass and repeats DecodePass with freshly initialized input cursor. Pass1 skips the destination STA, rereads8763 encoded bytes and compares the same10855 bytes. Only after pass1 ends may Commit execute. This is not a second distinct initializer or cache invalidation; independent verification must remain.',
        PutByte_code=info['header'][L['PutByte']-0xb800:L['PutByte']-0xb800+12].hex(),
        Token_code=info['header'][L['Token']-0xb800:L['Token']-0xb800+24].hex())
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.setdefault('SMC_quota92_value_diagnostic',dict(rows=[]))
    q.update(source_only=True,Mesen=False,ROM_files=0,candidate_SHA256=H(image),component_SHA256=H(Path(C.__file__).read_bytes()),harness_SHA256=H(Path(__file__).read_bytes()),installed_SHA256=installed)
    q['rows'].append(summary);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    assert H(D.ROM.read_bytes())==installed
    print('SMC_VALUE_DIAGNOSTIC',name,{k:{a:r['different']for a,r in v['fields'].items()}for k,v in groups.items()},dict(reads),dict(stores),dict(compares),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--name',required=True,choices=('JAY MCCRAY','STEVE HERMANN'))
    a=p.parse_args();run(a.output,a.name)
