"""Fresh-process inverse with the proposed Downloads bytes, in memory only.

The child patches the single ROM read before importing the constructor. No
cache from the old installed image can conceal a delivery-context dependency.
No ROM, capture, backup or emulator process is created.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/kirby-smb3-cold-inverse-1211/receipt.json'
H=lambda b:sha256(b).hexdigest()
CHILD=r'''
from pathlib import Path
import hashlib,json,sys
from unittest.mock import patch
sys.path.insert(0,'tools/audit')
image=sys.stdin.buffer.read(2097169)
assert len(image)==2097168
pin='70f25376c4970a3e8d0cb0438d50a89c7c89be2c20c658927c1da6c54ec13bb4'
assert hashlib.sha256(image).hexdigest()==pin
rom=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').resolve()
original=Path.read_bytes
reads=[]
def reader(path):
 if path.resolve()==rom:
  reads.append(str(path));return image
 return original(path)
with patch.object(Path,'read_bytes',reader):
 import compose_kirby_smb3_host_1211 as C
 assert C.ROM.read_bytes()==image
 old=C.inverse(image)
 assert C.H(old)==C.PARENT and C.compose(old)==image
 print(json.dumps(dict(passed=True,parent_SHA256=C.H(old),candidate_SHA256=C.H(image),
  cold_before_import=True,all_Downloads_reads_use_candidate=True,
  candidate_ROM_reads=len(reads),exact_roundtrip=True),separators=(',',':')))
'''


def main():
    import compose_kirby_smb3_host_1211 as C
    installed=C.ROM.read_bytes();image=C.compose(installed)
    result=subprocess.run([sys.executable,'-B','-c',CHILD],input=image,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=ROOT,timeout=240)
    assert result.returncode==0,(result.returncode,result.stdout.decode(errors='replace')[-2000:],
                                 result.stderr.decode(errors='replace')[-3000:])
    q=json.loads(result.stdout.decode())
    assert q['passed'] and q['candidate_SHA256']==C.H(image)
    q.update(Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),
        composer_SHA256=H(Path(C.__file__).read_bytes()),
        scope='Fresh source import/inverse with exact proposed Downloads reads. No installation or actual Downloads emulator launch.')
    assert C.ROM.read_bytes()==installed
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JOINT_COLD_INVERSE '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
