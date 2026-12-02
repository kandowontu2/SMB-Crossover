"""Root-only natural-opening adapter for source-qualified shared candidates.

Keeps the established menu inputs, Main/cadence/map/stack/life/cheat guards.
Natural mode removes only the six-slot emptiness assertion and records native
enemy flags. Getsu's legal slot5/Select4/Start path needs phase-specific exact
identity: menu raw5/Active3/Variant4 becomes gameplay raw42/Active0/Variant4.
The frozen generic fixture incorrectly reused its menu identity after Start.
No game state, terrain, sprite, position or readiness byte is written.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import run_shared_source_candidate_1202 as Generic
import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
import check_shared_callback_joint_1130 as J

H=lambda data:sha256(data).hexdigest()
EMPTY=" for i=0,5 do assert(r(0x10+i)==0,'Enemy entered empty profile')end\n"
GETSU=bytes.fromhex('0848e005d00cade75fc904d005a92a8d026068284c6fb4')
ENEMIES=r'''
local enemyProfile={entry_samples=0,return_samples=0,enemy_present_entries=0,enemy_present_returns=0,max_active=0,flags={},slots={0,0,0,0,0,0}}
local function enemySample(site)
 local actors={};local camera=r(0x71f)+256*r(0x71d)
 for i=0,5 do
  local flag=r(0x10+i)
  if flag~=0 then
   local world=r(0x76+i)+256*r(0x5d+i)
   actors[#actors+1]={slot=i,flag=flag,id=r(0x17+i),state=r(0x1f+i),world_x=world,screen_x=world-camera,y=r(0xbe+i)}
   local key=tostring(flag);enemyProfile.flags[key]=(enemyProfile.flags[key]or 0)+1
   enemyProfile.slots[i+1]=enemyProfile.slots[i+1]+1
  end
 end
 local key=site..'_samples';enemyProfile[key]=enemyProfile[key]+1
 enemyProfile.max_active=math.max(enemyProfile.max_active,#actors)
 if #actors>0 then
  local present='enemy_present_'..(site=='entry'and'entries'or'returns')
  enemyProfile[present]=enemyProfile[present]+1
  local sample={site=site,frame=frame,ticks=ticks,x=x(),camera=camera,actors=actors}
  if not enemyProfile.first then enemyProfile.first=sample end
  enemyProfile.last=sample
 end
end
'''


def getsu_contract(raw,row):
    assert(row['name'],row['slot'],row['cycle'],row['raw'])==('GETSU FUMA',5,4,5)
    assert row['variants']['Cv3Variant']==4 and row['variants']['Cv3ActiveVariant']==3
    at=16+29*8192+(0xB97C&8191)
    assert raw[at:at+len(GETSU)]==GETSU
    return dict(menu_raw=5,gameplay_raw=42,menu_Active=3,gameplay_Active=0,Cv3Variant=4,
        source_entry=[0x9D,0xB97C],source_store=[0x9D,0xB98B],source_bytes=GETSU.hex())


def controller(reference,row,digest,*,empty_profile=False):
    original=Compare.Cadence.controller(reference,row)
    text=original
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new,1)
    once(Current.Cadence.Previous.Timing.PIN,digest)
    if not empty_profile:once(EMPTY,'')
    once('local function finish(ok,why)',ENEMIES+'\nlocal function finish(ok,why)')
    once('if observe then empty()end',"if observe then empty();enemySample('entry')end")
    once("assert(active(),'Profile left ordinary gameplay');empty()",
         "assert(active(),'Profile left ordinary gameplay');empty();enemySample('return')")
    kind='empty-opening'if empty_profile else'natural-opening'
    once('phases=phases,terminal=state(),',
         f"phases=phases,terminal=state(),profile_kind='{kind}',empty_only="+('true'if empty_profile else'false')+",native_enemy_population=enemyProfile,")
    text=text.replace('Natural roster empty',f'Natural roster {kind}')
    text=text.replace('naturally zero enemies','native actor population retained'+(' (zero slots asserted)'if empty_profile else''))
    if row['name']=='GETSU FUMA':
        getsu_contract(reference,row)
        once(" assert(r(0x6002)==C.raw,'Native selected character owner')",
             " local expectedOwner=menuDone and 42 or 5\n assert(r(0x6002)==expectedOwner,'Exact Getsu menu5/gameplay42 owner')")
        once(" for _,v in ipairs(C.checks)do assert(r(v.address)==v.value,'Native selected alternate')end",
             " for _,v in ipairs(C.checks)do local expected=v.value\n  if menuDone and v.address==0x5eaf then expected=0 end\n  assert(r(v.address)==expected,'Exact Getsu menu/gameplay alternate')end")
    assert text.count('assert(')==original.count('assert(')-(0 if empty_profile else 1)
    assert EMPTY not in text if not empty_profile else EMPTY in text
    Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def source_probe(raw):
    """Strict actual Select/Start transition; no Main-grid or emulator run."""
    rows=Current.Cadence.Previous.roster(raw);row=rows['GETSU FUMA']
    fields=('SelectedCharacter','Cv3Variant','Cv3ActiveVariant','Cv3PickupVariant')
    with J.strict_context():
        with patch.object(J.N,'Bus',J.W.ControllerBus):
            m=J.P.O.UI.seed(dict(J.W.Symbols.bundle(),raw=raw),0)
        for button in[1]*5:J.P.O.UI.key(m,button)
        for _ in range(4):J.P.O.UI.key(m,32)
        assert J.P.O.UI.menu_name(m)[0]=='GETSU FUMA'
        before={name:J.N.get(m,name)for name in fields};events=[];step=J.Strict.Strict.step
        def watch(c):
            old=(c.memory[0x6002],c.memory[0x5EAF]);point=J.Strict.point(c)
            if point==(0x9D,0xB97C):events.append(dict(kind='actual Start normalization entry',tag=point[0],PC=point[1],X=c.x))
            result=step(c);new=(c.memory[0x6002],c.memory[0x5EAF])
            if old!=new:events.append(dict(kind='identity write',tag=point[0],PC=point[1],old=old,new=new))
            return result
        with patch.object(J.Strict.Strict,'step',watch):J.P.O.UI.key(m,16)
        after={name:J.N.get(m,name)for name in fields}
    assert before==dict(SelectedCharacter=5,Cv3Variant=4,Cv3ActiveVariant=3,Cv3PickupVariant=0)
    assert after==dict(SelectedCharacter=42,Cv3Variant=4,Cv3ActiveVariant=0,Cv3PickupVariant=0)
    assert any(e['kind']=='identity write'and(e['tag'],e['PC'])==(0x9D,0xB98B)for e in events)
    return dict(passed=True,ROM=H(raw),legal_inputs=dict(Right_taps=5,Select_taps=4,Start=True),
        before=before,after=after,actual_instructions=events,contract=getsu_contract(raw,row),
        strict_imported_UI_unknown_KIL_guard=True,no_RAM_override=True,no_Mesen=True)


def validate(raw,image,names):
    rows=Current.Cadence.Previous.roster(raw)
    assert all(name in rows for name in names),('Canonical roster names required',[n for n in names if n not in rows])
    reference=Current.current_observer_image(raw);compiled=[]
    for code in(raw,image):
        for name in names:
            for empty in(False,True):
                text=controller(reference,rows[name],H(code),empty_profile=empty)
                compiled.append(dict(name=name,ROM=H(code),empty=empty,script_SHA256=H(text.encode())))
    return dict(passed=True,controllers=len(compiled),compiled=compiled,
        canonical_rows=[{k:rows[name][k]for k in('name','slot','cycle','raw','variants')}for name in names],
        Getsu=source_probe(raw),ROM_copies=0,emulator_runs=0,files_written=0,
        source_SHA256=H(Path(__file__).read_bytes()))


def native(raw,image,names,*,downloads=False,empty_profile=False):
    base=Current.Cadence.Previous;timing=base.Timing;work=timing.SHARED
    target,script=work/'candidate.nes',work/'controller.lua'
    assert set(work.iterdir())=={target,script}and target.read_bytes()==raw
    guard=base.check(timing.ROM)
    assert guard['ROM_sha256']==H(raw)and not guard['matching_patch_files']
    base.require_free_workspace(timing.R,timing.ROM,allow_interactive=True)
    rows=base.roster(raw)
    assert all(name in rows for name in names),[n for n in names if n not in rows]
    reference=Current.current_observer_image(raw);original=script.read_bytes()
    try:
        for name in names:
            launches=(('Downloads',raw,timing.ROM),)if downloads else(('baseline',raw,timing.ROM),('trial',image,target))
            for label,code,path in launches:
                if path==target:target.write_bytes(code)
                digest=H(code);assert base.check(path)['ROM_sha256']==digest
                text=controller(reference,rows[name],digest,empty_profile=empty_profile)
                script.write_bytes(text.encode())
                result=base.run(script,path,work/'capture',digest,100,long_no_capture=True)
                assert not result['images']and result['outputs_written']==0
                data=result['receipt'];keys=('passed','reason','character','profile_kind','empty_only',
                    'native_enemy_population','phases','terminal','measured_Main','inclusive_video_frames',
                    'Main_return_histogram','native_lag_NMI','inclusive_Main_costs','no_controller_read_frames')
                record={key:data[key]for key in keys if key in data}
                record.update(version=label,ROM=digest,receipt_SHA256=result['receipt_SHA256'],
                    script_SHA256=result['script_SHA256'],adapter_SHA256=H(Path(__file__).read_bytes()))
                print('NATURAL OPENING '+json.dumps(record,separators=(',',':')),flush=True)
                assert result['passed'],data['reason']
    finally:
        target.write_bytes(raw);script.write_bytes(original)
        assert target.read_bytes()==timing.ROM.read_bytes()==raw and base.check(timing.ROM)==guard
        assert set(work.iterdir())=={target,script}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--component',required=True);p.add_argument('--proof',required=True,type=Path)
    p.add_argument('--downloads',action='store_true');p.add_argument('--check-only',action='store_true')
    p.add_argument('--empty',action='store_true',help='Keep zero-enemy assertion; useful for the Getsu identity regression')
    p.add_argument('characters',nargs='+',type=str.upper);args=p.parse_args()
    raw,image=Generic.prepare(args.component,args.proof,args.downloads)
    if args.check_only:print(json.dumps(validate(raw,image,args.characters),separators=(',',':')),flush=True)
    else:native(raw,image,args.characters,downloads=args.downloads,empty_profile=args.empty)


if __name__=='__main__':main()
