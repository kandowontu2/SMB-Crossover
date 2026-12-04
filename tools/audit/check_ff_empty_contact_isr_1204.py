"""Actual FF contact cuts; individual NMI may update native audio queues.

All0100..017A bytes remain literal at paired callback/Main endpoints. Only
the33SFC bytes and true live frame must be unchanged by one vector itself.
"""
from unittest.mock import patch
import check_ff_empty_contact_safety_1204 as S

T=S.T


def vector(c,kind,pending):
    before=T.regs(c);end=c.pc,c.sp;m=c.memory
    if kind=='irq':
        list.__setitem__(m,0x5204,pending)
        if c.p&4:return None
    smc=T.peek(m,0x15a,0x17b);live=T.peek(m,0x101+c.sp,0x200)
    maps=tuple(m.rawtags);shadow=T.peek(m,0x140,0x15a);flags=T.peek(m,0x10,0x16)
    begin=len(m.joint_io_writes);getattr(c,kind)();T.execute(c,end)
    assert T.regs(c)==before,('Individual full RTI',kind,before,T.regs(c))
    assert T.peek(m,0x15a,0x17b)==smc,('All33 SMC',kind)
    assert T.peek(m,0x101+c.sp,0x200)==live,('Individual true live stack',kind)
    assert tuple(m.rawtags)==maps and T.peek(m,0x140,0x15a)==shadow,('All mapper/shadows',kind)
    assert T.peek(m,0x10,0x16)==flags,('Enemy flags stable during vector',kind)
    return m.joint_io_writes[begin:]


if __name__=='__main__':
    with patch.object(S,'vector',vector):S.main()
