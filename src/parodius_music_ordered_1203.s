; Isolated original Parodius music playback component; NOT linked or routed.
; Pa23SourceByte/ResetDecoder are the host's exclusive2KiB LZ stream backend.
; Pa23WriteApu receives X=source register00..17,A=value, in original order.
; It must preserve exact timer retriggers,4015/4017 semantics and translate
; DMC descriptors to a persistent source-sample map BEFORE4015 enablebit4.
; This source makes no new RAM allocation. The existing expanded-audio state
; may be borrowed only after an explicit mutually-exclusive owner transition.
.import Pa23SourceByte,Pa23ResetDecoder,Pa23WriteApu
.import Pa23IntroBanks,Pa23IntroLo,Pa23IntroHi
.import Pa23LoopBanks,Pa23LoopLo,Pa23LoopHi
.export Pa23HeroStart,Pa23Start,Pa23Tick
.pushseg
.segment "PA23_MUSIC_CODE"

; Genuine Parodius VvVariant1/2/3 -> source request52/56/5A.
; ReturnsC0 for variant0/out-of-range, retaining the separate Gradius route.
.proc Pa23HeroStart
 cmp #1
 bcc Foreign
 cmp #4
 bcs Foreign
 sec
 sbc #1
 tax
 jsr Pa23Start
 sec
 rts
Foreign:clc
 rts
.endproc

; X is a validated component soundtrack index. Selection clobbersAXYP.
.proc Pa23Start
 stx XgAudioSelection
 lda Pa23IntroBanks,x
 sta XgAudioBank
 lda Pa23IntroLo,x
 sta XgAudioPtr
 lda Pa23IntroHi,x
 sta XgAudioPtr+1
 lda #0
 sta XgAudioDelay
 jmp Pa23ResetDecoder
.endproc

.proc Pa23Loop
 ldx XgAudioSelection
 lda Pa23LoopBanks,x
 sta XgAudioBank
 lda Pa23LoopLo,x
 sta XgAudioPtr
 lda Pa23LoopHi,x
 sta XgAudioPtr+1
 jmp Pa23ResetDecoder
.endproc

; A complete original music frame. Preserve callerAXYP/SP; every stored
; register survives, including duplicate writes and status/sample commands.
; Source compiler emits18 frame-end,19 loop,1A stop,80..FF silent1..128.
.proc Pa23Tick
 php
 pha
 txa
 pha
 tya
 pha
 lda XgAudioDelay
 beq Read
 dec XgAudioDelay
 jmp Done
Read:jsr Pa23SourceByte
 cmp #$18
 bcc Write
 beq Done
 cmp #$19
 beq Loop
 cmp #$1a
 beq Stop
 cmp #$80
 bcc Stop                 ; fail closed for an invalid stream control
 and #$7f
 sta XgAudioDelay
 jmp Done
Loop:jsr Pa23Loop
 jmp Read
Write:tax
 jsr Pa23SourceByte
 jsr Pa23WriteApu
 jmp Read
Stop:lda #$ff
 sta XgAudioDelay
 ; Host must end/mute ownership on an admitted stop. The initial component
 ; contains looping original themes, so this is a corruption fail-closed API.
Done:pla
 tay
 pla
 tax
 pla
 plp
 rts
.endproc
.popseg
