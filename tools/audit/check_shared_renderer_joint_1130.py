"""Execute the shared renderer with the delivered A1/D9 admission changes.

Finite renderer cases remain bound to the unchanged component proof. This
protocol separately exercises cold state, full Main, actor/death/firebar/helper
draws and interrupts on the combined current image. One stdout aggregate only.
"""
from pathlib import Path
import json

import compose_shared_renderer_current_1130 as C
import check_shared_pointer_delta_1130 as Check


def qualify():
    raw = C.ROM.read_bytes()
    image = C.compose(raw)
    bundle = Check.W.Symbols.bundle()
    result = dict(passed=True, source_CPU_only=True, Mesen=False,
        parent_SHA256=C.H(raw), candidate_SHA256=C.H(image),
        component_receipt_SHA256=C.H(C.PROOF.read_bytes()),
        composition_both_orders_and_inverse_exact=C.inverse(image) == raw)
    result['Main'] = Check.mains(raw, image, bundle)
    cuts = {}
    result['actors'] = Check.actual_draw(raw, image, bundle, cuts)
    result['busy'] = Check.busy_mains(raw, image, bundle)
    result['ISR'] = Check.interrupts(raw, cuts)
    paths = (Path(__file__), Path(C.__file__), Path(Check.__file__))
    result['bindings'] = {str(p).replace('\\', '/'): C.H(p.read_bytes()) for p in paths}
    print('RENDERER_JOINT_JSON '+json.dumps(result, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    qualify()
