"""Isolated Sunny bank12/14 cache revision over delivered06f; no ROM writer.

Cue assignments are required explicit original-source IDs, not inferred scene
names. Root owns their final lifecycle bindings and native qualification.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import traceback

import recover_sunny_parent_1212 as R
from verify_native_relocation import NesMPU

C=R.C
Cache=C.Base.Cache
Mapped=C.Base.Mapped
ROOT,H,ROM=R.ROOT,R.H,R.ROM
PARENT=R.CURRENT
OUT=ROOT/'build/sunny-events-component-1212/receipt.json'
SOURCE_IDS=(0,1,2,9,10,11,12)
COOKIE=(0x53,0x59,7,2)
off=R.off


def host_component(cue_map):
    cue_map=tuple(cue_map);assert len(cue_map)==12 and all(c in SOURCE_IDS for c in cue_map)
    # Retain the exact mapped-before-read host body. Only explicit source
    # cue table values change; the frozen module/source hash remains literal.
    with patch.object(Mapped.FrozenHost,'SOURCE_CUE_MAP',cue_map):source=Mapped.source_text()
    asm=Mapped.Native.Mixer.Joint.Kirby.V1.assemble
    a=asm(source,{'SY_HOST':(Mapped.HOST_ORIGIN,Mapped.HOST_LIMIT-Mapped.HOST_ORIGIN)})
    blob=a['images']['SY_HOST'];assert len(blob)==239
    native=Mapped.Native.Source
    banks=tuple(native.CUE_BANKS[c]for c in cue_map)
    songs=tuple(native.CUE_INDICES[c]for c in cue_map)
    tags=tuple(5 if bank==12 else 6 for bank in banks)
    for name,values in (('HostBank',banks),('HostSong',songs),('HostTag',tags)):
        start=a['symbols'][name]-Mapped.HOST_ORIGIN;assert blob[start:start+12]==bytes(values)
    return dict(image=blob,symbols=a['symbols'],source=source,source_cue_map=cue_map,
        banks=banks,song_indices=songs,score_tags=tags)


def archive(cue_map,cookie=COOKIE):
    cookie=tuple(cookie);assert len(cookie)==4 and cookie!=(0x53,0x59,6,1)
    n=Cache.NativeArchive.N;source,*_=n.inputs();p=Cache.NativeArchive.Raw.Public.component()
    host=host_component(cue_map);boot=Cache.NativeArchive.Boot;decoder,s=boot.build_decoder_image()
    rows=[];payload=bytearray();images=[(p['slots'][k][0],bytes(v),k)for k,v in p['images'].items()]
    images.append((Mapped.HOST_ORIGIN,host['image'],'SY_HOST'))
    for address,blob,name in images:
        packed=boot.codec.encode(blob);payload.extend(packed)
        rows.append(dict(address=address,raw_bytes=len(blob),packed_bytes=len(packed),tag=0,name=name,SHA256=H(blob),raw=blob,packed=packed))
    for bank,tag in ((12,5),(14,6)):
        blob=boot.codec.prg_bank(source,bank);packed=boot.codec.encode(blob);payload.extend(packed)
        rows.append(dict(address=0xa000,raw_bytes=8192,packed_bytes=len(packed),tag=tag,name=f'SCORE_{bank}',SHA256=H(blob),raw=blob,packed=packed))
    templates=[v for v in Cache.NativeArchive.archive.__code__.co_consts if isinstance(v,str)and v.startswith('\n.segment "SY_COLD"')]
    assert len(templates)==1;text=templates[0]
    assert text.count('cmp #42\n')==1;text=text.replace('cmp #42\n',f'cmp #{len(rows)*7}\n',1)
    old='lda #$be\nsta $5115\n';assert text.count(old)==1
    cookie_source=''.join('lda #$%02x\nsta $%04x\n'%(v,0xdff0+i)for i,v in enumerate(cookie))
    text=text.replace(old,cookie_source+old,1)
    for row in rows:
        a,size,packed,tag=row['address'],row['raw_bytes'],row['packed_bytes'],row['tag']
        text+='.byte '+','.join(map(str,(a&255,a>>8,size&255,size>>8,packed&255,packed>>8,tag)))+'\n'
    a=n.Mixer.Joint.Kirby.V1.assemble(n.Mixer.Joint.declarations(dict(s,SyNextPage=744))+text,{'SY_COLD':(0xd900,768)})
    bootstrap=bytearray(1024);bootstrap[:len(decoder)]=decoder;bootstrap[256:256+len(a['images']['SY_COLD'])]=a['images']['SY_COLD']
    data=bytes(bootstrap)+bytes(payload);assert len(data)<=13312
    return dict(data=data,rows=rows,kernel=a,decoder=decoder,decoder_symbols=s,host=host,cookie=cookie,
        source_ROM_SHA256=H(source),unchanged_native_images=p['images'])


def boot_component(cookie=COOKIE):
    cookie=tuple(cookie);assert len(cookie)==4 and cookie!=(0x53,0x59,6,1)
    module=Cache.RomBoot;text=module.SOURCE
    for i,(old,new)in enumerate(zip((0x53,0x59,6,1),cookie)):
        operand=('#$53','#$59','#6','#1')[i]
        needle=f'lda $dff{i}\ncmp {operand}\n';assert text.count(needle)==1
        text=text.replace(needle,f'lda $dff{i}\ncmp #${new:02x}\n',1)
    b=module.Fields.W.Symbols.bundle();names=('CurrentBankC','Mirror_PPUCTRL','Mirror_PPUMASK','ReloadCHRBank','HorizontalScroll','VerticalScroll','X5PublishChr')
    constants={name:module.Fields.W.address(b,name)for name in names}
    a=module.Compact.Base.Prior.Compiler.Joint.Kirby.V1.assemble(
        module.Compact.Base.Prior.Compiler.Joint.declarations(constants)+text,{'SY_ROM_BOOT':(module.START,module.END-module.START)})
    return dict(a,source=text,cookie=cookie)


def program(cue_map,cookie=COOKIE):
    image=ROM.read_bytes();assert H(image)==PARENT
    old=R.recover(image);a=archive(cue_map,cookie);b=boot_component(cookie)
    rows=[]
    def add(at,data,role):
        rows.append(dict(offset=at,before=image[at:at+len(data)],after=bytes(data),role=role))
    add(off(62,0xa154),b['images']['SY_ROM_BOOT'],'Cookie versioned bank12/14 cold/warm constructor')
    start=1048592+743*1024;grant=json.loads((ROOT/'docs/qa/sunny-storage-1212.json').read_bytes())
    extent=max(len(a['data']),grant['CHR']['payload_bytes'])
    add(start,a['data']+old[start+len(a['data']):start+extent],'Source-literal bank12/14 archive; retired previous payload tail restored')
    rows.sort(key=lambda row:row['offset']);assert all(x['offset']+len(x['after'])<=y['offset']for x,y in zip(rows,rows[1:]))
    return dict(archive=a,boot=b,records=tuple(rows),cue_map=tuple(cue_map),cookie=tuple(cookie),
        final_lifecycle_cue_bindings_qualified=False)


def apply(image,records,reverse=False):
    out=bytearray(image)
    for row in records:
        before,after=(row['after'],row['before'])if reverse else(row['before'],row['after'])
        at=row['offset'];assert out[at:at+len(before)]==before;out[at:at+len(after)]=after
    return bytes(out)


def compose(raw,cue_map,cookie=COOKIE):
    assert H(raw)==PARENT;return apply(raw,program(cue_map,cookie)['records'])


def inverse(image,cue_map,cookie=COOKIE):
    out=apply(image,program(cue_map,cookie)['records'],True);assert H(out)==PARENT;return out


def decode_proof(a):
    counts=[];s=a['decoder_symbols'];decoder=a['decoder']
    for row in a['rows']:
        m=[0x5a]*65536;m[0xd800:0xd800+len(decoder)]=decoder
        packed=row['packed'];m[0x6000:0x6000+len(packed)]=packed
        for pc,value in ((s['PpLdLoad']+1,0x6000),(s['PpLdStore']+1,row['address']),
            (s['PpLdRemain'],row['raw_bytes'])):m[pc:pc+2]=value.to_bytes(2,'little')
        c=NesMPU(memory=m,pc=s['PpLdDecode']);c.sp=0xd7;c.stPushWord(0x7aff)
        for steps in range(2000000):
            if c.pc==0x7b00:break
            c.step()
        else:raise AssertionError(('Decode bound',row['name']))
        assert bytes(m[row['address']:row['address']+row['raw_bytes']])==row['raw']
        counts.append(dict(name=row['name'],raw_bytes=row['raw_bytes'],packed_bytes=row['packed_bytes'],steps=steps,cycles=c.processorCycles,SHA256=row['SHA256']))
    return dict(passed=True,complete_literal_images_and_banks=counts,source_banks=[12,14],RAM7_input_unchanged=True)


def main():
    q=dict(passed=False,isolated=True,ROM_files=0,installed=False,final_cue_bindings_qualified=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        # Deliberately no final role table: this repeated source cue only
        # measures/tests the parameterized component until root binds roles.
        probe=(0,)*12;p=program(probe);a=p['archive'];image=ROM.read_bytes()
        candidate=apply(image,p['records']);assert inverse(candidate,probe)==image
        variants=[]
        for source_id in SOURCE_IDS:
            h=host_component((source_id,)*12);variants.append(dict(source_id=source_id,bank=h['banks'][0],song_index=h['song_indices'][0],tag=h['score_tags'][0],bytes=len(h['image'])))
        q.update(passed=True,parent_SHA256=H(image),probe_candidate_SHA256=H(candidate),probe_not_final_role_table=True,
            source_SHA256=H(Path(__file__).read_bytes()),archive_bytes=len(a['data']),reserved_bytes=13312,remaining_bytes=13312-len(a['data']),
            source_cue_parameter_domains=variants,cold_cookie_old=[83,89,6,1],cold_cookie_new=list(p['cookie']),
            cold_boot_bytes=len(p['boot']['images']['SY_ROM_BOOT']),host_bytes=len(a['host']['image']),
            strict_original_decode=decode_proof(a),inverse_exact=True,
            journal=[dict(offset=r['offset'],bytes=len(r['before']),role=r['role'],before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in p['records']],
            scope='Full source-literal score banks12/14 and unchanged native/public code; parameterized host source-only tables and cache-cookie revision. Probe repeats sourcecue0 and is not a proposed lifecycle mapping.',
            remaining='Root must supply authentic source-bound final12role map and run actual host/player/native/IRQ/control tests before integration.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_EVENTS_COMPONENT',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
