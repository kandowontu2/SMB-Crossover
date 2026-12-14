"""All active music-interpreter inventory and duplicate screen, memory only.

Bounded output: build/music-driver-duplicates-1213, max-files1. Source and
candidate bodies stay in memory. No ROM, emulator, capture or Git writes.
"""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from hashlib import sha256
import json
import re
import sys

import check_metroid_reclaim_1213 as Base
from verify_native_relocation import NesMPU

ROOT,ROM,H,OFF,W=Base.ROOT,Base.ROM,Base.H,Base.OFF,Base.W
OUT=ROOT/'build/music-driver-duplicates-1213/receipt.json'
PARENT='797bde6e112f138dacc45ff92c448ba5c2378cf653879bd017d9dc01de83e813'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)


def unpack(data,count):
    dictionary=data[:16];bits=128;out=bytearray()
    def read(n):
        nonlocal bits
        v=sum(((data[(bits+i)//8]>>((bits+i)&7))&1)<<i for i in range(n));bits+=n;return v
    while len(out)<count:
        if not read(1):out.append(dictionary[read(4)]if read(1)else read(8))
        else:
            lo,hi=read(8),read(8);distance=lo|((hi&240)<<4)
            assert 0<distance<=len(out)
            for _ in range((hi&15)+3):out.append(out[-distance])
    assert len(out)==count and (bits+7)//8==len(data)
    return bytes(out)


def archives(raw,doc):
    archive=raw[1048592+743*1024:1048592+743*1024+13243]
    rows=[];cursor=613
    for i in range(8):
        record=archive[557+7*i:564+7*i]
        pc,n,packed=(int.from_bytes(record[j:j+2],'little')for j in (0,2,4))
        blob=unpack(archive[cursor:cursor+packed],n);cursor+=packed
        rows.append((pc,blob))
    assert cursor==13243
    sunny=doc('docs/qa/sunny-native-component-1212.json')['images']
    for (_,blob),name in zip(rows,('SY_RAW','SY_HELPERS','SY_CORE')):
        assert H(blob)==sunny[name]['SHA256']
    payload=b''.join(raw[1048592+p*1024:1048592+(p+1)*1024]for p in (519,523,667,735,846,933))
    zelda=[];cursor=256
    for row in doc('docs/qa/zelda2-archive-1213.json')['Zelda_rows']:
        n=row['packed_bytes'];data=unpack(payload[cursor:cursor+n],row['bytes']);cursor+=n
        assert H(data)==row['SHA256'];zelda.append((row['bank'],row['address'],data))
    return rows,zelda


def inventory(raw,b,doc):
    result=[];bodies={}
    def add(name,family,users,ranges,*,note='',kind='native',extra=()):
        parts=[];metadata=[]
        for bank,pc,n in ranges:
            data=raw[OFF(bank,pc):OFF(bank,pc)+n]
            assert len(data)==n and n>0
            parts.append(data);metadata.append(dict(space='PRG',bank=bank,CPU=pc,bytes=n,SHA256=H(data)))
        for space,bank,pc,data in extra:
            parts.append(data);metadata.append(dict(space=space,bank=bank,CPU=pc,bytes=len(data),SHA256=H(data)))
        body=b''.join(parts);assert body
        bodies[name]=parts
        result.append(dict(name=name,family=family,users=users,kind=kind,capsules=metadata,
            scan_bytes=len(body),note=note,
            scan_scope='Bound current code-bearing capsules; imported capsules can also contain score/table data. Binary hits are reviewed, not automatically credited.'))
    add('SMB1','Nintendo SMB','Mario/Luigi and native SMB variants',[(5,0xa000,6290)])
    add('Shared Xg frame player','APU replay','Rygar, Ryu/Ninja Gaiden, Bass/MM10, Roll, Sophia and retained placeholder families',[(38,0xc854,0xcbe8-0xc854)],kind='replay',note='One interpreter, many stream roots; not one driver copy per character. Private native Ninja Gaiden candidate is not installed.')
    add('MM2','Capcom MM2','Mega Man music and Quick Man',[(9,0xa000,6513)],note='Quick Man explicitly maps the existing A9 and calls A000/A003.')
    add('MM3','Capcom MM3','Mega Man effects/intros',[(11,0xa000,5376)])
    add('Proto MM3','Capcom MM3','Proto Man',[(64,0xa000,8157)],note='Copied CPU entry addresses, expanded per-title directory and music data.')
    for bank in (15,16,17):add(f'Metroid {bank}','Nintendo Metroid','Samus',[(bank,0xb000,0xf56)],note='Logical selection retained by host; same native engine repeated for three score views. Unused BF56..C000 trailer excluded.')
    add('Rogue Dawn','Nintendo Metroid derivative','Rogue Dawn',[(97,0xc409,0xe000-0xc409),(62,0xbba7,669)],note='Native relocated hack driver plus typed data reader; not a second ordinary-Samus bank.')
    add('Contra','Konami early','Bill and Lance',[(23,0xa000,8192),(24,0xc000,11886-8192)])
    add('Zelda I','Nintendo Zelda','Link',[(25,0xa000,4761)])
    add('Castlevania I','Konami early','Simon; CV3/GetSu music fallback',[(27,0xa000,8192),(28,0xc000,15327-8192)],note='CV3 actor SFX do not imply a CV3 music interpreter.')
    add('Gradius','Konami early','Vic Viper',[(122,0xa000,5925)])
    add('Punch-Out','Nintendo IRD','Little Mac, Doc Louis and Mike Tyson',[(123,0xa000,8192)])
    add('StarTropics','Nintendo IRD','Mike Jones; Kung-Fu Heroes music fallback',[(115,0xa200,7480)])
    start,end=(W.address(b,n)for n in ('S2AudioNativeEntry','S2AudioCodeEnd'))
    add('SMB2 USA','Nintendo SMB2','Eight SMB2/Doki Doki characters',[(74,start,end-start)])
    packet=raw[1048592+637*1024:1048592+637*1024+8192]
    add('WWF','Rare WWF','Six wrestlers',[],extra=(('CHR-copied-A1',637,0xa000,packet[:0x6fa]),),note='One private native image, six theme selections; source score begins at A6FA.')
    add('Kirby','HAL','Kirby and Meta Knight',[(108,0xc000,2575)])
    add('SMB3 dictionary player','APU dictionary replay','SMB3 Mario/Luigi/Toad/Peach/Bowser',[(108,0xca0f,952)],kind='replay',note='SMB3 source output dictionary, not an active original SMB3 game driver.')
    add('Chip/Dale','Capcom late','Chip and Dale',[(101,0xd1b0,2676)])
    add('Darkwing Duck','Capcom late','Darkwing Duck',[(51,0xc000,3135)])
    add('Parodius','Konami late','Octopus, TwinBee and Pentarou',[(42,0xc000,4658)])
    add('DuckTales','Capcom early','Scrooge',[(49,0xc044,2257)])
    add('Kid Icarus','Nintendo Metroid-related','Pit and GB Pit',[(46,0xd500,2541)],note='Compact music-only rewrite with original score semantics, not a second full Metroid binary.')
    add('TMNT','Konami late','Four turtles',[(50,0xcf20,2930)])
    add('Final Fantasy','Square','Four classes',[(47,0xc000,1890)])
    sunny,zelda=archives(raw,doc)
    add('Sunny','Hudson/Nintendo adaptation','Sunny',[],extra=tuple(('decoded-WRAM',4,pc,data)for pc,data in sunny[:4]),note='Cold cache has one driver, three score banks; compressed input is not another executable instance.')
    add('Zelda II','Nintendo Zelda II','Zelda II Link',[],extra=tuple(('decoded-WRAM',bank,pc,data)for bank,pc,data in zelda if bank==7),note='One decoded code image; the two Music Test labels do not duplicate its driver.')
    add('Dragon Power','Bandai','Goku',[(47,0xc800,0x16b9)])
    add('Donkey Kong','Nintendo early','Donkey Kong',[(99,0xaec0,1198)])
    add('Donkey Kong Jr','Nintendo early','Donkey Kong Jr',[(48,0xdaaa,550),(99,0xb575,202)])
    add('Ice Climber','Nintendo early','Popo and Nana',[(50,0xaaa1,459),(49,0xd661,331),(49,0xded4,136)])
    add('Excitebike','Nintendo early','Excitebike',[(57,0xb180,766)])
    add('Kung Fu','Irem','Thomas',[(42,0xa324,798)])
    # These pending components are never written as a ROM. Reuse the exact
    # small extant Battletoads assembly, rather than rerunning source traces.
    import component_rcr_music_1213 as River
    rp=River.component()
    add('River City Ransom candidate','Technos','Alex and Ryan',[],kind='candidate',
        extra=tuple(('candidate-component',14 if pc<0xc000 else 18,pc,rp['images'][name])for name,(pc,_)in rp['layout'].items()if name in ('RCR_CORE','RCR_HELPERS','RCR_API')))
    bt=doc('build/toad-music-1213/extra.json')
    import component_battletoads_extra_music_1213 as Bt
    print('DRIVER_BT_TEN_SONG_SOURCE_ONLY',flush=True)
    bp=Bt.component();layout=bp['layout']
    for k,v in bt['layout'].items():assert len(bp['images'][k])==v['bytes']and H(bp['images'][k])==v['SHA256']
    add('Battletoads candidate','Rare Battletoads','Rash and Zitz',[],kind='candidate',
        extra=(('candidate-component',15,layout['BT_CORE'][0],bp['images']['BT_CORE']),),
        note='Latest ten-song extra component, including15/17/19; software-DAC songs/SFX are excluded.')
    return result,bodies


def exact_screen(bodies):
    """Every pair; 32-byte seeds, maximal extension within each capsule."""
    seed=32;indices={};hits=[];pairs=0
    for name,parts in bodies.items():
        index=defaultdict(list)
        for part,blob in enumerate(parts):
            for at in range(len(blob)-seed+1):
                data=blob[at:at+seed]
                # Reject padding and tiny repetitive tables before matching.
                if len(set(data))>=12:index[data].append((part,at))
        indices[name]=index
    for left,right in combinations(bodies,2):
        pairs+=1;blocks=[];covered=set()
        for token,positions in indices[left].items():
            other=indices[right].get(token)
            if not other:continue
            for ap,ai in positions:
                a=bodies[left][ap]
                for bp,bi in other:
                    if (ap,ai,bp,bi)in covered:continue
                    b=bodies[right][bp];back=0;n=seed
                    while ai-back>0 and bi-back>0 and a[ai-back-1]==b[bi-back-1]:back+=1
                    while ai+n<len(a)and bi+n<len(b)and a[ai+n]==b[bi+n]:n+=1
                    x,y,length=ai-back,bi-back,n+back
                    for shift in range(max(1,length-seed+1)):covered.add((ap,x+shift,bp,y+shift))
                    if length>=seed:blocks.append((length,ap,x,bp,y))
        if blocks:
            largest=sorted(set(blocks),reverse=True)[:5]
            hits.append(dict(left=left,right=right,largest=largest,
                classification='Binary overlap screen only; data, decoder boilerplate and shared tables require separate source review. No bytes credited here.'))
    return dict(engine_capsule_pairs=pairs,seed_bytes=seed,minimum_distinct_seed_bytes=12,hits=hits,
                no_semantic_compatibility_inference=True,automatic_recoverable_bytes=0)


def rebased_screen(bodies):
    """Conservative syntactic screen, explicitly not a typed CFG proof.

    Try every byte start so an inline data table cannot shift all later
    instruction boundaries. Immediate/relative/IO operands stay literal;
    direct RAM/ROM operands may translate through a consistent bijection.
    """
    count=16;indices={};decoded={};pairs=0;results=[]
    def instruction(data,at):
        if at>=len(data):return None
        mn,mode=NesMPU.disassemble[data[at]]
        if mn in ('???','BRK'):return None
        n=SIZES[mode]
        if at+n>len(data):return None
        value=int.from_bytes(data[at+1:at+n],'little')if n>1 else None
        if mode in ('abs','abx','aby','ind','zpg','zpx','zpy','inx','iny'):
            category='IO'if 0x2000<=value<0x6000 else'ROM'if value>=0x8000 else'RAM'
            key=(mn,mode,category,value if category=='IO'else None)
        else:category=None;key=(mn,mode,value)
        return n,key,category,value
    for name,parts in bodies.items():
        index=defaultdict(list)
        for part,data in enumerate(parts):
            for start in range(len(data)):
                at=start;keys=[]
                for _ in range(count):
                    row=instruction(data,at)
                    if row is None:break
                    n,key,_,_=row;keys.append(key);at+=n
                    if key[0]in ('RTS','RTI'):break
                if len(keys)==count and at-start>=32 and len({k[0]for k in keys})>=6:
                    index[tuple(keys)].append((part,start))
        indices[name]=index
    for left,right in combinations(bodies,2):
        pairs+=1;best=[];covered=set()
        for key,points in indices[left].items():
            other=indices[right].get(key)
            if not other:continue
            for ap,ai in points:
                a=bodies[left][ap]
                for bp,bi in other:
                    if (ap,ai,bp,bi)in covered:continue
                    b=bodies[right][bp];x,y=ai,bi;mapping={};reverse={};n=0;heads=0
                    while True:
                        aa,bb=instruction(a,x),instruction(b,y)
                        if aa is None or bb is None or aa[1]!=bb[1]:break
                        size,key,category,value=aa;other_value=bb[3]
                        if category in ('RAM','ROM'):
                            source=(category,value);dest=(category,other_value)
                            if source in mapping and mapping[source]!=dest or dest in reverse and reverse[dest]!=source:break
                            mapping[source]=dest;reverse[dest]=source
                        covered.add((ap,x,bp,y));x+=size;y+=size;n+=size;heads+=1
                        if key[0]in ('RTS','RTI'):break
                    if heads>=count and n>=48 and a[ai:ai+n]!=b[bi:bi+n]:
                        best.append((n,heads,ap,ai,bp,bi,len(mapping)))
        if best:
            results.append(dict(left=left,right=right,largest=sorted(set(best),reverse=True)[:3]))
    return dict(engine_capsule_pairs=pairs,minimum_instructions=count,minimum_bytes=48,
        matched_pairs=len(results),largest_candidates=sorted(results,key=lambda x:x['largest'][0][0],reverse=True)[:24],
        operand_rule='Opcode/mode and immediate, relative, hardware-IO values exact. Other operands require a consistent bidirectional renaming.',
        limitation='Every-byte syntactic screen includes data/inline tables and cannot certify score format, control-flow roots, call semantics or removal. Matches require typed-source review.',
        automatically_recoverable_bytes=0)


def metroid(raw):
    banks={bank:raw[OFF(bank,0xa000):OFF(bank,0xa000)+8192]for bank in (15,16,17)}
    common=((0xb200,0xbd31),(0xbe77,0xbf56))
    for a,z in common:assert banks[15][a-0xa000:z-0xa000]==banks[16][a-0xa000:z-0xa000]==banks[17][a-0xa000:z-0xa000]
    candidate=bytearray(banks[17]);candidate[:555]=banks[15][0x1000:0x122b];candidate[555:950]=banks[16][0x1000:0x118b]
    admitted={15:(1,2,7,8,9),16:(4,),17:(3,)};cases=0;headers=[]
    for bank,index,dest in ((15,7,0xa000),(16,4,0xa22b)):
        data=banks[bank];at=0xbd31+data[0x1bfa+index]-0xa000
        original=data[at:at+13];replacement=bytearray(original)
        for j in (5,7,9,11):
            ptr=int.from_bytes(original[j:j+2],'little')
            if ptr:
                assert 0xb000<=ptr and ptr+255<0xb000+(555 if bank==15 else 395)
                replacement[j:j+2]=(dest+ptr-0xb000).to_bytes(2,'little')
        target=0xbd31+candidate[0x1bfa+index]-0xa000;candidate[target:target+13]=replacement
    for bank,indices in admitted.items():
        old=banks[bank]
        for index in indices:
            a=0xbd31+old[0x1bfa+index]-0xa000;z=0xbd31+candidate[0x1bfa+index]-0xa000
            before,after=old[a:a+13],candidate[z:z+13]
            assert before[:5]==after[:5]
            for j in (5,7,9,11):
                p=int.from_bytes(before[j:j+2],'little');q=int.from_bytes(after[j:j+2],'little')
                assert bool(p)==bool(q)
                if p:
                    for y in range(256):
                        assert old[p+y-0xa000]==candidate[q+y-0xa000],(bank,index,j,y)
                        cases+=1
            headers.append((bank,index))
    assert bytes(candidate[0x1200:0x1d31])==banks[17][0x1200:0x1d31]
    return dict(exact_common_ranges=common,common_bytes_per_copy=3088,gross_two_copy_redundancy=6176,
        single_bank_proposal=dict(physical=17,extra_score_bytes=950,new_score_CPU=[0xa000,0xa3b6],
            headers=headers,all256_channel_offsets_exact_cases=cases,
            candidate_view_SHA256=H(candidate),gross_freed_upper_halves=8192,net_bytes=7242,
            lower_A17_remaining_bytes=3146,
            requirement='Retain logical SmAudioBank/current IDs for restart decisions, publish physical A17 for every native call, and preserve both merged header records. No host has been changed or qualified.'),
        exclusions='Unused header routes and arbitrary corrupt state excluded. Prior whole14/18 and lower15/16/17 reclamation proofs are not counted again.')


def mm3(raw):
    ranges=((0xa000,0xa8f4),(0xb32a,0xb377));rows=[]
    for a,z in ranges:
        x=raw[OFF(11,a):OFF(11,z)];y=raw[OFF(64,a):OFF(64,z)];assert x==y
        rows.append(dict(CPU=[a,z],bytes=z-a,SHA256=H(x)))
    a,z=0xaa7d,0xb32a;x=raw[OFF(11,a):OFF(11,z)];assert x==raw[OFF(64,a):OFF(64,z)]
    mask=raw[OFF(11,0xb377)];assert mask==raw[OFF(64,0xb377)]==0x40
    return dict(exact_code_bearing_capsules=rows,common_prefix_and_fraction_bytes=2369,
        fraction_overflow_mask=dict(CPU=0xb377,value=mask,bytes=1),
        common_bytes_including_mask=2370,
        exact_shared_data=dict(CPU=[a,z],bytes=z-a,SHA256=H(x)),
        classification='Exact binary clones with per-title data directories; same A-window addresses currently require copies while each score bank is mapped.',
        immediate_safe_recoverable_bytes=0,
        next_step='Unify data views or move a shared core into a separately mapped window; validate direct/indirect reads and the differing directory bytes. The common data is not code.')


def main():
    bindings={}
    observed=ROM.read_bytes();raw=observed;recovery=None
    if H(raw)!=PARENT:
        assert H(raw)=='628ad089935a946cec4f77a37324abff123339550868633cc01c9919da13124b'
        import install_rcr_music_1213 as Installed
        journal=ROOT/'build/bt-route-1213/delivery.json'
        assert journal.exists(),'Delivery journal still being written; preserve prior receipt and retry'
        data=journal.read_bytes();raw=Installed.inverse(raw,json.loads(data)['undo'],parent=PARENT)
        bindings[journal.relative_to(ROOT).as_posix()]=H(data)
        recovery=dict(observed_SHA256=H(observed),in_memory_parent_SHA256=H(raw),
            method='install_rcr_music_1213.inverse with bound bt-route delivery undo',ROM_writes=0)
    assert H(raw)==PARENT
    def doc(name):
        p=ROOT/name;data=p.read_bytes();bindings[name]=H(data);return json.loads(data)
    q=dict(passed=False,input_SHA256=H(raw),source_only=True,ROM_writes=0,Mesen=False,Git=False)
    if recovery:q['in_memory_parent_recovery']=recovery
    try:
        b=W.Symbols.bundle();q['inventory'],bodies=inventory(raw,b,doc)
        print('DRIVER_INVENTORY',len(q['inventory']),flush=True)
        q['exact_pairwise_screen']=exact_screen(bodies);print('DRIVER_PAIRWISE_PASS',flush=True)
        q['rebased_pairwise_screen']=rebased_screen(bodies);print('DRIVER_REBASE_SCREEN_PASS',flush=True)
        q['coverage']=dict(inventory_entries=len(q['inventory']),
            current_entries=sum(row['kind']!='candidate'for row in q['inventory']),
            pending_candidates=2,code_bearing_regions=sum(len(row['capsules'])for row in q['inventory']),
            current_and_candidate_scan_bytes=sum(row['scan_bytes']for row in q['inventory']),
            all_pairs=len(q['inventory'])*(len(q['inventory'])-1)//2,
            latest_Battletoads_source_songs=sorted(map(int,doc('build/toad-music-1213/extra.json')['source_songs'])))
        q['metroid']=metroid(raw);q['MM3_Proto']=mm3(raw)
        q['shared_instances']=[
            'MM2 serves Mega Man and Quick Man; Quick Man adds a host/score selection, not another engine.',
            'Kirby/Meta, Chip/Dale, all turtles, all FF classes, both Ice Climbers, six wrestlers and eight SMB2 identities each share one engine.',
            'Zelda II has two menu labels but one interpreter/data cache.',
            'The retained APU frame player serves many original-game captures and placeholders; those names are not duplicate driver binaries.']
        q['families']=[
            dict(names=['MM2','MM3','Proto MM3','Chip/Dale','Darkwing Duck','DuckTales'],classification='Capcom related engines',
                 evidence='Common fraction helper, command dispatch/channel architecture. Different command tables, state, headers and score formats prevent treating all as the same installed program.',credited_bytes=0),
            dict(names=['Metroid 15','Metroid 16','Metroid 17','Rogue Dawn','Kid Icarus'],classification='Nintendo Metroid-related',
                 evidence='Metroid exact clones qualified separately. Rogue Dawn has custom reader/scheduler and authored score view; Pit is a compact music-only rewrite with its own controls/envelopes.',credited_bytes=0),
            dict(names=['Donkey Kong','Donkey Kong Jr','Ice Climber','Excitebike'],classification='Nintendo early music family',
                 evidence='Source masks, state, pointer tables and native entry addresses differ; common generator/API does not establish binary identity.',credited_bytes=0),
            dict(names=['Contra','Castlevania I','Gradius','Parodius','TMNT'],classification='Konami families, distinct revisions',
                 evidence='Published native APIs/command and score roots differ. Similar channel/APU code is not a score compatibility proof.',credited_bytes=0),
            dict(names=['WWF','Battletoads candidate'],classification='Rare titles, distinct engines',
                 evidence='WWF uses A1 source image/virtual reads; Battletoads has a different bytecode and excluded software-DAC commands.',credited_bytes=0)]
        q['reviewed_false_positives']=[
            dict(names=['Parodius','Kung Fu'],classification='Same physical reused hole',bytes=798,
                evidence='Both capsule views include bank42 offset0324..<0642; there is one actual Thomas body here, not two copies.'),
            dict(names=['Metroid 15','Metroid 16','Metroid 17','Punch-Out','Zelda II'],classification='Common period/frequency lookup tables',
                evidence='85-byte and51-byte overlaps are immutable pitch-table material, not proof of compatible command interpreters.'),
            dict(names=['MM3','Proto MM3','Darkwing Duck'],classification='Reusable small arithmetic helper',bytes=50,
                evidence='The fraction helper is shared binary code across Capcom revisions; the surrounding command/data interfaces still differ.',
                recoverable_bytes_without_callsites_and_crossbank_contract=0),
            dict(names=['River City Ransom candidate','Battletoads candidate'],classification='Common projected public API/register wrapper',
                evidence='33-byte overlap belongs to reusable host envelope construction; native source engines differ.')]
        for name in ('tools/audit/component_rcr_music_1213.py',
                     'tools/audit/component_battletoads_music_1213.py',
                     'tools/audit/component_battletoads_extra_music_1213.py',
                     'src/protoman_audio_kernel.inc','audio/megaman3/imported.s'):
            bindings[name]=H((ROOT/name).read_bytes())
        q['exclusions']=['Physical E-bank fixed-code mirrors support live DMC residency/IRQ vectors and are not removable duplicate engines.',
            'Private Ninja Gaiden native core is not installed: current C55 C000..<C9D9 SHA910fc2ae8ac648fd33c1bf0ac6afd12f727087f2937053f58e6af5c79c89a122 differs from candidate core SHAcd14240bf10b356d76db8c871ca95aceafd862f4e9b3ad1f782f29ade0f2443c. Ryu currently uses the shared frame player.',
            'Frequency/instrument tables, score copies, padding, queue adapters, mixer writers and cold compressed input are not credited as duplicate music drivers.',
            'Auxiliary source SFX/token readers, the common mixer, DMC bridges and actor drivers are support components, not extra per-title music engines.',
            'The 32-byte binary screen is exhaustive over the listed capsules; it is not a universal semantic-equivalence solver or a removal proof for every hit.',
            'No claim that private or superseded source files are active; RCR/Battletoads are explicitly labelled pending candidates.']
        q.update(passed=True,bindings=bindings,checker_SHA256=H(Path(__file__).read_bytes()),
            installed_at_end_SHA256=H(ROM.read_bytes()),immediately_installed_savings=0,
            actionable_source_proven_net_candidate=7242,
            scope='All currently identified active music interpreter capsules plus the two pending candidates; literal duplicate screen and explicit source-view proof for Metroid. Family similarity is not accepted as interchangeable score format.')
    except BaseException as error:q['failure']=repr(error);raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('DRIVER_DUPLICATES',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
