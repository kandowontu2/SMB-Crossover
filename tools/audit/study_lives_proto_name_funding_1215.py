"""Read-only funding study of the retired Proto name-index calculation.

No released bytes are composed or allocated. The isolated16B replacement
retains public AXYP, while actual canonical callers must prove R0 dead.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_roster_canonical_names_1214 as Names

T,N,F=Names.Fixture.T,Names.Fixture.N,Names.Fixture
H=lambda b:sha256(b).hexdigest()
START,END=Names.WORKER,Names.WORKER+100
CODE=bytes.fromhex('c900d00bad0260f004a0ffb818a90060')


def isolated(raw):
    """Only an in-memory fixture; never an authorized ROM transform."""
    parent=Names.compose(raw);image=bytearray(parent);at=Names.off(66,START)
    image[at:at+100]=CODE+b'\xea'*(100-len(CODE));return parent,bytes(image)


def ingress(raw):
    parent,image=isolated(raw);block=parent[16+66*8192:16+67*8192]
    low,high=START+len(CODE),END
    direct=[]
    for pos in range(8190):
        if block[pos]in(0x20,0x4c):
            target=int.from_bytes(block[pos+1:pos+3],'little')
            if low<=target<high and not START<=0xa000+pos<END:direct.append([0xa000+pos,block[pos:pos+3].hex(),target])
    assert not direct,('Surviving same-bank direct interior entry',direct)
    # Authored cross-bank callers name only the exported function. Its
    # NameIndex/Restore/Names labels are private and not external operands.
    references=[];interior=[]
    for path in(Names.ROOT/'src').rglob('*'):
        if path.is_file()and path.suffix in('.s','.inc'):
            for number,line in enumerate(path.read_text(errors='replace').splitlines(),1):
                if 'ProtoStatusName'in line:
                    references.append([path.relative_to(Names.ROOT).as_posix(),number,line.strip()])
                    if 'ProtoStatusName::'in line:interior.append(references[-1])
    assert not interior
    literal=[]
    for pc in range(low,high):
        pattern=bytes((0xa9,pc&255,0x8d,0x6c,1,0xa9,pc>>8,0x8d,0x6d,1,0xa9,0xc2))
        start=16
        while True:
            at=parent.find(pattern,start,1048592)
            if at<0:break
            if not Names.off(66,START)<=at<Names.off(66,END):literal.append(at)
            start=at+1
    assert not literal,('Current literal SFC interior target',literal)
    return dict(passed=True,public_entry=[66,START],released_half_open=[66,low,high],
        same_bank_outside_direct_interior_targets=direct,literal_cross_bank_interior_SFC_targets=literal,
        authored_ProtoStatusName_references=references,private_label_external_operands=interior,
        source_contract='Existing grant owns the exact status function. Its only authored consumers enter its exported head; old NameIndex/Restore targets are internal. Original indexed7glyph read is already absent in the frozen Names leaf. All101 runtime instruction/data alias watching below covers actual typed producers; no arbitrary indirect-address claim.')


def canonical9(raw):
    parent,image=isolated(raw);start,end=Names.WORKER_END-9,Names.WORKER_END
    selector,worker,aux,metadata=Names.program();assert metadata['worker_bytes']==138
    assert worker[-10:]==b'\x60'+b'\xea'*9 and parent[Names.off(66,start):Names.off(66,end)]==b'\xea'*9
    block=parent[16+66*8192:16+67*8192];direct=[]
    for at in range(8190):
        target=int.from_bytes(block[at+1:at+3],'little')
        if block[at]in(0x20,0x4c,0x6c,0xad,0xbd,0xb9,0xae,0xbe,0xac,0xbc,0x2c)and start<=target<end:direct.append([0xa000+at,block[at],target])
    assert not direct,('Current same-bank absolute reader/entry into canonical9',direct)
    public=[];b=parent[16+79*8192:16+80*8192]
    for i in range(144):
        ix=b[0x1975+i];pc=b[0x18e5+i]|b[0x1a05+ix]<<8
        if b[0x1a33+ix]==0xc2 and start<=pc<end:public.append([i,pc])
    assert not public
    assert '.byte'not in Names.SOURCE and '.word'not in Names.SOURCE
    return dict(proposed_only=True,granted=False,span=[66,start,end],bytes=9,exact_padding='ea'*9,
        prior_instruction='RTS atA3B5',current_compiled_worker_bytes=138,current_absolute_code_data_readers=direct,public144_entries=public,
        compiled_worker_SHA256=H(worker[100:100+138]),canonical_source_SHA256=H(Path(Names.__file__).read_bytes()),
        source_control_flow='Straight authored canonical worker; all branches target its emitted138B and end atRTS. No inline data/indirect table is emitted. Original seven-glyph Proto reader has already been replaced by the exact compact leaf; external ProtoStatusName::Names refs are absent.',
        pending='All101 native text producers and menu/Select alias watches must pass; future reuse needs root explicit9B grant. Existing canonical A32C..<A3B6 stays unchanged.')


def leaf(raw):
    parent,image=isolated(raw);template=[0]*65536
    template[0xa000:0xc000]=parent[16+66*8192:16+67*8192]
    class Flat(list):
        def __init__(self,data):super().__init__(data);self.written=[]
        def __setitem__(self,at,value):self.written.append(at);return super().__setitem__(at,value)
    a,b=Flat(template),Flat(template);list.__setitem__(b,slice(START,END),image[Names.off(66,START):Names.off(66,END)])
    def run(m,selected,message,p):
        list.__setitem__(m,0x6002,selected);list.__setitem__(m,3,55);m.written=[]
        c=N.NesMPU(memory=m,pc=START);c.a,c.x,c.y,c.p,c.sp=message,73,91,p,224;c.stPushWord(0x5aff)
        T.execute(c,(0x5b00,224))
        written=set(m.written)-set(range(0x100,0x1e1))-{3}
        return T.regs(c),[(at,m[at])for at in sorted(written)]
    count=0
    for selected in range(256):
        for p in range(256):
            if p&0x30!=0x30:continue
            old,new=run(a,selected,0,p),run(b,selected,0,p)
            assert old==new,('Exact Proto publicA0',selected,p,old,new);count+=1
    for message in range(1,256):
        for p in range(256):
            if p&0x30!=0x30:continue
            assert run(a,0,message,p)==run(b,0,message,p),('Nonzero Proto publicABI',message,p);count+=1
    return dict(passed=True,cases=count,all256_selected_A0=True,all255_nonzero_messages=True,all64_flags=True,
        outgoing_A0='Selected0 retainsY/C1/inputV; otherSelected returnsYFF/C0/V0. A0/X/NZ02 andD/I retained.',exact_all_other_nonstack_writes=True,
        allowed_lost_output='R0 index only; caller read-before-rewrite closure is a separate required gate',bytes=len(CODE),proposed_release_bytes=100-len(CODE))


def callers(raw,checkpoint,menus=False):
    parent,image=isolated(raw);rows={};original_cpu=F.CurrentAuditCPU
    class Bus(F.P.Bus64):
        def __init__(self,*args,**kw):
            super().__init__(*args,**kw);self.proto_pending=False;self.proto_reads=[];self.proto_writers=[];self.proto_calls=[];self.proto_active=None;self.proto_running=False
            self.proto_tail_aliases=[];self.proto_canonical9_aliases=[]
        def __getitem__(self,at):
            if isinstance(at,int)and 0x8000<=at<=0xffff and self.bundle['raw'] is image and self.rawtags[(at-0x8000)//8192]==0xc2 and(START+len(CODE)&8191)<=(at&8191)<(END&8191):self.proto_tail_aliases.append((getattr(self,'proto_point',None),at))
            if isinstance(at,int)and 0x8000<=at<=0xffff and self.bundle['raw'] is image and self.rawtags[(at-0x8000)//8192]==0xc2 and(Names.WORKER_END-9&8191)<=(at&8191)<(Names.WORKER_END&8191):self.proto_canonical9_aliases.append((getattr(self,'proto_point',None),at))
            if self.proto_running and isinstance(at,int)and at<0x2000 and(at&2047)==3 and self.proto_pending:self.proto_reads.append(getattr(self,'proto_point',None))
            return super().__getitem__(at)
    class CPU(original_cpu):
        def step(self):
            m=self.memory;point=T.point(self);m.proto_point=point
            if point==(0xc2,START)and self.a==0:
                assert m.proto_active is None
                m.proto_active=dict(stop=((m[0x101+self.sp]|m[0x102+self.sp]<<8)+1,(self.sp+2)&255),entry_R0=m[3],entry_SP=self.sp)
            if m.proto_active and(self.pc,self.sp)==m.proto_active['stop']:
                m.proto_calls.append(m.proto_active|dict(return_R0=m[3],return_point=point));m.proto_active=None;m.proto_pending=True
            # Only pure stores dominate the old index; RMW does not qualify.
            opcode=m[self.pc]
            pure_store=opcode in(0x84,0x85,0x86)and m[self.pc+1]==3 or opcode in(0x8c,0x8d,0x8e)and m[self.pc+1]==3 and m[self.pc+2]==0
            if m.proto_pending and pure_store:m.proto_writers.append(point);m.proto_pending=False
            m.proto_running=True
            try:return super().step()
            finally:m.proto_running=False
    identity=Names.Inventory.review(raw)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for row in identity['rows']:
            seed=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image if menus else parent),row['slot'])
            for _ in range(row['select_cycle']):T.Q.P.O.UI.key(seed,32)
            if menus:
                assert not seed.proto_tail_aliases and not seed.proto_reads,('Actual compact-leaf menu producer alias/R0 consumer',row['name'],seed.proto_tail_aliases[:8],seed.proto_reads[:8])
                assert not seed.proto_canonical9_aliases,('Actual menu reads canonical9 tail',row['name'],seed.proto_canonical9_aliases[:8])
                rows[row['name']]=dict(passed=True,slot=row['slot'],select_cycle=row['select_cycle'],actual_cold_menu_and_Select_producer=True,
                    leaf_calls=seed.proto_calls,first_pure_R0_writers=seed.proto_writers,released_tail_all_alias_instruction_and_data_reads=0,R0_reads_before_rewrite=0)
                checkpoint(rows);print('PROTO_NAME_FUNDING_MENU',row['name'],len(rows),flush=True);continue
            cases=[]
            for message,players,current in((0,0,0),(0,1,0),(0,1,1),(1,0,0),(2,0,0),(2,1,0),(2,1,1),(3,0,0),(3,1,0),(3,1,1)):
                pair=[]
                for data in(parent,image):
                    m=N.fork(seed);m.bundle=dict(m.bundle,raw=data)
                    N.put(m,OperMode=1,CrossoverMenuState=0,NumberOfPlayers=players,CurrentPlayer=current,FamilyMainCommit=1,NmiDisable=255,
                        VRAM_Buffer1_Offset=0,WorldNumber=0,LevelNumber=0,NumberofLives=2)
                    m.proto_pending=False;m.proto_reads=[];m.proto_writers=[];m.proto_calls=[];m.proto_active=None
                    result=N.invoke(m,'WriteGameText',a=message)
                    assert not m.proto_pending and not m.proto_active and not m.proto_reads,('R0 consumer before canonical rewrite',row['name'],message,m.proto_reads,m.proto_calls)
                    assert not m.proto_tail_aliases,('Released Proto tail instruction/data alias consumer',row['name'],message,m.proto_tail_aliases[:8])
                    assert not m.proto_canonical9_aliases,('Canonical9 tail instruction/data alias consumer',row['name'],message,m.proto_canonical9_aliases[:8])
                    pair.append((m,result))
                a,b=pair
                assert[a[1][k]for k in('A','X','Y','P')]==[b[1][k]for k in('A','X','Y','P')],('Canonical publicAXYP',row['name'],message)
                left,right=T.peek(a[0],0,0x8000),T.peek(b[0],0,0x8000)
                dirty={at for at,(u,v)in enumerate(zip(left,right))if u!=v}
                assert dirty<=set(range(0x100,0x1e1)),('All canonical outputs/persistent state',row['name'],message,sorted(dirty-set(range(0x100,0x1e1))))
                assert tuple(map(bytes,a[0].ram))==tuple(map(bytes,b[0].ram))and a[0].rawtags==b[0].rawtags and a[0].chr_latches==b[0].chr_latches
                cases.append(dict(message=message,players=players,current=current,leaf_calls=a[0].proto_calls,first_writers=a[0].proto_writers,R0_reads_before_write=0,released_tail_all_alias_instruction_and_data_reads=0,canonical9_tail_all_alias_instruction_and_data_reads=0))
            rows[row['name']]=dict(passed=True,cases=cases);checkpoint(rows);print('PROTO_NAME_FUNDING_CALLER',row['name'],len(rows),flush=True)
    assert len(rows)==101
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--callers',action='store_true');p.add_argument('--menus',action='store_true');a=p.parse_args()
    raw=Names.ROM.read_bytes();parent,image=isolated(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    key='Lives_proto_name_menus_1215'if a.menus else'Lives_proto_name_callers_1215'if a.callers else'Lives_proto_name_leaf_1215'
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,granted=False,source_SHA256=H(Path(__file__).read_bytes()),names_source_SHA256=H(Path(Names.__file__).read_bytes()),
        parent_ROM_SHA256=H(raw),named_parent_SHA256=H(parent),isolated_fixture_SHA256=H(image),new_leaf=CODE.hex(),proposed_code=[66,START,START+len(CODE)],proposed_release=[66,START+len(CODE),END])
    outer[key]=q;q['current_ingress']=ingress(raw)
    q['canonical9_proposal']=canonical9(raw)
    def save(rows):q['rows']=rows;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if a.callers or a.menus:q['rows']=callers(raw,save,a.menus)
    else:q['leaf']=leaf(raw)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('PROTO_NAME_FUNDING_PASS',key,flush=True)


if __name__=='__main__':main()
