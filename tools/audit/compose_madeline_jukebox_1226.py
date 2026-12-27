"""Private in-memory composition against E27B. No installer or publisher."""
from hashlib import sha256
from pathlib import Path
import json
import component_madeline_art_1226 as Art
import compact_madeline_names_1226 as Names
import component_jukebox_1226 as Juke
import component_madeline_actor_1226 as Actor
import pack_madeline_music_1226 as Music
import compact_celeste_chase_1226 as Chase
import component_celeste_trill_1226 as Packet
import component_madeline_bgm_route_1226 as BgmRoute

H = lambda value: sha256(value).hexdigest()


def inverse(image, records):
    for row in reversed(records):
        image = Art.apply(image, [row], True)
    return image


def source_parent(installed):
    """Recover only the exact pinned parent from this component's journal."""
    deferred=Path(__file__).resolve().parents[2]/'docs/qa/deferred-music-composition-1226.json'
    if deferred.exists():
        outer=json.loads(deferred.read_bytes())
        if H(installed)==outer['candidate_SHA256']:
            assert outer['qualified_for_delivery'] and outer['native_qualified']
            from compose_deferred_music_1226 import source_parent as undo_deferred
            installed=undo_deferred(installed)
    if H(installed)=='2800d2c9f80ed4e35681590a88b6c36359a73886bc1f68dfa128aadf1501e947':
        from component_madeline_wall_facing_1226 import source_parent as undo_wall
        installed=undo_wall(installed)
    if H(installed)==Art.PIN:
        return installed
    path=Path(__file__).resolve().parents[2]/'docs/qa/madeline-composition-1226.json'
    receipt=json.loads(path.read_bytes())
    assert H(installed)==receipt['candidate_SHA256'],'Unknown nightly; no inferred inverse'
    records=[dict(row,before=bytes.fromhex(row['before']),after=bytes.fromhex(row['after'])) for row in receipt['records']]
    original=inverse(installed,records)
    assert H(original)==Art.PIN==receipt['parent_SHA256']
    return original


def build(raw, *, flag_address, flag_mask, carrier_evidence):
    assert H(raw) == Art.PIN
    reference, donor, *_ = Chase.C.inputs()
    assert H(donor) == Art.DONOR_PIN
    image, records, proof = raw, [], {}
    def append(stage):
        nonlocal image
        image = Art.apply(image, stage)
        records.extend(stage)
    stage, proof['carrier'] = Names.carrier_plan(raw)
    proof['carrier_closure'] = Names.carrier_closure(raw)
    append(stage)
    stage, proof['art'] = Art.plan(raw)
    append(stage)
    stage, proof['graphics'] = Art.compact_graphics_plan(raw)
    append(stage)
    stage, proof['names'] = Names.plan(raw, flag_address=flag_address, flag_mask=flag_mask)
    append(stage)
    stage, proof['jukebox'] = Juke.plan(raw, promoted_aliases=(1,),
        promoted_identity_evidence='Combined hero1 descriptor, canonical name and actor route in this exact candidate.')
    append(stage)
    places = {row['name']:row['A_half_open'] for row in proof['jukebox']['placements']}
    origins = dict(worker=(81, proof['names']['conditional_spare_A_half_open'][0]),
        bridge=(98, 0xb9b3), gate=(98, 0xb9c5), commit=(98, 0xb9cf),
        cycle=(98, places['SERVICES'][1]), pose=(98, places['MAIN'][1]), frames=(98, 0xbd68))
    stage, proof['actor'] = Actor.plan(raw, image, donor, origins=origins,
        flag_address=flag_address, flag_mask=flag_mask, carrier_evidence=carrier_evidence)
    append(stage)
    banks, proof['music'], _, _ = Music.build(raw, donor, reference,
        flag_address=flag_address, flag_mask=flag_mask)
    image, packet = Packet.pack(image, banks)
    records.extend(packet['records'])
    proof['packet'] = {key:value for key,value in packet.items() if key != 'records'}
    stage,proof['BGM_route'] = BgmRoute.plan(image)
    append(stage)
    assert inverse(image, records) == raw
    assert image[:16] == raw[:16] and len(image) == len(raw)
    changed = {i for row in records for i in range(row['offset'], row['offset']+len(row['after']))}
    assert all(i in changed for i,(a,b) in enumerate(zip(raw,image)) if a != b)
    for bank, low, high in ((108,0xcf32,0xd000),(116,0xce5b,0xce6e),
                            (62,0xa0d3,0xa275),(110,0xfd41,0xfd80)):
        assert Art.at(image,bank,low,high-low) == Art.at(raw,bank,low,high-low)
    for low, high in ((743,756),(935,969)):
        assert image[Art.chr_at(low):Art.chr_at(high)] == raw[Art.chr_at(low):Art.chr_at(high)]
    meta = dict(source_only=True, installed=False, native_qualified=False,
        parent_SHA256=H(raw), candidate_SHA256=H(image), flag_address=flag_address,
        flag_mask=flag_mask, carrier_evidence=carrier_evidence, proof=proof, reversible=True,
        source_files={Path(module.__file__).name:H(Path(module.__file__).read_bytes())
                      for module in (Art,Names,Juke,Actor,Music,Packet,BgmRoute)},
        changed_record_count=len(records), changed_bytes=sum(a != b for a,b in zip(raw,image)))
    meta['source_files'][Path(__file__).name]=H(Path(__file__).read_bytes())
    return image, meta, records


def receipt(metadata, records):
    return dict(metadata, records=[dict(offset=row['offset'],role=row['role'],
        before=row['before'].hex(),after=row['after'].hex()) for row in records])
