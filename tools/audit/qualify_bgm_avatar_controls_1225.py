"""Root serial normal-caller controls for the BGM avatar repair."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import compose_bgm_avatar_fix_1225 as Component
import capture_lives_native_1214 as C
import probe_options_down_1225 as Options
import probe_dk_roster_lifecycle_1225 as DK

H=lambda b:sha256(b).hexdigest()
NAMES=('MARIO','CELESTE MARIO','ARTHUR','JAY MCCRAY','GB PIT','BURNS')


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Component.PARENT
    image=Component.compose(raw);assert Component.inverse(image)==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    assert outer['passed']and outer['candidate_SHA256']==H(image)and 'normal_controls'not in outer
    q=dict(passed=False,source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),runs={},
        scope='Six actual lives-to-stage starts plus Options and DK controls. Source tests cover all16 generic score tags and Mode0/1; these native samples do not claim all-roster timing coverage.')
    script=C.T.B.SHARED/'controller.lua';target=C.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    def save():
        outer['normal_controls']=q;t=path.with_suffix('.tmp')
        t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    def run(name,text):
        assert 'emu.write'not in text
        script.write_text(text,encoding='utf-8')
        r=C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
        q['runs'][name]=dict(receipt=r['receipt'],image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
            execution={k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')},script_write_API_absent=True)
        save();assert r['passed'],(name,r['receipt'].get('reason'))
        print('BGM_NORMAL_NATIVE',name,flush=True);return r
    try:
        target.write_bytes(image);save();roster=C.T.Q.R.PREV.roster(image)
        r=run('Options_Down8',Options.controller(image));d=r['receipt']['diagnostic']
        assert len(d['inputs'])==8 and d['visible_mask_enables']==d['visible_mask_disables']==0
        r=run('DK_visit_leave_revisit',DK.controller(image,roster['DONKEY KONG']))
        assert len(r['images'])==4
        for name in NAMES:
            r=run('lives_'+name,C.controller(image,roster[name],transition=True,settled=True))
            m=r['receipt']['qm'];assert len(r['images'])==2
            assert C.stage_display_contract(name,roster[name],m['menu_name_tiles'],m['stage_top_name_row'],m['stage_hud_values'])['passed']
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
        q['passed']=True;save()
    finally:script.write_bytes(idle);target.write_bytes(raw)
    print('BGM_NORMAL_CONTROLS_PASSED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
