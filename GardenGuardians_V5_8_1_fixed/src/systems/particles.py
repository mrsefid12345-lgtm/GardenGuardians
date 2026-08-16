import pygame, random, math
class ParticleSystem:
    def __init__(self): self.items=[]
    def burst(self,x,y,color,n=18):
        for _ in range(n):
            a=random.random()*math.tau; sp=random.uniform(40,230)
            self.items.append([x,y,math.cos(a)*sp,math.sin(a)*sp,random.uniform(.35,.8),color])
    def update(self,dt):
        for p in self.items:
            p[0]+=p[2]*dt;p[1]+=p[3]*dt;p[3]+=180*dt;p[4]-=dt
        self.items=[p for p in self.items if p[4]>0]
    def draw(self,s):
        for x,y,_,_,life,c in self.items:
            r=max(1,int(5*life));pygame.draw.circle(s,c,(int(x),int(y)),r)
