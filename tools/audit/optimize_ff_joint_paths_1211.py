"""Versioned FF-only dispatch tails; retain frozen joint owner fast paths."""


def transform(base,one):
    source=base['sources']['a']
    source=one(source,'JType:\nlda SelectedCharacter\ncmp #22\nbeq JTypeFf\ncmp #13',
        'JType:\nlda SelectedCharacter\ncmp #13')
    source=one(source,'JTypeFf:\nlda #$f4\nsec\nrts\nJTypeForeign:\nclc\nrts',
        'JTypeForeign:\ncmp #22\nbne JFfNotType\nlda #$f4\nsec\nrts\nJFfNotType:\nclc\nrts')
    source=one(source,'lda SelectedCharacter\ncmp #22\nbeq JInitFf\ncmp #13\nbne JInitSmb3',
        'lda SelectedCharacter\ncmp #13\nbne JInitSmb3')
    source=one(source,'JInitSmb3:\nlda #2','JInitSmb3:\ncmp #22\nbeq JInitFf\nlda #2')
    source=one(source,'jsr JCallBridge\nlda #0\nsta RgAudioRequest',
        'jsr JCallBridge\nJInitDone:\nlda #0\nsta RgAudioRequest')
    source=one(source,'lda #4\nsta JMode\njmp JInitCall',
        'lda #4\nsta JMode\nlda JExpectedTag\nsta XgAudioCharacter\njsr JFfCallBridge\njmp JInitDone')
    source=one(source,'lda SelectedCharacter\ncmp #22\nbeq JFfPlay\ncmp #13\nbeq JKirbyPlay',
        'lda SelectedCharacter\ncmp #13\nbeq JKirbyPlay\ncmp #22\nbeq JFfPlay')
    source=one(source,'JFfPlay:\nlda #5\nbne JPlayMode',
        'JFfPlay:\nlda #5\nsta JMode\njsr JFfCallBridge\njmp JPlayReturn')
    source=one(source,'jsr JCallBridge\ntsx\nlda GuestMixMask',
        'jsr JCallBridge\nJPlayReturn:\ntsx\nlda GuestMixMask')
    source=one(source,'cmp #22\nbeq JMenuFf\ncmp #13\nbeq JMenuKirby',
        'cmp #13\nbeq JMenuKirby')
    source=one(source,'cmp #27\nbne JNotOwner\nlda FmAlts',
        'cmp #27\nbne JMenuOther\nlda FmAlts')
    source=one(source,'JMenuFf:\n','JMenuOther:\ncmp #22\nbeq JMenuFf\njmp JNotOwner\nJMenuFf:\n')
    return source


def transport(joint_source,one,core_tag,score_tag):
    # A label adds no bytes. The entire original bridge/Finish body precedes
    # the new entry unchanged; old owners do not execute an FF mode test.
    source=one(joint_source,'sta $5116\nldx #13','sta $5116\nJFfBorrowStart:\nldx #13')
    source+=f'''
JFfCallBridge:
lda CurrentBankC
pha
lda #${core_tag:02x}
sta CurrentBankC
sta $5116
lda #${score_tag:02x}
sta $5115
jmp JFfBorrowStart
'''
    return source
