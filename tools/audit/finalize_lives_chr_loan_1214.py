"""Bind the final relay proof to its explicitly qualified private helper."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_lives_chr_loan_1214 as C
import qualify_lives_menu_portraits_1214 as Q

H=lambda b:sha256(b).hexdigest()

def run(output):
    path=output/'receipt.json';allq=json.loads(path.read_bytes());raw=Q.I.ROM.read_bytes();image=C.compose(raw,grant=True)
    current=H(image);stage=allq['lives_chr_loan_pre_fast_stage_1214'];final=allq['lives_chr_loan_source_1214'];irq=allq['lives_portrait_warm_ISR_1214']
    assert stage['ROM_SHA256']==final['ROM_SHA256']==irq['ROM_SHA256']==H(raw)
    assert stage['candidate_SHA256']==C.PRE_FAST_SHA256
    assert final['candidate_SHA256']==irq['candidate_SHA256']==current
    assert final['public_timer_matrix']['passed']and final['public_timer_matrix']['cases']==7680
    p=C.program();old=C.PRE_FAST_LOCAL;new=p['local']
    assert old[4:17]==new[9:22]==bytes.fromhex('8d6c01a9be8d6d01a9ef4c5a01')
    assert new[:5]==C.OLD[:5]and new[5:9]==old[:4]and old[23:26]==new[23:26]and old[27:]==new[27:]
    assert old[26]==0x29 and new[26]==0x2e
    ancestor=bytearray(image);ancestor[C.off(3,C.LOCAL):C.off(3,C.LOCAL_END)]=old
    assert H(ancestor)==C.PRE_FAST_SHA256
    names=Q.NAMES;native_allowed={0,0x146,0x6de,0x162,0x16a,0x16c,0x16d,0x179}|set(range(0x147,0x153))|set(range(0x200,0x300))|set(range(0x4cd,0x4d4))|set(range(0x73e0,0x73ef))
    for name in names:
        row=stage['rows'][name];assert row['passed']and row['continuation']['passed']and row['continuation']['all_visible_stage_OAM_exact_updates']>0
        changed={r['address']for r in row['native_deltas']if r['address']<0x800 or 0x6000<=r['address']<0x8000}
        assert changed<=native_allowed,(name,changed-native_allowed)
        assert irq['rows'][name]['passed']and irq['rows'][name]['warm_active_music']
        assert final['cycles_and_consumers'][name]['passed']and final['cycles_and_consumers'][name]['actual_main_reads_before_rewrite_of_0162_016C_016D']==0
    assert all(final['rows'][n]['passed']for n in('MARIO','SONIC','BURNS'))
    assert C.inverse(image,H(raw),grant=True)==raw and C.compose(image,grant=True)==image
    result=dict(source_qualified=True,native_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=current,source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),grant_SHA256=H(C.P.GRANT.read_bytes()),
        allocations=dict(native3=[C.LOCAL,C.LOCAL_END],PRG111=[[C.ORIGIN,C.ORIGIN+len(p['image'])],[C.TAIL,C.TAIL+len(p['tail'])]]),
        predecessor=dict(SHA256=C.PRE_FAST_SHA256,all6_actual_menu_lives_stage=True,
            stage_scope='Original Main/NMI through first true gameplay and until first enemy or160 walk updates; full32palette,12CHR and every visible OAM cell match baseline.',
            lift='Only native32-byte relay changes: ResetScreenTimer executes the same relocated13-byte common sequence; WaitSprites keeps original5-byte nonzero fastpath. Private helper/mappings/data/CHR are byte-identical. Timer matrix and actual final warm ISR/caller controls qualify the changed relay.'),
        timer_ABI_cases=7680,foreign_actual_producers=['MARIO','SONIC','BURNS'],
        IRQ_injections=sum(irq['rows'][n]['counts']['IRQ']for n in names),
        busy_NMI_injections=sum(irq['rows'][n]['counts']['NMI']for n in names),minimum_SP=min(irq['rows'][n]['minimum_SP']for n in names),
        full15_X5_metadata_borrow_repaid=True,all6_actor_music_WRAM1_7_preserved=True,
        foreground={n:final['cycles_and_consumers'][n]for n in names},
        remaining_scope='Root native six-publisher pictures and real transition/respawn controls. Source warm UI arenas use32 real B+A updates then typed new-life controls; they are not a physical-death simulation. Hardware scroll and the28 baseline background-layout anomalies are a separate native investigation. No arbitrary corrupted tuple/old-savestate claim.')
    allq['lives_chr_loan_final_source_1214']=result
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    print(json.dumps({k:result[k]for k in('source_qualified','candidate_SHA256','timer_ABI_cases','IRQ_injections','busy_NMI_injections','minimum_SP')},separators=(',',':')))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);run(ap.parse_args().output)
