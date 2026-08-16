import pygame, math
from src.systems.colors import rgb
class Plant:
    def __init__(self,g,key,row,col):
        self.g=g;self.key=key;self.d=g.plants[key];self.row=row;self.col=col
        self.x=g.grid_x+col*g.cell_w+g.cell_w//2;self.y=g.grid_y+row*g.cell_h+g.cell_h//2
        self.hp=self.d.get("hp",200);self.maxhp=self.hp;self.cool=0;self.phase=0
        self.armed=False  # bombs wait one short beat after placement before they can trigger
    def cd_mult(self):
        return 0.82 if (self.g.ability and self.g.ability[0]=="rapid") else 1.0
    def _find_target(self):
        for z in self.g.zombies_on:
            if z.row==self.row and z.x>self.x:
                return z
        return None
    def update(self,dt):
        self.cool=max(0,self.cool-dt);self.phase+=dt
        types=self.d["type"].split("+") if "+" in self.d["type"] else [self.d["type"]]  # hybrid Fusion plants store "typeA+typeB"
        types=list(dict.fromkeys(types))  # same-type fusions (e.g. bomb+bomb) run that behavior once, not twice
        for t in types:
            self.run_behavior(t,dt)
    def run_behavior(self,t,dt):
        if t=="producer" and self.cool<=0:
            amt=self.d.get("sun_amount",25)
            if self.g.ability and self.g.ability[0]=="solar":amt*=1.35
            self.g.spawn_sun(self.x,self.y,amt)
            self.cool=self.d.get("sun_rate",5)*self.cd_mult()
        elif t in ("shooter","frost","double") and self.cool<=0:
            target=self._find_target()
            if target:
                if not getattr(self,"_acquired",False):
                    self._acquired=True;self.cool=0.3          # brief "spotting" delay before the first shot, not instant spam
                else:
                    self.g.shoot(self);self.cool=self.d.get("rate",1)*self.cd_mult()
            else:
                self._acquired=False
        elif t=="bomb":
            self.armed=self.armed or self.phase>0.5
            if self.armed:
                target=self.blast_target()
                if target:
                    self.explode()
        elif t=="healer" and self.cool<=0:
            healed=False
            for p in self.g.plants_on:
                if p is not self and p.row==self.row and p.hp<p.maxhp:
                    heal_amt=max(10,int(self.maxhp*0.09))
                    p.hp=min(p.maxhp,p.hp+heal_amt)
                    self.g.fx.burst(p.x,p.y-20,(150,235,180),5)
                    healed=True
            self.cool=self.d.get("rate",2)*self.cd_mult()
            if healed:self.g.fx.burst(self.x,self.y-15,(150,235,180),3)
        elif t=="trap" and self.cool<=0:
            for z in self.g.zombies_on:
                if z.row==self.row and abs(z.x-self.x)<60:
                    z.hp-=self.d.get("damage",80)
                    self.g.fx.burst(z.x,z.y,(235,120,70),6);self.g.audio.play("hit")
                    self.cool=self.d.get("rate",1)*self.cd_mult()
                    break
    def blast_target(self):
        radius=110
        for z in self.g.zombies_on:
            if z.row==self.row and abs(z.x-self.x)<radius:
                return z
        return None
    def explode(self):
        radius=110
        dmg=self.d.get("damage",200)
        hit_any=False
        for z in self.g.zombies_on:
            if z.row==self.row and abs(z.x-self.x)<radius:
                z.hp-=dmg;hit_any=True
        if hit_any:self.g.audio.play("hit")
        self.g.fx.burst(self.x,self.y,rgb(self.d.get("color")),40)
        self.g.fx.burst(self.x,self.y,(255,220,120),25)
        self.hp=0  # bombs are single-use, consumed on detonation
    def shoot(self):
        self.g.projectiles.append({"x":self.x+30,"y":self.y,"row":self.row,"damage":self.d.get("damage",40),"color":rgb(self.d.get("color")),"speed":620,"slow":"frost" in self.d["type"]})
        self.g.fx.burst(self.x+20,self.y,rgb(self.d.get("color")),4)
        self.g.audio.play("shoot")

    # ------------------------------------------------------------ drawing
    def draw(self,s):
        from src.systems import textures
        x=int(self.x);y=int(self.y+math.sin(self.phase*3)*2)
        tex=textures.get_fusion_plant(self.key,*self.d["parents"]) if self.d.get("parents") else textures.get("plants",self.key)
        if tex:
            th=78;scale=th/tex.get_height();tw=int(tex.get_width()*scale)
            img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
            pygame.draw.ellipse(s,(15,25,18),(x-22,y+18,44,10))
            s.blit(img,(x-tw//2,y+22-th))
        else:
            self._draw_vector_fallback(s,x,y)
        if self.hp<self.maxhp:
            w=40;ratio=max(0,self.hp/self.maxhp)
            pygame.draw.rect(s,(20,20,20),(x-w//2,y-46,w,6),border_radius=3)
            pygame.draw.rect(s,(90,220,90) if ratio>.3 else (220,90,80),(x-w//2,y-46,int(w*ratio),6),border_radius=3)

    def _draw_vector_fallback(self,s,x,y):
        c=rgb(self.d.get("color"));sway=math.sin(self.phase*1.6)*3
        cat=self.d["type"].split("+")[0]
        pygame.draw.ellipse(s,(15,25,18),(x-22,y+18,44,12))
        stem_top=(x+int(sway*0.4),y-6)
        pygame.draw.line(s,(70,120,60),(x,y+20),stem_top,7)
        for lx in (-1,1):
            lp=(x+lx*13,y+9)
            pygame.draw.polygon(s,(80,140,68),[(x,y+9),lp,(x,y+2)])
        draw_fn=getattr(self,f"_draw_{cat}",self._draw_generic)
        draw_fn(s,stem_top,c,sway)

    def _leafy_face(self,s,cx,cy,r,angry=False):
        for ex in (-int(r*0.4),int(r*0.4)):
            pygame.draw.circle(s,(255,255,255),(cx+ex,cy-int(r*0.15)),max(2,int(r*0.22)))
            pygame.draw.circle(s,(30,35,30),(cx+ex,cy-int(r*0.15)),max(1,int(r*0.1)))
        if angry:
            pygame.draw.line(s,(30,20,15),(cx-int(r*0.5),cy-int(r*0.4)),(cx-int(r*0.15),cy-int(r*0.28)),2)
            pygame.draw.line(s,(30,20,15),(cx+int(r*0.5),cy-int(r*0.4)),(cx+int(r*0.15),cy-int(r*0.28)),2)

    def _draw_producer(self,s,top,c,sway):          # sunflower - ring of petals around a face
        cx,cy=top
        n=10
        for i in range(n):
            ang=(2*math.pi/n)*i+self.phase*0.4
            px=cx+math.cos(ang)*17;py=cy+math.sin(ang)*15
            pygame.draw.ellipse(s,c,(px-7,py-5,14,10))
        pygame.draw.circle(s,(120,80,35),(cx,cy),12)
        pygame.draw.circle(s,(150,105,45),(cx,cy),12,2)
        self._leafy_face(s,cx,cy,12)

    def _draw_shooter(self,s,top,c,sway):            # a pod/cannon that opens at the tip
        cx,cy=top
        pygame.draw.circle(s,c,(cx,cy),15)
        muzzle=(cx+16,cy)
        pygame.draw.circle(s,tuple(min(255,v+40) for v in c),muzzle,7)
        pygame.draw.circle(s,(30,30,25),muzzle,7,2)
        self._leafy_face(s,cx-3,cy,13)
    _draw_frost=_draw_shooter
    _draw_double=_draw_shooter

    def _draw_wall(self,s,top,c,sway):               # thick trunk, bark texture, no cute face
        cx,cy=top
        r=pygame.Rect(cx-16,cy-16,32,32)
        pygame.draw.rect(s,c,r,border_radius=6)
        pygame.draw.rect(s,tuple(max(0,v-40) for v in c),r,3,border_radius=6)
        for i in range(3):
            yy=r.top+6+i*8
            pygame.draw.line(s,tuple(max(0,v-55) for v in c),(r.left+3,yy),(r.right-3,yy),2)

    def _draw_bomb(self,s,top,c,sway):               # round fruit with a lit fuse
        cx,cy=top
        pygame.draw.circle(s,c,(cx,cy),15)
        pygame.draw.circle(s,tuple(max(0,v-50) for v in c),(cx,cy),15,2)
        fx=cx+int(math.sin(self.phase*10)*3);fy=cy-15-8
        pygame.draw.line(s,(120,90,50),(cx,cy-15),(fx,fy),2)
        spark=3+int(2*abs(math.sin(self.phase*12)))
        pygame.draw.circle(s,(255,210,80),(fx,fy),spark)
        self._leafy_face(s,cx,cy,13,angry=True)

    def _draw_healer(self,s,top,c,sway):             # soft layered lotus with a gentle glow
        cx,cy=top
        pulse=1+0.12*math.sin(self.phase*3)
        glow=pygame.Surface((70,70),pygame.SRCALPHA)
        pygame.draw.circle(glow,(*c,60),(35,35),int(26*pulse))
        s.blit(glow,(cx-35,cy-35))
        for i in range(6):
            ang=(2*math.pi/6)*i
            px=cx+math.cos(ang)*11;py=cy+math.sin(ang)*11
            pygame.draw.circle(s,c,(int(px),int(py)),7)
        pygame.draw.circle(s,(255,255,255),(cx,cy),8)

    def _draw_trap(self,s,top,c,sway):               # low, spiky, half-buried
        cx,cy=top
        cy+=10
        n=6
        pts=[]
        for i in range(n):
            ang=(2*math.pi/n)*i-math.pi/2
            r=13 if i%2==0 else 6
            pts.append((cx+math.cos(ang)*r,cy+math.sin(ang)*r))
        pygame.draw.polygon(s,c,pts)
        pygame.draw.polygon(s,tuple(max(0,v-50) for v in c),pts,2)

    def _draw_generic(self,s,top,c,sway):
        cx,cy=top
        pygame.draw.circle(s,c,(cx,cy),15)
        self._leafy_face(s,cx,cy,15)

