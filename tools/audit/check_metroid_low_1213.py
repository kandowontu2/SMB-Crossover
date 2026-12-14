"""Source closure of PRG15/16/17 A000..<B000; one bounded small receipt.

No allocation, ROM writer, Git or emulator. The static machine-code graph
includes every native SFX target and initialized stream-pointer producer.
"""
from collections import Counter,deque
from pathlib import Path
from unittest.mock import patch
import json
import re

import check_metroid_reclaim_1213 as C
import check_shared_ff_lease_ram_metroid_1203 as M

ROOT,ROM,N,W,H,OFF=C.ROOT,C.ROM,C.N,C.W,C.H,C.OFF
OUT=ROOT/'build/metroid-low-1213/receipt.json'
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
MEMORY={'LDA','LDX','LDY','ADC','SBC','AND','ORA','EOR','CMP','CPX','CPY','BIT',
        'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


class LowBus(C.Bus):
    reads=Counter();lowest={};highest={}
    def __getitem__(self,at):
        if isinstance(at,int) and 0xa000<=at<0xc000:
            raw=self.rawtags[1];bank=raw&127
            if raw&128 and bank in (15,16,17):
                assert at>=0xb000,('Lower Metroid half read',bank,hex(at))
                LowBus.reads[bank]+=1
                LowBus.lowest[bank]=min(at,LowBus.lowest.get(bank,at))
                LowBus.highest[bank]=max(at,LowBus.highest.get(bank,at))
        return super().__getitem__(at)


def rebuild(raw,b,original,bindings):
    """Evaluate the extant exact generated source; do not regenerate it."""
    path=ROOT/f'build/generated/guest-audio/metroid{original}.inc'
    definitions={k:int(v['val'],0)for k,v in b['syms'].items()}
    cells=bytearray();active=True;stack=[]
    for line in path.read_text().splitlines():
        s=line.split(';',1)[0].strip()
        if s.startswith('.if '):
            assert s=='.if ::MAPPER_MMC5';stack.append((active,True));continue
        if s=='.else':outer,branch=stack[-1];stack[-1]=(outer,not branch);active=outer and not branch;continue
        if s=='.endif':active=stack.pop()[0];continue
        if not active or not s or s.endswith(':')or s.startswith('.segment'):continue
        if s.startswith('.byte '):cells.extend(int(v.strip()[1:],16)for v in s[6:].split(','))
        elif s.startswith('.word '):cells.extend(M.expression(s[6:].replace('::',''),definitions).to_bytes(2,'little'))
        else:
            op,arg=s.split(None,1);cells.append({'JSR':0x20,'STA':0x8d,'STX':0x8e,'STY':0x8c}[op.upper()])
            cells.extend(M.expression(arg.replace('::',''),definitions).to_bytes(2,'little'))
    assert not stack and len(cells)==8192
    at=W.location(b,f'MetroidAudio{original}');assert raw[at:at+8192]==cells
    bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())


def graph(raw,b,bank,sfx_targets):
    """Actual binary CFG; only E2 has an indirect control transfer."""
    native=raw[OFF(bank,0xa000):OFF(bank,0xa000)+8192]
    fixed=raw[OFF(127,0xe000):OFF(127,0xe000)+8192]
    def byte(pc):
        if 0xb200<=pc<0xc000:return native[pc-0xa000]
        assert 0xe000<=pc<=0xffff,('Control outside native/fixed audio',bank,hex(pc))
        return fixed[pc-0xe000]
    pending=deque((pc,None,None)for pc in (0xb404,0xb3b4,*sfx_targets))
    seen={};states=set();indirect=set();direct=set();external=set();edges=set()
    protected={0xb772,0xb773,0xb776}
    assert not protected&set(sfx_targets)
    # AND1/TAY bounds Y to0..1. Both immutable period bytes are nonzero,
    # so the following BNE cannot execute the adjacent two-byte table.
    assert native[0x1770:0x177a]==bytes.fromhex('2901a8b978b7d0289381')
    while pending:
        pc,z,carry=pending.popleft()
        if (pc,z,carry)in states:continue
        states.add((pc,z,carry))
        opcode=byte(pc);mn,mode=C.NesMPU.disassemble[opcode]
        assert mn!='???',(bank,hex(pc),opcode)
        size=SIZES[mode];data=bytes(byte(pc+i)for i in range(size))
        arg=int.from_bytes(data[1:],'little');seen[pc]=data
        if mn in MEMORY:
            if mode in ('abs','abx','aby'):
                addresses=[(arg+i)&65535 for i in range(256 if mode in ('abx','aby')else 1)]
                assert not any(0xa000<=v<0xb000 for v in addresses),(bank,hex(pc),mn,mode,hex(arg))
                if arg>=0x8000:direct.add((pc,mn,mode,arg,max(addresses)))
            elif mode in ('inx','iny'):indirect.add((pc,mn,mode,arg))
            elif mode in ('zpg','zpx','zpy','imm','acc','imp'):pass
            else:raise AssertionError((pc,mn,mode))
        if mn in ('RTS','RTI'):continue
        if mn=='JMP':
            if mode=='ind':
                assert arg==0xe2 and pc in (0xb33a,0xb359,0xbc48),(bank,hex(pc),arg)
                pending.extend((target,None,None)for target in sfx_targets)
            else:pending.append((arg,z,carry));edges.add((pc,arg))
            continue
        if mn=='JSR':
            pending.append((arg,z,carry))
            edges.add((pc,arg))
            if arg>=0xe000:external.add(arg)
            z=carry=None
        if mode=='rel':
            taken=None
            if mn in ('BEQ','BNE')and z is not None:taken=z if mn=='BEQ'else not z
            if mn in ('BCS','BCC')and carry is not None:taken=carry if mn=='BCS'else not carry
            if pc==0xb776:assert mn=='BNE';taken=True
            target=(pc+2+(arg if arg<128 else arg-256))&65535
            if taken is not False:pending.append((target,z,carry));edges.add((pc,target))
            if taken is True:continue
        if mn in ('LDA','LDX','LDY')and mode=='imm':z=arg==0
        elif mn in {'LDA','LDX','LDY','PLA','TAX','TAY','TSX','TXA','TYA','DEX','DEY','INX','INY',
                    'ADC','SBC','AND','ORA','EOR','ASL','LSR','ROL','ROR','INC','DEC','CMP','CPX','CPY','BIT','PLP'}:z=None
        if mn=='SEC':carry=True
        elif mn=='CLC':carry=False
        elif mn in ('ADC','SBC','ASL','LSR','ROL','ROR','CMP','CPX','CPY','PLP'):carry=None
        assert mn!='BRK',(bank,hex(pc))
        pending.append(((pc+size)&65535,z,carry))
    native_ind=[q for q in indirect if q[0]<0xc000]
    assert not any(target in protected for _,target in edges),'Ingress into IceBeam local proof'
    expected=[(pc,op,mode,operand)for pc,op,mode,operand in (
        (0xb384,'LDA','iny',0xe2),(0xb4c8,'LDA','iny',0xe4),(0xb4d3,'LDA','iny',0xe4),
        (0xb4ef,'LDA','iny',0xe0),(0xb4f4,'LDA','iny',0xe0),(0xba69,'LDA','iny',0xec),
        (0xbae2,'LDA','iny',0xe6),(0xbb3d,'LDA','iny',0xe6))]
    assert sorted(native_ind)==sorted(expected),(bank,native_ind)
    assert sorted(q for q in indirect if q[0]>=0xe000)==[],sorted(q for q in indirect if q[0]>=0xe000)
    # Every fixed helper called from the native stream is literal in all
    # seven live E copies, including the optimized SFX scanner and APU sink.
    fixed_heads=[pc for pc in seen if pc>=0xe000]
    for e in C.E_BANKS:
        for pc in fixed_heads:
            assert raw[OFF(e,pc):OFF(e,pc)+len(seen[pc])]==seen[pc]
    digest=C.sha256()
    for pc in sorted(seen):digest.update(pc.to_bytes(2,'little')+seen[pc])
    return dict(native_heads=sum(pc<0xc000 for pc in seen),fixed_helper_heads=len(fixed_heads),
        decoded_graph_SHA256=digest.hexdigest(),lowest_instruction=min(seen),
        indirect_reads=native_ind,all_direct_indexed_domains_exclude_A000_AFFF=True,
        fixed_helpers_identical_in_all7_E_copies=True,
        IceBeam_nonzero_branch=dict(AND_mask=1,table=[147,129],branch=0xb776,
            no_control_ingress_into_local_span=True),
        native_ROM_operands=sorted(set(q[3]for q in direct if q[0]<0xc000)),
        external_helpers=sorted(external),indirect_JMP_E2_uses_all10_records_and80_targets=True)


def closure(raw,b):
    bindings={};rows=[]
    for p in ('src/samus_audio.s','tools/prepare_guest_audio.py','tools/reference/import_samus_audio.py',
              '.upstream/metroid/Source_Files/Metroid_Defines.asm',
              'tools/audit/check_shared_ff_lease_ram_metroid_1203.py',
              'tools/audit/check_metroid_reclaim_1213.py','docs/qa/samus-sky-music-1212.json'):
        bindings[p]=H((ROOT/p).read_bytes())
    for original,bank in ((1,15),(2,16),(4,17)):
        rebuild(raw,b,original,bindings)
        path=ROOT/f'.upstream/metroid/Source_Files/Bank{original:02d}.asm'
        bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
        heads=M.instructions(path.read_text());data=raw[OFF(bank,0xa000):OFF(bank,0xa000)+8192]
        rd=lambda pc,n:data[pc-0xa000:pc-0xa000+n]
        # The actual five-byte record supplies both a routine table and
        # default continuation. All eight flags are included per record.
        records=[];targets=set()
        for low in range(0x89,0xb7,5):
            record=rd(0xb200+low,5);table=int.from_bytes(record[:2],'little')
            default=int.from_bytes(record[2:4],'little')
            roots=[int.from_bytes(rd(table+2*i,2),'little')for i in range(8)]
            assert 0xb200<=table<0xc000 and all(v in heads for v in roots+[default])
            targets.update(roots+[default]);records.append((0xb200+low,table,default))
        assert len(records)==10
        music=[]
        # 0..7 are normal music; 8..11 are the four Multi music entries.
        # Multi indices12..15 choose nonmusic routines in the actual table.
        for index in range(12):
            offset=rd(0xbbfa+index,1)[0];header=rd(0xbd31+offset,13)
            pointers=[int.from_bytes(header[j:j+2],'little')for j in (5,7,9,11)]
            assert all(0<=v<=5 for v in header[3:5])
            assert all(p==0 or p<0x800 or 0xb000<=p<0xc000 for p in pointers),(bank,index,pointers)
            assert all(not 0xa000<=((p+y)&65535)<0xb000 for p in pointers for y in range(256))
            music.append(dict(index=index,header=0xbd31+offset,pointers=pointers,
                ordinary_host_admitted=index in ({1,2,7,8,9}if bank==15 else {4}if bank==16 else {3})))
        volumes=[int.from_bytes(rd(0xbcb0+2*i,2),'little')for i in range(5)]
        assert all(0xbc00<=v<0xc000 for v in volumes)
        # Source census of every pointer writer, including indexed header
        # installation, prevents an unmodeled command from moving a base.
        defs_text=(ROOT/'.upstream/metroid/Source_Files/Metroid_Defines.asm').read_text()
        aliases={k:int(v,16)for k,v in re.findall(r'^\.alias\s+(\w+)\s+\$([0-9A-Fa-f]+)',defs_text,re.M)}
        pointer_aliases={k:f'${v:02X}'for k,v in aliases.items()if v in (*range(0xe0,0xe8),0xec,0xed)}
        canonical=lambda arg:re.sub(r'\b[A-Za-z_]\w*\b',lambda m:pointer_aliases.get(m[0],m[0]),arg)
        writers=[];base_writers=[]
        for pc,(op,arg)in heads.items():
            if op not in M.WRITES or not arg or arg=='A'or '('in arg:continue
            try:address=M.original_operand(arg,aliases)
            except (ValueError,KeyError,SyntaxError,NameError,AssertionError):continue
            if address in (*range(0xe0,0xe8),0xec,0xed):writers.append((pc,op,canonical(arg)))
            if address<=0x637 and address+(255 if ','in arg else 0)>=0x62e:base_writers.append(pc)
        assert writers==M.EXPECTED_POINTER_WRITERS
        assert base_writers==[0xbaf9,0xbb07,0xbb0a,0xbb2e,0xbb4e,0xbb56,0xbf2f]
        assert heads[0xbf35]==('CMP','#$0D')and heads[0xbf2f]==('STA','NoteLenTblOffset,X')
        assert heads[0xbab5]==('CMP','#$04')and heads[0xbac3]==('ASL','')
        for pc,bound in ((0xbaf9,3),(0xbb07,3),(0xbb0a,3),(0xbb2e,3),(0xbb4e,12),(0xbb56,12)):
            address=M.original_operand(heads[pc][1],aliases);assert address+bound<0x62e
        rows.append(dict(physical=bank,original=original,whole_bank_SHA256=H(data),
            lower_half_SHA256=H(data[:4096]),upper_half_SHA256=H(data[4096:]),
            source_pointer_writers=writers,headers=music,volume_roots=volumes,
            SFX_records=records,graph=graph(raw,b,bank,targets)))
    return dict(banks=rows,bindings=bindings,
        pointer_domains=dict(E0='ROM SFX table B2BB..BC26 plus Y0..15; or APU4000/04/08/0C store only.',
            E2='SFX data B200+byte with Y0..3; or rooted native control target after CheckSFXFlag.',
            E4='One of ten B289..B2B6 records; reads Y0..4.',
            E6='Four immutable 16-bit header bases. Commands change only byte offsets/repeat counters; all256Y checked for all12 headers in each bank.',
            EC='One of five BCBA..BD03 volume roots, every byteY safe.'),
        music='Ordinary Samus areas and event/pipe music plus the Item Room sky index2 are included. Even the unused native headers and all SFX table targets are conservatively included.',
        excludes='Malformed/corrupted pointers, externally forced MusicInitIndex, old savestates and unsupported queue-pair playback are not initialized source contracts.')


def live(raw,b):
    # Reuse the separate full-bank proof fixtures, now rejecting reads from
    # these lower halves as well as any publication of whole banks14/18.
    with patch.object(C,'Bus',LowBus):
        result=C.fixtures(raw,b)
        with patch.object(N,'Bus',LowBus):seed=N.fresh(dict(b,raw=raw))
    N.put(seed,SelectedCharacter=2,RdVariant=0,OperMode=1,OperMode_Task=3,
          GameEngineSubroutine=8,GamePauseStatus=0,AreaMusicQueue=0,EventMusicQueue=0,
          GuestAudioCharacter=255)
    N.invoke(seed,'SamusAudioInit');extra=0
    for area in (1,2,4,8,16,32,64):
        m=N.fork(seed);N.put(m,AreaMusicQueue=area)
        for age in range(2048):
            N.put(m,FrameCounter=age&255);C.clear(m);N.invoke(m,'AudioUpdate');extra+=1
    for area in (1,2,4):
        base=N.fork(seed);N.put(base,AreaMusicQueue=area);N.invoke(base,'AudioUpdate')
        for field in ('Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue','SmSfx'):
            for value in (1,2,4,8,16,32,64,128):
                m=N.fork(base);N.put(m,**{field:value})
                for age in range(128):
                    N.put(m,FrameCounter=age&255);C.clear(m);N.invoke(m,'AudioUpdate');extra+=1
    return dict(initial_fixtures=result,additional_ticks=extra,
        seven_music_requests_each2048_ticks=True,all_onehot_SFX_each128_ticks_in3_banks=True,
        forbidden_lower_half_reads=0,reads_by_bank=dict(LowBus.reads),
        minimum_address_by_bank=LowBus.lowest,maximum_address_by_bank=LowBus.highest,
        source_CPU=True,emulator_or_fullcampaign_qualification=False)


def main():
    raw=ROM.read_bytes();b=W.Symbols.bundle()
    q=dict(passed=False,input_SHA256=H(raw),source_only=True,Mesen=False,Git=False,ROM_writes=0,
        candidate_ranges=[dict(physical=bank,CPU_half_open=[0xa000,0xb000],bytes=4096)for bank in (15,16,17)],
        proposed_bytes=12288)
    try:
        # Non-Metroid consumers, including the actual virtual RDA view, do
        # not name these physical banks either.
        foreign=C.static(raw,b)
        assert not set((15,16,17))&set(foreign['legacy66_banks']+foreign['public144_banks'])
        assert all(not set((15,16,17))&set(row['banks'])for row in foreign['rogue224_maps'])
        q['foreign_views_exclude_all3']=True
        q['closure']=closure(raw,b);print('METROID_LOW_CLOSURE_PASS',flush=True)
        q['live']=live(raw,b);print('METROID_LOW_LIVE_PASS',flush=True)
        assert ROM.read_bytes()==raw,'Installed ROM changed during proof; rerun against new parent'
        for p,h in q['closure']['bindings'].items():assert H((ROOT/p).read_bytes())==h
        q.update(passed=True,checker_SHA256=H(Path(__file__).read_bytes()),
            conclusion='All three A000..<B000 halves are outside the complete current initialized music/SFX closure. Source-proven candidate only; no allocation or installed change.')
    except BaseException as e:q['failure']=repr(e);raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('METROID_LOW',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
