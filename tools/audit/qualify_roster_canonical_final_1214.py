"""Compact final canonical-name/portrait and retained-slot qualification.

All models remain in memory. The sole output is the existing component receipt.
The frozen canonical-name composer and its completed ISR proof are not edited.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse,inspect,json
import compose_roster_canonical_names_1214 as Names
import compose_lives_chr_loan_1214 as Portrait
import qualify_lives_menu_portraits_1214 as Lives
from check_tmnt_render_oa import location

H=lambda b:sha256(b).hexdigest()
T,N=Names.Fixture.T,Names.Fixture.N


def combined_one(raw,name):
    named=Names.compose(raw);portrait=Portrait.compose(raw,grant=True)
    image=Portrait.compose(named,grant=True)
    assert image==Names.compose(portrait)
    assert Names.inverse(Portrait.inverse(image,grant=True))==raw
    captured=[];original=Lives.RECORDER
    def recorder(_base):
        class CPU(original(Names.Fixture.CurrentAuditCPU)):
            def step(self):
                if T.point(self)==(0x83,0xb3f0)and N.get(self.memory,'OperMode')==1:
                    clone=Names.Fixture.CurrentAuditCPU(memory=N.fork(self.memory),pc=self.pc)
                    clone.a,clone.x,clone.y,clone.p,clone.sp=self.a,self.x,self.y,self.p,self.sp
                    captured.append(clone)
                return super().step()
        return CPU
    class Combined:
        @staticmethod
        def compose(_raw,*,grant=False):
            assert grant and _raw==raw
            return image
    with patch.object(Lives,'Bridge',Combined),patch.object(Lives,'RECORDER',recorder):
        row,m=Lives.fixture(raw,name,True)
    assert len(captured)==1,(name,'Actual one lives entry',len(captured))
    entry=captured[0]
    stop=((entry.memory[0x101+entry.sp]|entry.memory[0x102+entry.sp]<<8)+1,entry.sp+2)
    def replay(data):
        memory=N.fork(entry.memory);memory.bundle=dict(memory.bundle,raw=data)
        c=Names.Fixture.CurrentAuditCPU(memory=memory,pc=entry.pc)
        c.a,c.x,c.y,c.p,c.sp=entry.a,entry.x,entry.y,entry.p,entry.sp
        a1=None;maximum=0
        for _ in range(300000):
            if(c.pc,c.sp)==stop:break
            if T.point(c)==(0x83,0xb33c)and N.get(memory,'ScreenRoutineTask')==6:
                a1=dict(offset=memory[0x4ae],buffer=T.peek(memory,0x4af,0x503).hex())
            maximum=max(maximum,memory[0x4ae])
            c.step()
        else:raise AssertionError((name,'Actual DisplayIntermediate continuation bound',T.point(c)))
        assert a1 is not None and maximum<85,(name,'Actual A1 and queue capacity',a1,maximum)
        return a1,maximum,(T.regs(c),T.peek(memory,0,0x8000),tuple(map(bytes,memory.ram)),tuple(memory.rawtags),tuple(memory.chr_latches),bytes(memory.vram))
    with T.context():
        old=replay(portrait);new=replay(image)
    assert old==new,(name,'Names preserve complete actual portrait/A1 producer')
    assert row['A1_complete']==new[0],(name,'Live run matches replay A1')
    commands,end=Names.packets(new[2][1][0x4af:0x504])
    assert end<85,(name,'Combined final queue capacity',end)
    return dict(passed=True,name=name,actual_A1_buffer_SHA256=H(bytes.fromhex(new[0]['buffer'])),
        A1_offset=new[0]['offset'],maximum_observed_offset=new[1],final_queue_bytes=end+1,
        whole_actual_DisplayIntermediate_AXYP_native_8WRAM_maps_VRAM_exact=True,
        canonical_layer_A1_transparent=True,portrait_pixels=row['pixels']['normalized_indexed_pixels_SHA256'])


def flow(raw):
    """Bind the actual reset clear, menu mutation and new-game clear domains."""
    bundle=Names.Inventory.Current.Cadence.Previous.Authority.scoped_load(Names.Inventory.Current.Cadence.Previous.Authority.AUTHORITY)
    # The physical bank0 SRAM slot is only changed by the two typed absolute
    # writers. This binary census is deliberately not a CFG claim for data.
    absolute=[]
    for bank in range(128):
        block=raw[16+8192*bank:16+8192*(bank+1)]
        for i in range(8190):
            if block[i:i+3]in(bytes.fromhex(x)for x in('8d0973','8e0973','8c0973','ee0973','ce0973')):
                absolute.append((bank,0xa000+i,block[i:i+3].hex()))
    assert absolute==[(10,0xa1c3,'8d0973'),(66,0xaa14,'8d0973')],absolute
    init=Names.address(bundle,'InitializeMemory')
    # Exact compiled bound: X7..0 chooses the high byte, low byte0. Y only
    # decreases and cannot make this indirect clear escape0000..07FF.
    init_offset=location(bundle,'InitializeMemory')
    code=raw[init_offset:init_offset+96]
    assert code[:6]==bytes.fromhex('a207a9008509'),code.hex()
    assert bytes.fromhex('860a')in code and bytes.fromhex('9109')in code
    assert bytes.fromhex('cad0')not in code  # current final backedge is BPL.
    assert bytes.fromhex('ca10')in code
    # The actual indexed new-game clear is restricted to ExRAM5C00..5FFF.
    # Current root factors the fourth clear to5EFE,X. Its inclusive end
    #5FFD remains in ExRAM and cannot alias the native SRAM slot7309.
    pattern=bytes.fromhex('a900aa9d005c9d005d9d005e9dfe5ee8d0')
    occurrences=[]
    for bank in range(128):
        block=raw[16+8192*bank:16+8192*(bank+1)]
        at=block.find(pattern)
        if at>=0:occurrences.append((bank,0xa000+at,H(block[at:at+18])))
    assert len(occurrences)==1,occurrences
    files=('src/reset.s','src/game.s','src/characters.s','src/character_select.s','src/x5_profiles.s','src/mmc5_expanded.s')
    return dict(passed=True,absolute_writer_census=absolute,
        InitializeMemory_PC=init,InitializeMemory_ROM_offset=init_offset,InitializeMemory_96B_SHA256=H(code),InitializeMemory_physical_domain='0000..07FF; resetYFF, gameY6F, areaY4B',
        X5ProfilesNewGame=occurrences,X5ProfilesNewGame_domain='5C00..5EFF and5EFE..5FFD; X5InventoryInit saves/restores5FE0..5FEF variants',
        source_SHA256={f:H((Names.ROOT/f).read_bytes())for f in files},
        normal_producer_scope='MenuChanged resolves active identity immediately after slot write; CrossoverInit resets selection and menu coherently. Native reset/life/area clears cannot reach7309, player transposition operates native RAM below0800, physical WRAM1..7 cold producers are separate. All101 genuine initialized-Main retained-slot checks and real lives A1 continuations are required companion stages.',
        limitation='The binary absolute-writer census is not used as an unrestricted indirect-writer theorem or a corrupted-menu-state allowance.')


def warm_debug(raw,image,names):
    source=inspect.getsource(Names.warm)
    old="assert before[3]==after[3],(name,message,'Genuine warm nonname state')"
    assert source.count(old)==1
    source=source.replace(old,"debug_rows.append(dict(name=name,message=message,groups=[i for i,(a,b)in enumerate(zip(before[3],after[3]))if a!=b],native_deltas=[(hex(i),a,b)for i,(a,b)in enumerate(zip(T.peek(before[0],0,0x8000),T.peek(after[0],0,0x8000)))if a!=b],WRAM_deltas=[(bank,hex(i),a,b)for bank,(left,right)in enumerate(zip(before[0].ram,after[0].ram))for i,(a,b)in enumerate(zip(left,right))if a!=b]))")
    space=dict(vars(Names));space['debug_rows']=[]
    exec(compile(source,__file__+'::warm-debug','exec'),space)
    space['warm'](raw,image,None,lambda _:None,names)
    return space['debug_rows']


def cf_contract(raw):
    code=bytes.fromhex('8defc208688df0c2ad450148adeec28d45018d1551adf0c248adefc2282043ca8defc208688df0c2688d45018d1551adf0c248adefc228606cecc2')
    with T.context(),patch.object(T.W,'ControllerBus',Names.Fixture.P.Bus64),patch.object(N,'NesMPU',Names.Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Names.Fixture.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',Names.Fixture.P.normal_nmi):
        m=T.Q.P.start(raw,'BURNS')
    actual=bytes(m.ram[2][0xa0b:0xa0b+len(code)])
    assert actual==code,('Current CF transport byte contract',actual.hex(),code.hex())
    return dict(passed=True,physical_WRAM_bank=2,code_start=0xca0b,code_end_exclusive=0xca46,code_SHA256=H(actual),
        fields={str(0x2ec):'CfTarget low, consumed by CA43 JMP(C2EC) before callee; typed router publishes target before call',str(0x2ef):'CfArgA, STA CA0B/CA2B precedes each LDA CA24/CA3E',str(0x2f0):'CfArgP, STA CA10/CA30 precedes each LDA CA20/CA3A'},
        target_high_and_bank_still_compared=True,
        contract_source_SHA256=H((Names.ROOT/'tools/reference/contra_force_phase_bridge_v1.s').read_bytes()),
        scope='Only three caller-dead CF transport fields are normalized in initialized raw31 warm text comparisons. All other native, actor/music WRAM, maps and PPU state remain exact. The phase ABI explicitly permits nested callees to reuse target/arguments after consumption.')


def warm_remaining(raw,image,previous,checkpoint):
    source=inspect.getsource(Names.warm)
    old='tuple(map(bytes,m.ram)),tuple(m.rawtags)'
    assert source.count(old)==1
    normalized="tuple(bytes(0 if N.get(m,'SelectedCharacter')==31 and bank==2 and at in(0x2ec,0x2ef,0x2f0)else value for at,value in enumerate(block))for bank,block in enumerate(m.ram)),tuple(m.rawtags)"
    source=source.replace(old,normalized)
    space=dict(vars(Names));exec(compile(source,__file__+'::warm-typed-cf','exec'),space)
    return space['warm'](raw,image,previous,checkpoint)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--stage',choices=('flow','combined','status','warm-debug','warm'),required=True);ap.add_argument('--names',nargs='*');a=ap.parse_args()
    raw=Names.ROM.read_bytes();image=Names.compose(raw)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='roster_canonical_final_1214'
    q=outer.get(key,{})
    binding=dict(parent_SHA256=H(raw),name_candidate_SHA256=H(image),name_source_SHA256=H(Path(Names.__file__).read_bytes()),portrait_source_SHA256=H(Path(Portrait.__file__).read_bytes()),source_SHA256=H(Path(__file__).read_bytes()))
    identity=('parent_SHA256','name_candidate_SHA256','name_source_SHA256')
    if any(q.get(k)!=binding[k]for k in identity):q=dict(rows={})
    elif q.get('portrait_source_SHA256')!=binding['portrait_source_SHA256']:
        # A disjoint portrait revision invalidates only the combined producer
        # comparisons. The names-only warm and CF ABI results stay bound to
        # the unchanged parent/name bytes and their explicit verifier bodies.
        q['rows']={}
    q.update(binding,source_only=True,ROM_files=0,Mesen=False);outer[key]=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if a.stage=='warm-debug':q['warm_debug']=warm_debug(raw,image,a.names or ['BURNS']);save();print('WARM_DEBUG '+json.dumps(q['warm_debug'],separators=(',',':')),flush=True)
    if a.stage=='flow':q['retained_slot_flow']=flow(raw);save()
    if a.stage=='warm':
        q['CF_transport_contract']=cf_contract(raw);save()
        parent=outer['roster_canonical_names_1214']
        assert parent['parent_SHA256']==H(raw)and parent['candidate_SHA256']==H(image)and parent['source_SHA256']==binding['name_source_SHA256']
        previous=q.get('warm',parent['stages'].get('warm'))
        def checkpoint(value):q['warm']=value;save()
        q['warm']=warm_remaining(raw,image,previous,checkpoint);save()
        q['warm_verifier_SHA256']=H((inspect.getsource(Names.warm)+inspect.getsource(warm_remaining)+inspect.getsource(cf_contract)).encode());save()
    roster=Names.Inventory.Current.Cadence.Previous.roster(raw)
    if a.stage=='combined':
        for name in roster:
            if name in q['rows']or a.names and name not in a.names:continue
            q['rows'][name]=combined_one(raw,name);save()
            print('CANONICAL_COMBINED '+json.dumps(dict(name=name,completed=len(q['rows']),queue=q['rows'][name]['final_queue_bytes']),separators=(',',':')),flush=True)
    q['combined_all101']=set(q['rows'])==set(roster)
    q['maximum_combined_A1_queue_bytes']=max((r['final_queue_bytes']for r in q['rows'].values()),default=0)
    stages=outer.get('roster_canonical_names_1214',{}).get('stages',{})
    q['source_qualified']=q.get('retained_slot_flow',{}).get('passed',False)and q['combined_all101']and q.get('warm',{}).get('passed',False)and all(stages.get(s,{}).get('passed',False)for s in('leaf','matrix','interrupts'))
    q['qualification_scope']='Normal initialized all101 menu selections/alternates; native text and actual first-lives producer plus reached interrupt cuts. Native pixels/gameplay/delivery remain root scope.'
    save();print('CANONICAL_FINAL '+json.dumps(dict(stage=a.stage,completed=len(q['rows']),source_qualified=q['source_qualified']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
