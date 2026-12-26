"""Separate29Brow+cursor successor, preserving the rejected25B proposal."""
from pathlib import Path
from hashlib import sha256
import json
import plan_options_changed_row_1225 as Prior

ROOT=Path(__file__).resolve().parents[2]
PARENT=Prior.PARENT
H=lambda b:sha256(b).hexdigest()
SOURCE='d71d98069ed7ddca5a26093cb3258f4566f780e54f79f3818f6542845e05dbec'
PROOF='b96c1a1b4dc4af2ea74952171373a624b9b6478d041e2fed3c75f869e156dc78'
WRITER=Prior.WRITER.replace(' bcs $bc7c',' bcs $bc34')


def local_records(raw):
    assert H(Path(Prior.__file__).read_bytes())==SOURCE
    q=json.loads((ROOT/'build/split-isr-1215/receipt.json').read_bytes())[Prior.KEY]
    assert H(json.dumps(q,separators=(',',':')).encode())==PROOF
    rows=[dict(offset=r['offset'],before=bytes.fromhex(r['before_hex']),after=bytes.fromhex(r['after_hex']),role=r['role'])for r in q['records']]
    code,labels=Prior.Asm.assemble(WRITER,0xbc00);assert len(code)==47 and labels['Cursor']==0xbc2b
    rows[0]=dict(rows[0],after=code)
    for r in rows:assert raw[r['offset']:r['offset']+len(r['before'])]==r['before'],('Pinnedlocalpreimage',r['role'])
    return rows


apply=Prior.apply
def compose(raw):return apply(raw,local_records(raw))
def inverse(image):
    q=json.loads((ROOT/'build/split-isr-1215/receipt.json').read_bytes())[Prior.KEY]
    parent=bytearray(image)
    for r in q['records']:parent[r['offset']:r['offset']+len(bytes.fromhex(r['before_hex']))]=bytes.fromhex(r['before_hex'])
    rows=local_records(bytes(parent));return apply(image,rows,True)
