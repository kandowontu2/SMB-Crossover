"""Bound remote metadata and initialized complete Queue calls, no ROM files."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import component_bgm_remote_names_1214 as UI
from check_tmnt_render_oa import address

H=lambda b:sha256(b).hexdigest()
T,N=UI.Names.Fixture.T,UI.Names.Fixture.N


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--count',type=int,default=75);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();built=UI.build(raw);image=built['image']
    assert UI.inverse(image,built['journal'])==raw and UI.compose(image)==image
    rows,music=UI.semantic(image);old,_=UI.Huff.Five.semantic(raw)
    assert all({k:v for k,v in r.items()if k!='name'}=={k:v for k,v in o.items()if k!='name'}for r,o in zip(rows,old))
    result=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,portraits_implemented=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        composer_source_SHA256=H(Path(UI.__file__).read_bytes()),navigation_source_SHA256=H(Path(UI.Nav.__file__).read_bytes()),
        metadata=built['metadata'],journal=built['journal'],symbols=built['symbols'],source=built['source'],rows={},
        all_playback_IDs_cues_variants_exact=True,inverse_exact=True,idempotent=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_remote_names_1214']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        seed=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),0)
        for i,model in enumerate(rows[:a.count]):
            for kind in(0,1):
                m=N.fork(seed);N.put(m,CrossoverMenuState=8,SoundTestHero=i,SoundTestKind=kind,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,VRAM_Buffer1_Offset=0,R5=0xa5)
                beforeA=m.rawtags[1];beforeC=m.rawtags[2];N.invoke(m,'SoundTestQueue')
                assert(m.rawtags[1],m.rawtags[2])==(beforeA,beforeC)
                at=address(m.bundle,'VRAM_Buffer1');size=m[0x4ae];assert size==59 and m[at+size]==0
                commands={};cursor=0
                while cursor<size:
                    hi,lo,n=m[at+cursor:at+cursor+3];commands[hi<<8|lo]=bytes(m[at+cursor+3:at+cursor+3+n]);cursor+=n+3
                expected=UI.Names.glyphs(UI.SHARED[i]).ljust(16,b'\x24')if not kind and i in UI.SHARED else UI.name16(image,i)
                assert commands[0x20c8]==expected,(i,kind,'Canonical16 actual Queue',expected,commands)
                expected_cue=(model['common']+model['native'])[0][2]if kind else music[1][0]
                assert commands[0x2284]==expected_cue
                assert m[address(m.bundle,'R5')]==0xa5
            result['rows'][str(i)]=dict(passed=True,name=UI.Nav.text(model['name']),actual_kind_cases=2)
            path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
            print('BGM_REMOTE_NAME '+json.dumps(dict(row=i,name=result['rows'][str(i)]['name'],completed=len(result['rows'])),separators=(',',':')),flush=True)
    result['actual_queue_rows_passed']=len(result['rows'])==75
    result['scope']='Actual initialized fullQueue bothkinds for canonical16 name and firstcue, real data-window FarCall. Portrait/atomicity and full cue/input/ISR checks pending.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
