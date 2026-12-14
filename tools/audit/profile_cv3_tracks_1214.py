"""Find cartridge state recurrences and shared score spans without retaining dumps."""
import json
from hashlib import sha256
from study_cv3_music_1214 import ROOT,OUT,p,r,Original,call,ranges,cart
from component_fast_music_1214 import encode
class Music(Original):
    def __init__(self):
        super().__init__()
        self.left=0
        self.samples=set()
        self.busy_reads=0
    def __getitem__(self,a):
        if a==0x4015:
            self.busy_reads+=1
            return (self.ram[a]&15)|(16 if self.left else 0)
        return super().__getitem__(a)
    def __setitem__(self,a,v):
        if a==0x4015:
            if v&16:
                assert self.ram[0x4010]&192==0
                at=0xc000+64*self.ram[0x4012]
                size=1+16*self.ram[0x4013]
                assert at+size<=0xe000
                self.samples.update(range(at,at+size))
                rate=(428,380,340,320,286,254,226,214,190,160,142,128,106,85,72,54)[self.ram[0x4010]&15]
                if not self.left:self.left=(size-1)*8*rate
            else:self.left=0
        super().__setitem__(a,v)
    def key(self):
        return sha256(self.ram[:0x1e0]+self.ram[0x200:0x800]+self.ram[0x4000:0x4016]+bytes(self.banks)+self.left.to_bytes(4,'little')).digest()

def track(index):
    m=Music()
    m.ram[33]=0x98
    call(m,0xe227)
    request=p[0xcf80+index]
    call(m,0xe25f,request)
    states={}
    digest=sha256()
    notes=[]
    peak=0
    start=None
    for i in range(28801):
        key=m.key()
        if key in states:
            start=states[key]
            break
        states[key]=i
        if i==28800:break
        m.hw.clear()
        peak=max(peak,call(m,0xe24e))
        m.left=max(0,m.left-29781)
        for a,v in m.hw:
            if a in (0x4002,0x4006,0x400a):notes.append(i)
            digest.update(bytes([a&255,v]))
        digest.update(b'\xff')
    recurring=start is not None and any(j>=start for j in notes)
    return dict(index=index,cue=request,ticks=i,repeated_from=start,recurring_pitch=recurring,
        last_pitch=notes[-1] if notes else None,peak=peak,sha=digest.hexdigest(),
        status_reads=m.busy_reads,bytes=len(m.data),samples=len(m.samples)),m.data,m.samples

def main():
    proof=json.loads((ROOT/'docs/qa/cv3-original-1214.json').read_bytes())
    assert proof['source']==sha256(cart).hexdigest()
    rows=[];scores=[];pcm=[]
    for i in range(28):
        row,used,dmc=track(i)
        rows.append(row);scores.append(used);pcm.append(dmc)
        print(i,row['ticks'],row['repeated_from'],row['recurring_pitch'],len(used),len(dmc),flush=True)
    playable=[q['index']for q in rows if q['recurring_pitch'] and q['ticks']-q['repeated_from']>=900]
    events=[q['index']for q in rows if q['repeated_from'] is not None and not q['recurring_pitch']]
    sizes={}
    def group(ids):
        seen=set().union(*(scores[i]for i in ids))
        samples=set().union(*(pcm[i]for i in ids))
        sparse=bytearray(len(r))
        for a in seen:sparse[a]=r[a]
        size=0
        for a in range(0,len(r),8192):
            block=bytes(sparse[a:a+8192])
            if not any(block):continue
            if block not in sizes:sizes[block]=len(encode(block))
            size+=sizes[block]
        return dict(ids=ids,source_bytes=len(seen),samples=ranges(samples),sparse_bank_cost=size)
    groups=[group(list(range(28))),group(playable),group(events),group([*range(12),13,14,17,15,18,22,26,27])]
    for count in (5,8,12,15):
        if len(playable)<count:continue
        ids=list(events)
        while len(ids)<count+len(events):
            taken=set().union(*(scores[j]for j in ids))
            active=set().union(*(pcm[j]for j in ids))
            ids.append(min((j for j in playable if j not in ids),key=lambda j:len(scores[j]-taken)+len(pcm[j]-active)))
        groups.append(group(ids))
    result=dict(rows=rows,groups=groups,cartridge=proof['source'],scope='Full RAM recurrence excluding stack return slots. DMC busy duration approximated in whole NTSC frames. Sparse bank costs include unmodified offsets and do not grant space.')
    OUT.mkdir(exist_ok=True)
    (OUT/'profiles.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
