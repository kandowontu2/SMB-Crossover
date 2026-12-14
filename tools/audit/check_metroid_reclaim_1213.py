"""Read-only ownership proof for the unused full Metroid imports, PRG14/18.

Run through the bounded runner with build/metroid-reclaim-1213, max-files1.
Only one compact receipt is written. No ROM, assembler, emulator or Git writes.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import re

import run_sound_menu_current_1130 as R
from verify_native_relocation import NesMPU

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
OUT=ROOT/'build/metroid-reclaim-1213/receipt.json'
N,W=R.E.N,R.E.W
H=lambda b:sha256(b).hexdigest()
OFF=lambda bank,pc:16+8192*bank+(pc&8191)
E_BANKS=(43,109,110,119,120,125,127)
FORBIDDEN={14,18}


class Bus(N.Bus):
    """Reject even a temporary publication, before any candidate-bank read."""
    def __init__(self,b):
        self.published=Counter()
        super().__init__(b)
    def raw_page(self,win,raw):
        if raw&128:
            assert raw&127 not in FORBIDDEN,('Reclaimed bank published',win,raw)
            self.published[raw&127]+=1
        return super().raw_page(win,raw)


def clear(m):
    m.writes.clear();m.ram_writes.clear();m.ppu_log.clear()


def static(raw,b):
    bindings={}
    def bind(p):
        p=ROOT/p;bindings[p.relative_to(ROOT).as_posix()]=H(p.read_bytes())
        return p.read_text()
    for p in ('src/samus_audio.s','src/remaining_audio.s','audio/remaining-source-sfx.inc',
              'src/rogue_dawn_audio_reader_v6.s','src/rogue_dawn_audio_pages_v3.s',
              'src/rogue_dawn_audio_upper_map_v4.inc','src/rogue_dawn_audio_scheduler_hooks_v5.s',
              'tools/reference/import_samus_audio.py','tools/prepare_guest_audio.py',
              'smb1base-mmc5-expanded.cfg','docs/qa/samus-sky-music-1212.json',
              'tools/audit/compose_samus_sky_music_1212.py',
              'tools/audit/check_shared_ff_lease_ram_metroid_1203.py'):
        bind(p)
    rows=[]
    for original,physical in ((0,14),(1,15),(2,16),(4,17),(5,18)):
        at=W.location(b,f'MetroidAudio{original}')
        assert at==OFF(physical,0xa000)
        data=raw[at:at+8192]
        assert data==b['raw'][at:at+8192],('Import changed',physical)
        seg=b['segs'][b['syms'][f'MetroidAudio{original}']['seg']]
        assert int(seg['size'],0)==8192 and int(seg['start'],0)==0xa000
        assert seg['name']==f'"METROID_AUDIO_{original}"'
        rows.append(dict(original=original,physical=physical,bytes=8192,SHA256=H(data),
                         sole_linked_owner=seg['name'].strip('"'),selected=physical not in FORBIDDEN))
    # The complete current 718B host equals its frozen link, except the
    # separately sourced and delivered 94B sky selector. Init is unchanged.
    sky=json.loads((ROOT/'docs/qa/samus-sky-music-1212.json').read_bytes())['construction']
    selector=bytes.fromhex(sky['new_hex']);assert len(selector)==94
    host_at=W.location(b,'SamusAudioUpdate')
    expected=bytearray(b['raw'][host_at:host_at+718]);expected[:94]=selector
    init_at=W.location(b,'SamusAudioInit');init=b['raw'][init_at:init_at+37]
    for bank in E_BANKS:
        assert raw[OFF(bank,0xe874):OFF(bank,0xe874)+718]==expected
        assert raw[OFF(bank,0xe84f):OFF(bank,0xe84f)+37]==init
    target=W.address(b,'SmAudioBank');assert target==0x6bf6
    writers=[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for opcode in (0x8d,0x8e,0x8c):
            pattern=bytes((opcode,target&255,target>>8))
            for at in range(8190):
                if data[at:at+3]==pattern:writers.append((bank,at,opcode))
    assert writers==sorted((bank,at,0x8d) for bank in E_BANKS for at in (0x86b,0x8cb,0x8f7))
    names=[];stores=[]
    for p in sorted((ROOT/'src').rglob('*')):
        if p.suffix not in ('.s','.inc'):continue
        for line_no,line in enumerate(p.read_text().splitlines(),1):
            code=line.split(';',1)[0]
            if re.search(r'\bMetroidAudio[05]\b',code):
                assert code.strip() in ('MetroidAudio0:','MetroidAudio5:'),(p,line_no,code)
                names.append((p.relative_to(ROOT).as_posix(),line_no,code.strip()))
            if re.search(r'(?i)\b(?:sta|stx|sty|inc|dec|asl|lsr|rol|ror)\s+SmAudioBank\b',code):
                assert p==ROOT/'src/samus_audio.s',(p,line_no,code)
                stores.append(line_no)
    assert len(names)==2 and len(stores)==3
    # All old sampled streams and the newer public descriptors are bound to
    # the actual image, not the stale source table layout.
    old=raw[OFF(38,0xc0fc):OFF(38,0xc0fc)+198]
    assert len(old)==198
    legacy_banks={v&127 for v in old[:66]};assert not legacy_banks&FORBIDDEN
    a79=raw[16+79*8192:16+80*8192]
    selectors=a79[0x1975:0x1975+144]
    public_banks={a79[0x1a33+v]&127 for v in selectors};assert not public_banks&FORBIDDEN
    maps=[]
    for kind,count,bn,hn in (('lower',192,'RdaLowerBankTable','RdaLowerHighTable'),
                             ('upper',32,'RdaUpperRawBankTable','RdaUpperRawHighTable')):
        at,hi=W.location(b,bn),W.location(b,hn)
        banks=raw[at:at+count];high=raw[hi:hi+count]
        assert len(banks)==len(high)==count
        assert all(0xa0<=v<0xc0 for v in high)
        physical={v&127 for v in banks};assert not physical&FORBIDDEN
        maps.append(dict(kind=kind,pages=count,banks=sorted(physical),
                         alternate_reader_entries=sum(not v&128 for v in banks),SHA256=H(banks+high)))
    effects=[];text=(ROOT/'audio/remaining-source-sfx.inc').read_text()
    for name,ident in (('AvSfxSamusShootMissile',13),('AvSfxSamusScrewAttack',14)):
        line=re.search(r'^'+name+r':\s*\n\s*\.byte ([^\n]+)',text,re.M)[1]
        data=bytes(int(v)for v in line.split(','));at=W.location(b,name)
        assert (at-16)//8192==7 and raw[at:at+len(data)]==data
        lo=raw[W.location(b,'SophiaAvSfxLo')+ident-1]
        hi=raw[W.location(b,'SophiaAvSfxHi')+ident-1]
        assert lo+256*hi==W.address(b,name)
        i=frames=0
        while i<len(data):
            token=data[i];i+=1
            if token==255:assert i==len(data);break
            if token==254:frames+=1;continue
            assert token<16 and i<len(data);i+=1
        else:raise AssertionError('SFX lacks end')
        effects.append(dict(name=name,id=ident,physical=7,bytes=len(data),frames=frames,SHA256=H(data)))
    return dict(imports=rows,source_only_names=names,source_bank_writer_lines=stores,
        absolute_store_census=[dict(physical=bank,CPU=0xe000+at,opcode=op)for bank,at,op in writers],
        exact_all7_current_host_SHA256=H(expected),exact_all7_init_SHA256=H(init),
        legacy66_banks=sorted(legacy_banks),legacy66_table_SHA256=H(old),
        public144_banks=sorted(public_banks),public144_table_SHA256=H(selectors+a79[0x1a33:]),
        rogue224_maps=maps,supplemental_effects=effects,bindings=bindings)


def selector(raw):
    """All area/event bytes, pause bits, modes: stop before native play."""
    m=bytearray(65536);m[0xe000:]=raw[OFF(127,0xe000):OFF(127,0xe000)+8192]
    c=NesMPU(memory=m);counts=Counter();cases=0
    # Every possible input byte is tested in each queue. Pause affects no
    # bank writer. Its two reachable states and three prior valid banks are
    # also covered; arbitrary queue pairs are only a selector proof.
    for mode in (0,1):
        for previous in (15,16,17):
            for area in range(256):
                for event in range(256):
                    m[0x771]=mode;m[0x101]=area;m[0x102]=event;m[0x6bf6]=previous
                    m[0x6bfc]=0;m[0x777]=(area^event)&1
                    c.pc,c.a,c.x,c.y,c.p,c.sp=0xe874,0x55,7,91,0x71,224
                    for _ in range(110):
                        # E91C mute and EB23 exit skip publication; E924 is
                        # Unpaused, immediately before LDA SmAudioBank.
                        if c.pc in (0xe91c,0xeb23,0xe924):break
                        c.step()
                    else:raise AssertionError(('Selector bound',hex(c.pc),area,event))
                    value=m[0x6bf6];assert value in (15,16,17),(mode,area,event,value)
                    counts[value]+=1;cases+=1
        print('METROID_SELECTOR_MODE',mode,cases,flush=True)
    return dict(cases=cases,bank_histogram=dict(counts),all256_area_and_event_pairs=True,
                valid_prior_banks=[15,16,17],mode0_and1=True,
                scope='Selection only; unsupported mixed queue pairs are not playback qualification.')


def fixtures(raw,b):
    cases=ticks=0;published=Counter()
    with patch.object(N,'Bus',Bus):
        seed=N.fresh(dict(b,raw=raw))
    N.put(seed,SelectedCharacter=2,RdVariant=0,OperMode=1,OperMode_Task=3,
          GameEngineSubroutine=8,GamePauseStatus=0,AreaMusicQueue=0,EventMusicQueue=0,
          GuestAudioCharacter=255)
    N.invoke(seed,'SamusAudioInit')
    for area in (1,2,4,8,16,32,64):
        m=N.fork(seed);N.put(m,AreaMusicQueue=area)
        for _ in range(12):
            clear(m);N.invoke(m,'AudioUpdate');ticks+=1
            assert N.get(m,'SmAudioBank') in (15,16,17)
        published.update(m.published);cases+=1
    # Ordinary native SFX can use any bit combination. Priming each of the
    # three selected banks also tests their own independent native SFX roots.
    for area in (1,2,4):
        base=N.fork(seed);N.put(base,AreaMusicQueue=area);N.invoke(base,'AudioUpdate')
        for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','SmSfx'):
            for value in range(256):
                m=N.fork(base);N.put(m,**{field:value})
                clear(m);N.invoke(m,'AudioUpdate');ticks+=1;cases+=1
                published.update(m.published)
    for event in (1,2,4,8,16,32,64,128):
        m=N.fork(seed);N.put(m,AreaMusicQueue=1);N.invoke(m,'AudioUpdate')
        N.put(m,EventMusicQueue=event)
        for _ in range(4):clear(m);N.invoke(m,'AudioUpdate');ticks+=1
        published.update(m.published);cases+=1
    for ident in (13,14):
        m=N.fork(seed);N.put(m,AreaMusicQueue=1);N.invoke(m,'AudioUpdate')
        N.put(m,AvAudioRequest=ident)
        for _ in range(128):
            clear(m);N.invoke(m,'AudioUpdate');ticks+=1
            if not N.get(m,'AvAudioId') and not N.get(m,'AvAudioRequest'):break
        else:raise AssertionError(('Supplemental SFX bound',ident))
        published.update(m.published);cases+=1
    return dict(cases=cases,audio_ticks=ticks,publication_banks=sorted(published),
        every_native_SFX_mask_in_all3_banks=True,supplemental13_and14_to_completion=True,
        forbidden_banks_rejected_before_mapping=True)


def rogue(raw,b):
    with patch.object(N,'Bus',Bus):m=N.fresh(dict(b,raw=raw))
    m.raw_page(1,0xbe);m.raw_page(2,0xe1)
    N.put(m,CurrentBank=0xbe,CurrentBankC=0xe1,SelectedCharacter=2,RdVariant=1)
    N.invoke(m,'RdaAudioInit');c=NesMPU(memory=m);digest=sha256();cases=0
    for page in range(224):
        lower=page<192;index=page if lower else page-192
        bn='RdaLowerBankTable' if lower else 'RdaUpperRawBankTable'
        hn='RdaLowerHighTable' if lower else 'RdaUpperRawHighTable'
        # Frozen source mapping gives the original byte view. The installed
        # reader includes alternate/packed entries, so its output cannot be
        # checked by assuming every current table entry is a literal page.
        physical=b['raw'][W.location(b,bn)+index]&127
        high=b['raw'][W.location(b,hn)+index]
        for low in range(256):
            list.__setitem__(m,0x23,page//32 if lower else 5)
            list.__setitem__(m,0xe8,low);list.__setitem__(m,0xe9,(0x80 if lower else 0xa0)+page%32)
            c.pc,c.a,c.x,c.y,c.p,c.sp=0xc409,0x55,7,91,0x71,224
            c.stPushWord(0x5aff);clear(m)
            for _ in range(3000):
                if (c.pc,c.sp)==(0x5b00,224):break
                c.step()
            else:raise AssertionError(('Rogue read bound',page,low,hex(c.pc)))
            expected=b['raw'][OFF(physical,high*256+low)]
            assert c.a==expected,(page,low,c.a,expected)
            assert m.rawtags[1:3]==[0xbe,0xe1]
            digest.update(bytes((expected,)));cases+=1
    return dict(byte_reads=cases,pages=224,all256_offsets=True,raw_SFX_and_music_view_complete=True,
        returned_bytes_SHA256=digest.hexdigest(),exact_frozen_original_data_view=True,
        publication_banks=sorted(m.published),
        forbidden_banks_rejected_before_mapping=True)


def main():
    raw=ROM.read_bytes();b=W.Symbols.bundle()
    q=dict(passed=False,input_SHA256=H(raw),source_only=True,Mesen=False,Git=False,ROM_writes=0,
        proposed_physical_banks=[14,18],proposed_bytes=16384,
        scope='Current initialized source contracts only. Old savestates, corrupted bank state, and new allocations are excluded.')
    try:
        q['ownership']=static(raw,b);print('METROID_OWNERSHIP_PASS',flush=True)
        q['selector']=selector(raw);print('METROID_SELECTOR_PASS',flush=True)
        q['samus_and_sfx']=fixtures(raw,b);print('METROID_SFX_PASS',flush=True)
        q['rogue_dawn']=rogue(raw,b);print('METROID_ROGUE_PASS',flush=True)
        assert ROM.read_bytes()==raw,'Installed ROM changed during proof; retry against new parent'
        for path,digest in q['ownership']['bindings'].items():assert H((ROOT/path).read_bytes())==digest
        q.update(passed=True,conclusion='Both complete imported banks have no current initialized consumer; 16384B is a source-proven reclamation candidate, not an installed allocation.',
            source_checker_SHA256=H(Path(__file__).read_bytes()))
    except BaseException as e:q['failure']=repr(e);raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('METROID_RECLAIM',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
