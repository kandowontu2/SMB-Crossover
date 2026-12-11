"""Seal the one source aggregate and retain the real rejected V-flag witness.

Reconstructs the old c41c attempt in memory and reproduces its differing V.
Does not rerun/rename the positive proof, change bound source, or write a ROM.
"""
import argparse
import json
from pathlib import Path

import check_mario_native_music_1211 as Check
import compose_mario_native_music_1211 as C
import prepare_mario_native_music_native_1211 as Native


def rejected_v(raw):
    p=C.program();source=p['source']
    source=C.one(source,' lda #<GuestAudioBegin',
                 ' sta SafecallA_SMC+1\n lda #<GuestAudioBegin')
    source=C.one(source,
        ' php\n lda GamePauseStatus\n and #1\n asl a\n adc #3\n sta RdaZpState\n plp',
        ' lda GamePauseStatus\n and #1\n asl a\n adc #3\n sta RdaZpState')
    source=C.one(source,'\n.byte $ea ; one source-funded unused byte\n','\n')
    rejected=C.assemble(source,{'AUDIO':(C.START,C.END-C.START)})
    code=rejected['images']['AUDIO'];assert len(code)==C.END-C.START
    at=C.off(C.START);image=raw[:at]+code+raw[at+len(code):]
    assert C.H(image)=='c41c3752320d5929a9de88fbee00cd5f5640047cc29aca51f16b2540df194838'
    k=p['constants']
    fields={k['RdMissileMode']:17,k['RdGear']:41,k['RdVY']:199,k['RdBeamSfx']:73,
            k['GamePauseStatus']:0,k['AreaType']:0,k['WorldNumber']:0,
            k['RdsTheme']:4,k['AreaMusicQueue']:1,k['RdsNeedTheme']:0x91}
    old=Check.flat_call(Check.Flat(raw),p['old_symbols']['CommitContext'],fields,0x71)
    bad=Check.flat_call(Check.Flat(image),rejected['symbols']['CommitContext'],fields,0x71)
    assert (old.a,old.sp)==(bad.a,bad.sp) and old.p^bad.p==0x40
    return dict(rejected=True,candidate_SHA256=C.H(image),
                exact_rejected_assembly_SHA256=C.H(source.encode()),
                exact_rejected_407B_code=code.hex(),
                fixture=dict(incoming_P=0x71,area=0,world=0,cached_theme=4,pause=0,area_queue=1),
                original_A_P_SP=[old.a,old.p,old.sp],rejected_A_P_SP=[bad.a,bad.p,bad.sp],
                differing_flag='V',fixed_by='PHP/PLP around private pause arithmetic; no V exclusion or output normalization',
                old_584_cue_NMI_pairs_not_relabelled_as_final_component=True,
                ROM_files=0,Mesen=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--proof',type=Path,required=True);args=ap.parse_args()
    assert args.proof.resolve().is_relative_to((C.ROOT/'build/music-roster-1211').resolve())
    q=json.loads(args.proof.read_bytes())
    assert q['passed'] and q['stage']=='all' and q['candidate_SHA256']==C.CANDIDATE
    for path,digest in q['bindings'].items():assert C.H(Path(path).read_bytes())==digest,path
    assert q['primitive']['fallback_pairs']==12288 and q['primitive']['context_pairs']==32768
    assert q['cues']['total_pairs']==584
    assert {r['name'] for r in q['foreign']['rows']}=={'MARIO','SMB3 BOWSER','ROGUE DAWN','SONIC','DONKEY KONG'}
    raw=C.load_parent();q['rejected_V_flag_stage']=rejected_v(raw)
    q['native_adapter']=dict(path=Path(Native.__file__).relative_to(C.ROOT).as_posix(),
                            SHA256=C.H(Path(Native.__file__).read_bytes()),
                            native_launch_owner='root',Mesen_launched=False)
    q['scope']=('Exact old407B source reconstruction and final bb5e memory component; '
        'Mini/SMB1Bowser all12 music roles and all24 single SFX bits plus pause/resume/silence through584 fullNMI oracle pairs; '
        'five foreign identities60 fullNMI pairs after separate cold constructions. '
        'Context AP/SP/writes exact32768cases, X/Y dead at the registered continuation; wholeNMI restores all33SMC literal. '
        'No source IRQ-cut sweep, full tune, earned item, native waveform or fullstage claim.')
    q['sealed']=True;q['sealer_SHA256']=C.H(Path(__file__).read_bytes())
    args.proof.write_text(json.dumps(q,separators=(',',':'))+'\n',encoding='utf-8')
    print('MARIO_MUSIC_SOURCE_SEALED '+json.dumps(dict(passed=True,SHA256=C.H(args.proof.read_bytes()),
          bytes=args.proof.stat().st_size,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
          composer_SHA256=C.H(Path(C.__file__).read_bytes()),checker_SHA256=C.H(Path(Check.__file__).read_bytes()),
          adapter_SHA256=q['native_adapter']['SHA256'],rejected_stage_retained=True),separators=(',',':')),flush=True)


if __name__=='__main__':main()
