"""Exact current menu CPU/VRAM proof and 25-more-row packing capacity."""
from collections import Counter
import json
from pathlib import Path
import component_music_menu_text_1213 as C
import check_compact_music_menu_1213 as CPU

OUT=C.ROOT/'build/music-menu-text-1213/receipt.json'


def symbols():
    b=CPU.Native.E.W.Symbols.bundle()
    return {n:CPU.Native.E.W.address(b,n)for n in CPU.SYMBOL_NAMES}


def labels(raw,image,rows,s):
    music=C.music(raw)[1];pairs=pointer_cases=counts=0
    for row,model in enumerate(rows):
        for kind in (0,1):
            cues=model['common']+model['native'];count=len(cues)if kind else 14
            a,b=[CPU.fresh(code,s,row,kind,0)for code in(raw,image)]
            ca,cb=[CPU.invoke(m,s,'SoundTestInput::Count')for m in(a,b)]
            CPU.equal_cpu(a,b,ca,cb);assert ca.x==cb.x==count;counts+=1
            for index in range(count):
                if kind:
                    for code in(raw,image):
                        m=CPU.fresh(code,s,row,kind,index);CPU.invoke(m,s,'SoundTestEffectPointer')
                        pointer=m[3]|m[4]<<8;assert tuple(m[pointer:pointer+2])==cues[index][:2]
                    pointer_cases+=1
                for playing in (0,1):
                    packets=[]
                    for code in(raw,image):
                        m=CPU.fresh(code,s,row,kind,index,playing);CPU.invoke(m,s,'SoundTestQueue')
                        packet,lines=CPU.packet(m,s);packets.append(packet)
                        assert lines[0x2145]==model['name'] and m[s['R5']]==0xa5
                        assert lines[0x2224]==(cues[index][2]if kind else music[index])
                    assert packets[0]==packets[1],('Full VRAM packet',row,kind,index,playing)
                    pairs+=1
    return dict(passed=True,complete_VRAM_packet_pairs=pairs,all_valid_SFX_pointer_pairs=pointer_cases,
        actual_Count_pairs=counts,all_music_hero_SFX_status_text_and_R5_exact=True)


def inputs(raw,image,rows,s):
    bits=C.music(raw)[0];moves=plays=stops=0;flags=Counter()
    def compare(a,b,ca,cb):
        if CPU.equal_cpu(a,b,ca,cb,label_return=True):flags[ca.p,cb.p]+=1
    for row,model in enumerate(rows):
        pointer=model['variant_pointer']
        for kind in (0,1):
            cues=model['common']+model['native'];count=len(cues)if kind else 14
            for index in range(count):
                for action in (1,2,4,8,32):
                    a,b=[CPU.fresh(code,s,row,kind,index)for code in(raw,image)]
                    for m in(a,b):m[s['CrossoverMenuPressed']]=action
                    ca,cb=[CPU.invoke(m,s,'SoundTestInput',True)for m in(a,b)]
                    compare(a,b,ca,cb);assert CPU.packet(a,s)[0]==CPU.packet(b,s)[0];moves+=1
                a,b=[CPU.fresh(code,s,row,kind,index)for code in(raw,image)]
                for m in(a,b):
                    if pointer:m[pointer]=0xa5
                    m[s['CrossoverMenuPressed']]=128
                ca,cb=[CPU.invoke(m,s,'SoundTestInput',True)for m in(a,b)]
                compare(a,b,ca,cb);assert CPU.packet(a,s)[0]==CPU.packet(b,s)[0]
                assert b[s['SoundTestPlaying']]==b[s['SoundTestCommand']]==1
                if pointer:assert b[pointer]==model['variant_value'] and b[s['SoundTestSavedVariantValue']]==0xa5
                if kind:assert(b[s['SoundTestCueKind']],b[s['SoundTestCueValue']])==cues[index][:2]
                else:assert b[s['SoundTestCueValue']]==bits[index]
                plays+=1
                for m in(a,b):m[s['CrossoverMenuPressed']]=16;m[s['VRAM_Buffer1_Offset']]=0
                ca,cb=[CPU.invoke(m,s,'SoundTestInput',True)for m in(a,b)]
                compare(a,b,ca,cb);assert b[s['SoundTestPlaying']]==0 and b[s['SoundTestCommand']]==2
                if pointer:assert b[pointer]==0xa5
                stops+=1
            for action in(0,16,64):
                a,b=[CPU.fresh(code,s,row,kind,0)for code in(raw,image)]
                for m in(a,b):m[s['CrossoverMenuPressed']]=action
                ca,cb=[CPU.invoke(m,s,'SoundTestInput',True)for m in(a,b)]
                compare(a,b,ca,cb)
                if action==64:assert b[s['CrossoverMenuState']]==3
                stops+=1
    return dict(passed=True,actual_navigation_pairs=moves,actual_Play_pairs=plays,actual_idle_Stop_Back_pairs=stops,
        all_AXY_SP_P_except_V_and_nonstack_written_RAM_exact=True,
        raw_return_V_differences=[dict(parent_P=a,candidate_P=b,pairs=n)for(a,b),n in sorted(flags.items())],
        raw_entry_return_AXYP_exact=not bool(flags),external_Reset_and_GuestAudioBegin_stubbed_identically=True)


def future(raw,image,rows,s):
    def text(data):return ''.join(' 'if x==36 else str(x)if x<10 else chr(x+55)for x in data).rstrip()
    alias={'SAMUS':'SAMUS ARAN','BILL':'BILL RIZER','LANCE':'LANCE BEAN','SIMON':'SIMON BELMONT',
        'SCROOGE':'SCROOGE MCDUCK','RYU':'RYU HAYABUSA','SOPHIA':'SOPHIA III'}
    seen={alias.get(text(row['name']),text(row['name']))for row in rows}
    names=list(json.loads((C.ROOT/'docs/qa/area-music-1212.json').read_bytes())['rows'])
    extra=[name for name in names if name not in seen][:25];assert len(extra)==25
    more=list(rows)
    for name in extra:
        glyphs=bytes(36 if ch==' 'else int(ch)if ch.isdigit()else ord(ch)-55 for ch in name).ljust(22,b'\x24')
        more.append(rows[13]|dict(name=glyphs))
    p=C.make(image,more);large=C.apply(image,p['records'])
    assert C.read_rows(large)==more and C.music(large)==C.music(raw)
    for lo,hi in p['metadata']['unchanged_binaries']:assert C.Old.chunk(large,lo,hi-lo)==C.Old.chunk(raw,lo,hi-lo)
    for row in range(len(more)):
        for action,expected in((4,(row+1)%len(more)),(8,(row-1)%len(more))):
            m=CPU.fresh(large,s,row,0,0);m[s['CrossoverMenuPressed']]=action
            CPU.invoke(m,s,'SoundTestInput',True);assert m[s['SoundTestHero']]==expected
        m=CPU.fresh(large,s,row,0,0);CPU.invoke(m,s,'SoundTestQueue')
        assert CPU.packet(m,s)[1][0x2145]==more[row]['name']
    assert C.apply(large,p['records'],True)==image
    # All text packets/cue pointers are separately executed on this capacity
    # image; the added rows intentionally borrow an existing SFX profile.
    packet_proof=labels(large,large,more,s)
    return dict(passed=True,additional_rows=25,total_rows=len(more),names=extra,metadata=p['metadata'],
        navigation_cases=2*len(more),all_expanded_label_packets=packet_proof,
        existing_DK_DK_Jr_binaries_literal=True,inverse_exact=True,
        new_rows_have_no_playback_admission=True,new_SFX_profiles_or_labels_would_consume_capacity=True)


def main():
    raw=C.ROM.read_bytes();assert C.H(raw)==C.PARENT
    p=C.make(raw);image=C.apply(raw,p['records']);rows=C.read_rows(raw);s=symbols()
    assert C.apply(image,p['records'],True)==raw and C.read_rows(image)==rows and C.music(image)==C.music(raw)
    assert raw[:C.off(99,0xa000)]==image[:C.off(99,0xa000)] and raw[C.off(100,0xa000):]==image[C.off(100,0xa000):]
    for lo,hi in p['metadata']['unchanged_binaries']:assert C.Old.chunk(image,lo,hi-lo)==C.Old.chunk(raw,lo,hi-lo)
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,
        parent=C.H(raw),candidate=C.H(image),all_current_typed_rows_exact=True,inverse_exact=True,
        all_DK_DK_Jr_binaries_literal=True,metadata=p['metadata'])
    q['labels']=labels(raw,image,rows,s);print('6-bit current labels passed',flush=True)
    q['input']=inputs(raw,image,rows,s);print('6-bit current Input pairs passed',flush=True)
    q['future']=future(raw,image,rows,s)
    q['bindings']={Path(m.__file__).name:C.H(Path(m.__file__).read_bytes())for m in(C,CPU)}
    q['bindings'][Path(__file__).name]=C.H(Path(__file__).read_bytes())
    q.update(passed=True,scope='Current48 typed menu rows and exact emitted packets/cues/variant transactions.25 additional named synthetic rows share an existing SFX profile; no new playback routes, native Mesen, IRQ insertion or install claim. Raw V differences remain explicit.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_MENU_TEXT PASS current='+str(len(rows))+' plus25; free='+str(p['metadata']['free_bytes']),flush=True)


if __name__=='__main__':main()
