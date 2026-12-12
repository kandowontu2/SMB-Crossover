"""Source-backed final playlist→06f→4fa recovery, without ROM files."""
from pathlib import Path
import json
import traceback
import recover_sunny_events_three_parent_1212 as Sunny
import compose_music_playlist_followup_1212 as C

ROOT,H,ROM=Sunny.ROOT,Sunny.H,Sunny.ROM
PARENT=Sunny.PARENT
CURRENT='efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7'
JOURNAL=ROOT/'docs/qa/chip-varied-journal-1212.json'
JOURNAL_SHA='ef70ea8ada6fa5288aea173ef2c4181e7c946ba7474a7bed7e8ef1264a9964c8'
OUT=ROOT/'build/music-playlist-parent-recovery-1212/receipt.json'


def recover(image):
    image=bytes(image)
    if H(image)==PARENT:return image
    assert H(image)==CURRENT,('Expected exact final playlist or06f',H(image))
    blob=JOURNAL.read_bytes();assert H(blob)==JOURNAL_SHA
    journal=json.loads(blob);assert journal['passed']and journal['parent_SHA256']==PARENT and journal['diff_runs']==11
    raw=bytearray(image)
    for row in journal['rows']:
        at=row['offset'];before,after=bytes.fromhex(row['before_hex']),bytes.fromhex(row['after_hex'])
        assert len(before)==len(after)and raw[at:at+len(after)]==after
        raw[at:at+len(before)]=before
    old=Sunny.old_constructor();at=Sunny.Prior.off(62,0xa154);raw[at:at+len(old)]=old
    asset=(ROOT/'chr/characters/celeste-mario.chr').read_bytes();assert len(asset)==16384
    start=1048592+743*1024;raw[start:start+13312]=asset[3072:]
    archive=Sunny.old_archive();raw[start:start+len(archive)]=archive
    result=bytes(raw);assert H(result)==PARENT,('Recovered final parent mismatch',H(result))
    return result


def parent():return recover(ROM.read_bytes())
source_parent=Sunny.source_parent


def replay(image):
    image=bytes(image);assert H(image)==CURRENT;raw=recover(image);C.program.cache_clear()
    with source_parent(raw)as stats:
        assert C.compose(raw)==image and C.inverse(image)==raw
        assert C.compose(C.inverse(image))==image
    assert H(Sunny.Prior.recover(raw))==Sunny.Prior.PARENT
    return raw,stats


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Downloads_writes=0,frozen_edits=0)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        installed=ROM.read_bytes()
        if H(installed)==PARENT:image=C.compose(installed);scope='Pre-install06f, final candidate built in memory'
        else:image=installed;scope='Installed exact final playlist'
        assert H(image)==CURRENT
        raw,stats=replay(image);assert recover(raw)==raw
        bad=bytearray(image);bad[12345]^=1
        try:recover(bad)
        except AssertionError:pass
        else:raise AssertionError('Unknown image accepted')
        q.update(passed=True,input_scope=scope,final_SHA256=H(image),recovered_parent_SHA256=H(raw),
            source_SHA256=H(Path(__file__).read_bytes()),exact_fresh_composer_inverse_replay=True,
            prior06f_to4fa_chain=True,already_parent_identity=True,unknown_input_rejected=True,
            chip_journal_SHA256=JOURNAL_SHA,chip_reversed_runs=11,chip_reversed_bytes=195,
            Sunny_source_restored_spans=[dict(offset=Sunny.Prior.off(62,0xa154),bytes=278),dict(offset=1048592+743*1024,bytes=13312)],
            read_view=stats,bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(C,Sunny,Sunny.Prior)},
            scope='Exact final playlist→06f→4fa in-memory recovery using frozen Chip hex journal and reassembled old Sunny constructor/archive. No new playback/native claim.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('MUSIC_PLAYLIST_PARENT_RECOVERY',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
