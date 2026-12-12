"""Source-only Sunny three-bank/event/hurry overlay over exact delivered06f."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import traceback
import recover_sunny_parent_1212 as R
import study_sunny_three_bank_boot_1212 as Boot
import compose_sunny_events_1212 as Two
from verify_native_relocation import NesMPU

ROOT,H,ROM=R.ROOT,R.H,R.ROM
PARENT=R.CURRENT
OUT=ROOT/'build/sunny-events-three-1212/receipt.json'
TRACKS=(1,2,3,4,5,0,4,11,12,9,10,1)
COOKIE=(83,89,10,2)
ROLES=('ground','water','underground','castle','bonus','intro','star','death','game_over','win','win_castle','hurry')
off=R.off


def host_component():
    mapped=Boot.Mapped;native=mapped.Native.Source
    with patch.object(mapped.FrozenHost,'SOURCE_CUE_MAP',TRACKS):source=mapped.source_text()
    old='jsr $D780\n jmp HostReturn\nHostUpdate:'
    new='''jsr $D780
 lda $7503
 cmp #11
 bne HostReturn
 lda #$ff
 jsr SyNativeSpeedAdd
 jmp HostReturn
HostUpdate:'''
    assert source.count(old)==1;source=source.replace(old,new)
    banks=tuple(native.CUE_BANKS[c]for c in TRACKS);songs=tuple(native.CUE_INDICES[c]for c in TRACKS)
    old_tags=tuple(5 if b==12 else 6 for b in banks);tags=tuple({12:5,11:6,14:7}[b]for b in banks)
    old='HostTag:\n .byte '+','.join('$%02x'%t for t in old_tags)
    new='HostTag:\n .byte '+','.join('$%02x'%t for t in tags)
    assert source.count(old)==1;source=source.replace(old,new)
    source+='''
SyNativeSpeedAdd:
 sta $74f8
 lda $7459
 clc
 adc $74f8
 sta $7459
SyNativeSpeedReturn:
 rts
'''
    a=mapped.Native.Mixer.Joint.Kirby.V1.assemble(source,{'SY_HOST':(mapped.HOST_ORIGIN,mapped.HOST_LIMIT-mapped.HOST_ORIGIN)})
    blob=a['images']['SY_HOST'];assert len(blob)==265
    for name,values in (('HostBank',banks),('HostSong',songs),('HostTag',tags)):
        start=a['symbols'][name]-mapped.HOST_ORIGIN;assert blob[start:start+12]==bytes(values)
    return dict(image=blob,symbols=a['symbols'],instructions=a['instructions'],source=source,banks=banks,song_indices=songs,score_tags=tags,source_cue_map=TRACKS,
        hurry_entry=a['symbols']['SyNativeSpeedAdd'],hurry_RTS_PC=a['symbols']['SyNativeSpeedReturn'],
        tempo_entry=a['symbols']['SyNativeSpeedAdd'],tempo_done=a['symbols']['SyNativeSpeedReturn'])


def program():
    image=ROM.read_bytes();assert H(image)==PARENT
    h=host_component()
    with patch.object(Boot,'Mapped',SimpleNamespace(component=lambda:h,HOST_ORIGIN=Boot.Mapped.HOST_ORIGIN)):
        p=Boot.component()
    p.update(host=h,data=p['archive'],cookie=COOKIE)
    boot=Two.boot_component(COOKIE);original=R.recover(image);rows=[]
    def add(at,data,role):rows.append(dict(offset=at,before=image[at:at+len(data)],after=bytes(data),role=role))
    add(off(62,0xa154),boot['images']['SY_ROM_BOOT'],'Versioned three-bank cold/warm constructor')
    start=1048592+743*1024;extent=max(10792,len(p['archive']))
    add(start,p['archive']+original[start+len(p['archive']):start+extent],'Inline three-bank source archive and source hurry setter')
    assert len(p['archive'])<=13312
    return dict(boot=p,archive=p,host=h,constructor=boot,records=tuple(rows),tracks=TRACKS,cookie=COOKIE,
        symbols=dict(h['symbols'],SyCold=0xd900,PpLdDecode=p['symbols']['PpLdDecode']))


def parent():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    return raw


def apply(image,rows,reverse=False):
    out=bytearray(image)
    for r in rows:
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert out[at:at+len(before)]==before;out[at:at+len(after)]=after
    return bytes(out)


def compose(raw):
    assert H(raw)==PARENT;return apply(raw,program()['records'])


def inverse(image):
    raw=apply(image,program()['records'],True);assert H(raw)==PARENT;return raw


def hurry_checks(h):
    # Bind the authentic speed-add instruction, retaining its source scratch
    # write as well as its complete byte arithmetic/flags behavior.
    source=Boot.Cache.NativeArchive.Boot.codec.ROM.read_bytes()
    original=bytes.fromhex('852bad590118652b8d590160')
    assert source[16+61*8192+(0xa08e&8191):16+61*8192+(0xa08e&8191)+len(original)]==original
    cases=0
    for speed in range(256):
        for flags in range(256):
            old=[0]*65536;new=[0]*65536;old[0xa08e:0xa08e+len(original)]=original
            new[0xc43d:0xc43d+len(h['image'])]=h['image'];old[0x159]=speed;new[0x7459]=speed
            cs=[]
            for m,pc in ((old,0xa08e),(new,h['hurry_entry'])):
                c=NesMPU(memory=m,pc=pc);c.a=255;c.x=37;c.y=91;c.p=flags;c.sp=0xd7;c.stPushWord(0x7aff)
                for _ in range(12):
                    if c.pc==0x7b00:break
                    c.step()
                else:raise AssertionError('Speed setter bound')
                cs.append(c)
            a,b=cs;assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp)
            assert old[0x159]==new[0x7459]==(speed-1)&255 and old[0x2b]==new[0x74f8]==255
            cases+=1
    return dict(passed=True,original_source_speed_PC=0xa08e,original_bytes=original.hex(),
        mapped_entry=h['hurry_entry'],mapped_RTS_PC=h['hurry_RTS_PC'],all256speeds_all256P_cases=cases,
        exact_AXYP_SP=True,source_scratch2B_to74F8=True,source_speed159_to7459=True,
        applied_only_after_role11_PlaySong=True)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,installed=False,native_qualified=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=ROM.read_bytes();p=program();image=apply(raw,p['records']);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
            archive_bytes=len(p['boot']['archive']),remaining_bytes=13312-len(p['boot']['archive']),host_bytes=len(p['host']['image']),
            roles=ROLES,source_cues=TRACKS,banks=p['host']['banks'],song_indices=p['host']['song_indices'],score_tags=p['host']['score_tags'],
            cookie=COOKIE,host_symbols=p['host']['symbols'],inverse_exact=True,
            journal=[dict(offset=r['offset'],bytes=len(r['before']),role=r['role'],before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in p['records']]);save()
        q['whole_cold_kernel']=Boot.verify(p['boot']);save()
        q['hurry_setter']=hurry_checks(p['host']);save()
        q.update(passed=True,scope='Memory-only exact06f overlay, three full literal score banks and unchanged native/public core, actual cold kernel/decoder with aliased RAM7 proof, source-exact speed-add setter. Root owns final event attribution and mounted native/control/IRQ tests.',
            source_scene_caveat='Source14.0/1 win choices are crossover adaptations; exact original scene attribution is not claimed.',
            limitations=['Fresh-process inverse after installation will need source-backed new-parent recovery; program currently takes exact06f from live Downloads. Root must review before installation.'])
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_EVENTS_THREE',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
