import pygame
from src.systems.colors import rgb
from src.systems import textures
class Card:
    def __init__(self,key,d):
        self.key=key;self.d=d;self.hover=False
    def draw(self,s,x,y,w=178,h=225,selected=False,disabled=False,cooldown=0.0):
        r=pygame.Rect(x,y,w,h); self.hover=r.collidepoint(pygame.mouse.get_pos())
        scale=1.05 if self.hover else 1
        if scale!=1:
            cx,cy=r.center;w=int(w*scale);h=int(h*scale);r=pygame.Rect(0,0,w,h);r.center=(cx,cy)
        bg=(28,38,34) if not disabled else (35,35,35)
        pygame.draw.rect(s,bg,r,border_radius=18)
        rarity=self.d.get("rarity","Common")
        rc={"Common":(130,150,135),"Rare":(70,160,245),"Epic":(185,85,240),"Legendary":(255,190,55),"Mythic":(235,55,55)}.get(rarity,(130,150,135))
        pygame.draw.rect(s,rc,r,5 if selected or self.hover else 3,border_radius=18)
        art=pygame.Rect(r.x+12,r.y+12,r.w-24,100)
        pygame.draw.rect(s,(18,26,24),art,border_radius=14)
        parents=self.d.get("parents")
        tex=textures.get_fusion_plant(self.key,*parents) if parents else textures.get("plants",self.key)
        if tex:
            th=art.h-10;scale2=th/tex.get_height();tw=int(tex.get_width()*scale2)
            img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
            s.blit(img,(art.centerx-tw//2,art.centery-th//2))
        else:
            c=rgb(self.d.get("color"));pygame.draw.circle(s,c,art.center,34)
            pygame.draw.circle(s,(245,245,235),(art.centerx-11,art.centery-8),6)
            pygame.draw.circle(s,(245,245,235),(art.centerx+11,art.centery-8),6)
            pygame.draw.circle(s,(30,35,30),(art.centerx-11,art.centery-8),3);pygame.draw.circle(s,(30,35,30),(art.centerx+11,art.centery-8),3)
        font=pygame.font.SysFont("arial",13,bold=True);small=pygame.font.SysFont("arial",10)
        s.blit(font.render(self.d["name"][:18],True,(245,245,235)),(r.x+10,r.y+116))
        kind=self.d.get("type","").split("+")[0].upper()
        s.blit(small.render(f"{rarity.upper()} · {kind}",True,rc),(r.x+10,r.y+136))
        atk=self.d.get("rate")
        atk_txt=f"  ⚔ {atk:.1f}s" if atk else ""
        s.blit(small.render(f'☀ {self.d["cost"]}  ⏱ {self.d["cooldown"]:.0f}s{atk_txt}',True,(255,220,80)),(r.x+10,r.y+152))
        desc=self.d.get("ability","")
        s.blit(small.render(desc[:25],True,(190,205,195)),(r.x+10,r.y+169))
        if disabled: pygame.draw.rect(s,(0,0,0,120),r,border_radius=18)
        full=max(0.1,float(self.d.get("cooldown",1)))
        if cooldown>0:
            ratio=max(0.0,min(1.0,cooldown/full))
            oh=int(r.h*ratio)
            ov=pygame.Surface((r.w,oh),pygame.SRCALPHA); ov.fill((0,0,0,165))
            s.blit(ov,(r.x,r.y+(r.h-oh)))
            cd_font=pygame.font.SysFont("arial",26,bold=True)
            label=cd_font.render(f"{cooldown:.1f}",True,(255,235,180))
            s.blit(label,(r.centerx-label.get_width()//2,r.centery-label.get_height()//2))
