def rgb(v, fallback=(120,180,100)):
    try:
        if isinstance(v,(list,tuple)) and len(v)>=3:
            return tuple(max(0,min(255,int(float(x)))) for x in v[:3])
        if isinstance(v,str) and v.startswith("#") and len(v)==7:
            return tuple(int(v[i:i+2],16) for i in (1,3,5))
    except Exception: pass
    return fallback
