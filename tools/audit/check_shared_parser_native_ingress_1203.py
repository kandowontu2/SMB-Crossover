"""Current fixed-bridge/Clear ownership and admitted ingress, no output writer."""
from hashlib import sha256
from pathlib import Path
import compose_shared_parser_native_funding_1203 as C
import check_shared_tail_residency_1130 as R
import prince_cold_header_compact_1130 as Header
import profile_current_cpu_pages_1130 as P

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
ALIASES=(119,120,125,127)
START,END=0xe5cc,0xe5fd


def qualify(raw,candidate=None):
    raw=bytes(raw);image,proposal=C.prototype(raw,parser=False)
    assert candidate is None or bytes(candidate)==image
    assert H(Path(C.__file__).read_bytes())=='47ed2f0b6960610f0769450da6905a74d17362377d674705fcdb1ce3373eadcc'
    assert H(C.OLD_BRIDGE)=='496d063b486ebe5858784a53b2f06d0890eab5e65de02b7aac40405f9241ec5a'
    assert H(C.NEW_BRIDGE)=='a6a5d1f84a4bc5800050f0599f02eb3bef7ab3a1613cc4699c3bfbaf1d4a3526'
    for bank in ALIASES:
        assert raw[C.off(bank,START):C.off(bank,END)]==C.OLD_BRIDGE
        assert image[C.off(bank,START):C.off(bank,END)]==C.NEW_BRIDGE+C.CLEAR+b'\xea'
        assert image[C.off(bank,END):C.off(bank,END)+18]==raw[C.off(bank,END):C.off(bank,END)+18]
    bundle=P.W.Symbols.bundle()
    assert P.W.address(bundle,'RyuSourceBodyAfterBGBridge')==START
    assert P.W.address(bundle,'BillHotProject')==0x9237
    assert P.W.address(bundle,'ThPostNativeHot')==0xb438
    assert raw[C.off(126,0x9237):C.off(126,0x923f)]==bytes.fromhex('08488a489848a575')
    assert raw[C.off(126,0x92ce):C.off(126,0x92d5)]==bytes.fromhex('68a868aa682860')
    project=(ROOT/'src/bill_source_body.s').read_text().split('\nProject:\n',1)[1].split('\nXCeilHi:',1)[0]
    assert 'php\n  pha\n  phx\n  phy\n  lda Player_X_Position' in project
    assert 'jsr CachePrevious\n  ply\n  plx\n  pla\n  plp\n  rts' in project
    cache=(ROOT/'src/bill_source_body.s').read_text().split('\nCachePrevious:\n',1)[1].split('\n.popseg',1)[0]
    assert 'tsx' not in project+cache and '$010' not in project+cache
    assert raw[C.off(1,0xa173):C.off(1,0xa17a)]==bytes.fromhex('20cce5a5bdc940')
    assert raw[C.off(126,0x908b):C.off(126,0x908e)]==bytes.fromhex('20ddbf')
    assert image[C.off(126,0x908b):C.off(126,0x908e)]==bytes.fromhex('20ebe5')
    assert raw[C.off(2,0xbfdd):C.off(2,0xbfee)]==C.CLEAR
    clear=(ROOT/'tools/reference/native_parser_paired_shadow_1110.s').read_text()
    assert clear.count('jsr ClearFirst')==1 and '.assert *-ClearFirst=17' in clear
    assert 'bcs ClearFirst\n    rts' in clear
    # Actual source ancestry: the shared checkout's older bridge is not
    # mislabeled byte-exact. The retained native mirror composer authenticates
    # the current canonical49B and the explicit Thomas semantic rebind.
    mirror=(ROOT/'tools/audit/compose_smb2_postbg_mirror_1113.py').read_text()
    thomas=(ROOT/'tools/audit/prepare_thomas_natural_host_1031_v3.py').read_text()
    assert "text.replace('farcall HuAfterTerrainGate,jmp','farcall ThPostNativeHot,jmp')" in thomas
    assert C.OLD_BRIDGE.hex() in mirror
    near=[];relative=[];writers=[];indexed=[]
    for bank in range(128):
        q=raw[C.off(bank,0xa000):C.off(bank,0xa000)+8192]
        origin=0x8000 if bank==126 else 0xe000 if bank in ALIASES else 0xa000
        for i in range(8190):
            t=q[i+1]|q[i+2]<<8
            if q[i] in (0x20,0x4c,0x6c) and START<=t<END:near.append((bank,origin+i,q[i],t))
            if bank in ALIASES and q[i] in (0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                dest=origin+i+2+int.from_bytes(q[i+1:i+2],'little',signed=True)
                if START<dest<END and not START<=origin+i<END:relative.append((bank,origin+i,dest))
            if t==0x5117 and q[i] in (0x8d,0x8e,0x8c):writers.append((bank,i))
            if q[i] in (0x9d,0x99) and 0x5018<=t<=0x5117:indexed.append((bank,i,t,q[i]))
    assert near==[(1,0xa173,0x20,START),(47,0xa5dd,0x20,0xe5fb)]
    assert not relative
    asset=(ROOT/'audio/expanded/playlist-08.bin').read_bytes()
    assert raw[C.off(47,0xa000):C.off(47,0xa000)+8192]==asset
    assert writers==R.E_STORES and indexed==R.INDEXED_ALIASES
    assert raw[C.off(74,0xbc71):C.off(74,0xbc79)]==bytes((120,120,120,119,120,120,119,119))
    for bank,at in writers:
        context=raw[16+bank*8192+at-2:16+bank*8192+at+3]
        if (bank,at)==(74,0x1b93):assert context==bytes.fromhex('09808d1751')
        else:assert context==bytes.fromhex('a9fd8d1751') if (bank,at)==(125,0x1b61) else context==bytes.fromhex('a9ff8d1751')
    rda=[]
    for name,count,bo,ho in R.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127 in ALIASES and raw[ho+i]&31==5:rda.append((name,i))
    assert not rda
    public=raw[C.off(79,0xa000):C.off(79,0xa000)+8192]
    for row in range(144):
        ix=public[0x1975+row];target=public[0x18e5+row]|public[0x1a05+ix]<<8
        assert not START<=target<END
    chunks=Header.extract(raw)[0]
    assert Header.extract(image)==Header.extract(raw)
    for chunk in chunks:
        for i in range(len(chunk)-2):
            assert not (chunk[i] in (0x20,0x4c,0x6c) and START<=chunk[i+1]|chunk[i+2]<<8<END)
    samples=[]
    def table(name,n):
        at=P.W.location(bundle,name);return raw[at:at+n]
    banks,starts=table('S2AudioSampleBank',8),table('S2AudioSampleStart',8)
    lengths=table('S2AR8349',9)
    for i in range(8):
        lo=0xc000+starts[i]*64;hi=lo+lengths[i+1]*16+1
        assert banks[i] in(119,120) and lo>=0xf140 and hi<=0x10000
        at=C.off(banks[i],lo)
        assert raw[at:at+hi-lo]==image[at:at+hi-lo]
        samples.append(dict(bit=i,bank=banks[i],half_open=[lo,hi],SHA256=H(raw[at:at+hi-lo])))
    paths=(__file__,C.__file__,R.__file__,Header.__file__,P.__file__,
        ROOT/'src/player.s',ROOT/'src/bill_source_body.s',
        ROOT/'tools/reference/native_parser_paired_shadow_1110.s',
        ROOT/'tools/audit/compose_smb2_postbg_mirror_1113.py',
        ROOT/'tools/audit/prepare_thomas_natural_host_1031_v3.py',
        ROOT/'docs/qa/allocations/smb2-postbg-mirrors-1113.json',
        ROOT/'src/smb2_roster_audio_writers.inc',ROOT/'audio/expanded/playlist-08.bin')
    return dict(passed=True,source_ingress_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        actual_bridge_caller=[1,0xa173,0xa176],actual_clear_caller=[126,0x908b,0x908e],
        bridge49_SHA256=H(C.OLD_BRIDGE),compact31_SHA256=H(C.NEW_BRIDGE),
        fixed_aliases=list(ALIASES),E5117_writer_count=len(writers),
        false_near_lead='Physical47:A5DD is immutable playlist-08 bytes, not JSR.',
        external_relative_public144_private4_control_interiors=[],RDA224_page5=[],
        SMB2_DMC_samples=samples,all_private_packets_metadata_cookies_and_CHR_exact=True,
        clear17_relocated_byte_exact=True,BillBodyCall_E5FD_entry_18B_exact=True,
        ABI='Project saves entryP/A/X/Y; incomingA is only saved/restored, all functional use starts withLDAPlayerX. CachePrevious has no frame-relative read. Caller callback and changed4Bshallower Project/ISR are a separate CPU stage.',
        grant='The1113 allocation grants only its historical6operand repair; this component requires a new explicit49B×4 source lease and qualification, not padding ownership inferred from it.',
        limits=['Admitted current source/caller/mapper and published descriptor domains; arbitrary corrupted/synthesized pointers or new executable packets are excluded.',
            'No arbitrary normal-ready invocation of the busyMain bridge is fabricated; the CPU checker records actualND and marker state.',
            'Byte-identical Clear alias fixtures are source supplements, not natural active-DMC-controller routes.'],
        source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes()) for p in paths})
