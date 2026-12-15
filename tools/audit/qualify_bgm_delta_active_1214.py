"""Real nonzero GBPit playback and active delta-text IRQ/NMI preservation."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json
import qualify_bgm_delta_queue_1214 as Q
import qualify_bgm_real_play_1214 as Real
import qualify_bgm_active_copy_isr_1214 as Previous

UI,Delta,T,N=Q.UI,Q.Delta,Q.T,Q.N
DIRECT=N.invoke


def active(m,built):
    assert N.get(m,'SoundTestHero')==41 and N.get(m,'SoundTestIndex')==1 and N.get(m,'SoundTestPlaying')==1 and m.rawtags[3]==0xee
    baseC,shadow=m.rawtags[2],m[0x7da1];reached=set();counts=Counter();minimum=255
    def watch(c):
        nonlocal minimum
        memory=c.memory
        if not getattr(memory,'active_copy_watch',False):return
        owned=memory.rawtags[1]==0xe3 and(built['symbols']['DetailsQueue']<=c.pc<0xa3f8 or 0xa407<=c.pc<0xa40d or 0xa415<=c.pc<0xa46f or 0xa49a<=c.pc<0xa4cd or 0xb690<=c.pc<0xb6d6 or UI.Huff.FINISH<=c.pc<UI.Huff.FINISH+9)
        if not owned or c.pc in reached:return
        reached.add(c.pc)
        for kind in('IRQ','NMI'):
            r=Previous.probe(c,kind,baseC,shadow,set());counts[kind+'_masked'if r['masked']else kind]+=1;minimum=min(minimum,r['minimum_SP'])
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):watch(self);return super().step()
    N.put(m,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0);m.active_copy_watch=True
    oam=lambda:bytes(m[0x200:Delta.PENDING])+bytes(m[Delta.PENDING+1:0x300])
    before=tuple(m.rawtags),oam(),bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef])
    with patch.object(N,'NesMPU',CPU):DIRECT(m,'SoundTestQueue')
    m.active_copy_watch=False
    assert(tuple(m.rawtags),oam(),bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef]))==before
    assert not m[Delta.PENDING]&128
    assert m[0x4ae]==31 and len(reached)>=65 and counts['IRQ']>=65 and counts['NMI']>=65
    return dict(passed=True,reached_heads=len(reached),counts=dict(counts),minimum_SP=minimum,actual_nonzero_index=1,E_view=238,
        actual_APU_trace_native6F3D_7307_and_all7_private_banks_equal_to_original_C=True,
        exact_AXYP_stack_all33SMC_ZP_OAM_text_maps=True)


def run(raw,image,built):
    source=inspect.getsource(Real.run)
    old="        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),0)"
    assert source.count(old)==1;source=source.replace(old,"        m=Q.Picture.initialized_menu(image,0)")
    old="        key(128);E_after_play=m.rawtags[3]"
    assert source.count(old)==1;source=source.replace(old,"        key(1);UI.Names.Fixture.P.normal_nmi(m)\n        assert N.get(m,'SoundTestIndex')==1\n"+old)
    old="        assert N.get(m,'SoundTestHero')==42 and m.rawtags[3]==255"
    assert source.count(old)==1;source=source.replace(old,"        key(0);UI.Names.Fixture.P.normal_nmi(m)\n        assert not m[Delta.PENDING]&128\n"+old)
    env=dict(vars(Real),Q=Q,Delta=Delta);exec(compile(source,__file__+'::exact-public-nonzero-play-control','exec'),env)
    result=env['run'](raw,image,lambda m:active(m,built))
    result.update(checked_real_play_derivation_SHA256=UI.H(source.encode()),nonzero_cue_then_real_A=True,final_Sunny_idle_details_flush=True)
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--emit-only',action='store_true');a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();_,_,built,_,image=Q.models(raw);result=run(raw,image,built)
    q=dict(result,parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(Delta.__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0)
    if not a.emit_only:
        assert a.output is not None;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_delta_active_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('DELTA_ACTIVE '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
