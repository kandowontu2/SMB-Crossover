"""Recover Sunny's exact current4fa parent in memory from delivered06f.

Every restored span is source/asset/receipt-derived and hash-bound. No ROM
backup or cartridge file is produced. Frozen composers remain unchanged.
"""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import json
import sys
import traceback

import compose_sunny_music_hud_1212 as C
import compose_parodius_events_1212 as Pa
import component_chr_zero_alias_local_1212 as Wide
import compose_pit_ingress_menu_1212 as Pit

ROOT,H,ROM=C.ROOT,C.H,C.ROM
PARENT='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
CURRENT='06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0'
OUT=ROOT/'build/sunny-parent-recovery-1212/receipt.json'
DOCS={
    'music':('sunny-music-1212.json','4f7410158f461c30d16228507cbe645883df3fc2921db7a8198233809872b4c8'),
    'hud':('hud-chr-upper-reset-1212.json','a5f214e8f81964666e123a35c02519d82629267cf4ee0749518d814f857bc7bc'),
    'grant':('sunny-storage-1212.json','50af0f38587143b3c3e210cdd67a74f9ea5deb0ea1d0d0de83d4913833de6532')}


def off(bank,pc):return 16+bank*8192+(pc&8191)


def documents():
    result={}
    for name,(path,digest)in DOCS.items():
        blob=(ROOT/'docs/qa'/path).read_bytes();assert H(blob)==digest,(name,'Receipt binding')
        result[name]=json.loads(blob)
    assert result['grant']['allocation_granted']and result['grant']['candidate_SHA256']==CURRENT
    assert result['music']['parent_SHA256']==result['hud']['parent_SHA256']==PARENT
    return result


def original_wide():
    """Use the frozen exact old-source recipe, without its live-ROM guard."""
    text=Wide.SOURCE.read_text(encoding='utf-8')
    old='X5WidePublication:\n'+text.split('X5WidePublication:\n',1)[1].split('; Called only while',1)[0]
    needle='X5Direct0:\n  and #3\n  sta $5130\n  lda CurrentCHRBank+0\n'
    assert old.count(needle)==1
    old=old.replace(needle,'X5Direct0:\n  jsr $a9c0\n  jmp X5Write0\n  .byte $ea,$ea\n')
    asm=Wide.Prior.Compiler.Joint.Kirby.V1.assemble
    p=asm(Wide.Prior.Compiler.Joint.declarations(Wide.CONSTANTS)+'.segment "LOCAL"\n'+old,
        {'LOCAL':(Wide.START,Wide.END-Wide.START)})
    blob=p['images']['LOCAL'];assert len(blob)==418
    return blob


def recovery_records(image):
    image=bytes(image);assert H(image)==CURRENT,('Expected exact delivered Sunny image',H(image))
    docs=documents();source=bytearray(image);origins={}
    def put(bank,pc,blob,origin):
        at=off(bank,pc);source[at:at+len(blob)]=blob;origins[(at,len(blob))]=origin
    source[10]=9
    put(62,0xa0d3,original_wide(),'Exact old418B publisher reassembled from current source and original slot0 shim')
    for pc,v in ((0xa923,0x0b),(0xa928,0xb2),(0xa92d,0xd1)):
        put(70,pc,bytes([v]),'Original inner SunnyGlobalInit FarCall operand')
    put(63,0xb568,bytes.fromhex('c917f0f9'),'Original raw23 vanilla scheduler guard')
    # These factories are source-only; they do not invoke current-parent()
    # or attempt a broad historical ROM reconstruction.
    p=Pa.program();slots=Pa.Current.Base.Host.SLOTS
    for name,blob in p['a']['images'].items():
        pc,cap=slots[name];put(102,pc,bytes(blob).ljust(cap,b'\xea'),'Frozen prior TMNT fast host source and exact NOP gaps')
    for row in Pa.records_from_source(p):
        put(102,row['PC'],row['after'],'Effective installed Parodius16B source overlay')
    for key,pc,cap in (('TN_GATE_OTHER',0xc8f1,7),('TN_RESIDENT',0xdfe8,23)):
        put(38,pc,bytes(p['gate']['images'][key]).ljust(cap,b'\xea'),'Frozen prior TMNT C38 gate source')
    original=Pit.Prior.Joint.Old.T.W.Symbols.bundle()['raw']
    bank99=bytearray(original[off(99,0xa000):off(99,0xa000)+8192])
    for menu in (Pit.Prior.program(),Pit.program()):
        for row in menu['records']:
            at=row['PC']-0xa000;bank99[at:at+len(row['after'])]=row['after']
    for row in docs['music']['journal']:
        if row['bank']==99:
            pc=row['PC'];put(99,pc,bank99[pc-0xa000:pc-0xa000+row['bytes']],
                'Source41→42-row menu plus untouched original snapshot extension')
    put(110,0xfd52,image[off(127,0xfd52):off(127,0xfd80)],'Unchanged original E127 peer after retained TMNT bridge')
    asset=(ROOT/'chr/characters/celeste-mario.chr').read_bytes();assert len(asset)==16384
    tail=1048592+743*1024;tail_size=13*1024
    source[tail:tail+tail_size]=asset[3072:]
    rows=[]
    for row in docs['music']['journal']:
        at,n=row['offset'],row['bytes'];before=bytes(source[at:at+n]);after=image[at:at+n]
        assert H(before)==row['before_SHA256'],(row['role'],'Reconstructed preimage',H(before),row['before_SHA256'])
        assert H(after)==row['after_SHA256'],(row['role'],'Installed afterimage')
        rows.append(dict(offset=at,before=before,after=after,role=row['role'],origin=origins.get((at,n),
            'Celeste original asset tail'if at==tail else'Header or complete source-derived enclosing host span')))
    for row in docs['hud']['journal']:
        at=row['offset'];before,after=bytes.fromhex(row['before']),bytes.fromhex(row['after'])
        assert image[at:at+len(after)]==after
        rows.append(dict(offset=at,before=before,after=after,role='Required native HUD upper reset',origin='Frozen exact before/after source receipt'))
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['before'])<=b['offset']for a,b in zip(rows,rows[1:]))
    used=docs['grant']['CHR']['payload_bytes'];assert used==10792
    assert image[tail+used:tail+tail_size]==asset[3072+used:],'Reserved archive slack remains literal source art'
    return tuple(rows)


def recover(image):
    """Return exact4fa bytes. Accepted inputs are only exact4fa or exact06f."""
    image=bytes(image)
    if H(image)==PARENT:return image
    out=bytearray(image)
    for row in recovery_records(image):
        at=row['offset'];assert out[at:at+len(row['after'])]==row['after']
        out[at:at+len(row['before'])]=row['before']
    result=bytes(out);assert H(result)==PARENT,('Recovered parent mismatch',H(result))
    return result


def parent():return recover(ROM.read_bytes())


@contextmanager
def source_parent(raw):
    """Read-only, path-specific RAM view for every frozen composer alias."""
    raw=bytes(raw);assert H(raw)==PARENT
    physical=ROM.resolve();original=Path.read_bytes;stats=dict(nightly_reads_from_memory=0)
    def read(path):
        if path.resolve()==physical:
            stats['nightly_reads_from_memory']+=1;return raw
        return original(path)
    with patch.object(Path,'read_bytes',read):yield stats


def clear_current_factories():
    modules=(C,C.Base,C.Base.Cache,C.Base.Cache.RomBoot,C.Base.Cache.RomBoot.Compact,
        C.Base.Cache.RomBoot.Compact.Base,C.Hud,C.Base.Joint,C.Base.Menu)
    cleared=[]
    for module in modules:
        for name,value in vars(module).items():
            if callable(value)and hasattr(value,'cache_clear'):
                value.cache_clear();cleared.append(module.__name__+'.'+name)
    return cleared


def replay(image=None):
    """Cold-factory replay returns (recovered4fa, rebuilt06f, read statistics)."""
    image=ROM.read_bytes()if image is None else bytes(image)
    assert H(image)==CURRENT
    raw=recover(image);cleared=clear_current_factories()
    with source_parent(raw)as stats:
        rebuilt=C.compose(raw);assert rebuilt==image and H(rebuilt)==CURRENT
        assert C.inverse(rebuilt)==raw
        assert C.compose(C.inverse(image))==image
    return raw,rebuilt,dict(stats,cold_factory_caches_cleared=cleared)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Downloads_writes=0,frozen_source_edits=0)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        image=ROM.read_bytes();assert H(image)==CURRENT
        rows=recovery_records(image);raw,reconstructed,stats=replay(image)
        assert recover(raw)==raw
        bad=bytearray(image);bad[off(1,0xa123)]^=1
        try:recover(bad)
        except AssertionError:pass
        else:raise AssertionError('Changed input accepted')
        q.update(passed=True,installed_input_SHA256=H(image),recovered_parent_SHA256=H(raw),replayed_candidate_SHA256=H(reconstructed),
            source_SHA256=H(Path(__file__).read_bytes()),exact_parent=True,exact_compose_inverse_roundtrip=True,
            already_parent_identity=True,unrecognized_or_tampered_input_rejected=True,read_view=stats,
            restored_spans=len(rows),restored_bytes=sum(len(r['before'])for r in rows),
            journal=[dict(offset=r['offset'],bytes=len(r['before']),role=r['role'],origin=r['origin'],
                before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in rows],
            frozen_document_bindings={path:digest for path,digest in DOCS.values()},
            source_bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(C,C.Base,Pa,Wide,Pit,C.Base.Menu,C.Hud)},
            scope='Exact delivered06f→4fa source-backed memory recovery and unmodified frozen Sunny composer/inverse replay only; no new playback/native claim.',
            limitations=['Only exact06f or exact4fa are accepted. Future overlays must be inverted in their declared order first.',
                'The path-specific read view is scoped to the context manager; frozen composers still require it after this recovery.'])
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_PARENT_RECOVERY',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
