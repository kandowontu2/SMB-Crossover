"""Actual Start component experiment: raw, independently verified page waiter.

The isolated mount executes only inside the existing A14 source envelope. It
temporarily replaces the Browser/Game bytes in a fork stopped at the real
Route continuation. It is deliberately NOT a complete public-entry composer.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import music_source_pin_1221 as Pin
import study_music_wait_compressed_layout_1215 as Layout
import study_music_wait_gate_1215 as Gate

P=Layout.L.Profile
R,T,N=P.R,P.T,P.N
H=lambda b:sha256(b).hexdigest()
KEY='Music_wait_raw_mount_1221'
SOURCE='''
.segment "MOUNT"
RawMount:
 clv
Pass:
 ldx #0
 jsr Source
 ldx #4
Region:
 lda DestinationLow,x
 sta $00
 lda DestinationHigh,x
 sta $01
 lda Length,x
 sta $02
 ldy #0
Byte:
 lda $2007
 bvs Compare
 sta ($00),y
 bvc AdvanceByte
Compare:
 cmp ($00),y
 bne Failed
AdvanceByte:
 iny
 cpy $02
 bne Byte
 dex
 bmi FinishedPass
 bne Region
 ldx #1
 jsr Source
 ldx #0
 beq Region
FinishedPass:
 bvs Mounted
 bit PassFlag
 bvs Pass
Failed:
 pla
 lda #0
 sec
 rts
Mounted:
 tsx
 lda $0101,x
 sta $016a
 lda #$48
 sta $016c
 lda #$a2
 sta $016d
 lda #$be
 jsr $015a
 sta $d900
 ldx #0
 jmp Dispatch
Source:
 php
 lda SourceHigh,x
 sta $5130
 lda SourceLow,x
 sta $5127
 sta $512b
 bit $2002
 lda AddressHigh,x
 sta $2006
 lda AddressLow,x
 sta $2006
 lda $2007
 plp
 rts
DestinationLow: .byte $00,$43,$67,$2c,$2c
DestinationHigh: .byte $d9,$d9,$d7,$db,$da
Length: .byte 67,22,24,173,0
SourceHigh: .byte 1,2
SourceLow: .byte 237,243
AddressHigh: .byte $1e,$1f
AddressLow: .byte 0,$bb
PassFlag: .byte $40
'''


def program(raw):
    layout=Layout.program(raw)
    obj=layout['obj'];z=obj['symbols'];asm=Layout.L.W.Routes.S.M.assemble
    code=asm(f"Dispatch=${z['Dispatch']:04x}\n"+SOURCE,{'MOUNT':(0xa2ec,660)})
    gate_image,gate=Gate.program(raw)
    image=bytearray(gate_image)
    # Only an isolated component fixture may replace these live public entries.
    start=Layout.L.W.Routes.S.M.off(14,0xa2ec)
    image[start:start+len(code['images']['MOUNT'])]=code['images']['MOUNT']
    payload=b''.join(obj['images'][n]for n in('EXT','AUX','SPLIT'))
    assert len(payload)==475
    ext=Layout.L.W.EXT
    image[ext:ext+512]=payload.ljust(512,b'\0')
    wait=layout['rows'][-1][1]
    grant=json.loads((Pin.ROOT/'docs/qa/allocations/music-page-wait-1215.json').read_bytes())
    at=grant['source_child']['file_half_open'][0]
    assert raw[at:at+67].hex()==grant['source_child']['preimage']
    assert len(wait)==67
    image[at:at+67]=wait
    assert image[at+67:at+69]==raw[at+67:at+69]
    assert image[16+62*8192+0x154:16+62*8192+0x248]==gate_image[16+62*8192+0x154:16+62*8192+0x248]
    return dict(image=bytes(image),layout=layout,mount=code,gate=gate,payload=payload)


def install_fixture(m,image):
    m.bundle=dict(m.bundle,raw=image)
    # Existing raw_page performs the real A-window map; no RAM code is injected.
    m.raw_page(1,0x8e)


def actual_starts(raw,p,*,faults=False):
    """Capture real serial Start, then execute the assembled component in a fork."""
    image=P.Joined.compose(raw)
    print('RAW_MOUNT_REFERENCE_READY',H(image),flush=True)
    _,_,old=Layout.L.current_source(raw)
    gz=old['symbols'];cut=gz['More']+6
    stop=gz['PopZ']-2  # original LDX#0 immediately following JSR Route
    captures=[];rows=[];base=R.CPU

    class Capture(base):
        def step(self):
            m=self.memory
            if getattr(m,'raw_mount_armed',False)and self.pc==cut and m.rawtags[1]==0x8e:
                captures.append((R.Fork.clone(m),(self.a,self.x,self.y,self.p,self.sp),self.processorCycles))
                m.raw_mount_armed=False
                raise Captured
            return super().step()

    class Captured(Exception):pass

    with T.context(),patch.object(R,'CPU',Capture),patch.object(N,'NesMPU',Capture),patch.object(T.Q.P.O.UI.F,'NesMPU',Capture),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus):
        title=R.full_menu(image,0);N.put(title,NmiDisable=255);T.Q.P.O.UI.key(title,64);P.A.title_ready(title)
        print('RAW_MOUNT_TITLE_READY',flush=True)
        identities=R.Probe.I.Current.Cadence.Previous.roster(image)
        for name in('JAY MCCRAY',):
            m=R.Fork.clone(title);P.A.open_select(m)
            prior=json.loads((Pin.ROOT/'docs/qa/jay-pre-lives-constructors-1215.json').read_bytes())
            assert prior['candidate_SHA256']==H(image)
            nav=next(r['navigation']for r in prior['rows']if r['name']==name)
            for pad in nav['directions']:
                T.B.main_step(m,pad,R.Probe.I.Hot.Main.Calls());T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
            for _ in range(16):
                if P.A.displayed_name(m)==name:break
                T.B.main_step(m,32,R.Probe.I.Hot.Main.Calls());T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
            else:raise AssertionError('Bound serial navigation failed')
            assert N.get(m,'CrossoverMenuState')==2 and m[0x6002]==identities[name]['raw']
            m.raw_mount_armed=True
            try:T.B.main_step(m,16,R.Probe.I.Hot.Main.Calls())
            except Captured:pass
            assert len(captures)==len(rows)+1
            seed,state,clock=captures[-1]
            print('RAW_MOUNT_CAPTURED',name,list(state),flush=True)
            assert [seed[0x771],seed[0x7307],seed[0x774],seed[0x146],seed[0x775],seed[0x2fb]&128,seed.ram[4][0x1ff0]]==[0,2,0,0,0,0,0]
            assert seed.rawtags[1:3]==[0x8e,4]and seed[0x145]==0x8e and seed[0x7da1]==4 and seed.low_bank==0
            baseline=run_blocking(seed,state,cut,stop)
            row=run_component(seed,state,stop,p)
            assert row['final_RAM5_6_SHA256']==baseline['final_RAM5_6_SHA256']
            assert row['cookie']==baseline['cookie']
            row['blocking_baseline']=baseline
            row.update(name=name,navigation=nav,actual_entry_clock=clock,entry=P.snapshot(seed),entry_AXYP_SP=list(state))
            if faults:
                row['faults']=[run_component(seed,state,stop,p,fault=n,decode=False)for n in(2,478,546,1022)]
                assert all(r['refused_before_dispatch']for r in row['faults'])
            refusals=[]
            for label,at,value in(('game_mode',0x771,1),('BGM_menu',0x7307,8),('text_queue',0x4af,1),('CHR_pending',0x146,1),('deferred_name',0x2fb,128),('screen_disabled',0x774,1),('NMI_busy',0x775,1),('foreign_score',0x100+state[-1]+1,9)):
                foreign=R.Fork.clone(seed);foreign[at]=value
                refused=run_component(foreign,state,stop,p,decode=False,expected_gate=96)
                assert refused['gate_result']==96 and refused['waits']==0
                refusals.append(dict(case=label,gate_result=96,waits=0,scope='Actual-state component single-field refusal, not a foreign complete caller.'))
            row['refusals']=refusals
            rows.append(row)
            print('RAW_MOUNT_ACTUAL_START',name,row['cycles'],row['waits'],row['PPU_reads'],flush=True)
    return dict(passed=True,rows=rows,scope='One real serial Start state; isolated component fork, not installed public Main lifecycle.')


def run_blocking(seed,state,start,stop):
    m=R.Fork.clone(seed);m.raw_mount_armed=False
    c=R.CPU(memory=m,pc=start);c.a,c.x,c.y,c.p,c.sp=state
    for _ in range(3000000):
        if c.pc==stop and c.sp==(state[-1]+3)&255:break
        c.step()
    else:raise AssertionError(('Blocking comparison bound',hex(c.pc),c.sp))
    return dict(cycles=c.processorCycles,final_RAM5_6_SHA256=[H(m.ram[b])for b in(5,6)],cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex())


def run_component(seed,state,stop,p,*,fault=None,decode=True,expected_gate=8):
    m=R.Fork.clone(seed);m.raw_mount_armed=False
    install_fixture(m,p['image'])
    # Patch only the existing controller's read accessor for bounded read faults.
    original_class=type(m)
    class FaultBus(original_class):
        def __getitem__(self,at):
            v=super().__getitem__(at)
            if at==0x2007:
                self.mount_reads+=1
                if list.__getitem__(self,0x2001)&24:
                    self.visible_source_reads+=1
                    if len(self.visible_source_examples)<4:self.visible_source_examples.append([self.mount_pc,list.__getitem__(self,0x2001),self.ppu_addr])
                if self.mount_reads==self.mount_fault:v^=1
            return v
    m.__class__=FaultBus;m.mount_reads=0;m.mount_fault=fault;m.visible_source_reads=0;m.visible_source_examples=[];m.mount_pc=None
    c=R.CPU(memory=m,pc=p['mount']['symbols']['RawMount']);c.a,c.x,c.y,c.p,c.sp=state
    start=len(m.writes);ram=[bytes(b)for b in m.ram];waits=0;at_dispatch=False;gate_result=None;wait_states=[]
    z=p['layout']['obj']['symbols'];w=p['layout']['waiter']['symbols']if 'waiter'in p['layout']else p['layout']['obj']['symbols']
    worker_at=w['WaitNormalNMI'];await_at=w['AwaitNMI']
    before_worker=None
    for _ in range(3000000):
        if c.pc==stop and c.sp==(state[-1]+3)&255:break
        if c.pc==z['Dispatch']:
            at_dispatch=True;gate_result=m[0xd900]
            assert gate_result==expected_gate
            for name in('EXT','AUX','SPLIT'):
                data=p['layout']['obj']['images'][name];at={'EXT':0xda2c,'AUX':0xd767,'SPLIT':0xd943}[name]
                actual=bytes(m[a]for a in range(at,at+len(data)))
                assert actual==data,(name,len(actual),next(((i,a,b)for i,(a,b)in enumerate(zip(actual,data))if a!=b),None),m.mount_reads)
            assert bytes(m[a]for a in range(0xd900,0xd943))==bytes([expected_gate])+p['layout']['rows'][-1][1][1:]
            if not decode:break
        if c.pc==worker_at:
            before_worker=(c.a,c.x,c.y,c.p,c.sp,T.peek(m,0x15a,0x17b),T.peek(m,0,4),m.rawtags[:],m.low_bank,m.ppu_addr,m.buffer,m.toggle,m.upper,m.lastset,m.chr_latches[:])
        if c.pc==await_at and not m[0x139]&128:
            assert m.low_bank==0 and m.rawtags[1:3]==[0x8e,4]and m[0x145]==0x8e and m[0x7da1]==4
            assert [m[0x771],m[0x7307],m[0x774],m[0x146],m[0x775],m[0x2fb]&128]==[0,2,0,0,1,0]
            c.nmi();waits+=1
        m.mount_pc=c.pc;c.step()
        if before_worker and c.pc!=worker_at and c.sp==(before_worker[4]+2)&255 and(c.a,c.x,c.y,c.p)==before_worker[:4]:
            # A real RTS completes only when execution leaves the worker range.
            if not 0xd900<=c.pc<0xd943:
                assert (T.peek(m,0x15a,0x17b),T.peek(m,0,4),m.rawtags[:],m.low_bank,m.ppu_addr,m.buffer,m.toggle,m.upper,m.lastset,m.chr_latches[:])==before_worker[5:]
                wait_states.append(list(before_worker[:5]));before_worker=None
    else:raise AssertionError(('Raw mount/decode bound',hex(c.pc),c.sp,stop,state))
    if decode and fault is None:
        assert at_dispatch and waits==64 and len(wait_states)==64,(at_dispatch,waits,len(wait_states))
        assert m.rawtags[1:3]==[0x8e,4]and m[0x145]==0x8e and m[0x7da1]==4 and m.low_bank==0
    assert bytes(m.ram[4][0x1800:0x1900])==ram[4][0x1800:0x1900]  # no D800 loan
    assert bytes(m.ram[4][0x19e1:0x1a26])==ram[4][0x19e1:0x1a26]
    assert bytes(m.ram[4][0x1c00:0x1f68])==ram[4][0x1c00:0x1f68]
    for bank in(0,1,2,3,7):assert bytes(m.ram[bank])==ram[bank]
    return dict(cycles=c.processorCycles,waits=waits,PPU_reads=m.mount_reads,gate_result=gate_result,
        mounted_and_dispatched=at_dispatch,refused_before_dispatch=not at_dispatch,exit_AXYP_SP=[c.a,c.x,c.y,c.p,c.sp],
        final_RAM5_6_SHA256=[H(m.ram[b])for b in(5,6)],fault_read=fault,
        cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        actual_worker_AXYP_SP_live_stack_ZP_SMC_PPU_maps_restored=len(wait_states),
        no_D800_mutation=True,live_reader_Zelda_RAM0_3_7_preserved=True,
        physical_PPUMASK_writes=[v for a,v in m.writes[start:]if a==0x2001],
        PPUDATA_reads_while_rendering=m.visible_source_reads,visible_read_examples=m.visible_source_examples,
        IO_writes=len([w for w in m.writes[start:]if 0x2000<=w[0]<0x6000]))


def append_receipt(path,q):
    old=path.read_bytes();outer=json.loads(old)
    assert KEY not in outer,'New namespace is immutable after successful recording'
    end=old.rfind(b'}');assert end>=0 and not old[end+1:].strip()
    added=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    new=old[:end]+(b','if outer else b'')+added+old[end:]
    # Existing aggregate bytes, including all prior object values, stay literal.
    assert new.startswith(old[:end])
    temporary=path.with_name('receipt.mount.tmp');temporary.write_bytes(new);temporary.replace(path)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--qualify',action='store_true');ap.add_argument('--faults',action='store_true');a=ap.parse_args()
    raw,installed=Pin.read();p=program(raw);code=p['mount']['images']['MOUNT']
    print('RAW_MOUNT_BYTES',len(code),p['mount']['symbols'],flush=True)
    q=dict(source_only=True,installable=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),installed_SHA256=installed,
        source_SHA256=H(Path(__file__).read_bytes()),mount_source=SOURCE,mount_symbols=p['mount']['symbols'],mount_hex=code.hex(),mount_bytes=len(code),
        exact_source_preimage=True,independent_full_readback=True,source_payload_bytes=len(p['payload']),source_padding_reserved=512-len(p['payload']),
        runtime_sizes={k:len(v)for k,v in p['layout']['obj']['images'].items()if k!='HOOK'},WAIT_bytes=67,gate_bytes=len(p['gate']['images']['GATE']),
        compiled_SHA256={k:H(v)for k,v in p['layout']['obj']['images'].items()},component_candidate_SHA256=H(p['image']),
        no_D800_loan=True,all_public_entry_composer=False,
        visible_transport_qualified=False,
        integration_blocker='Isolated mount uses live Browser/Game bytes only in a fork. A complete composer must fund it while preserving all original public entries; no public runtime candidate is produced.',
        dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Pin,Layout,Gate)},qualification=None)
    if a.qualify:
        original_read=Path.read_bytes
        def source_read(path):
            return raw if path.resolve()==P.Sunny.ROM.resolve()else original_read(path)
        # Frozen historical reconstruction helpers read their original ROM path.
        # Normalize that one read in memory; leave every frozen source literal.
        with patch.object(Path,'read_bytes',source_read):q['qualification']=actual_starts(raw,p,faults=a.faults)
    append_receipt(a.output/'receipt.json',q)
    print('MUSIC_RAW_MOUNT',len(code),H(p['image']),q['runtime_sizes'],flush=True)


if __name__=='__main__':main()
