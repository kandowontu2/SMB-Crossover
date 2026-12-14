"""Current Ice50 exact menu callers and permanent320B/25-more-row proof."""
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch
import component_music_menu_packed_1213 as C
import check_music_menu_text_1213 as Previous

CPU=Previous.CPU
PARENT='874ba2268036e6ab17498ac765b84dcefde1d3f64b80f38508cc8c2a92058ac7'
OUT=C.ROOT/'build/music-menu-packed-1213/receipt.json'
PRESERVED=((0xad80,0xb500),(0xb575,0xb690),(0xb6d6,0xc000))


def literals(raw,image):
    assert raw[:C.off(99,0xa000)]==image[:C.off(99,0xa000)]
    assert raw[C.off(100,0xa000):]==image[C.off(100,0xa000):]
    for lo,hi in PRESERVED:assert C.Old.chunk(raw,lo,hi-lo)==C.Old.chunk(image,lo,hi-lo),(hex(lo),hex(hi))


def variants(image,rows,s):
    result=CPU.variants(image,rows,s)
    return dict(passed=result['passed'],rows=len(rows),all256_prior_value_transactions=result['all45_all256_prior_value_transactions'])


def labels(raw,image,rows,s):
    pairs=pointers=counts=0;names=C.music(raw)[1]
    for row,model in enumerate(rows):
        for kind in(0,1):
            cues=model['common']+model['native'];count=len(cues)if kind else 14
            a,b=[CPU.fresh(code,s,row,kind,0)for code in(raw,image)]
            ca,cb=[CPU.invoke(m,s,'SoundTestInput::Count')for m in(a,b)]
            CPU.equal_cpu(a,b,ca,cb);assert ca.x==cb.x==count;counts+=1
            for index in range(count):
                if kind:
                    for code in(raw,image):
                        m=CPU.fresh(code,s,row,kind,index);CPU.invoke(m,s,'SoundTestEffectPointer')
                        pc=m[3]|m[4]<<8
                        got=m[pc]&15 if C.is_packed(code)else m[pc]
                        assert(got,m[pc+1])==cues[index][:2]
                    pointers+=1
                for playing in(0,1):
                    packets=[]
                    for code in(raw,image):
                        m=CPU.fresh(code,s,row,kind,index,playing);CPU.invoke(m,s,'SoundTestQueue')
                        data,lines=CPU.packet(m,s);packets.append(data)
                        assert lines[0x2145]==model['name']and lines[0x2224]==(cues[index][2]if kind else names[index])
                        assert m[s['R5']]==0xa5
                    assert packets[0]==packets[1];pairs+=1
    return dict(passed=True,complete_packet_pairs=pairs,actual_Count_pairs=counts,decoded_cue_pointer_pairs=pointers,
        raw_cue_kind_byte_now_contains_label_high_nibble=True,
        actual_Input_masks_kind_and_actual_Queue_decodes_label=True,all_original_text_and_R5_exact=True)


def additions(raw,image,rows,s):
    def text(data):return ''.join(' 'if x==36 else str(x)if x<10 else chr(x+55)for x in data).rstrip()
    alias={'SAMUS':'SAMUS ARAN','BILL':'BILL RIZER','LANCE':'LANCE BEAN','SIMON':'SIMON BELMONT',
        'SCROOGE':'SCROOGE MCDUCK','RYU':'RYU HAYABUSA','SOPHIA':'SOPHIA III'}
    seen={alias.get(text(row['name']),text(row['name']))for row in rows}
    names=list(json.loads((C.ROOT/'docs/qa/area-music-1212.json').read_bytes())['rows'])
    extra=[name for name in names if name not in seen][:25];assert len(extra)==25
    more=list(rows)
    for i,name in enumerate(extra):
        glyphs=bytes(36 if ch==' 'else int(ch)if ch.isdigit()else ord(ch)-55 for ch in name).ljust(22,b'\x24')
        more.append(rows[13]|dict(name=glyphs,variant_value=(4,5)[i]if i<2 else rows[13]['variant_value']))
    p=C.make(image,more);large=C.apply(image,p['records']);assert C.read_rows(large)==more
    assert C.music(large)==C.music(raw);literals(raw,large)
    assert p['metadata']['data_end']<=0xad74 and C.Old.chunk(large,0xad80,320)==C.Old.chunk(raw,0xad80,320)
    for row in range(len(more)):
        for action,expected in((4,(row+1)%len(more)),(8,(row-1)%len(more))):
            m=CPU.fresh(large,s,row,0,0);m[s['CrossoverMenuPressed']]=action
            CPU.invoke(m,s,'SoundTestInput',True);assert m[s['SoundTestHero']]==expected
    proof=labels(large,large,more,s)
    assert C.apply(large,p['records'],True)==image
    return dict(passed=True,additional_rows=25,total_rows=len(more),new_row_names=extra,
        additional_assigned_variant_values=[4,5],
        metadata=p['metadata'],complete_expanded_packets=proof,navigation_cases=2*len(more),
        Ice320_bytes_and_all_DK_DKJr_binaries_literal=True,inverse_exact=True,
        new_rows_share_existing_SFX_profile_and_have_no_playback_admission=True)


def extra_values(raw,image,rows,s):
    # Exercise two newly admitted values and all256 prior save/restore values.
    extra=list(rows)
    for name,value in(('VALUE FOUR',4),('VALUE FIVE',5)):
        glyphs=bytes(36 if ch==' 'else ord(ch)-55 for ch in name).ljust(22,b'\x24')
        extra.append(rows[-1]|dict(name=glyphs,variant_value=value))
    p=C.make(image,extra);large=C.apply(image,p['records']);assert C.read_rows(large)==extra
    assert p['metadata']['variant_addresses']==17 and len(p['metadata']['variant_values'])==8
    proof=variants(large,extra,s);literals(raw,large)
    try:C.make(image,extra+[extra[-1]|dict(variant_value=255)])
    except AssertionError as e:assert e.args[0][0]=='Packed row dictionary bounds'
    else:raise AssertionError('Ninth distinct value must fail before output')
    return dict(passed=True,additional_values=[4,5],byte_values=p['metadata']['variant_values'],
        all_assigned_values_and_all256_prior_value_transactions=proof,
        dictionary_limit_fails_closed_before_output=True,models_have_no_new_playback_admission=True)


def main():
    raw=C.ROM.read_bytes();assert C.H(raw)==PARENT
    rows=C.read_rows(raw);assert len(rows)==50 and any(row['variant_pointer']==0x5fec for row in rows)
    p=C.make(raw);image=C.apply(raw,p['records']);assert C.read_rows(image)==rows and C.music(image)==C.music(raw)
    assert C.apply(image,p['records'],True)==raw;literals(raw,image)
    s=Previous.symbols();q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,
        parent=C.H(raw),candidate=C.H(image),inverse_exact=True,metadata=p['metadata'],
        Ice320_SHA256=C.H(C.Old.chunk(raw,0xad80,320)),all_other_banks_and_preserved_A99_ranges_literal=True)
    q['labels']=labels(raw,image,rows,s);print('Packed menu all current text/cue callers passed',flush=True)
    with patch.object(Previous,'C',C):q['input']=Previous.inputs(raw,image,rows,s)
    q['variants']=variants(image,rows,s);print('Packed menu current Input/variants passed',flush=True)
    q['additional_variant_values']=extra_values(raw,image,rows,s)
    q['capacity']=additions(raw,image,rows,s)
    q['bindings']={Path(m.__file__).name:C.H(Path(m.__file__).read_bytes())for m in(C,Previous,CPU)}
    q['bindings'][Path(__file__).name]=C.H(Path(__file__).read_bytes())
    q.update(passed=True,scope='Current50 rows actual Input/Queue callers and complete text/cue/variant behavior;25 synthetic extra rows retain Ice320B permanently. Private raw cue record layout changes explicitly. No Mesen, IRQ insertion or install qualification.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_MENU_PACKED PASS50+25 rows; permanentIce320B literal; dataend='+hex(q['capacity']['metadata']['data_end']),flush=True)


if __name__=='__main__':main()
