"""Five area themes for each wrestler in the existing private 8 KiB image."""
from functools import lru_cache
import audit_wrestler_music_1212 as Audit
import check_shared_wwf_readmapped_extent_1203 as Extent
import compose_wwf_packet_1212 as Packet

H,ROM,ROOT=Audit.H,Audit.ROM,Audit.ROOT
NAMES,THEMES,ROLES=Audit.ORDER,Audit.THEMES,Audit.AREAS
TRACKS=tuple(tuple(THEMES[(i+j)%6]for j in range(5))for i in range(6))
PARENT='fea5fdd8ef33c03c50d0ddc17308f8005bd58ec3945c78688ed479b84b0d3feb'
SLOTS={'PICK':(0xa077,32),'ENTRY':(0xbfb1,65)}
DATA=1048592+637*1024
SYMS=('WfAudioScratch','WfState','CurrentBankC','GamePauseStatus','GuestNativeEnable',
      'WfAudioSavedP','WfAudio_E249','WfAudio_E22E','WfAudio_E4DE','AreaMusicQueue','WfAudioFinishC')

# Zero at WfPick means all four music channels finished. Recover the
# previous request, defaulting to ground if the image was freshly loaded.
SOURCE='''
.segment "PICK"
WfPick:
 bne WfRequested
 lda WfAudioScratch
 bne WfRestart
WfRequested:
 ldx WfState+$2b
WfRotate:
 lsr a
 beq WfFound
 inx
 cpx #6
 bcc WfRotate
 ldx #0
 beq WfRotate
WfFound:
 lda OriginalThemes,x
 sta WfAudioScratch
WfRestart:
 sta WfAudioScratch+1
 rts
.segment "ENTRY"
WfAudioNativeEntry:
 lda WfAudioSavedP
 pha
 plp
 lda GamePauseStatus
 lsr a
 bcs WfReturn
 lda WfAudioScratch+3
 bne WfReady
 jsr WfAudio_E22E
 lda #15
 sta GuestNativeEnable
WfReady:
 lda AreaMusicQueue
 and #$1f
 bne WfStart
 lda WfState+$500
 ora WfState+$504
 ora WfState+$508
 ora WfState+$50c
 bne WfTick
WfStart:
 jsr WfPick
 jsr WfAudio_E249
WfTick:
 jsr WfAudio_E4DE
WfReturn:
 lda #3
 sta CurrentBankC
 sta $5116
 jmp WfAudioFinishC
'''


@lru_cache(None)
def program():
    w=Extent.Imported.P.W
    bundle=w.Symbols.bundle()
    symbols={k:w.address(bundle,k)for k in SYMS}
    symbols['OriginalThemes']=0xbff2
    defs='\n'.join('%s=$%04x'%(k,v)for k,v in symbols.items())
    build=Extent.Imported.Asm.assemble
    p=build(defs+'\n'+SOURCE,SLOTS)
    assert p['symbols']['WfAudioNativeEntry']==w.address(bundle,'WfAudioNativeEntry')==0xbfb1
    assert p['symbols']['WfPick']==w.address(bundle,'WfAudio_E297')==0xa077
    assert symbols['WfAudioScratch']==0xbfa7 and symbols['WfState']==0xc000
    # Assemble the original entry. Recover the four wrapper preimages
    # from the supplied source with the original scratch/RAM relocations.
    support=(ROOT/'tools/reference/wwf_roster_native_support_v1.s').read_text()
    original=support.split('.segment "WF_A1_INACTIVE"')[1].split('OriginalThemes:.byte')[0]
    old=build(defs+'\n.segment "ENTRY"\n'+original,{'ENTRY':SLOTS['ENTRY']})['images']['ENTRY']
    wrapper=Audit.Source.raw()[65536+0x6297:65536+0x62b6]
    assert len(wrapper)==31
    for x,y in [('a506','adadbf'),('0005','00c5'),('6305','63c5'),('4c99e2','4c79a0')]:
        wrapper=wrapper.replace(bytes.fromhex(x),bytes.fromhex(y))
    prior=dict(ENTRY=bytes(old),PICK=wrapper)
    rows=[]
    for key,(pc,cap)in SLOTS.items():
        blob=bytes(p['images'][key])
        assert len(blob)==cap==len(prior[key]),(key,len(blob),cap,len(prior[key]))
        rows.append((pc,prior[key],blob))
    return dict(p,rows=tuple(rows),source=SOURCE)


@lru_cache(None)
def compose(raw):
    assert H(raw)==PARENT==Packet.PARENT and DATA==Packet.A1_START
    image=Packet.compose(raw,program()['rows'])
    assert image[:16]==raw[:16] and len(image)==len(raw)==2097168
    for pc,before,after in program()['rows']:
        a=DATA+pc-0xa000
        assert raw[a:a+len(before)]==before and image[a:a+len(after)]==after
    assert image[DATA+0x1ff2:DATA+0x2000]==raw[DATA+0x1ff2:DATA+0x2000]
    return image


def inverse(image):
    raw=Packet.inverse(image,program()['rows'])
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


if __name__=='__main__':
    p=program()
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    print('WWF',H(image))
    for pc,x,y in p['rows']:
        a=DATA+pc-0xa000
        assert raw[a:a+len(x)]==x,(hex(pc),x.hex(),raw[a:a+len(x)].hex())
        print(hex(pc),len(y),H(y))
