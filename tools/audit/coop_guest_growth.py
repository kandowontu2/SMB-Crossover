"""Controller tests of P2 item progression with a small P1 in 1-1."""
from coop_giant_native_sweep import H,read,QA,CHILD

def adjacent(image):
    seed=bytes.fromhex('502107814724570063017701c971')
    assert image.count(seed)==1
    return image.replace(seed,seed[:11]+bytes(1)+seed[12:])

def observe(image,hero,tag):
    from coop_mini_walk import observe as play
    from coop_natural import route
    def track(text,marker):
        text=route(text).replace('#audio.frames<=700','#audio.frames<=1300').replace('>=750','>=925')
        text=text.replace('if update==90 then qm.jump','if update==415 then qm.jump')
        text=text.replace('if update==180 then qm.landing','if update==380 then qm.landing')
        text=text.replace('n>=435 and n<595 and x<421','n>=435 and n<565 and x<417 or n>=668 and n<740 and x<406')
        text=text.replace('n>=595 and x>415','(n>=565 and n<644 or n>=740) and x>368')
        text=text.replace('n>=650 and n<670','n>=644 and n<665 or n>=723 and n<752')
        text=text.replace('right=n>106','b=n==61 or n==575 or n==824 or n==830,right=n>106')
        return text.replace(marker,marker+"""
   qm.motion=qm.motion or {}
   local x=r(0x5d9d)+r(0x71f)+256*r(0x71d)
   local item,ix,iy,state=-1,0,0,0
   for k=0,5 do
    if r(16+k)==1 and r(23+k)==46 then
     item,ix,iy,state=r(52+k),r(118+k)+256*r(93+k),r(190+k),r(31+k)
    end
   end
   local a,b=r(0x5dac),r(0x5dad)
   local tier=r(0x5daa)
   local key=table.concat({tier,r(0x75b),a,b,item,r(0x445),r(0x447),r(0x766)},'/')
   if update%20==0 or key~=qm.lastKey or (r(0xdd)&64)~=0 then
    table.insert(qm.motion,{update,x,r(0x5d9e),tier,r(0x75b),item,ix,iy,state,r(0x445),r(0x447),r(0x766),a,b,r(0xdd)})
    qm.lastKey=key
   end
""")
    name='MINI MARIO' if hero=='mini' else 'KAMIKAZE MARIO'
    key='progress-'+hero+'-'+tag
    play(image,name,key,mirror=False,transform=track,expected_pages=[968 if hero=='mini' else 698])
    print([t[:6]+t[12:] for t in read(key)['checks']['motion'] if t[0]>635],flush=True)
