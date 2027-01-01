"""Inspect hardware OAM and CHR for the actual Mini + Giant lives card."""
import coop_camera_room as prev
from coop_camera_room import H,read,QA,at,assemble

def native(image,tag,lead='MINI MARIO',name='MEGA GIANT MARIO'):
    from coop_card_native import OBSERVE,HOOK
    from coop_mini_walk import observe
    def track(text,marker):
        p='qm.lives_captured=true'
        assert text.count(p)==1
        record=OBSERVE.replace('qm.test={card,0,0,0,0,0,0}','qm.motion={card}').replace('for y=12,20','for y=0,20')
        return text.replace(p,record+p)+HOOK
    key='identity-'+tag
    observe(image,name,key,mirror=lead==name,lead=None if lead==name else lead,
            transform=track,expected_pages=[18,170,174,178,182,190,202] if name=='MEGA GIANT MARIO' else [968])
    card=read(key)['checks']['motion'][0]
    print(card['players'],card['oam'],card['chr'],card['palette'],flush=True)
