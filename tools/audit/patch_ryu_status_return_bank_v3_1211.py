"""Return-bank V2 plus Ryu-only canonical music/AvFX late-play ordering.

RemainingAudioTick advances once. Its existing music image is restored before
the deferred original NSF Play, then saved again before the current effect's
voices are reapplied. No extra RAM, score data or source-driver modification.
"""
import patch_ryu_status_return_bank_v2_1211 as Return

H,ROOT,off=Return.H,Return.ROOT,Return.off
WAVE=0xbe90
WAVE_BEFORE=bytes.fromhex('f8d7ff00295b0a6908f564030010093a6c21e2f6fb28d150f7070200f658c028093d0000f802f7200110f1f70f0a0bf908410c4f0b9d5db7784020bc23ff47207c10b521010911b0')
WAVE_AFTER=bytes.fromhex('ada87ff00ba20fbdac7f9d8272ca10f7a9078d8073a9b720fffdada87ff022a20fbd82729dac7fca10f7a20f8a4a4aa8b9d4be2da87ff006bdbc7f9d8272ca10eb4cb7bd01020408')


def funding():
    result=Return.funding();q=__import__('json').loads(Return.FUNDING.read_bytes())
    a,z=off(102,WAVE),off(102,WAVE)+len(WAVE_AFTER);host=q['packing']['host_proposal']['file_half_open']
    assert host[0]<=a<z<=host[1]
    assert all(z<=row['new_span'][0]or row['new_span'][1]<=a for row in q['packing']['placements'])
    return dict(result,late_play_helper_span=[a,z],late_play_entry=0xbe13,existing_AvAudioMusic_reused=True,
        effect_decode_or_pointer_advance_added=False)


def plan():
    funding();rows=[*Return.plan(),dict(bank=102,PC=0xbe13,offset=off(102,0xbe13),before=bytes.fromhex('a9078d'),after=bytes.fromhex('4c90be')),
        dict(bank=102,PC=WAVE,offset=off(102,WAVE),before=WAVE_BEFORE,after=WAVE_AFTER)]
    rows.sort(key=lambda row:row['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return tuple(rows)


def apply(image):
    image=bytes(image);out=bytearray(image);assert image[:4]==b'NES\x1a'and image[4]==64
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['before'])]==row['before'],('Ryu status/AvFX preimage',row['bank'],hex(row['PC']))
        out[at:at+len(row['after'])]=row['after']
    return bytes(out)


def inverse(image):
    image=bytes(image);out=bytearray(image)
    for row in plan():
        at=row['offset'];assert image[at:at+len(row['after'])]==row['after'];out[at:at+len(row['before'])]=row['before']
    restored=bytes(out);assert apply(restored)==image;return restored


def instructions():
    table={0xad:('LDA','abs',3),0xf0:('BEQ','rel',2),0xa2:('LDX','imm',2),0xbd:('LDA','abx',3),
        0x9d:('STA','abx',3),0xca:('DEX','imp',1),0x10:('BPL','rel',2),0xa9:('LDA','imm',2),
        0x8d:('STA','abs',3),0x20:('JSR','abs',3),0x8a:('TXA','imp',1),0x4a:('LSR','acc',1),
        0xa8:('TAY','imp',1),0xb9:('LDA','aby',3),0x2d:('AND','abs',3),0x4c:('JMP','abs',3)}
    rows=Return.instructions();at=0
    while at<len(WAVE_AFTER)-4:
        op,mode,size=table[WAVE_AFTER[at]];value=int.from_bytes(WAVE_AFTER[at+1:at+size],'little')if size>1 else None
        if mode=='rel':value=WAVE+at+2+(value if value<128 else value-256)
        rows.append(dict(bank=102,PC=WAVE+at,op=op,mode=mode,operand=value));at+=size
    return rows
