"""UNQUALIFIED genuine changed-cut WWF side IRQ/NMI study; memory only."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import ast

import check_shared_wwf_side_return_1203 as R
import compose_shared_wwf_side_forward_1203 as C
import check_shared_parser_mapper_1203 as Prior

T,J,Clone=R.T,R.T.J,R.Clone
H=lambda data:sha256(data).hexdigest()
PARENT=R.PARENT
CANDIDATE='c128a0ec84de03bb905fc331fbf585c06bc3b1025743c0b056226c3cb7c1143f'
RESTORES=dict(Prior.RESTORES)
RESTORES[0xA2,0xCC03]='2007cc688d1551'


class Bus(T.AuditBus):
    def __init__(self,*a,**kw):
        self.side_hw=[];self.side_scopes=[];self.side_active=None
        self.side_vector_active=False;self.side_vector_interval=None
        super().__init__(*a,**kw)
    def __setitem__(self,key,value):
        if self.side_vector_active and isinstance(key,int):
            if 0<=key<0x2000 and key&0x7FF==0x1FA:
                assert key==0x1FA,('Unmodelled live-marker mirror write',key,self.side_pc)
            if key in(0x6002,0x5FE8):self.side_key_writes.append((self.side_pc,key,value&255))
        if isinstance(key,int)and J.io(key):
            here=getattr(self,'side_pc',None)
            if self.side_vector_active and key==0x5115:
                if here in RESTORES and value&255==self.side_logical_A:
                    self.side_own_restores.append((len(self.side_hw),here))
                    self.side_own_view=True
                    assert self.side_signature==RESTORES[here],('Bound own-A restore',here,self.side_signature)
                else:self.side_own_view=False
            self.side_hw.append((here,key,value&255,getattr(self,'side_opcode',None)))
        return super().__setitem__(key,value)
    def __getitem__(self,key):
        if self.side_vector_active and isinstance(key,int)and 0<=key<0x2000 and key&0x7FF==0x1FA:
            assert key==0x1FA,('Unmodelled live-marker mirror read',key,getattr(self,'side_pc',None))
        if self.side_vector_active and self.side_own_view:
            assert not isinstance(key,int)or not 0xA000<=key<0xC000,('ISR read interrupted A view',key,getattr(self,'side_pc',None))
        return super().__getitem__(key)


def observe(c):
    m=c.memory;p=T.point(c)
    if m.side_active is not None and(c.pc,c.sp)==m.side_active['stop']:
        m.side_active['end']=len(m.side_hw);m.side_scopes.append(m.side_active);m.side_active=None
    if c.pc==0xE497 and p[0]in R.FIXED and m.side_active is None:
        m.side_active=dict(begin=len(m.side_hw),stop=R.callback_stop(c),
            saved_A=m.rawtags[1],Y=c.y,fast=m[0x6002]==29 and m[0x5FE8]&7<6 and m[0x1FA]!=0x84)


class CPU(T.AuditCPU):
    def step(self):
        m=self.memory
        if isinstance(m,Bus):
            if self.pc==T.W.address(m.bundle,'IdleLoop'):
                m.side_leading_NMI=tuple(m.side_hw);m.side_hw=[]
                m.side_scopes=[];m.side_active=None;m.side_vector_interval=None
            observe(self)
            if getattr(m,'side_public_target',None)==T.point(self) and getattr(m,'side_public_seed',None)is None:
                m.side_public_seed=Clone.clone(self)
            m.side_pc=T.point(self)
            m.side_opcode=bytes(m[self.pc+i]for i in range(3)).hex()
            if m.side_vector_active and m.side_pc in RESTORES:
                m.side_signature=bytes(m[self.pc-4+i]for i in range(7)).hex()
        return super().step()


def run(c,stop):
    T.execute(c,stop);observe(c)
    c.memory.joint_last_Main=T.regs(c)


def interrupt(c,kind):
    m=c.memory
    assert list.__getitem__(m,0x139)in(0,255),('Actual ready/busy state',T.point(c))
    before=T.regs(c);resume=c.pc,c.sp
    live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15A,0x17B)
    maps=tuple(m.rawtags);shadow=list.__getitem__(m,0x145)
    marker=list.__getitem__(m,0x1FA)
    role=list.__getitem__(m,0x5FE8);owner=list.__getitem__(m,0x6002)
    assert c.sp<0xFA,('Marker01FA is live under the retained PHP',c.sp)
    begin=len(m.side_hw);m.side_vector_active=True;m.side_logical_A=shadow
    m.side_own_view=True;m.side_own_restores=[];m.side_key_writes=[]
    getattr(c,kind)()
    T.execute(c,resume)
    m.side_vector_active=False
    arch=lambda q:q[:3]+(q[3]&0xEF,)+q[4:]
    assert arch(before)==arch(T.regs(c)),(kind,'Individual architectural RTI return; B bit only',before,T.regs(c))
    assert live==T.peek(m,0x101+c.sp,0x200),(kind,'Individual true live frame',T.point(c))
    assert smc==T.peek(m,0x15A,0x17B),(kind,'All33 SFC bytes restored',T.point(c),smc.hex(),T.peek(m,0x15A,0x17B).hex())
    assert marker==list.__getitem__(m,0x1FA),'Live early marker preserved'
    assert role==list.__getitem__(m,0x5FE8) and owner==list.__getitem__(m,0x6002),'Earlier role/Selected reads retain the actual ISR values'
    after=tuple(m.rawtags)
    assert maps[0]==after[0]and maps[2:]==after[2:]and shadow==list.__getitem__(m,0x145)
    if maps[1]==shadow:assert maps[1]==after[1]
    else:assert c.pc in(0x166,0x175)and after[1]in(maps[1],shadow)
    end=len(m.side_hw);events=list(m.side_hw[begin:end])
    amaps=[i for i,(_,at,_,_)in enumerate(events)if at==0x5115]
    if kind=='irq':assert not amaps
    elif amaps:assert m.side_own_restores and m.side_own_restores[-1][0]==begin+amaps[-1]
    for index,where in m.side_own_restores:
        p,at,value,opcode=events[index-begin]
        assert p==where and at==0x5115 and value==shadow
        events[index-begin]=(p,at,'interrupted logical A',opcode)
    m.side_vector_interval=begin,end;m.side_vector_events=tuple(events)


def domains(raw):
    """Reuse unchanged source graphs; no replay of old source build trees."""
    import check_shared_ff_body_readers_1203 as Bridge
    import check_shared_wwf_audio_native_writers_1203 as Native
    import check_shared_wwf_normal_video_1203 as Video
    import check_shared_wwf_oam_writer_domains_1202 as Imported
    import check_shared_wwf_readmapped_extent_1203 as Extent
    import compose_shared_parser_current_1203 as Parser
    import compose_shared_ff_body_decode_1203 as Body
    # Reuse the older footer theorem only after the WWF packet itself has
    # been compared. The independent FF body stage changes its own packet.
    a6=Body.inverse(Parser.inverse(raw),expected_parent='a6bfa900428b902a968fe2dc504d8810395d9b3748f16d7fde3084b7715ae6e0')
    assert Imported.C.packet(raw)==Imported.C.packet(a6)
    extent=Extent.qualify(a6)
    audio,protocol=Bridge.graph(Native,raw,'heads',29)
    heads=audio.pop('_heads');hits=[];writers=0
    for pc,(op,mn,mode,at)in heads.items():
        if mn not in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')or mode=='acc':continue
        assert mode not in('inx','iny','ind')
        domain=range(256)if mode in('zpx','zpy')else range(at,at+(256 if mode in('abx','aby')else 1))
        writers+=1
        if any(v in(0x6002,0x5FE8)for v in domain):hits.append((pc,mn,mode,at))
    assert writers==331 and not hits
    # Capture the already tested exact651-instruction reconstruction, rather
    # than copy its archived source or extract a new tree.
    assembled=[];original=Imported.Asm.assemble
    def assemble(*a,**kw):
        result=original(*a,**kw);assembled.append(result);return result
    with patch.object(Imported.Asm,'assemble',assemble):proof=Imported.qualify_imported(raw)
    assert len(assembled)==1
    imported_writers=0
    for q in assembled[0]['instructions']:
        if q['op']not in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')or q['mode']=='acc':continue
        at=q['operand'];mode=q['mode'];assert mode not in('inx','iny','ind')
        domain=range(256)if mode in('zpx','zpy')else range(at,at+(256 if mode in('abx','aby')else 1))
        assert not any(v in(0x6002,0x5FE8)for v in domain),q
        imported_writers+=1
    # Source-owned C3 wrapper/native bridges have the same indexed-domain
    # checks as the frozen OAM proof. Add a second result collector through
    # AST instrumentation; retain every original assertion and source line.
    source=Path(Imported.__file__).read_text()
    node=next(q for q in ast.parse(source).body if isinstance(q,ast.FunctionDef)and q.name=='native_source_domains')
    domain_assign=next(q for q in ast.walk(node)if isinstance(q,ast.Assign)and any(isinstance(n,ast.Name)and n.id=='dom'for n in q.targets))
    for_loop=next(q for q in ast.walk(node)if isinstance(q,ast.For)and domain_assign in q.body)
    added=ast.parse("assert not any(v in (0x6002,0x5fe8) for v in dom), (f,ln,expr,at)").body[0]
    for_loop.body.insert(for_loop.body.index(domain_assign)+1,added)
    namespace=dict(vars(Imported));tree=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    exec(compile(tree,str(Path(__file__).resolve())+'::protected_native_fields','exec'),namespace)
    wrapper=namespace['native_source_domains']()
    return dict(passed=True,complete_WWF_packet_identity_to_frozen_a6_theorem=True,
        imported_footer_extent=extent,selected29_native_audio=audio,
        audio_graph_protocol_SHA256=protocol,native_writer_heads=writers,
        imported_driver=proof,imported_writer_heads=imported_writers,
        native_wrapper_source=wrapper,wrapper_protocol_SHA256=H(ast.dump(tree,include_attributes=False).encode()),
        protected_fields=[0x6002,0x5FE8],all_indexed_values=256,
        scope='Selected29 accepted initialized/non-nested audio domain; every actual ISR also requires exact net owner/FmGroups/live-marker preservation. SoundTest temporary owner values are not assumed absent.')


def hardware(a,z,label):
    aa,zz=a.memory,z.memory
    removed=[];fore=[];scope_rows=[]
    for m in(aa,zz):
        begin,end=m.side_vector_interval or(0,0)
        def ix(n):return n-(end-begin if n>=end else 0)
        events=m.side_hw[:begin]+m.side_hw[end:]
        scopes=[dict(q,begin=ix(q['begin']),end=ix(q['end']))for q in m.side_scopes]
        fore.append(events);scope_rows.append(scopes)
    if aa.side_vector_interval is not None:
        assert aa.side_vector_events==zz.side_vector_events,(label,'Exact vector I/O excluding only bound own-A values',aa.side_vector_events,zz.side_vector_events)
    assert len(scope_rows[0])==len(scope_rows[1])
    for old,new in zip(*scope_rows):
        assert tuple(old[k]for k in('stop','saved_A','Y','fast'))==tuple(new[k]for k in('stop','saved_A','Y','fast'))
        old_maps=[(i,v)for i,(_,at,v,_)in enumerate(fore[0][old['begin']:old['end']],old['begin'])if at==0x5115]
        new_maps=[v for _,at,v,_ in fore[1][new['begin']:new['end']]if at==0x5115]
        if old['fast']:
            assert[v for i,v in old_maps]==[0xA1,0xD9,0xCF,0xD7,0xE0,0xD7,0xFE,0xCF,old['saved_A']]
            assert new_maps==[0xA1,0xD9,0xFE,new['saved_A']]
            removed.extend(old_maps[i][0]for i in(2,3,4,5,7))
        else:assert[v for i,v in old_maps]==new_maps
    assert[(at,v)for i,(_,at,v,_)in enumerate(fore[0])if i not in removed]==[(at,v)for _,at,v,_ in fore[1]],(label,'Every retained foreground hardware transaction')
    return len(removed)


def footer_contract(seed):
    """Five individually named SmcImage publications; no whole-footer mask."""
    m=seed.memory;code=bytes(m.ram[3]);slots=(0x162,0x16A,0x16C,0x16D,0x179)
    save=b''.join(bytes((0xAD,a&255,a>>8,0x8D,0xF8+i,0xBF))for i,a in enumerate(slots))
    restore=b''.join(bytes((0xAD,0xF8+i,0xBF,0x8D,a&255,a>>8))for i,a in enumerate(slots))
    assert code.count(save)==code.count(restore)==1
    writers={0x1FF8+i:0xC000+code.index(save)+6*i+3 for i in range(5)}
    readers={0x1FF8+i:0xC000+code.index(restore)+6*i for i in range(5)}
    assert writers=={0x1FF8:0xDE39,0x1FF9:0xDE3F,0x1FFA:0xDE45,0x1FFB:0xDE4B,0x1FFC:0xDE51}
    assert readers=={0x1FF8:0xDE9B,0x1FF9:0xDEA1,0x1FFA:0xDEA7,0x1FFB:0xDEAD,0x1FFC:0xDEB3}
    absolute=[];ops={0xAD,0xAE,0xAC,0x2C,0x6D,0x2D,0x0D,0x4D,0xED,0xCD,0xEC,0xCC}
    targets={base+i for base in(0xA000,0xC000,0xE000)for i in writers}
    for bank,part in enumerate(m.ram):
        for i in range(len(part)-2):
            if part[i]in ops and int.from_bytes(part[i+1:i+3],'little')in targets:absolute.append((bank,i,bytes(part[i:i+3]).hex()))
    expected=[(3,readers[at]&8191,bytes((0xAD,at&255,0xBF)).hex())for at in writers]
    assert absolute==expected,('Five named absolute readers',absolute,expected)
    source=Path('tools/reference/wwf_roster_native_support_v1.s');text=source.read_text()
    assert text.count(' SmcImage 0')==text.count(' SmcImage 1')==1
    assert text.index(' SmcImage 0')<text.index('WfAudioFinishC:')<text.index(' SmcImage 1')
    return dict(fields={(1,i)for i in writers},writers=writers,readers=readers,
                save_SHA256=H(save),restore_SHA256=H(restore),source_SHA256=H(source.read_bytes()))


def equal(a,z,label,contract):
    if contract is None:
        R.exact_state(a.memory,z.memory,label,[T.regs(a),T.regs(z)])
        return set()
    left,right=J.state(a.memory),J.state(z.memory)
    assert left[:3]==right[:3]and left[4:]==right[4:],(label,'All nonprivate state sections')
    residues={(bank,i)for bank in range(4)for i,(x,y)in enumerate(zip(a.memory.ram[bank],z.memory.ram[bank]))if x!=y}
    assert residues<=contract['fields'],(label,'Unexpected private residue',sorted(residues-contract['fields'])[:24])
    assert T.regs(a)==T.regs(z),(label,'Complete raw AXYP/PC/SP')
    assert T.peek(a.memory,0x100,0x17B)==T.peek(z.memory,0x100,0x17B)
    assert T.peek(a.memory,0x101+a.sp,0x200)==T.peek(z.memory,0x101+z.sp,0x200)
    assert a.memory.joint_reads==z.memory.joint_reads and a.memory.ppu_log==z.memory.ppu_log
    assert a.memory.joint_oam_dma==z.memory.joint_oam_dma
    first,second=a.memory.ram_writes,z.memory.ram_writes
    assert len(first)==len(second),(label,'Private write count')
    for old,new in zip(first,second):
        assert old[:2]==new[:2],(label,'Private write order',old,new)
        assert old[2]==new[2]or old[:2]in contract['fields'],(label,'Named publication only',old,new)
    return residues


def lifetime(pair,main_stop,label,contract,residues):
    memories=[c.memory for c in pair];typ=type(memories[0]);get=typ.__getitem__;put=typ.__setitem__
    dead={i for i in range(0x17B,0x101+pair[0].sp)if list.__getitem__(memories[0],i)!=list.__getitem__(memories[1],i)}
    written=[set(),set()]
    def locate(m,key):
        side=next((i for i,n in enumerate(memories)if n is m),None)
        if side is None or not isinstance(key,int):return None
        if 0<=key<0x2000 and key&0x7FF in dead:return side,key&0x7FF
        if 0x8000<=key<0x10000:
            tag=m.rawtags[(key-0x8000)//8192];field=tag&3,key&8191
            if not tag&128 and field in residues:return side,field
        return None
    def read(m,key):
        found=locate(m,key)
        if found is not None:
            side,field=found
            assert field in written[side],(label,'Named/dead read before overwrite',key,field,getattr(m,'side_pc',None))
        return get(m,key)
    def write(m,key,value):
        found=locate(m,key)
        if found is not None:
            side,field=found
            if isinstance(field,tuple):assert m.side_pc==(3,contract['writers'][field[1]]),(label,'Exact next publication writer',field,m.side_pc)
            written[side].add(field)
        return put(m,key,value)
    with patch.object(typ,'__getitem__',read),patch.object(typ,'__setitem__',write):
        if main_stop is not None:
            for c in pair:run(c,main_stop)
            equal(*pair,(label,'Current full Main'),contract);hardware(*pair,(label,'Current full Main'))
        for m in memories:
            m.side_hw=[];m.side_vector_interval=None
            T.clear(m);T.B.main_step(m,0,T.Trace())
        assert memories[0].side_leading_NMI==memories[1].side_leading_NMI,(label,'All following normal NMI hardware writes')
        J.equal(*memories,(label,'Following normal NMI and Main'))
        assert T.peek(memories[0],0x100,0x17B)==T.peek(memories[1],0x100,0x17B)
        hardware(*pair,(label,'Following full Main'))
    assert all(residues<=fields for fields in written),(label,'Every named residue overwritten by next accepted NMI')
    return dead,dead-set.intersection(*(fields&dead for fields in written))


def public_seed(raw,name,service):
    memory=T.Q.P.start(raw,name)
    for _ in range(4):T.B.main_step(memory,0,T.Trace())
    memory.side_hw=[];memory.side_scopes=[];memory.side_active=None
    memory.side_public_target=(0xD9,T.W.address(memory.bundle,service));memory.side_public_seed=None
    T.N.invoke(memory,service,a=T.N.get(memory,'SelectedCharacter'))
    seed=memory.side_public_seed
    assert seed is not None and T.point(seed)==memory.side_public_target
    return seed,(0x5B00,224)


def qualify(raw,names=('HULK HOGAN',),limit=None,guard_only=False):
    assert H(raw)==PARENT
    assert H(Path(R.__file__).read_bytes())=='cf6fae2f0bfc4b0c646efc15d551e9c39cdfd0dbf8b3f91de223eef301c03b0d'
    image=C.transform(raw);assert H(image)==CANDIDATE
    rows=[]
    with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.W,'ControllerBus',Bus):
        for name in names:
            if name.startswith('PORTRAIT:')or name.startswith('BOX:'):
                category,actor=name.split(':',1);service='TnPortraitDispatch'if category=='PORTRAIT'else'TnBoxDispatch'
                seed,stop=public_seed(raw,actor,service);main_stop=None
            else:
                completed,trace,summary=R.capture(raw,name)
                seed=trace.seeds[0];stop=R.callback_stop(seed);main_stop=trace.stop
            trial=Clone.clone(seed,image);cuts=[]
            for _ in range(10000):
                if(trial.pc,trial.sp)==stop:observe(trial);break
                point=T.point(trial)
                changed=point[0]==0xD9 and any(lo<=trial.pc<hi for lo,hi in((0xA504,0xA51F),(0xA976,0xA985),(0xA9CB,0xA9D6),(0xAAE7,0xAAF6)))
                pending=trial.pc in(0x161,0x163,0x166,0x169,0x16B,0x172,0x175)or point[0]in R.FIXED and 0xFE2C<=trial.pc<0xFE34
                if changed or pending:cuts.append(Clone.clone(trial))
                trial.step()
            else:raise AssertionError('Changed cut capture bound')
            counts=Counter();contract=footer_contract(seed)if seed.memory[0x6002]==29 else None
            published=Counter();dead_all=set();unread=set();key_writes=Counter()
            selected=[c for c in cuts if T.point(c)[0]==0xD9] if guard_only else cuts
            selected=selected if limit is None else selected[:limit]
            for cut in selected:
                for kind in('irq','nmi'):
                    if kind=='irq'and cut.p&4:counts['masked_irq']+=1;continue
                    pair=[Clone.clone(seed,raw),Clone.clone(cut,image)]
                    for c in pair:T.clear(c.memory);interrupt(c,kind);run(c,stop)
                    key_writes.update(str((at,value))for c in pair for pc,at,value in c.memory.side_key_writes)
                    residues=equal(*pair,(name,kind,T.point(cut),'Callback'),contract)
                    published.update(str(i)for i in residues)
                    hardware(*pair,(name,kind,T.point(cut),'Callback'))
                    dead,pending=lifetime(pair,main_stop,(name,kind,T.point(cut)),contract,residues)
                    dead_all.update(dead);unread.update(pending)
                    counts[kind]+=1
            row=dict(name=name,cuts=len(cuts),tested_cuts=len(selected),vectors=dict(counts),named_publications=dict(published),dead_CPU=sorted(dead_all),remaining_unread_dead_CPU=sorted(unread),actual_owner_role_ISR_writes=dict(key_writes),net_owner_full_FmGroups_and_live_marker_preserved=True,
                     context='Actual controller-created Main E497 caller'if main_stop is not None else'Canonical source API on real post-Main world; no NmiDisable/Main-marker mutation',actual_NmiDisable=list.__getitem__(seed.memory,0x139))
            rows.append(row)
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=rows,
                source_SHA256=H(Path(__file__).read_bytes()),source_CPU_only=True,Mesen=False,
                limited_smoke=limit is not None or guard_only,qualified=False,following_Main_lifetime_implemented=True,
                named_current_callback_publications='ExactlyWRAM1:1FF8/9/A/B/C; eachsource writer/reader bound and nextNMI overwrite-before-read tested. SavedP1FFD and every other byte remain strict.')
