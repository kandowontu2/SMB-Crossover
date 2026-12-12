"""Conditional Ryu source execution; actual ordered4015 inputs feed NSF oracle."""
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_ryu_joint_host_1211 as C
import check_darkwing_joint_host_1211 as Frozen

T=Frozen.T
B=C.Ry.Base.B


class Source(B.SourceMemory):
    def __init__(self,raw):
        super().__init__(raw,0);self.inputs=[];self.consumed=0
    def __getitem__(self,at):
        if at==0x4015:
            assert self.consumed<len(self.inputs),'Original source used an unobserved4015 input'
            value=self.inputs[self.consumed];self.consumed+=1;self.io_reads[at]+=1
            return value
        return super().__getitem__(at)


class Recorder:
    def __init__(self):
        self.p=C.program();self.s=self.p['symbols'];self.ry=self.p['ry'];self.rs=self.ry['symbols']
        _,self.raw,_=B.source();self.reference=None;self.pending=None;self.bridge=None;self.read_return=None
        self.inits=[];self.plays=0;self.stores=0;self.reads=0;self.bridges=0;self.low_open=False
        self.digest=sha256();self.source_legacy_post_heads=0
        self.apu={self.rs[f'RyApu{pc:04X}']:(name,at,mode)for pc,name,at,mode in self.ry['APU_sites']}
        self.lower={row['pc']for row in self.ry['instructions']if row['op']=='STA'and row['operand']==0x5114}
        assert len(self.lower)==4
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.read_return and (pc,c.sp)==self.read_return:
            assert self.pending is not None
            self.pending['inputs'].append(c.a);self.read_return=None
        if self.bridge and(pc,c.sp)==self.bridge['stop']:
            b=self.bridge
            assert T.peek(m,0xde,0xec)==b['ZP']and T.peek(m,3,5)==b['0304']
            assert m.rawtags[0]==0xfe and m.rawtags[1]==0xe6 and m.rawtags[2]==b['C']
            assert T.N.get(m,'CurrentBankC')==b['C']
            assert(c.a,c.x,c.y,c.p&0xcf)==(0xe6,14,b['Y'],(b['P']&0x4c)|0x81)
            self.bridge=None;self.bridges+=1
        if tag in(0xed,0xee)and pc==self.s['JRyCallBridge']and c.a==0xb7:
            assert self.bridge is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.bridge=dict(stop=((ret+1)&65535,c.sp+2),ZP=T.peek(m,0xde,0xec),C=m.rawtags[2],**{'0304':T.peek(m,3,5)})
        if tag==0xa6 and pc==0xc857:
            self.source_legacy_post_heads+=1
            assert T.N.get(m,'SelectedCharacter')!=10,'Raw10 reached retired compressed backend after first family call'
        if tag!=0xb7:return
        if pc in self.lower:
            if c.a==0xb5:
                assert not self.low_open and m.rawtags[0]==0xfe;self.low_open=True
            else:
                assert c.a==0xfe and self.low_open and m.rawtags[0]==0xb5;self.low_open=False
        if pc in(self.rs['RyNativeInit'],self.rs['RyNativePlay']):
            assert self.pending is None and(c.x,c.y)==(0,0)and not c.p&0xcb
            init=pc==self.rs['RyNativeInit']
            if init:
                assert T.peek(m,0x7400,0x7414)==bytes(20)and T.peek(m,0x7600,0x7700)==bytes(256)
                self.reference=Source(self.raw);self.inits.append(c.a)
            else:assert self.reference is not None;self.plays+=1
            self.pending=dict(init=init,a=c.a,p=c.p,events=[],inputs=[])
        if pc in self.apu:
            name,at,mode=self.apu[pc]
            assert self.pending is not None
            if name=='LDA':
                assert at==0x4015 and self.read_return is None;self.read_return=(pc+3,c.sp)
            else:
                actual=at+(c.x if mode=='abx'else c.y if mode=='aby'else 0)
                self.pending['events'].append((actual,c.x if name=='STX'else c.a))
        if pc==self.s['JRyCoreReturn']:
            assert self.pending is not None and not self.low_open and self.read_return is None
            b=self.pending;self.reference.inputs=b['inputs'];self.reference.consumed=0
            ref,_,_,_=B.invoke(self.reference,self.ry,0xbfe0 if b['init']else 0x8000,b['a'],b['p'])
            assert self.reference.consumed==len(b['inputs'])
            assert b['events']==self.reference.events,('Original Ryu ordered logical APU',b['events'],self.reference.events)
            assert T.peek(m,0x7400,0x740e)+T.peek(m,0x7600,0x7700)==B.projection(self.reference),'All270 source state bytes'
            assert(c.a,c.x,c.y,c.p&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf),'Exact original Ryu physical AXYP'
            self.bridge.update(Y=c.y,P=c.p)
            for at,value in b['events']:self.digest.update(bytes((at&255,value)))
            self.stores+=len(b['events']);self.reads+=len(b['inputs']);self.pending=None
    def result(self):
        assert self.pending is self.bridge is self.read_return is None and not self.low_open
        return dict(original_Init_arguments_zero_based=self.inits,original_Play_calls=self.plays,
            ordered_APU_intents=self.stores,ordered_actual4015_inputs=self.reads,trace_SHA256=self.digest.hexdigest(),
            all270_source_bytes_and_physical_AXYP_exact=True,all14_native_ZP_plus03_04_and_C_restored=self.bridges,
            lowerFE_restored=True,E_bridge_return_X14_AE6_CVID_Y_exact=True,
            no_raw10_compressed_backend_post_family_execution=True)


class CPU(Frozen.CPU):recorder=None


def opening(image):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,'RYU HAYABUSA');costs=[]
    for _ in range(8):costs.append(T.normal_nmi(m))
    assert(T.N.get(m,'XgAudioCharacter'),T.N.get(m,'RgAudioCharacter'))==(0xf6,10)
    assert m.rawtags[3]==0xee
    return dict(passed=True,source=r.result(),NMI_peak=max(costs)),m


def lifecycle(m):
    r=Recorder();CPU.recorder=r;T.N.put(m,XgAudioCharacter=255);roles=[]
    def tick(**fields):
        if fields:T.N.put(m,**fields)
        T.clear(m);return T.normal_nmi(m)
    for field,expected in(('AreaMusicQueue',list(range(1,7))),('EventMusicQueue',[8,9,10,11,9,10,12])):
        for bit,role in enumerate(expected):
            before=len(r.inits)
            tick(AreaMusicQueue=1<<bit if field=='AreaMusicQueue'else 0,EventMusicQueue=1<<bit if field=='EventMusicQueue'else 0)
            assert len(r.inits)>before and r.inits[-1]==C.program()['host_tracks'][role-1],('Actual role Init ABI',role,r.inits)
            assert T.N.get(m,'RgAudioSong')==role;tick();roles.append(role)
    for queue in('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue'):
        for bit in range(8):tick(**{queue:1<<bit});tick()
    tick(GamePauseStatus=1);held=T.peek(m,0x7400,0x740e)+T.peek(m,0x7600,0x7700);before=r.plays
    for _ in range(8):tick();assert r.plays==before and T.peek(m,0x7400,0x740e)+T.peek(m,0x7600,0x7700)==held
    tick(GamePauseStatus=0);tick(EventMusicQueue=128);before=r.plays
    for _ in range(3):tick();assert r.plays==before
    tick(AreaMusicQueue=1);assert r.inits[-1]==14
    return dict(passed=True,registered_nonnull_role_numbers=roles,all24_world_SFX_bits=True,pause8_and_Silence_resume=True,
        source=r.result(),STAR_not_qualified_here=True)


def menu(image):
    CPU.recorder=None;m=T.Q.P.start(image,'MARIO');r=Recorder();CPU.recorder=r
    T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,SoundTestHero=19,SoundTestKind=0,SoundTestIndex=0,
        SoundTestPlaying=0,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
    T.N.invoke(m,'SoundTestInput');assert T.N.get(m,'SoundTestReserved')==10
    for _ in range(12):T.normal_nmi(m)
    assert r.inits==[14]and r.plays==11
    before=(len(r.inits),r.plays)
    T.N.put(m,CrossoverMenuPressed=32,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
    T.N.put(m,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
    assert T.N.get(m,'SoundTestReserved')==10 and T.N.get(m,'SoundTestKind')==1
    for _ in range(16):T.normal_nmi(m);assert (len(r.inits),r.plays)==before
    return dict(passed=True,actual_Ryu_UI19=True,Music_original_Init14_plus11_Play=True,
        raw10_Menu_SFX16_NMIs_have_no_NSF_Init_Play=True,source=r.result(),all15_effect_release_pairing_separate=True)


def retained_streams(raw,image):
    authority=C.authority();placements={r['id']:r for r in authority['packing']['placements']};count=0
    for identity,row in placements.items():
        if identity in C.RETIRED:continue
        at=C.MOVES.get(identity,row['new_span'][0]);blob=image[at:at+row['bytes']]
        assert C.H(blob)==row['SHA256'],('Retained encoded stream',identity)
        if identity in C.MOVES:
            bank=(at-16)//8192;pc=0xa000+((at-16)&8191)
            assert image[C.off(38,0xc0fc+identity)]==bank
            assert image[C.off(38,0xc0fc+66+identity)]==pc&255 and image[C.off(38,0xc0fc+132+identity)]==pc>>8
        count+=1
    row=placements[8];at=row['new_span'][0]
    assert image[at:at+5]==raw[at:at+5]==bytes.fromhex('001500feff')
    return dict(passed=True,retained_record_count=count,all_retained_encoded_bytes_exact=True,
        moved13_15_descriptor_roots_exact=True,shared_record8_literal=True,
        actual_moved_stream_decoder_execution_not_claimed=True)


def main():
    raw=C.parent();image=C.compose(raw);q=C.describe(raw);q['stages']={}
    source_path,_,_=B.source()
    for path in(__file__,B.__file__,B.D.__file__,B.PLAN,source_path,C.Ry.Base.F.__file__,
        C.ROOT/'docs/qa/kirby-bank-lease-review-1211.json'):
        q['bindings'][str(Path(path).resolve())]=C.H(Path(path).read_bytes())
    def save():C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['stages']['retained_streams']=retained_streams(raw,image);save()
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['stages']['opening'],m=opening(image);save();print('RYU_HOST_OPENING_PASS',flush=True)
            q['stages']['nonnull_lifecycle']=lifecycle(m);save();print('RYU_HOST_NONNULL_PASS',flush=True)
            q['stages']['menu']=menu(image);save();print('RYU_HOST_MENU_PASS',flush=True)
        q['bindings_unchanged_at_end']=all(C.H(Path(path).read_bytes())==digest for path,digest in q['bindings'].items())
        assert q['bindings_unchanged_at_end'];q['nonnull_stages_passed']=True;q['writer_stopped']=True;save()
    except Exception as error:
        q['error']=repr(error);q['traceback']=traceback.format_exc();save();raise
    finally:CPU.recorder=None


if __name__=='__main__':main()
