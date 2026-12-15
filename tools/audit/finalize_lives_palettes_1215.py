"""Compact authoritative gates for the separate Thomas/Rogue children."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_thomas_lives_palette_1215 as Thomas
import compose_thomas_lives_pose_1215 as Pose
import compose_lives_rogue_palette_1215 as Rogue
import compose_ready_ui_checkpoint_1215 as Full

H=lambda b:sha256(b).hexdigest()
TH_SHA='a749192675acd13ee5e980a47a53f312ffa8584e6d6976e837b32a27d3ddb103'
RG_SHA='74a3e231e2ee2ef81a8143d2e19248b06c5e0a0b3e191b470a0db017d0ce010a'


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert H(Path(Thomas.__file__).read_bytes())==TH_SHA and H(Path(Rogue.__file__).read_bytes())==RG_SHA
    raw=Thomas.Ready.Parent.P.ROM.read_bytes();pose=Pose.compose(Full.compose(raw));th=Thomas.compose(pose)
    funded=Rogue.Funding.compose(th);rg=Rogue.compose(funded)
    assert Thomas.inverse(th,H(pose))==pose and Rogue.inverse(rg,H(funded))==funded
    assert Rogue.Funding.inverse(Rogue.inverse(rg))==th
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    th_keys=('Thomas_late_lives_palette_qualification_1215','Thomas_late_lives_palette_API_1215','Thomas_late_lives_palette_ISR_1215','Thomas_late_lives_palette_warm_1215')
    rg_keys=('Rogue_late_lives_palette_publication_1215','Rogue_late_lives_palette_ISR_1215','Rogue_late_lives_palette_warm_1215','Rogue_late_lives_palette_ABI_1215')
    def gates(keys,image,source):
        result={}
        for key in keys:
            q=outer[key];assert q['passed']and q['candidate_SHA256']==H(image)and q['component_source_SHA256']==source,key
            result[key]=dict(passed=True,observed_qualifier_SHA256=q['source_SHA256'],names=list(q.get('rows',{})))
        return result
    th_gates=gates(th_keys,th,TH_SHA);rg_gates=gates(rg_keys,rg,RG_SHA)
    assert outer[th_keys[1]]['result']['cases']==448 and outer[th_keys[2]]['result']['counts']['IRQ']==404
    assert len(outer[rg_keys[0]]['rows'])==11 and len(outer[rg_keys[1]]['rows'])==8 and len(outer[rg_keys[2]]['rows'])==5
    abi=outer[rg_keys[3]]['result'];assert abi['nonzero_guard_cases']==192 and abi['ordinary_actual_DisplayTimeUp_cases']==192
    common=dict(passed=True,status='SOURCE_QUALIFIED_NATIVE_ROOT_INTEGRATION_REVIEW',source_only_finalizer=True,
        Mesen_invoked_here=False,ROM_files=0,installed=False,aggregate=str(path),root_native_gate='Root records actual final integrated image independently; do not infer a nightly installation from this source binding.')
    outer['Thomas_late_lives_palette_final_1215']=dict(common,composer='tools/audit/compose_thomas_lives_palette_1215.py',composer_SHA256=TH_SHA,
        parent_SHA256=H(pose),candidate_SHA256=H(th),gates=th_gates,cookie=th[Thomas.COOKIE:Thomas.COOKIE+16].hex(),
        code=dict(source_site=Thomas.SITE,bytes=18,new_space=0,new_RAM=0,new_CHR=0),
        behavior='Existing owning lateA1 uses original nativeSetupIntermediate, which forces0F universal black, retains27/30/0F body colors and restores BackgroundColorCtrl/PlayerStatus. DEC repays its task increment. NativeSetup argumentA is dead; existing status wrapper preservesAXYP and R0..R7 stay exact.',
        power_scope='Actual public API448 flags/messages/power cases, including native UI statuses0/1/2; original owningThColors is reached.',
        source_scope='Actual cold/menu/lives/first4stage, warm after32B+A,404 IRQ+404 busyNMI including all nested new calls. Pending5115/5116 shadow-before-MMIO writes converge after the original next instruction.',
        pose_dependency=dict(composer='compose_thomas_lives_pose_1215.py',menu_exact=True,lives_y=[89,127],WORLD_y=[80,87],intentional_BGM_y=[89,127]),
        inverse='Local exact inverse restores kernel18B and cookie4; all other owners and the separately qualified pose byte remain unchanged.')
    rows=outer[rg_keys[1]]['rows']
    outer['Rogue_late_lives_palette_final_1215']=dict(common,composer='tools/audit/compose_lives_rogue_palette_1215.py',composer_SHA256=RG_SHA,
        parent_SHA256=H(funded),candidate_SHA256=H(rg),gates=rg_gates,
        bytes={k:len(v)for k,v in Rogue.program()['images'].items()},
        actual_ISR=dict(IRQ=sum(v['counts']['IRQ']for v in rows.values()),busy_NMI=sum(v['counts']['NMI']for v in rows.values()),minimum_SP=min(v['minimum_SP']for v in rows.values())),
        behavior='Strict normal raw2/RdVariant1 appends the original owning palette after A1 and prior portrait work. Final0F/0C/00/36; Samus and all foreign presentations remain exact. R1 is explicitly saved in the66 Output frame, R0/Y in the private picture frame; typed post-A1 X0 is restored. No dead-scratch or new RAM loan.',
        packing='Exact15 hidden non-Y OAM offsets generated arithmetically; same descending order. Task6 LSR invalidation/onlysixA7 publication makes task7 bit7 test equivalent. Current MoveSprites overwrites unusedA before reading it. Native timer13cycle guard, TimeUp, skip/title/gameover and full public flags remain unchanged.',
        resources=dict(grants=['lives_proto_nested_1215','rogue_status_partial_1215','canonical9_lives_child_1215'],
            rogue_public_head='121:BC99..<BCB6 retained; original public144 row138 and complete7glyphA0 output remain live.',
            rogue_tail='121:BCB6..<BCD3 exactly29B',canonical_tail='66:A3B6..<A3BF uses7B+reserved2EA',
            active_canonical_body='66:A32C..<A3B6 literal',all_CHR_literal=True),
        inverse='Ready+RoguePartialFunding FIRST, this child SECOND. Inverse this child FIRST, restoringEA29 andEA9 before either parent inverse. Local idempotence and exact inverse passed.')
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('LIVES_PALETTE_FINAL_SOURCE_PASS',H(th),H(rg),flush=True)


if __name__=='__main__':main()
