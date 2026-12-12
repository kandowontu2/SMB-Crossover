"""Real MMC5 cold load of compressed scores, then original Sunny API replay."""
from pathlib import Path
from unittest.mock import patch
import json
import run_sunny_ram_player_1212 as Raw
import study_sunny_code_bootstrap_1212 as Boot

ROOT,H=Raw.B.ROOT,Raw.H
OUT=ROOT/'build/sunny-compressed-ram-player-1212/receipt.json'
ORIGINAL_CONSTRUCT=Raw.construct
ORIGINAL_CONTROLLER=Raw.controller


def construct(raw,p,source,bank,index):
    decoder,s=Boot.build_decoder_image();decoder=bytearray(decoder)
    def word(pc,value):decoder[pc-0xd800:pc-0xd800+2]=value.to_bytes(2,'little')
    word(s['PpLdLoad']+1,0xc43d);word(s['PpLdStore']+1,0xa000);word(s['PpLdRemain'],8192)
    packed=Boot.codec.encode(Boot.codec.prg_bank(source,bank));assert len(packed)<=4035
    more={'SY_DECODER':bytes(decoder),'SY_INPUT_FIRST':packed[:2243],'SY_INPUT_SECOND':packed[2243:]}
    slots={'SY_DECODER':(0xd800,249),'SY_INPUT_FIRST':(0xc43d,2243),'SY_INPUT_SECOND':(0xd900,1792)}
    extended=dict(p,images=dict(p['images'],**more),slots=dict(p['slots'],**slots))
    image,a=ORIGINAL_CONSTRUCT(raw,extended,source,bank,index);image=bytearray(image)
    load=a['symbols']['Load8K'];fields=a['symbols']['Fields']
    copies=[r['pc']for r in a['instructions']if r['op']=='JSR'and r.get('operand')==load]
    setfields=[r['pc']for r in a['instructions']if r['op']=='JSR'and r.get('operand')==fields]
    assert len(copies)==2 and len(setfields)==4
    off=lambda pc:16+127*8192+pc-0xe000
    assert image[off(copies[1]):off(copies[1])+3]==b'\x20'+load.to_bytes(2,'little')
    image[off(copies[1]):off(copies[1])+3]=b'\xea'*3
    extra=0xe000+len(a['images']['DIAG'])
    image[off(extra):off(extra)+6]=b'\x20\x00\xd8\x4c'+fields.to_bytes(2,'little')
    image[off(setfields[0]):off(setfields[0])+3]=b'\x20'+extra.to_bytes(2,'little')
    # There is no uncompressed score in this diagnostic cartridge.
    chrstart=1048592+748*1024
    image[chrstart:chrstart+8192]=bytes(8192)
    return bytes(image),a


def controller(pin,p,a):
    text=ORIGINAL_CONTROLLER(pin,p,a)
    extra='''
local packedCalls=0
local ppuReads=0
emu.addMemoryCallback(function()packedCalls=packedCalls+1 end,emu.callbackType.exec,0xd800)
emu.addMemoryCallback(function()ppuReads=ppuReads+1 end,emu.callbackType.read,0x2007)
'''
    assert text.count('local calls={}\n')==1
    text=text.replace('local calls={}\n',extra+'\nlocal calls={}\n',1)
    assert text.count('calls=calls,script_RAM_writes=0')==1
    text=text.replace('calls=calls,script_RAM_writes=0',
        'packed={decoder_calls=packedCalls,PPUDATA_reads=ppuReads},calls=calls,script_RAM_writes=0',1)
    return text


def compare(obs,source,bank,index):
    assert obs['packed']=={'decoder_calls':1,'PPUDATA_reads':8200},obs['packed']
    return ORIGINAL_COMPARE(obs,source,bank,index)


ORIGINAL_COMPARE=Raw.compare


def main():
    with patch.multiple(Raw,OUT=OUT,construct=construct,controller=controller,compare=compare):Raw.main()
    q=json.loads(OUT.read_bytes());assert q['passed']
    q.update(source_SHA256=H(Path(__file__).read_bytes()),raw_harness_SHA256=H(Path(Raw.__file__).read_bytes()),
        decoder_helper_SHA256=H(Path(Boot.__file__).read_bytes()),score_cold_loaded_bytes=0,
        packed_decoder_calls_per_cue=1,PPUDATA_reads_per_cue=8200,uncompressed_score_present_in_ROM=False,
        scope='Private reset-only ROM; actualPPUDATA cold-copy packed component+score intoRAM4, CPU-decode intoRAM5, then14cues×67originalAPI comparisons. No game host, complete common archive, CHR allocation, IRQ or lifecycle admission.')
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
