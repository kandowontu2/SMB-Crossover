"""Actual source BGM routes: Y0, omitted argument, canonical used art."""
from pathlib import Path
from unittest.mock import patch
import argparse,json,time,traceback
import study_bgm_legacy_wide_reset_1225 as C
import qualify_music_c108_foreign_contexts_1225 as F
import audit_lives_portraits_1214 as Pixels

H=C.H;KEY='BGM_legacy_Wide_all75_routes_1225'


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PIN
    image=C.compose(raw);omit=bytearray(raw);at=C.records(raw)[0]['offset'];omit[at:at+3]=bytes([234])*3;omit=bytes(omit)
    T,N,R=F.T,F.N,F.R;BaseCPU=R.CPU;seen={};begin=time.monotonic()
    inventory=json.loads((C.ROOT/'build/shared-attribute-render-1214/receipt.json').read_bytes())
    canonical=inventory['BGM_mode8_picture_routes_1214']['rows']
    expected=inventory['all_roster_palette_preview_pair_v2_1214']['rows']
    path=output/'receipt.json';q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),component_SHA256=H(Path(C.__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),rows={})
    def save():
        with patch.object(C.Store,'KEY',KEY):C.Store.save(path,q)
    def branch(cpu,data):
        m=R.Fork.clone(cpu.memory);m.bundle=dict(m.bundle,raw=data);m.raw_page(1,0xe3)
        c=BaseCPU(memory=m,pc=cpu.pc)
        for k in('a','x','y','p','sp','processorCycles'):setattr(c,k,getattr(cpu,k))
        for _ in range(2000000):
            if(c.pc,c.sp)==(0x82be,252):return m,c
            assert m[c.pc],('Route branch BRK',T.point(c));c.step()
        raise AssertionError(('Route branch bound',T.point(c)))
    def state(m,c):
        # The compiled shared SMC remains live despite residing in page1.
        native=T.peek(m,0,0x17b)+T.peek(m,0x101+c.sp,0x8000)
        return dict(regs=T.regs(c),native=native,RAM=tuple(map(bytes,m.ram)),maps=tuple(m.rawtags),
            low=m.low_bank,CHR=tuple(m.chr_latches),VRAM=bytes(m.vram),PPU=(m.ppuctrl,m.ppu_addr,m.toggle,m.buffer,m.upper,m.lastset))
    class CPU(BaseCPU):
        def step(self):
            m=self.memory
            if self.pc==0xacaa and m.rawtags[1]==0xe3:
                hero=m[0x73c9];kind=m[0x73ca]
                if kind==1 and hero not in seen:
                    assert self.y==0,('Actual Y0 route dominance',hero,self.y)
                    assert self.a in(0xef,0xc2,0xdb)
                    old,a=branch(self,raw);dead,b=branch(self,omit);new,c=branch(self,image)
                    sa,sb=state(old,a),state(dead,b)
                    assert sa==sb,('Omitted route argument changes public Main output',hero,[k for k in sa if sa[k]!=sb[k]])
                    assert not any(new[0x200+4*i]!=248 for i in range(48,64)),'Owned hidden OAM Ys remain hidden'
                    R.Probe.I.Hot.normal_nmi(new)
                    pix=Pixels.pixel_summary(new);ref=canonical[str(hero)]
                    assert pix['normalized_indexed_pixels_SHA256']==ref['image_SHA256'],('Canonical indexed art mismatch',hero,ref['name'],pix['normalized_indexed_pixels_SHA256'],ref['image_SHA256'])
                    # Expanded canonical pages require the real direct writer
                    # to reestablish Wide1 after this candidate clears it.
                    direct=any(page>=256 for page in pix['physical_CHR_pages'])
                    if direct:assert new[0x73ee]==1,('Direct owner failed to reestablish Wide1',hero)
                    row=dict(passed=True,hero=hero,kind=kind,name=ref['name'],actual_Y=0,actual_route_tag=self.a,
                        old_argument=m[0x16a],argument_omission_complete_Main_exact=True,
                        canonical_indexed_art_SHA256=pix['normalized_indexed_pixels_SHA256'],canonical_reference_SHA256=ref['image_SHA256'],
                        physical_used_CHR=pix['physical_CHR_pages'],visible_parts=pix['visible_parts'],wide_after=new[0x73ee],direct_requires_Wide1=direct,
                        current_CHR=list(new[0x147:0x153]),modes=list(new[0x73e0:0x73ef]))
                    seen[hero]=True;q['rows'][str(hero)]=row;save();print('BGM_LEGACY_ROUTE',hero,ref['name'],pix['physical_CHR_pages'],new[0x73ee],flush=True)
            return super().step()
    try:
        with T.context(),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus),patch.object(N,'NesMPU',CPU),\
             patch.object(R,'CPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.Q.P.E,'Cold',F.Context.Frames.Q.ISR.Prior.Long.LongCold):
            m=R.full_menu(raw,0)
            def main(pad):return T.B.main_step(m,pad,F.Context.Frames.Q.ISR.Prior.Long.LongCold())
            def press(pad):main(pad);main(0)
            main(0)
            for _ in range(128):
                if N.get(m,'OperMode_Task')==3:break
                main(0)
            press(64)
            for _ in range(128):
                if(N.get(m,'OperMode'),N.get(m,'OperMode_Task'),N.get(m,'CrossoverMenuState'),N.get(m,'DisableScreenFlag'))==(0,3,0,0):break
                main(0)
            for pad in(4,16,4,4,4,128):press(pad)
            for _ in range(32):
                if N.get(m,'CrossoverMenuState')==8 and not N.get(m,'DisableScreenFlag'):break
                main(0)
            assert N.get(m,'CrossoverMenuState')==8
            # SFX exposes all75 source rows, including the three Music aliases.
            press(32);assert N.get(m,'SoundTestKind')==1
            for _ in range(76):press(4)
        assert len(seen)==75,(len(seen),sorted(set(range(75))-set(seen)))
        q.update(passed=True,cases=75,all75_Y0=True,all75_route_argument_omission_complete_Main_exact=True,
            all75_canonical_indexed_used_art=True,all_direct_owners_reestablish_Wide1=True,seconds=round(time.monotonic()-begin,3),
            scope='Actual initialized serialMode8/SFX includesall75 aliases; paired realroute continuations compare fullMain. Candidate then executesactualnormalNMI and compares canonicalnormalizedindexedshape to retainedcharacter-select-derivedroute references. UnusedCHRslots/modes intentionallyremainstale; actualnativepixels/palette and Music-history timing remain rootgates.')
        save()
    except BaseException as e:q.update(failure=repr(e),traceback=traceback.format_exc()[-6000:]);save();raise
    print('BGM_LEGACY_ALL75_PASS',q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
