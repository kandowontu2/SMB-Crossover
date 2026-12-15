"""Bind actual full-area palettes and published menu P3 variants."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json
import audit_character_select_nmi_budget_1214 as Probe
import compose_aligned_menu_checkpoint_1214 as Layer
from check_tmnt_render_oa import location,address

H=lambda b:sha256(b).hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Probe.I.ROM.read_bytes();image=Layer.compose(raw);b=dict(Probe.T.W.Symbols.bundle(),raw=image)
    tables={}
    for name in('WaterPaletteData','GroundPaletteData','UndergroundPaletteData','CastlePaletteData'):
        at=location(b,name);v=image[at:at+36]
        assert v[:3]==bytes.fromhex('3f0020')and v[-1]==0,(name,'Source-bound full32-color palette',v.hex())
        assert v[3+0x19:3+0x1c]==bytes.fromhex('163027')
        tables[name]=dict(file_offset=at,CPU=address(b,name),SHA256=H(v),packet=v.hex(),P2=v[28:31].hex(),P3=v[32:35].hex())
    at=location(b,'QueueMegaManFacePalette');bank=(at-16)//8192;pc=address(b,'QueueMegaManFacePalette')
    body=image[at:at+200];starts=[i for i in range(len(body)-7)if body[i:i+5]==bytes.fromhex('a9068503b9')]
    assert len(starts)==1,('Exact current six-byte face-palette copy loop',starts)
    pos=starts[0];target=body[pos+5]|body[pos+6]<<8;table_at=16+bank*8192+(target&8191)
    expected=bytes.fromhex('3f1d030f37173f1d030f30103f1d030f36173f1d030c3c1c3f1d03003010')
    assert image[table_at:table_at+30]==expected,('Exact current five face-palette rows',bank,hex(target))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());published=Counter();examples={}
    for key in('all101_menu_NMI_budget_1214','all101_menu_NMI_return_budget_1214'):
        domain=outer[key];assert domain['image_SHA256']==H(image)and domain['complete']
        for name,row in domain['rows'].items():
            for label,case in row['inputs'].items():
                for cmd in case['commands']:
                    start,n=cmd['address'],cmd['length'];data=bytes.fromhex(cmd['data'])
                    if start<=0x3f1d and start+n>=0x3f20:
                        value=data[0x3f1d-start:0x3f20-start].hex();published[value]+=1
                        if len(examples.setdefault(value,[]))<8:examples[value].append([name,label,case['target']])
    q=dict(source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),image_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        full_area_tables=tables,face_palette=dict(physical_PRG=bank,copy_CPU=pc+pos,copy_prefix=body[pos:pos+17].hex(),
            table_CPU=target,file_offset=table_at,SHA256=H(expected),five_packets=[expected[i:i+6].hex()for i in range(0,30,6)]),
        actual_909_menu_packets_P3_writes=dict(published),examples=examples,
        globally_constant_P3=False,
        conclusion='Reject unconditional P3[0F3617] removal: real initialized current menu packets publish both0F3717 and0F3617. Area initializers alone do not imply a lifetime constant. Existing face-palette data also contains three other authored rows. No ROM/source-transform changes.')
    outer['menu_P3_palette_invariant_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps(q,separators=(',',':')))

if __name__=='__main__':main()
