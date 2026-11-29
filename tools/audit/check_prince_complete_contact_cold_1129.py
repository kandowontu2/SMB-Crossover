"""Verify actual menu/cold materialization of the complete private-first packet."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import compose_prince_complete_contact_1129 as Complete
import check_prince_pipe_controls_1123 as Replay


def check(raw):
    Game=Replay.Game
    packet=SimpleNamespace(extract=Complete.Loader.extract,COOKIE=Complete.Loader.Pipe.Packet.COOKIE)
    with patch.object(Game,'proof_parent',Complete.Loader.extract),patch.object(Game,'Replay',SimpleNamespace(Packet=packet)):
        model,opening=Game.cold(raw)
    parts,rows,cookie,payload=Complete.Loader.extract(raw)
    actual=bytes(model.ram[1][:len(parts[3])])
    assert actual==parts[3],[(hex(0xA000+i),a,b)for i,(a,b)in enumerate(zip(actual,parts[3]))if a!=b][:16]
    headers=[bytes(model.ram[k][0x1FE0:0x1FF0])for k in(2,3)]
    assert headers==[cookie,cookie]
    return dict(passed=True,ROM_SHA256=Complete.H(raw),opening=opening,
        private_intended_SHA256=Complete.H(parts[3]),private_actual_SHA256=Complete.H(actual),
        private_bytes=len(actual),decoded_rows=rows,payload_bytes=payload,
        both_committed_headers_exact=True,no_gameplay_seeds=True,outputs=0,Mesen=False)


if __name__=='__main__':
    raw=Complete.Grounded.recover_installed(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
    print(json.dumps(check(Complete.compose(raw))),flush=True)
