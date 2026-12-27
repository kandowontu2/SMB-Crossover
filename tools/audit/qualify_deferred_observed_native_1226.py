"""Measure real audio reentry separately from legitimate busy-NMI nesting.

All rendering assertions remain strict. The held IRQ patch is never applied;
only its independently qualified read-only observer is reused.
"""
from unittest.mock import patch
from hashlib import sha256
from pathlib import Path
import json
import qualify_deferred_music_native_1226 as N
import component_bgm_irq_gate_1226 as Observer

def controller(image,cases,*,prefix_boot=True):
    text=Observer.instrument_controller(N.controller(image,cases,prefix_boot=prefix_boot),image)
    old="if observed and depth>1 and #af.deep_NMI_contexts<8 then\n  af.deep_NMI_contexts[#af.deep_NMI_contexts+1]=context(emu.getState(),true)\n end"
    assert text.count(old)==1
    text=text.replace(old,"""if observed and depth>1 then
  af.deep_NMI_count=(af.deep_NMI_count or 0)+1
  local ctx=context(emu.getState(),true)
  if not ctx.actual_native_NMI_prefix or ctx.nmi_disable<128 then
   af.unsafe_deep_NMI_count=(af.unsafe_deep_NMI_count or 0)+1
  end
  if #af.deep_NMI_contexts<8 then af.deep_NMI_contexts[#af.deep_NMI_contexts+1]=ctx end
 end""",1)
    old="assert(lazy.max_NMI_depth==1,'No nested audio NMI')"
    assert text.count(old)==1
    text=text.replace(old,"""assert(af.max_tick_depth==1 and af.max_backend_depth<=1,'No actual audio tick or backend reentry')
 assert(af.tick_entries==af.tick_returns and af.backend_entries==af.backend_returns,'Balanced actual audio calls')
 assert(af.final_active_ticks==0 and af.final_active_backends==0,'No live audio call at exit')
 assert(#af.reentry_events==0 and (af.unsafe_deep_NMI_count or 0)==0,'Nested NMIs must use the native busy path')""",1)
    return text

def verify(image,cases,*,receipt_name='deferred-observed-native-1226.json',prefix_boot=True,downloads=False):
    # Save the original producer so this patch cannot recursively call itself.
    original=N.controller
    def wrapped(*args,**kwargs):
        with patch.object(N,'controller',original):
            return controller(*args,**kwargs)
    with patch.object(N,'controller',wrapped):
        report=N.verify(image,cases,receipt_name=receipt_name,prefix_boot=prefix_boot,downloads=downloads)
    report['observer_sources']={Path(mod.__file__).name:sha256(Path(mod.__file__).read_bytes()).hexdigest()
        for mod in (Observer,)}
    report['observer_sources'][Path(__file__).name]=sha256(Path(__file__).read_bytes()).hexdigest()
    report['reentry_scope']='Actual AudioTick and backend call frames, with balanced returns; physical busy-NMI nesting is counted separately. Rendering assertions remain strict.'
    Path('docs/qa',receipt_name).write_text(json.dumps(report,separators=(',',':'))+'\n')
    return report
