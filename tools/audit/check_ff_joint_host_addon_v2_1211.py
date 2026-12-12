"""Run the frozen FF source checker against versioned V2 APIs in memory."""
import compose_ff_joint_host_addon_v2_1211 as C
import check_ff_joint_host_addon_1211 as Frozen

FROZEN_FRESH_INVERSE=Frozen.fresh_inverse


def fresh_inverse(raw,image):
    C.FROZEN_PROGRAM.cache_clear();C.FROZEN_PLAN.cache_clear()
    return FROZEN_FRESH_INVERSE(raw,image)


class Recorder(Frozen.Recorder):
    def __init__(self):
        super().__init__()
        # Frozen checks watch FF calls only. In V2 those use the dedicated
        # entry, while old owners retain literal parent JCallBridge.
        self.s=dict(self.s);self.s['JCallBridge']=self.s['JFfCallBridge']


if __name__=='__main__':
    C.OUT.parent.mkdir(parents=True,exist_ok=True)
    Frozen.C=C;Frozen.Recorder=Recorder;Frozen.fresh_inverse=fresh_inverse;Frozen.main()
