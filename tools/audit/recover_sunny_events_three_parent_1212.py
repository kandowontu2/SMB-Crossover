"""Source-backed06e4→06f recovery and frozen composer replay; no ROM writer."""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import json
import traceback
import recover_sunny_parent_1212 as Prior
import compose_sunny_events_three_1212 as C

ROOT,H,ROM=Prior.ROOT,Prior.H,Prior.ROM
PARENT=Prior.CURRENT
CURRENT='06e4a1d44c92ea4080854074663ae708e39a766d486c16c122302385ce027b2e'
OUT=ROOT/'build/sunny-events-three-parent-recovery-1212/receipt.json'


def old_constructor():
    module=Prior.C.Base.Cache.RomBoot;b=module.Fields.W.Symbols.bundle()
    names=('CurrentBankC','Mirror_PPUCTRL','Mirror_PPUMASK','ReloadCHRBank','HorizontalScroll','VerticalScroll','X5PublishChr')
    constants={name:module.Fields.W.address(b,name)for name in names}
    a=module.Compact.Base.Prior.Compiler.Joint.Kirby.V1.assemble(
        module.Compact.Base.Prior.Compiler.Joint.declarations(constants)+module.SOURCE,
        {'SY_ROM_BOOT':(module.START,module.END-module.START)})
    result=a['images']['SY_ROM_BOOT'];assert len(result)==278
    return result


def old_archive():
    cache=Prior.C.Base.Cache;mapped=Prior.C.Base.Mapped
    assert mapped.FrozenHost.SOURCE_CUE_MAP==(0,1,2,3,4,5,4,5,3,2,3,1)
    cache.archive.cache_clear()
    try:
        with patch.object(cache,'Host',mapped):result=bytes(cache.archive()['data'])
    finally:cache.archive.cache_clear()
    assert len(result)==10792 and H(result)=='be4b5f53f5ed854a8ee2a24a5de7eaddf9ccd5ddd7bb56822f255a4651e086c0'
    return result


def recover(image):
    image=bytes(image)
    if H(image)==PARENT:return image
    assert H(image)==CURRENT,('Expected exact06e4 or06f',H(image))
    raw=bytearray(image);constructor=old_constructor();at=Prior.off(62,0xa154)
    raw[at:at+len(constructor)]=constructor
    asset=(ROOT/'chr/characters/celeste-mario.chr').read_bytes();assert len(asset)==16384
    start=1048592+743*1024;raw[start:start+13312]=asset[3072:]
    archive=old_archive();raw[start:start+len(archive)]=archive
    result=bytes(raw);assert H(result)==PARENT,('Recovered06f mismatch',H(result))
    return result


def parent():return recover(ROM.read_bytes())


@contextmanager
def source_parent(raw):
    raw=bytes(raw);assert H(raw)==PARENT;original=Path.read_bytes;physical=ROM.resolve();stats=dict(nightly_reads_from_memory=0)
    def read(path):
        if path.resolve()==physical:stats['nightly_reads_from_memory']+=1;return raw
        return original(path)
    with patch.object(Path,'read_bytes',read):yield stats


def replay(image):
    image=bytes(image);assert H(image)==CURRENT
    raw=recover(image)
    with source_parent(raw)as stats:
        assert C.compose(raw)==image and C.inverse(image)==raw
        assert C.compose(C.inverse(image))==image
    assert H(Prior.recover(raw))==Prior.PARENT
    return raw,stats


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Downloads_writes=0,frozen_edits=0)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        installed=ROM.read_bytes()
        if H(installed)==PARENT:
            image=C.compose(installed);assert H(image)==CURRENT;input_scope='Pre-install exact06f; candidate constructed in memory by frozen composer'
        else:image=installed;input_scope='Installed exact06e4'
        raw,stats=replay(image);assert recover(raw)==raw
        bad=bytearray(image);bad[12345]^=1
        try:recover(bad)
        except AssertionError:pass
        else:raise AssertionError('Unknown image accepted')
        q.update(passed=True,input_scope=input_scope,current_SHA256=H(image),recovered_parent_SHA256=H(raw),
            source_SHA256=H(Path(__file__).read_bytes()),exact_compose_inverse_replay=True,
            old06f_to4fa_recovery_chain=True,already_parent_identity=True,unknown_input_rejected=True,
            source_restored_spans=[dict(offset=Prior.off(62,0xa154),bytes=278,source='Original RomBoot.SOURCE reassembled without live-ROM guard'),
                dict(offset=1048592+743*1024,bytes=13312,source='Original complete Celeste tail plus exact10792B old mapped-host archive')],
            read_view=stats,old_archive_SHA256=H(old_archive()),old_constructor_SHA256=H(old_constructor()),
            bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Prior,C,Prior.C.Base.Cache,Prior.C.Base.Mapped,Prior.C.Base.Cache.RomBoot)},
            scope='Exact source-backed06e4→06f→4fa memory recovery and unmodified final composer replay only; no additional playback/native claim.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_EVENTS_THREE_PARENT_RECOVERY',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
