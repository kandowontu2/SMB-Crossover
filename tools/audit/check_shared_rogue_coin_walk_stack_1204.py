"""Fresh current-source retired-stack query for the Rogue coin traversal.

Retained source clauses are re-evaluated at the actual query bounds. The
current Rogue selector and new Parodius transports receive explicit frame
clauses; observed unread residues remain literal, not claimed overwritten.
"""
import ast
import json
from pathlib import Path
from unittest.mock import patch
from py65.devices.mpu6502 import MPU

import check_shared_rogue_coin_walk_1204 as Q
import check_shared_ff_frame_cache_stack_1203 as Prior
import compose_shared_metroid_mask_selector_v2_1203 as Rogue
import compose_shared_parodius_music_v5_1204 as Music

C,T,H,ROOT=Q.C,Q.T,Q.H,Q.ROOT
S,Actor=Prior.S,Prior.Actor

def get(raw,bank,pc,n):
    at=16+bank*8192+(pc&8191);return raw[at:at+n]

def current_transport_frames(raw):
    p=Music.V3.program();rows=[]
    for name,part in p.items():
        if not isinstance(part,dict):continue
        for r in part.get('instructions',[]):
            at=r.get('operand');mode=r['mode'];mn=r['op']
            assert mn!='TXS',('New current transport changesSP',name,r)
            if mode in('abs','abx','aby')and at is not None and at<0x2000:
                at&=0x7ff
                if at>=0x100 and at<=0x1ff and mode in('abx','aby'):
                    assert mode=='abx'and mn in('LDA','STA')
                    rows.append((name,r['pc'],mn,at))
                elif mode=='abs'and 0x100<=at<=0x1ff:
                    assert at<0x17b,('Absolute retired reader/store',name,r)
    assert rows==[
        ('helpers',0xb407,'LDA',0x106),('helpers',0xb40a,'STA',0x103),
        ('helpers',0xb436,'LDA',0x107),('helpers',0xb43d,'LDA',0x108),
        ('helpers',0xb458,'STA',0x103),('helpers',0xb45c,'LDA',0x103),
        ('helpers',0xb47a,'LDA',0x103),('helpers',0xb482,'LDA',0x103),
        ('helpers',0xb487,'STA',0x103),('helpers',0xb4c0,'LDA',0x102),
        ('helpers',0xb4c3,'STA',0x104)]
    # Pin the whole executable current helper fragments to the assembler;
    # no stale intermediate V4 ROM is produced or used as current evidence.
    for name,bank in(('OM24_PRE',103),('OM24_STATUS',51)):
        code=p['helpers']['images'][name]
        start=p['helpers']['symbols']['OM23Pre'] if name=='OM24_PRE' else 0xb400
        assert get(raw,bank,start,len(code))==code
    universal=p['universal']['images']['OM24_UNIVERSAL_AUDIO']
    assert get(raw,42,0xbcb9,len(universal))==universal
    assert get(raw,43,0xed0a,28)==p['guard']['images']['OM26_STATUS_DISPATCH']
    text=p['helpers']['source']
    assert 'tsx\nlda $0106,x\nsta $0103,x'in text
    assert 'pha\ntxa\npha\ntsx\nlda $0102,x\nsta $0104,x\npla\ntax\npla\njmp $ed1a'in text
    return dict(passed=True,current_transport_indexed_frame_heads=rows,
        clauses=[
          'ManualED pushes originalA and logicalA after its real callerJSR. ScopedStatus thenpushesP/A/X/Y beforeTSX. Offsets6 and3 are its originalA and owned savedA, respectively; offsets7/8 read the stilllive original callerJSR word.',
          'Other offset3 Status reads address the same just-created savedA field. StatusExit pushes resultA/X beforeTSX; offset2 reads its own resultA and offset4 rewrites the stilllive ED originalA slot, then restoresX/A and tails to literalED return.',
          'PreEnvelope pushes logicalA and allfive SMC values, makes a canonical nonwrapped SFC, thenpops/restores exactly those six live bytes. Universal/PauseDAC frames are balanced PHP/PLP; no stored-SP/TXS allocation.',
          'New copied audio decoder uses its existing separate bounded software macro stack/history domain. It does not introduce raw CPU-page1 data pointers or hardware-stack allocation without a writing push.'],
        scope='Current initialized owner transitions and original nonwrapped/nonnested audio frames; no forged raw ED/PreEnvelope interior or corrupt pointer invocation.')

def qualify(raw,image,cells):
    assert C.compose(raw)==image
    assert H(Path(Prior.__file__).read_bytes())=='423579ac1ca9186c52340b8a3dd4a36b1b1041a6fa63a268d5b3e9fe290a30dd'
    assert H(Path(S.__file__).read_bytes())==Prior.STACK_SHA
    assert H(Path(Actor.__file__).read_bytes())==Prior.ACTOR_SHA
    cells=tuple(sorted(set(cells)));assert cells and min(cells)>=0x17b and max(cells)<=0x1f7
    tree=ast.parse(Path(S.__file__).read_text())
    frame=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='frame_census')
    class Bound(ast.NodeTransformer):
        changes=0
        def visit_Constant(self,n):
            if n.value==0x1c5:self.changes+=1;return ast.copy_location(ast.Constant(max(cells)),n)
            return n
    bound=Bound();frame=bound.visit(frame);assert bound.changes==1
    derived=ast.fix_missing_locations(ast.Module(body=[frame],type_ignores=[]))
    ns=dict(vars(S),CELLS=cells);exec(compile(derived,str(Path(__file__).resolve())+'::actual_retired_union','exec'),ns)
    census=ns['frame_census']();assert not census['direct_pending_reads']
    bundle=T.W.Symbols.bundle()
    with patch.object(S,'CELLS',cells):
        special=S.special_frames(raw,census)
        arrays=Actor.actor_arrays(bundle,census,cells)
        pointers=S.pointer_complement(raw)
    assert special['passed']and arrays['passed']and pointers['passed']
    new_heads=[]
    for r in C.Study.program()['instructions']:
        mn,mode,v=r['op'],r['mode'],r.get('operand')
        assert mn not in('TSX','TXS','PHA','PLA','PHP','PLP','RTI','BRK')
        assert mode not in('inx','iny','ind')
        if mode in('abs','abx','aby'):
            assert v>=0x2000,('New frame/data reader',r)
        if mn=='JSR':assert (r['pc'],v)in((0xb49e,0xb081),(0xb50d,0xb0a5),(0xb510,0x9d2b))
        new_heads.append(r)
    # The delivered selector's only extra hardware frame is a matched1B
    # PHA/PLA. Its descriptor writes/reads stay inE0..E4/ROMC97.
    selector=Rogue.program()['code'];assert get(raw,97,Rogue.START,len(selector))==selector
    i=0;selector_stack=[]
    while i<len(selector):
        mn,mode=MPU.disassemble[selector[i]];n=T.SIZES[mode]
        assert mn not in('TXS','TSX','RTI')
        if mn in('PHA','PLA'):selector_stack.append(mn)
        i+=n
    assert selector_stack==['PHA','PLA']
    transports=current_transport_frames(raw)
    q=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='qualify')
    pin=next(n for n in q.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='sourcepins'for t in n.targets))
    sourcepins=ast.literal_eval(pin.value)
    for name,digest in sourcepins.items():assert H((ROOT/name).read_bytes())==digest
    return dict(passed=True,covered_retired_cells=list(cells),fresh_frame_census=census,
        derived_frame_census_AST_SHA256=H(ast.dump(derived,include_attributes=False).encode()),
        source_special_frames_and_TXS=special,fresh_actor_indexed_domains=arrays,
        initialized_pointer_RDA_VRAM_and_transition_domains=pointers,
        new_Rogue_loop_official_heads=new_heads,current_selector_PHA_PLA=selector_stack,
        current_Parodius_transport_frames=transports,
        future_first_read='Each queried byte is below the real returnedSP. Under the original initialized pointer and valid nonwrapped frame contracts, any future live-stack consumption needs a prior writing push/JSR/vector allocation. Direct/indexed/RDA/VRAM/actor and storedSP transition readers are freshly bounded above. Observed remaining_unread cells may remain unwritten; no zero/identity/overwrite claim.',
        source_CPU_only=True,Mesen=False,CPU_cases=0,
        bindings=dict(census['bindings'],**sourcepins))

if __name__=='__main__':
    raw=C.ROM.read_bytes();image=C.compose(raw);data=json.loads(Q.OUT.read_text())
    cells=set()
    for stage in data['stages'].values():cells.update(stage.get('retired_cells',()))
    result=qualify(raw,image,cells)
    data['stages']['future_stack']=result;Q.save(data)
    print('ROGUE_COIN_FUTURE_STACK '+json.dumps(dict(passed=True,cells=sorted(cells)),separators=(',',':')),flush=True)
