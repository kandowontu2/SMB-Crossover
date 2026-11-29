"""Settle real exposed ledges through Prince's original support/origin path.

The original hoist script is unchanged. Only a misaligned logical standing
anchor can request an exposed native roof. Original moving-platform support
has precedence, the old running caller retains its own admission, and both
head rows must be clear. The compact header funds the existing-code reuse.
"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import prince_cold_header_compact_1130 as Header

H = lambda data: sha256(data).hexdigest()
PARENT = 'f7e26f1e35ff981c8450109d8c065d6fb08cd3480073c83d994c46c7e7017d9e'
CANDIDATE = '20539f80011df9e475fcd7b48432a87cef7f696779da858a59d5ad0138a0c628'
PARENT_PATH = Path('build/shared-ff-validation-1130/candidate.nes')
PART_HASHES = (
    '82cdbd9b7da92e75726505ce5eee8a6a14ebbfae62e44c26e2a2bf7afe2ac502',
    'f111e2298140ff97ccff23659759d6a8db610a2619fc86dbb098298291634d29',
    '41fb06488732d906be4d526bdb2f14c09348b125947bd7b6bcf6f4406547b3c1',
    'c45e73997bb1834cd67e9706ad31a79770519b251dda07aa0e4b4c70d38aa741',
)

# All offsets below are in the decoded exclusive RAM1 stream. The two BRKs
# in LEGACY are unreachable padding and the existing mutable ABA9 Up latch.
LEGACY = bytes.fromhex(
    'ad16c6c901d01aad18c6c901d013a5a449010d85c0d00a20c8a690054cf0a600001860')
STRONG = bytes.fromhex(
    '2084a0b01b2021a0f0172041a2d012a5a449010d85c00d87c0d006209fa6f00160')
SYNC_OLD = bytes.fromhex(
    '8d86c038e903ed11c68d89c0a9008d87c0e9008d8ac0ad11c68d8bc02012c3')
SYNC_NEW = bytes.fromhex(
    'a8a9128d6c01a9af8d6d01a9d2205a014c2da0ad88c069fd4d84c0290f6000')
EDITS = (
    (0x009, bytes.fromhex('2084a0'), bytes.fromhex('207ca6')),
    (0x00E, SYNC_OLD, SYNC_NEW),
    (0x646, bytes.fromhex('207ca6'), bytes.fromhex('2089ab')),
    (0x67C, bytes.fromhex(
        'ad16c6c901d01aad18c6c901d013a5a4c901d00dad85c0d00820c8a690034cf0a6'), STRONG),
    (0x733, bytes.fromhex('9838e910900da8'), bytes.fromhex('20dda4b00e3860')),
    (0xB89, bytes(35), LEGACY),
)
NATIVE_OFFSET = 675618  # logical D2 / physical52, AF12
NATIVE_OLD = bytes.fromhex(
    '08482000a090034c30af68288d6a01a9ba8d6c01a9b28d6d01a9c54c5a01682838')
NATIVE_NEW = bytes((0x98,)) + SYNC_OLD + bytes((0x60,))
assert len(NATIVE_OLD) == len(NATIVE_NEW) == 33
assert len(SYNC_OLD) == len(SYNC_NEW) == 31
assert len(STRONG) == 33 and len(LEGACY) == 35 and LEGACY[32] == 0


extract = Header.extract
compatibility = Header.compatibility


def components(raw, base_parts=None, reverse=False):
    parts = tuple(Header.extract(raw)[0] if base_parts is None else base_parts)
    assert tuple(map(H, parts[:3])) == PART_HASHES[:3], 'Prince source siblings'
    private = bytearray(parts[3])
    if not reverse:
        assert H(private) == PART_HASHES[3], 'Current early-Up private parent'
    for at, old, new in EDITS:
        before, after = (new, old) if reverse else (old, new)
        assert len(before) == len(after)
        assert private[at:at+len(before)] == before, hex(0xA000+at)
        private[at:at+len(before)] = after
    if reverse:
        assert H(private) == PART_HASHES[3], 'Exact original private reconstruction'
    result = (*parts[:3], bytes(private))
    return result, dict(
        private_bytes=len(private), private_SHA256=H(private),
        spans=[dict(bank=1, start=0xA000+at, bytes=len(old)) for at, old, _ in EDITS],
        original_run_caller=0xA646, relocated_run=0xAB89,
        original_platform_first=0xA084, import_support=0xA67C,
        logical_guard=0xA021, preserved_Up_latch=0xABA9,
        positive_sync=[0xD2, 0xAF12, len(NATIVE_NEW)],
        current_previous_foot_band=[0, 3], clear_head_rows=2,
        original_source_action_script_unchanged=True, native_X_unchanged=True)


def native(raw, reverse=False):
    before, after = (NATIVE_NEW, NATIVE_OLD) if reverse else (NATIVE_OLD, NATIVE_NEW)
    assert raw[NATIVE_OFFSET:NATIVE_OFFSET+33] == before, 'Retired D2 lease preimage'
    return raw[:NATIVE_OFFSET] + after + raw[NATIVE_OFFSET+33:]


def compose(raw):
    assert H(raw) == PARENT, 'Delivered FF/shared parent'
    compact = Header.compose(raw)
    parts, _ = components(compact)
    image = native(Header.repack(compact, parts, compact=True))
    assert Header.inspect(image)['compact']
    assert Header.extract(image)[3] == 48125
    assert inverse(image) == raw
    if CANDIDATE:
        assert H(image) == CANDIDATE
    return image


def inverse(image):
    # Expanding the full changed packet first would exceed its carrier.
    assert Header.inspect(image)['compact'], 'Floor candidate must stay compact'
    original_parts, _ = components(image, reverse=True)
    compact_parent = Header.repack(native(image, reverse=True), original_parts, compact=True)
    restored = Header.inverse(compact_parent)
    assert H(restored) == PARENT
    return restored


def static_extents(image):
    private = Header.extract(image)[0][3]
    return tuple((1, at, private[at:at+len(new)]) for at, _, new in EDITS) + (
        (0xD2, 0xF12, image[NATIVE_OFFSET:NATIVE_OFFSET+33]),)


@contextmanager
def legacy_observer():
    """Read compact parts directly through historical Loader.extract callers.

    This is a reader adapter. Historical repackers/inverses are deliberately
    not a compatibility route; they may expand a full carrier prematurely.
    """
    import prince_private_first_1129 as Legacy
    with patch.object(Legacy, 'extract', Header.extract), \
         patch.object(Legacy.Pipe, 'extract', Header.extract):
        yield


def _model(raw, parts):
    import prince_brick_up_inline_1130 as Frozen
    N, mem = Frozen.Contact.model(parts, edge=1280)
    mem.bundle = dict(mem.bundle, raw=raw)
    for window, tag in enumerate(mem.rawtags.copy()):
        if tag & 128:
            mem.raw_page(window, tag)
    return N, mem


def _call(N, mem, entry, bank=1, carry=1):
    mem.raw_page(1, bank)
    mem.raw_page(2, 2)
    N.put(mem, CurrentBank=bank, CurrentBankC=2)
    cpu = N.NesMPU(memory=mem, pc=entry)
    cpu.sp, cpu.p, cpu.a, cpu.x, cpu.y = 224, 0x30 | carry, 83, 71, 109
    cpu.stPushWord(0x5AFF)
    hits = 0
    for _ in range(50000):
        if cpu.pc == 0x5B00:
            break
        hits += int(cpu.pc == 0xA69F and mem.rawtags[1] == 1)
        assert mem[cpu.pc], (hex(cpu.pc), mem.rawtags)
        cpu.step()
    else:
        raise AssertionError(('Source CPU bound', hex(cpu.pc), mem.rawtags))
    assert cpu.sp == 224
    return cpu, hits


def _snapshot(mem):
    r = mem.ram[2]
    return dict(native_X=mem[0x75]+256*mem[0x5C], native_Y=mem[0xBD],
        native_high=mem[0xA4], ground=mem[0x1E], source_Y=r[0x611],
        origin=int.from_bytes(r[0x89:0x8B], 'little'),
        foot=int.from_bytes(r[0x84:0x86], 'little'),
        previous=int.from_bytes(r[0x86:0x88], 'little'), last_Y=r[0x8B],
        action=r[0x616], pose=r[0x617], mode=r[0x618])


def focused_check(parent, image):
    before, after = Header.extract(parent)[0], Header.extract(image)[0]
    N, seed = _model(parent, before)
    for at, value in ((0x6002,38),(0xF,8),(0x764,0),(0x761,0),(0x74A,0),
                      (0x777,0),(0x754,5),(0x753,1)):
        seed[at] = value
    seed.ram[2][0xAB] = 167
    seed.ram[2][0x6CF] = 4
    for i in range(6):
        seed[0x10+i] = 0
    N.put(seed, Player_X_Position=220, Player_PageLoc=4, Player_Y_Position=113,
          Player_Y_HighPos=1, Player_State=2, Player_Y_Speed=0)
    false_cases = ({},{0x6002:37},{0xF:7},{0x777:1},{0x754:4},{0x753:0},
                   {0xC0AB:0},{0xC6CF:0},{0xA4:0},{0x1E:1},{0x8E:1})
    for carry in (0,1):
        for changes in false_cases:
            m = N.fork(seed)
            for at, value in changes.items():
                m[at] = value
            cpu, _ = _call(N, m, 0xA084, carry=carry)
            assert cpu.p & 1 == 0, (carry, changes)
    m = N.fork(seed)
    m.ram[1][:len(after[3])] = after[3]
    m.raw_page(1,1)
    m.raw_page(2,2)
    cpu = N.NesMPU(memory=m)
    for delta in range(256):
        for foot in range(256):
            m.ram[2][0x88], m.ram[2][0x84] = delta, foot
            cpu.pc, cpu.sp, cpu.p = 0xA021, 224, 0x30
            cpu.stPushWord(0x5AFF)
            for _ in range(5):
                cpu.step()
            assert (cpu.pc, cpu.sp) == (0x5B00,224)
            assert bool(cpu.p & 2) == (((foot-delta+3)&15) == 0)
    projections = {}
    for facing in (0,255):
        for pose in range(1,239):
            m = N.fork(seed)
            m.ram[2][0x611],m.ram[2][0x615],m.ram[2][0x617],m.ram[2][0x88] = 128,facing,pose,99
            _call(N,m,0xBD06,3)
            if m.ram[2][0x88] != 99:
                projections[facing,pose] = m.ram[2][0x88]
    aligned = []
    for action, pose in ([(0,15)]+[(1,p)for p in range(1,15)]+
                         [(42,p)for p in range(121,133)]):
        d = projections[255,pose]
        foot = 205 + (d if d < 128 else d-256)
        pair = []
        for changed in (False,True):
            m = N.fork(seed)
            if changed:
                m.ram[1][:len(after[3])] = after[3]
            m.ram[2][0x611] = 128
            m.ram[2][0x615:0x619] = bytes((255,action,pose,0 if action==0 else 1))
            m.ram[2][0x88:0x8C] = bytes((d,77,0,128))
            m.ram[2][0x84:0x88] = foot.to_bytes(2,'little')*2
            N.put(m,Player_Y_Position=foot-32,Player_State=0 if foot==208 else 2)
            cpu,hits = _call(N,m,0xA000)
            pair.append((cpu.processorCycles,hits,_snapshot(m)))
        assert pair[0][2] == pair[1][2] and pair[1][1] == 0
        aligned.append(dict(action=action,pose=pose,delta=d,
            before=pair[0][0],after=pair[1][0],static_queries=pair[1][1]))
    cases = ({},{'sy':0,'origin':142},{'sy':255,'origin':0xFF8F},
        {'foot':401,'origin':333,'native_high':2},{'previous':401},{'native_high':0},
        {'tile':0},{'lower':0x51},{'upper':0x51},{'action':3},{'action':10},
        {'pose':14},{'mode':1},{'foot':148,'sy':68})
    rows=[]
    for kw in cases:
        pair=[]
        for changed in (False,True):
            m=N.fork(seed)
            foot,sy,origin=kw.get('foot',145),kw.get('sy',65),kw.get('origin',77)
            N.put(m,Player_Y_Position=(foot-32)&255,Player_Y_HighPos=kw.get('native_high',1))
            m.ram[2][0x611]=sy
            m.ram[2][0x615:0x619]=bytes((255,kw.get('action',0),kw.get('pose',15),kw.get('mode',0)))
            m.ram[2][0x84:0x86]=foot.to_bytes(2,'little')
            m.ram[2][0x86:0x88]=kw.get('previous',foot).to_bytes(2,'little')
            m.ram[2][0x88]=3
            m.ram[2][0x89:0x8B]=origin.to_bytes(2,'little')
            m.ram[2][0x8B]=sy
            def block(x,y):
                return 0x300+((x//256)&1)*208+((y-32)//16)*16+((x//16)&15)
            for x in range(1232,1280,16):
                m[block(x,144)]=kw.get('tile',0xC4 if x==1248 else 0x51)
                m[block(x,128)]=kw.get('lower',0)
                m[block(x,112)]=kw.get('upper',0)
            if changed:
                m.ram[1][:len(after[3])]=after[3]
                m.bundle=dict(m.bundle,raw=image)
            _call(N,m,0xA000)
            _call(N,m,0xC383,3)
            pair.append(_snapshot(m))
        positive=not kw or ('sy'in kw and kw.get('foot',145)==145)
        if positive:
            assert pair[1]['foot']==144 and pair[1]['native_Y']==112
            assert pair[1]['source_Y']==kw.get('sy',65)
        else:
            assert pair[0]==pair[1],(kw,pair)
        rows.append(dict(case=kw,old=pair[0],new=pair[1]))
    return dict(passed=True,actual_false_C0_cases=2*len(false_cases),
        machine_guard_Foot_Delta_pairs=65536,actual_pose_projection_pairs=len(projections),
        actual_delta_values=sorted(set(projections.values())),aligned=aligned,geometry=rows,
        scope='Actual current instructions/mapper/C312; full native Main and Mesen separate')


def full_main_check(image):
    """Actual menu/cold/normal-NMI Main; translated terrain is explicit fixture data."""
    import check_prince_cold_header_compact_1130 as Cold
    N = Cold.N
    ready, cold = Cold.cold_seed(image)

    class Trace:
        def __init__(self):
            self.static = self.import_static = self.platform = self.sync = 0
        def run(self, cpu, stop):
            for _ in range(2500000):
                if (cpu.pc,cpu.sp) == stop:
                    return
                m = cpu.memory
                if m.rawtags[1] == 1:
                    self.static += int(cpu.pc == 0xA69F)
                    if cpu.pc == 0xA69F:
                        lo=m[0x100+((cpu.sp+1)&255)]
                        hi=m[0x100+((cpu.sp+2)&255)]
                        self.import_static += int((lo+256*hi+1)&65535 == 0xA69A)
                    self.platform += int(cpu.pc == 0xA67F and cpu.p & 1 != 0)
                self.sync += int(m.rawtags[1] == 0xD2 and cpu.pc == 0xAF12)
                assert m[cpu.pc], ('Actual floor Main BRK',hex(cpu.pc),m.rawtags)
                cpu.step()
            raise AssertionError(('Actual floor Main bound',hex(cpu.pc)))

    def step(m,pad):
        trace = Trace()
        cycles,nmi = Cold.B.main_step(m,pad,trace)
        state = _snapshot(m)
        state.update(HP=m.ram[2][0x6CF],lives=N.get(m,'NumberofLives'),
            static=trace.static,platform=trace.platform,sync=trace.sync,
            import_static=trace.import_static,
            Main_cycles=cycles,NMI_cycles=nmi)
        return state

    def terrain(m, lower=0, upper=0):
        for at in range(0x300,0x4A0):
            m[at] = 0
        for page in range(2):
            for row in (11,12):
                for col in range(16):
                    m[0x300+page*208+row*16+col] = 0x54
        for x,tile in ((48,0x51),(64,0xC4),(80,0x51)):
            m[0x300+7*16+x//16] = tile
            m[0x300+6*16+x//16] = lower
            m[0x300+5*16+x//16] = upper

    def bad_state(m):
        terrain(m)
        N.put(m,Player_X_Position=60,Player_PageLoc=0,Player_Y_Position=113,
            Player_Y_HighPos=1,Player_State=2,Player_Y_Speed=0,
            Player_X_Speed=0,ScrollLock=1)
        r=m.ram[2]
        r[0x60F:0x611]=(68).to_bytes(2,'little')
        r[0x611]=65
        r[0x615:0x619]=bytes((255,0,15,0))
        r[0x84:0x88]=(145).to_bytes(2,'little')*2
        r[0x88:0x8C]=bytes((3,77,0,65))

    stable=N.fork(ready)
    bad_state(stable)
    neutral=[step(stable,0) for _ in range(30)]
    assert all((s['native_X'],s['native_Y'],s['origin'],s['foot'],s['previous'],s['ground'])
               ==(60,112,76,144,144,0)for s in neutral)
    assert sum(s['import_static']for s in neutral)==1
    assert sum(s['sync']for s in neutral)==1
    print('FLOOR_FULL_MAIN neutral30 PASS',flush=True)
    departures=[]
    for pad in (1,2):
        m=N.fork(stable)
        rows=[]
        for age in range(128):
            row=step(m,pad)
            row['age']=age
            rows.append(row)
        assert all(s['origin']==76 and s['HP']==neutral[-1]['HP'] and
                   s['lives']==neutral[-1]['lives']for s in rows),(pad,rows[-8:])
        assert (max(s['native_X']for s in rows)>96 if pad==1 else
                min(s['native_X']for s in rows)<35),(pad,rows[-8:])
        assert max(s['native_Y']for s in rows)>=144,(pad,rows[-8:])
        events=[rows[0]]
        for previous,current in zip(rows,rows[1:]):
            if ((previous['action'],previous['mode'],previous['ground']) !=
                (current['action'],current['mode'],current['ground']) or current['age']%16==0):
                events.append(current)
        departures.append(dict(pad=pad,updates=len(rows),final=rows[-1],
            native_X_range=[min(s['native_X']for s in rows),max(s['native_X']for s in rows)],
            native_Y_range=[min(s['native_Y']for s in rows),max(s['native_Y']for s in rows)],
            origin_values=sorted(set(s['origin']for s in rows)),trace=events[-48:]))
        print('FLOOR_FULL_MAIN departure '+str(pad)+' '+json.dumps({
            k:v for k,v in departures[-1].items()if k!='trace'}),flush=True)

    # Seed the existing authored helper, then let the stock constructor,
    # collision producer, actor movement and complete Main execute normally.
    platform=N.fork(ready)
    N.put(platform,Player_X_Position=248,Player_PageLoc=3,Player_Y_Position=162,
        Player_Y_HighPos=1,Player_State=2,Player_Y_Speed=1,Player_X_Speed=0,
        ScreenLeft_X_Pos=192,ScreenLeft_PageLoc=3,ScreenRight_X_Pos=191,
        ScreenRight_PageLoc=4,ScrollLock=1,ObjectOffset=5)
    for i in range(6):
        platform[Cold.W.address(platform.bundle,'Enemy_Flag')+i]=0
    for name,value in (('Enemy_Flag',1),('Enemy_ID',37),('Enemy_State',0),
                       ('Enemy_PageLoc',3),('Enemy_X_Position',240),
                       ('Enemy_Y_Position',192),('Enemy_Y_HighPos',1)):
        platform[Cold.W.address(platform.bundle,name)+5]=value
    N.invoke(platform,'CheckpointEnemyID',x=5)
    platform[Cold.W.address(platform.bundle,'Enemy_BoundBoxCtrl')+5]=6
    platform[Cold.W.address(platform.bundle,'PlatformCollisionFlag')+5]=255
    N.invoke(platform,'GetPlayerOffscreenBits',x=0)
    N.invoke(platform,'RelativePlayerPosition',x=0)
    N.invoke(platform,'BoundingBoxCore',x=0,y=0)
    N.invoke(platform,'RunLargePlatform',x=5)
    top=N.get(platform,'Enemy_Y_Position',5)
    assert N.get(platform,'Player_State')==0
    assert N.get(platform,'PlatformCollisionFlag',5)==5
    r=platform.ram[2]
    r[0x60F:0x611]=(1024).to_bytes(2,'little')
    r[0x611]=top-79
    r[0x615:0x619]=bytes((255,0,15,0))
    r[0x84:0x88]=(top+1).to_bytes(2,'little')*2
    r[0x88:0x8C]=bytes((3,77,0,top-79))
    ride=[]
    for age in range(32):
        row=step(platform,0)
        row.update(age=age,platform_Y=N.get(platform,'Enemy_Y_Position',5),
            collision=N.get(platform,'PlatformCollisionFlag',5))
        ride.append(row)
    assert sum(s['platform']for s in ride)>0 and sum(s['sync']for s in ride)>0,ride
    assert all(s['HP']==ride[0]['HP'] and s['lives']==ride[0]['lives']for s in ride)
    assert max(s['platform_Y']for s in ride)>min(s['platform_Y']for s in ride)
    assert all(s['collision']==5 and s['ground']==0 and
               s['native_Y']+32==s['platform_Y'] and
               0<=s['foot']-s['platform_Y']<=1 for s in ride),ride
    print('FLOOR_FULL_MAIN platform '+json.dumps(dict(
        first=ride[0],last=ride[-1],updates=len(ride))),flush=True)
    return dict(passed=True,cold=cold,fixture='Native terrain row48..96 atY144 after real ordinary cold',
        neutral_updates=len(neutral),neutral_first=neutral[0],neutral_final=neutral[-1],
        neutral_one_static_query=True,neutral_origin_values=[76],departures=departures,
        platform_actor=dict(ID=37,stage='1-1',left=1008,initial_top=192,width=48,
                            constructor='CheckpointEnemyID',updates=ride),
        scope='Actual native normal-NMI/full Main after declared geometry/actor fixtures; no natural route or Mesen claim')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent',type=Path,default=PARENT_PATH)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    parent=args.parent.read_bytes()
    image=compose(parent)
    proof=focused_check(parent,image)
    proof['full_Main']=full_main_check(image)
    cookie=Header.Packet.COOKIE
    native_diffs=[i for i,(a,b)in enumerate(zip(parent[:16+128*8192],image[:16+128*8192]))if a!=b]
    assert all(cookie<=i<cookie+16 or NATIVE_OFFSET<=i<NATIVE_OFFSET+33 for i in native_diffs)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),header_source_SHA256=H(Path(Header.__file__).read_bytes()),
        payload_bytes=Header.extract(image)[3],spare=Header.CAPACITY-Header.extract(image)[3],
        components=components(image,reverse=True)[1],inverse_exact=inverse(image)==parent,
        native_diffs_only_owned_lease_and_cookie=native_diffs,
        other_three_source_streams_unchanged=True,shared_math_FF_native_bytes_preserved=True,
        native_Mesen_pending=True,installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()if k not in('aligned','geometry','components')}),flush=True)


if __name__=='__main__':
    main()
