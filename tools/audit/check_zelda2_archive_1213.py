"""Actual installed Sunny kernel/decoder plus Zelda PPU archive CPU proof.

No ROM file is written. The study_sunny_three_bank_boot_1212.Bus supplies
physical WRAM aliases; PPUDATA reads use actual CHR pages from the current
current parent and an in-memory overlay. One aggregate receipt is emitted.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import struct

import component_music_archive_1213 as Archive
import component_zelda2_music_1213 as Zelda
import study_sunny_three_bank_boot_1212 as Sunny
from verify_native_relocation import NesMPU

ROOT=Zelda.ROOT
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda data:sha256(data).hexdigest()
PPU_ARCHIVE_START=Archive.CHR+743*1024


def sunny_rows(raw):
    archive=raw[PPU_ARCHIVE_START:PPU_ARCHIVE_START+13312]
    assert H(archive[:13243])=='4f1ff4247380bc8e7e93b7b6e1c517c1c2e8733dd8a0d9cd11f5269a12e6f8ba'
    assert archive[0x1bb:0x1bf]==bytes.fromhex('c938f003')
    cursor=0x265;rows=[]
    for index in range(8):
        address,raw_bytes,packed_bytes,tag=struct.unpack_from('<HHHB',archive,0x22d+index*7)
        packed=archive[cursor:cursor+packed_bytes];assert len(packed)==packed_bytes
        rows.append(dict(name='installed_Sunny_%d'%index,address=address,raw_bytes=raw_bytes,
                         packed=packed,bank=tag or 4,original=True))
        cursor+=packed_bytes
    assert cursor==13243
    return archive,rows


class Bus(Sunny.Bus):
    def __init__(self,raw,archive):
        super().__init__(dict(archive=archive))
        self.raw=raw;self.cpu_pc=0;self.strict_seen=set();self.strict_bad=None
        self.ppu_pages=set();self.ppu_offsets=set();self.physical_writes=set()

    def __getitem__(self,at):
        if at==0x2007:
            offset=self.ppu_address&1023
            physical=Archive.CHR+self.page*1024+offset
            assert Archive.CHR<=physical<len(self.raw),('PPU outside actual CHR',self.page,offset)
            result=self.buffer;self.buffer=self.raw[physical]
            self.ppu_address+=1;self.ppu_reads+=1
            self.ppu_pages.add(self.page);self.ppu_offsets.add((self.page,offset))
            return result
        if isinstance(at,int):
            physical=self.physical(at)
            if self.watch and physical in self.input and self.cpu_pc==0xd8ab:
                self.strict_seen.add(physical)
        return super().__getitem__(at)

    def __setitem__(self,at,value):
        if isinstance(at,int):
            physical=self.physical(at)
            if physical is not None:
                self.physical_writes.add(physical)
                if self.watch and physical in self.input and physical not in self.strict_seen:
                    self.strict_bad=physical
        return super().__setitem__(at,value)


def execute(raw,old_rows,extra=None,baseline_outputs=None):
    archive=raw[PPU_ARCHIVE_START:PPU_ARCHIVE_START+13312]
    memory=Bus(raw,archive);cpu=NesMPU(memory=memory,pc=0xd900)
    cpu.sp=0xd7;cpu.stPushWord(0x7aff)
    rows=[dict(row)for row in old_rows]
    if extra:
        rows += [dict(row,name='Zelda_%d'%i,raw_bytes=len(row['raw']),original=False)
                 for i,row in enumerate(extra['rows'])]
    hits=0;completed=[];active=None;loader_seen=False;minimum_sp=cpu.sp
    if extra:
        calls=[r for r in extra['assembly']['instructions']if r['op']=='JSR'and r.get('operand')==0xd800]
        assert len(calls)==1
        loader_return=calls[0]['pc']+3
    for steps in range(8000000):
        if cpu.pc==0x7b00:break
        minimum_sp=min(minimum_sp,cpu.sp)
        if extra and cpu.pc==0xdb00 and not loader_seen:
            assert bytes(memory.ram[4][0x1b00:0x1c00])==extra['payload'][:256]
            loader_seen=True
        if active is not None and cpu.pc==active['return_pc']:
            row=active['row'];assert memory.bad is None and memory.strict_bad is None,('Unread compressed input overwritten',row['name'],memory.bad,memory.strict_bad)
            assert memory.strict_seen==memory.input,('Compressed input not consumed by decoder',row['name'],len(memory.strict_seen),len(memory.input))
            offset=row['address']-(0xc000 if row['bank']==4 else 0xa000)
            data=bytes(memory.ram[row['bank']][offset:offset+row['raw_bytes']])
            if row['original'] and baseline_outputs is not None:
                assert data==baseline_outputs[len(completed)],('Original Sunny output changed',row['name'])
            if not row['original']:
                assert data==row['raw'],('Zelda output mismatch',row['name'])
            completed.append(dict(name=row['name'],bank=row['bank'],address=row['address'],
                                  raw=data,packed_bytes=len(row['packed']),input_CPU=active['input_CPU'],
                                  exact_decoder_input_bytes=len(memory.strict_seen)))
            memory.watch=False;active=None
        if cpu.pc==0xd800:
            assert active is None and hits<len(rows),('Unexpected decode',hits)
            row=rows[hits];hits+=1
            start=memory[0xd8ac]|memory[0xd8ad]<<8
            bank,offset=memory.physical(start)
            assert bank==7 and offset+len(row['packed'])<=8192
            assert bytes(memory.ram[bank][offset:offset+len(row['packed'])])==row['packed'],('Staged compressed input mismatch',row['name'])
            assert (memory[0xd8cb]|memory[0xd8cc]<<8)==row['address']
            assert (memory[0xd8e7]|memory[0xd8e8]<<8)==row['raw_bytes']
            memory.input={(bank,i)for i in range(offset,offset+len(row['packed']))}
            memory.seen=set();memory.strict_seen=set();memory.bad=None;memory.strict_bad=None;memory.watch=True
            active=dict(row=row,input_CPU=start,return_pc=0xd9b2 if row['original']else loader_return)
        memory.cpu_pc=cpu.pc
        opcode=memory[cpu.pc]
        assert opcode!=0,('BRK in cold load',hex(cpu.pc),hits)
        cpu.step()
    else:
        raise AssertionError(('Cold loader CPU instruction bound',hex(cpu.pc),hits))
    assert active is None and hits==len(rows)and len(completed)==len(rows)
    assert cpu.sp==0xd7 and memory.low==0 and memory.a==0xbe
    if extra:assert loader_seen
    return memory,completed,dict(steps=steps,cycles=cpu.processorCycles,minimum_SP=minimum_sp,
                                decoder_calls=hits,PPUDATA_reads=memory.ppu_reads,
                                PPU_pages=sorted(memory.ppu_pages),
                                no_unread_input_overwrite=True,all_input_bytes_read_by_actual_decoder=True,
                                restored_5113_bank0=True,restored_A_ROM62=True)


def verify(candidate,parent=None,parts=None,program=None):
    """Verify a composed candidate in memory; return one serializable receipt.

    With candidate alone, rebuild the current exact composer for its expected
    output rows and check the full candidate binding. Explicit parent/parts
    allow the composer to call this without a second build.
    """
    import compose_zelda2_music_1213 as Compose
    raw=ROM.read_bytes()if parent is None else bytes(parent)
    assert H(raw)==Compose.PARENT==Archive.PARENT
    if parts is None:
        expected,program,parts=Compose.build(raw)
        assert candidate==expected,'Candidate differs from exact current composer'
    if program is None:
        program=Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    _,old_rows=sunny_rows(raw)
    before,original_outputs,baseline_cpu=execute(raw,old_rows)
    baseline=[row['raw']for row in original_outputs]
    extension=Archive.archive_details(parts)
    final=extension['rows'][-1];tail_offset=extension['final_tail_start']-0xa000
    authoritative_tail=bytes(before.ram[7][tail_offset:])
    assert authoritative_tail==bytes([Archive.RAM7_TAIL_FILL])*len(authoritative_tail),('Tail fill differs from decoded Sunny',authoritative_tail.hex())
    after,outputs,cpu=execute(candidate,old_rows,extension,baseline)
    for chunk in program['chunks']:
        offset=chunk['physical_offset'];data=chunk['data']
        assert bytes(after.ram[chunk['physical_bank']][offset:offset+len(data)])==data,chunk['name']
    # Compare every byte of all physical WRAM banks against the original cold
    # result, allowing only admitted Zelda data, mutable cold scratch, cookie.
    expected=[bytearray(bank)for bank in before.ram]
    for row in extension['rows']:
        offset=row['address']-(0xc000 if row['bank']==4 else 0xa000)
        expected[row['bank']][offset:offset+len(row['raw'])]=row['raw']
    expected[4][0x1800:0x1c00]=after.ram[4][0x1800:0x1c00]
    expected[4][0x1ff0:0x1ff4]=Archive.COOKIE
    assert bytes(after.ram[4][0x1ff0:0x1ff4])==Archive.COOKIE
    assert all(bytes(want)==bytes(got)for want,got in zip(expected,after.ram)), 'Unexpected final WRAM difference'
    assert bytes(after.ram[7][tail_offset:])==authoritative_tail
    # The in-memory ROM overlay only changes its explicit archive/header/cookie
    # ranges. No aliases are composed here.
    allowed=set(range(PPU_ARCHIVE_START+0x1c2,PPU_ARCHIVE_START+0x1e1))
    for index,page in enumerate(Archive.PAGES):
        data=extension['payload'][index*1024:(index+1)*1024]
        allowed.update(range(Archive.CHR+page*1024,Archive.CHR+page*1024+len(data)))
    at=Archive.off(62,0xa154);constructor_cookie=raw.index(bytes.fromhex('adf2dfc90a'),at,at+289)+4
    allowed.add(constructor_cookie)
    archive_overlay=Archive.apply(raw,parts)
    changed=[i for i,(a,b)in enumerate(zip(raw,archive_overlay))if a!=b]
    assert len(raw)==len(candidate)==len(archive_overlay)and set(changed)<=allowed
    assert candidate[constructor_cookie]==Archive.COOKIE[2]
    receipt=dict(status='PASS_REAL_PPU_SUNNY_AND_ZELDA_ARCHIVE_CPU_ONLY',
                 parent_SHA256=H(raw),in_memory_candidate_SHA256=H(candidate),
                 source_bindings={str(Path(module.__file__).relative_to(ROOT)):H(Path(module.__file__).read_bytes())
                                  for module in (Archive,Zelda,Sunny,Compose)},
                 checker_SHA256=H(Path(__file__).read_bytes()),
                 original_Sunny_CPU=baseline_cpu,extended_CPU=cpu,
                 complete_original_Sunny_outputs=[dict(name=row['name'],bank=row['bank'],address=row['address'],bytes=len(row['raw']),SHA256=H(row['raw']))for row in original_outputs],
                 Zelda_rows=[dict(name=row['name'],bank=row['bank'],address=row['address'],bytes=len(row['raw']),
                                  packed_bytes=row['packed_bytes'],input_CPU=row['input_CPU'],SHA256=H(row['raw']),
                                  every_packed_byte_read=row['exact_decoder_input_bytes'])for row in outputs[8:]],
                 all_five_split_chunks_byte_exact=True,all_eight_physical_WRAM_banks_compared=True,
                 final_RAM7_matches_decoded_Sunny_outside_admitted_code=True,
                 authoritative_tail_fill=Archive.RAM7_TAIL_FILL,restored_tail_bytes=len(authoritative_tail),
                 low_WRAM0_fixed_after_return=True,
                 archive_pages=Archive.PAGES,extension_payload_bytes=len(extension['payload']),
                 extension_compressed_bytes=sum(len(row['packed'])for row in extension['rows']),
                 loader_bytes=len(extension['assembly']['images']['LOAD']),loader_capacity=256,
                 cookie=list(Archive.COOKIE),constructor_warm_cookie_byte_updated=True,
                 changed_archive_overlay_bytes=len(changed),no_ROM_file_git_Mesen_writes=True,
                 remaining=['CHR aliases and reserved-page producer proof are root-owned.',
                            'No live constructor wrapper, warm-reset/native/IRQ/playback or delivery qualification.',
                            'This checks the exact current composer including its host storage; later additional bytes need requalification.'])
    return receipt


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--expected-sha256')
    args=parser.parse_args();output=args.output.resolve()
    assert output.is_relative_to((ROOT/'build').resolve())
    import compose_zelda2_music_1213 as Compose
    composer_SHA=H(Path(Compose.__file__).read_bytes())
    raw=ROM.read_bytes();assert H(raw)==Compose.PARENT
    candidate,program,parts=Compose.build(raw)
    if args.expected_sha256:
        assert H(candidate)==args.expected_sha256.lower(),'Composed candidate SHA256 differs from requested image'
    receipt=verify(candidate,raw,parts,program)
    assert H(Path(Compose.__file__).read_bytes())==composer_SHA,'Composer changed during CPU qualification'
    receipt['exact_current_composer_bound']=True
    if args.expected_sha256:receipt['requested_candidate_SHA256']=args.expected_sha256.lower()
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(passed=True,original_rows=8,extra_rows=3,payload_bytes=receipt['extension_payload_bytes'],
                          loader_bytes=receipt['loader_bytes'],tail_fill=Archive.RAM7_TAIL_FILL,
                          restored_tail=receipt['restored_tail_bytes'],cycles=receipt['extended_CPU']['cycles'])),flush=True)


if __name__=='__main__':main()
