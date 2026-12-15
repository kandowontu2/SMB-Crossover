"""Reproducible reset-only loading screen within the explicit music grant.

No ROM file is produced. Composition requires the recorded grant; the
source-backed local inverse preserves disjoint qualified layers.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import study_boot_splash_layout_1214 as L
import component_music_archive_1213 as Archive
import compose_lazy_music_boot_1214 as Constructor

H=lambda b:sha256(b).hexdigest()
BASE=L.CHR+743*1024
HEAD=BASE+613
TAIL=L.CHR+933*1024+613

def program(raw):
    info=L.study(raw);assert info['secondary_loader_used_bytes']==221
    obj=L.Host.assemble(L.CORE+L.INIT,{'CORE':(0xDA65,155),'INIT':(0xDB00,256)})
    z=L.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    h=L.Host.assemble(''.join(f'{k}=${v:04x}\n'for k,v in z['exports'].items())+L.Host.GATE+L.Host.HOST+'.byte '+','.join(map(str,L.Host.INDICES))+'\n',{'GATE':(0xdc00,85),'ZHOST':(0xac8f,136)})
    parts=z['chunks']+[dict(physical_bank=4,origin=0xac8f,data=h['images']['ZHOST'])]
    old=Archive.archive_details(parts)
    needle=' lda #$53\n sta $dff0'
    assert Archive.LOADER.count(needle)==1
    source=Archive.LOADER.replace(needle,f" jsr ${obj['symbols']['Finish']:04x}\n"+needle)
    with patch.object(Archive,'LOADER',source):new=Archive.archive_details(parts)
    assert len(new['assembly']['images']['LOAD'])==224 and old['payload'][256:]==new['payload'][256:]
    records=[]
    def add(at,before,after,role):
        assert len(before)==len(after)and raw[at:at+len(before)]==before,role
        records.append(dict(offset=at,before=bytes(before),after=bytes(after),role=role))
    add(TAIL,b'\xff'*411,raw[HEAD:HEAD+411],'Relocated exact411-byte first Sunny compressed run; source reader then resumes744')
    head=bytearray(raw[HEAD:HEAD+411]);head[:len(obj['images']['CORE'])]=obj['images']['CORE']
    head[155:155+len(obj['images']['INIT'])]=obj['images']['INIT']
    add(HEAD,raw[HEAD:HEAD+411],head,'Boot-only CORE atDA65, initializerDB00; compressed bytes retained at933:613')
    prefix=raw[BASE:BASE+613]
    mapper=bytes.fromhex('a9028d3051a9e78d27518d2b51')
    assert prefix.count(mapper)==1
    at=BASE+prefix.index(mapper)
    add(at,mapper,bytes.fromhex('a9038d3051a9a58d27518d2b51'),'Initial run now933offset613; originalSyNextPage744 and411-byte remaining unchanged')
    ctor=Constructor.program()['before'];assert raw[Constructor.AT:Constructor.AT+len(ctor)]==ctor
    call=bytes.fromhex('2000d9');assert ctor.count(call)==1;at=Constructor.AT+ctor.index(call)
    add(at,call,b'\x20'+obj['symbols']['Setup'].to_bytes(2,'little'),'Reset-only Setup or plainD900, within existingA62 callslot')
    add(L.CHR+519*1024,old['payload'][:256],new['payload'][:256],'Secondary Finish call restores original3-byte reader before fullcookie11 commit')
    records.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['before'])<=b['offset']for a,b in zip(records,records[1:]))
    return dict(records=records,obj=obj,source_info=info)

def trial(raw):
    """Hypothetical in-memory image for source qualification, no placement grant."""
    p=program(raw);out=bytearray(raw)
    for r in p['records']:out[r['offset']:r['offset']+len(r['after'])]=r['after']
    return bytes(out),p

def recover(image):
    """Source-backed local inverse; does not depend on an installedparent."""
    obj=L.Host.assemble(L.CORE+L.INIT,{'CORE':(0xDA65,155),'INIT':(0xDB00,256)})
    z=L.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    h=L.Host.assemble(''.join(f'{k}=${v:04x}\n'for k,v in z['exports'].items())+L.Host.GATE+L.Host.HOST+'.byte '+','.join(map(str,L.Host.INDICES))+'\n',{'GATE':(0xdc00,85),'ZHOST':(0xac8f,136)})
    old=Archive.archive_details(z['chunks']+[dict(physical_bank=4,origin=0xac8f,data=h['images']['ZHOST'])])
    out=bytearray(image);ctor=Constructor.program()['before'];call=bytes.fromhex('2000d9')
    call_at=Constructor.AT+ctor.index(call)
    assert image[call_at:call_at+3]==b'\x20'+obj['symbols']['Setup'].to_bytes(2,'little')
    out[call_at:call_at+3]=call
    newmap=bytes.fromhex('a9038d3051a9a58d27518d2b51');prefix=image[BASE:BASE+613]
    assert prefix.count(newmap)==1;at=BASE+prefix.index(newmap)
    out[at:at+len(newmap)]=bytes.fromhex('a9028d3051a9e78d27518d2b51')
    out[HEAD:HEAD+411]=image[TAIL:TAIL+411]
    out[TAIL:TAIL+411]=b'\xff'*411
    out[L.CHR+519*1024:L.CHR+519*1024+256]=old['payload'][:256]
    parent=bytes(out);p=program(parent)
    assert trial(parent)[0]==image,'Recovered source does not regenerate exactcandidate'
    return parent,p

def transform(raw,reverse=False,*,grant=False):
    assert grant,'Explicit recorded RAM4cache/CHR933tail grant required'
    ctor=Constructor.program()['before'];at=Constructor.AT+ctor.index(bytes.fromhex('2000d9'))
    if raw[at:at+3]==bytes.fromhex('2000d9'):
        p=program(raw)
        return bytes(raw)if reverse else trial(raw)[0]
    parent,p=recover(raw)
    return parent if reverse else bytes(raw)

def compose(raw,*,grant=False):return transform(raw,grant=grant)
def inverse(raw,*,grant=False):return transform(raw,True,grant=grant)

def undo(image,p):
    out=bytearray(image)
    for r in reversed(p['records']):
        at=r['offset'];assert out[at:at+len(r['after'])]==r['after'];out[at:at+len(r['before'])]=r['before']
    return bytes(out)
