"""Close the separately imported menu CPU alias without rerunning Main.

The existing finite Census creates each of32 native slot factories, traverses
their compiled Select cycles and executes both Start and A confirmations.
This supplements the frozen101 roster proof; it does not alter that receipt.
No navigation, gameplay, ROM or receipt file is produced by this module.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_callback_joint_1130 as Joint

ROOT=Path(__file__).resolve().parents[2]


def qualify(raw):
    assert Joint.H(raw)==Joint.C.PARENT
    image=Joint.C.compose(raw)
    driver=Joint.P.O.UI
    census=Joint.P.Current.Cadence.Previous.Census
    assert census.I.UI is driver
    assert driver.F.NesMPU is Joint.Strict.ORIGINAL_MPU
    collect=Joint.P.Current.Cadence.Previous.roster.__wrapped__
    calls=Counter()
    buttons=Counter()
    original=driver.F.invoke
    records=[]

    def watched(memory,name,*args,**kwargs):
        calls[name]+=1
        button=None
        if name=='CrossoverMenuInput':
            button=Joint.N.get(memory,'SavedJoypad1Bits')
            buttons[button]+=1
        answer=original(memory,name,*args,**kwargs)
        records.append((name,button,tuple(answer[key]for key in ('A','X','Y','P'))))
        return answer

    results=[]
    returned=[]
    per_image=[]
    with Joint.strict_context(),patch.object(driver.F,'invoke',watched):
        assert driver.F.NesMPU is Joint.Strict.Strict
        for label,code in (('parent',raw),('candidate',image)):
            calls.clear();buttons.clear();records.clear()
            result=collect(code)
            assert len(result)==101
            assert buttons[16]>=101 and buttons[128]>=101
            results.append(result)
            returned.append(list(records))
            per_image.append(dict(label=label,ROM_SHA256=Joint.H(code),names=len(result),
                actual_F_invoke_calls=dict(calls),actual_menu_buttons=dict(buttons),
                F_invoke_returns=len(records)))
            print('MENU_ALIAS_IMAGE '+json.dumps(per_image[-1],separators=(',',':')),flush=True)
    assert results[0]==results[1],'Exact current names/slots/Select/confirmation semantics'
    assert returned[0]==returned[1],'Actual menu public AXYP and call/input sequence'
    return dict(passed=True,parent_SHA256=Joint.H(raw),candidate_SHA256=Joint.H(image),
        source_CPU_only=True,Mesen=False,files_written=0,ROM_copies=0,
        distinct_names=101,images=2,per_image=per_image,
        total_Start_A_confirmations=sum(row['actual_menu_buttons'].get(16,0)+
            row['actual_menu_buttons'].get(128,0)for row in per_image),
        names=list(results[0]),actual_menu_public_AXYP_call_and_input_sequence_exact=True,
        alias='audit_bub_menu_frontend_1102_v1.NesMPU used by F.invoke / UI.key',
        strict_pre_step_unknown_and_KIL_trap=True,base_CPU_or_frozen_files_modified=False,
        frozen_joint_checker_SHA256=Joint.H(Path(Joint.__file__).read_bytes()),
        bindings={path.relative_to(ROOT).as_posix():Joint.H(path.read_bytes())for path in
            (Path(__file__).resolve(),Path(Joint.__file__).resolve(),
             Path(Joint.Strict.__file__).resolve(),Path(driver.__file__).resolve(),
             Path(driver.F.__file__).resolve(),Path(census.__file__).resolve(),
             ROOT/'docs/qa/roster-strict-main-source-1130.json')},
        limits='This uses the existing finite Census direct-slot factory, Select and Start/A paths. It does not repeat101 Main profiles or claim all101 controller-navigation paths are newly guarded. The joint Main proof separately guards real menu navigation for its30 cohorts. The frozen roster receipt remains unchanged.',
        scope='Explicit imported-menu CPU alias supplement, source model only; no native timing or full1-1 claim.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=Joint.C.ROM)
    args=parser.parse_args()
    result=qualify(args.parent.read_bytes())
    print('CALLBACK_MENU_ALIAS_AGGREGATE '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
