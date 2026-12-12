"""Private Sunny playback composite over the verified public4fa nightly."""
from pathlib import Path
from functools import lru_cache
from unittest.mock import patch
import json
import compose_sunny_cache_1212 as Cache
import component_sunny_host_mapped_1212 as Mapped
import component_sunny_joint_host_1212 as Joint
import component_sunny_menu_1212 as Menu
import compose_mario_native_music_1211 as Scheduler

ROOT,H,ROM,PARENT,off=Cache.ROOT,Cache.H,Cache.ROM,Cache.PARENT,Cache.off
OUT=ROOT/'build/sunny-music-1212/receipt.json'


@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    Cache.archive.cache_clear();Cache.records.cache_clear()
    try:
        with patch.object(Cache,'Host',Mapped):
            cache_rows=Cache.records();archive=Cache.archive()
    finally:
        Cache.archive.cache_clear();Cache.records.cache_clear()
    rows=list(cache_rows)+list(Joint.plan(raw))+list(Menu.program()['records'])
    p=Scheduler.program();pc=0xb568;at=off(63,pc)
    assert raw[at:at+4]==bytes.fromhex('c917f0f9')
    # Later Rogue compaction moved this literal subtree four bytes earlier.
    # Bind its entire current branch/exit block, not stale absolute symbols.
    s=p['symbols'];old_start=s['Vanilla'];old_end=s['Guest']+3
    current_start=pc-(s['Generic']-old_start)
    assert raw[off(63,current_start):off(63,current_start)+old_end-old_start]==p['new'][old_start-Scheduler.START:old_end-Scheduler.START]
    assert current_start==pc+4-7
    rows.append(dict(bank=63,PC=pc,offset=at,before=raw[at:at+4],after=b'\xea'*4,
        role='Sunny uses the shared native/SFX pipeline after mandatory boot cache'))
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    for r in rows:assert raw[r['offset']:r['offset']+len(r['before'])]==r['before']
    return dict(records=tuple(rows),cache=archive,joint=Joint.program(),menu=Menu.program())


def apply(raw,reverse=False):
    result=bytearray(raw)
    for r in program()['records']:
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert result[at:at+len(before)]==before,r['role']
        result[at:at+len(after)]=after
    return bytes(result)


def compose(raw):assert H(raw)==PARENT;return apply(raw)
def inverse(image):
    raw=apply(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw


def main():
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    p=program();q=dict(passed=True,private=True,source_only=True,installed=False,ROM_files=0,
        native_qualification=False,allocation_granted=False,parent_SHA256=PARENT,candidate_SHA256=H(image),
        archive_bytes=len(p['cache']['data']),archive_SHA256=H(p['cache']['data']),
        source_cues=6,source_banks=[12,11],driver_state_bytes=242,MusicTest_rows=43,
        journal=[dict(bank=r.get('bank'),PC=r.get('PC'),offset=r['offset'],bytes=len(r['before']),
            role=r['role'],before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in p['records']],
        bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Cache,Mapped,Joint,Menu,Scheduler)},
        source_SHA256=H(Path(__file__).read_bytes()),
        scope='Exact in-memory composition/inverse only. New physical mapping host, boot cache,43-row UI and nativeSunny gate combined. Global victory/gameover native ownership. PhysicalCHRlease/HUDclosure, real source replay,SFX,IRQ and installed launch remain pending.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Sunny playback candidate',H(image),len(p['cache']['data']))


if __name__=='__main__':main()
