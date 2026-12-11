"""Version1 source CFG branch relaxation for the joint host; frozen V4 stays literal."""
import re
import port_kirby_original_music_v4_1211 as Kirby


def transform(ks,decl,bs,extra):
    # These calls were introduced solely by the V1 relocation. Each has one
    # caller and a closed helper body with no nested calls or stack indexing.
    # Inlining removes only introduced return-address traffic.
    inlined=[];lda_dead_inputs=[]
    for original,role in Kirby.program()['changes']:
        if role!='fixed source ROM table helper':continue
        label=f'KR{original:04X}'
        match=re.search(r'\n'+label+r':\n(.*?)\nrts\n',ks,re.S)
        assert match is not None,label
        body=match.group(1)
        assert ks.count('jsr '+label+'\n')==1
        assert not re.search(r'^(jsr|rts|rti|tsx|txs)\b',body,re.M)
        assert re.findall(r'(?m)^(?:jsr|jmp|bcc|bcs|beq|bne|bmi|bpl|bvc|bvs) '+label+r'$',ks)==['jsr '+label]
        row=Kirby.program()['source_heads'][original]
        if row['op']=='LDA':
            # The input A/N/Z are killed by the exact original LDA. This
            # fixed-page cache prefix changes only A/N/Z, preserving C/V/I/D.
            assert body.startswith('php\npha\n') and '\npla\nplp\nlda ' in body
            prefix=body.split('\npla\nplp\nlda ')[0]
            assert all(line.endswith(':')or line.split()[0]in('php','pha','lda','beq','sta')for line in prefix.splitlines())
            body=body.replace('php\npha\n','',1).replace('\npla\nplp\nlda ','\nlda ',1)
            lda_dead_inputs.append(label)
        ks=ks[:match.start()]+ks[match.end()-1:]
        ks=ks.replace('jsr '+label+'\n',label+':\n'+body+'\n',1)
        inlined.append(label)
    ptr=Kirby.V1.ZP[0x18]
    before=f'''KRead18:
php
lda KHardwareA
cmp KMaps+2
beq KRead18Ready
lda KMaps+2
sta KHardwareA
lsr a
clc
adc #$e8
sta $5115
KRead18Ready:
plp
lda (${ptr:02x}),y
rts'''
    after=f'''KRead18:
lda KHardwareA
eor KMaps+2
beq KRead18Ready
php
lda KMaps+2
sta KHardwareA
lsr a
clc
adc #$e8
sta $5115
plp
KRead18Ready:
lda (${ptr:02x}),y
rts'''
    assert ks.count(before)==1
    ks=ks.replace(before,after,1)
    pattern=re.compile(r'(K[0-9A-F]{4}):\n(bcc|bcs|beq|bne|bmi|bpl|bvc|bvs) (KS[0-9A-F]{4})\njmp (K[0-9A-F]{4})\n\3:')
    inverse={'bcc':'bcs','bcs':'bcc','beq':'bne','bne':'beq','bmi':'bpl','bpl':'bmi','bvc':'bvs','bvs':'bvc'}
    changed=[];rounds=0
    while True:
        assembled=Kirby.V1.assemble(decl+ks+bs+extra,{'KCORE':(0xc000,4096),'B3CORE':(0xd000,4096),'JWRITERS':(0xe000,4096)})
        syms=assembled['symbols'];eligible=[]
        for match in pattern.finditer(ks):
            label,op,skip,target=match.groups();delta=syms[target]-(syms[label]+2)
            if -128<=delta<=127:eligible.append((match,label,op,skip,target,delta))
        if not eligible:break
        rounds+=1
        for match,label,op,skip,target,delta in reversed(eligible):
            ks=ks[:match.start()]+f'{label}:\n{inverse[op]} {target}\n{skip}:'+ks[match.end():]
            changed.append(dict(label=label,original_inverse=op,direct=inverse[op],target=target))
    assert changed and rounds<=10
    return ks,dict(version=1,branches=len(changed),bytes_saved=3*len(changed)+4*len(inlined)+4*len(lda_dead_inputs),
                   rounds=rounds,rows=changed,inlined_fixed_table_helpers=inlined,
                   removed_dead_input_A_saves_for_original_LDA=lda_dead_inputs,
                   Read18_EOR_cache_hit_preserves_CVID_and_moves_P_save_to_miss=True,
                   inline_semantics='Literal helper body; only introduced JSR/RTS removed; all source labels and operations retained')
