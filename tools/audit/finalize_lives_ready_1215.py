"""Bind the frozen Ready child to completed source and root-native receipts."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_lives_ready_1215 as C
import compose_ready_ui_checkpoint_1215 as Full
import study_lives_proto_name_funding_1215 as Funding
import qualify_lives_ready_1215 as Cold
import qualify_lives_ready_contracts_1215 as Contracts

H=lambda b:sha256(b).hexdigest()
NAMES=('MARIO','DONKEY KONG','GETSU FUMA','PRINCE PERSIA','THOMAS')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=C.Parent.P.ROM.read_bytes();parent=C.Names.compose(C.Parent.compose(raw,grant=True));image=C.compose(parent)
    assert H(Path(C.__file__).read_bytes())=='3287b30ac3f8a30840e76e72c70d3b877fcc6dbd0b348c4fbe149a297101c51f'
    assert C.inverse(image,H(parent))==parent and C.compose(image)==image and C.inverse(parent)==parent
    full=Full.compose(raw);assert Full.inverse(full)==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());source={}
    for key,names,script in(('Lives_ready_publication_1215',NAMES,Cold),('Lives_ready_ISR_1215',NAMES,Cold),
        ('Lives_ready_warm_1215',('GETSU FUMA','PRINCE PERSIA','DONKEY KONG','THOMAS','ROGUE DAWN'),Contracts),
        ('Lives_ready_call_contracts_1215',(),Contracts)):
        q=outer[key];assert q['passed']and q['candidate_SHA256']==H(image)and q['component_source_SHA256']==H(Path(C.__file__).read_bytes())
        assert q['source_SHA256']==H(Path(script.__file__).read_bytes()),('Current proof-source binding',key)
        assert all(q['rows'][n]['passed']for n in names)
        source[key]=dict(passed=True,source_SHA256=q['source_SHA256'],names=list(names))
    caller=outer['Lives_proto_name_callers_1215'];menus=outer['Lives_proto_name_menus_1215'];leaf=outer['Lives_proto_name_leaf_1215']
    assert caller['passed']and menus['passed']and len(caller['rows'])==len(menus['rows'])==101
    assert caller['source_SHA256']==menus['source_SHA256']==H(Path(Funding.__file__).read_bytes())
    assert caller['new_leaf']==menus['new_leaf']==leaf['new_leaf']==Funding.CODE.hex()and leaf['leaf']['cases']==32704
    root_path=Path('build/global-lag-1214/dispatch.json');root=json.loads(root_path.read_bytes());native={}
    for bucket,names in(('lives_native_settled',('MARIO','DONKEY KONG','THOMAS')),('lives_native_transitions',('GETSU FUMA','PRINCE PERSIA'))):
        for name in names:
            r=root[bucket][H(full)][name]['receipt'];assert r['passed']and r['ROM_SHA256']==H(full)and r['controller_only']and r['script_RAM_writes']==0
            native[name]=dict(passed=True,bucket=bucket,controller_only=True,script_RAM_writes=0,physical_frames=r['physical_frames'])
    respawn=root['lives_respawn_native_1215'][H(full)];r=respawn['receipt'];assert respawn['passed']and r['passed']and r['controller_only']and r['script_RAM_writes']==0
    counts=outer['Lives_ready_ISR_1215']['rows'];result=dict(passed=True,status='SOURCE_AND_ROOT_NATIVE_QUALIFIED_PRIVATE_INTEGRATION',
        source_only_finalizer=True,Mesen_invoked_here=False,ROM_files=0,installed=False,
        base_SHA256=H(raw),parent_SHA256=H(parent),component_candidate_SHA256=H(image),root_native_UI_candidate_SHA256=H(full),
        composer='tools/audit/compose_lives_ready_1215.py',composer_SHA256=H(Path(C.__file__).read_bytes()),
        source_results=source,compact_leaf=dict(bytes=16,all_public_cases=32704,actual_text_calls=1010,actual_menu_Select_identities=101,
            released84_alias_reads=0,canonical9_alias_reads=0,source_SHA256=H(Path(Funding.__file__).read_bytes()),additional9_grant_not_assumed=True),
        actual_ISR=dict(IRQ=sum(r['counts']['IRQ']for r in counts.values()),busy_NMI=sum(r['counts']['NMI']for r in counts.values()),minimum_SP=min(r['minimum_SP']for r in counts.values())),
        root_native=dict(path=str(root_path),rows=native,controller_only_respawn=dict(passed=True,receipt_SHA256=respawn['receipt_SHA256'],lives=r['lives'],stages=r['stages'])),
        closed_contracts=['Global task6 marker invalidation dominates six-only A7 publication and task7 retirement; no actor callbacks run during the lives hold.',
            'Only actual mode1 life task6 reaches the pending task7/Flag1/Timer0 state. TimeUp, skipped lives, title and game-over retain their original paths.',
            'QueueHEAD04AF and Reload0146 zero only after the first actual normalNMI has published CHR/OAM/text; catch-up Main cannot release early.',
            'Current raw0 busyNMI may run native BankSwitchCHR; guest busyNMI keeps hardwareCHR. All cuts preserve partial OAM/text and the actual IRQ/SMC/stack loans.',
            'Native nonzero timer guard remains13cycles. Original public AXYP and C/V/D/I are restored by PLP thenLDA0.',
            'Warm UI calls and first4 stage updates preserve all actor/music WRAM1–7, OAM/VRAM/CHR/maps.'],
        behavior=dict(ready='Keep lives blank through first complete normalNMI; release in Main only after queue/CHR ready, then start original hold timer without advancing task.',
            DK='Existing76:BCA3/Y51 palette-only writer changes lives P0 to30,36,06 hex; no body redraw or CHR loan.',
            remaining='Rogue palette and Thomas black backdrop are separate pending repairs; Thomas one-byte UI-origin candidate is separately qualified. Cold actor loading/exiting delay is root-owned work.'),
        resource_scope=dict(existing_lives_PRG111=[['BE1A','BEFA'],['BFBA','BFFA']],compact_Proto16_and_owned84=['A2C8','A32C'],
            canonical_body_A32C_A3BF_literal=True,all_CHR_literal=True,other_owners_literal=True),
        composition='Apply after CanonicalNames+qualifiedSix; inverse Ready FIRST. Full root UI wrapper is compose_ready_ui_checkpoint_1215. No install/public delivery is claimed.')
    outer['Lives_ready_final_1215']=result;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('LIVES_READY_FINAL',result['status'],H(image),H(full),flush=True)


if __name__=='__main__':main()
