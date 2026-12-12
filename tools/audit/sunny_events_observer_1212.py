"""Original-player replay including its native signed tempo adjustment API."""
import sunny_native_observer_1212 as Old

N,ADDRESSES=Old.N,Old.ADDRESSES

def observer(entry,done):
    text=Old.observer().replace('(tag==5 or tag==6)','(tag==5 or tag==6 or tag==7)')
    extra='''
emu.addMemoryCallback(guarded(function()
 if not core(@ENTRY@)then return end
 assert(not sunny.pending,'OverlappingSunnyTempoAPI')
 local q=emu.convertAddress(0xa000);local tag=sr(0x74f6)
 assert(q and q.memType==emu.memType.nesWorkRam and q.address//8192==tag,'Sunny tempo score map')
 sunny.pending={kind='TempoAdd',args=sregs(),before=project(),tag=tag,mask=sr(SC.fields.GuestMixMask),
 inputs={},events={},hardware={},mode=sr(0x771),hero=sr(0x6002)}
end),emu.callbackType.exec,@ENTRY@)
emu.addMemoryCallback(guarded(function()
 if not core(@DONE@)then return end
 local row=assert(sunny.pending,'SunnyTempoReturn withoutentry')
 assert(row.kind=='TempoAdd');row.final=sregs();row.state=project()
 sunny.calls[#sunny.calls+1]=row;sunny.pending=nil
end),emu.callbackType.exec,@DONE@)
'''
    return text+extra.replace('@ENTRY@',str(entry)).replace('@DONE@',str(done))

def compare(observation):
    raw,*_=N.inputs();memory=None;calls=observation['sunny']['calls'];counts={};intents=0
    for row in calls:
        kind=row['kind'];bank={5:12,6:11,7:14}[row['tag']]
        if kind=='Init':
            memory=Old.LiveOriginal(raw);memory.regs[6]=bank;memory.regs[7]=61;memory._map_all()
        assert memory is not None
        for at in(0x2a,0x40,0x42):list.__setitem__(memory,at,row['before'][ADDRESSES.index(at)])
        assert bytes(row['before'])==N.projection(memory),('Sunny beforestate',kind)
        memory.inputs=list(row['inputs'])if isinstance(row['inputs'],list)else[];memory.events=[]
        pc=dict(Init=0xad17,PlaySong=0xadad,Update=0xae69,Stop=0xad6f,TempoAdd=0xa08e)[kind]
        a,x,y,flags,sp=row['args'];c=N.invoke(memory,pc,a,x,y,flags)
        expected=[list(v)for v in memory.events]
        actual=row['events']if isinstance(row['events'],list)else[]
        assert expected==actual,('Sunny orderedintents',kind,expected[:12],actual[:12])
        assert not memory.inputs and bytes(row['state'])==N.projection(memory),('Sunny statereplay',kind)
        final=row['final'];assert(c.a,c.x,c.y,c.p&0xcf)==(*final[:3],final[3]&0xcf),(kind,'Sunny AXYP')
        assert final[4]==sp,(kind,'Sunny publicSP')
        hardware=[[at,v|(row['mask']&8)if at==0x4015 else v]for at,v in memory.events if at>=0x4010]
        assert hardware==(row['hardware']if isinstance(row['hardware'],list)else[]),(kind,'Sunny physicalAPU')
        counts[kind]=counts.get(kind,0)+1;intents+=len(expected)
    assert calls and counts.get('Update',0)>=32
    return dict(passed=True,calls=len(calls),counts=counts,ordered_intents=intents,
        full242byte_original_state_AXYP_SP_and_ordered_intents_exact=True,
        physical_score_mapping_and_original4015reads_exact=True,tempo_add_original_CPU=0xa08e)
