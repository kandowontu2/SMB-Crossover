"""Private on-demand composition with an exact journal; no installer.

Building bytes is separate from root's final source/native qualification.
This does not adopt the held IRQ-body experiment or publish a nightly.
"""
from hashlib import sha256
from pathlib import Path
import json
import component_deferred_music_boot_1226 as Core
import component_deferred_game_1226 as Game
import component_deferred_confirm_1226 as Confirm
import component_deferred_bgm_guard_1226 as Browser
import component_music_owner_groups_1226 as Groups
import component_lag_menu_irq_1226 as LagNmi

H=lambda b:sha256(b).hexdigest()
PARENT='2800d2c9f80ed4e35681590a88b6c36359a73886bc1f68dfa128aadf1501e947'
JOURNAL=Path(__file__).resolve().parents[2]/'docs/qa/deferred-music-composition-1226.json'

def inverse(image,records):
    out=bytearray(image)
    for row in reversed(records):
        at,before,after=row['offset'],row['before'],row['after']
        assert out[at:at+len(after)]==after,row.get('role')
        out[at:at+len(before)]=before
    return bytes(out)

def source_parent(raw):
    if H(raw)==PARENT:return raw
    receipt=json.loads(JOURNAL.read_bytes())
    assert H(raw)==receipt['candidate_SHA256'],'Unknown nightly; no inferred inverse'
    rows=[dict(row,before=bytes.fromhex(row['before']),after=bytes.fromhex(row['after']))for row in receipt['records']]
    result=inverse(raw,rows)
    assert H(result)==receipt['parent_SHA256']==PARENT
    return result

def build(raw):
    parent=source_parent(raw)
    image,core=Core.candidate(parent)
    core_hash=H(image)
    records=[dict(row,role=row.get('role','On-demand music core'))for row in core['records']]
    proofs={}
    for mod in (Game,Confirm,Browser,LagNmi):
        rows,proof=mod.plan(parent)
        image=Game.Old.apply(image,rows)
        records.extend(rows);proofs[Path(mod.__file__).stem]=proof
    assert inverse(image,records)==parent
    assert len(image)==len(parent) and image[:16]==parent[:16]
    changed={i for row in records for i in range(row['offset'],row['offset']+len(row['after']))}
    assert all(a==b or i in changed for i,(a,b)in enumerate(zip(parent,image)))
    modules=(Core,Groups,Game,Confirm,Browser,LagNmi)
    source_files={Path(mod.__file__).name:H(Path(mod.__file__).read_bytes())for mod in modules}
    source_files[Path(__file__).name]=H(Path(__file__).read_bytes())
    meta=dict(parent_SHA256=PARENT,candidate_SHA256=H(image),source_only=True,
        installed=False,native_qualified=False,source_files=source_files,
        core_candidate_SHA256=core_hash,core_envelope=core['envelope'],
        core_bytes=core['used'],component_proofs=proofs,exact_inverse=True,
        records=len(records),changed_bytes=sum(a!=b for a,b in zip(parent,image)),
        IRQ_body_experiment_included=False,lag_menu_IRQ_gate_included=True,
        simultaneous_two_players_included=False,
        pending='Root final consumer/fault/interrupt/native checks and delivery. No installation is authorized by this private builder alone.')
    return image,meta,records

def receipt(meta,records):
    return dict(meta,records=[dict(offset=r['offset'],role=r['role'],before=r['before'].hex(),after=r['after'].hex())for r in records])
