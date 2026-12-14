"""Arthur warm-header shortcut for initialized, verified cache producers.

The owning forced-blank loader and full cold/readback checks stay exact.
Only the foreground admission's immutable fingerprint-middle rereads are
skipped. Header0..3 and fingerprint14..15 remain checked. Arbitrary damage
to immutable bytes4..13 is outside this explicitly qualified domain.
No emulator, install API, ROM writer, new state or resource lease.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

PARENT='4ba7e639d63125275bf0dca57c84209350f2e72f06f22cd7d5811fe1fb2ac440'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
ROOT=Path(__file__).resolve().parents[2]
BANK,ENTRY=70,0xdf10
OLD=bytes.fromhex('adedbf')
NEW=bytes.fromhex('4c56df')
HEADER=bytes.fromhex('a7200001cf57fa39c8a769b1c239f669')
H=lambda data:sha256(data).hexdigest()
off=lambda pc,bank=BANK:16+bank*8192+(pc&8191)


def guards(raw,reverse=False):
    assert len(raw)==2097168
    assert raw[off(0xdc6e):off(0xdc6e)+16]==HEADER,'Actual committed cache signature'
    assert raw[off(0xc7b9):off(0xc7e7)]==bytes.fromhex(
        'ad450148a9028d45018d1551adefbfc969d00aadeebfc9f6d0034c10df18688d45018d15516860eaeaea484cb9c7')
    helper=bytearray()
    for index in range(13,-1,-1):
        pc=ENTRY+len(helper)
        helper+=bytes((0xad,0xe0+index,0xbf,0xc9,HEADER[index],0xd0,(0xdf75-(pc+7))&255))
    helper+=bytes.fromhex('4cd7c7184cd7c7')
    assert len(helper)==105
    if reverse:helper[:3]=NEW
    assert raw[off(ENTRY):off(ENTRY)+105]==helper,'Whole original unrolled owner envelope'


def transform(raw,reverse=False):
    raw=bytes(raw);guards(raw,reverse)
    before,after=(NEW,OLD)if reverse else(OLD,NEW)
    at=off(ENTRY);assert raw[at:at+3]==before
    return raw[:at]+after+raw[at+3:]


def compose(raw):
    assert H(raw)==PARENT
    return transform(raw)


def inverse(image):
    raw=transform(image,True)
    assert H(raw)==PARENT and compose(raw)==bytes(image)
    return raw


def execute(m,name,a=83,x=71,y=14,p=0x31):
    import check_hogan_current_bounded_v1 as N
    return N.invoke(m,name,a=a,x=x,y=y,p=p)


def cold(raw,bus_type=None):
    """Execute the actual existing forced-blank loader/readback, not a hash seed."""
    import check_ff_white_mushroom_current_1110 as W
    import check_hogan_current_bounded_v1 as N
    m=(bus_type or N.Bus)(dict(W.Symbols.bundle(),raw=raw));m.raw_page(2,0xc6)
    N.put(m,SelectedCharacter=32,OperMode=1,DisableScreenFlag=1,Mirror_PPUMASK=0,
          Mirror_PPUCTRL=160,NmiDisable=255,CurrentBankC=0xc6,ArHostReady=0,
          FamilyMainCommit=1,CurrentOAMOffset=0)
    m.ram[2][:]=bytes([0x9d])*8192
    result=execute(m,'ArCacheLoad')
    assert result['P']&1 and bytes(m.ram[2][0x1fe0:0x1ff0])==HEADER
    assert m.ppu_reads>5000 and not m.blocked
    return m,dict(passed=True,actual_loader_CPU=result['CPU'],buffered_PPU_reads=m.ppu_reads,
                  full_verified_header=bytes(m.ram[2][0x1fe0:0x1ff0]).hex(),
                  scope='Declared forced-blank ArCacheLoad API; actual PPU reads/readback/commit. No menu/Main/native timing claim.')


def finite(raw,image,seed):
    from collections import Counter
    import check_hogan_current_bounded_v1 as N
    for attr in('writes','ram_writes','ppu_log','blocked'):getattr(seed,attr).clear()
    costs=Counter();cases=0;rejected=0
    for row in range(37):
        for flags in range(256):
            pair=[]
            for code in(raw,image):
                m=N.fork(seed);m.bundle=dict(m.bundle,raw=code)
                m.raw_page(2,0xc6);N.put(m,CurrentBankC=0xc6)
                out=execute(m,'ArGenCheckForeground',a=(row*19+flags)&255,x=flags^85,y=row,p=flags)
                pair.append((m,out))
            a,b=pair
            assert [a[1][k]for k in('A','X','Y','P')]==[b[1][k]for k in('A','X','Y','P')],(row,flags,a[1],b[1])
            assert bytes(a[0][:0x17b])==bytes(b[0][:0x17b]) and bytes(a[0][0x200:0x8000])==bytes(b[0][0x200:0x8000])
            assert a[0].ram==b[0].ram and a[0].rawtags==b[0].rawtags
            assert bytes(a[0][0x1e1:0x200])==bytes(b[0][0x1e1:0x200])
            costs[a[1]['CPU']-b[1]['CPU']]+=1;cases+=1
    # A foreign/retired/mismatched version header still rejects. No tail
    # corruption is manufactured and presented as an initialized producer.
    for index in(0,1,2,3,14,15):
        for value in range(256):
            if value==HEADER[index]:continue
            outputs=[]
            for code in(raw,image):
                m=N.fork(seed);m.bundle=dict(m.bundle,raw=code);m.raw_page(2,0xc6)
                N.put(m,CurrentBankC=0xc6);m.ram[2][0x1fe0+index]=value
                outputs.append(execute(m,'ArGenCheckForeground',y=14))
            assert [outputs[0][k]for k in('A','X','Y','P')]==[outputs[1][k]for k in('A','X','Y','P')]
            assert not outputs[1]['P']&1
            rejected+=1
    return dict(passed=True,valid_producer_AXYP_cases=cases,header_or_retirement_rejections=rejected,
        saved_cycle_histogram=dict(sorted(costs.items())),all37_service_inputs_all256_P=True,
        native_SMC_WRAM_maps_and_live_stack_equal=True,
        excluded_domain='Arbitrary corruption of verified immutable fingerprint bytes4..13; normal producers never modify them while valid.')


def ownership(raw,image):
    """Real loader, retirement, and shared-owner cold writers in memory."""
    import check_hogan_current_bounded_v1 as N
    import check_ff_white_mushroom_current_1110 as W
    class Watch(N.Bus):
        def __init__(self,b):
            self.watch_owner=False;self.valid_overwrites=[];self.invalidations=0
            super().__init__(b)
        def __setitem__(self,at,value):
            if self.watch_owner and isinstance(at,int)and at>=0x8000:
                bank=self.rawtags[(at-0x8000)//8192]
                offset=at&8191
                if bank==2:
                    before=bytes(self.ram[2][0x1fe0:0x1fe4])
                    if offset==0x1fe0 and value!=0xa7:self.invalidations+=1
                    # The existing physical-clock mailbox DFD0..DFD4 is
                    # mutable Arthur state, not part of the verified cache.
                    if before==HEADER[:4]and offset!=0x1fe0 and not 0x1fd0<=offset<0x1fd5 and self.ram[2][offset]!=(value&255):
                        self.valid_overwrites.append((hex(at),offset,value))
            return super().__setitem__(at,value)
    seed,proof=cold(image,Watch)
    rows=[]
    # Actual source retirement leaf; no synthetic invalidation of its header.
    seed.watch_owner=True;out=execute(seed,'ArCacheRetire')
    assert seed.ram[2][0x1fe0]==0 and seed.invalidations and not seed.valid_overwrites,(
        bytes(seed.ram[2][0x1fe0:0x1ff0]).hex(),seed.invalidations,seed.valid_overwrites,out,N.get(seed,'SelectedCharacter'))
    rows.append(dict(action='ArCacheRetire',invalidations=seed.invalidations,
                     full_tail_preserved=bytes(seed.ram[2][0x1fe1:0x1ff0])==HEADER[1:]))
    quick,_=cold(image,Watch)
    for attr in('writes','ram_writes','ppu_log','blocked'):getattr(quick,attr).clear()
    N.put(quick,SelectedCharacter=9,FmAlts=32,OperMode=1,GameEngineSubroutine=8,
          DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255,FamilyMainCommit=1)
    quick.watch_owner=True
    qout=execute(quick,'QwConstruct')
    import compose_quick_empty_work_1214 as Quick
    quick_image,quick_info=Quick.compose(image)
    assert quick_image==image
    expected_quick=bytes.fromhex(quick_info['cookie'])
    assert quick.invalidations and not quick.valid_overwrites and bytes(quick.ram[2][0x1fe0:0x1ff0])==expected_quick,(
        quick.invalidations,quick.valid_overwrites[:5],bytes(quick.ram[2][0x1fe0:0x1ff0]).hex(),qout)
    rows.append(dict(action='Arthur_to_Quick',CPU=qout['CPU'],invalidations=quick.invalidations,
        committed_header=bytes(quick.ram[2][0x1fe0:0x1ff0]).hex(),writes_to_live_Arthur_before_invalidation=0))
    N.put(quick,SelectedCharacter=32,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255,
          CurrentBankC=0xc6,ArHostReady=0);quick.raw_page(2,0xc6);quick.invalidations=0
    qout=execute(quick,'ArCacheLoad')
    assert quick.invalidations and bytes(quick.ram[2][0x1fe0:0x1ff0])==HEADER
    rows.append(dict(action='Quick_to_Arthur',CPU=qout['CPU'],invalidations=quick.invalidations,
        full_verified_header=HEADER.hex()))
    def shared(m,owner):
        N.put(m,SelectedCharacter=owner,OperMode=1,OperMode_Task=3,GameEngineSubroutine=8,
              DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255,FamilyMainCommit=1,
              TimerControl=0,GamePauseStatus=0,Player_Y_HighPos=1,Player_Y_Position=176)
        m[0x16a]=83;m[0x16c]=0;m[0x16d]=0xae
        c=N.NesMPU(memory=m,pc=0x15a);c.a,c.x,c.y,c.p,c.sp=0xc1,71,109,0x31,224;c.stPushWord(0x5aff)
        for _ in range(5000000):
            if(c.pc,c.sp)==(0x5b00,224):break
            op=m[c.pc];assert op and c.disassemble[op][0]!='???',('Owner cold opcode',owner,hex(c.pc),op,m.rawtags)
            c.step()
        else:raise AssertionError(('Owner cold bound',owner,hex(c.pc)))
        assert c.p&1,('Owner cold rejected',owner,c.a,c.p)
        return c.processorCycles
    # The manager's actual registered owners37..43 are independent cold
    # packets. Start each with a genuinely loaded Arthur cache, then let
    # compiled manager/loader instructions retire and replace it.
    for owner in range(37,44):
        m,_=cold(image,Watch)
        for attr in('writes','ram_writes','ppu_log','blocked'):getattr(m,attr).clear()
        m.watch_owner=True
        cycles=shared(m,owner)
        assert m.invalidations and not m.valid_overwrites,(owner,m.invalidations,m.valid_overwrites[:5])
        header=bytes(m.ram[2][0x1fe0:0x1ff0])
        assert header!=HEADER and header[0]==0xa7
        rows.append(dict(action='Arthur_to_shared_owner',owner=owner,CPU=cycles,
                         invalidations=m.invalidations,committed_header=header.hex(),
                         writes_to_live_Arthur_before_invalidation=0))
        N.put(m,SelectedCharacter=32,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255,
              CurrentBankC=0xc6,ArHostReady=0)
        m.raw_page(2,0xc6);m.invalidations=0;m.valid_overwrites=[]
        # Genuine Arthur loader replaces the foreign cache and commits its
        # full readback-verified signature last.
        result=execute(m,'ArCacheLoad')
        assert result['P']&1 and bytes(m.ram[2][0x1fe0:0x1ff0])==HEADER and m.invalidations
        rows.append(dict(action='shared_owner_to_Arthur',owner=owner,CPU=result['CPU'],
                         invalidations=m.invalidations,full_verified_header=HEADER.hex()))
    return dict(passed=True,actual_cold=proof,rows=rows,
        scope='Declared forced-blank actual cache/retire/CoCold APIs; no header invalidation seeded, no payload loaded by script. No menu/scene/native transition claim.')


def irq_nmi(raw,image):
    """Actual current IRQ at every reached warm-checker instruction.

    The cache is produced by the real verified loader. Main/clock mailbox
    ownership remains inactive in this explicit public predicate API frame.
    """
    import check_hogan_current_bounded_v1 as N
    from collections import Counter
    seed,_=cold(image)
    N.put(seed,SelectedCharacter=32,OperMode=1,GameEngineSubroutine=8,ArHostReady=0,
          FamilyMainCommit=1,NmiDisable=255,DisableScreenFlag=1,CurrentBankC=0xc6)
    seed.raw_page(2,0xc6)
    for attr in('writes','ram_writes','ppu_log','blocked'):getattr(seed,attr).clear()
    def cpu(m,code):
        m=N.fork(m);m.bundle=dict(m.bundle,raw=code);m.raw_page(2,0xc6)
        c=N.NesMPU(memory=m,pc=0xc7e3);c.a,c.x,c.y,c.p,c.sp=83,71,14,0x71,222
        c.stPushWord(0x5aff)
        return c
    def clone(c):
        q=N.NesMPU(memory=N.fork(c.memory),pc=c.pc)
        q.a,q.x,q.y,q.p,q.sp=c.a,c.x,c.y,c.p,c.sp
        return q
    def run(c,stop):
        for _ in range(200000):
            if(c.pc,c.sp)==stop:return
            op=c.memory[c.pc]
            assert op and c.disassemble[op][0]!='???',('Arthur ISR opcode',hex(c.pc),c.sp,op,c.memory.rawtags)
            c.step()
        raise AssertionError(('Arthur ISR bound',hex(c.pc),c.sp))
    def state(m):
        return(bytes(m[:0x17b]),bytes(m[0x200:0x8000]),tuple(map(bytes,m.ram)),
               tuple(m.rawtags),tuple(m.chr_latches),bytes(m.vram),m.ppuctrl,m.ppu_addr,
               m.toggle,m.buffer,m.upper,m.lastset,tuple(m.protection))
    new=cpu(seed,image);cuts=[]
    for _ in range(2000):
        if(new.pc,new.sp)==(0x5b00,222):break
        if new.pc>=0x8000 and new.memory.rawtags[(new.pc-0x8000)//8192]==0xc6:
            cuts.append(clone(new))
        new.step()
    else:raise AssertionError('Arthur checker reference bound')
    results=Counter()
    for kind in('irq',):
        for cut in cuts:
            old=cpu(seed,raw);fresh=clone(cut)
            for c in(old,fresh):
                before=(c.pc,c.a,c.x,c.y,c.p,c.sp)
                getattr(c,kind)()
                run(c,(before[0],before[-1]))
                assert(c.pc,c.a,c.x,c.y,c.p,c.sp)==before,('Arthur ISR register return',kind,hex(before[0]))
                run(c,(0x5b00,222))
            assert(old.a,old.x,old.y,old.p,old.sp)==(fresh.a,fresh.x,fresh.y,fresh.p,fresh.sp),(kind,hex(cut.pc),'endpoint registers')
            assert state(old.memory)==state(fresh.memory),(kind,hex(cut.pc),'endpoint state')
            assert bytes(old.memory[0x101+old.sp:0x200])==bytes(fresh.memory[0x101+fresh.sp:0x200]),(kind,hex(cut.pc),'live stack')
            results[kind]+=1
    return dict(passed=True,reached_checker_cuts=len(cuts),interrupt_cases=dict(results),
        full_AXYP_native_SMC_WRAM_maps_PPU_and_live_stack_exact=True,
        scope='Genuinely loaded cache, declared predicate API frame, actual IRQ. Clock mailbox inactive; no busyNMI, arbitrary recursive NMI or native timing claim.',
        busyNMI_fixture_limit='Historical4-bank bus cannot execute current raw5 music cache: mapsFE/8E/05/EE reached uninitializedC000. This is not a candidate differential or a music qualification result.')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--stage',choices=('layout','cold-finite','ownership','irq-nmi'),default='layout');args=ap.parse_args()
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    result=dict(passed=True,qualified=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        changed_bytes=[dict(physical_PRG=BANK,CPU=ENTRY,old=OLD.hex(),new=NEW.hex())],
        no_new_RAM_or_resource_lease=True,full_cold_and_readback_and_NMI_auth_code_exact=True,
        source_SHA256=H(Path(__file__).read_bytes()),
        remaining=['Current producer immutability/writer/retirement closure.',
                   'Actual source owner transitions and changed-cut IRQ/busyNMI.',
                   'Root-owned native current gameplay opening/movement/abilities.'])
    if args.stage=='cold-finite':
        a,pa=cold(raw);b,pb=cold(image)
        assert pa==pb and a.ram==b.ram and a.rawtags==b.rawtags and a.ppu_log==b.ppu_log
        result.update(actual_cold=pa,finite=finite(raw,image,a))
    elif args.stage=='ownership':result['ownership']=ownership(raw,image)
    elif args.stage=='irq-nmi':result['irq_nmi']=irq_nmi(raw,image)
    args.output.mkdir(parents=True,exist_ok=True);path=args.output/'receipt.json'
    aggregate=json.loads(path.read_text())if path.exists()else dict(stages={})
    if aggregate['stages']:
        prior=next(iter(aggregate['stages'].values()))['parent_SHA256']
        if prior!=PARENT:
            aggregate.setdefault('previous_builds',{})[prior]=aggregate['stages']
            aggregate['stages']={}
    aggregate['stages'][args.stage]=result
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(stage=args.stage,candidate_SHA256=H(image),receipt=str(path),
        receipt_SHA256=H(path.read_bytes()),qualified=False)),flush=True)


if __name__=='__main__':main()
