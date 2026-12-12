"""Hurry restarts the current area song, then applies original speed-add."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import traceback
import compose_sunny_events_three_1212 as Base
import study_sunny_three_bank_boot_1212 as Boot
from verify_native_relocation import NesMPU

ROOT,H,ROM,PARENT,off=Base.ROOT,Base.H,Base.ROM,Base.PARENT,Base.off
OUT=ROOT/'build/sunny-events-hurry-area-1212/receipt.json'
TRACKS=Base.TRACKS
COOKIE=(83,89,10,3)


def host_component():
    old=Base.host_component();source=old['source']
    needle='HostSetFields:\n ldx $7503\n lda HostBank,x'
    replacement='''HostSetFields:
 ldx $7503
 cpx #11
 bne SyAreaFieldsReady
 lda $7307
 cmp #8
 beq SyAreaGround
 lda $0746
 cmp #3
 beq SyAreaBonus
 ldy $0753
 ldx SyAreaRole,y
 jmp SyAreaFieldsReady
SyAreaGround:
 ldx #0
 beq SyAreaFieldsReady
SyAreaBonus:
 ldx #4
SyAreaFieldsReady:
 lda HostBank,x'''
    assert source.count(needle)==1;source=source.replace(needle,replacement)
    source+='\nSyAreaRole:\n .byte 1,0,2,3\n'
    mapped=Base.Boot.Mapped
    a=mapped.Native.Mixer.Joint.Kirby.V1.assemble(source,{'SY_HOST':(mapped.HOST_ORIGIN,mapped.HOST_LIMIT-mapped.HOST_ORIGIN)})
    return dict(old,image=a['images']['SY_HOST'],symbols=a['symbols'],instructions=a['instructions'],source=source,
        tempo_entry=a['symbols']['SyNativeSpeedAdd'],tempo_done=a['symbols']['SyNativeSpeedReturn'],
        hurry_entry=a['symbols']['SyNativeSpeedAdd'],hurry_RTS_PC=a['symbols']['SyNativeSpeedReturn'])


def program():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    host=host_component()
    with patch.object(Boot,'Mapped',SimpleNamespace(component=lambda:host,HOST_ORIGIN=Boot.Mapped.HOST_ORIGIN)):
        archive=Boot.component()
    # Only the new object's assembled kernel cookie byte changes. The
    # frozen three-bank prototype and final composer remain untouched.
    kernel=archive['kernel'];stores=[i for i,r in enumerate(kernel['instructions'])if r['op']=='STA'and r.get('operand')==0xdff3]
    i,=stores;load=kernel['instructions'][i-1]
    assert load['op']=='LDA'and load['mode']=='imm'and load['operand']==2
    blob=bytearray(kernel['images']['SY_COLD']);at=load['pc']-0xd900+1;assert blob[at]==2;blob[at]=3
    kernel=dict(kernel,images=dict(kernel['images'],SY_COLD=bytes(blob)))
    data=bytearray(archive['archive']);data[256+at]=3
    archive.update(kernel=kernel,archive=bytes(data),data=bytes(data),host=host,cookie=COOKIE)
    constructor=Base.Two.boot_component(COOKIE)
    old=Base.R.recover(raw);start=1048592+743*1024;extent=max(10792,len(data))
    rows=(dict(offset=off(62,0xa154),before=raw[off(62,0xa154):off(62,0xa154)+len(constructor['images']['SY_ROM_BOOT'])],
        after=constructor['images']['SY_ROM_BOOT'],role='Hurry-area cache cookie version3 constructor'),
        dict(offset=start,before=raw[start:start+extent],after=bytes(data)+old[start+len(data):start+extent],role='Current-area hurry host and version3 three-bank archive'))
    assert len(data)<=13312
    return dict(archive=archive,boot=archive,host=host,constructor=constructor,records=rows,tracks=TRACKS,cookie=COOKIE,
        symbols=dict(host['symbols'],PpLdDecode=archive['symbols']['PpLdDecode'],SyCold=0xd900))


def parent():return Base.parent()
def compose(raw):assert H(raw)==PARENT;return Base.apply(raw,program()['records'])
def inverse(image):
    raw=Base.apply(image,program()['records'],True);assert H(raw)==PARENT;return raw


def finite(host):
    m=[0]*65536;m[0xc43d:0xc43d+len(host['image'])]=host['image'];s=host['symbols'];count=0
    for command in range(12):
        for area in range(4):
            for cloud in range(4):
                for menu in range(9):
                    for flags in (0,1,4,8,0x40,0x80,0xcf,0xff):
                        m[0x7503],m[0x753],m[0x746],m[0x7307]=command,area,cloud,menu
                        c=NesMPU(memory=m,pc=s['HostSetFields']);c.sp=0xd7;c.p=flags;c.stPushWord(0x7aff)
                        for _ in range(50):
                            if c.pc==0x7b00:break
                            c.step()
                        else:raise AssertionError('Field setter bound')
                        role=command
                        if command==11:role=0 if menu==8 else 4 if cloud==3 else(1,0,2,3)[area]
                        assert tuple(m[a]for a in(0x74f0,0x74f4,0x74f5,0x74f6))==(host['banks'][role],host['banks'][role],host['song_indices'][role],host['score_tags'][role])
                        assert m[0x7503]==command and m[0x5115]==host['score_tags'][role]
                        count+=1
    return dict(passed=True,actual_HostSetFields_cases=count,command_domain=list(range(12)),area_domain=list(range(4)),
        cloud_domain=list(range(4)),menu_domain=list(range(9)),inputP_samples=8,
        role11_latch_preserved=True,other_commands_literal=True,MusicTest_hurry_ground=True,
        mapping={'water':1,'ground':0,'underground':2,'castle':3,'cloud3':4},
        lifecycle='Existing Init/Play clears and restarts the chosen area song; source speed-add follows. No phase preservation is claimed.')


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,installed=False,native_qualified=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=ROM.read_bytes();p=program();image=Base.apply(raw,p['records']);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
            archive_bytes=len(p['archive']['data']),remaining_bytes=13312-len(p['archive']['data']),host_bytes=len(p['host']['image']),
            cookie=COOKIE,tempo_entry=p['host']['tempo_entry'],tempo_done=p['host']['tempo_done'],inverse_exact=True);save()
        q['fields']=finite(p['host']);save()
        # Boot.verify's fixed expected cookie is a fixture premise; verify
        # the identical whole kernel using its physical result, then require3.
        original_verify=Boot.verify
        import inspect
        text=inspect.getsource(original_verify)
        assert text.count('bytes((83,89,10,2))')==1
        scope=dict(Boot.__dict__);exec(compile(text.replace('bytes((83,89,10,2))','bytes((83,89,10,3))'),'<version3 whole-kernel fixture>','exec'),scope)
        q['whole_cold_kernel']=scope['verify'](p['archive']);save()
        q['source_hurry_setter']=Base.hurry_checks(p['host']);save()
        q.update(passed=True,scope='Current normal area/menu/cloud field selection, actual cold three-bank decode and alias proof, exact original speed setter; mounted native tests remain root-owned.',
            restart_behavior='Hurry performs Init/Play for the current area song then subtracts1 from native speed. It does not preserve the prior playback phase.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_HURRY_AREA',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
