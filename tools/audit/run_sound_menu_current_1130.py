"""Current controller-only Sound Test regression with zero capture files.

Retains the established37-song physical-NMI, APU, static-pixel and IRQ checks.
The former CSV/PNG forest is replaced with one bounded in-memory receipt.
Run on the root-owned build/smb2-flag-native-1113 queue through the bounded
runner, max-files2. No ROM or emulated-state writes are made by Lua.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import check_shinobi_shared_epoch_1130 as E
import run_global_opening_lag_1129 as Current

BASE = Path('tools/audit/music_test_regression_native_v1.lua')
H = lambda raw: sha256(raw).hexdigest()

PREFIX = r'''
local done=false
local results={}
local function json(v)
 local kind=type(v)
 if kind=='nil'then return 'null'end
 if kind=='boolean'or kind=='number'then return tostring(v)end
 if kind=='string'then
  return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r'):gsub('\t','\\t')..'"'
 end
 local array,n=true,#v
 for k in pairs(v)do if type(k)~='number'or k<1 or k>n or k%1~=0 then array=false;break end end
 local out={}
 if array then for i=1,n do out[#out+1]=json(v[i])end;return '['..table.concat(out,',')..']'end
 local keys={};for k in pairs(v)do keys[#keys+1]=k end;table.sort(keys)
 for _,k in ipairs(keys)do out[#out+1]=json(k)..':'..json(v[k])end
 return '{'..table.concat(out,',')..'}'
end
local function finish(ok,why)
 if done then return end;done=true
 print('SMB_NATIVE_RECEIPT '..json({passed=ok,reason=tostring(why),ROM_SHA256=C.sha,
  scope='Controller-only37 overworld Sound Test selections, one audio tick per NMI,30 static pixel checks each. No all-track waveform or gameplay claim.',
  characters=#results,results=results,captures=0,files_written=0}))
 emu.stop(ok and 0 or 1)
end
local function guarded(fn)
 return function(...)
  if done then return end
  local ok,why=pcall(fn,...);if not ok then finish(false,why)end
 end
end
local L,B=C.labels,C.banks
'''


def controller(raw):
    bundle = E.W.Symbols.bundle()
    names = ('SoundTestHero', 'SoundTestKind', 'SoundTestPlaying', 'SoundTestCommand',
             'CrossoverMenuState', 'NonMaskableInterrupt',
             'SoundTestAudioTick', 'IrqScrollSplit', 'Squ1_NoteLenCounter',
             'Squ2_NoteLenCounter', 'Tri_NoteLenCounter', 'MusicOffset_Square1',
             'MusicOffset_Square2', 'MusicOffset_Triangle', 'MusicOffset_Noise',
             'NoteLenLookupTblOfs', 'NoteLengthTblAdder', 'MusicDataLow', 'MusicDataHigh')
    labels = {name: E.W.address(bundle, name) for name in names}
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory = bytearray(65536)
    memory[0xe000:] = raw[16+127*8192:16+128*8192]
    disassembler = Disassembler(MPU(memory=memory))
    pc = E.W.address(bundle, 'ExitNMI')
    for _ in range(24):
        length, _ = disassembler.instruction_at(pc)
        if memory[pc] == 0x40:
            labels['NonMaskableInterrupt_RTI'] = pc
            break
        pc += length
    else:
        raise AssertionError('Actual current NMI restore reaches RTI')
    banks = {name: (E.W.location(bundle, name)-16)//8192
             for name in ('SoundTestAudioTick',)}
    config = dict(sha=H(raw), labels=labels, banks=banks)
    text = BASE.read_text()
    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new, 1)
    replace("local summary=assert(io.open(OUTPUT..'playback.csv','w'))", r'''local summary={}
function summary:write(line)
 if line:sub(1,10)=='character,'then return end
 local parts={};for field in line:gmatch('[^,\n]+')do parts[#parts+1]=field end
 assert(#parts==9,'Complete aggregate playback row')
 results[#results+1]={character=parts[1],ticks=tonumber(parts[2]),nmis=tonumber(parts[3]),
  IRQ_calls=tonumber(parts[4]),visible_scroll_writes=tonumber(parts[5]),
  APU_writes=tonumber(parts[6]),max_NMI_cycles=tonumber(parts[7]),
  static_frames=tonumber(parts[8]),pixel_hash=tonumber(parts[9])}
end
function summary:close()end''')
    replace("local notes=assert(io.open(OUTPUT..'mario-notes.csv','w'))",
            'local notes={write=function()end,close=function()end}')
    replace("local function shot(name)local f=assert(io.open(OUTPUT..name..'.png','wb'));f:write(emu.takeScreenshot());f:close()end",
            'local function shot(name)end -- zero captures')
    start = text.index(" local f=assert(io.open(OUTPUT..'regression-result.json','w'))")
    end = text.index(" print('PASS sustained audio menu all37');emu.stop(0)", start)
    text = text[:start] + " finish(true,'Sustained sound menu all37')\n" + text[end:]
    text = text.replace(" print('PASS sustained audio menu all37');emu.stop(0)", '')
    text = text.replace('emu.addEventCallback(function(', 'emu.addEventCallback(guarded(function(')
    text = text.replace('emu.addMemoryCallback(function(', 'emu.addMemoryCallback(guarded(function(')
    text = text.replace('end,emu.eventType.', 'end),emu.eventType.')
    text = text.replace('end,emu.callbackType.', 'end),emu.callbackType.')
    assert 'io.' not in text and 'takeScreenshot' not in text and 'OUTPUT' not in text
    text = 'local C=' + Current.Cadence.Previous.Timing.value(config) + '\n' + PREFIX + text
    Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def native(raw, image=None, downloads=False, include_baseline=True):
    base = Current.Cadence.Previous
    timing, work = base.Timing, base.Timing.SHARED
    target, script = work/'candidate.nes', work/'controller.lua'
    assert set(work.iterdir()) == {target, script} and target.read_bytes() == raw
    guard = base.check(timing.ROM)
    assert guard['ROM_sha256'] == H(raw) and not guard['matching_patch_files']
    base.require_free_workspace(timing.R, timing.ROM, allow_interactive=True)
    launches = [('installed', raw, timing.ROM)] if include_baseline or image is None or downloads else []
    if image is not None and not downloads:
        launches.append(('trial', image, target))
    original = script.read_bytes()
    try:
        for label, payload, path in launches:
            if path == target:
                target.write_bytes(payload)
            script.write_bytes(controller(payload).encode())
            result = base.run(script, path, work/'capture', H(payload), 240,
                              long_no_capture=True)
            assert result['passed'], result['receipt']['reason']
            assert not result['images'] and result['outputs_written'] == 0
            print('SOUND MENU '+json.dumps(dict(version=label, ROM=H(payload),
                receipt_SHA256=result['receipt_SHA256'], receipt=result['receipt']),
                separators=(',', ':')), flush=True)
    finally:
        script.write_bytes(original)
        target.write_bytes(raw)
        assert set(work.iterdir()) == {target, script}
        assert target.read_bytes() == timing.ROM.read_bytes() == raw
        assert base.check(timing.ROM) == guard


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', action='store_true')
    args = parser.parse_args()
    native(Current.Cadence.Previous.Timing.ROM.read_bytes(), downloads=args.downloads)
