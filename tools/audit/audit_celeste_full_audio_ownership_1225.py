"""Current Celeste full-call ownership, with retained native evidence only.

No emulator, candidate transform or music schedule runs. The tiny unchanged
mapper leaves execute only to bind the raw0/alt4 dispatch predicates. Native
events are consumed from root's existing full BGM trace, not regenerated.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
from verify_native_relocation import NesMPU
import audit_celeste_mmc5_status_1225 as Status
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_Celeste_full_audio_ownership_1225'
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)
ALIASES=(43,109,110,119,120,125,127)


def bind(raw,b,p,h):
    value=bytes.fromhex(h);assert raw[off(b,p):off(b,p)+len(value)]==value,(b,hex(p))
    return dict(physical_PRG=b,PC=f'{p:04X}',bytes=len(value),hex=h,SHA256=H(value))


class LeafBus(list):
    def __init__(self,raw,e):
        super().__init__([0]*65536);self.raw=raw;self.tags=[254,191,240,e|128];self.writes=[]
    def __getitem__(self,a):
        if isinstance(a,int)and a>=0x8000:
            tag=self.tags[(a-0x8000)//8192]
            assert tag&128,('Leaf must stop before RAM entry',hex(a),tag)
            return self.raw[off(tag&127,a)]
        return list.__getitem__(self,a)
    def __setitem__(self,a,v):
        if isinstance(a,int):
            if a>=0x8000:raise AssertionError(('ROM write',a))
            self.writes.append((a,v))
            if a in(0x5114,0x5115,0x5116,0x5117):self.tags[a-0x5114]=v
        return list.__setitem__(self,a,v)


def dispatch(raw):
    rows=[]
    for e in ALIASES:
        m=LeafBus(raw,e);m[0x6002]=0;m[0x730a]=4;m[0x5015]=3;m.writes=[]
        c=NesMPU(memory=m,pc=0xb565)
        trace=[]
        for _ in range(32):
            if c.pc==0xaa23:break
            trace.append([m.tags[(c.pc-0x8000)//8192],c.pc]);c.step()
        assert c.pc==0xaa23 and m[0x5015]==3
        # Genuine JSR/RTS stack writes are retained; the only non-stack write
        # in this leaf must select A5, with no expansion-disable write.
        outside=[w for w in m.writes if not 0x100<=w[0]<0x200]
        assert outside==[(0x5115,0x85)],outside
        m.tags[1]=0x85;m.writes=[];c=NesMPU(memory=m,pc=0xbb92)
        for _ in range(12):
            if c.pc==0xdb00:break
            c.step()
        assert c.pc==0xdb00 and m.tags[2]==6 and m.writes==[(0x5116,6)]
        rows.append(dict(E_physical_PRG=e,raw=0,alt=4,AA23_route=trace,
            pre_host_5015_write=False,gate='A5:BB92 -> C=RAM6 -> DB00'))
    return rows


def native(raw):
    path=ROOT/'build/celeste-bgm-registers-1225/receipt.json';blob=path.read_bytes();q=json.loads(blob)
    source=ROOT/'tools/audit/probe_celeste_bgm_registers_1225.py'
    assert q['ROM_SHA256']==PIN and q['passed']and H(source.read_bytes())==q['source_SHA256']
    d=q['receipt']['diagnostic'];hosts=d['host_calls'];events=d['registers'];assert len(hosts)==67
    assert all(r['physical_type']==49 and r['physical_address']==6*8192+0x1b00 for r in hosts)
    first,last=hosts[0]['cycle'],hosts[-1]['cycle']
    active=[r for r in events if r['cycle']>=first]
    reads=[r for r in active if r['kind']=='read'and r['address']==0x5015]
    assert [r['value']for r in reads]==[0]+[3]*66
    assert all(r['PC']==0xdb8d and r['physical_type']==49 and r['physical_address']==6*8192+0x1b8d for r in reads)
    pre=[r for r in events if r['kind']=='write'and r['address']==0x4015 and r['PC']==0xaa36]
    post=[r for r in active if r['kind']=='write'and r['address']==0x4011]
    assert len(pre)==len(post)==67
    for r in pre:assert (r['value'],r['physical_type'],r['physical_address']//8192)==(15,47,5)
    for r in post:assert (r['value'],r['PC'],r['physical_type'],r['physical_address']//8192)==(0,0xaadf,47,5)
    intervals=[]
    for i,h in enumerate(hosts):
        a=hosts[i-1]['cycle']if i else -1;b=h['cycle']
        p=[r for r in pre if a<r['cycle']<b];assert len(p)==1
        end=hosts[i+1]['cycle']if i+1<len(hosts)else 10**18
        s=[r for r in post if b<r['cycle']<end];assert len(s)==1
        intervals.append(dict(NMI=h['NMI'],frame=h['frame'],pre_4015_lead_CPU_cycles=b-p[0]['cycle'],post_4011_delay_CPU_cycles=s[0]['cycle']-b))
    writes5015=[r for r in active if r['kind']=='write'and r['address']==0x5015]
    assert Counter((r['PC'],r['value'])for r in writes5015)==Counter({(0xc6e7,0):2,(0xc704,15):2,(0xdb98,3):1})
    assert all(r['physical_type']==49 and r['physical_address']//8192==6 for r in writes5015)
    # This window demonstrates the full wrapper, but no DMC attack. Do not
    # turn a conditional hardware consequence into an observed truncation.
    assert not any(r['address']in(0x4010,0x4012,0x4013,0x5010,0x5011)for r in active)
    assert not any(r['address']==0x4015 and r['value']&16 for r in active)
    histogram=Counter((r['kind'],r['address'],r['PC'],r['physical_type'],r['physical_address']//8192,r['value'])for r in events)
    return dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(blob),source_SHA256=q['source_SHA256'],
        observer_script_SHA256=q['script_SHA256'],emulator_SHA256=q['emulator_SHA256'],host_calls=67,
        host_frame_half_open=[hosts[0]['frame'],hosts[-1]['frame']+1],reads5015=[0]+[3]*66,
        steady_external_5015_disables=0,vanilla_4015_0F_before_every_host=True,vanilla_DAC_0_after_every_host=True,
        DMC_starts_in_window=0,DMC_truncation_observed=False,intervals=intervals,
        register_histogram=[dict(kind=k[0],address=k[1],callback_PC=k[2],physical_type=k[3],physical_bank=k[4],value=k[5],count=n)for k,n in sorted(histogram.items())],
        callback_PC_contract='Read/write callbacks report the PC after the instruction. AA36 owns AA33 STA4015; AADF owns AADC STY4011; DB8D owns DB8A LDA5015. Do not treat callback PCs as instruction heads.',
        scope='Root actual controller-opened BGM Hero66 first music cue, cold start plus64 settled physical frames. Native register observations, no recorded audio/waveform, gameplay or physical-cart qualification.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    banks,archive=Status.decode(raw)
    bound=[bind(raw,127,0xf05d,'ad450148a9e08d15514cb9bc'),
        bind(raw,96,0xbcb9,'4cdfbe'),bind(raw,96,0xbedf,'08ad0260c9199004c921900cad7d72c919f005a9bf4c34fe4c3bfe'),
        bind(raw,127,0xfe34,'288d15514c48b4788a4cbcbc'),
        bind(raw,63,0xb448,'08ad0773c908f0052033b4b0034c31b5'),
        bind(raw,63,0xb531,'adff5f29018dff5fadda72c982d010a9ff8dda72a9008d11408d15408d1550'),
        bind(raw,63,0xb550,'2868ad7107f00ead0260c91bd012ade55f2908f017ad026020ccae4cd8f0'),
        bind(raw,63,0xae8d,'ad0a73c90460'),bind(raw,63,0xaecc,'d00a208daef005ad0b73c92060'),
        bind(raw,5,0xaa23,'ad7107d0044c9fb7eaa9ff8d1740a90f8d1540'),
        bind(raw,5,0xaaac,'2092bba9008d01018d0201a9008d05018d04018d03018d0001acd507ad54012903f007eed507c030900698f003ced5078c114060'),
        bind(raw,5,0xbb92,'ad0a7349040d0260d008a9068d16514c00db4c22ae'),
        bind(raw,5,0xb7db,'a9018d7107851ea9008d77078d5b07850f8d07608d1260aec973add0738d0260'),
        bind(raw,5,0xb85b,'205df04c6fb8a9008dcd738d15408d15508d1140'),
        bind(raw,5,0xaa52,'a9008d1550'),
        bind(raw,29,0xa42f,'ad0260cdda72f05c8dda72a900'),
        bind(raw,29,0xa45a,'8d10508d1550'),
        bind(raw,29,0xa4ec,'ad7107f007ad77072901f028'),
        bind(raw,29,0xa512,'8d1550'),bind(raw,99,0xa4da,'a9008d15408d15508d1140')]
    bound.extend(bind(raw,e,0xf0d8,'f005a9008d1550ad450148a9858d15512023aa4ccef0')for e in ALIASES)
    sources=['src/music_drivers/vanilla_music.s','src/music_drivers/audio.s','src/sound_test.s','src/guest_audio.s',
        'src/mmc5_sfx.s','tools/audit/compose_celeste_host_1214.py','tools/audit/audit_celeste_mmc5_status_1225.py']
    q=dict(source_only=True,ROM_changed=False,Mesen=False,new_allocation=False,source_SHA256=H(Path(__file__).read_bytes()),
        ROM_SHA256=PIN,archive=archive,current_exact_extents=bound,dispatch_leaf_cases=dispatch(raw),native=native(raw),
        current_BGM_chain='Native normal/lag NMI -> F05D -> A96:BCB9/BEDF -> fixedFE34 -> A63:B448/B531. OuterMode0 enters nativeA5:AA23 -> B79F/B7B4 browser. PlayingHero66 wrapper temporarily sets Mode1/raw0 and reenters F05D -> sameforeignroute -> A63:B565/AECC -> fixedF0D8 withZ1 -> A5:AA23 SndOn -> AAAC/BB92 -> RAM6:DB00 -> AAAF -> AADC -> RTS.',
        gameplay_chain='Unpaused Mode1/raw0/alt4 enters the same vanillaA5 SndOn/host/vanillaDACtail. GuestAudioBegin/Finish on F06F are bypassed. This is static current source ownership, not a new gameplay native observation.',
        external_5015_owners=[dict(site='A5:AA54',role='Vanilla pause-entry disable; no host tick while pause handler runs'),
            dict(site='A5:B869',role='Stopped browser, not playing SoundTestAudioTick'),
            dict(site='A99:A4DF',role='Browser reset/selection transition'),
            dict(site='A63:B54D',role='One-time previous GuestAudioCharacter=82 cleanup; writesFF to72DA before disable'),
            dict(site='A29:A45D',role='Guest owner-change reset only on foreignF06F path'),
            dict(site='A29:A512',role='Guest silent finish only on foreignF06F path'),
            dict(site='fixedF0DC',role='Vanilla foreign-owner disable, skipped byZ1 raw0/alt4 gate'),
            dict(site='WRAM6:C6E4/C701 andDB95/Stop',role='Celeste own initialization/recovery/stop')],
        hardware_semantics=[dict(URL='https://www.nesdev.org/wiki/DMC',contract='4011 loads the7-bit output level, still mixed while DMC disabled. Clearing4015bit4 clears bytes remaining, but the already buffered output may finish; not an instantaneous DAC mute.'),
            dict(URL='https://www.nesdev.org/wiki/MMC5_audio',contract='5015 reads length status, writes channel enable. OriginalCore4017FF writes are intentional and retained; the additional vanilla wrapper4017FF is separately visible.')],
        confirmed_regression='Current full-call wrapper owns extra pre-host4015=0F and post-host4011=vanillaDAC_Counter writes absent from standaloneDB00 fixture and original core playback API.',
        conditional_consequence='If a source DMC note remains in flight at the next host call, the preamble clears its unread-byte count. After any note attack, the vanilla tail overwrites its DAC bias, even without a new source DAC command. This is register-level consequence, not this67-call capture of an active note.',
        not_claimed=['Hardware root cause or fixed audio','N8Pro status defect','Gameplay native qualification','Observed DMC sample truncation in67-call cue','All caller/interrupt paths','Unused host padding as a new grant'],
        next_gate='Root full-context native trace with a real source DMC attack; fund and qualify an owner-specific wrapper repair before any driver edit.',
        source_bindings={s:H((ROOT/s).read_bytes())for s in sources})
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_FULL_AUDIO_OWNERSHIP',KEY,H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
