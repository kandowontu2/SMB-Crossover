"""Host-independent22-score Parodius core placement on exact adb520b5.

No game data is embedded in this source. Original code/score bytes are read
from the authenticated user ROM; the existing compact proof supplies numeric
layout/closure authority. All construction is in memory and reversible.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import traceback

import study_parodius_compact_native_1212 as Native
import plan_parodius_compact_host_1212 as Adapter
import check_parodius_compact_native_1212 as Qualified

ROOT,H=Native.ROOT,Native.H
PARENT='adb520b5d99a540b62c74d88ce2cded9d393bcd6cca1bf1e423296bb7b2d9d8b'
ROM=Native.ROM
OUT=ROOT/'build/parodius-core-1212/receipt.json'
AUTHORITY=ROOT/'build/parodius-compact-music-1212/receipt.json'
AUTHORITY_SHA='df6463b8b737faf51b313b48acb311f17851236f4f67673ffa8fea92c8f48a33'
off=Native.Areas.Prior.C.off


@lru_cache(None)
def authority():
    raw=AUTHORITY.read_bytes();assert H(raw)==AUTHORITY_SHA
    q=json.loads(raw);assert q['passed']and not q['qualification_pending']and q['adapter_plan']['stable']
    assert q['qualification']['total_calls']==87130 and q['qualification']['tracks']==22
    for path,digest in q['bindings'].items():assert H((ROOT/path).read_bytes())==digest,('Frozen compact input changed',path)
    return q


@lru_cache(None)
def program():
    q=authority();Parent=Native.Areas.Classes.Parent
    bundle=Parent.Joint.Old.T.W.Symbols.bundle();w=Parent.Joint.Old.T.W
    names=('GuestNativeApu','GuestNativeDirty','GuestApuLast','GuestMixMask','GuestNativeEnable',
        'GuestCombinedEnable','CurrentBankC','CurrentBank','XgMusicApu','JMode','JParam')
    fields={name:w.address(bundle,name)for name in names if name not in('JMode','JParam')}
    fields.update(JMode=0x7380,JParam=0x731f)
    facts,core,writer=Adapter.prototypes(q,fields)
    bridge=Native.Assembly.assemble(facts['E_bridge_source'],{'PC_E_BRIDGE':(0xf6b5,0xf700-0xf6b5)})
    assert len(core['images']['PC_CORE'])==4658 and H(core['images']['PC_CORE'])==q['adapter_plan']['production_prototype']['core_SHA256']
    assert H(writer['images']['OM23_WRITER'])==q['adapter_plan']['production_prototype']['E_writer']['SHA256']
    assert H(bridge['images']['PC_E_BRIDGE'])==q['adapter_plan']['production_prototype']['E_bridge']['SHA256']
    original=Native.O.SOURCE.read_bytes();assert H(original)==Native.O.EXPECTED
    source_bus=Native.O.RomBus(original);fragments=[]
    for p,bank in((core,42),(writer,43),(bridge,43)):
        for name,data in p['images'].items():
            pc=next(r['pc']for r in p['instructions']if r['segment']==name)
            fragments.append(dict(bank=bank,PC=pc,data=bytes(data),role='Parodius '+name))
    score=[]
    for row in q['component']['data_placements']:
        lo,hi=row['source'];pc,end=row['CPU'];blob=bytes(source_bus.peek(at)for at in range(lo,hi))
        assert len(blob)==end-pc and off(row['bank'],pc)==row['file'][0]
        score.append(dict(bank=row['bank'],PC=pc,data=blob,role='Parodius original score pages and tables'))
    # Adjacent physical data extents form one journal row; instruction fragments
    # remain separate so root can inspect/cut their actual assembled domains.
    for row in sorted(score,key=lambda r:off(r['bank'],r['PC'])):
        if fragments and fragments[-1]['role']==row['role']and fragments[-1]['bank']==row['bank']and fragments[-1]['PC']+len(fragments[-1]['data'])==row['PC']:
            fragments[-1]=dict(fragments[-1],data=fragments[-1]['data']+row['data'])
        else:fragments.append(row)
    fragments=tuple(sorted(fragments,key=lambda r:off(r['bank'],r['PC'])))
    assert all(off(a['bank'],a['PC'])+len(a['data'])<=off(b['bank'],b['PC'])for a,b in zip(fragments,fragments[1:]))
    symbols=dict(core['symbols']);symbols.update(writer['symbols']);symbols.update(bridge['symbols']);symbols.update(fields)
    instructions=[]
    for p,bank in((core,42),(writer,43),(bridge,43)):
        instructions.extend(dict(r,bank=bank)for r in p['instructions'])
    sources=dict(core=facts['core_source'],writer=facts['writer_source'],bridge=facts['E_bridge_source'])
    assembly='\n'.join(sources.values())
    return dict(symbols=symbols,source=assembly,assembly=assembly,sources=sources,core=core,writer=writer,bridge=bridge,
        instructions=instructions,fragments=fragments,score_placements=tuple(q['component']['data_placements']),
        core_bank=42,E_bank=43,default_score_bank=46,modes=dict(InitTrack=8,Play=9),authority_SHA256=AUTHORITY_SHA,
        host_dispatch=symbols['PcHostDispatch'],bridge_entry=symbols['JPaCallBridge'],bridge_return=symbols['JPaCoreReturn'])


@lru_cache(None)
def old_overlays():
    """Rebuild exact preimages from frozen source assets, never Downloads."""
    C=Native.Areas.Prior.C;D=C.Data;streams=D.new_streams();rows=[]
    for bank,pc,name,kind in((44,0xa000,'OCTOPUS','intro'),(42,0xa819,'OCTOPUS','loop'),
                           (42,0xb16c,'TWINBEE','intro'),(103,0xb17c,'PENTAROU','intro')):
        rows.append((off(bank,pc),streams[name,kind][0]))
    payload=bytearray((ROOT/'audio/bass/water-shield.dmc').read_bytes());assert len(payload)==3281
    def put(pc,blob):
        a=pc-0xf140;assert 0<=a<a+len(blob)<=len(payload);payload[a:a+len(blob)]=blob
    original=Native.O.SOURCE.read_bytes();assert H(original)==Native.O.EXPECTED
    put(0xf140,original[16+0x1c040:16+0x1c541])
    actual=D.actual_program()[0];fixed=C.program();mapped=C.V4.stream_map()
    for row in actual['fragments']:
        blob=bytearray(fixed['images'].get(row['name'],row['data']))
        if row['CPU']<=mapped['call']<row['CPU']+len(blob):
            i=mapped['call']-row['CPU'];assert blob[i:i+3]==mapped['old_call'];blob[i:i+3]=mapped['new_call']
        put(row['CPU'],blob)
    put(0xf838,streams['PENTAROU','loop'][0])
    put(0xfdf7,D.actual_program()[1]['images']['OM23_MIRROR_OLD_REST'])
    put(0xfdf7,mapped['images']['OM27_STREAM_MAP'])
    rows.append((off(43,0xf140),bytes(payload)))
    return tuple(rows)


def preimage(bank,pc,n):
    a=off(bank,pc);data=bytearray(Native.Areas.Classes.Joint.source_music(a,n))
    for start,blob in old_overlays():
        lo,hi=max(a,start),min(a+n,start+len(blob))
        if lo<hi:data[lo-a:hi-a]=blob[lo-start:hi-start]
    return bytes(data)


def plan(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    rows=[]
    for fragment in program()['fragments']:
        bank,pc,after=fragment['bank'],fragment['PC'],fragment['data'];a=off(bank,pc)
        before=preimage(bank,pc,len(after));assert raw[a:a+len(after)]==before,('Current source-owned preimage',bank,hex(pc),len(after))
        rows.append(dict(bank=bank,PC=pc,offset=a,before=before,after=after,role=fragment['role']))
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def compose(raw):
    raw=bytes(raw);image=bytearray(raw)
    for row in plan(raw):image[row['offset']:row['offset']+len(row['after'])]=row['after']
    return bytes(image)


def inverse(image):
    image=bytes(image);raw=bytearray(image)
    for row in program()['fragments']:
        a=off(row['bank'],row['PC']);n=len(row['data'])
        assert image[a:a+n]==row['data'],('Changed core/score image',row['bank'],hex(row['PC']))
        raw[a:a+n]=preimage(row['bank'],row['PC'],n)
    raw=bytes(raw);assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


class Bus(list):
    def __init__(self,image,p):
        super().__init__([0]*65536);self.image=image;self.p=p;self.A=0xe6;self.C=0xf0;self.E=0xab
        self.io=[];self.intents=[];self.maps=[];self.apu=[0]*24
    def __getitem__(self,at):
        if isinstance(at,int):
            if 0xa000<=at<0xc000:return self.image[off(self.A&127,at)]
            if 0xc000<=at<0xe000:return self.image[off(self.C&127,at)]
            if at>=0xe000:return self.image[off(self.E&127,at)]
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        value&=255
        if at in(0x5115,0x5116,0x5117):
            assert at!=0x5117,'Core must keep E43 pinned'
            if at==0x5115:self.A=value
            else:self.C=value
            self.maps.append((at,value));return
        assert at<0x8000,('Unexpected ROM write',hex(at),value)
        if 0x4000<=at<=0x4017:self.io.append((at,value));self.apu[at-0x4000]=value
        return list.__setitem__(self,at,value)


class CPU(Native.O.NesMPU):
    def step(self):
        m=self.memory
        if self.pc==m.p['symbols']['OM23WriteApu']:
            assert m.E==0xab;m.intents.append((0x4000+self.x,self.a))
        return super().step()


def call_bridge(m,mode,request,index):
    s=m.p['symbols'];flags=(0x20,0x24,0x65,0xe9)[index%4]
    for at in(*Native.ZP,3,4):list.__setitem__(m,at,(at*37+index*13)&255)
    borrowed=bytes(list.__getitem__(m,at)for at in(*Native.ZP,3,4))
    list.__setitem__(m,s['JMode'],mode);list.__setitem__(m,s['JParam'],request)
    list.__setitem__(m,s['CurrentBankC'],0xf0);list.__setitem__(m,s['CurrentBank'],0x9d)
    c=CPU(memory=m,pc=s['JPaCallBridge']);c.a,c.x,c.y,c.p,c.sp=0xad,23,61,flags,0xdf;c.stPushWord(0x5aff)
    live=bytes(m[0x1e0:0x200]);m.io=[];m.intents=[];m.maps=[]
    for _ in range(200000):
        if(c.pc,c.sp)==(0x5b00,0xdf):break
        c.step()
    else:raise AssertionError(('Core E/C bridge bound',hex(c.pc),mode))
    assert borrowed==bytes(list.__getitem__(m,at)for at in(*Native.ZP,3,4))
    assert live==bytes(m[0x1e0:0x200])and c.y==61
    assert(m.A,m.C,m.E)==(0xe6,0xf0,0xab)
    assert list.__getitem__(m,s['CurrentBankC'])==0xf0 and list.__getitem__(m,s['CurrentBank'])==0x9d
    assert (c.p&4)==(flags&4),'Bridge must retain outer I'
    return c.processorCycles


def projected(m):return bytes(list.__getitem__(m,0x7400+i)for i in range(256))+bytes(list.__getitem__(m,0x7500+i)for i in range(17))


def check(raw):
    p=program();image=compose(raw);assert inverse(image)==raw
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,Git=False,parent_SHA256=PARENT,candidate_SHA256=H(image),
        conditional_only_until_root_and_alias_journals_mounted=True,compact_authority_SHA256=AUTHORITY_SHA,
        rows=[dict(bank=r['bank'],PC=r['PC'],offset=r['offset'],bytes=len(r['after']),role=r['role'],before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in plan(raw)],
        APIs={key:p['symbols'][key]for key in('PcHostDispatch','PcHostInitTrack','PcHostPlay','PcNativeReset','PcNativeRequest','PcNativePlay','JPaCallBridge','JPaCoreReturn')},
        core_bytes=len(p['core']['images']['PC_CORE']),score_bytes=11716,E_writer_bytes=116,E_bridge_bytes=25,modes=p['modes'],tracks={})
    original=Native.O.SOURCE.read_bytes();assert H(original)==Native.O.EXPECTED
    for request in range(0x46,0x9b,4):
        source=Native.O.RomBus(original);ref=Native.O.NesMPU(memory=source);m=Bus(image,p)
        Native.O.call(ref,0xc542);reset=tuple(source.events)
        Native.O.call(ref,0xc58d,request);expected=reset+tuple(source.events)
        call_bridge(m,8,request,0)
        assert m.intents==list(expected),('Initial exact original ordered intents',request)
        assert projected(m)==Qualified.source_projection(source)
        witness=authority()['tracks'][str(request)];count=witness['first']+2*witness['period'];stores=len(m.intents);digest=sha256();peak=0
        for frame in range(count):
            expected,_,_=Native.O.call(ref,0x80a2)
            peak=max(peak,call_bridge(m,9,0,frame+1))
            assert m.intents==list(expected),('Bridge original ordered intents',request,frame)
            assert projected(m)==Qualified.source_projection(source),('Bridge273 source bytes',request,frame)
            for at,value in expected:digest.update(bytes((at&255,value)))
            stores+=len(expected)
        q['tracks'][str(request)]=dict(passed=True,request=request,play_calls=count,ordered_APU_intents=stores,trace_SHA256=digest.hexdigest(),
            bridge_peak_cycles=peak,all273_original_source_bytes_exact=True,real_banked_C42_A_pages_E43_writer_and_dedicated_return=True,
            all19_ZP_live_stack_I_C_E_and_A102_restore=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('PARODIUS_CORE_BRIDGE '+hex(request)+' '+str(count),flush=True)
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    for bank in(43,109,110,119,120,125,127):assert image[off(bank,0xfffa):off(bank,0xfffa)+6]==raw[off(bank,0xfffa):off(bank,0xfffa)+6]
    assert image[off(126,0x8000):off(126,0x8000)+68]==raw[off(126,0x8000):off(126,0x8000)+68]
    assert image[off(43,0xf140):off(43,0xf641)]==raw[off(43,0xf140):off(43,0xf641)]
    assert image[off(43,0xed0a):off(43,0xed26)]==raw[off(43,0xed0a):off(43,0xed26)]
    assert image[off(43,0xf062):off(43,0xf062)+1]==raw[off(43,0xf062):off(43,0xf062)+1]
    q.update(passed=True,writer_stopped=True,inverse_exact=True,all22_tracks_source_bridge_qualified=True,
        total_play_calls=sum(r['play_calls']for r in q['tracks'].values()),total_ordered_APU_intents=sum(r['ordered_APU_intents']for r in q['tracks'].values()),
        header_CHR_all7vectors_lowerIRQ_existing_DMC_and_outside_redirects_literal=True,
        scope='Core/page placement and exact22-score source bridge only. Old entry aliases, A102 lifecycle/routing, IRQ cuts, host mixer/SFX/pause/DMA/native/deployment remain root and companion-worker gates.',
        bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(Native.__file__),Path(Adapter.__file__),Path(Qualified.__file__))})
    return q


def main():
    OUT.parent.mkdir(parents=True,exist_ok=False)
    q=dict(passed=False)
    try:q=check(parent())
    except Exception as error:
        if OUT.exists():q=json.loads(OUT.read_bytes())
        q.update(passed=False,failure=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n');raise
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('PARODIUS_CORE_SOURCE_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
