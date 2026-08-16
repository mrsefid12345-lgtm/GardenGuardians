"""
Generates real PNG bitmap textures for every plant and zombie, seeded so
each individual entity looks genuinely distinct - not just a recolored
copy of its category-mates. Rendered at 160x160.

Run once at build time: python3 tools/gen_textures.py
Output: textures/plants/<key>.png , textures/zombies/<key>.png
"""
import json, os, hashlib, math, random, colorsys
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 160

def seeded_rng(key):
    h = hashlib.sha256(key.encode()).hexdigest()
    return random.Random(int(h[:12], 16))

def clamp(v): return max(0, min(255, int(v)))

def shade(c, f):
    return tuple(clamp(ch * f) for ch in c)

def hue_shift(c, degrees):
    r, g, b = [x / 255 for x in c]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    h = (h + degrees / 360) % 1.0
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return (clamp(r2 * 255), clamp(g2 * 255), clamp(b2 * 255))

def add_noise(img, rng, amount=14):
    px = img.load()
    w, h = img.size
    for _ in range(int(w * h * 0.18)):
        x = rng.randrange(w); y = rng.randrange(h)
        r, g, b, a = px[x, y]
        if a < 20: continue
        d = rng.randint(-amount, amount)
        px[x, y] = (clamp(r + d), clamp(g + d), clamp(b + d), a)

def radial_gradient(draw, cx, cy, r, c_in, c_out, alpha=255):
    for i in range(r, 0, -1):
        t = i / r
        col = tuple(clamp(c_out[k] * t + c_in[k] * (1 - t)) for k in range(3)) + (alpha,)
        draw.ellipse((cx - i, cy - i, cx + i, cy + i), fill=col)

def leaf(draw, cx, cy, length, width, angle, color):
    ang = math.radians(angle)
    tipx = cx + math.cos(ang) * length
    tipy = cy + math.sin(ang) * length
    perp = ang + math.pi / 2
    dx, dy = math.cos(perp) * width, math.sin(perp) * width
    pts = [(cx - dx, cy - dy), (tipx, tipy), (cx + dx, cy + dy)]
    draw.polygon(pts, fill=color)

def face(draw, cx, cy, r, style="normal"):
    ex = int(r * 0.42)
    for dx in (-ex, ex):
        if style == "sleepy":
            draw.line((cx+dx-6,cy-8,cx+dx+6,cy-8), fill=(30,30,30), width=3)
        elif style == "wide":
            draw.ellipse((cx+dx-8,cy-8-8,cx+dx+8,cy-8+8), fill=(255,255,255))
            draw.ellipse((cx+dx-4,cy-8-4,cx+dx+4,cy-8+4), fill=(25,25,25))
        else:
            draw.ellipse((cx+dx-6,cy-8-6,cx+dx+6,cy-8+6), fill=(255,255,255))
            draw.ellipse((cx+dx-3,cy-8-3,cx+dx+3,cy-8+3), fill=(25,25,25))
    if style == "angry":
        draw.line((cx-ex-5,cy-8-9,cx-ex+5,cy-8-4), fill=(30,20,15), width=2)
        draw.line((cx+ex+5,cy-8-9,cx+ex-5,cy-8-4), fill=(30,20,15), width=2)

# ------------------------------------------------------------ PLANTS
def base_stem(draw, rng, size_mult):
    cx = SIZE // 2
    draw.line((cx, SIZE - 20, cx, SIZE // 2 + int(6*size_mult)), fill=(70, 120, 60), width=7)
    for lx in (-1, 1):
        leaf(draw, cx, SIZE - 40, 22, 8, 180 if lx < 0 else 0, (80, 140, 68))

def draw_category(draw, rng, cat, c, cx, cy, traits):
    accent = hue_shift(c, traits["hue_shift"])
    size = traits["size"]
    if cat == "producer":
        n = traits["petals"]
        shape = traits["petal_shape"]
        base_ang = rng.uniform(0, 360)
        for i in range(n):
            ang = base_ang + (360 / n) * i
            rad = math.radians(ang)
            px, py = cx + math.cos(rad) * 34*size, cy + math.sin(rad) * 30*size
            petal_c = shade(c if i % 2 == 0 else accent, rng.uniform(0.9, 1.15))
            if shape == "long":
                w, h = 10*size, 20*size
            elif shape == "round":
                w, h = 16*size, 13*size
            else:
                w, h = 13*size, 9*size
            draw.ellipse((px-w, py-h, px+w, py+h), fill=petal_c)
        radial_gradient(draw, cx, cy, int(24*size), (150,105,45), (110,75,30))
        for _ in range(30):
            a = rng.uniform(0, 6.28); r = rng.uniform(2, 20*size)
            draw.point((cx+math.cos(a)*r, cy+math.sin(a)*r), fill=shade((90,60,25), rng.uniform(0.7,1.3)))
    elif cat in ("shooter", "frost", "double"):
        radial_gradient(draw, cx, cy, int(32*size), shade(c,1.15), shade(c,0.8))
        barrel_len = traits["barrel_len"]
        draw.ellipse((cx+18, cy-14*size, cx+18+barrel_len, cy+14*size), fill=shade(accent,1.3))
        draw.ellipse((cx+18+barrel_len*0.3, cy-8*size, cx+18+barrel_len*0.75, cy+8*size), fill=(30,25,20))
        for i in range(traits["stripes"]):
            yy = cy - 18*size + i * (36*size/max(1,traits["stripes"]-1) if traits["stripes"]>1 else 0)
            draw.arc((cx-30*size, yy-8, cx+10*size, yy+8), 200, 340, fill=shade(c,0.6), width=2)
        if traits.get("has_thorn"):
            draw.polygon([(cx-30*size,cy),(cx-42*size,cy-6),(cx-30*size,cy+6)], fill=shade(accent,0.8))
    elif cat == "wall":
        r = (cx-34*size, cy-34*size, cx+34*size, cy+34*size)
        if traits["surface"] == "brick":
            draw.rounded_rectangle(r, radius=8, fill=shade(c,1.0))
            for row in range(5):
                yy = r[1] + 8 + row*13
                off = 12 if row % 2 else 0
                for col in range(3):
                    xx = r[0] + off + col*24
                    draw.rectangle((xx, yy, xx+20, yy+10), outline=shade(c,0.55), width=1)
        elif traits["surface"] == "mossy":
            draw.rounded_rectangle(r, radius=14, fill=shade(c,0.9))
            for _ in range(14):
                mx = rng.uniform(r[0], r[2]); my = rng.uniform(r[1], r[3])
                draw.ellipse((mx-6,my-6,mx+6,my+6), fill=shade((90,150,70),rng.uniform(0.8,1.2)))
        else:
            draw.rounded_rectangle(r, radius=10, fill=shade(c,1.0))
            for i in range(4):
                yy = cy-26*size+i*16*size
                draw.line((cx-30*size, yy, cx+30*size, yy), fill=shade(c,0.62), width=3)
        draw.rounded_rectangle(r, radius=10, outline=shade(c,0.5), width=3)
    elif cat == "bomb":
        radial_gradient(draw, cx, cy, int(32*size), shade(c,1.2), shade(c,0.65))
        for i in range(traits["fuses"]):
            fx = cx + rng.randint(-10,10); fy = cy - 40 - i*4
            draw.line((cx, cy-30*size, fx, fy), fill=(130,95,55), width=3)
            draw.ellipse((fx-5,fy-5,fx+5,fy+5), fill=(255,200,70))
            draw.ellipse((fx-9,fy-9,fx+9,fy+9), outline=(255,150,40), width=2)
        if traits.get("has_spikes"):
            for i in range(6):
                ang = math.radians(60*i)
                sx,sy = cx+math.cos(ang)*32*size, cy+math.sin(ang)*32*size
                draw.polygon([(sx,sy),(sx+math.cos(ang)*10,sy+math.sin(ang)*10),
                              (sx+math.cos(ang+.3)*4,sy+math.sin(ang+.3)*4)], fill=shade(accent,0.7))
    elif cat == "healer":
        n = traits["petals"]
        for i in range(n):
            ang = math.radians((360/n)*i + rng.uniform(-8,8))
            px,py = cx+math.cos(ang)*24*size, cy+math.sin(ang)*24*size
            draw.ellipse((px-13*size,py-13*size,px+13*size,py+13*size), fill=shade(c if i%2==0 else accent, rng.uniform(0.85,1.1)))
        draw.ellipse((cx-15*size,cy-15*size,cx+15*size,cy+15*size), fill=(250,250,240))
    elif cat == "trap":
        n = traits["spikes"]
        pts = []
        for i in range(n):
            ang = math.radians((360/n)*i - 90)
            r = 32*size if i % 2 == 0 else 14*size
            pts.append((cx+math.cos(ang)*r, cy+math.sin(ang)*r))
        draw.polygon(pts, fill=shade(c,1.05), outline=shade(c,0.55))
    else:
        radial_gradient(draw, cx, cy, int(28*size), shade(c,1.15), shade(c,0.75))

def gen_plant(key, data, out_dir):
    rng = seeded_rng("plant_" + key)
    img = Image.new("RGBA", (SIZE, SIZE), (0,0,0,0))
    draw = ImageDraw.Draw(img)
    c = tuple(data.get("color", [120,180,100])[:3])
    cat = data["type"].split("+")[0]
    traits = {
        "size": rng.uniform(0.82, 1.18),
        "hue_shift": rng.uniform(18, 55) * rng.choice([-1, 1]),
        "petals": rng.randint(6, 13),
        "petal_shape": rng.choice(["round", "long", "oval"]),
        "barrel_len": rng.randint(20, 34),
        "stripes": rng.randint(1, 4),
        "has_thorn": rng.random() < 0.4,
        "surface": rng.choice(["smooth", "brick", "mossy"]),
        "fuses": rng.randint(1, 2),
        "has_spikes": rng.random() < 0.5,
        "spikes": rng.choice([5, 6, 7, 8]),
    }
    base_stem(draw, rng, traits["size"])
    cx, cy = SIZE//2, SIZE//2 - 14
    draw_category(draw, rng, cat, c, cx, cy, traits)
    face(draw, cx, cy, int(30*traits["size"]), style=rng.choice(["normal","normal","wide","sleepy"]))
    add_noise(img, rng, amount=rng.randint(8, 18))
    img = img.filter(ImageFilter.SMOOTH_MORE)
    img.save(os.path.join(out_dir, key + ".png"))

# ------------------------------------------------------------ ZOMBIES
SKIN_BASE = (108, 132, 96)  # shared sickly undead skin tone - kind color becomes clothing/accent instead

def tattered_edge(draw, rect, rng, color, n=6):
    x0,y0,x1,y1 = rect
    w = x1-x0
    pts = [(x0,y0)]
    for i in range(1, n):
        x = x0 + w*i/n
        y = y1 + rng.uniform(-2, 10)
        pts.append((x,y))
    pts.append((x1,y0))
    draw.polygon(pts, fill=color)

def zombie_texture(key, data, out_dir):
    rng = seeded_rng("zombie_" + key)
    img = Image.new("RGBA", (SIZE, SIZE), (0,0,0,0))
    draw = ImageDraw.Draw(img)
    clothing = tuple(data.get("color", [130,150,110])[:3])
    kind = data.get("kind", "normal")
    skin = shade(SKIN_BASE, rng.uniform(0.85, 1.15))

    size_mult = {"tank":1.25,"giant":1.4,"boss":1.5,"swarm":0.68,"jumper":0.9}.get(kind, 1.0)
    cx, cy = SIZE//2, SIZE//2 + int(10*min(1.0,1/size_mult))

    for lx in (-1, 1):
        lax = cx + lx*10
        stagger = 6 if (lx==1) != (kind=="runner") else 0
        draw.line((lax, cy+30, lax+lx*4, cy+56+stagger), fill=shade((45,50,40),0.9), width=9)
    tw, th = 24*size_mult, 34*size_mult
    torso = (cx-tw, cy-th*0.85, cx+tw, cy+th*0.6)
    draw.rounded_rectangle(torso, radius=6, fill=shade(clothing,1.0), outline=shade(clothing,0.5), width=3)
    tattered_edge(draw, (torso[0],torso[3]-10,torso[2],torso[3]+6), rng, shade(clothing,0.85), n=5)
    for i in range(3):
        yy = torso[1] + (torso[3]-torso[1])*(i+1)/4
        draw.line((torso[0]+4, yy, torso[2]-4, yy), fill=shade(clothing,0.68), width=2)
    wx, wy = cx + rng.randint(-12,12), cy + rng.randint(-10,10)
    draw.line((wx-8,wy-6,wx+8,wy+8), fill=(150,40,40), width=3)
    draw.line((wx-6,wy+6,wx+6,wy-8), fill=(120,25,25), width=2)
    arm_len = 22*size_mult
    for lx in (-1,1):
        ax0,ay0 = cx+lx*tw, cy-th*0.4
        ax1,ay1 = ax0+lx*arm_len*rng.uniform(0.7,1.0), ay0+arm_len*rng.uniform(0.3,0.7)
        draw.line((ax0,ay0,ax1,ay1), fill=skin, width=8)
    hr = 20*size_mult
    hy = cy - th*0.85 - hr*0.9
    head_shape = {"tank":"square","giant":"square","boss":"square"}.get(kind,"round")
    if head_shape == "square":
        draw.rounded_rectangle((cx-hr,hy-hr,cx+hr,hy+hr), radius=6, fill=skin, outline=shade(skin,0.6), width=3)
    else:
        draw.ellipse((cx-hr,hy-hr,cx+hr,hy+hr), fill=skin, outline=shade(skin,0.6), width=3)
    for i in range(rng.randint(2,4)):
        hxo = rng.randint(-int(hr*0.7), int(hr*0.7))
        draw.line((cx+hxo, hy-hr, cx+hxo+rng.randint(-4,4), hy-hr-8), fill=(35,30,25), width=2)
    face_style = {"boss":"angry","tank":"angry","runner":"wide"}.get(kind,"normal")
    face(draw, cx, hy, hr, style=face_style)
    draw.line((cx-8,hy+hr*0.55,cx+8,hy+hr*0.55), fill=(20,20,20), width=2)

    if kind == "shield":
        draw.ellipse((cx-tw-14,cy-8,cx-tw+2,cy+30), fill=(120,150,190), outline=(70,95,130), width=3)
    elif kind == "armored":
        draw.rectangle((cx-tw+2,cy-th*0.5,cx+tw-2,cy-th*0.1), fill=(95,95,100), outline=(50,50,55), width=2)
        draw.rectangle((cx-hr-2,hy-hr-2,cx+hr+2,hy-hr+8), fill=(80,80,85))
    elif kind == "flying":
        for wx2 in (-1,1):
            draw.ellipse((cx+wx2*(tw+6)-18,cy-th*0.5,cx+wx2*(tw+6)+18,cy-th*0.1), fill=shade(clothing,0.8))
            draw.line((cx+wx2*(tw+6),cy-th*0.4,cx+wx2*(tw+24),cy-th*0.5), fill=shade(clothing,0.55), width=2)
    elif kind == "bomber":
        draw.rectangle((cx-tw+4,cy-th*0.6,cx+tw-4,cy-th*0.1), fill=(60,45,40), outline=(30,20,20), width=2)
        blink = (255,60,40) if rng.random()<0.5 else (255,150,40)
        draw.ellipse((cx-5,cy-th*0.35-5,cx+5,cy-th*0.35+5), fill=blink)
    elif kind == "healer":
        draw.rectangle((cx-4,cy-th*0.55,cx+4,cy-th*0.15), fill=(230,230,230))
        draw.rectangle((cx-12,cy-th*0.4,cx+12,cy-th*0.32), fill=(230,230,230))
        draw.rectangle((cx-3,cy-th*0.53,cx+3,cy-th*0.17), fill=(210,60,60))
        draw.rectangle((cx-10,cy-th*0.38,cx+10,cy-th*0.34), fill=(210,60,60))
    elif kind == "stealth":
        for x in range(int(torso[0]),int(torso[2]),4):
            for y in range(int(torso[1]),int(torso[3]),4):
                if rng.random()<0.4:
                    draw.point((x,y),fill=(0,0,0,0))
        draw.polygon([(cx-hr-4,hy-hr),(cx+hr+4,hy-hr),(cx,hy+hr*1.3)], fill=(20,20,25,210))
    elif kind == "splitter":
        draw.line((cx,torso[1]+4,cx,torso[3]-4), fill=(30,20,20), width=2)
        draw.line((cx-6,cy,cx+6,cy), fill=(30,20,20), width=2)
    elif kind == "summoner":
        draw.polygon([(cx-tw-2,cy-th*0.7),(cx-tw-14,cy+30),(cx-tw+6,cy+30)], fill=shade(clothing,0.7))
        draw.line((cx+tw+10,cy-th*0.8,cx+tw+10,cy+20), fill=(90,70,50), width=4)
        draw.ellipse((cx+tw+4,cy-th*0.8-10,cx+tw+16,cy-th*0.8+2), fill=(230,230,230))
    elif kind == "jumper":
        draw.line((cx-10,cy+30,cx-16,cy+40), fill=(80,80,90), width=4)
        draw.line((cx+10,cy+30,cx+16,cy+40), fill=(80,80,90), width=4)
    elif kind in ("boss","giant","tank"):
        for i in range(5):
            ang = math.radians(-90 + (i-2)*22)
            sx,sy = cx+math.cos(ang)*(hr+2), hy+math.sin(ang)*(hr+2)
            draw.polygon([(sx,sy),(sx+math.cos(ang)*10,sy+math.sin(ang)*10-6),
                          (sx+math.cos(ang+0.25)*6,sy+math.sin(ang+0.25)*6)], fill=(90,70,60))
    elif kind == "swarm":
        for ox in (-14,14):
            draw.ellipse((cx+ox-8,hy-8-6,cx+ox+8,hy-8+10), fill=shade(skin,0.9))

    add_noise(img, rng, amount=14)
    img = img.filter(ImageFilter.SMOOTH_MORE)
    img.save(os.path.join(out_dir, key + ".png"))

def main():
    plants = json.load(open(os.path.join(ROOT, "data/plants.json")))
    zombies = json.load(open(os.path.join(ROOT, "data/zombies.json")))
    pdir = os.path.join(ROOT, "textures/plants")
    zdir = os.path.join(ROOT, "textures/zombies")
    os.makedirs(pdir, exist_ok=True); os.makedirs(zdir, exist_ok=True)
    for k, d in plants.items():
        gen_plant(k, d, pdir)
    for k, d in zombies.items():
        zombie_texture(k, d, zdir)
    print(f"Generated {len(plants)} plant textures and {len(zombies)} zombie textures.")

if __name__ == "__main__":
    main()
