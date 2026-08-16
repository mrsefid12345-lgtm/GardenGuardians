import pygame, json, random, math, os
from src.systems.particles import ParticleSystem
from src.systems.audio import Audio
from src.systems.colors import rgb
from src.systems import textures
from src.entities.plant import Plant
from src.entities.zombie import Zombie
from src.ui.card import Card

class Game:
    def __init__(self):
        pygame.init();self.W=1920;self.H=1080
        self.screen=pygame.display.set_mode((self.W,self.H))
        pygame.display.set_caption("Garden Guardians V5.7")
        try:
            root_for_icon=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            icon_path=os.path.join(root_for_icon,"icon.png")
            if os.path.isfile(icon_path):
                pygame.display.set_icon(pygame.image.load(icon_path))
        except Exception:pass
        self.clock=pygame.time.Clock()
        root=os.path.dirname(os.path.dirname(__file__))
        self.plants=json.load(open(os.path.join(root,"data/plants.json"),encoding="utf-8"))
        self.zombies=json.load(open(os.path.join(root,"data/zombies.json"),encoding="utf-8"))
        self.abilities=json.load(open(os.path.join(root,"data/abilities.json"),encoding="utf-8"))
        self.grid_x=170;self.grid_y=185;self.cell_w=100;self.cell_h=112;self.rows=5;self.cols=12
        self.fx=ParticleSystem();self.audio=Audio()
        for n,f in [("click",500),("plant",700),("hit",150),("wave",350),("error",100),("shoot",600)]:self.audio.tone(n,f,.06)
        self.audio.load_folder(os.path.join(root,"sounds"))  # real files here override the procedural tones above
        self.running=True;self.state="menu";self.menu_page="main";self.selected=None;self.remove=False
        self.MAX_SUN=99999
        self.difficulty="Normal";self.difficulty_mult={"Easy":0.78,"Normal":1.0,"Hard":1.22,"Nightmare":1.45}
        self.deck=list(self.plants)[:8];self.deck_slots=self.deck[:]
        self.wave=0;self.sun=250;self.speed_mult=1.15;self.paused=False;self.spawn_timer=2;self.wave_clock=0;self.wave_total=0
        self.plants_on=[];self.zombies_on=[];self.projectiles=[];self.tractors=[{"available":True,"active":False,"x":90} for _ in range(5)]
        self.suns_on=[];self.card_cooldowns={}
        self.active_cards=self.deck[:];self.fusing=False;self.fusion_pick=[];self.fusion_keys_added=[]
        self._fusion_catalog=None
        self.choices=[];self.ability=None;self.best=self.load_best();self.card_scroll=0;self.deck_scroll=0;self.error_msg="";self.error_timer=0
        self.menu_buttons=[("PLAY",370),("MAKE DECK",470),("INDEX",570),("DIFFICULTY",670),("SETTINGS",770),("QUIT",870)]
        self.codex_tab="plants";self.codex_scroll=0;self.codex_search=""
        self.god_unlocked=False;self.god_panel=False;self.god_freeze=False;self.god_input="";self.god_spawn_kind="walker"
        self.god_spawn_off=False;self.god_plant_search="";self.god_free_place=False;self.god_plant_scroll=0
        self.settings_return="menu"
        self.GOD_PASSWORD="matyar12345"
        self._key_buffer=""
        self.load_settings();self.load_deck()
        self.audio.set_volume(self.volume if self.sfx_on else 0.0)
    def load_best(self):
        try:return json.load(open("saves/stats.json"))["best"]
        except:return 0
    def save_best(self):
        os.makedirs("saves",exist_ok=True);json.dump({"best":max(self.best,self.wave)},open("saves/stats.json","w"))
    def load_settings(self):
        self.sfx_on=True;self.volume=0.8;self.particles_high=True;self.fullscreen=False
        try:
            d=json.load(open("saves/settings.json"))
            self.sfx_on=bool(d.get("sfx_on",self.sfx_on))
            self.volume=float(d.get("volume",self.volume))
            self.particles_high=bool(d.get("particles_high",self.particles_high))
            self.fullscreen=bool(d.get("fullscreen",self.fullscreen))
            self.difficulty=d.get("difficulty",self.difficulty)
        except Exception:pass
    def save_settings(self):
        os.makedirs("saves",exist_ok=True)
        json.dump({"sfx_on":self.sfx_on,"volume":self.volume,"particles_high":self.particles_high,
                   "fullscreen":self.fullscreen,"difficulty":self.difficulty},open("saves/settings.json","w"))
    def load_deck(self):
        try:
            d=json.load(open("saves/deck.json"))
            keys=[k for k in d.get("deck",[]) if k in self.plants]
            if len(keys)==8:
                self.deck=keys;self.deck_slots=keys[:]
        except Exception:pass
    def save_deck(self):
        os.makedirs("saves",exist_ok=True)
        json.dump({"deck":self.deck},open("saves/deck.json","w"))
    def spawn_sun(self,x,y,amount):
        self.suns_on.append({"x":x,"y":y-10,"target_y":y+16,"amount":amount,"life":8.0,"phase":random.random()*6.28})
        self.fx.burst(x,y-25,(255,220,70),8 if self.particles_high else 3)
    def fusion_cost(self,k1,k2):
        return int((self.plants[k1]["cost"]+self.plants[k2]["cost"])*5)          # a real investment, not pocket change
    def create_fusion(self,k1,k2):
        if len(self.fusion_keys_added)>=2:
            self.show_error("MAX 2 FUSIONS PER GAME");return False
        if k1==k2:
            self.show_error("PICK TWO DIFFERENT CARDS");return False
        d1=self.plants[k1];d2=self.plants[k2]
        cost=self.fusion_cost(k1,k2)
        if self.sun<cost:
            self.show_error("NOT ENOUGH SUN TO FUSE");return False
        self.sun-=cost
        fkey=f"fusion_{k1}_{k2}_{len(self.fusion_keys_added)}"
        hp=d1.get("hp",150)+d2.get("hp",150)
        dmg=d1.get("damage",0)+d2.get("damage",0)
        power=hp+dmg*8+(d1.get("sun_amount",0)+d2.get("sun_amount",0))*2
        fused={
            "name":f"{d1['name']}/{d2['name']}",
            "cost":int((d1['cost']+d2['cost'])*0.9),
            "hp":hp,
            "cooldown":round((d1.get("cooldown",5)+d2.get("cooldown",5))/2,1),
            "type":d1["type"] if d1["type"]==d2["type"] else f"{d1['type']}+{d2['type']}",
            "damage":dmg,
            "rate":min(d1.get("rate",1.2),d2.get("rate",1.2)),
            "sun_rate":d1.get("sun_rate",0) or d2.get("sun_rate",0) or 5,
            "sun_amount":d1.get("sun_amount",0)+d2.get("sun_amount",0),
            "color":d1.get("color"),
            "rarity":"Mythic" if power>6000 else "Legendary",
            "ability":f"Fusion of {d1['name']} and {d2['name']} - both abilities combined.",
            "parents":[k1,k2],
        }
        self.plants[fkey]=fused
        self.fusion_keys_added.append(fkey)
        self.active_cards.append(fkey)
        self.card_cooldowns[fkey]=0.0
        self.fx.burst(960,540,(255,220,120),50 if self.particles_high else 18)
        self.audio.play("plant")
        return True
    def fusion_catalog(self):
        if self._fusion_catalog is None:
            self._fusion_catalog=self.build_fusion_catalog()
        return self._fusion_catalog
    def build_fusion_catalog(self):
        """Precomputes every possible different-type plant pairing (for
        browsing in the Index only - actually creating one in a match is
        still capped at 2 per game and still costs real Sun)."""
        keys=[k for k in self.plants if not k.startswith("fusion_")]
        catalog=[]
        for i,k1 in enumerate(keys):
            for k2 in keys[i+1:]:
                d1=self.plants[k1];d2=self.plants[k2]
                if k1==k2:continue
                hp=d1.get("hp",150)+d2.get("hp",150)
                dmg=d1.get("damage",0)+d2.get("damage",0)
                power=hp+dmg*8+(d1.get("sun_amount",0)+d2.get("sun_amount",0))*2
                catalog.append({
                    "name":f"{d1['name']}/{d2['name']}","cost":int((d1['cost']+d2['cost'])*0.9),
                    "hp":hp,"cooldown":round((d1.get("cooldown",5)+d2.get("cooldown",5))/2,1),
                    "type":d1["type"] if d1["type"]==d2["type"] else f"{d1['type']}+{d2['type']}","damage":dmg,
                    "rate":min(d1.get("rate",1.2),d2.get("rate",1.2)),
                    "color":d1.get("color"),"rarity":"Mythic" if power>6000 else "Legendary",
                    "parents":[k1,k2],
                })
        return catalog
    def start(self):
        for k in self.fusion_keys_added:self.plants.pop(k,None)   # fusion cards from a previous run never persist
        self.fusion_keys_added=[];self.fusing=False;self.fusion_pick=[]
        self.state="playing";self.wave=0;self.sun=250;self.spawn_timer=1;self.wave_clock=0;self.wave_total=0
        self.plants_on=[];self.zombies_on=[];self.projectiles=[];self.tractors=[{"available":True,"active":False,"x":90} for _ in range(5)];self.selected=None;self.remove=False;self.paused=False
        self.suns_on=[];self.card_cooldowns={};self.active_cards=self.deck[:]
        self.next_wave();self.audio.play("wave")
    def next_wave(self):
        self.wave+=1;self.wave_clock=0;self.wave_total=6+min(22,self.wave*2);self.spawn_timer=1.2
        if self.wave%5==0:self.state="ability";self.choices=random.sample(self.abilities,3)
        else:self.state="playing"
        self.sun+=50 if self.ability and self.ability[0]=="harvest" else 0
        self.best=max(self.best,self.wave);self.save_best()
    def spawn(self):
        pool=["walker","runner","walker","shield","tank","jumper","healer","bomber","stealth","splitter","flying","armored","summoner"]
        if self.wave>=8:pool+=["giant"]*2
        if self.wave%5==0:pool+=["boss"]*2
        key=random.choice(pool);self.zombies_on.append(Zombie(self,key,random.randrange(5)))
    def shoot(self,p):
        p.shoot()
    def update(self,dt):
        self.error_timer=max(0,getattr(self,'error_timer',0)-dt)
        self.fx.update(dt)
        if self.state!="playing" or self.paused or self.god_freeze:return
        for k in list(self.card_cooldowns):
            self.card_cooldowns[k]=max(0.0,self.card_cooldowns[k]-dt)
        for su in self.suns_on:
            if su["y"]<su["target_y"]:su["y"]=min(su["target_y"],su["y"]+70*dt)
            su["life"]-=dt
        self.suns_on=[su for su in self.suns_on if su["life"]>0]
        self.wave_clock+=dt;self.spawn_timer-=dt
        if self.spawn_timer<=0:
            if not self.god_spawn_off:self.spawn()
            self.spawn_timer=max(.65,2.4-self.wave*.035)
        if self.wave_clock>=3:self.next_wave()
        self.plants_on=[p for p in self.plants_on if hasattr(p,"row") and hasattr(p,"update")]
        self.clean_plants_on()
        self.clean_zombies_on()
        for p in self.plants_on:p.update(dt)
        for z in self.zombies_on:z.update(dt)
        self.projectiles=[q for q in self.projectiles if isinstance(q,dict) and all(k in q for k in ("x","speed","row","damage","y","color"))]
        for q in self.projectiles:
            q["x"]+=q["speed"]*dt
            for z in self.zombies_on:
                if abs(z.x-q["x"])<35 and z.row==q["row"]:
                    z.hp-=q["damage"]*(1.15 if self.ability and self.ability[0]=="thorns" else 1)
                    if q.get("slow"):z.slow_timer=max(z.slow_timer,1.6)
                    self.fx.burst(q["x"],q["y"],q["color"],7);self.audio.play("hit");q["x"]=9999;break
        self.projectiles=[q for q in self.projectiles if q["x"]<self.W]
        self.clean_zombies_on()
        dead=[z for z in self.zombies_on if z.hp<=0]
        for z in dead:
            if not getattr(z,"tractor_killed",False):
                self.fx.burst(z.x,z.y,(220,100,90),25);self.sun+=12
        self.zombies_on=[z for z in self.zombies_on if z.hp>0 and z.x>90]
        for p in list(self.plants_on):
            if p.hp<=0:self.fx.burst(p.x,p.y,(100,220,100),18);self.plants_on.remove(p)
        for z in self.zombies_on:
            if z.x<120:
                tr=self.tractors[z.row]
                if tr["available"] and not tr["active"]:
                    tr["available"]=False;tr["active"]=True;tr["x"]=90
                    for zz in self.zombies_on:            # full-lane sweep: everything currently in the lane dies, not just the trigger zombie
                        if zz.row==z.row:zz.hp=0;zz.tractor_killed=True
                    self.fx.burst(140,self.grid_y+z.row*self.cell_h+70,(240,180,70),60 if self.particles_high else 22)
                    self.audio.play("hit")
                elif not tr["active"]:
                    self.state="gameover";self.save_best();break
        for tr in self.tractors:                          # cosmetic drive-off animation, decoupled from the kill logic above
            if tr["active"]:
                tr["x"]+=900*dt
                if tr["x"]>self.grid_x+self.cell_w*12+80:tr["active"]=False
    def clean_zombies_on(self):
        if not isinstance(getattr(self,"zombies_on",None),list):
            self.zombies_on=[]
            return
        self.zombies_on=[
            z for z in self.zombies_on
            if isinstance(z,Zombie)
            and hasattr(z,"row") and hasattr(z,"x")
            and hasattr(z,"hp") and hasattr(z,"update")
        ]

    def clean_plants_on(self):
        # Never allow card names/strings to live in the active plant collection.
        if not isinstance(getattr(self,"plants_on",None),list):
            self.plants_on=[]
            return
        self.plants_on=[
            p for p in self.plants_on
            if isinstance(p,Plant)
            and hasattr(p,"row") and hasattr(p,"col")
            and hasattr(p,"update") and hasattr(p,"draw")
        ]

    def show_error(self,msg):
        self.error_msg=msg
        self.error_timer=1.8
        try: self.audio.play("error")
        except Exception: pass

    def valid_plant(self,p):
        return isinstance(p,Plant) and all(hasattr(p,x) for x in ("row","col","update","draw"))

    def plant_at(self,row,col):
        self.clean_plants_on()
        for p in self.plants_on:
            if p.row==row and p.col==col:
                return p
        return None

    def occupied(self,row,col):
        self.clean_plants_on()
        return any(p.row==row and p.col==col for p in self.plants_on)

    def place(self,pos):
        if self.state!="playing" or self.paused:
            return False
        key=self.selected
        if not isinstance(key,str) or key not in self.plants:
            self.show_error("SELECT A PLANT CARD")
            self.selected=None
            return False
        mx,my=pos
        board=pygame.Rect(self.grid_x,self.grid_y,self.cell_w*12,self.cell_h*5)
        if not board.collidepoint(mx,my):
            self.show_error("CLICK INSIDE THE GARDEN")
            return False
        col=int((mx-self.grid_x)//self.cell_w)
        row=int((my-self.grid_y)//self.cell_h)
        if not (0<=row<5 and 0<=col<12):
            self.show_error("INVALID TILE")
            return False
        if self.occupied(row,col):
            self.show_error("TILE ALREADY OCCUPIED")
            return False
        data=self.plants.get(key)
        if not isinstance(data,dict):
            self.selected=None
            self.show_error("INVALID CARD DATA")
            return False
        cost=0 if getattr(self,"god_free_place",False) else int(data.get("cost",0))
        if self.sun<cost:
            self.show_error(f"NOT ENOUGH SUN — NEED {cost}")
            return False
        try:
            plant=Plant(self,key,row,col)
        except Exception:
            self.show_error("PLANT CREATION FAILED")
            return False
        self.clean_plants_on()
        self.sun-=cost
        self.plants_on.append(plant)
        if not getattr(self,"god_free_place",False):
            self.card_cooldowns[key]=float(data.get("cooldown",5))
        try: self.audio.play("plant")
        except Exception: pass
        if not getattr(self,"god_free_place",False):
            self.selected=None
        return True

    def menu_click(self,p):
        for label,y in self.menu_buttons:
            if pygame.Rect(760,y,400,76).collidepoint(p):
                self.audio.play("click")
                if label=="PLAY":self.start()
                elif label=="MAKE DECK":self.menu_page="deck"
                elif label=="INDEX":self.state="codex";self.codex_tab="plants";self.codex_scroll=0
                elif label=="DIFFICULTY":self.state="difficulty"
                elif label=="SETTINGS":self.state="settings";self.settings_return="menu"
                elif label=="QUIT":self.running=False
                return
    def deck_click(self,p):
        for i,k in enumerate(self.deck_slots):
            if pygame.Rect(18+i*237,70,220,230).collidepoint(p):
                if k: self.deck_slots[i]=None; self.audio.play("click")
                return
        if pygame.Rect(35,960,220,65).collidepoint(p):
            self.menu_page="main"; self.deck_scroll=0; self.audio.play("click"); return
        if pygame.Rect(1660,960,220,65).collidepoint(p):
            if all(self.deck_slots):
                self.deck=self.deck_slots[:]; self.save_deck(); self.menu_page="main"; self.deck_scroll=0; self.audio.play("click")
            else: self.audio.play("error")
            return
        view=pygame.Rect(15,365,1800,565)
        if not view.collidepoint(p): return
        keys=list(self.plants); cw,ch,gx,gy,cols=170,165,8,12,10
        keys=[k for k in keys if not k.startswith("fusion_")]
        for i,k in enumerate(keys):
            col=i%cols; row=i//cols
            r=pygame.Rect(25+col*(cw+gx),375+row*(ch+gy)-self.deck_scroll,cw,ch)
            if r.collidepoint(p):
                if k in self.deck_slots: self.audio.play("error"); return
                if None in self.deck_slots:
                    self.deck_slots[self.deck_slots.index(None)]=k; self.audio.play("click")
                else: self.audio.play("error")
                return
    def draw_menu(self):
        s=self.screen;s.fill((12,24,19))
        for i in range(16):pygame.draw.circle(s,(20+i*2,45+i,27),(960,550),i*90,2)
        f=pygame.font.SysFont("arial",82,bold=True);small=pygame.font.SysFont("arial",22)
        t=f.render("GARDEN",True,(235,225,145));s.blit(t,(960-t.get_width()//2,75))
        t=f.render("GUARDIANS",True,(110,220,135));s.blit(t,(960-t.get_width()//2,150))
        for label,y in self.menu_buttons:
            r=pygame.Rect(760,y,400,76);hover=r.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(s,(58,105,65) if hover else (35,67,43),r,border_radius=18);pygame.draw.rect(s,(205,175,90),r,3,border_radius=18)
            ff=pygame.font.SysFont("arial",27,bold=True);q=ff.render(label,True,(245,240,220));s.blit(q,(r.centerx-q.get_width()//2,r.centery-q.get_height()//2))
        self.text(f"BEST WAVE  {self.best}",(40,1025),small,(230,210,130))
    def draw_deck(self):
        s=self.screen
        s.fill((15,24,20))
        self.text("MAKE DECK",(960,30),pygame.font.SysFont("arial",38,True),(245,225,145),True)
        self.text(f"{sum(x is not None for x in self.deck_slots)}/8 SELECTED",(1770,35),
                  pygame.font.SysFont("arial",20,True),(240,215,110),True)
        for i,k in enumerate(self.deck_slots):
            x=18+i*237
            if k: Card(k,self.plants[k]).draw(s,x,70,220,230,True)
            else:
                r=pygame.Rect(x,70,220,230)
                pygame.draw.rect(s,(28,45,35),r,border_radius=18)
                pygame.draw.rect(s,(90,120,95),r,2,border_radius=18)
                self.text(str(i+1),r.center,pygame.font.SysFont("arial",28,True),(100,130,110),True)

        self.text("CARD COLLECTION — 30",(25,330),pygame.font.SysFont("arial",24,True),(215,225,205),False)
        view=pygame.Rect(15,365,1800,565)
        pygame.draw.rect(s,(10,18,15),view,border_radius=16)
        old=s.get_clip(); s.set_clip(view)
        keys=list(self.plants.keys()); cw,ch,gx,gy,cols=170,165,8,12,10
        keys=[k for k in keys if not k.startswith("fusion_")]
        for i,k in enumerate(keys):
            col=i%cols; row=i//cols
            x=25+col*(cw+gx); y=375+row*(ch+gy)-self.deck_scroll
            Card(k,self.plants[k]).draw(s,x,y,cw,ch,k in self.deck_slots,False)
        s.set_clip(old)
        rows=(len(keys)+cols-1)//cols; content=rows*(ch+gy)
        max_scroll=max(0,content-(view.height-10))
        track=pygame.Rect(1790,375,14,545)
        pygame.draw.rect(s,(35,55,42),track,border_radius=7)
        thumb=max(55,int(track.height*track.height/max(track.height,content)))
        ty=track.y+int((track.height-thumb)*(self.deck_scroll/max_scroll)) if max_scroll else track.y
        pygame.draw.rect(s,(180,155,85),(track.x,ty,track.w,thumb),border_radius=7)

        for r,label in [(pygame.Rect(35,960,220,65),"BACK"),(pygame.Rect(1660,960,220,65),"SAVE & BACK")]:
            pygame.draw.rect(s,(52,100,62),r,border_radius=14)
            pygame.draw.rect(s,(205,175,90),r,3,border_radius=14)
            self.text(label,r.center,pygame.font.SysFont("arial",21,True),(245,240,220),True)
    def draw_difficulty(self):
        self.screen.fill((16,27,20));self.text("DIFFICULTY",(960,170),pygame.font.SysFont("arial",62,True),(245,225,145),True)
        vals=[("Easy",.78),("Normal",1),("Hard",1.22),("Nightmare",1.45)]
        for i,(n,m) in enumerate(vals):
            r=pygame.Rect(145+i*430,360,360,230);pygame.draw.rect(self.screen,(42,80,50),r,border_radius=20);pygame.draw.rect(self.screen,(200,170,90),r,3,border_radius=20)
            self.text(n,(r.centerx,430),pygame.font.SysFont("arial",32,True),(245,240,220),True);self.text(f"Threat x{m:.2f}",(r.centerx,490),pygame.font.SysFont("arial",22),(205,225,205),True)
        r=pygame.Rect(80,940,190,60);pygame.draw.rect(self.screen,(50,100,60),r,border_radius=12);pygame.draw.rect(self.screen,(200,170,90),r,3,border_radius=12)
        self.text("BACK",r.center,pygame.font.SysFont("arial",22,True),(245,240,220),True)
    def settings_click(self,p):
        if pygame.Rect(80,940,190,60).collidepoint(p):
            if self.settings_return=="playing":
                self.state="playing";self.paused=True
            else:
                self.state="menu";self.menu_page="main"
            self.audio.play("click");return
        if pygame.Rect(650,340,620,70).collidepoint(p):
            self.sfx_on=not self.sfx_on
            self.audio.set_volume(self.volume if self.sfx_on else 0.0)
            self.save_settings();self.audio.play("click");return
        if pygame.Rect(650,440,50,70).collidepoint(p):
            self.volume=max(0.0,round(self.volume-0.1,2))
            self.audio.set_volume(self.volume if self.sfx_on else 0.0)
            self.save_settings();self.audio.play("click");return
        if pygame.Rect(1220,440,50,70).collidepoint(p):
            self.volume=min(1.0,round(self.volume+0.1,2))
            self.audio.set_volume(self.volume if self.sfx_on else 0.0)
            self.save_settings();self.audio.play("click");return
        if pygame.Rect(650,540,620,70).collidepoint(p):
            self.particles_high=not self.particles_high;self.save_settings();self.audio.play("click");return
        if pygame.Rect(650,640,620,70).collidepoint(p):
            self.fullscreen=not self.fullscreen
            try:
                flags=pygame.FULLSCREEN if self.fullscreen else 0
                self.screen=pygame.display.set_mode((self.W,self.H),flags)
            except Exception:
                self.fullscreen=not self.fullscreen  # revert if the display couldn't switch
            self.save_settings();self.audio.play("click");return
    def draw_settings(self):
        self.screen.fill((15,25,20));self.text("SETTINGS",(960,170),pygame.font.SysFont("arial",60,True),(245,225,145),True)
        ff=pygame.font.SysFont("arial",22,True)
        # SOUND EFFECTS on/off
        r=pygame.Rect(650,340,620,70);pygame.draw.rect(self.screen,(38,72,45),r,border_radius=15);pygame.draw.rect(self.screen,(190,165,90),r,2,border_radius=15)
        self.text("SOUND EFFECTS",(690,375),ff,(225,235,220),False)
        self.text("ON" if self.sfx_on else "OFF",(1230,375),ff,(120,235,140) if self.sfx_on else (235,120,110),True)
        # VOLUME with - / + buttons and a fill bar
        vr=pygame.Rect(650,440,620,70);pygame.draw.rect(self.screen,(38,72,45),vr,border_radius=15);pygame.draw.rect(self.screen,(190,165,90),vr,2,border_radius=15)
        self.text("VOLUME",(690,475),ff,(225,235,220),False)
        minus=pygame.Rect(650,440,50,70);plus=pygame.Rect(1220,440,50,70)
        pygame.draw.rect(self.screen,(52,100,62),minus,border_radius=10);self.text("-",minus.center,ff,(245,240,220),True)
        pygame.draw.rect(self.screen,(52,100,62),plus,border_radius=10);self.text("+",plus.center,ff,(245,240,220),True)
        bar=pygame.Rect(910,462,220,26);pygame.draw.rect(self.screen,(20,32,24),bar,border_radius=8)
        pygame.draw.rect(self.screen,(255,220,80),(bar.x,bar.y,int(bar.w*self.volume),bar.h),border_radius=8)
        self.text(f"{int(self.volume*100)}%",(bar.centerx,bar.y-14),pygame.font.SysFont("arial",16),(220,230,215),True)
        # PARTICLES high/low
        r=pygame.Rect(650,540,620,70);pygame.draw.rect(self.screen,(38,72,45),r,border_radius=15);pygame.draw.rect(self.screen,(190,165,90),r,2,border_radius=15)
        self.text("PARTICLES",(690,575),ff,(225,235,220),False)
        self.text("HIGH" if self.particles_high else "LOW",(1230,575),ff,(245,220,110),True)
        # FULLSCREEN on/off
        r=pygame.Rect(650,640,620,70);pygame.draw.rect(self.screen,(38,72,45),r,border_radius=15);pygame.draw.rect(self.screen,(190,165,90),r,2,border_radius=15)
        self.text("FULLSCREEN",(690,675),ff,(225,235,220),False)
        self.text("ON" if self.fullscreen else "OFF",(1230,675),ff,(120,235,140) if self.fullscreen else (235,120,110),True)
        r=pygame.Rect(80,940,190,60);pygame.draw.rect(self.screen,(50,100,60),r,border_radius=12);pygame.draw.rect(self.screen,(200,170,90),r,3,border_radius=12)
        self.text("BACK",r.center,pygame.font.SysFont("arial",22,True),(245,240,220),True)
    def draw_ability(self):
        self.screen.fill((12,24,20));self.text("CHOOSE YOUR POWER",(960,130),pygame.font.SysFont("arial",52,True),(245,225,145),True)
        for i,a in enumerate(self.choices):
            r=pygame.Rect(260+i*480,330,400,320);pygame.draw.rect(self.screen,(35,70,48),r,border_radius=25);pygame.draw.rect(self.screen,(220,180,80),r,4,border_radius=25)
            self.text(a[1],(r.centerx,420),pygame.font.SysFont("arial",28,True),(240,245,225),True);self.text(a[2],(r.centerx,505),pygame.font.SysFont("arial",19),(200,220,205),True)
    def draw_game(self):
        s=self.screen;s.fill((20,43,25))
        pygame.draw.rect(s,(35,78,39),(self.grid_x-20,self.grid_y-20,self.cell_w*12+40,self.cell_h*5+40),border_radius=22)
        for r in range(5):
            for c in range(12):
                q=pygame.Rect(self.grid_x+c*self.cell_w,self.grid_y+r*self.cell_h,self.cell_w-3,self.cell_h-3)
                pygame.draw.rect(s,(54+(c%2)*7,105+(r%2)*5,55),q,border_radius=10)
        for i in range(5):
            tr=self.tractors[i]
            if tr["available"] or tr["active"]:
                x=tr["x"];y=self.grid_y+i*self.cell_h+70
                shake=int(math.sin(self.wave_clock*30)*2) if tr["active"] else 0
                pygame.draw.rect(s,(150,100,45),(x-35,y-18+shake,70,36),border_radius=8)
                pygame.draw.rect(s,(190,60,50),(x-5,y-30+shake,32,18),border_radius=4)   # cab
                pygame.draw.circle(s,(40,40,40),(x-20,y+20+shake),12);pygame.draw.circle(s,(40,40,40),(x+20,y+20+shake),12)
                pygame.draw.circle(s,(90,90,90),(x-20,y+20+shake),4);pygame.draw.circle(s,(90,90,90),(x+20,y+20+shake),4)
        self.plants_on=[p for p in self.plants_on if hasattr(p,"row") and hasattr(p,"draw")]
        self.clean_plants_on()
        for p in self.plants_on:p.draw(s)
        for z in self.zombies_on:z.draw(s)
        for q in self.projectiles:
            pygame.draw.circle(s,q["color"],(int(q["x"]),int(q["y"])),9)
        for su in self.suns_on:
            bob=int(math.sin(su["phase"]+su["life"]*4)*2)
            fade=255 if su["life"]>1.5 else int(255*(su["life"]/1.5))
            pygame.draw.circle(s,(255,225,90),(int(su["x"]),int(su["y"])+bob),22)
            pygame.draw.circle(s,(255,255,210),(int(su["x"]),int(su["y"])+bob),22,3)
        self.fx.draw(s)
        pygame.draw.rect(s,(15,24,19),(0,0,1920,150));self.text(f"WAVE {self.wave} / ∞",(35,45),pygame.font.SysFont("arial",34,True),(245,225,145));self.text(f"☀ {self.sun}",(430,45),pygame.font.SysFont("arial",32,True),(255,220,70));self.text(f"BEST {self.best}",(700,45),pygame.font.SysFont("arial",24),(210,220,200))
        # HUD buttons: pause + delete(shovel)
        pr=pygame.Rect(1490,35,190,58)
        pygame.draw.rect(s,(52,100,62),pr,border_radius=12);pygame.draw.rect(s,(200,170,90),pr,3,border_radius=12)
        self.text("PAUSE",pr.center,pygame.font.SysFont("arial",22,True),(245,240,220),True)
        fr=pygame.Rect(1280,35,190,58)
        pygame.draw.rect(s,(70,60,120),fr,border_radius=12);pygame.draw.rect(s,(180,140,220),fr,3,border_radius=12)
        self.text("FUSE",fr.center,pygame.font.SysFont("arial",22,True),(245,240,220),True)
        dr=pygame.Rect(1700,35,190,58)
        dc=(180,90,80) if self.remove else (52,100,62)
        pygame.draw.rect(s,dc,dr,border_radius=12);pygame.draw.rect(s,(200,170,90),dr,3,border_radius=12)
        self.text("DELETE" if not self.remove else "CANCEL",dr.center,pygame.font.SysFont("arial",20,True),(245,240,220),True)
        # cards
        for i,k in enumerate(self.active_cards):
            disabled=self.sun<self.plants[k]["cost"] or self.card_cooldowns.get(k,0)>0
            Card(k,self.plants[k]).draw(s,10+i*190,835,182,230,self.selected==k,disabled,self.card_cooldowns.get(k,0))
    def draw(self):
        if self.state=="menu":self.draw_deck() if self.menu_page=="deck" else self.draw_menu()
        elif self.state=="difficulty":self.draw_difficulty()
        elif self.state=="settings":self.draw_settings()
        elif self.state=="codex":self.draw_codex()
        elif self.state=="god_login":self.draw_god_login()
        elif self.state=="ability":self.draw_ability()
        elif self.state=="playing":
            self.draw_game()
            if self.god_panel:
                self.draw_god_panel()
            elif self.fusing:
                self.draw_fusion_overlay()
            elif self.paused:
                ov=pygame.Surface((self.W,self.H),pygame.SRCALPHA);ov.fill((0,0,0,150));self.screen.blit(ov,(0,0))
                self.text("PAUSED",(960,400),pygame.font.SysFont("arial",76,True),(245,225,145),True)
                for r,label in [(pygame.Rect(760,500,400,76),"RESUME"),(pygame.Rect(760,590,400,76),"SETTINGS"),(pygame.Rect(760,680,400,76),"QUIT TO MENU")]:
                    hover=r.collidepoint(pygame.mouse.get_pos())
                    pygame.draw.rect(self.screen,(58,105,65) if hover else (35,67,43),r,border_radius=18);pygame.draw.rect(self.screen,(205,175,90),r,3,border_radius=18)
                    self.text(label,r.center,pygame.font.SysFont("arial",27,True),(245,240,220),True)
        elif self.state=="gameover":
            self.draw_game()
            ov=pygame.Surface((self.W,self.H),pygame.SRCALPHA);ov.fill((0,0,0,140));self.screen.blit(ov,(0,0))
            self.text("GAME OVER",(960,420),pygame.font.SysFont("arial",76,True),(245,100,90),True)
            self.text(f"WAVE {self.wave}",(960,520),pygame.font.SysFont("arial",34,True),(245,235,210),True)
            for r,label in [(pygame.Rect(760,660,400,76),"PLAY AGAIN"),(pygame.Rect(760,750,400,76),"MAIN MENU")]:
                hover=r.collidepoint(pygame.mouse.get_pos())
                pygame.draw.rect(self.screen,(58,105,65) if hover else (35,67,43),r,border_radius=18);pygame.draw.rect(self.screen,(205,175,90),r,3,border_radius=18)
                self.text(label,r.center,pygame.font.SysFont("arial",27,True),(245,240,220),True)
    def fusion_click(self,p):
        cancel=pygame.Rect(1560,940,300,65)
        if cancel.collidepoint(p):
            self.fusing=False;self.fusion_pick=[];self.audio.play("click");return
        keys=self.deck
        cols=8
        for i,k in enumerate(keys):
            r=pygame.Rect(60+i*225,300,205,260)
            if r.collidepoint(p):
                if k in self.fusion_pick:
                    self.fusion_pick.remove(k)
                elif len(self.fusion_pick)<2:
                    self.fusion_pick.append(k)
                self.audio.play("click")
                return
        if len(self.fusion_pick)==2:
            confirm=pygame.Rect(60,940,420,65)
            if confirm.collidepoint(p):
                if self.create_fusion(self.fusion_pick[0],self.fusion_pick[1]):
                    self.fusing=False;self.fusion_pick=[]
                return
    def draw_fusion_overlay(self):
        s=self.screen
        ov=pygame.Surface((self.W,self.H),pygame.SRCALPHA);ov.fill((0,0,0,175));s.blit(ov,(0,0))
        self.text("FUSE TWO PLANTS",(960,110),pygame.font.SysFont("arial",50,True),(245,225,145),True)
        self.text("Pick two DIFFERENT plant types from your deck to combine into one powerful hybrid card for this run.",
                  (960,165),pygame.font.SysFont("arial",20),(220,225,215),True)
        remaining=2-len(self.fusion_keys_added)
        self.text(f"FUSIONS LEFT THIS GAME: {remaining}/2",(960,200),pygame.font.SysFont("arial",20,True),
                  (255,220,80) if remaining>0 else (240,110,100),True)
        keys=self.deck
        for i,k in enumerate(keys):
            d=self.plants[k]
            r=pygame.Rect(60+i*225,300,205,260)
            picked=k in self.fusion_pick
            pygame.draw.rect(s,(58,105,65) if picked else (32,50,38),r,border_radius=14)
            pygame.draw.rect(s,(255,220,100) if picked else (120,140,125),r,3,border_radius=14)
            ff=pygame.font.SysFont("arial",16,True);sm=pygame.font.SysFont("arial",13)
            tex=textures.get("plants",k)
            if tex:
                th=64;sc=th/tex.get_height();tw=int(tex.get_width()*sc)
                img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
                s.blit(img,(r.centerx-tw//2,r.y+36))
            else:
                c=rgb(d.get("color"));pygame.draw.circle(s,c,(r.centerx,r.y+70),34)
            s.blit(ff.render(d["name"][:16],True,(240,240,225)),(r.x+8,r.y+130))
            s.blit(sm.render(d["type"].upper(),True,(200,210,200)),(r.x+8,r.y+152))
            s.blit(sm.render(f"cost {d['cost']}",True,(255,220,80)),(r.x+8,r.y+172))
        if len(self.fusion_pick)==2:
            k1,k2=self.fusion_pick
            cost=self.fusion_cost(k1,k2)
            afford=self.sun>=cost
            self.text(f"FUSION COST: {cost} SUN"+("" if afford else "  (NOT ENOUGH SUN)"),
                      (960,860),pygame.font.SysFont("arial",26,True),(255,220,80) if afford else (240,110,100),True)
            r=pygame.Rect(60,940,420,65)
            pygame.draw.rect(s,(58,105,65) if afford else (60,60,60),r,border_radius=14)
            pygame.draw.rect(s,(205,175,90),r,3,border_radius=14)
            self.text("CREATE FUSION",r.center,pygame.font.SysFont("arial",24,True),(245,240,220),True)
        r=pygame.Rect(1560,940,300,65)
        pygame.draw.rect(s,(120,55,55),r,border_radius=14);pygame.draw.rect(s,(205,175,90),r,3,border_radius=14)
        self.text("CANCEL",r.center,pygame.font.SysFont("arial",24,True),(245,240,220),True)
    def codex_filtered_plants(self):
        q=self.codex_search.lower().strip()
        keys=[k for k in self.plants if not k.startswith("fusion_")]
        if q:keys=[k for k in keys if q in self.plants[k]["name"].lower() or q in self.plants[k]["type"].lower()]
        return keys
    def codex_filtered_zombies(self):
        q=self.codex_search.lower().strip()
        keys=list(self.zombies)
        if q:keys=[k for k in keys if q in self.zombies[k]["name"].lower() or q in self.zombies[k].get("kind","").lower()]
        return keys
    def codex_filtered_fusions(self):
        q=self.codex_search.lower().strip()
        cat=self.fusion_catalog()
        if q:cat=[d for d in cat if q in d["name"].lower() or q in d["type"].lower()]
        return cat
    def codex_click(self,p):
        if pygame.Rect(80,940,190,60).collidepoint(p):
            self.state="menu";self.menu_page="main";self.audio.play("click");return
        tabp=pygame.Rect(510,90,220,60)
        tabz=pygame.Rect(750,90,220,60)
        tabf=pygame.Rect(990,90,220,60)
        if tabp.collidepoint(p):
            self.codex_tab="plants";self.codex_scroll=0;self.audio.play("click");return
        if tabz.collidepoint(p):
            self.codex_tab="zombies";self.codex_scroll=0;self.audio.play("click");return
        if tabf.collidepoint(p):
            self.codex_tab="fusions";self.codex_scroll=0;self.audio.play("click");return
        if pygame.Rect(1790,90,60,60).collidepoint(p):   # clear search (x)
            self.codex_search="";self.codex_scroll=0;self.audio.play("click");return
        if pygame.Rect(1850,300,60,300).collidepoint(p):
            self.codex_scroll=min(self.codex_scroll+400,self.codex_max_scroll());return
        if pygame.Rect(1850,650,60,300).collidepoint(p):
            self.codex_scroll=max(self.codex_scroll-400,0);return
    def codex_max_scroll(self):
        n={"plants":len(self.codex_filtered_plants()),"zombies":len(self.codex_filtered_zombies()),
           "fusions":len(self.codex_filtered_fusions())}[self.codex_tab]
        rows=(n+5)//6
        content=rows*170
        return max(0,content-700)
    def draw_codex(self):
        s=self.screen;s.fill((14,24,19))
        self.text("PLANT & ZOMBIE INDEX",(960,50),pygame.font.SysFont("arial",44,True),(245,225,145),True)
        for label,r in [("PLANTS",pygame.Rect(510,90,220,60)),("ZOMBIES",pygame.Rect(750,90,220,60)),("FUSIONS",pygame.Rect(990,90,220,60))]:
            active=self.codex_tab==label.lower()
            pygame.draw.rect(s,(58,105,65) if active else (32,50,38),r,border_radius=12)
            pygame.draw.rect(s,(205,175,90),r,3,border_radius=12)
            self.text(label,r.center,pygame.font.SysFont("arial",22,True),(245,240,220),True)
        sbox=pygame.Rect(1230,90,550,60)
        pygame.draw.rect(s,(24,36,28),sbox,border_radius=12);pygame.draw.rect(s,(150,165,150),sbox,2,border_radius=12)
        stext=self.codex_search if self.codex_search else "Type to search..."
        scolor=(240,240,225) if self.codex_search else (120,135,120)
        self.text(stext,(sbox.x+16,sbox.centery),pygame.font.SysFont("arial",20),scolor,False)
        xr=pygame.Rect(1790,90,60,60)
        pygame.draw.rect(s,(90,45,45),xr,border_radius=12);pygame.draw.rect(s,(200,120,110),xr,2,border_radius=12)
        self.text("X",xr.center,pygame.font.SysFont("arial",22,True),(240,225,220),True)
        view=pygame.Rect(60,180,1800,730)
        prev_clip=s.get_clip();s.set_clip(view)
        cw,ch,gx,gy,cols=280,150,20,20,6
        ff=pygame.font.SysFont("arial",17,True);sm=pygame.font.SysFont("arial",13)
        rarity_colors={"Common":(160,175,160),"Rare":(90,170,245),"Epic":(190,100,240),"Legendary":(255,195,60),"Mythic":(240,60,60)}
        if self.codex_tab=="plants":
            keys=self.codex_filtered_plants()
            for i,k in enumerate(keys):
                d=self.plants[k]
                col=i%cols;row=i//cols
                r=pygame.Rect(70+col*(cw+gx),190+row*(ch+gy)-self.codex_scroll,cw,ch)
                if r.bottom<view.top or r.top>view.bottom:continue
                self._draw_codex_card(s,r,d,ff,sm,rarity_colors,d.get("parents"),k if not d.get("parents") else None)
            if not keys:self.text("No matches",(960,400),pygame.font.SysFont("arial",26),(200,200,200),True)
        elif self.codex_tab=="zombies":
            keys=self.codex_filtered_zombies()
            for i,k in enumerate(keys):
                d=self.zombies[k]
                col=i%cols;row=i//cols
                r=pygame.Rect(70+col*(cw+gx),190+row*(ch+gy)-self.codex_scroll,cw,ch)
                if r.bottom<view.top or r.top>view.bottom:continue
                pygame.draw.rect(s,(32,50,38),r,border_radius=12);pygame.draw.rect(s,(120,140,125),r,2,border_radius=12)
                tex=textures.get("zombies",k)
                if tex:
                    th=64;sc=th/tex.get_height();tw=int(tex.get_width()*sc)
                    img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
                    s.blit(img,(r.x+8,r.y+8))
                else:
                    c=rgb(d.get("color"));pygame.draw.circle(s,c,(r.x+35,r.y+35),24)
                s.blit(ff.render(d["name"][:18],True,(240,240,225)),(r.x+70,r.y+12))
                s.blit(sm.render(d.get("kind","normal").upper(),True,(190,205,190)),(r.x+70,r.y+34))
                s.blit(sm.render(f"hp {d.get('hp',0)}   speed {d.get('speed',0)}",True,(230,150,150)),(r.x+12,r.y+90))
                s.blit(sm.render(f"damage {d.get('damage',0)}",True,(255,180,120)),(r.x+12,r.y+110))
            if not keys:self.text("No matches",(960,400),pygame.font.SysFont("arial",26),(200,200,200),True)
        else:
            cat=self.codex_filtered_fusions()
            self.text(f"{len(cat)} shown - browsing only, creating one in a match is still capped at 2 per game",
                      (960,150),pygame.font.SysFont("arial",16),(200,210,200),True)
            for i,d in enumerate(cat):
                col=i%cols;row=i//cols
                r=pygame.Rect(70+col*(cw+gx),190+row*(ch+gy)-self.codex_scroll,cw,ch)
                if r.bottom<view.top or r.top>view.bottom:continue
                self._draw_codex_card(s,r,d,ff,sm,rarity_colors,d.get("parents"),None)
            if not cat:self.text("No matches",(960,400),pygame.font.SysFont("arial",26),(200,200,200),True)
        s.set_clip(prev_clip)
        r=pygame.Rect(80,940,190,60);pygame.draw.rect(s,(50,100,60),r,border_radius=12);pygame.draw.rect(s,(200,170,90),r,3,border_radius=12)
        self.text("BACK",r.center,pygame.font.SysFont("arial",22,True),(245,240,220),True)
    def _draw_codex_card(self,s,r,d,ff,sm,rarity_colors,parents,plain_key):
        rarity=d.get("rarity","Common");rc=rarity_colors.get(rarity,(160,175,160))
        pygame.draw.rect(s,(32,50,38),r,border_radius=12);pygame.draw.rect(s,rc,r,2,border_radius=12)
        tex=textures.get_fusion_plant(f"catalog_{parents[0]}_{parents[1]}",*parents) if parents else textures.get("plants",plain_key)
        if tex:
            th=64;sc=th/tex.get_height();tw=int(tex.get_width()*sc)
            img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
            s.blit(img,(r.x+8,r.y+8))
        else:
            c=rgb(d.get("color"));pygame.draw.circle(s,c,(r.x+35,r.y+35),24)
        s.blit(ff.render(d["name"][:20],True,(240,240,225)),(r.x+70,r.y+8))
        s.blit(sm.render(f'{rarity.upper()} · {d["type"].upper()}',True,rc),(r.x+70,r.y+30))
        atk=d.get("rate")
        atk_txt=f"  atk {atk:.1f}s" if atk else ""
        s.blit(sm.render(f"cost {d['cost']}  cd {d.get('cooldown',0):.0f}s{atk_txt}",True,(255,220,80)),(r.x+12,r.y+70))
        s.blit(sm.render(f"hp {d.get('hp',0)}   dmg {d.get('damage',0)}",True,(230,150,150)),(r.x+12,r.y+90))
        ability=d.get("ability","")
        if ability:
            s.blit(sm.render(ability[:34],True,(210,220,210)),(r.x+12,r.y+112))
    def draw_god_login(self):
        s=self.screen;s.fill((10,10,14))
        self.text("RESTRICTED",(960,300),pygame.font.SysFont("arial",50,True),(230,60,60),True)
        self.text("Enter admin password",(960,370),pygame.font.SysFont("arial",22),(200,200,210),True)
        box=pygame.Rect(710,440,500,64)
        pygame.draw.rect(s,(30,30,38),box,border_radius=10);pygame.draw.rect(s,(90,90,110),box,2,border_radius=10)
        masked="*"*len(self.god_input)
        self.text(masked,(box.centerx,box.centery),pygame.font.SysFont("arial",28,True),(240,240,240),True)
        self.text("ENTER to submit  ·  ESC to cancel",(960,540),pygame.font.SysFont("arial",16),(150,150,160),True)
    def god_panel_click(self,p):
        if pygame.Rect(1620,30,270,60).collidepoint(p):
            self.god_panel=False;self.audio.play("click");return
        if pygame.Rect(60,140,280,64).collidepoint(p):
            self.sun=self.MAX_SUN;self.audio.play("plant");return
        if pygame.Rect(360,140,280,64).collidepoint(p):
            self.god_freeze=not self.god_freeze;self.audio.play("click");return
        if pygame.Rect(660,140,280,64).collidepoint(p):
            self.spawn_queue_flush();self.audio.play("wave");return
        if pygame.Rect(60,220,280,64).collidepoint(p):
            self.zombies_on=[];self.audio.play("hit");return
        if pygame.Rect(360,220,280,64).collidepoint(p):
            self.god_spawn_off=not self.god_spawn_off;self.audio.play("click");return
        kinds=list(self.zombies.keys())
        cols=5
        for i,k in enumerate(kinds):
            r=pygame.Rect(60+(i%cols)*230,340+(i//cols)*70,215,58)
            if r.collidepoint(p):
                self.god_spawn_kind=k;self.audio.play("click");return
        for lane in range(5):
            r=pygame.Rect(60+lane*230,700,215,64)
            if r.collidepoint(p):
                z=Zombie(self,self.god_spawn_kind,lane)
                z.x=self.grid_x+self.cell_w*11
                self.zombies_on.append(z);self.audio.play("hit");return
        # ---- right sidebar: search + scrollable list of every plant (free placement) ----
        if pygame.Rect(1790,140,60,50).collidepoint(p):
            self.god_plant_search="";self.audio.play("click");return
        if pygame.Rect(1810,220,50,300).collidepoint(p):
            self.god_plant_scroll=min(self.god_plant_scroll+300,self.god_plant_max_scroll());return
        if pygame.Rect(1810,540,50,300).collidepoint(p):
            self.god_plant_scroll=max(self.god_plant_scroll-300,0);return
        keys=self.god_plant_list()
        col_w,row_h,cols=270,130,2
        for i,k in enumerate(keys):
            col=i%cols;row=i//cols
            r=pygame.Rect(1300+col*(col_w+10),220+row*(row_h+10)-self.god_plant_scroll,col_w,row_h)
            if 220<=r.centery<=870 and r.collidepoint(p):
                self.selected=k;self.god_free_place=True;self.god_panel=False;self.audio.play("plant");return
    def god_plant_list(self):
        q=self.god_plant_search.lower().strip()
        keys=list(self.plants.keys())
        if q:keys=[k for k in keys if q in self.plants[k]["name"].lower() or q in self.plants[k]["type"].lower()]
        return keys
    def god_plant_max_scroll(self):
        n=len(self.god_plant_list());rows=(n+1)//2
        return max(0,rows*140-580)
    def spawn_queue_flush(self):
        self.next_wave()
    def draw_god_panel(self):
        s=self.screen
        ov=pygame.Surface((self.W,self.H),pygame.SRCALPHA);ov.fill((20,0,0,190));s.blit(ov,(0,0))
        self.text("GOD MODE",(960,70),pygame.font.SysFont("arial",44,True),(240,70,70),True)
        r=pygame.Rect(1620,30,270,60)
        pygame.draw.rect(s,(120,40,40),r,border_radius=12);pygame.draw.rect(s,(230,90,90),r,3,border_radius=12)
        self.text("CLOSE (F1)",r.center,pygame.font.SysFont("arial",20,True),(245,240,220),True)
        buttons=[(pygame.Rect(60,140,280,64),"INFINITE SUN"),
                 (pygame.Rect(360,140,280,64),"FREEZE: "+("ON" if self.god_freeze else "OFF")),
                 (pygame.Rect(660,140,280,64),"SKIP WAVE"),
                 (pygame.Rect(60,220,280,64),"KILL ALL ZOMBIES"),
                 (pygame.Rect(360,220,280,64),"AUTO-SPAWN: "+("OFF" if self.god_spawn_off else "ON"))]
        for r,label in buttons:
            pygame.draw.rect(s,(60,20,20),r,border_radius=12);pygame.draw.rect(s,(200,80,80),r,3,border_radius=12)
            self.text(label,r.center,pygame.font.SysFont("arial",18,True),(245,235,235),True)
        self.text("SPAWN ZOMBIE - pick a kind, then a lane:",(60,305),pygame.font.SysFont("arial",20,True),(230,220,220),False)
        kinds=list(self.zombies.keys())
        cols=5
        for i,k in enumerate(kinds):
            r=pygame.Rect(60+(i%cols)*230,340+(i//cols)*70,215,58)
            picked=k==self.god_spawn_kind
            pygame.draw.rect(s,(90,40,40) if picked else (45,25,25),r,border_radius=10)
            pygame.draw.rect(s,(230,120,80) if picked else (110,70,70),r,2,border_radius=10)
            self.text(self.zombies[k]["name"],r.center,pygame.font.SysFont("arial",15,True),(240,230,230),True)
        self.text("Click a lane to spawn it there instantly:",(60,675),pygame.font.SysFont("arial",18,True),(230,220,220),False)
        for lane in range(5):
            r=pygame.Rect(60+lane*230,700,215,64)
            pygame.draw.rect(s,(45,25,25),r,border_radius=10);pygame.draw.rect(s,(110,70,70),r,2,border_radius=10)
            self.text(f"LANE {lane+1}",r.center,pygame.font.SysFont("arial",20,True),(240,230,230),True)
        self.text(f"Sun: {self.sun}   Wave: {self.wave}   Zombies on field: {len(self.zombies_on)}",
                  (60,820),pygame.font.SysFont("arial",18),(220,215,215),False)
        self.text("This panel is for testing only - progress here still uses the save files.",
                  (60,860),pygame.font.SysFont("arial",15),(180,160,160),False)
        # ---- right sidebar: free plant picker ----
        self.text("PLACE ANY PLANT FOR FREE - pick one, then click the board:",
                  (1300,110),pygame.font.SysFont("arial",17,True),(230,220,220),False)
        sbox=pygame.Rect(1300,140,490,50)
        pygame.draw.rect(s,(45,20,20),sbox,border_radius=10);pygame.draw.rect(s,(180,130,130),sbox,2,border_radius=10)
        stext=self.god_plant_search if self.god_plant_search else "Type to search..."
        scolor=(240,230,225) if self.god_plant_search else (140,110,110)
        self.text(stext,(sbox.x+14,sbox.centery),pygame.font.SysFont("arial",18),scolor,False)
        xr=pygame.Rect(1790,140,60,50)
        pygame.draw.rect(s,(90,45,45),xr,border_radius=10);pygame.draw.rect(s,(200,120,110),xr,2,border_radius=10)
        self.text("X",xr.center,pygame.font.SysFont("arial",18,True),(240,225,220),True)
        view=pygame.Rect(1300,220,560,650)
        prev_clip=s.get_clip();s.set_clip(view)
        keys=self.god_plant_list()
        col_w,row_h,cols=270,130,2
        ff=pygame.font.SysFont("arial",15,True);sm=pygame.font.SysFont("arial",12)
        for i,k in enumerate(keys):
            d=self.plants[k]
            col=i%cols;row=i//cols
            r=pygame.Rect(1300+col*(col_w+10),220+row*(row_h+10)-self.god_plant_scroll,col_w,row_h)
            if r.bottom<view.top or r.top>view.bottom:continue
            picked=self.selected==k and self.god_free_place
            pygame.draw.rect(s,(70,35,35) if picked else (35,20,20),r,border_radius=10)
            pygame.draw.rect(s,(230,140,80) if picked else (110,80,80),r,2,border_radius=10)
            tex=textures.get_fusion_plant(f"godpick_{k}",*d["parents"]) if d.get("parents") else textures.get("plants",k)
            if tex:
                th=56;sc=th/tex.get_height();tw=int(tex.get_width()*sc)
                img=pygame.transform.smoothscale(tex,(tw,th)) if hasattr(pygame.transform,"smoothscale") else pygame.transform.scale(tex,(tw,th))
                s.blit(img,(r.x+6,r.y+6))
            s.blit(ff.render(d["name"][:16],True,(240,230,225)),(r.x+68,r.y+8))
            s.blit(sm.render(d["type"].upper()[:20],True,(210,190,190)),(r.x+68,r.y+28))
            s.blit(sm.render(f"cost {d['cost']}",True,(255,210,130)),(r.x+68,r.y+46))
        if not keys:self.text("No matches",(1580,400),pygame.font.SysFont("arial",20),(200,180,180),True)
        s.set_clip(prev_clip)
    def text(self,t,pos,font,color,center=False):
        q=font.render(str(t),True,color);self.screen.blit(q,(pos[0]-q.get_width()//2,pos[1]-q.get_height()//2) if center else pos)
    def click(self,p):
        if self.state=="menu":
            if self.menu_page=="main":self.menu_click(p)
            else:self.deck_click(p)
        elif self.state=="difficulty":
            if pygame.Rect(80,940,190,60).collidepoint(p):
                self.state="menu";self.menu_page="main";self.audio.play("click");return
            vals=["Easy","Normal","Hard","Nightmare"]
            for i,n in enumerate(vals):
                if pygame.Rect(145+i*430,360,360,230).collidepoint(p):
                    self.difficulty=n;self.save_settings();self.state="menu";self.menu_page="main";self.audio.play("click");return
        elif self.state=="settings":
            self.settings_click(p)
        elif self.state=="codex":
            self.codex_click(p)
        elif self.state=="ability":
            for i,a in enumerate(self.choices):
                if pygame.Rect(260+i*480,330,400,320).collidepoint(p):
                    self.ability=a;self.state="playing";self.audio.play("click")
                    if a[0]=="tractor":
                        used=[i for i,tr in enumerate(self.tractors) if not tr["available"] and not tr["active"]]
                        if used:
                            self.tractors[used[0]]={"available":True,"active":False,"x":90}
                            self.fx.burst(140,self.grid_y+used[0]*self.cell_h+70,(240,180,70),40 if self.particles_high else 15)
                    elif a[0]=="drown":
                        for z in self.zombies_on:
                            z.hp-=80;z.slow_timer=max(z.slow_timer,4.0)
                            self.fx.burst(z.x,z.y,(80,140,220),18 if self.particles_high else 6)
                        self.audio.play("hit")
                    elif a[0]=="kaboom":
                        for z in self.zombies_on:
                            z.hp-=250
                            self.fx.burst(z.x,z.y,(255,150,50),22 if self.particles_high else 8)
                        self.audio.play("hit")
                    elif a[0]=="magnet":
                        for su in self.suns_on:
                            self.sun=min(self.MAX_SUN,self.sun+su["amount"])
                        self.suns_on=[]
                        self.sun=min(self.MAX_SUN,self.sun+100)
                        self.fx.burst(960,540,(255,220,70),30 if self.particles_high else 10)
                    elif a[0]=="hardroots":
                        for pl in self.plants_on:
                            pl.hp+=80;pl.maxhp+=80
                            self.fx.burst(pl.x,pl.y,(120,220,140),10 if self.particles_high else 4)
                    elif a[0]=="bloomrush":
                        for k in list(self.card_cooldowns):
                            self.card_cooldowns[k]=0.0
                        self.fx.burst(960,900,(255,230,120),30 if self.particles_high else 10)
                    return
        elif self.state=="playing":
            if self.god_panel:
                self.god_panel_click(p);return
            if self.paused:
                if pygame.Rect(760,500,400,76).collidepoint(p):
                    self.paused=False;self.audio.play("click")
                elif pygame.Rect(760,590,400,76).collidepoint(p):
                    self.state="settings";self.settings_return="playing";self.audio.play("click")
                elif pygame.Rect(760,680,400,76).collidepoint(p):
                    self.paused=False;self.state="menu";self.menu_page="main";self.audio.play("click")
                return
            if self.fusing:
                self.fusion_click(p);return
            if pygame.Rect(1280,35,190,58).collidepoint(p):
                self.fusing=True;self.fusion_pick=[];self.audio.play("click");return
            if pygame.Rect(1490,35,190,58).collidepoint(p):
                self.paused=True;self.audio.play("click");return
            if pygame.Rect(1700,35,190,58).collidepoint(p):
                self.remove=not self.remove;self.selected=None;self.audio.play("click");return
            for su in self.suns_on:
                if (p[0]-su["x"])**2+(p[1]-su["y"])**2<=32*32:
                    self.sun=min(self.MAX_SUN,self.sun+su["amount"]);self.suns_on.remove(su)
                    self.fx.burst(su["x"],su["y"],(255,220,70),10 if self.particles_high else 4)
                    self.audio.play("plant");return
            if self.remove:
                board=pygame.Rect(self.grid_x,self.grid_y,self.cell_w*12,self.cell_h*5)
                if board.collidepoint(p):
                    col=int((p[0]-self.grid_x)//self.cell_w);row=int((p[1]-self.grid_y)//self.cell_h)
                    if 0<=row<5 and 0<=col<12:
                        pl=self.plant_at(row,col)
                        if pl:
                            refund=int(pl.d.get("cost",0)*0.4)
                            self.sun=min(self.MAX_SUN,self.sun+refund)
                            self.fx.burst(pl.x,pl.y,(210,210,210),14 if self.particles_high else 5)
                            self.plants_on.remove(pl);self.audio.play("click")
                        else:self.show_error("NO PLANT THERE")
                self.remove=False
                return
            card_bar=pygame.Rect(0,825,self.W,self.H-825)
            if card_bar.collidepoint(p):
                i=int(p[0]//190)
                if 0<=i<len(self.active_cards):
                    k=self.active_cards[i]
                    if self.card_cooldowns.get(k,0)>0:
                        self.show_error("CARD ON COOLDOWN")
                    elif self.sun>=int(self.plants[k].get("cost",0)):
                        self.selected=None if self.selected==k else k
                        self.god_free_place=False
                        self.audio.play("click")
                    else:
                        self.show_error("NOT ENOUGH SUN")
                return
            if self.selected:
                self.place(p)
        elif self.state=="gameover":
            if pygame.Rect(760,660,400,76).collidepoint(p):
                self.audio.play("click");self.start();return
            if pygame.Rect(760,750,400,76).collidepoint(p):
                self.audio.play("click");self.state="menu";self.menu_page="main";return
    def run(self):
        while self.running:
            dt=min(.033,self.clock.tick(60)/1000)
            for e in pygame.event.get():
                if e.type==pygame.QUIT:self.running=False
                elif e.type==pygame.KEYDOWN:
                    if self.state=="god_login":
                        if e.key==pygame.K_RETURN:
                            if self.god_input==self.GOD_PASSWORD:
                                self.god_unlocked=True;self.state="menu";self.menu_page="main";self.audio.play("plant")
                            else:
                                self.audio.play("error")
                            self.god_input=""
                        elif e.key==pygame.K_BACKSPACE:
                            self.god_input=self.god_input[:-1]
                        elif e.key==pygame.K_ESCAPE:
                            self.state="menu";self.menu_page="main";self.god_input=""
                        elif getattr(e,"unicode","") and e.unicode.isprintable() and len(self.god_input)<24:
                            self.god_input+=e.unicode
                        continue
                    if self.state=="playing" and self.god_panel and e.key not in (pygame.K_ESCAPE,pygame.K_F1):
                        if e.key==pygame.K_BACKSPACE:
                            self.god_plant_search=self.god_plant_search[:-1]
                        elif getattr(e,"unicode","") and e.unicode.isprintable() and len(self.god_plant_search)<20:
                            self.god_plant_search+=e.unicode
                        continue
                    if self.state=="codex" and e.key not in (pygame.K_ESCAPE,):
                        if e.key==pygame.K_BACKSPACE:
                            self.codex_search=self.codex_search[:-1];self.codex_scroll=0
                        elif getattr(e,"unicode","") and e.unicode.isprintable() and len(self.codex_search)<20:
                            self.codex_search+=e.unicode;self.codex_scroll=0
                        continue
                    if e.key==pygame.K_ESCAPE:
                        if self.state=="settings" and self.settings_return=="playing":
                            self.state="playing";self.paused=True
                        elif self.state in ("difficulty","settings","codex") or (self.state=="menu" and self.menu_page=="deck"):
                            self.state="menu";self.menu_page="main"
                        elif self.state=="playing":
                            if self.god_panel:self.god_panel=False
                            else:self.paused=not self.paused
                    elif e.key==pygame.K_m and self.state=="playing":
                        self.state="menu";self.menu_page="main";self.paused=False
                    elif e.key==pygame.K_RETURN and self.state=="gameover":
                        self.state="menu";self.menu_page="main"
                    elif e.key==pygame.K_F1 and self.god_unlocked and self.state=="playing":
                        self.god_panel=not self.god_panel
                    elif self.state=="menu" and self.menu_page=="main" and getattr(e,"unicode",""):
                        self._key_buffer=(self._key_buffer+e.unicode.lower())[-10:]
                        if self._key_buffer.endswith("godmode"):
                            self.state="god_login";self.god_input="";self._key_buffer=""
                elif e.type==pygame.MOUSEBUTTONDOWN:
                    if e.button==1: self.click(e.pos)
                    elif e.button in (4,5) and self.state=="menu" and self.menu_page=="deck":
                        rows=(len(self.plants)+9)//10; max_scroll=max(0,rows*177-555)
                        self.deck_scroll=max(0,min(max_scroll,self.deck_scroll+(-70 if e.button==4 else 70)))
                    elif e.button in (4,5) and self.state=="codex":
                        self.codex_scroll=max(0,min(self.codex_max_scroll(),self.codex_scroll+(-70 if e.button==4 else 70)))
                    elif e.button in (4,5) and self.state=="playing" and self.god_panel:
                        self.god_plant_scroll=max(0,min(self.god_plant_max_scroll(),self.god_plant_scroll+(-70 if e.button==4 else 70)))
                elif e.type==pygame.MOUSEWHEEL and self.state=="menu" and self.menu_page=="deck":
                    rows=(len(self.plants)+9)//10; max_scroll=max(0,rows*177-555)
                    self.deck_scroll=max(0,min(max_scroll,self.deck_scroll-e.y*70))
                elif e.type==pygame.MOUSEWHEEL and self.state=="codex":
                    self.codex_scroll=max(0,min(self.codex_max_scroll(),self.codex_scroll-e.y*70))
                elif e.type==pygame.MOUSEWHEEL and self.state=="playing" and self.god_panel:
                    self.god_plant_scroll=max(0,min(self.god_plant_max_scroll(),self.god_plant_scroll-e.y*70))
            self.clean_plants_on()
            self.clean_zombies_on()
            self.update(dt);self.draw();pygame.display.flip()
        pygame.quit()
