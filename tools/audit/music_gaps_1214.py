"""Screen interior and suffix tile gaps. Observation alone does not allocate space."""
import json
import re
from pathlib import Path
import audit_celeste_tails_1214 as A

OUT=Path('build/music-gaps-1214/proof.json')
# Fixed archives, known transparent fetches, executables and mismatched records.
EXCLUDE={21,43,433,511,512,636,679,687,729,733,300,686,
         *range(111,114),*range(308,319),*range(421,425),
         *range(476,494),*range(740,756)}

def gaps(raw):
    owned={p for p,_ in json.loads(Path('docs/qa/silius-dispatch-1214.json').read_bytes())['stats']['directory']['JAY MCCRAY'][1]}
    owned.update(A.PAGES)
    owned.update((300,318,686,733,*range(740,756)))
    data=raw[1048592:]
    result=[]
    for page in range(1024):
        if page in owned:
            continue
        for m in re.finditer(b'\0{64,}',data[page*1024:page*1024+1024]):
            start=(m.start()+31)//32*32
            end=m.end()//32*32
            if end-start>=64:
                result.append([page,start,end])
    return result


def controller(raw,row,spans,observed):
    text=A.Q.R.Open.controller(raw,row)
    init=['local seen={}']
    for i,(p,a,b) in enumerate(spans):
        if p in EXCLUDE:continue
        # Already observed edge tiles cannot be allocated. Skip them to avoid
        # millions of repeated callbacks on blank sprite fetches.
        mask=observed.get('i'+str(i),0)
        while a<b and mask&(1<<(a//32)):a+=32
        while a<b and mask&(1<<(b//32-1)):b-=32
        if a>=b:continue
        init.append(f"""emu.addMemoryCallback(function(addr)
 local tile=(addr%1024)//32
 local k='i{i}'
 seen[k]=(seen[k] or 0)|(1<<tile)
end,emu.callbackType.read,{1024*p+a},{1024*p+b-1},emu.cpuType.nes,emu.memType.nesChrRom)""")
    text=A.G.one(text,'local function finish(ok,why)','\n'.join(init)+'\nlocal function finish(ok,why)')
    return A.G.one(text,'audio=audio,phases=phases,','audio={},seen=seen,phases=phases,')


def main():
    raw=A.B.ROM.read_bytes()
    assert not A.B.check(A.B.ROM)['matching_patch_files']
    roster=A.Q.R.PREV.roster(raw)
    script=A.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    spans=gaps(raw)
    OUT.parent.mkdir(exist_ok=True)
    result=json.loads(OUT.read_bytes()) if OUT.exists() else dict(parent=A.H(raw),spans=spans,rows={},
        scope='Natural selection and 1-1 opening. Physical tile read masks. No allocation.')
    assert result['parent']==A.H(raw) and result['spans']==spans
    initial=len(result['rows'])
    try:
        for name,row in roster.items():
            if name in result['rows']:continue
            used={}
            for previous in result['rows'].values():
                for key,value in previous.items():used[key]=used.get(key,0)|value
            observed=A.native(script,A.B.ROM,raw,controller(raw,row,spans,used))['seen'] or {}
            result['scope']='Cumulative masks only. Known excluded pages and previously seen edge tiles skipped after first batch. No allocation.'
            for k,v in observed.items():
                _,a,b=spans[int(k[1:])]
                assert not v & ~((1<<(b//32))-(1<<(a//32)))
            result['rows'][name]=observed
            OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
            print(len(result['rows']),name,len(observed),flush=True)
            if len(result['rows'])-initial>=18 and len(result['rows'])<len(roster):
                return
    finally:
        script.write_bytes(idle)
    assert len(result['rows'])==len(roster)==101


if __name__=='__main__':
    main()
