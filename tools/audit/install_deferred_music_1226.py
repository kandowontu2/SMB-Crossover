"""Install only the exact source/native-qualified on-demand candidate.

The single Downloads filename is replaced directly. Rollback bytes stay in
memory; no ROM backup, release asset or tester upload is created here.
"""
from pathlib import Path
import json
import compose_deferred_music_1226 as C
import qualify_deferred_music_native_1226 as N
import qualify_deferred_observed_native_1226 as Observed
import nightly_patch_guard_v1 as Guard


def install():
    B=N.Lives.T.B
    old=B.ROM.read_bytes()
    assert C.H(old)==C.PARENT,'Install only over the pinned Downloads parent'
    image,meta,records=C.build(old)
    candidate=C.H(image)
    assert C.inverse(image,records)==old
    qa=Path(__file__).resolve().parents[2]/'docs/qa'
    qualified=json.loads((qa/'deferred-music-final-qualification-1226.json').read_bytes())
    assert qualified['passed'] and qualified['candidate_SHA256']==candidate
    assert qualified['parent_SHA256']==C.PARENT
    assert qualified['source_files']==meta['source_files'],'Source changed after qualification'
    evidence=qualified['evidence']
    assert evidence and all(C.H((qa/name).read_bytes())==digest for name,digest in evidence.items())
    for gate in ('first_consumers','public_interrupts','generic_music_native',
                 'owner_music_native','game_entry_native','jukebox_native','menu_IRQ_native'):
        assert qualified['gates'][gate] is True,gate
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert target.read_bytes()==old and script.read_bytes().startswith(b'-- Shared Mesen queue idle.')
    composition=C.receipt(meta,records)
    composition.update(source_only=False,native_qualified=True,qualified_for_delivery=True,
        installed=False,evidence=evidence,scope=qualified['scope'],pending=None)
    C.JOURNAL.write_text(json.dumps(composition,separators=(',',':'))+'\n')
    report=dict(passed=False,candidate_SHA256=candidate,parent_SHA256=C.PARENT,
        before_patch_guard=Guard.check(B.ROM),evidence=evidence,
        on_demand_boot_included=True,simultaneous_two_players_included=False,
        ROM_backups_created=False,release_assets_created=False,
        tester_upload='User deferred manual update; Drive plugin unavailable')
    try:
        B.ROM.write_bytes(image)
        target.write_bytes(image)
        assert B.ROM.read_bytes()==target.read_bytes()==image
        report['after_patch_guard']=Guard.check(B.ROM)
        cases=[dict(hero=8,kind=0,cue=0,owner_bit=2),
               dict(hero=42,kind=0,cue=0,owner_bit=1),
               dict(hero=47,kind=1,cue=0,owner_bit=2),
               dict(hero=1,kind=0,cue=0)]
        sound=Observed.verify(image,cases,downloads=True,
            receipt_name='deferred-music-installed-sound-native-1226.json')
        assert sound['passed']
        game=N.verify_game(image,names=('SUNNY','ZELDA II LINK','MADELINE'),
            downloads=True,roster_source=old,
            receipt_name='deferred-music-installed-game-native-1226.json')
        assert game['passed']
        report['installed_evidence']={name:C.H((qa/name).read_bytes()) for name in (
            'deferred-music-installed-sound-native-1226.json',
            'deferred-music-installed-game-native-1226.json')}
        report['final_patch_guard']=Guard.check(B.ROM)
        assert target.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes().startswith(b'-- Shared Mesen queue idle.')
        composition['installed']=True
        C.JOURNAL.write_text(json.dumps(composition,separators=(',',':'))+'\n')
        report['passed']=True
    except BaseException as error:
        B.ROM.write_bytes(old)
        target.write_bytes(old)
        report.update(rolled_back=True,error=str(error))
        raise
    finally:
        (qa/'deferred-music-delivery-1226.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('DEFERRED_MUSIC_DELIVERED',candidate,flush=True)
    return report


if __name__=='__main__':
    install()
