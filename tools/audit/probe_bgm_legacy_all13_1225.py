"""Root all reported selectable legacy portraits after an expanded preview."""
from pathlib import Path
from hashlib import sha256
import argparse,json,os
import capture_bgm_legacy_after_expanded_1225 as B
import study_bgm_legacy_wide_reset_1225 as Component

H=lambda b:sha256(b).hexdigest()
PAGES={5:27,17:135,20:150,9:49,15:114,4:101,19:142,14:130,13:124,2:53,0:14,7:41,6:81}


def controller(raw):
    text=B.controller(raw)
    assert text.count('ipairs({0,2})')==1
    text=text.replace('ipairs({0,2})','ipairs({'+','.join(map(str,PAGES))+'})')
    text=text.replace('local previous=hero==0 and 65 or 66','local previous=65')
    old="results[#results+1]=row;print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
    assert text.count(old)==1
    return text.replace(old,'results[#results+1]=row',1)


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.B.PIN
    image=Component.compose(raw);assert Component.inverse(image)==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());previous=None
    if a.reanalyze:
        previous=outer['legacy_all13_candidate'];assert not previous['passed']and previous['receipt']['passed']
        assert previous['script_SHA256']==H(controller(image).replace('\n',os.linesep).encode())
        r={k:previous[k]for k in('receipt','images','script_SHA256','emulator_SHA256','seconds')};r['passed']=True
    else:
        script,target=B.B.B.T.B.SHARED/'controller.lua',B.B.B.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
        assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
        try:
            target.write_bytes(image);script.write_text(controller(image),encoding='utf-8')
            r=B.B.B.T.B.Native.run(script,target,a.output/'capture',H(image),360,long_no_capture=True)
        finally:script.write_bytes(idle);target.write_bytes(raw)
    q=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        component_source_SHA256=H(Path(Component.__file__).read_bytes()),receipt=r['receipt'],images=r['images'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        canonical_first_pages=PAGES,scope='All13 selectable reported rows afterMini65, before/afterA. CanonicalfirstCHRpagesandWide0; stableOAM/palette. Luigi sharesMario row0; sourceall75includesLuigi1. No images in this extended run.',
        prior_runner_rejection='Initial extended run requested four screenshots; runner rejected capture images. No game-state assertion failed. This run records metadata only; the separate four-image Mario/Mega RGB comparison remains retained.')
    if previous:q.update(observer_source_SHA256=previous['source_SHA256'],previous_analysis='RawOAMequalityincludedhidden02FBtransportmarker127→63. BothspriteYs248; visibleOAMandpaletteareexact. Rawdelta retained below; no emulator state changed.')
    else:assert 'legacy_all13_candidate'not in outer
    def save():
        outer['legacy_all13_candidate']=q;t=path.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    save();assert r['passed']and not r['images'],r['receipt'].get('reason')
    rows=r['receipt']['results'];assert len(rows)==26
    hidden=[]
    visible=lambda data:[data[j:j+4]for j in range(0,256,4)if data[j]<240]
    for i,hero in enumerate(PAGES):
        a0,a1=rows[2*i:2*i+2]
        for x in(a0,a1):
            assert x['hero']==hero and x['modes'][14]==0
            assert x['hardware_CHR']['20768']==PAGES[hero],(hero,x['hardware_CHR'])
        assert visible(a0['hardware_OAM'])==visible(a1['hardware_OAM'])and a0['palette']==a1['palette'],hero
        for j,value in enumerate(a0['hardware_OAM']):
            if value!=a1['hardware_OAM'][j]:
                assert a0['hardware_OAM'][j//4*4]>=240 and a1['hardware_OAM'][j//4*4]>=240
                hidden.append(dict(hero=hero,index=j,before=value,after=a1['hardware_OAM'][j],both_sprite_Y_hidden=True))
    q.update(passed=True,hidden_OAM_transport_differences=hidden);save();print('LEGACY_ALL13_NATIVE_PASSED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--reanalyze',action='store_true');main(p.parse_args())
