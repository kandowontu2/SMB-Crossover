"""Bounded matched-byte cursor layout, native-context proof and cold comparison."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,traceback
import music_source_pin_1221 as Input
import study_prince_match_cursor_1221 as C
import qualify_prince_y_cursor_1221 as YQ

Base,Cold,T=YQ.Base,YQ.Cold,YQ.T
H=lambda b:sha256(b).hexdigest()


def cold(image,child=False):
    labels=C.program()['labels'];counts=Counter();proof=dict(match_fault_targets={})
    class Transport(C.Parent.Parent.I.Transport):
        def decoder(self,c):
            super().decoder(c)
            if self.active['index']!=2:
                assert c.y==c.memory[3]==self.active['dst']&255==0
    class CPU(YQ.TimedCPU):
        def step(self):
            m=self.memory;mon=Cold.monitor
            if child and mon and mon.active and mon.active['index']!=2 and m.rawtags[2]==2:
                pc=self.pc;a=mon.active
                if pc==labels['Match']:
                    assert self.p&1;m.match_entry_carry=1;counts['short_matches']+=1
                if pc==labels['Long']:
                    assert self.p&1;m.match_entry_carry=0;counts['long_matches']+=1
                if pc==labels['SharedOffsets']:
                    assert self.p&1==m.match_entry_carry;counts['shared_entries']+=1
                if pc==labels['SharedOffsets']+11:
                    assert m[pc]==0x90 and self.p&1==m.match_entry_carry
                    counts['restored_entry_carry']+=1
                if pc==labels['Copy']:
                    left=m[labels['MatchLeft']]
                    assert 1<=left<=146 and 0<=self.x<146 and left+self.x<=146
                    if self.x==0:counts['match_lengths_total']+=left;counts['copies_started']+=1
                    assert m[3]==0 and self.y==a['writes']&255
                    assert m[4]==(a['dst']+a['writes'])>>8
                    counts['matched_bytes']+=1
                if pc==labels['InlineCompare']:
                    assert m[3]==0 and self.y==a['writes']-1&255
                    destination=a['dst']+a['writes']-1
                    tag=m.rawtags[(destination-0x8000)//8192];offset=destination&8191
                    spec=[a['index'],tag,offset]
                    targets=proof['match_fault_targets'].setdefault(str(a['index']),{})
                    targets.setdefault('first',spec);targets['last']=spec
                    if offset&255==255:targets.setdefault('page_end',spec)
                if pc==labels['Next']:
                    assert self.p&1,'Inline CMP carry must survive INY/BNE/INC'
                if pc==0xc0a9:counts['scalar_GetByte']+=1
                if pc==0xc0c8:counts['out_of_line_PutByte']+=1
                if pc==labels['Token']:counts['token_checks']+=1
            return super().step()
    with patch.object(Base,'CPU',CPU),patch.object(Base,'Transport',Transport),\
        patch.object(Base.Change,'inspect',C.inspect),\
        patch.object(Cold.C,'compatibility',C.Parent.Codec.Build.compatibility):
        m,row=Base.cold(image)
    proof['counts']=dict(counts)
    if child:
        assert counts['matched_bytes']==counts['match_lengths_total']
        assert counts['shared_entries']==counts['short_matches']+counts['long_matches']==counts['copies_started']==counts['restored_entry_carry']
        assert counts['matched_bytes']+counts['out_of_line_PutByte']==18325
        assert counts['scalar_GetByte']==14666 and counts['token_checks']==6159
    return m,dict(cold=row,proof=proof)


def run(a):
    raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)
    path=a.output/'receipt.json';q=json.loads(path.read_text())if path.exists()else{}
    source=H(Path(__file__).read_bytes())
    q.update(source_only=True,Mesen=False,ROM_files=0,installed=False,source_SHA256=source,
        composer_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(parent),candidate_SHA256=H(image),
        installed_input_SHA256=installed,cookie=C.inspect(image)['cookie'].hex())
    def save():a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    try:
        p=C.program();old,new=C.inspect(parent),C.inspect(image)
        assert old['packed']==new['packed']and old['chunks']==new['chunks']and old['rows']==new['rows']
        ad,bd=C.P.Packet.carrier(parent),C.P.Packet.carrier(image)
        restore=len(old['header_bytes'])+sum(len(old['packed'][i])for i in(0,3,1))
        assert ad[restore:restore+254]==bd[restore:restore+254]
        assert ad[C.P.DECODER+169:C.P.DECODER+254]==bd[C.P.DECODER+169:C.P.DECODER+254]
        assert C.inverse(image,parent)==parent
        q['layout']=dict(passed=True,main_bytes=len(p['main']),helper_used=p['extra_used'],helper_owner=80,
            source_wrap=p['wrap'],labels=p['labels'],literal_raw_Put_and_failure_adapter_unchanged=True,
            final_original254_serialized_decoder_literal=True,packet_used_unchanged=old['used'],no_new_lease=True,
            child_edits_only_existing_main169_and_helper80=True)
        save();print('PRINCE_MATCH_LAYOUT',H(image),p['extra_used'],flush=True)
        if a.stage=='whole':
            before,x=cold(parent);after,y=cold(image,True)
            Base.compare(before,after,C.inspect(parent),C.inspect(image))
            assert x['cold']['decoder_returns']==y['cold']['decoder_returns']
            q['whole']=dict(passed=True,parent=x,child=y,
                complete_native8WRAM_PPU_CHR_maps_equal=True,all_four_decoder_returns_exact=True,
                cycles_saved=x['cold']['total_source_CPU_cycles']-y['cold']['total_source_CPU_cycles'])
            print('PRINCE_MATCH_WHOLE',q['whole']['cycles_saved'],y['proof'],flush=True)
        q.pop('failure',None);save()
    except BaseException as e:
        q['failure']=dict(error=repr(e),traceback=traceback.format_exc());save();raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--stage',choices=('layout','whole'),default='layout');run(p.parse_args())
