"""Currenta400 wrapper qualification and durable WWF proof consolidation.

Frozenfa6 stages are preserved verbatim. Only exact composition and current
Main/entry invariants run again; no old finite/callback/ISR matrix is replayed.
"""
import argparse
import ast
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import pickle
from unittest.mock import patch

import compose_shared_wwf_oam_tag_current_1203 as C
import compose_shared_wwf_oam_tag_skip_1202 as Base
import compose_shared_ff_side_transport_1202 as FF
import check_shared_wwf_oam_tag_skip_1202 as T
import check_shared_wwf_oam_tag_isr_1202 as ISR
import check_shared_wwf_oam_tag_ingress_1202 as Review
import check_shared_wwf_oam_writer_domains_1202 as Writers

ROOT=Path(__file__).resolve().parents[2]
OUTPUT=T.OUTPUT
H=Base.H
PROTOCOL_PRIMARY={
 'primitives':'39dc8145099bdbfad4d6e27913c9184ae764ed596a00e11b4df8fcb5058c2329',
 'main':'47746eea2a6dda114975436c50d7b2753b67dd220bf362f2eba3777970bd0b35',
 'public':'42cb6c5063ea0aee749411d47f3b67ceebd749f43fbce8103626fc1164e511ba',
 'current':'9774927621d8ba286e0f4a4eaccb6f74d6480925262f7ae0a5e4bd5d08304034'}
EXPECTED_FILES={
 Base.__file__:'c9ff478921a32cfb428b3e65f7741dd331fa9541051883d21baaa3e33c893f4a',
 FF.__file__:'9162ccf8ebba5395d2e49fad2c25594195ee72a47f39dfaa6c96c423b76984cc',
 ISR.__file__:'4a6396db5595841bf8807a7afe8390e8e544a85889292c3daabf4ea114281453',
 Review.__file__:'0f9f9bcca6a0e5c03e2c7c2a8b4ba240a43b8f0fdc0836b87ac4c76de71698d2',
 Writers.__file__:'951921594d40812e02ca4d5cd8a608ff57c9315f89515b498ab837fa659e6c87'}

def historical_sources():
    from pathlib import Path
    from hashlib import sha256
    s=Path(T.__file__).read_text(); out={'current':s}
    for name,cut,choices,result in (
     ('main','def public_ready',"choices=('primitives','mains')","    result=primitives(raw) if args.stage=='primitives' else mains(raw,args.names)"),
     ('public','def header_faults',"choices=('primitives','mains','public')","    result=primitives(raw) if args.stage=='primitives' else public_ready(raw) if args.stage=='public' else mains(raw,args.names)")):
     q=s[:s.index(cut)]+s[s.index('def flush'):]
     q=q.replace("choices=('primitives','mains','public','faults','controls')",choices)
     line=next(l for l in q.splitlines() if l.strip().startswith('result=primitives'))
     q=q.replace(line,result)
     out[name]=q
    
    q=s[:s.index('def public_ready')]+s[s.index('def flush'):]
    q=q.replace("choices=('primitives','mains','public','faults','controls')","choices=('primitives','mains')")
    line=next(l for l in q.splitlines() if l.strip().startswith('result=primitives'))
    q=q.replace(line,"    result=primitives(raw) if args.stage=='primitives' else mains(raw,args.names)")
    old_norm="""def normalized(m,trial):
        state = list(J.state(m))
        ram = [bytearray(q) for q in state[3]]
        expected = C.program()[0] if trial else C.OLD
        assert ram[2][0x1F20:0x1FC5] == expected
        ram[2][0x1F20:0x1FC5] = C.OLD
        role = list.__getitem__(m,0x5FE8)&7
        assert role<6
        actual = bytes(ram[2][0x1FE0:0x1FF0])
        source = m.bundle['raw']
        cookie = C.cookies(source)[16*role:16*(role+1)]
        assert actual == cookie, ('Actual selected source cookie',role,actual.hex(),cookie.hex())
        ram[2][0x1FE0:0x1FF0] = C.cookies(ROM.read_bytes())[16*role:16*(role+1)]
        state[3] = tuple(map(bytes,ram))
        return tuple(state),J.Strict.peek(m,0x100,0x140)
    """
    old_norm=old_norm.replace('\n    ','\n')
    q=q[:q.index('def normalized')]+old_norm+'\n\n'+q[q.index('def equal'):]
    q=q.replace('def equal(a,z,label,cold=False):','def equal(a,z,label):')
    lo=q.index("    fields=('joint_reads'");hi=q.index('        assert getattr(a,field)',lo)
    q=q[:lo]+"    for field in ('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):\n"+q[hi:]
    q=q.replace("equal(*models,(name,'cold/menu/Start'),cold=True)","equal(*models,(name,'cold/menu/Start'))")
    q=q.replace('normalized_only_declared_code165_and_two_complete_selected_build_cookies=True','normalized_only_declared_code165_and_complete_selected_build_cookie16=True')
    out['primitives']=q
    return out
    

def ast_node(source,name):
    nodes={n.name:n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    return ast.dump(nodes[name],include_attributes=False)

def historical_protocols():
    source=historical_sources();current=source['current'];rows={}
    used={
      'primitives':('primitives','run','Flat'),
      'main':('mains','normalized','equal','Trace','run','point','regs','flush','bindings'),
      'public':('public_ready','normalized','equal','Trace','run','point','regs','flush','bindings'),
      'current':('header_faults','controls','normalized','equal','Trace','run','point','regs','flush','bindings')}
    globals_used=('NAMES','ROOT','ROM','OUTPUT','H')
    def transitive(s):
        result=[]
        for n in ast.parse(s).body:
            if isinstance(n,(ast.Import,ast.ImportFrom)):result.append(ast.dump(n,include_attributes=False))
            elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id in globals_used for t in n.targets):
                result.append(ast.dump(n,include_attributes=False))
        return result
    for key,text in source.items():
        assert H(text.encode())==PROTOCOL_PRIMARY[key],('Exact executed primary source reconstruction',key,H(text.encode()))
        assert transitive(text)==transitive(current)
        digests={}
        for name in used[key]:
            assert ast_node(text,name)==ast_node(current,name),(key,name)
            digests[name]=H(ast_node(text,name).encode())
        rows[PROTOCOL_PRIMARY[key]]=dict(passed=True,reconstructed_full_file_SHA256=H(text.encode()),
            used_function_AST_SHA256=digests,transitive_imports_constants_SHA256=H(repr(transitive(text)).encode()),
            current_used_AST_identical=True,executed_file_hash_not_relabelled=True)
    return rows

def bindings():
    result=T.bindings()
    for p in (__file__,C.__file__,Base.__file__,FF.__file__,ISR.__file__,Review.__file__,Writers.__file__,
              Base.Assembly.__file__,Base.Assembly.Asm.__file__):
        path=Path(p).resolve();result[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for p,h in EXPECTED_FILES.items():
        assert H(Path(p).read_bytes())==h,('Frozen source binding',p,H(Path(p).read_bytes()),h)
    assert H(Path(T.__file__).read_bytes())==PROTOCOL_PRIMARY['current']
    return result

def flush(name,value):
    aggregate=json.loads(OUTPUT.read_text())
    aggregate['passed']=False
    aggregate.setdefault('current_filter_stages',{})[name]=dict(result=value,executed_source_SHA256=bindings(),
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE)
    with OUTPUT.open('w',encoding='utf-8')as f:
        json.dump(aggregate,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    return H(OUTPUT.read_bytes())

@contextmanager
def current_context():
    with patch.object(T,'C',C),patch.object(T,'flush',flush):
        yield

def prepare(raw):
    protocols=historical_protocols();frozen=bindings();composition=C.composition(raw)
    base=FF.inverse(raw,expected_parent=Base.PARENT)
    review=Review.qualify(base,Base.compose(base))
    # Native E0 / all WWF packets / all fixed IRQ-NMI bytes are unchanged byFF.
    assert raw[16+96*8192:16+97*8192]==base[16+96*8192:16+97*8192]
    assert raw[16+126*8192:16+128*8192]==base[16+126*8192:16+128*8192]
    assert Base.packet(raw)==Base.packet(base)
    writers=Writers.qualify(base,Base.compose(base))
    aggregate=json.loads(OUTPUT.read_text())
    for name,stage in aggregate['filter_stages'].items():
        old=stage['executed_source_SHA256']
        primary=old['tools/audit/check_shared_wwf_oam_tag_skip_1202.py']
        assert primary in protocols,(name,primary)
        for p,h in old.items():
            if p=='tools/audit/check_shared_wwf_oam_tag_skip_1202.py':continue
            assert H((ROOT/p).read_bytes())==h,(name,p)
    result=dict(passed=True,composition=composition,stage_protocols=protocols,
        recovered_fa6_ingress=review,writer_domains=writers,
        FF_differences_only_nativeD9=True,
        retained_WWF_E0_A1_A3_C2_and_fixed_interrupt_sources_exact=True,
        original_stage_objects_preserved=True)
    assert bindings()==frozen
    flush('prepare',result)
    return result

def mains(raw,names):
    before=bindings();entry={False:{},True:{}};FrozenTrace=T.Trace
    class EntryTrace(FrozenTrace):
        def __init__(self,capture=False):
            super().__init__(capture=True)
        def run(self,c,stop):
            super().run(c,stop)
            for seed,_ in self.seeds:
                m=seed.memory
                if T.N.get(m,'SelectedCharacter')!=29:continue
                trial=H(m.bundle['raw'])==C.CANDIDATE
                assert H(m.bundle['raw'])in(C.PARENT,C.CANDIDATE)
                role=T.N.get(m,'FmGroups')&7
                assert T.N.get(m,'NmiDisable')==255
                assert T.N.get(m,'FamilyMainCommit')&1
                assert m.rawtags[2]==2 and list.__getitem__(m,0x7DA1)==2
                assert bytes(list.__getitem__(m,slice(0x101+seed.sp,0x103+seed.sp)))==bytes.fromhex('42ba')
                signature=(T.regs(seed),T.normalized(m,trial),T.J.Strict.peek(m,0x101+seed.sp,0x200))
                entry[trial].setdefault(role,[]).append(H(pickle.dumps(signature,protocol=5)))
    with current_context(),patch.object(T,'Trace',EntryTrace):
        result=T.mains(raw,names)
    assert entry[False]==entry[True],('Current owning entry ABI',entry)
    result['current_entry_ABI']=dict(passed=True,pairs=sum(map(len,entry[False].values())),
        role_entry_counts={str(k):len(v)for k,v in entry[False].items()},
        AXYP_PC_SP_complete_live_frame_all_native_0100_017A_private_RAM_maps_exact=True,
        normalized_only_WWF165code_and_two_exact_build_cookies=True,
        actual_caller_return_word='BA42',actual_NmiDisable=255,
        source_state_digests=entry[False])
    assert bindings()==before
    flush('mains_last',result)
    return result

def controls(raw):
    before=bindings()
    with current_context():
        result=T.controls(raw)
    assert bindings()==before
    flush('controls',result)
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage',choices=('prepare','mains','controls'),required=True)
    ap.add_argument('--names',nargs='+',default=T.NAMES)
    args=ap.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=T.ROM.read_bytes();assert H(raw)==C.PARENT
    result=prepare(raw)if args.stage=='prepare'else mains(raw,args.names)if args.stage=='mains'else controls(raw)
    print('CURRENT_WWF_STAGE '+json.dumps(dict(stage=args.stage,result=result),separators=(',',':')),flush=True)

if __name__=='__main__':
    main()

