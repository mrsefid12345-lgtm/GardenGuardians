import pygame, math, array, os, re, random
class Audio:
    def __init__(self):
        self.enabled=True; self.sounds={}; self.variants={}; self.volume=1.0
        try: pygame.mixer.init()
        except Exception: self.enabled=False
    def set_volume(self,v):
        self.volume=max(0.0,min(1.0,v))
    def tone(self,name,freq=440,duration=.08):
        if not self.enabled:return
        try:
            rate=22050;n=int(rate*duration);buf=array.array("h")
            for i in range(n):buf.append(int(7000*math.sin(2*math.pi*freq*i/rate)))
            self.sounds[name]=pygame.mixer.Sound(buffer=buf)
        except Exception:pass
    def load_file(self,name,path):
        """Loads a real audio file, overriding any procedural tone already
        registered under the same name. Safe to call even if the file
        doesn't exist yet - just does nothing."""
        if not self.enabled or not os.path.isfile(path):return
        try:self.sounds[name]=pygame.mixer.Sound(path)
        except Exception:pass
    def load_folder(self,folder):
        """Scans a folder for .wav/.ogg files and registers each one under
        its filename (without extension) - e.g. sounds/hit.wav becomes
        playable as self.play("hit"), replacing the procedural placeholder.
        Files named like hit_1.wav, hit_2.wav (a trailing _N) are grouped
        under the base name "hit" as a random-pick variant pool instead of
        overriding each other."""
        if not self.enabled or not os.path.isdir(folder):return
        for fn in os.listdir(folder):
            base,ext=os.path.splitext(fn)
            if ext.lower() not in (".wav",".ogg"):continue
            m=re.match(r"^(.*)_\d+$",base)
            group=m.group(1) if m else None
            if group:
                self.load_variant(group,os.path.join(folder,fn))
            else:
                self.load_file(base,os.path.join(folder,fn))
    def load_variant(self,name,path):
        if not self.enabled or not os.path.isfile(path):return
        try:
            snd=pygame.mixer.Sound(path)
            self.variants.setdefault(name,[]).append(snd)
        except Exception:pass
    def play(self,name):
        if not self.enabled:return
        pool=self.variants.get(name)
        snd=random.choice(pool) if pool else self.sounds.get(name)
        if snd:
            try:
                snd.set_volume(self.volume)
                snd.play()
            except Exception:pass


