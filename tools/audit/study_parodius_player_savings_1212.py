"""In-place fixed-page E4-reader proposal on the mounted0d43 player.

No existing file, ROM, emulator or Downloads writer. One numeric aggregate.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback
from unittest.mock import patch

import compose_parodius_music_1212 as Host
import compose_parodius_core_1212 as Core

ROOT,H,off=Core.ROOT,Core.H,Core.off
PIN='0d43b6832817eab9f9a6321493b04eaa7312436a29ec077eac97767c95b6e973'
OUT=ROOT/'build/parodius-player-savings-1212/receipt.json'
BASE_CPU=Core.CPU


@lru_cache(None)
def proposal():
    p=Core.program();s=p['symbols'];a,b=s['PcReadE4'],s['PcReadE6']
    source=p['sources']['core'];old=source[source.index('PcReadE4:'):source.index('PcReadE6:')]
    page=Core.authority()['layout']['page_map'][str(0xc7)]
    assert page==[46,0xb4]and p['default_score_bank']==46
    body='''PcReadE4:
 php
 lda $e4
 sta $03
 lda #$b4
 sta $04
 lda ($03),y
 sta $7524
 plp
 lda $7524
 rts
'''
    fast=Core.Native.Assembly.assemble('.segment "FAST_E4"\n'+body,{'FAST_E4':(a,b-a)})
    compact=fast['images']['FAST_E4'];assert len(compact)<b-a
    replacement=body+'.byte '+','.join('$ea'for _ in range(b-a-len(compact)))+'\n'
    assert source.count(old)==1
    revised=source.replace(old,replacement)
    assembly=Core.Native.Assembly.assemble(revised,{'PC_CORE':(0xc819,4872)})
    assert len(assembly['images']['PC_CORE'])==len(p['core']['images']['PC_CORE'])==4658
    assert all(assembly['symbols'][key]==value for key,value in p['core']['symbols'].items())
    before=p['core']['images']['PC_CORE'][a-0xc819:b-0xc819]
    after=assembly['images']['PC_CORE'][a-0xc819:b-0xc819]
    assert after==compact+bytes([0xea])*(b-a-len(compact))
    assert assembly['images']['PC_CORE'][:a-0xc819]==p['core']['images']['PC_CORE'][:a-0xc819]
    assert assembly['images']['PC_CORE'][b-0xc819:]==p['core']['images']['PC_CORE'][b-0xc819:]
    return dict(bank=42,PC=a,end=b,before=before,after=after,fast_bytes=len(compact),program=assembly,source=revised)


def fast_image(image):
    image=bytes(image);assert H(image)==PIN
    r=proposal();a=off(42,r['PC']);assert image[a:a+len(r['before'])]==r['before']
    out=bytearray(image);out[a:a+len(r['after'])]=r['after'];return bytes(out)


def fast_program():
    p=dict(Core.program());r=proposal();p['core']=r['program'];p['sources']=dict(p['sources'],core=r['source'])
    p['source']=p['assembly']='\n'.join(p['sources'].values())
    p['instructions']=[dict(row,bank=42)for row in r['program']['instructions']]+[dict(row,bank=43)for k in('writer','bridge')for row in p[k]['instructions']]
    p['fragments']=tuple(dict(row,data=r['program']['images']['PC_CORE'])if row['role']=='Parodius PC_CORE'else row for row in p['fragments'])
    return p


class Bus(Core.Bus):
    def __init__(self,image,p):
        super().__init__(image,p);self.active=False;self.reads=set();self.writes=set();self.e4_calls=0;self.duration=Counter()
    def __getitem__(self,at):
        if isinstance(at,int)and self.active and at in Core.Native.ZP:self.reads.add(at)
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if isinstance(at,int)and self.active and at in Core.Native.ZP:self.writes.add(at)
        return super().__setitem__(at,value)


class CPU(BASE_CPU):
    def step(self):
        m=self.memory;s=m.p['symbols']
        if self.pc==s['PcP80A2']:m.active=True
        if self.pc==s['PcReturn']:m.active=False
        if self.pc==s['PcReadE4']:
            assert m.A==0xae and m.E==0xab,('Fixed instrument page bank precondition',m.A,m.E)
            assert m[0xe5]==0xc7 and m[0xe4]+self.y<256,('Actual source instrument base-plusY leavesC7',m[0xe4],m[0xe5],self.y)
            m.e4_calls+=1
        if self.pc==s['PcP895C']:m.duration[self.a]+=1
        return super().step()


def pair(image,fast,request,plays):
    p=Core.program();models=Bus(image,p),Bus(fast,p);costs=[[],[]];stores=0;worst=0;negative=0
    for i,m in enumerate(models):Core.call_bridge(m,8,request,0)
    assert models[0].intents==models[1].intents
    for frame in range(plays):
        for i,m in enumerate(models):costs[i].append(Core.call_bridge(m,9,0,frame+1))
        a,b=models
        assert a.intents==b.intents and a.io==b.io,('Exact mounted-source intents and real APU',request,frame)
        assert Core.projected(a)==Core.projected(b)
        assert bytes(list.__getitem__(a,slice(0,0x100)))==bytes(list.__getitem__(b,slice(0,0x100)))
        assert bytes(list.__getitem__(a,slice(0x200,0x8000)))==bytes(list.__getitem__(b,slice(0x200,0x8000))),('All nonstack RAM/IO',request,frame)
        delta=costs[0][-1]-costs[1][-1];worst=max(worst,delta);negative+=delta<0
        stores+=len(a.intents)
    assert negative==0 and models[0].e4_calls==models[1].e4_calls
    saved=sum(costs[0])-sum(costs[1]);assert saved>0 or models[0].e4_calls==0
    return dict(request=request,plays=plays,ordered_APU_intents=stores,E4_reads=models[0].e4_calls,
        total_cycles_saved=saved,mean_cycles_saved=saved/plays,maximum_frame_saving=worst,no_regression_frames=True,
        old_peak_cycles=max(costs[0]),new_peak_cycles=max(costs[1]),old_mean_cycles=sum(costs[0])/plays,new_mean_cycles=sum(costs[1])/plays,
        all_public_PCs_and_size_literal=True,all_original_intents_APU_nonstack_RAM_and_bridge_ABI_exact=True,
        actual_base_hi_C7_plusY_nonwrapping_and_A46_preconditions=True,
        play_ZP_reads=sorted(models[0].reads),play_ZP_writes=sorted(models[0].writes),
        duration_multiplier_histogram={str(k):v for k,v in sorted(models[0].duration.items())})


def whole_nmi(image,fast):
    import check_mario_native_music_1211 as Fixture
    T,N,W=Fixture.T,Fixture.N,Fixture.W
    rows=[]
    with T.context(),patch.object(N,'NesMPU',Fixture.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Fixture.CurrentCPU):
        for name in('OCTOPUS','TWINBEE','PENTAROU'):
            models=[T.Q.P.start(raw,name)for raw in(image,fast)];cost=[0,0]
            for frame in range(64):
                for i,m in enumerate(models):T.clear(m);cost[i]+=T.normal_nmi(m)
                a,b=models
                assert T.J.state(a)==T.J.state(b),(name,frame,'Whole NMI state')
                assert a.joint_reads==b.joint_reads
                filtered=lambda m:[(at,v)for at,v in m.joint_io_writes if at!=0x5115]
                assert filtered(a)==filtered(b),(name,frame,'Nonmapper hardware')
                assert a.joint_oam_dma==b.joint_oam_dma and a.ppu_log==b.ppu_log
                assert a.ram_writes==b.ram_writes
                assert a.empty_nmi['end']==b.empty_nmi['end']
                assert T.peek(a,0x1e1,0x200)==T.peek(b,0x1e1,0x200)
            rows.append(dict(name=name,NMI_pairs=64,total_cycles_saved=cost[0]-cost[1],mean_cycles_saved=(cost[0]-cost[1])/64,
                complete_state_APU_PPU_OAM_private_RAM_live_stack_and_return_exact=True,only_redundant5115_writes_removed=True))
    return rows


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,Git=False,tracks={})
    OUT.parent.mkdir(parents=True,exist_ok=False)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=Host.parent();image=Host.compose(raw);assert H(image)==PIN
        fast=fast_image(image);r=proposal()
        q.update(parent_SHA256=PIN,proposed_SHA256=H(fast),proposal=dict(bank=42,CPU=[r['PC'],r['end']],bytes=len(r['after']),
            executable_fast_bytes=r['fast_bytes'],before_SHA256=H(r['before']),after_SHA256=H(r['after']),
            original_C7_page_mounted_in_default_A46_B400=True,no_new_code_space_RAM_or_bank=True))
        save()
        with patch.object(Core,'CPU',CPU):
            for request in range(0x46,0x9b,4):
                row=Core.authority()['tracks'][str(request)];plays=row['first']+2*row['period']
                result=pair(image,fast,request,plays);q['tracks'][str(request)]=result;save()
                print('PARODIUS_SAVINGS '+hex(request)+' mean='+str(round(result['mean_cycles_saved'],2)),flush=True)
        q['whole_nmi']=whole_nmi(image,fast)
        used=set().union(*(set(r['play_ZP_reads'])|set(r['play_ZP_writes'])for r in q['tracks'].values()))
        q['unused_original_ZP_during_all_Play']=[at for at in Core.Native.ZP if at not in used]
        q['recommendation']='Apply only the in-place E4 reader first. Borrow specialization and duration math are separate followups requiring new lifecycle/IRQ qualification.'
        q['scope']='Complete22-track mounted-source bridge equivalence and fixed-page proof. Native lag recovery and IRQ cuts remain root-owned; no emulator was run.'
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(Host.__file__),Path(Core.__file__))}
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_PLAYER_SAVINGS_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
