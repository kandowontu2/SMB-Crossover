"""Read-only Mesen observer and original Sunny replay for the live RAM player."""
import json
import component_sunny_native_1212 as N
import check_sunny_cold_public_1212 as Public

ADDRESSES=(*range(0x100,0x1c8),*range(0x300,0x31f),*N.ZP,*N.SCRATCH)


def observer():
    p=Public.component();a=N.Mixer.Joint.Kirby.V1.assemble(p['loan_source'],{'SY_PUBLIC':(0xd780,0xc0)})
    returns=[r['pc']for r in a['instructions']if r['op']=='RTS'];assert len(returns)==1
    physical=[Public.IMAGE+list(N.ZP).index(at)if at in N.ZP else N.private(at)for at in ADDRESSES]
    targets={pc:kind for kind,pc in p['APIs'].items()}
    cfg=dict(public=p['public'],done=returns[0],projection=physical,targets=targets,fields=p['fields'])
    # Use the same Lua value encoder as the native controller family.
    from run_parodius_openings_1212 import B
    text=r'''
local SC=@@CFG@@
local function sr(a)return emu.read(a,emu.memType.nesDebug)end
local function core(pc)
 local q=emu.convertAddress(pc)
 return q and q.memType==emu.memType.nesWorkRam and q.address//8192==4
end
local function sregs()
 local s=emu.getState()
 return {s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps'],s['cpu.sp']}
end
local function project()
 local values={}
 for _,at in ipairs(SC.projection)do values[#values+1]=sr(at)end
 return values
end
emu.addMemoryCallback(guarded(function()
 if not core(SC.public)then return end
 assert(not sunny.pending,'OverlappingSunnyAPI')
 local target=sr(0x7501)+256*sr(0x7502)
 local kind=assert(SC.targets[target],'UnregisteredSunnyAPI')
 local mapped=emu.convertAddress(0xa000)
 local tag=sr(0x74f6)
 assert(mapped and mapped.memType==emu.memType.nesWorkRam and mapped.address//8192==tag and(tag==5 or tag==6),'Sunny score mapping before API read')
 sunny.pending={kind=kind,args=sregs(),before=project(),tag=tag,mask=sr(SC.fields.GuestMixMask),
  inputs={},events={},hardware={},mode=sr(0x771),hero=sr(0x6002)}
end),emu.callbackType.exec,SC.public)
emu.addMemoryCallback(guarded(function()
 if not core(SC.done)then return end
 local row=assert(sunny.pending,'Sunny return withoutentry')
 row.final=sregs();row.state=project()
 sunny.calls[#sunny.calls+1]=row;sunny.pending=nil
 assert(#sunny.calls<=7000,'Sunny API receipt bound')
end),emu.callbackType.exec,SC.done)
emu.addMemoryCallback(guarded(function(at,value)
 if sunny.pending then sunny.pending.inputs[#sunny.pending.inputs+1]=value end
end),emu.callbackType.read,0x4015)
emu.addMemoryCallback(guarded(function(at,value)
 if sunny.pending then sunny.pending.events[#sunny.pending.events+1]={at-SC.fields.GuestNativeApu+0x4000,value}end
end),emu.callbackType.write,SC.fields.GuestNativeApu,SC.fields.GuestNativeApu+15)
emu.addMemoryCallback(guarded(function(at,value)
 if sunny.pending then sunny.pending.events[#sunny.pending.events+1]={0x4015,value}end
end),emu.callbackType.write,SC.fields.GuestNativeEnable)
emu.addMemoryCallback(guarded(function(at,value)
 local row=sunny.pending;if not row then return end
 row.hardware[#row.hardware+1]={at,value}
 if at~=0x4015 then row.events[#row.events+1]={at,value}end
end),emu.callbackType.write,0x4010,0x4017)
'''
    return text.replace('@@CFG@@',B.O.G.Current.Cadence.Previous.Timing.value(cfg))


def decorate(text):
    for before,after in(('local function finish(ok,why)','local sunny={calls={},pending=nil}\nlocal function finish(ok,why)'),
        ('audio=audio,phases=phases,','sunny=sunny,audio=audio,phases=phases,'),
        ('local function frames(n)',observer()+'\nlocal function frames(n)')):
        assert text.count(before)==1;text=text.replace(before,after,1)
    return text


class LiveOriginal(N.Original):
    def __getitem__(self,at):
        if isinstance(at,int)and at==0x4015:
            assert self.inputs,'Original unexpected4015read'
            return self.inputs.pop(0)
        return super().__getitem__(at)


def compare(observation):
    raw,*_=N.inputs();memory=None;calls=observation['sunny']['calls'];counts={};intents=0
    for row in calls:
        kind=row['kind'];bank=12 if row['tag']==5 else 11
        if kind=='Init':
            memory=LiveOriginal(raw);memory.regs[6]=bank;memory.regs[7]=61;memory._map_all()
        assert memory is not None,('Sunny call withoutinit',kind)
        for at in(0x2a,0x40,0x42):list.__setitem__(memory,at,row['before'][ADDRESSES.index(at)])
        assert bytes(row['before'])==N.projection(memory),('Sunny beforestate',kind)
        memory.inputs=list(row['inputs'])if isinstance(row['inputs'],list)else[]
        memory.events=[]
        pc=dict(Init=0xad17,PlaySong=0xadad,Update=0xae69,Stop=0xad6f)[kind]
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
    assert calls and counts.get('Update',0)>=32,counts
    return dict(passed=True,calls=len(calls),counts=counts,ordered_intents=intents,
        full242byte_original_state_AXYP_SP_and_ordered_intents_exact=True,
        physical_score_mapping_and_original4015reads_exact=True)
