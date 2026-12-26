"""Root serial native checks of the exact composed menu/audio candidate."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,importlib,json,os
import compose_menu_audio_repairs_1225 as Base
import probe_options_down_1225 as Options
import probe_dk_roster_lifecycle_1225 as DK
import probe_celeste_dmc_candidate_1225 as Audio
import capture_lives_native_1214 as C
import profile_boot_native_1214 as Boot
import compose_dk_roster_spacing_1225 as Grid

H=lambda b:sha256(b).hexdigest()


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Base.PIN
    module=importlib.import_module(a.component);image=module.compose(raw);assert module.inverse(image)==raw
    target=C.T.B.SHARED/'candidate.nes';script=C.T.B.SHARED/'controller.lua';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,installed=False,full_goal_complete=False,source_SHA256=H(Path(__file__).read_bytes()),
        component=a.component,component_source_SHA256=H(Path(module.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),runs={},script_RAM_writes=False,
        scope='Composed candidate cold boot, Options Down, DK arrow lifecycle, Celeste512-frame music/NMI, and three lives-to-stage controls. No hardware-listening or all-roster zero-lag claim.')
    if 'native_joined'in outer:
        assert a.continue_run and not outer['native_joined']['passed']
        previous=outer['native_joined']
        assert previous['candidate_SHA256']==H(image)and previous['parent_SHA256']==H(raw)
        q['runs']=previous['runs'];q['previous_source_SHA256']=previous['source_SHA256']
    def save():
        outer['native_joined']=q;t=path.with_suffix('.tmp')
        t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    def run(name,text):
        assert 'emu.write'not in text,'Native checks use controller inputs only'
        if name in q['runs']:
            old=q['runs'][name]
            assert old['execution']['passed']and old['receipt']['passed']
            assert old['execution']['script_SHA256']==H(text.replace('\n',os.linesep).encode())
            old['script_write_API_absent']=True;save()
            return dict(passed=True,receipt=old['receipt'],images=[None]*len(old['image_SHA256']))
        script.write_text(text,encoding='utf-8')
        r=C.T.B.Native.run(script,target,a.output/'capture',H(image),180)
        q['runs'][name]=dict(receipt=r['receipt'],execution={k:r[k]for k in('passed','ROM_SHA256','script_SHA256','emulator_SHA256','seconds','other_processes_untouched')},
            image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],script_write_API_absent=True)
        save();assert r['passed']and r['receipt'].get('script_RAM_writes',False)is False,(name,r['receipt'].get('reason'))
        print('JOINED_NATIVE',name,flush=True);return r
    try:
        target.write_bytes(image);save()
        r=run('boot',Boot.controller(image));assert not r['images']
        assert r['receipt']['boot']['first_visible']==5 and r['receipt']['boot']['title_ready']==427
        r=run('Options_Down8',Options.controller(image));d=r['receipt']['diagnostic']
        assert len(d['inputs'])==8 and d['visible_mask_enables']==d['visible_mask_disables']==0
        assert [x['queue_offset']for x in d['NMIs']if x['queue_offset']]==[20]*8
        roster=C.T.Q.R.PREV.roster(raw)
        r=run('DK_visit_leave_revisit',DK.controller(image,roster['DONKEY KONG']))
        expected,_=Grid.decode(image[Grid.STREAM_AT:Grid.STREAM_AT+440]);cursors=Grid.cursor_rows(image,expected)
        samples=r['receipt']['qm']['roster_lifecycle'];assert [s['slot']for s in samples]==[0,27,28,27]
        for s in samples:
            arrow=int(cursors[s['slot']]['address'],16)-0x2000;nt=s['nametable']
            assert [i for i in range(128,736)if nt[i]!=expected[i]]==[arrow]and nt[arrow]==253
        r=run('Celeste_BGM512',Audio.controller(image));d=r['receipt']['diagnostic']
        assert d['end_frame']-d['settled_frame']>=512 and d['max_NMI_depth']==1
        assert d['NMI_entries']==d['NMI_returns']
        starts=[x for x in d['registers']if x['kind']=='write'and x['address']==0x4015 and x['value']&16]
        assert starts
        assert not[x for x in d['registers']if x['kind']=='write'and x['address']==0x4011 and x['frame']>d['settled_frame']
            and x['physical_type']==47 and x['physical_address']//8192==5]
        for name in ('MARIO','DONKEY KONG','CELESTE MARIO'):
            r=run('lives_'+name,C.controller(image,roster[name],transition=True,settled=True))
            m=r['receipt']['qm'];assert len(r['images'])==2
            assert C.stage_display_contract(name,roster[name],m['menu_name_tiles'],m['stage_top_name_row'],m['stage_hud_values'])['passed']
        assert target.read_bytes()==image and (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
        q.update(passed=True,qualified_native_scope=True);save()
    finally:script.write_bytes(idle);target.write_bytes(raw)
    print('MENU_AUDIO_JOINED_NATIVE_PASSED',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    p.add_argument('--continue-run',action='store_true')
    p.add_argument('--component',default='compose_menu_audio_repairs_1225');main(p.parse_args())
