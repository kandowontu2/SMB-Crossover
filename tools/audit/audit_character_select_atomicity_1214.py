"""Finite actual character-select busy-NMI publication investigation.

No ROM files/emulator. Candidate bytes exist only in the source-model arena;
the BGM owner integrates the approved shared guard into its one composer.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_lives_portraits_1214 as I
import qualify_lives_portrait_isr_1214 as Fork
import compose_roster_canonical_names_1214 as Names

T,N=I.T,I.T.N
H=lambda b:sha256(b).hexdigest()
off=lambda b,pc:16+b*8192+(pc&8191)
GUARD=bytes.fromhex('ad07734902f007490af0034c928060')

def candidate(raw):
    assert raw[off(127,0xe372):off(127,0xe372)+3]==bytes.fromhex('209280')
    assert raw[off(126,0x85a5):off(126,0x85a5)+13]==bytes.fromhex('ad0260d006ad0a73c902603860')
    out=bytearray(raw);out[off(127,0xe372):off(127,0xe372)+3]=bytes.fromhex('20f0e4')
    out[off(127,0xe4f0):off(127,0xe4f0)+15]=GUARD
    return bytes(out)

def regs(c):return c.a,c.x,c.y,c.p,c.sp,c.pc

def busy(c,raw):
    m=Fork.clone(c.memory);m.bundle=dict(m.bundle,raw=raw)
    # This established bus caches mapped PRG ROM bytes in its CPU list.
    # Rebind the fixed E window as well as future mapper reads.
    for window,tag in enumerate(tuple(m.rawtags)):
        if tag&128:m.raw_page(window,tag)
    cpu=N.NesMPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
    before=regs(cpu);frame=T.peek(m,0x101+cpu.sp,0x200);smc=T.peek(m,0x15a,0x17b)
    assert N.get(m,'NmiDisable')==255
    assert T.peek(m,0xe372,0xe375)==raw[off(127,0xe372):off(127,0xe372)+3],('Current E127 opcode view',T.peek(m,0xe372,0xe375).hex(),raw[off(127,0xe372):off(127,0xe372)+3].hex())
    T.clear(m);cpu.nmi();minimum=cpu.sp;heads=[];entry=T.point(cpu)
    for steps in range(200000):
        if(cpu.pc,cpu.sp)==(before[5],before[4]):break
        minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Busy NMI BRK',T.point(cpu))
        if cpu.pc in(0xe33c,0xe36d,0xe372,0xe4f0,0xe4f3,0xe4f7,0xe4fe,0x8092):heads.append((T.point(cpu),T.peek(m,cpu.pc,cpu.pc+3).hex(),cpu.a,cpu.p))
        cpu.step()
    else:raise AssertionError(('Busy NMI bound',T.point(cpu)))
    assert regs(cpu)==before and T.peek(m,0x101+cpu.sp,0x200)==frame and T.peek(m,0x15a,0x17b)==smc
    assert not any(a in(0x2006,0x2007,0x4014)for a,v in m.joint_io_writes),'Actual busy NMI cannot consume queue/OAM'
    apu=[(a,v)for a,v in m.joint_io_writes if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015]
    return m,dict(cycles=cpu.processorCycles,minimum_SP=minimum,APU=apu,NMI_entry=entry,heads=heads,
        CHR_registers=[(a,v)for a,v in m.joint_io_writes if 0x5120<=a<=0x5130],
        Reload=m[0x146],DMA=False)

def one(raw,initial,pre_keys,key):
    bundle=dict(T.W.Symbols.bundle(),raw=raw);identity=I.Current.Cadence.Previous.roster(raw)[initial]
    changed=candidate(raw);samples=[];seen=set();active=False
    class CPU(Names.Fixture.CurrentAuditCPU):
        def step(self):
            nonlocal active
            m=self.memory
            if active and len(samples)<8 and N.get(m,'SelectedCharacter')==0 and m[0x146] and N.get(m,'NmiDisable')==255:
                signature=T.peek(m,0x147,0x153)+T.peek(m,0x73e0,0x73ef)
                if signature!=old_meta and signature not in seen:
                    seen.add(signature)
                    before=list(m.chr_latches);a,old=busy(self,raw);b,new=busy(self,changed)
                    assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram)), 'Exact actual native title audio state'
                    assert old['APU']==new['APU'] and a.rawtags==b.rawtags,'Actual audio requests/maps exact'
                    assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)
                    assert T.peek(a,0x4ae,0x503)==T.peek(b,0x4ae,0x503),'Busy queue retained'
                    assert list(b.chr_latches)==before and b[0x146]==m[0x146],('Guard missed source cut',T.point(self),list(m.rawtags),m[0x7307],before,list(b.chr_latches),m[0x146],b[0x146],new)
                    if list(a.chr_latches)!=before:
                        # Offline projection: real busy NMI performed no DMA,
                        # so its hardware OAM is the preceding committed image.
                        for i,value in enumerate(old_oam):list.__setitem__(a,0x200+i,value)
                        mixed=I.pixel_summary(a)
                        samples.append(dict(point=list(T.point(self)),selected=0,MarioVariant=m[0x730a],
                            old_hardware_CHR=before,busy_old=old,busy_guarded=new,
                            mixed_old_OAM_new_CHR_indexed_SHA256=mixed['normalized_indexed_pixels_SHA256'],
                            preceding_committed_indexed_SHA256=old_pixels['normalized_indexed_pixels_SHA256']))
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',I.Hot.Bus64),patch.object(N,'Bus',I.Hot.Bus64),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        m=T.Q.P.O.UI.seed(bundle,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32);I.Hot.normal_nmi(m)
        I.Hot.normal_nmi(m)
        for value in pre_keys:T.Q.P.O.UI.key(m,value);I.Hot.normal_nmi(m)
        name_before=T.Q.P.O.UI.menu_name(m)[0]
        old_meta=T.peek(m,0x147,0x153)+T.peek(m,0x73e0,0x73ef)
        old_oam=T.peek(m,0x200,0x300);old_pixels=I.pixel_summary(m)
        active=True;result=T.Q.P.O.UI.key(m,key);active=False
        complete=Fork.clone(m);complete.bundle=dict(complete.bundle,raw=changed)
        for window,tag in enumerate(tuple(complete.rawtags)):
            if tag&128:complete.raw_page(window,tag)
        I.Hot.normal_nmi(m);I.Hot.normal_nmi(complete)
        assert m.chr_latches==complete.chr_latches and m.vram==complete.vram
        assert tuple(map(bytes,m.ram))==tuple(map(bytes,complete.ram))
        final=I.pixel_summary(m);final_changed=I.pixel_summary(complete)
        assert final==final_changed,'Complete normal NMI publication remains exact'
        assert T.peek(m,0x146,0x153)==T.peek(complete,0x146,0x153)
        assert T.peek(m,0x200,0x300)==T.peek(complete,0x200,0x300)
        name_after=T.Q.P.O.UI.menu_name(m)[0]
    return dict(passed=True,initial=initial,pre_keys=pre_keys,input=key,before=name_before,after=name_after,
        bad_old_busy_cuts=samples,foreground_cycles=result.get('CPU',result.get('cycles')),normal_final_publication_exact=True,
        final_selected=N.get(m,'SelectedCharacter'),final_MarioVariant=m[0x730a],
        scope='Genuine initialized menu producers with current archive/audio, source-only instruction cuts. Mixed image is offline old committedOAM/new hardwareCHR projection. Native physical scheduling/visual reproduction remains root-owned.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=I.ROM.read_bytes();image=candidate(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(parent_SHA256=H(raw),source_model_candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0,guard_PC=0xe4f0,guard=GUARD.hex(),rows={})
    outer['character_select_atomicity_1214']=q
    for label,initial,pre,key in(('select_into_Mini','MARIO',None,32),('left_into_Mini','MINI MARIO',[1],2),
        ('right_into_Mario','MARIO',[2],1),('select_out_of_Mini','MINI MARIO',[],32)):
        # Select intoMini starts at its genuine previous alternate ordinal.
        if pre is None:
            cycle=I.Current.Cadence.Previous.roster(raw)['MINI MARIO']['cycle'];pre=[32]*(cycle-1)
        q['rows'][label]=one(raw,initial,pre,key);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        r=q['rows'][label];print('SELECT_ATOMICITY',label,r['before'],r['after'],len(r['bad_old_busy_cuts']),flush=True)
    q['source_qualified']=all(r['passed']for r in q['rows'].values())
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')

if __name__=='__main__':main()
