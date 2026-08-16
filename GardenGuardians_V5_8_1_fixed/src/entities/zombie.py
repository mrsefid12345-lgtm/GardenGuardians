import pygame, math
from src.systems.colors import rgb
class Zombie:
    def __init__(self,g,key,row):
        self.g=g;self.key=key;self.d=g.zombies[key];self.row=row
        self.x=g.W-55;self.y=g.grid_y+row*g.cell_h+g.cell_h//2
        mult=getattr(g,"difficulty_mult",{"Easy":.78,"Normal":1.0,"Hard":1.22,"Nightmare":1.45}).get(g.difficulty,1.0)
        self.hp=self.d["hp"]*(1+g.wave*.025)*mult;self.maxhp=self.hp;self.cool=0;self.phase=0;self.slow_timer=0
    def update(self,dt):
        self.phase+=dt;self.cool=max(0,self.cool-dt);self.slow_timer=max(0,self.slow_timer-dt)
        target=None
        for p in self.g.plants_on:
            if p.row==self.row and p.x<self.x+55 and abs(p.x-self.x)<70: target=p;break
        if target:
            if self.cool<=0:
                target.hp-=self.d["damage"];self.cool=.75;self.g.fx.burst(target.x,target.y,(235,80,80),5)
        else:
            frost_mult=0.78 if (self.g.ability and self.g.ability[0]=="frost") else 1.0
            slow_mult=0.5 if self.slow_timer>0 else 1.0
            self.x-=self.d["speed"]*dt*self.g.speed_mult*frost_mult*slow_mult*(1.0 if self.d["kind"]!="runner" else 1.08)
    def draw(self,s):
        from src.systems import textures
        bob=int(math.sin(self.phase*4)*2);x=int(self.x);y=int(self.y+bob)
        tex=textures.get("zombies",self.key)
        pygame.draw.ellipse(s,(25,25,30),(x-24,y-32,48,62))
        if tex:
            th=88;scale=th/tex.get_height();tw=int(tex.get_width()*scale)
            img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
            s.blit(img,(x-tw//2,y-38-th//2))
        else:
            c=rgb(self.d.get("color"))
            pygame.draw.circle(s,c,(x,y-36),27)
            pygame.draw.circle(s,(240,240,220),(x-9,y-40),6);pygame.draw.circle(s,(240,240,220),(x+9,y-40),6)
            pygame.draw.circle(s,(30,30,30),(x-9,y-40),2);pygame.draw.circle(s,(30,30,30),(x+9,y-40),2)
        pygame.draw.rect(s,(35,35,35),(x-27,y-71,54,6),border_radius=3)
        pygame.draw.rect(s,(90,220,90),(x-27,y-71,int(54*self.hp/self.maxhp),6),border_radius=3)
