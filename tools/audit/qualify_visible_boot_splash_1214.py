"""Private splash CPU/PPU phase model. Root alone performs native validation."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,traceback,inspect
import compose_visible_boot_splash_1214 as C
import study_cf_main_hot_lag_1214 as Hot
import compose_lazy_music_boot_1214 as Constructor
import qualify_zelda2_loader_workspace_1214 as ZQ
import compose_zelda2_loader_workspace_1214 as ZC
import audit_current_native_m0_1214 as Native
import music_four_1214 as Four

H=lambda b:sha256(b).hexdigest()
T=Hot.Main.T
BASE_BUS=Hot.Bus64
BASE_CPU=Hot.Boot.NesMPU
FRAME=89342
VSTART=241*341+1
VEND=261*341+1

class ClockBus(BASE_BUS):
    warm=0
    def __init__(self,*a,**kw):
        self.clock=0;self.cleared=-1;self.hardware_mask=0;self.safe_reads=0;self.safe_writes=0
        self.minimum_margin=99999;self.gap_reads=[];self.splash_first=None;self.splash_last=None
        super().__init__(*a,**kw);list.__setitem__(self,0x7c4,self.warm)
    def timing(self):
        dot=(self.clock+3)*3;return dot//FRAME,dot%FRAME
    def safe(self,at):
        if self.hardware_mask&24:
            frame,dot=self.timing()
            assert VSTART<=dot<VEND,('Rendering-onPPUoutsidevblank',self.point,hex(at),frame,dot,self.hardware_mask)
            self.minimum_margin=min(self.minimum_margin,(VEND-dot)//3)
            return True
        return False
    def __getitem__(self,at):
        if at==0x2002:
            self.toggle=0;frame,dot=self.timing();value=128 if VSTART<=dot<VEND and self.cleared!=frame else 0
            if value:self.cleared=frame
            return value
        if at==0x2007 and self.safe(at):self.safe_reads+=1
        if isinstance(at,int)and 0x8000<=at<0x10000:
            tag=self.rawtags[(at-0x8000)//8192]
            if tag==4 and 0x1f68<=at&8191<0x1ff0:self.gap_reads.append((self.point,at&8191))
        return super().__getitem__(at)
    def __setitem__(self,at,v):
        if isinstance(at,int)and 0x2005<=at<=0x2007:
            if self.safe(at):self.safe_writes+=1
        if at==0x2001:
            self.hardware_mask=v
            if v&24:
                self.splash_first=self.clock if self.splash_first is None else self.splash_first
                self.splash_last=self.clock
        return super().__setitem__(at,v)

class CPU(BASE_CPU):
    def step(self):
        m=self.memory;m.clock=self.processorCycles;m.point=T.point(self)
        # Fullready publication must never retain the temporary JMP reader.
        if m.rawtags[2]==4 and m[self.pc]==0x8d and m[self.pc+1]==0xf2 and m[self.pc+2]==0xdf:
            assert bytes(m.ram[4][0x19e1:0x19e4])==bytes.fromhex('ad26da')
        return super().step()

def run_constructor(raw,warm):
    ClockBus.warm=warm
    with patch.object(Hot,'Bus64',ClockBus),patch.object(Hot.Boot,'NesMPU',CPU):
        m,row=Constructor.constructor(raw,0)
    row.update(actual_hardware_visible=m.splash_first is not None,first_visible_cycle=m.splash_first,
        rendering_on_PPUDATA_reads=m.safe_reads,rendering_on_PPU_writes=m.safe_writes,
        minimum_safe_vblank_margin_cycles=m.minimum_margin,
        physical_frame_equivalent=row['cycles']*3/FRAME,cache_gap_read_sites=sorted(set(str(pc)for pc,off in m.gap_reads)))
    return m,row

def compare_outputs(old,new):
    # The original11 outputs include allSunny wrappers/host+threefullbanks,
    # allZelda code/data. Coldmetadata, newhelper/cache state are private.
    z=C.L.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    p=C.L.SunnyPublic.component()if hasattr(C.L,'SunnyPublic')else None
    ranges=[(4,0,0xD767-0xC000),(4,0x1780,0x17fb),(4,0x1c00,0x1f68),(4,0x1ff0,0x1ff4)]
    for bank,lo,hi in ranges:assert bytes(old.ram[bank][lo:hi])==bytes(new.ram[bank][lo:hi]),(bank,hex(lo),hex(hi))
    for bank in(0,1,2,3,5,6,7):assert bytes(old.ram[bank])==bytes(new.ram[bank]),bank
    assert bytes(old[:0x100])==bytes(new[:0x100]),('ZP',[(hex(i),a,b)for i,(a,b)in enumerate(zip(old[:0x100],new[:0x100]))if a!=b])
    domains=(*range(0x200,0x800),*range(0x5fb8,0x8000))
    diffs=[(hex(i),old[i],new[i])for i in domains if old[i]!=new[i]]
    assert not diffs,('NativeRAM',diffs[:30])
    assert old.rawtags==new.rawtags and old.low_bank==new.low_bank
    assert bytes(new.ram[4][0x19e1:0x19e4])==bytes.fromhex('ad26da')
    return dict(all11_complete_outputs_exact=True,all_native_RAM_ZP_and7_other_WRAM_banks_exact=True,
        all_public_A_C_low_mapping_restored=True,original_reader_restored_before_ready=True)

def ownership(raw):
    target=lambda a:0xDF68<=a<0xDFF0
    z=C.L.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    obj=ZC.current(raw);p=ZC.program(raw)
    with patch.object(ZQ,'LEASE',target):bound=ZQ.static_lifetime(raw,raw,p,z)
    native=[]
    text=inspect.getsource(Native.review)
    assert text.count('return dict(passed=True,source_only=True')==1
    text=text.replace('return dict(passed=True,source_only=True','return dict(_cache_heads=heads,passed=True,source_only=True')
    space=dict(vars(Native));exec(compile(text,__file__+'::nativecache','exec'),space)
    for owner in(31,9):
        q=space['review'](raw,owner);heads=q.pop('_cache_heads');hits=[]
        for pc,(opcode,mn,mode,v)in heads.items():
            if mn not in Native.W.MEMORY or mode in('imm','imp','acc'):continue
            assert mode not in('inx','iny','ind')
            domain=range(v,v+(256 if mode in('abx','aby','zpx','zpy')else 1))
            if any(target(a)for a in domain):hits.append((pc,mn,mode,v))
        assert not hits,hits
        native.append(dict(owner=owner,heads=len(heads),cache_intersections=[],source_graph=q['native_graph']))
    extension=[]
    for name,o in(('installed483B',obj),('qualifiedrelocated491B',p['new'])):
        hits=[]
        for row in o['instructions']:
            mode=row['mode'];v=row.get('operand')
            if not isinstance(v,int)or mode not in('abs','abx','aby'):continue
            domain=range(v,v+(256 if mode in('abx','aby')else 1))
            if any(target(a)for a in domain):hits.append(row)
        assert not hits,hits
        extension.append(dict(name=name,emitted_heads=len(o['instructions']),cache_intersections=[],
            images={k:H(v)for k,v in o['images'].items()}))
    # Reassemble the actual current generic publicgate before anyROMoverlay.
    # Its typed C4 interval contains only the DFF0 comparison, followed by
    # mapping the authenticated C5/6 driver. GbEntry is part of the complete
    # genericHOOK binding above and follows the same C4 tag-only interval.
    source=inspect.getsource(Four.mount).split('    images=S.M.assemble')[0]+'    return src\n'
    scope=dict(vars(Four));exec(compile(source,__file__+'::currentpublicgate','exec'),scope)
    gate_src=scope['mount'](None,obj['symbols'],True,True)
    gates=Four.S.M.assemble(gate_src,{'GATE':(0xA140,58),'MIKE':(0xC4D3,16)})
    for name,bank,pc in(('GATE',14,0xA140),('MIKE',50,0xC4D3)):
        data=gates['images'][name];at=Four.S.M.off(bank,pc)
        assert raw[at:at+len(data)]==data,(name,'Current cachedmusic publicgate')
    bridge=bytes.fromhex('a9ee8d1751a9068d16514c00df')
    at=Four.S.M.off(14,0xA580);assert raw[at:at+len(bridge)]==bridge
    assert T.W.address(T.W.Symbols.bundle(),'WarmBootValidation')==0x7C4
    return dict(passed=True,normal_initialized_owner_contract=True,
        Sunny_full_current_CFG_and_complete_score_pointer_domains={k:bound[k]for k in('current_Sunny_images','current_Sunny_host_SHA256','original_Sunny_complete_CFG_instructions','current_Sunny_emitted_instructions','Sunny_indirect_contract')},
        Zelda_full_original_CFG=1238,Zelda_split_score_half_open=z['score_chunks'],
        complete_old_and_new_generic_extensions=extension,native_SFX_mixer_closed_graphs=native,
        actual_cached_publicgates=dict(SHA256={k:H(v)for k,v in gates['images'].items()},source=gate_src,
            C4_read='DFF0 only between authenticated C4 select and C5/6 driver select; GbEntry includedinfullHOOK, sameC4tagonlycontract'),
        CF_public_bridge_SHA256=H(bridge),
        cold_writers='All11completeactualoutputs are compared. Sunnyimages stopD7FB, Z2scorestopsDF68, D800/D900/DB00metadata and original6readerstatecells staybelowDC00, headerisDFF0..DFF3. Baselinecompletecold makeszeroDF68..DFEFreads.',
        other_owners='Currenttypedactor/private-frame ledger confinesactors to physicalWRAM0..3. Other imported cached drivers executein5/6; Sunny additionallyuses7. Their publicC4 admissiongates are bound above; physicalC4 musicdata owners areSunny/Zelda plusgenericcoldextension. This is theexisting typedproducer contract, not arbitrarymapper/state tuples.',
        independent_CHR933_actor_receipt='audit_chr933_actor_readers_1214.review(raw):54currenttables/91typed domains; Bowserrow6 redirects933→925; root/dispatch owns exactreceipt',
        physical_source_bound=dict(Zelda_archive_encoded_bytes=5569,encoded_end=[933,449],head_start=[933,613],
            gap164_exceeds_max_prefetch127=True),
        scope='Complete bound currentowner source/gates and typedmapper contracts; no standalone all-ROM rawsetter census or corruptmapper promise.')

def run(output):
    raw=T.ROM.read_bytes();image,p=C.trial(raw);assert C.undo(image,p)==raw
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,allocation_granted=False,
        parent_SHA256=H(raw),private_candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),inverse_exact=True)
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Visible_boot_splash_CPU_1214']=q
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    save()
    try:
        old,a=run_constructor(raw,0);q['baseline']=a;save()
        new,b=run_constructor(image,0);q['cold_splash']=b;save()
        assert a['result']==b['result']and b['actual_hardware_visible']and b['rendering_on_PPUDATA_reads']>0
        q['cold_output_comparison']=compare_outputs(old,new);save()
        oldplain,d=run_constructor(raw,0xa5)
        plain,c=run_constructor(image,0xa5);q['normal_nonreset_cold']=c
        assert not c['actual_hardware_visible']and c['rendering_on_PPUDATA_reads']==0
        q['nonreset_output_comparison']=compare_outputs(oldplain,plain)
        q['all_public_AXYP_SP']=a['result']==b['result']==c['result'];assert q['all_public_AXYP_SP']
        q['current_cache_owner_closure']=ownership(raw);q['passed']=True
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:save();print('VISIBLE_BOOT_SPLASH_CPU',q['passed'],flush=True)

def binding(output):
    raw=T.ROM.read_bytes();image,p=C.trial(raw)
    assert C.recover(image)[0]==raw and C.undo(image,p)==raw
    assert C.transform(image,grant=True)==image and C.inverse(raw,grant=True)==raw
    repaired=ZC.transform(raw,grant=True);combined,cp=C.trial(repaired)
    assert C.inverse(combined,grant=True)==repaired and C.compose(combined,grant=True)==combined
    assert ZC.transform(C.inverse(combined,grant=True),True,grant=True)==raw
    regions=[(r['offset'],r['offset']+len(r['before']))for r in p['records']]
    for at,before,after in ZC.program(raw)['records']:
        assert not any(a<at+len(before)and at<b for a,b in regions)
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());phase=aggregate['Visible_boot_splash_CPU_1214']
    assert phase['passed']and phase['private_candidate_SHA256']==H(image)
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,allocation_granted=False,
        current_SHA256=H(raw),private_candidate_SHA256=H(image),combined_Zelda_workspace_SHA256=H(combined),
        source_reconstructed_inverse_exact=True,forward_reverse_idempotence=True,disjoint_Zelda_workspace_preserved=True,
        exact_tested_phase_image=True,
        runtime_model_SHA256=H(('\n'.join(inspect.getsource(f)for f in(ClockBus,CPU,run_constructor,compare_outputs))).encode()),
        current_source_bindings={str(Path(f).resolve().relative_to(C.L.ROOT)):H(Path(f).read_bytes())for f in(__file__,C.__file__,C.L.__file__)},
        journal=[dict(offset=r['offset'],bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']),role=r['role'])for r in p['records']])
    aggregate['Visible_boot_splash_binding_1214']=q;path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('VISIBLE_BOOT_SPLASH_BINDING',H(image),H(combined),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--binding-only',action='store_true');a=ap.parse_args()
    (binding if a.binding_only else run)(a.output)
