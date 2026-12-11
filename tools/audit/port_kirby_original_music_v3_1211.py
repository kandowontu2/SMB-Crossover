"""Inline source-page cache: V3 of the unfunded Kirby/Meta source core.

V2's generic cache call shrank code but added hot-path cycles. This version
compares the original source-page tag inline and retains each prior receipt.
"""
from functools import lru_cache
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import port_kirby_original_music_v2_1211 as V2

V1=V2.V1;ROOT=V1.ROOT;H=V1.H


@lru_cache(None)
def program():
    base=V1.program();source=base['source'];head=source[:source.index('\nKR')]
    ptr18=V1.ZP[0x18];before=f'lda (${ptr18:02x}),y'
    assert head.count(before)==5
    lines=['KHardwareA=$7408',head.replace(before,'jsr KRead18')]
    for pc,role in base['changes']:
        if role!='fixed source ROM table helper':continue
        row=base['source_heads'][pc];read=dict(row,operand=row['operand']+0x2000)
        lines += [f'KR{pc:04X}:','php','pha','lda KHardwareA',f'beq KRReady{pc:04X}',
                  'lda #0','sta KHardwareA','lda #$80','sta $5115',f'KRReady{pc:04X}:','pla','plp',
                  row['op'].lower()+' '+V1.operand(read),'rts']
    lines += ['KMapLow:','stx KMaps+2','rts','KMapHigh:','stx KMaps+3','rts',
              'KRead18:','php','lda KHardwareA','cmp KMaps+2','beq KRead18Ready',
              'lda KMaps+2','sta KHardwareA','lsr a','ora #$80','sta $5115',
              'KRead18Ready:','plp',f'lda (${ptr18:02x}),y','rts']
    for original in (0x22,0x1c):
        ptr=V1.ZP[original]
        lines += [f'KRead{original:02X}:','php',f'lda ${ptr+1:02x}','cmp #$a0',f'bcc KReadFixed{original:02X}',
            'lda KHardwareA','cmp KMaps+2',f'beq KReadDataReady{original:02X}',
            'lda KMaps+2','sta KHardwareA','lsr a','ora #$80','sta $5115',
            f'KReadDataReady{original:02X}:','plp',f'lda (${ptr:02x}),y','rts',
            f'KReadFixed{original:02X}:','ora #$20',f'sta ${ptr+1:02x}','lda KHardwareA',f'beq KReadFixedReady{original:02X}',
            'lda #0','sta KHardwareA','lda #$80','sta $5115',
            f'KReadFixedReady{original:02X}:','plp',f'lda (${ptr:02x}),y',
            'php','pha',f'lda ${ptr+1:02x}','and #$df',f'sta ${ptr+1:02x}','pla','plp','rts']
    ptr=V1.ZP[0x24]
    for mn in ('LDA','STA','ADC'):
        lines += ['KWork'+mn+':','php','pha',f'lda ${ptr+1:02x}','ora #$70',f'sta ${ptr+1:02x}',
            'pla','plp',f'{mn.lower()} (${ptr:02x}),y','php','pha',f'lda ${ptr+1:02x}',
            'and #$0f',f'sta ${ptr+1:02x}','pla','plp','rts']
    for name,target in (('Init','KFFEF'),('Play','KFF28')):
        lines += ['KCall'+name+':','php','pha','lda #$ff','sta KHardwareA','pla','plp','jmp '+target]
    p=V1.assemble('\n'.join(lines)+'\n',{'KCORE':(0xc000,4096)})
    return dict(p,source_heads=base['source_heads'],changes=base['changes'],original_read18_sites=5,
                entry_Init=p['symbols']['KCallInit'],entry_Play=p['symbols']['KCallPlay'])


def qualify(calls=1024):
    with patch.object(V2,'program',program):result=V2.qualify(calls)
    result['version']='V3 inline source-page cache'
    result['V2_generic_cache_not_selected_for_performance']=True
    result['private_A_cache']['cache_values']='00=fixed source0/1;02/04/06=source paired data page;FF=invalid'
    result['bindings'][str(Path(__file__).relative_to(ROOT)).replace('\\','/')]=H(Path(__file__).read_bytes())
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=1024);ap.add_argument('--output',type=Path)
    args=ap.parse_args();result=qualify(args.calls)
    if args.output:
        old=json.loads(args.output.read_bytes());assert old['Kirby_core_prototype']['passed']and old['Kirby_core_optimized_v2']['passed']
        old['Kirby_core_optimized_v3']=result;args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('KIRBY_V3_RESULT '+json.dumps({k:result[k]for k in ('passed','assembled_core_bytes','source_heads','trace_SHA256','ROM_files','Mesen')},separators=(',',':')),flush=True)
