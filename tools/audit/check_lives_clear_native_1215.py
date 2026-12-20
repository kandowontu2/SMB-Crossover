"""Measure actual shared clear calls and frames on either side of the card."""
import json,sys
import study_lives_clear_1215 as C
import profile_lives_exit_native_1215 as Trace

def run(names):
    T=Trace.T
    raw=T.B.ROM.read_bytes()
    assert raw[C.AT:C.AT+36]==C.OLD
    candidate=C.compose(raw)
    path=Trace.ROOT/'build/global-lag-1214/dispatch.json'
    ledger=json.loads(path.read_bytes())
    results=ledger.setdefault('lives_clear_native_1215',{})
    script=T.B.SHARED/'controller.lua'
    target=T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        for name in names:
            pair=[]
            for rom in (raw,candidate):
                row=T.Q.R.PREV.roster(rom)[name]
                lua=Trace.Lives.controller(rom,row,transition=True,settled=True)
                screenshot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
                assert lua.count(screenshot)==2
                lua=lua.replace(screenshot,'-- no captures')
                marker='q.frames=q.frames+1;if not controllerRead then'
                assert lua.count(marker)==1
                script.write_text(lua,encoding='utf8')
                target.write_bytes(rom)
                outcome=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(rom),180)
                assert outcome['passed'] and not outcome['images']
                q=outcome['receipt']['qm']
                sample=dict(rom=T.H(rom),script=outcome['script_SHA256'],emulator=outcome['emulator_SHA256'],
                    frames=q['confirm_to_lives_frames'],hold=q['lives_to_stage_frames'],
                    phases=q['controller_frame_phases'],stage=q['stage_Main_costs'])
                pair.append(sample)
                print(name,T.H(rom)[:8],sample['frames'],sample['phases']['before_lives'],flush=True)
            results.setdefault(T.H(candidate),{})[name]=pair
            path.write_text(json.dumps(ledger))
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)

if __name__=='__main__':
    run(sys.argv[1:])
