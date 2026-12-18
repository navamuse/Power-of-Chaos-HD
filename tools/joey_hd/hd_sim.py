"""Simula la capa HD (mascara del original + quitar borde verde) y arma base|HD sobre gris."""
import sys, os, numpy as np
from PIL import Image
BASE="/home/claude/PoC Data/resources/joey"; HD="/mnt/user-data/uploads/Joey The Passion/interfaz_hd/j"
def sim(n, cap=2):
    b=Image.open(os.path.join(BASE,n)).convert("RGBA"); bw,bh=b.size
    h=Image.open(os.path.join(HD,n)).convert("RGBA").resize((bw*cap,bh*cap),Image.LANCZOS)
    m=np.asarray(b.resize(h.size,Image.BILINEAR))[...,3].astype(int)
    d=np.asarray(h).copy().astype(int)
    r,g,bl=d[...,0],d[...,1],d[...,2]
    kill=(m<255)&((m<8)|((g>=170)&(g-np.maximum(r,bl)>110)))
    a=np.where(kill,0,m); d[...,3]=a; d[a==0,:3]=0
    return b.resize(h.size,Image.NEAREST), Image.fromarray(d.astype(np.uint8))
rows=[]
for n in sys.argv[2:]:
    b,h=sim(n); W,H=b.size
    c=Image.new("RGBA",(W*2+10,H),(128,128,128,255)); c.alpha_composite(b,(0,0)); c.alpha_composite(h,(W+10,0)); rows.append(c)
W=max(r.width for r in rows); T=Image.new("RGBA",(W,sum(r.height+6 for r in rows)),(40,40,40,255)); y=0
for r in rows: T.alpha_composite(r,(0,y)); y+=r.height+6
T.convert("RGB").save(sys.argv[1])
