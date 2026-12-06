# Turn the linear renders into the site's JPEGs. Re-run freely: nothing here re-renders.
import numpy as np, cv2, sys, os, rt
from PIL import Image
SITE=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/'
VOID=np.array([7,12,34])/255.0
def grade(img, exposure=1.32, bloom=0.10, vig=0.26, sat=1.06, contrast=0.10, fade_top=0.0, fade_bottom=0.0, bottom_to=None):
    x=img.astype(np.float32).copy(); H,W=x.shape[:2]
    hi=np.maximum(x-0.85,0); g=cv2.GaussianBlur(hi,(0,0),H/90.0)+0.6*cv2.GaussianBlur(hi,(0,0),H/26.0); x=x+bloom*g
    s=rt.tonemap(x,exposure=exposure,white=3.2,sat=sat)
    if contrast: s=s+contrast*(s*s*(3-2*s)-s)                      # a gentle S curve in display space
    yy,xx=np.mgrid[0:H,0:W]; r=np.hypot((xx-W/2)/(W/2),(yy-H/2)/(H/2))/1.414; t=(np.clip((r-0.42)/0.58,0,1)**2*vig)[...,None]; s=s*(1-t)+VOID*t
    y=np.linspace(0,1,H)[:,None,None]
    if fade_top>0: k=np.clip(y/fade_top,0,1); k=k*k*(3-2*k); s=VOID+(s-VOID)*k
    if fade_bottom>0: tgt=VOID if bottom_to is None else np.array(bottom_to)/255.0; k=np.clip((1-y)/fade_bottom,0,1); k=k*k*(3-2*k); s=tgt+(s-tgt)*k
    return rt.to8(np.clip(s,0,1))
def save(arr, name, q=86): Image.fromarray(arr).save(SITE+name,quality=q,optimize=True,progressive=True); print(name, os.path.getsize(SITE+name)//1024,'KB')
if __name__=='__main__':
    what=sys.argv[1].split(',')
    NM={'plus':'phoenix-plus','xl':'phoenix-xl','ultra':'ultra-sr','exceed':'exceed-rubber'}
    if 'plates' in what:
        for k,v in NM.items():
            save(grade(np.load('out/plate_%s.npy'%k)),'range-%s.jpg'%v)
            t=grade(np.load('out/thumb_%s.npy'%k),vig=0.18); save(t,'thumb-%s.jpg'%v,q=84)
    if 'hero' in what:
        d=grade(np.load('out/hero_d.npy'),exposure=1.3,vig=0.0,fade_top=0.16,fade_bottom=0.10,bottom_to=(17,26,69)); d=d[:1250]   # trim the floor in front of the ends, then melt into the navy band below
        save(d,'hero-strips.jpg',q=88)
        m=grade(np.load('out/hero_m.npy'),exposure=1.3,vig=0.0,fade_bottom=0.30); save(m,'hero-strips-mobile.jpg',q=88)
    if 'heads' in what:
        import heads as HD
        save(grade(np.load('out/head_products.npy'),vig=0.12),'head-products.jpg')
        t=Image.fromarray(grade(np.load('out/head_technical.npy'),vig=0.12)); t=HD.dims(t); t.save(SITE+'head-technical.jpg',quality=86,optimize=True,progressive=True)
