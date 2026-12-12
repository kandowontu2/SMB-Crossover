"""Find actual indirect-read exceptions without depending on a live host."""
import compose_ryu_class_fast_1211 as C
import check_ryu_actual_component_1211 as Unit

B = Unit.B
p = C.fast()
_,raw,_ = B.source()
for track in (15,13,9,19,11,6):
    a = B.SourceMemory(raw,0)
    b = Unit.R.Memory(raw,p,0)
    for tick in range(72):
        is_init=tick==0
        B.invoke(a,p,0xbfe0 if is_init else 0x8000,track-1 if is_init else 0)
        try:
            B.invoke(b,p,p['APIs']['Init' if is_init else 'Play'],track-1 if is_init else 0)
        except Exception:
            print('fault',track,tick,hex(b.pc),[name for name,v in p['symbols'].items() if v==b.pc])
            raise
        u,v=B.projection(a),B.projection(b)
        if u!=v or a.events!=b.events:
            print('difference',track,tick,[(hex(B.STATE[i]),j,k) for i,(j,k) in enumerate(zip(u,v)) if j!=k][:15])
            print('events',a.events[:7],b.events[:7])
            raise AssertionError('Diverged')
    print('typed smoke',track,flush=True)
