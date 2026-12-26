"""Independent boundary contracts for the diagnostic observer, not the ROM.

These check a blank-rendering NTSC clock and observed PPU latches in memory.
They do not establish instruction-subcycle placement or hardware qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse,importlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
KEY='Music_phase_observer_contract_1225'


def check(source):
 m=importlib.import_module('observe_music_c108_cadence_1225')
 assert H(Path(m.__file__).read_bytes())==source
 rows=[]
 def record(name,actual,expected):
  assert actual==expected,(name,actual,expected)
  rows.append(dict(case=name,observed=actual))
 p=m.Phase();p.hardware_on=True
 p.advance(29780,0);record('edge_not_early_at_89340_dots',[p.dots,len(p.pending)],[89340,0])
 p.advance(1,0);record('next_instruction_crosses_89342_dot_edge',[p.dots,len(p.pending),p.pending[0]['dots']],[89343,1,89342])
 record('status_observes_vblank',p.status(0x23),0xa3)
 record('status_read_clears_flag',p.status(0x23),0x23)
 record('status_read_retains_already_latched_edge',len(p.pending),1)
 p.control(0);record('disable_retains_already_latched_edge',len(p.pending),1)
 p.control(128);record('enable_after_status_clear_has_no_rising_edge',len(p.pending),1)
 p.advance(29781,0);record('next_periodic_edge_uses_dot_not_rounded_frame_cycles',
  [p.dots,len(p.pending),p.pending[-1]['dots']],[178686,2,178684])
 q=m.Phase();q.control(128)
 record('enable_during_initial_set_flag_latches_edge',[len(q.pending),q.pending[0]['dots']],[1,0])
 q.control(128);record('repeated_enabled_control_does_not_retrigger',len(q.pending),1)
 q.control(0);q.control(128);record('new_off_on_transition_during_vblank',len(q.pending),2)
 r=m.Phase();r.normal_origin_now();r.advance(2273,0)
 record('blank_interval_has_not_ended_at_6819_dots',r.vblank_flag,True)
 r.advance(1,0);record('blank_interval_has_ended_at_6822_dots',r.vblank_flag,False)
 s=m.Phase();s.active=True;s.enabled_span=True;s.dmc_on=True
 try:s.advance(1,0)
 except m.UnboundTiming:rows.append(dict(case='DMC_cannot_silently_omit_DMA',observed='refused'))
 else:raise AssertionError('DMC timing was silently accepted')
 try:s.normal_origin_now()
 except m.UnboundTiming:rows.append(dict(case='setup_scheduler_cannot_rearm_inside_Load',observed='refused'))
 else:raise AssertionError('An active load was reanchored by setup')
 ppu=m.PPUShadow();ppu.write(0x2006,0x1f);ppu.write(0x2006,0xae)
 record('address_pair_sets_t_v_and_resets_w',list(ppu.state()[:4]),[0x1fae,0x1fae,0,0])
 ppu.write(0x2005,0x28);ppu.write(0x2005,0x12)
 record('scroll_writes_change_t_without_repairing_v',list(ppu.state()[:4]),[0x2c45,0x1fae,0,0])
 ppu.data_access();record('unit_read_increment',ppu.v,0x1faf)
 ppu.write(0x2000,4);ppu.data_access();record('control_selects_32_byte_increment',ppu.v,0x1fcf)
 ppu.write(0x2006,0x11);record('first_address_write_sets_w',ppu.w,1)
 prior=ppu.v;ppu.read_status();record('status_resets_w_without_repairing_v',[ppu.w,ppu.v],[0,prior])
 assert H(Path(m.__file__).read_bytes())==source
 return rows


def main(a):
 p=a.output/'receipt.json';outer=json.loads(p.read_bytes());rows=check(a.observer_sha)
 q=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,
  source_SHA256=H(Path(__file__).read_bytes()),observer_SHA256=a.observer_sha,cases=len(rows),rows=rows,
  scope='Isolated diagnostic Phase/PPUShadow contracts only. No Start, CPU execution, subcycle MMIO/DMA, native cadence, ROM or delivery qualification.')
 previous=outer.get(KEY)
 if previous and previous!=q:q['previous_results']=previous.get('previous_results',[])+[{k:v for k,v in previous.items()if k!='previous_results'}]
 outer[KEY]=q;tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(outer,separators=(',',':'))+'\n');tmp.replace(p)
 print('MUSIC_PHASE_OBSERVER_CONTRACTS',len(rows),a.observer_sha,flush=True)


if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path)
 a.add_argument('--observer-sha',required=True);main(a.parse_args())
