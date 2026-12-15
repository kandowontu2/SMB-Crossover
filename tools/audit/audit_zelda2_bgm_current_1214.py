"""Current genuine BGM selection/normal-NMI ZeldaII source comparison."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import study_cf_main_hot_lag_1214 as Hot
import component_zelda2_music_1213 as Zelda
import compose_zelda2_music_1213 as Route
import compose_dkjr_music_1213 as MenuHost
import component_music_menu_packed_1213 as PackedMenu

T,N=Hot.Main.T,Hot.Main.T.N
H=lambda b:sha256(b).hexdigest()

def label(row):return ''.join(chr(v+48)if v<10 else chr(v+55)if v<36 else' 'for v in row['name']).rstrip()

def run(raw,frames=96,prior=None,component_init_policy=False):
    rows=list(PackedMenu.read_rows(raw));names=list(map(label,rows))
    selected={i:dict(name=label(row),raw_id=row['raw_id'],variant_pointer=row['variant_pointer'],variant_value=row['variant_value'],SFX_profile_SHA256=H(repr((row['common'],row['native'])).encode()))for i,row in enumerate(rows)if any(w in label(row)for w in('ZELDA','MARIO','LUIGI','LINK'))}
    print('ZELDA_BGM_ROWS',json.dumps(selected),flush=True)
    z=Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    nsf,original,*_=Zelda.Common.sources()
    cases=[]
    class CPU(T.AuditCPU):
        def step(self):
            m=self.memory
            if hasattr(m,'z_calls'):
                here=T.point(self)
                if here==(4,z['exports']['Z2MusicInit']):m.z_calls.append(('init',self.a))
                elif here==(4,z['exports']['Z2MusicTick']):m.z_calls.append(('tick',0))
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',Hot.Bus64),patch.object(N,'Bus',Hot.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),0)
        bindings=[]
        for chunk in z['chunks']:
            start=chunk['origin']&8191;actual=bytes(m.ram[chunk['physical_bank']][start:start+len(chunk['data'])])
            bindings.append(dict(name=chunk['name'],bank=chunk['physical_bank'],CPU=chunk['origin'],bytes=len(actual),matches=actual==chunk['data'],actual_SHA256=H(actual),source_SHA256=H(chunk['data'])))
        print('ZELDA_BGM_COLD',json.dumps(bindings),flush=True)
        N.invoke(m,'SoundTestEnter')
        N.invoke(m,'SoundTestBuildPage')
        N.put(m,CrossoverMenuState=8)
        def press(button):
            T.Q.P.O.UI.key(m,button)
            T.Q.P.O.UI.key(m,0)
        def go(index):
            for _ in range(len(rows)):
                if N.get(m,'SoundTestHero')==index:return
                press(4)
            raise AssertionError(('Actual BGM navigation bound',index))
        if prior:
            go(names.index(prior));press(128)
            for _ in range(4):Hot.normal_nmi(m)
            press(16)
        after=[]
        for chunk in z['chunks']:
            start=chunk['origin']&8191;actual=bytes(m.ram[chunk['physical_bank']][start:start+len(chunk['data'])])
            after.append(dict(name=chunk['name'],matches=actual==chunk['data'],first_difference=next((i for i,(a,b)in enumerate(zip(actual,chunk['data']))if a!=b),None),actual_SHA256=H(actual)))
        print('ZELDA_BGM_AFTER_PRIOR',prior,json.dumps(after),flush=True)
        index=names.index('ZELDA II LINK')
        go(index)
        assert N.get(m,'SoundTestHero')==index
        for cue in range(14):
            source=Zelda.Common.Bus(nsf,original);m.z_calls=[]
            press(128)
            diffs=[];counts={'init':0,'tick':0};voice=sha256();hardware=sha256()
            for frame in range(frames):
                m.z_calls=[];T.clear(m)
                Hot.normal_nmi(m)
                for kind,value in m.z_calls:
                    counts[kind]+=1
                    if kind=='init':
                        assert value<len(Zelda.TRACKS)
                        if component_init_policy and Zelda.TRACKS[value]==24:
                            # Theinstalledbufferedcomponent's InitClear
                            # always resets57privatebytes. NSF24 itself is a
                            # shorteffect entry that omits that reset. Match
                            # theexistingcomponent entrypolicy while retaining
                            # thepriorAPUimage and originalNSF note interpreter.
                            for at in Zelda.Common.STATE:list.__setitem__(source,at,0)
                        Zelda.Common.call(source,0x87F9,a=Zelda.TRACKS[value]-1)
                    else:Zelda.Common.call(source,0x8803)
                m.program=z
                port=Zelda.projection(m);want=Zelda.Common.state(source)
                state_diff=[(i,a,b)for i,(a,b)in enumerate(zip(port,want))if a!=b]
                apu=bytes(m[0x7282+i]for i in range(16))
                if state_diff or apu!=bytes(source.apu[:16]):
                    diffs.append(dict(frame=frame,calls=list(m.z_calls),state=state_diff[:16],
                        APU=[(i,a,b)for i,(a,b)in enumerate(zip(apu,source.apu[:16]))if a!=b]))
                voice.update(apu)
                hardware.update(bytes(v for at,value in m.joint_io_writes if 0x4000<=at<=0x4017 for v in(at&255,value)))
            result=dict(cue=cue,requested_source_track=Route.TRACKS[cue],expected_index=Route.INDICES[cue],counts=counts,
                mismatched_frames=len(diffs),first_mismatch=diffs[:2],voice_SHA256=voice.hexdigest(),hardware_SHA256=hardware.hexdigest())
            cases.append(result);print('ZELDA_BGM_CUE',json.dumps(result),flush=True)
            press(16)
            if cue<13:press(1)
    return dict(source_only=True,Mesen=False,ROM_files=0,current_SHA256=H(raw),rows=selected,
        actual_Zelda_row=index,current_cold_component_bindings=bindings,prior_music=prior,after_prior_bindings=after,cases=cases,frames_per_cue=frames,
        reference_Init24_policy='ExistingcomponentInitClear57 mirrored by zeroingonlysourceprivateSTATE beforeoriginalNSF24; priorAPU retained'if component_init_policy else'LiteralNSFinitializer, includingitsnonresettrack24effectentry',
        passed=all(not c['mismatched_frames']and c['counts']['tick']>0 for c in cases),
        source_SHA256=H(Path(__file__).read_bytes()))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--frames',type=int,default=96);ap.add_argument('--prior');a=ap.parse_args()
    raw=T.ROM.read_bytes();q=run(raw,a.frames,a.prior)
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes());allq['ZeldaII_BGM_current_1214'+('_after_'+a.prior if a.prior else'')]=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')

if __name__=='__main__':main()
