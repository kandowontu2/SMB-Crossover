"""Read-only current cold bootstrap phase costs; one existing aggregate."""
from pathlib import Path
from hashlib import sha256
import argparse,json,struct
import check_zelda2_archive_1213 as B

ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda b:sha256(b).hexdigest()

def profile(raw,return_bus=False):
    archive=raw[1048592+743*1024:1048592+756*1024]
    m=B.Bus(raw,archive);c=B.NesMPU(memory=m,pc=0xd900)
    c.sp=0xd7;c.stPushWord(0x7aff)
    active=None;rows=[];previous=0;previous_reads=0;transfer_cycles=0;decode_cycles=0
    for steps in range(8000000):
        if active and c.pc==active['return_PC'] and c.sp==active['return_SP']:
            active['decode_cycles']=c.processorCycles-active.pop('start')
            active['decode_PPU_reads']=m.ppu_reads-active.pop('reads')
            active['result_AXYP_SP']=[c.a,c.x,c.y,c.p,c.sp]
            active['decoder_pointers_remaining']=[m[at]for at in(0xd8ac,0xd8ad,0xd8cb,0xd8cc,0xd8e7,0xd8e8)]
            bank=active['destination_bank'];at=active['destination_offset'];size=active['raw_bytes']
            active['output_SHA256']=H(bytes(m.ram[bank][at:at+size]))
            rows.append(active);decode_cycles+=active['decode_cycles'];active=None
            previous=c.processorCycles;previous_reads=m.ppu_reads
        if c.pc==0x7b00:break
        if c.pc==0xd800:
            assert active is None
            size=m[0xd8e7]|m[0xd8e8]<<8;dest=m[0xd8cb]|m[0xd8cc]<<8
            bank,offset=m.physical(dest)
            sp=c.sp;ret=(m[0x100+((sp+1)&255)]|m[0x100+((sp+2)&255)]<<8)+1
            active=dict(index=len(rows),raw_bytes=size,destination_CPU=dest,
                destination_bank=bank,destination_offset=offset,
                input_CPU=m[0xd8ac]|m[0xd8ad]<<8,
                return_PC=ret,return_SP=(sp+2)&255,start=c.processorCycles,reads=m.ppu_reads,
                preceding_stage_cycles=c.processorCycles-previous,
                preceding_stage_PPU_reads=m.ppu_reads-previous_reads)
            transfer_cycles+=active['preceding_stage_cycles']
        m.cpu_pc=c.pc
        assert m[c.pc],hex(c.pc)
        c.step()
    else:raise AssertionError(('boot bound',hex(c.pc)))
    assert not active and c.sp==0xd7 and m.low==0 and m.a==0xbe and len(rows)==11
    assert bytes(m.ram[4][0x1ff0:0x1ff4])==bytes((83,89,11,3))
    result=dict(passed=True,parent_SHA256=H(raw),cycles=c.processorCycles,steps=steps,
        decoder_cycles=decode_cycles,transfer_and_setup_cycles=transfer_cycles,
        final_cleanup_cycles=c.processorCycles-previous,PPUDATA_reads=m.ppu_reads,
        rows=rows,first_five_RAM4_cycles=sum(r['preceding_stage_cycles']+r['decode_cycles']for r in rows[:5]),
        three_Sunny_score_cycles=sum(r['preceding_stage_cycles']+r['decode_cycles']for r in rows[5:8]),
        Zelda_extension_cycles=sum(r['preceding_stage_cycles']+r['decode_cycles']for r in rows[8:]),
        scope='Actual current D900 boot instructions and actual physical CHR/WRAM mapping. Stage cost includes input transfer and descriptor/setup overhead. CPU decoder cost excludes staging. No hardware timing or ROM mutation.')
    return (result,m)if return_bus else result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    q=profile(ROM.read_bytes());q['source_SHA256']=H(Path(__file__).read_bytes())
    p=a.output/'receipt.json';allq=json.loads(p.read_bytes());allq['current_boot_phases_1214']=q
    p.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    print(json.dumps(q,separators=(',',':')),flush=True)
if __name__=='__main__':main()
