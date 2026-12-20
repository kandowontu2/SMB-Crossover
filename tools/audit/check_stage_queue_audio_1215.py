"""Compare frame-indexed APU/MMC5 writes after the stage music request."""
import sys
from unittest.mock import patch
import check_lives_music_start_1215 as base
import study_stage_queue_1215 as trial


class Identity:
    @staticmethod
    def compose(raw):
        return raw
    inverse = compose


def run(names, component=trial):
    # Count physical frames from the queue store, even on missed Main updates.
    hook = base.HOOK.replace('local i=#musicProbe.ticks+1',
                             'local i=frame-musicProbe.first+1')
    hook = hook.replace('musicProbe.pending or', 'musicProbe.frames[i] or')
    hook = hook.replace('musicProbe.pending=p', 'musicProbe.frames[i]=p')
    hook = hook.replace('ticks={},', 'ticks={},frames={},')
    hook = hook[:hook.index('emu.addMemoryCallback(guarded(function()')] + '''
emu.addEventCallback(guarded(function()
 if not musicProbe then return end
 while #musicProbe.ticks<64 and #musicProbe.ticks<frame-musicProbe.first do
  local p=musicProbe.frames[#musicProbe.ticks+1] or {count=0,hash=0,mmc=0,pitch=0}
  table.insert(musicProbe.ticks,{p.count,p.hash,p.mmc,p.pitch})
 end
 if #musicProbe.ticks==64 then musicProbe.frames={} end
end),emu.eventType.endFrame)
'''
    # Avoid overwriting earlier comparisons grouped by Main call.
    original = base.json.loads
    def ledger(data):
        root = original(data)
        class Ledger(dict):
            def setdefault(self, key, value):
                assert key == 'music_start_1215'
                return super().setdefault('stage_queue_physical_audio_1215', value)
        return Ledger(root)
    from types import SimpleNamespace
    proxy = SimpleNamespace(loads=ledger, dumps=base.json.dumps)
    with patch.object(component, 'Parent', Identity, create=True), patch.object(base, 'Music', component), \
         patch.object(base, 'HOOK', hook), patch.object(base, 'json', proxy):
        base.run(names)


if __name__ == '__main__':
    if sys.argv[1] == '--tokens':
        import study_stage_tokens_1215 as tokens
        run(sys.argv[2:], tokens)
    elif sys.argv[1] == '--refill':
        import study_stage_refill_1215 as refill
        run(sys.argv[2:], refill)
    else:
        run(sys.argv[1:])
