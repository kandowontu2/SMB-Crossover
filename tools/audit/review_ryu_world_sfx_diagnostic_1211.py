"""Annotate world-AvFX failures with side/request/frame and a bounded trace."""
from collections import deque
import json
from pathlib import Path
from unittest.mock import patch

import compose_ff_class_music_1211 as Class
import review_ryu_status_lifetime_1211 as R

SELF=Path(__file__).resolve();SHA=R.C.H(SELF.read_bytes())


def main():
    out=R.R.OUT;old=out.read_bytes();q=json.loads(old)
    if q.get('failure'):
        q.setdefault('world_fixture_diagnostics',[]).append(dict(receipt_SHA256=R.C.H(old),failure=q['failure'],bindings=q['bindings'].copy()))
    q['bindings'][SELF.relative_to(R.C.ROOT).as_posix()]=SHA
    out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    start=R.T.Q.P.start;nmi=R.T.normal_nmi
    def marked_start(image,name):
        m=start(image,name);m.ry_world_side='candidate'if R.C.H(image)==R.R.PIN else'baseline'
        m.ry_world_tick=0;m.ry_world_request=None;return m
    def traced_nmi(m):
        if not hasattr(m,'ry_world_side'):return nmi(m)
        value=R.T.N.get(m,'AvAudioRequest')
        if value:m.ry_world_request=value;m.ry_world_tick=0
        trace=deque(maxlen=48);old_watch=R.CPU.watch
        def watch(c):trace.append([*R.T.point(c),c.sp,c.a,c.x,c.y,c.p,*c.memory.rawtags])
        R.CPU.watch=watch
        try:
            result=nmi(m);m.ry_world_tick+=1;return result
        except BaseException as error:
            raise AssertionError(dict(side=m.ry_world_side,request=m.ry_world_request,tick=m.ry_world_tick,
                error=repr(error),recent=list(trace),stack=R.T.peek(m,0x1d0,0x200).hex(),
                fields=R.R.fields(m,('SelectedCharacter','RgAudioCharacter','XgAudioCharacter','RgAudioSong','XgAudioStatus','AvAudioId','AvAudioMask'))))from error
        finally:R.CPU.watch=old_watch
    with patch.object(R.C,'parent',Class.parent),patch.object(R.T.Q.P,'start',marked_start),patch.object(R.T,'normal_nmi',traced_nmi):R.main()


if __name__=='__main__':main()
