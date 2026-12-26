"""Root-only native diagnostic of the separately qualified prepublisher child.

The controller uses original inputs, with optional idle frames before Start.
Images stay in memory. The installed nightly is never replaced here.
"""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import capture_lives_native_1214 as C
import probe_music_c108_native_1225 as Base
import observe_music_c108_prepub_periodic_1225 as Gate
import qualify_music_c108_prepub_continuation_1225 as Continuation

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]

WATCH=r'''
local final={active=false,entries={},NMIs={},CHR={},upper=nil}
emu.addMemoryCallback(guarded(function(a,v)final.upper=v end),emu.callbackType.write,0x5130)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesPrgRom and p.address//8192==108 then
  local s=emu.getState()
  if emu.read(0x771,emu.memType.nesDebug)==0 and emu.read(0x7307,emu.memType.nesDebug)==2 then
   final.active=true
   final.entries[#final.entries+1]={PC=a,frame=frame,cycle=s['cpu.cycleCount'],SP=s['cpu.sp'],upper=final.upper}
   qm.final_music_probe=final
  end
 end
end),emu.callbackType.exec,$PUBLISH)
emu.addMemoryCallback(guarded(function(a)
 if final.active then
  local s=emu.getState()
  final.NMIs[#final.NMIs+1]={frame=frame,cycle=s['cpu.cycleCount'],SP=s['cpu.sp'],upper=final.upper}
  assert(#final.NMIs<=4,'bounded final music NMIs')
 end
end),emu.callbackType.exec,0xe33c)
emu.addMemoryCallback(guarded(function(a,v)
 if final.active then
  assert(#final.CHR<64,'bounded final CHR publication')
  final.CHR[#final.CHR+1]={address=a,value=v,upper=final.upper,frame=frame}
 end
end),emu.callbackType.write,0x5120,0x512b)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if final.active and p and p.memType==emu.memType.nesPrgRom and p.address//8192==108 then
  local s=emu.getState();final.exit_frame=frame;final.exit_cycle=s['cpu.cycleCount'];final.active=false
 end
end),emu.callbackType.exec,$EXIT)
'''


def reviewed(raw):
    args=argparse.Namespace(output=ROOT/'build/menu-nmi-copy-publish-1215',root_reviewed_sha=Gate.CHILD)
    original,image,p,facade,binding=Gate.reviewed(args);assert original==raw
    proof=json.loads((args.output/'receipt.json').read_bytes())
    for stage in('start10','start11'):
        periodic=proof[Gate.PREFIX+stage]
        assert periodic['passed']and periodic['strict_Load_return_passed']
        assert periodic['source_SHA256']==H(Path(Gate.__file__).read_bytes())
        key=Continuation.KEY+'_'+stage;q=proof[key]
        assert q['passed']and q['complete_original_Main_and_first_release_exact_against_both_controls']
        assert q['source_SHA256']==H(Path(Continuation.__file__).read_bytes())
        binding[key]=H(Gate.O.COMPACT(q))
    records,_=Gate.C.F.B.local_records(raw,p)
    assert Gate.C.F.B.apply(image,records,True)==raw
    return image,p,binding


def script(raw,row,obj,score,extra_idle):
    text=Base.script(raw,row,obj,score)
    if 'MusicPublishWait'in obj['symbols']:
        marker='local lifeArmed,lifeSeen,lifeNmi';assert text.count(marker)==1
        z=obj['symbols'];watch=WATCH.replace('$PUBLISH',str(z['MusicPublishWait'])).replace('$EXIT',str(z['MusicExit']))
        text=text.replace(marker,watch+'\n'+marker,1)
    if extra_idle:
        marker='qm.confirm_frame=frame';assert text.count(marker)==1
        text=text.replace(marker,'for musicIdle=1,'+str(extra_idle)+' do coroutine.yield() end\n '+marker,1)
    return text


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Base.PIN
    image,p,binding=reviewed(raw)
    target=C.T.B.SHARED/'candidate.nes';controller=C.T.B.SHARED/'controller.lua';idle=controller.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    roster=C.T.Q.R.PREV.roster(raw);path=a.output/'receipt.json'
    report=json.loads(path.read_bytes())if path.exists()else dict(rows=[],timing_trials=[],
        setup_failures=[dict(error='Initial adapter unpacked four values from the five-value source gate. Failed before Mesen or shared candidate mutation; corrected to retain the unused facade.')])
    assert not any(x['extra_idle']==a.extra_idle for x in report['timing_trials'])
    report.update(source_SHA256=H(Path(__file__).read_bytes()),base_source_SHA256=H(Path(Base.__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_gates=binding,
        scope='Private native diagnostic. Original controller inputs and optional idle frames; no emulated RAM writes, installation or stored images. Normal-producer histories and broader qualification remain separate.')
    def save():
        t=path.with_suffix('.tmp');t.write_text(json.dumps(report,separators=(',',':'))+'\n');t.replace(path)
    save()
    try:
        for name,score in(('JAY MCCRAY',10),('STEVE HERMANN',11)):
            pair=[]
            for kind,payload,obj in(('AEC2',raw,p['parent']['before']),('private',image,p['obj'])):
                target.write_bytes(payload);controller.write_text(script(payload,roster[name],obj,score,a.extra_idle),encoding='utf-8')
                r=C.T.B.Native.run(controller,target,a.output/'capture',H(payload),180)
                assert r['passed']and len(r['images'])==2
                q=r['receipt']['qm'];w=q['music_probe'];assert w['done']and w['rendered_reads']==0
                assert C.name_glyphs(q['menu_name_tiles'])==C.name_glyphs(q['lives']['top_name_row'][:18])
                assert C.stage_display_contract(name,roster[name],q['menu_name_tiles'],q['stage_top_name_row'],q['stage_hud_values'])['passed']
                if kind=='private':
                    f=q['final_music_probe'];assert len(f['entries'])==1 and not f['active']and f['NMIs']and f['CHR']
                row=dict(name=name,kind=kind,extra_idle=a.extra_idle,ROM_SHA256=H(payload),qm=q,
                    image_SHA256=[H(base64.b64decode(x['base64']))for x in r['images']],
                    script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
                    other_processes_untouched=r['other_processes_untouched'])
                report['rows'].append(row);pair.append(row);save()
                print('PREPUB_NATIVE',a.extra_idle,name,kind,'music_frames',w['exit_frame']-w['enter_frame'],
                    'missed',w['input_free_full_frames'],'stage',q['first_stage_frame'],flush=True)
            assert pair[0]['image_SHA256']==pair[1]['image_SHA256'],('Images differ',a.extra_idle,name)
        report['timing_trials'].append(dict(extra_idle=a.extra_idle,completed=True))
        report['diagnostic_completed']=True;save()
    except BaseException as error:
        report['failure']=repr(error);save();raise
    finally:
        controller.write_bytes(idle);target.write_bytes(raw)
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--extra-idle',type=int,default=0)
    a=p.parse_args();assert 0<=a.extra_idle<=30;main(a)
