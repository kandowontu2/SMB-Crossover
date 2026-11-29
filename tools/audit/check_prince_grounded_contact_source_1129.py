"""Actual cold/Main first-face replay of the new private-first contact packet."""
import json
from pathlib import Path
from unittest.mock import patch
import compose_prince_grounded_contact_1129 as Build
import check_prince_pipe_face_source_1129 as Existing


if __name__=='__main__':
    raw=Build.recover_installed(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
    image=Build.compose(raw)
    with patch.object(Existing,'Fix',Build):q=Existing.prefix(image,True)
    print(json.dumps(q,separators=(',',':')),flush=True)
