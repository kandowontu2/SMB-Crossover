"""Continuous normal-NMI layout accounting only; never compose or execute it.

The dormant14B pulse fits after scalar-copy funding. Complete admitted
lifetimes are assembled beyond EXT's limit only to report exact rejected
sizes. The separate45B gate gets finite leaf-logic tests, not native tests.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from py65.devices.mpu6502 import MPU
import study_music_awindow_outputs_1225 as A
import study_music_wait_gate_1215 as OldGate
import analyze_music_ram6_staging_1215 as Tokens

H=lambda b:sha256(b).hexdigest()
KEY='Music_continuous_pulse_layout_1225'
PULSE='''Pulse:
 lda #0
 sta $0139
 lda $0779
 sta $2000
 jmp Fetch
'''
GATE='''
.segment "GATE"
PulseGate:
 lsr a
 cmp #5
 bne Refuse
 lda $7307
 eor #2
 ora $0771
 ora $04af
 ora $0774
 ora $0146
 ora $0775
 bne Refuse
 lda $077a
 cmp #$1e
 bne Refuse
 bit $02fb
 bmi Refuse
 lda #<Pulse
 rts
Refuse:
 lda #<Fetch
 rts
'''
FAR=''' sta $016a
 lda #<PulseGate
 sta $016c
 lda #>PulseGate
 sta $016d
 lda #$be
 jsr $015a
 sta ReadSite0+1
'''
LOAN=''' ldy #$8e
 lda #$be
 sta $5115
 txa
 jsr PulseGate
 sty $5115
 sta ReadSite0+1
'''
ENTRY=''' bmi BlockingSetup
 inc $0775
BlockingSetup:
'''
EXIT='''Single:
 bit ReadSite0+1
 bmi BlockingFinish
 lda $0779
 and #$7b
 sta $2000
 lda #$ff
 sta $0139
 dec $0775
 lda #$1e
 sta $077a
BlockingFinish:
Loaded:
'''


def replace(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new,1)


def program():
    parent=A.program();text=parent['source'];asm=A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    text=replace(text,'''Copy:
 lda ($06),y
 sta ($04),y
 iny
 dex
 beq Advance
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Copy
''','''Copy:
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Copy
''')
    # Both Dispatch edges skip this body. Pulse is reachable only after an
    # explicitly admitted ReadSite0 operand change in a future full composer.
    text=replace(text,'NewTag:\nExtended:\n',PULSE+'NewTag:\nExtended:\n')
    dormant=asm(text,parent['layout']);assert len(dormant['images']['EXT'])==464
    full=[]
    for name,call in(('FarCall',FAR),('hardware_A62_loan',LOAN)):
        source=replace(text,' tax\n lda StreamStart-6,x\nSelectorSave:',
            ' tax\nAdmissionCall:\n'+call+'AdmissionLifetime:\n'+ENTRY+' lda StreamStart-6,x\nSelectorSave:')
        source=replace(source,'Single:\nLoaded:\n',EXIT)
        # Diagnostic assembly only. No memory lease is inferred from1024.
        obj=asm(source+GATE,dict(parent['layout'],EXT=(0xda2c,1024),GATE=(0xa248,45)));z=obj['symbols']
        assert len(obj['images']['GATE'])==45 and z['Pulse']>>8==z['Fetch']>>8
        assert not(z['Pulse']&128)and z['Fetch']&128
        for label in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
            assert z[label]==parent['after']['symbols'][label],label
        full.append(dict(name=name,obj=obj,source=source+GATE,
            call_bytes=z['AdmissionLifetime']-z['AdmissionCall'],
            entry_bytes=z['BlockingSetup']-z['AdmissionLifetime'],exit_bytes=z['Loaded']-z['Single']))
    return dict(parent=parent,dormant=dormant,dormant_source=text,full=full)


def leaf_cases(obj):
    z=obj['symbols'];m=[0]*65536;code=obj['images']['GATE'];m[0xa248:0xa248+len(code)]=code
    zero=(0x771,0x4af,0x774,0x146,0x775);m[0x7307]=2;m[0x77a]=30
    def run(arg,status):
        c=MPU(memory=m,pc=0xa248);c.a,c.x,c.y,c.p,c.sp=arg,0x37,0x92,status,0xd7;c.stPushWord(0x5aff)
        for _ in range(32):
            if(c.pc,c.sp)==(0x5b00,0xd7):break
            c.step()
        else:raise AssertionError('Gate leaf bound')
        assert(c.x,c.y,c.sp)==(0x37,0x92,0xd7)
        return c.a,c.p&128
    cases=0
    for status in range(256):
        for arg in range(256):
            a,n=run(arg,status);admit=arg in(10,11)
            assert a==(z['Pulse']&255 if admit else z['Fetch']&255)and bool(n)!=admit
            cases+=1
    for arg in(10,11):
        for at in(*zero,0x7307,0x77a,0x2fb):
            original=m[at]
            for value in range(256):
                m[at]=value;admit=(value==0 if at in zero else value==2 if at==0x7307 else value==30 if at==0x77a else not(value&128))
                a,n=run(arg,0x75);assert a==(z['Pulse']&255 if admit else z['Fetch']&255)and bool(n)!=admit
                cases+=1
            m[at]=original
    return dict(passed=True,cases=cases,exact_X_Y_SP=True,
        scope='Finite detached45B leaf logic. No mapper loan, FarCall, native Start, interrupts or public return qualification.')


def token_bound(raw,p):
    obj=p['dormant'];z=obj['symbols'];images=obj['images']
    def data(label,count):
        segment='SPLIT'if label=='StreamStart'else'AUX'if label=='Meta'else'EXT'
        origin={'SPLIT':0xd943,'AUX':0xd767,'EXT':0xda2c}[segment]
        return list(images[segment][z[label]-origin:z[label]-origin+count])
    lower,meta,starts=data('Lower',24),data('Meta',24),data('StreamStart',10)
    reader=sum(z['Fetch']<=r['pc']<z['Lower']for r in obj['instructions'])
    fixed=sum(z['Next']<=r['pc']for r in obj['instructions']if r['pc']>=0xda2c)
    assert reader<=100 and fixed<=100
    rows=[]
    for score in(10,11):
        s=Tokens.Stream(raw,lower,meta,starts[score-6]&127);worst=None;count=0;maximum_refills=0;outputs=[]
        for bank in(5,6):
            out=bytearray()
            while len(out)<8192:
                before=len(s.bytes);fragments=len(s.fragments);header=s.read()
                if header<128:
                    length=header+1;kind='literal';out.extend(s.read()for _ in range(length));loop=14*length
                else:
                    low=s.read();distance=4096-(header&15)*256-low;length=(header>>4)-5
                    if length==10:length=s.read()or 256
                    assert 0<distance<=len(out)
                    kind='match';loop=20*length
                    for _ in range(length):out.append(out[-distance])
                assert len(out)<=8192
                refills=len(s.fragments)-fragments;reads=len(s.bytes)-before
                bound=17+7*fixed+40*reads+7*reader*refills+loop
                row=dict(bank=bank,kind=kind,length=length,payload_reads=reads,fragment_refills=refills,bound_cycles=bound)
                if worst is None or bound>worst['bound_cycles']:worst=row
                count+=1;maximum_refills=max(maximum_refills,refills)
            outputs.append(H(out))
        assert worst['bound_cycles']<29780
        rows.append(dict(score=score,tokens=count,maximum=worst,max_fragment_refills_per_token=maximum_refills,
            minimum_fragment_payload=min(f['payload_bytes']for f in s.fragments),output_SHA256=outputs))
    return dict(passed=True,reader_instruction_count=reader,overcounted_decoder_instruction_count=fixed,rows=rows,
        method='Every actual score10/11 token. Bound=Pulse17 + all decoder instructions*7 + every payload Fetch40 + every refill all reader instructions*7 + literal loop14/byte or scalar match20/byte including indexed-read/branch page crossings. Whole fixed decoder counted again even where loops overlap.',
        limits='Valid exact archive streams only; excludes interrupts and gate/mount/Main duration. It bounds rearm frequency, not runtime safety.')


def append(path,q,replace_sha=None):
    old=path.read_bytes();outer=json.loads(old)
    end=old.rfind(b'}');assert end>=0 and not old[end+1:].strip()
    extra=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    if KEY in outer:
        previous=outer[KEY]
        assert replace_sha==previous['source_SHA256']and list(outer)[-1]==KEY
        assert not previous['source_qualified']and not previous['native_qualified']and not previous['installed']
        marker=json.dumps(KEY).encode()+b':';start=old.rfind(marker)
        assert start>=0
        # Replace only this unfinished task's last value. All other aggregate
        # bytes remain the identical prefix, including their original spacing.
        new=old[:start]+extra+old[end:]
    else:
        assert replace_sha is None
        new=old[:end]+(b','if outer else b'')+extra+old[end:]
    temp=path.with_name('receipt.pulse.tmp');temp.write_bytes(new);temp.replace(path)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--replace-own-source-sha');a=ap.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==A.PIN
    p=program();d=p['dormant'];full=[]
    grant=json.loads((A.ROOT/'docs/qa/allocations/music-wait-gate-1215.json').read_bytes())
    compact=OldGate.F.program()['after']['images']['SY_ROM_BOOT'];assert len(compact)==244 and H(compact)==grant['compact_parent']['SHA256']
    for item in p['full']:
        obj=item['obj'];z=obj['symbols'];size=len(obj['images']['EXT'])
        full.append(dict(name=item['name'],rejected=True,EXT_bytes=size,EXT_limit=466,EXT_deficit=size-466,
            hypothetical_packet_bytes=size+25+19,source_deficit=max(0,size+25+19-512),
            scattered_HOOK_holes_only=5,optimistic_EXT_deficit_even_if_five_bytes_were_usable=size-471,
            gate_bytes=len(obj['images']['GATE']),gate_hex=obj['images']['GATE'].hex(),gate_leaf=leaf_cases(obj),
            call_bytes=item['call_bytes'],entry_bytes=item['entry_bytes'],exit_bytes=item['exit_bytes'],
            symbols={k:z[k]for k in('AdmissionCall','AdmissionLifetime','BlockingSetup','Single','BlockingFinish','Loaded','Pulse','Fetch','ReadSite0')},
            same_high_page=True,Pulse_positive_Fetch_negative=True,source=item['source'],
            images_SHA256={k:H(v)for k,v in obj['images'].items()}))
    q=dict(source_only=True,layout_only=True,source_qualified=False,native_qualified=False,installed=False,ROM_files=0,Mesen=False,
        parent_SHA256=H(raw),parent_layout_source_SHA256=H(Path(A.__file__).read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        compact_parent_SHA256=H(compact),dormant=dict(EXT_bytes=len(d['images']['EXT']),AUX_bytes=24,SPLIT_bytes=19,
            source_packet_used_bytes=510,scalar_Copy_bytes=8,paired_Copy_bytes=16,Pulse_bytes=14,Pulse=d['symbols']['Pulse'],Fetch=d['symbols']['Fetch'],
            code_SHA256=H(d['images']['EXT']),ReadSite0_still_Fetch=True,hardware_NMI_enable_unchanged=True),
        full_admitted_layouts=full,token_rearm_bound=token_bound(raw,p),
        gate_source=GATE,Pulse_source=PULSE,
        dominator='Actual More PHA/LDA0/STA DFF0 precedes raw source mount and Dispatch; no gate may be called without this cache-invalid dominator. Gate intentionally omits DFF0 read.',
        lifetime='Admit only originalMirror1E/Disable0. Increment0775 before first Pulse. Before final Loaded, hardware NMI off, native Main busy0139=FF,0775 decremented and exact1E restored. Normal NMI may otherwise change Mirror and enable rendering.',
        loan='C4 executes the A62 loan with NMIoff/I1; Y8E restores physicalA14 without changing returnedA/N. Xscore retained. First Pulse occurs only after nativeA14 restoration. No actual loan qualification.',
        pending=['Complete layouts exceed EXT and source512; no execution/composition permitted. PRG87 remains ungranted.',
            'Actual Start10/11 and empty/pending-free producer closure, full source/split remount verification, default blocking calls.',
            'Every actual NMI/IRQ head: full ZP/SMC/stack/WRAM/PPU/maps/low0 and physical mask; public return/post-load A62 refusal.',
            'Native continuous wall time and visible delivery. Final-NMI publisher-tail funding idea remains separate and unimplemented.'])
    append(a.output/'receipt.json',q,a.replace_own_source_sha)
    print('CONTINUOUS_PULSE_LAYOUT',q['dormant'],[(v['name'],v['EXT_bytes'],v['EXT_deficit'])for v in full],q['token_rearm_bound'],flush=True)


if __name__=='__main__':main()
