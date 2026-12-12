"""Bounded original Parodius native-score footprint and compact component.

One aggregate only. Source image, relocation and fixtures remain in memory.
No ROM, emulator, current-source, Git, network or Downloads writer exists.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import inspect
import traceback

from py65.devices.mpu6502 import MPU
import port_parodius_ordered_music_1203 as O
import study_parodius_area_scores_1212 as Areas
import relocate_darkwing_original_music_1211 as Assembly

ROOT,H=O.ROOT,O.H
OUT=ROOT/'build/parodius-compact-music-1212/receipt.json'
CURRENT='f1574e42292dad7bd9d22ac365419ddb1b649a1965d2c21c2152ac619973a630'
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
SIZE=Assembly.SIZE
READS={'LDA','LDX','LDY','ADC','SBC','CMP','CPX','CPY','BIT','AND','ORA','EOR'}
BRANCH=Assembly.BRANCH
ZP=(0x45,*range(0xe0,0xf0))
USEFUL=(0x52,0x56,0x5a,0x5e,0x72,0x6a,0x7a)


def spans(values):return Assembly.ranges(values)


class SourceBus(O.RomBus):
    def __init__(self,raw):
        super().__init__(raw);self.fetch=None;self.data_reads=set();self.direct={};self.indirect={};self.current_pc=0
    def __getitem__(self,at):
        if isinstance(at,int)and at>=0x8000 and self.fetch and not self.fetch[0]<=at<self.fetch[1]:
            self.data_reads.add(at)
            pc=self.current_pc;name,mode,value=self.instruction
            if name in READS and mode in('abs','abx','aby'):self.direct.setdefault((pc,value),set()).add(at)
            elif name in READS and mode in('iny','inx'):self.indirect.setdefault((pc,value),set()).add(at)
        return super().__getitem__(at)


def invoke(cpu,entry,a=0,profile=None):
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[]
    before=cpu.processorCycles
    for _ in range(200000):
        pc=cpu.pc
        if pc==0x7f00:break
        assert pc>=0x8000,hex(pc)
        opcode=m.peek(pc);name,mode=MPU.disassemble[opcode];assert name not in('???','BRK')
        n=SIZE[mode];value=m.peek(pc+1)if n==2 else m.peek(pc+1)|m.peek(pc+2)<<8 if n==3 else None
        m.fetch=(pc,pc+n);m.current_pc=pc;m.instruction=(name,mode,value)
        if profile is not None:
            row=dict(name=name,mode=mode,value=value,bytes=n,raw=bytes(m.peek(pc+i)for i in range(n)).hex())
            if mode=='rel':row['value']=(pc+2+(value if value<128 else value-256))&65535
            if pc in profile['code']:assert profile['code'][pc]==row
            profile['code'][pc]=row
            if name=='JMP'and mode=='ind':
                target=m.peek(value)|m.peek((value&0xff00)|((value+1)&255))<<8
                profile['jumps'].setdefault(pc,set()).add(target)
        cpu.step()
    else:raise AssertionError(('Source call bound',hex(entry)))
    m.fetch=None
    assert cpu.sp==255 and not m.mapper and not m.bad_writes and not m.io_reads
    return tuple(m.events),cpu.processorCycles-before


def profile_track(raw,request,shared):
    m=SourceBus(raw);cpu=O.NesMPU(memory=m)
    for entry,a in((0xc542,0),(0xc58d,request)):invoke(cpu,entry,a,shared)
    seen={};frames=[];costs=[];first=None
    for frame in range(18001):
        key=O.state(m)
        if key in seen:first=seen[key];break
        seen[key]=frame
        writes,cost=invoke(cpu,0x80a2,profile=shared);frames.append(writes);costs.append(cost)
    assert first is not None and first<len(frames),(request,'No complete state closure')
    del seen
    for writes in frames[first:]:assert invoke(cpu,0x80a2,profile=shared)[0]==writes
    assert O.state(m)==key
    digest=sha256()
    for row in frames:
        for at,value in row:digest.update(bytes((at&255,value)))
    ram_reads={at for at in m.ram_reads if not 0x100<=at<0x200}
    ram_writes={at for at in m.ram_writes if not 0x100<=at<0x200}
    assert ram_reads|ram_writes<=set(ZP)|set(range(0x500,0x600))
    return dict(request=request,first=first,period=len(frames)-first,verified_second_period=True,
        complete_nonstack_RAM_APU_maps_repeat=True,frames=len(frames),source_play_calls=len(frames)*2-first,
        loop_pitch_writes=sum(1 for row in frames[first:]for at,v in row if at<0x400c and at&3 in(2,3)),
        ordered_APU_SHA256=digest.hexdigest(),source_mean_cycles=sum(costs)/len(costs),source_peak_cycles=max(costs),
        direct={str(pc):dict(base=base,targets=sorted(values))for(pc,base),values in m.direct.items()},
        indirect={str(pc):dict(pointer=ptr,targets=sorted(values))for(pc,ptr),values in m.indirect.items()},
        data=sorted(m.data_reads),DMC=spans(m.sample_ranges),RAM_reads=sorted(ram_reads),RAM_writes=sorted(ram_writes))


def original_spans(raw,current):
    D=Areas.Prior.C.Data;streams=D.new_streams()
    rows=[]
    for bank,pc,name,kind in((44,0xa000,'OCTOPUS','intro'),(42,0xa819,'OCTOPUS','loop'),
                           (42,0xb16c,'TWINBEE','intro'),(103,0xb17c,'PENTAROU','intro'),(43,0xb838,'PENTAROU','loop')):
        blob=streams[name,kind][0];at=Areas.Prior.C.off(bank,pc);assert current[at:at+len(blob)]==blob
        rows.append(dict(bank=bank,CPU=[pc,pc+len(blob)],bytes=len(blob),role=name+' '+kind,SHA256=H(blob),file=[at,at+len(blob)]))
    assert sum(r['bytes']for r in rows)==10321
    sample=raw[16+0x1c040:16+0x1c541];at=Areas.Prior.C.off(43,0xf140)
    assert len(sample)==1281 and current[at:at+len(sample)]==sample
    # Reuse only the already qualified interval geometry, then freshly bind
    # every current free byte to its canonical source preimage. Replaying the
    # historical joint composer would incorrectly require the old E127 after
    # the delivered same-length Samus selector change.
    authority=ROOT/'build/parodius-water-score-1212/receipt.json'
    assert H(authority.read_bytes())=='c0219d0325a660c589749c1ff2aa674bfb8b69f68688f79073192a14b65104d1'
    proof=json.loads(authority.read_bytes());assert proof['passed']
    free=proof['water_layout']['free_before']
    for row in free:
        a,b=row['file_half_open']
        assert current[a:b]==Areas.Classes.Joint.source_music(a,b-a),('Current canonical free-pool bytes',a,b)
    return dict(installed_streams=rows,stream_bytes=10321,existing_sample=dict(bank=43,CPU=[0xf140,0xf641],bytes=1281,SHA256=H(sample)),
        authenticated_existing_free=free,authenticated_existing_free_bytes=sum(r['file_half_open'][1]-r['file_half_open'][0]for r in free),
        conditional_reclaim_requires_all3_ground_descriptors_and_player_retired=True,
        existing_E43_player_tables_Pentarou_and_tail_union=dict(CPU=[0xf641,0xfe11],bytes=2000),
        interval_authority_SHA256=H(authority.read_bytes()),all_free_bytes_freshly_match_current_source_preimage=True,
        no_live_bytes_declared_free=True)


def requirements(rows,code):
    direct={};indirect=set();exact=set()
    for row in rows:
        exact.update(row['data'])
        for pc,spec in row['direct'].items():direct.setdefault((int(pc),spec['base']),set()).update(spec['targets'])
        for spec in row['indirect'].values():indirect.update(spec['targets'])
    # Every indirect source pointer remains virtual. Retain complete256-byte
    # source pages, including unread interior bytes; a source EA maps by page.
    pages=sorted({at>>8 for at in indirect})
    direct_ranges=[]
    for(pc,base),values in direct.items():
        assert all(at>=base for at in values),(hex(pc),hex(base))
        direct_ranges.append((base,max(values)+1))
    merged=[]
    for a,b in sorted(direct_ranges):
        if merged and a<=merged[-1][1]:merged[-1][1]=max(b,merged[-1][1])
        else:merged.append([a,b])
    occupied={pc+i for pc,q in code.items()for i in range(q['bytes'])}
    return dict(exact_read_data_bytes=len(exact),indirect_source_pages=pages,indirect_full_page_bytes=256*len(pages),
        direct_source_spans=merged,direct_span_bytes=sum(b-a for a,b in merged),
        full_page_plus_direct_upper_bound=256*len(pages)+sum(b-a for a,b in merged),
        exact_code_bytes=len(occupied),instruction_heads=len(code),code_data_overlap=sorted(occupied&exact),
        direct=direct)


def subtract(spans,cuts):return Areas.subtract(spans,cuts)


def allocate(storage,need,core_bank=42,core_PC=0xc819,core_reservation=4872):
    chunks=[tuple(r['file_half_open'])for r in storage['authenticated_existing_free']]
    for r in storage['installed_streams']:chunks.append(tuple(r['file']))
    # E43's entire retired stream player interval is conditional reclamation.
    chunks.append((Areas.Prior.C.off(43,0xf641),Areas.Prior.C.off(43,0xfe11)))
    merged=[]
    for a,b in sorted(chunks):
        if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:merged.append((a,b))
    at=Areas.Prior.C.off(core_bank,core_PC)
    chunks=subtract(merged,[(at,at+core_reservation)])
    windows=[]
    for a,b in chunks:
        while a<b:
            end=min(b,16+((a-16)//8192+1)*8192);windows.append((a,end));a=end
    # Direct scalar/indexed tables share one stable A view. Indirect helpers
    # restore that bank before returning, preserving these direct operands.
    default_bank=46;default=[(a,b)for a,b in windows if(a-16)//8192==default_bank]
    assert len(default)==1
    cursor,limit=default[0];direct_map={};placements=[]
    for lo,hi in need['direct_source_spans']:
        n=hi-lo;assert cursor+n<=limit,'Direct tables exceed stable A view'
        pc=0xa000+((cursor-16)&8191);direct_map[lo]=(hi,pc)
        placements.append(dict(kind='direct',source=[lo,hi],bank=default_bank,CPU=[pc,pc+n],file=[cursor,cursor+n]))
        cursor+=n
    windows=subtract(windows,[(default[0][0],cursor)])
    page_map={};unplaced=[]
    for page in need['indirect_source_pages']:
        fits=[]
        for i,(a,b)in enumerate(windows):
            aligned=16+(((a-16)+255)&~255)
            if aligned+256<=b:fits.append((b-aligned,i,aligned,b))
        if not fits:unplaced.append(page);continue
        _,i,a,b=min(fits);bank=(a-16)//8192;pc=0xa000+((a-16)&8191)
        page_map[page]=(bank,pc>>8)
        placements.append(dict(kind='page',source=[page*256,(page+1)*256],bank=bank,CPU=[pc,pc+256],file=[a,a+256]))
        lo,hi=windows[i];windows=windows[:i]+[(lo,a),(a+256,hi)]+windows[i+1:]
        windows=[(x,y)for x,y in windows if x<y]
    return dict(core_bank=core_bank,core_PC=core_PC,core_reservation=core_reservation,default_bank=default_bank,
        direct_map=direct_map,page_map=page_map,placements=placements,unplaced_pages=unplaced,
        free_after_bytes=sum(b-a for a,b in windows),conditional_reclaimed_total=sum(b-a for a,b in merged))


def relocate(code,jumps,need,layout):
    assert not layout['unplaced_pages']
    assert not {q['name']for q in code.values()}&{'TSX','TXS','RTI'}
    source=[];writers=[];readers=set();indirect_ops=[]
    def label(at):return 'PcP%04X'%at if at in code else 'PcUnavailable'
    for pc,q in sorted(code.items()):
        name,mode,value=q['name'],q['mode'],q['value'];source.append(label(pc)+':')
        if name in('JMP','JSR')or mode=='rel':
            if mode=='ind':text='jmp PcResolve%04X'%pc
            else:text=name.lower()+' '+label(value)
        elif name in('STA','STX','STY')and mode in('abs','abx','aby')and 0x4000<=value<=0x4017:
            writers.append((pc,name,value,mode));text='jsr PcWrite%04X'%pc
        elif mode in('imp','acc'):text=name.lower()+(' a'if mode=='acc'else'')
        elif mode=='imm':text=name.lower()+' #$%02x'%value
        elif mode in('iny','inx'):
            assert mode=='iny'and name in READS,('Indirect mode',hex(pc),q)
            readers.add(value)
            if name=='LDA':text='jsr PcRead%02X'%value
            else:indirect_ops.append((pc,name,value));text='jsr PcReadOp%04X'%pc
        else:
            assert mode in('zpg','zpx','zpy','abs','abx','aby'),(pc,q)
            if 0x500<=value<0x600:value+=0x6f00
            elif value>=0x8000:
                matching=[(lo,hi,target)for lo,(hi,target)in layout['direct_map'].items()if lo<=value<hi]
                assert len(matching)==1,('Missing direct table',hex(pc),hex(value))
                lo,hi,target=matching[0];value=target+value-lo
            else:assert value in ZP,('Other native RAM operand',hex(pc),q)
            suffix=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else''
            text=name.lower()+' $%04x'%value+suffix
        source.append(' '+text)
    source+=['PcUnavailable:',' brk']
    for ptr in sorted(readers):
        source += ['PcRead%02X:'%ptr,' php',' txa',' pha',' tya',' pha',' tya',' clc',' adc $%02x'%ptr,' sta $03',
            ' lda $%02x'%(ptr+1),' adc #0',' sec',' sbc #$80',' tax',' lda PcPageBank,x',' sta $5115',
            ' lda PcPageHi,x',' sta $04',' ldy #0',' lda ($03),y',' sta $7524',
            ' lda #$%02x'%(layout['default_bank']|128),' sta $5115',' pla',' tay',' pla',' tax',' plp',' lda $7524',' rts']
    for pc,name,ptr in indirect_ops:
        source+=['PcReadOp%04X:'%pc,' php',' pha',' jsr PcRead%02X'%ptr,' sta $7527',' pla',' plp',' '+name.lower()+' $7527',' rts']
    for pc,name,at,mode in writers:
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        source+=['PcWrite%04X:'%pc,' '+name.lower()+' $%04x'%(0x7600+at-0x4000)+suffix,' rts']
    for pc,targets in sorted(jumps.items()):
        ptr=code[pc]['value'];targets=sorted(targets)
        source += ['PcResolve%04X:'%pc,' php',' pha',' txa',' pha',' ldx #0','PcFind%04X:'%pc,
            ' lda $%02x'%ptr,' cmp PcOldLo%04X,x'%pc,' bne PcNext%04X'%pc,
            ' lda $%02x'%((ptr+1)&255),' cmp PcOldHi%04X,x'%pc,' beq PcFound%04X'%pc,
            'PcNext%04X:'%pc,' inx',' cpx #%d'%len(targets),' bne PcFind%04X'%pc,' brk',
            'PcFound%04X:'%pc,' lda PcNewLo%04X,x'%pc,' sta $03',' lda PcNewHi%04X,x'%pc,' sta $04',
            ' pla',' tax',' pla',' plp',' jmp ($0003)',
            'PcOldLo%04X:'%pc,'.byte '+','.join('$%02x'%(v&255)for v in targets),
            'PcOldHi%04X:'%pc,'.byte '+','.join('$%02x'%(v>>8)for v in targets),
            'PcNewLo%04X:'%pc,'.byte '+','.join('<'+label(v)for v in targets),
            'PcNewHi%04X:'%pc,'.byte '+','.join('>'+label(v)for v in targets)]
    # Public fixture APIs preserve the caller registers and all19 borrowed
    # CPU zero-page bytes; source working state is kept in the old2KiB history.
    for kind,entry in(('Reset',0xc542),('Request',0xc58d),('Play',0x80a2)):
        source += ['PcNative'+kind+':',' sta $7526',' php',' pha',' txa',' pha',' tya',' pha',' jsr PcBorrow',
            ' lda #$24',' pha',' plp',' ldx #0',' ldy #0',
            ' lda $7526'if kind=='Request'else' lda #0',' jsr '+label(entry),' jmp PcReturn']
    source += ['PcBorrow:',' lda $03',' sta $7522',' lda $04',' sta $7523']
    for i,at in enumerate(ZP):source+=[' lda $%02x'%at,' sta $%04x'%(0x7511+i),' lda $%04x'%(0x7500+i),' sta $%02x'%at]
    source += [' lda #$%02x'%(layout['default_bank']|128),' sta $5115',' rts','PcReturn:']
    for i,at in enumerate(ZP):source+=[' lda $%02x'%at,' sta $%04x'%(0x7500+i),' lda $%04x'%(0x7511+i),' sta $%02x'%at]
    source += [' lda $7525',' sta $5115',' lda $7522',' sta $03',' lda $7523',' sta $04',' pla',' tay',' pla',' tax',' pla',' plp',' rts']
    count=max(layout['page_map'])-0x80+1
    source += ['PcPageBank:','.byte '+','.join('$%02x'%(layout['page_map'].get(i+0x80,(0x7f,0))[0]|128)for i in range(count)),
        'PcPageHi:','.byte '+','.join('$%02x'%layout['page_map'].get(i+0x80,(0,0))[1]for i in range(count))]
    text='.setcpu "6502"\n.segment "PC_CORE"\n'+'\n'.join(source)+'\n'
    for _ in range(100):
        try:p=Assembly.assemble(text,{'PC_CORE':(layout['core_PC'],layout['core_reservation'])});break
        except AssertionError as error:
            item=error.args[0]if len(error.args)==1 else None
            if not isinstance(item,tuple)or len(item)!=2 or not isinstance(item[0],dict)or item[0].get('op')not in BRANCH:raise
            row,delta=item;line=row['line'];op=row['op'];lines=text.splitlines();skip='PcLong%d'%line
            inverse=dict(BCC='bcs',BCS='bcc',BEQ='bne',BNE='beq',BMI='bpl',BPL='bmi',BVC='bvs',BVS='bvc')[op]
            lines[line-1]=' '+inverse+' '+skip+'\n jmp '+str(row['operand'])+'\n'+skip+':'
            text='\n'.join(lines)+'\n'
    else:raise AssertionError('Relocated branch expansion bound')
    p.update(source=text,readers=sorted(readers),writers=writers,code=code,jumps=jumps,layout=layout)
    return p


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,Git=False,tracks={})
    previous=None
    if OUT.exists():
        old=json.loads(OUT.read_bytes());assert not old['passed'];previous=old
        q['retained_attempts']=old.get('retained_attempts',[])+[dict(SHA256=H(OUT.read_bytes()),failure=old.get('failure'))]
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        current=ROM.read_bytes();assert H(current)==CURRENT
        raw=O.SOURCE.read_bytes();assert H(raw)==O.EXPECTED
        q['current_input_SHA256']=H(current);q['original_ROM_SHA256']=H(raw)
        q['storage']=original_spans(raw,current);save()
        signature=H(('\n'.join(inspect.getsource(x)for x in(SourceBus,invoke,profile_track))+H(Path(O.__file__).read_bytes())).encode())
        shared=dict(code={},jumps={})
        if previous and previous.get('profile_functions_SHA256')==signature and len(previous.get('tracks',{}))==22:
            q['tracks']=previous['tracks'];shared=dict(code={int(k):v for k,v in previous['profile_code'].items()},
                jumps={int(k):set(v)for k,v in previous['profile_jumps'].items()})
            q['profile_reused_with_unchanged_functions_and_exact_ROM']=True
        else:
            for request in range(0x46,0x9b,4):
                row=profile_track(raw,request,shared);q['tracks'][str(request)]=row;save()
                print('PARODIUS_COMPACT_PROFILE '+hex(request)+' first='+str(row['first'])+' period='+str(row['period']),flush=True)
        q['profile_functions_SHA256']=signature;q['profile_code']={str(k):v for k,v in shared['code'].items()}
        q['profile_jumps']={str(k):sorted(v)for k,v in shared['jumps'].items()};save()
        all_rows=list(q['tracks'].values());all_need=requirements(all_rows,shared['code'])
        useful_rows=[q['tracks'][str(r)]for r in USEFUL];useful_need=requirements(useful_rows,shared['code'])
        q['sizes']={name:{k:v for k,v in need.items()if k!='direct'}for name,need in(('all22',all_need),('useful7',useful_need))}
        q['original_indirect_jumps']={str(k):sorted(v)for k,v in shared['jumps'].items()}
        q['source_RAM']=dict(source_channel_RAM_bytes=256,persistent_source_ZP_bytes=17,source_domain_bytes=273,
            source_channels=[0x500,0x600],proposed_channels=[0x7400,0x7500],proposed_ZP_image=[0x7500,0x7511],
            borrower_backup_bytes=19,temporary_bytes=4,fixture_APU_shadow_bytes=24,
            no_07EE_allocation=True,shared_history_requires_mutually_exclusive_native_owner=True)
        layout=allocate(q['storage'],all_need)
        q['layout']=layout;save()
        assert not layout['unplaced_pages'],('All22 pages did not fit',layout['unplaced_pages'])
        p=relocate(shared['code'],shared['jumps'],all_need,layout)
        blob=p['images']['PC_CORE']
        q['component']=dict(core_bytes=len(blob),core_SHA256=H(blob),core_data=blob.hex(),assembly=p['source'],
            APIs={name:p['symbols']['PcNative'+name]for name in('Reset','Request','Play')},
            real_native_score_engine_not_finite_stream=True,unmounted_no_host_lease=True,
            all22_score_data_bytes=sum(r['source'][1]-r['source'][0]for r in layout['placements']),
            data_placements=layout['placements'],indirect_reader_ZP=p['readers'],writer_sites=p['writers'])
        save()
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(O.__file__),Path(Areas.__file__),Path(Assembly.__file__),ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py')}
        q.update(passed=True,qualification_pending=True,scope='Complete22-track original-state footprint and assembled compact native component sizing. Relocated CPU equivalence and host/IRQ/NMI/DMA/native integration are not yet qualified.')
    except Exception as e:
        q['failure']=dict(type=type(e).__name__,message=str(e),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_COMPACT_STUDY_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
