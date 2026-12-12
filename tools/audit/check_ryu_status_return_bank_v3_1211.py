"""Run the frozen lifetime suite against the combined return/AvFX overlay."""
import json
from pathlib import Path

import check_ryu_status_return_bank_v2_1211 as V
import patch_ryu_status_return_bank_v3_1211 as P


def main():
    if V.OUT.exists():
        q=json.loads(V.OUT.read_bytes())
        if q.get('classified_world_failure'):
            q.setdefault('prior_overlay_evidence',[]).append(dict(receipt_SHA256=V.C.H(V.OUT.read_bytes()),
                candidate_SHA256=q['candidate_SHA256'],classified_world_failure=q['classified_world_failure']))
            V.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    V.P=P
    V.LOADED=dict(V.LOADED)
    for path in(Path(__file__),Path(P.__file__)):V.LOADED[path.relative_to(V.ROOT).as_posix()]=V.C.H(path.read_bytes())
    try:V.main()
    finally:
        q=json.loads(V.OUT.read_bytes());q['only_A102_return_edge_and_E_footers_changed']=False
        q['A102_return_and_Ryu_late_play_edges_plus_E_footers_only']=True
        q['runtime_adapter']='check_ryu_status_return_bank_v3_1211 binds fixed V3 overlay to frozen V2 checker and lifetime suite.'
        V.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('RYU_RETURN_BANK_V3_RECEIPT '+V.C.H(V.OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
