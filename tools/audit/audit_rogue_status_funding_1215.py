"""Scoped normal-producer funding proposal for live public144 row138.

No production transform or lease is granted. The proposed29-byte leaf keeps
the complete seven-glyph A0 writer and every message's public ABI. Only the
redundant authentication/foreign transport is removed under the existing
guarded HuStatusName→row138 producer contract.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json,zipfile,re
from py65.devices.mpu6502 import MPU
import audit_prg111_ui_funding_1214 as Ledger

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
BANK,START,END=121,0xbc99,0xbcd3
OLD=bytes.fromhex('08482060ad90186828c900d0119848a006b9ccbc99ba048810f768a8a9006068288d6a01a9248d6c01a9a98d6d01a9fc4c5a011b18101e0e2424')
NEW=bytearray(OLD[9:31]+OLD[-7:]);NEW[9:11]=(START+22).to_bytes(2,'little');NEW=bytes(NEW)
assert len(OLD)==58 and len(NEW)==29


def authored():
    name='arthur-physical-clock-v2/joint/union.s'
    with zipfile.ZipFile(ROOT/'build/_recovery/legacy-sources-2026-10-31.zip')as z:
        index={r['path']:r for r in json.loads(z.read('index.json'))};row=index[name];text=z.read('objects/'+row['sha256']).decode()
    targets=re.findall(r'<([A-Za-z0-9_]+)',text.split('HuLo:',1)[1].split('HuHi:',1)[0])
    assert len(targets)==144 and targets[138]=='RdUiStatus'
    assert re.search(r'\.proc Hu(?:StatusName|Status)\n sta SafecallA_SMC\+1\n php\n tya\n pha\n ldy #30\n jmp HuCommon',text)
    return dict(path=name,SHA256=row['sha256'],authored_row138=targets[138],role=30,bias=108,
        source='raw2 and RdVariant1 select the fourth36-entry group; HuStatusName is role30.')


def static(raw):
    assert raw[off(BANK,START):off(BANK,END)]==OLD
    bank=raw[off(79,0xa000):off(79,0xa000)+8192];targets=[]
    for i in range(144):
        ix=bank[0x1975+i];tag=bank[0x1a33+ix];pc=bank[0x18e5+i]|bank[0x1a05+ix]<<8
        if tag&127==121 and START<=pc<END:targets.append((i,tag,pc))
    assert targets==[(138,249,START)]
    guard=bytes.fromhex('c902d00eadee5fc901d0159818696ca8d00ec918d00a98186924a898186924a8b9e5b88d6c01b975b9a8b905ba8d6d01b933ba8d620168a8284c5d01')
    assert raw[off(79,0xb87c):off(79,0xb8b8)]==guard
    assert raw[off(BANK,0xad60):off(BANK,0xad72)]==bytes.fromhex('ad0260c902d009adee5fc901d00238601860')
    assert raw[off(79,0xb7e0):off(79,0xb7eb)]==bytes.fromhex('8d6a01089848a01e4c40b8')
    # The only indexed data reference into the58B interval is its own seven
    # glyphs, with exactY6..0. No external direct/interior control entry.
    code=raw[off(121,0xa000):off(121,0xa000)+8192];direct=[];operands=[]
    ops={0x20,0x4c,0x6c,0x0d,0x1d,0x19,0x2d,0x3d,0x39,0x4d,0x5d,0x59,0x6d,0x7d,0x79,0x8d,0x9d,0x99,0xad,0xbd,0xb9,0xcd,0xdd,0xd9,0xed,0xfd,0xf9,0x8c,0xac,0xbc,0xcc,0x8e,0xae,0xbe,0xec,0x2c,0x0e,0x1e,0x2e,0x3e,0x4e,0x5e,0x6e,0x7e,0xce,0xde,0xee,0xfe}
    for i in range(8190):
        target=code[i+1]|code[i+2]<<8
        if code[i]in(0x20,0x4c,0x6c)and START<=target<END:direct.append((0xa000+i,target))
        if code[i]in ops and target>=0x8000 and START&8191<=target&8191<END&8191:
            operands.append((0xa000+i,code[i],target));assert START<=0xa000+i<END
    assert not direct and operands==[(0xbcaa,0xb9,0xbccc)]
    indexed=[];indexed_ops={0x19,0x1d,0x39,0x3d,0x59,0x5d,0x79,0x7d,0x99,0x9d,0xb9,0xbd,0xd9,0xdd,0xf9,0xfd,0xbc,0xbe}
    for i in range(8190):
        target=code[i+1]|code[i+2]<<8
        if code[i]in indexed_ops and START-255<=target<END:indexed.append((0xa000+i,code[i],target))
    assert indexed==[(0xbbc0,0xbc,0xbc21),(0xbbc6,0xdd,0xbc2a),(0xbc06,0x79,0xbc33),(0xbc09,0x7d,0xbc3d),(0xbc5d,0xb9,0xbc89),(0xbcaa,0xb9,0xbccc)]
    assert raw[off(121,0xbbbe):off(121,0xbbce)]==bytes.fromhex('a208bc21bcb9af04dd2abcd055ca10f2')
    assert raw[off(121,0xbbf0):off(121,0xbc0c)]==bytes.fromhex('aeb804e003b029acb904c00ab022adba04c90ab01b187933bc7d3dbc')
    assert raw[off(121,0xbc5b):off(121,0xbc69)]==bytes.fromhex('a000b989bc9db204e8c8c010d0f4')
    frc=bytes.fromhex('a9998d6c01a9bc8d6d01a9f9');assert raw[16:1048592].find(frc)<0
    # Exact former18-byte native direct hook has been withdrawn; its original
    # fallback now targets FC:A924. It is not an alternate F9 status ingress.
    old_native=bytes.fromhex('8d6a01a9248d6c01a9a98d6d01a9fc4c5a01')
    assert raw[off(93,0xa445):off(93,0xa445)+18]==old_native
    rda=[]
    for kind,count,bo,ho in Ledger.Residency.RDA_TABLES:
        for i in range(count):
            if raw[bo+i]&127==121:
                rda.append([kind,i,raw[ho+i]]);assert raw[ho+i]!=START>>8
    # Rebind every current active54 score, including exact aliases29/47.
    bias=json.loads((ROOT/'docs/qa/music-bias-1213.json').read_bytes())
    inherited=json.loads((ROOT/'docs/qa/kirby-bank-lease-review-1211.json').read_bytes())
    assert H((ROOT/'docs/qa/kirby-bank-lease-review-1211.json').read_bytes())==Ledger.Host.REVIEW_SHA
    a={r['id']:r for r in inherited['records']};b={r['id']:r for r in bias['rows']};base=off(38,0xc0fc);scores=[]
    for i in range(66):
        if i in Ledger.RETIRED:continue
        alias={29:0,47:38}.get(i,i);row=b.get(alias,a[i]);tag=raw[base+i];pc=raw[base+66+i]|raw[base+132+i]<<8
        at=off(tag&127,pc);end=at+row['bytes'];assert H(raw[at:end])==row.get('encoded',row.get('SHA256'))
        assert not Ledger.overlap(at,end,off(BANK,START),off(BANK,END));scores.append([i,tag,pc,row['bytes']])
    assert len(scores)==54
    return dict(passed=True,sole_public144_entry=targets,exact_HuCommon_guard_SHA256=H(guard),same_predicate_WxEnabled_pure=True,
        outside_direct_entries=direct,absolute_operand_leads=operands,current_FRC_macro_entries=[],RDA224_rows_in_bank121=rda,
        all_indexed_near_span_leads=indexed,indexed_source_domains=[['Offsets',0xbc21,0xbc2a],['Values',0xbc2a,0xbc33],
            ['Tens',0xbc33,0xbc3d],['Hundreds',0xbc3d,0xbc40],['full16_menu_name',0xbc89,0xbc99],['old7_status_name',0xbccc,0xbcd3]],
        indexed_bounds='Exact X8..0 lookup loop; explicit X<3/Y<10 checks before digit lookups; exact Y0..15 menu-name loop; own Y6..0 status loop. The preceding full16 name cannot read BC99 or the released tail.',
        active54_scores=scores,old_native_direct_hook_withdrawn=True,
        private_glyph_reader='OwnBCAA LDABCCC,Y; exactY6..0 loop. New29B leaf moves those same seven glyphs toBCAF..BCB6 and reads no released byte.',
        normal_contract='Initialized typed published callbacks: row138 is dispatched only from exact raw2/RdVariant1. No arbitrary synthesized F9 pointers, corrupted registers/tables or stale savestate promise. Broader direct foreign calls are not included.')


def primitive(raw):
    memories=[];cpus=[]
    for code in(OLD,NEW):
        m=[0]*65536;m[0xa000:0xc000]=raw[off(BANK,0xa000):off(BANK,0xa000)+8192];m[START:START+len(code)]=code
        m[0x6002]=2;m[0x5fee]=1;memories.append(m);cpus.append(MPU(memory=m))
    cases=0
    for message in range(256):
        for bits in range(64):
            # HuStatusName's PHP/PLP wrapper establishes both softwareB/U
            # bits before the callback; all six physical flags are varied.
            p=0x30|(bits&15)|((bits&16)<<2)|((bits&32)<<2)
            for x,y in((0,0),(1,30),(0x55,0xa3),(255,255)):
                out=[]
                for c,m in zip(cpus,memories,strict=True):
                    m[0x4ae:0x503]=[(i*31+message)&255 for i in range(0x55)]
                    c.a,c.x,c.y,c.p,c.sp,c.pc=message,x,y,p,224,START;c.stPushWord(0x5aff)
                    for steps in range(160):
                        if c.pc==0x5b00:break
                        c.step()
                    else:raise AssertionError(('Status leaf bound',message,p,x,y,c.pc))
                    out.append(((c.a,c.x,c.y,c.p,c.sp),bytes(m[0x4ae:0x503])))
                assert out[0]==out[1],('Complete eligible status ABI/queue',message,p,x,y,out)
                cases+=1
    return dict(passed=True,cases=cases,messages=256,physical_flags=64,XY_cases=4,AXYP_SP_and_complete_live_VRAM_queue_exact=True,
        A0_seven_glyph_writes_preserved=True,foreign_scope='Not elided on assumption of global canonical overwrite; redundant authentication is discharged only by sole current guarded row138 ingress.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();raw=ROM.read_bytes()
    q=dict(passed=False,parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,
        production_transform=False,allocation_granted=False,original_span=[BANK,START,END],original_SHA256=H(OLD),
        proposed_active_span=[BANK,START,START+len(NEW)],proposed_released_span=[BANK,START+len(NEW),END],
        proposed_active_code=NEW.hex(),released_bytes=29,authored=authored(),static=static(raw),primitive=primitive(raw),
        remaining='Actual current HuStatusName and native status/queue consumer tests, reached-head NMI/IRQ, and explicit root grant before any tail reuse. No full58 retirement claim.')
    q['passed']=True;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Rogue_status_partial_funding_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('ROGUE_STATUS_FUNDING '+json.dumps(dict(released_bytes=29,cases=q['primitive']['cases'],source_qualified=False,grant=False)),flush=True)


if __name__=='__main__':main()
