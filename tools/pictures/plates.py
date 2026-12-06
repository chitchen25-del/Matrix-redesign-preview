# The four range pictures: one studio, one angle, one light. Straight strips, exact profile, real colours.
import rt, numpy as np, sys, math, cv2
from PIL import Image
import heroimg as H
L=H.L; DEC=H.DEC; SITE=H.SITE; VOID=H.VOID
NAVY=rt.srgb2lin([17,26,69])
STUDIO=dict(floor=dict(col=[0.012,0.019,0.060],rough=0.30,f0=0.05,fog=300.0),bg=dict(top=(VOID*1.0).tolist(),bot=(VOID*1.3).tolist()),amb=dict(sky=[0.085,0.095,0.13],gnd=[0.016,0.02,0.036]))
def tube(x,y,e,z0=-260,half=420,thick=3.0):
    # a thin line of light running parallel to the strip, seen only in the gloss: it mirrors as one clean line along a rounded PVC edge
    return rt.rect_light([x,y,z0],[0,0.6,z0],half,thick,[e,e,e*1.04],vis=1.0,dif=0.0)
def lights(s=1.0, tubes=((77.5,60.5,13.0),)):
    return [rt.rect_light([-70,170,170],[0,0,-20],90,65,[5.4*s,5.4*s,5.6*s],vis=0.0),              # key: front, high, a little to the left
            rt.rect_light([-170,30,-120],[0,4,-120],260,16,[2.6*s,2.8*s,3.4*s],vis=0.0),           # long low side light on the side we look at: shapes the flank
            rt.rect_light([150,40,-60],[0,4,-80],160,22,[1.6*s,1.7*s,2.2*s],vis=0.0),              # softer one on the far side
            rt.rect_light([40,200,-330],[0,0,-80],240,60,[2.6*s,2.7*s,3.1*s],vis=0.0)]+[tube(*t) for t in tubes]
CAM=dict(pos=[-26.0,13.4,23.5],tgt=[-0.6,2.4,-4.5],fov=25.5)
CAM_EX=dict(pos=[-38.0,20.5,33.0],tgt=[-1.5,4.6,-8.5],fov=25.5)
THUMB=dict(pos=[-10.5,5.4,17.0],tgt=[-0.2,1.15,-0.5],fov=21)
THUMB_EX=dict(pos=[-17.0,9.5,27.0],tgt=[-0.3,3.2,-1.0],fov=21)
def obj(which):
    if which=='plus':  return rt.strip(L,'blue',length=520,flank=-1,first=17,gap=600)
    if which=='xl':    return rt.strip(L,'red',length=520,base=12.0,flank=-1,first=17,gap=600,decal=1,decal_len=1.75*H.DEC[2][1],decal_h=1.75)
    if which=='ultra': return rt.strip(L,'green',hh=0.60,length=520,base=7.0,channel=2.0,loc='#C8C6B4',flank=-1,first=10,gap=600,decal=2,decal_len=0.62*H.DEC[2][2],decal_h=0.62,ink='#6E6E66',ink_a=0.75,film100=True)
    if which=='exceed':
        o=rt.rubber(L,length=520,decal=3,decal_len=2.3*H.DEC[2][3],decal_h=2.3,first=520-14-2.3*H.DEC[2][3]-3*150,gap=150,yc=3.7); o['P0'][2]=-520.0; o['P0'][3]=math.pi; return o
def cfg(which,w=1500,h=1000,spp=200,cam=None,name=None,thumb=False):
    c=dict((THUMB_EX if which=='exceed' else THUMB) if thumb else (CAM_EX if which=='exceed' else CAM)); c.update(cam or {})
    aim=np.array([0.0,3.5 if which=='exceed' else 1.3,-1.5]); focus=float(np.linalg.norm(np.array(c['pos'])-aim))      # sharp on the cut end and the first few millimetres behind it
    return rt.build_cfg(name or (('thumb_' if thumb else 'plate_')+which),w,h,[obj(which)],L,DEC,c,lights(),spp=spp,lens=(0.22 if thumb else 0.45)*(1.6 if which=='exceed' else 1.0),focus=focus,
                        floor_lights=0.0,glow=(0.30,0.34,0.48,2.0),glow_band=(0.02,0.10,0.30,0.55),clamp=12.0,**STUDIO)
def finish(img, exposure=1.3, bloom=0.08, vig=0.22):
    x=img.copy(); hi=np.maximum(x-0.9,0); g=cv2.GaussianBlur(hi,(0,0),img.shape[0]/90.0)+0.5*cv2.GaussianBlur(hi,(0,0),img.shape[0]/28.0); x=x+bloom*g
    s=rt.tonemap(x,exposure=exposure,white=3.2); Hh,Ww=s.shape[:2]; yy,xx=np.mgrid[0:Hh,0:Ww]; r=np.hypot((xx-Ww/2)/(Ww/2),(yy-Hh/2)/(Hh/2))/1.414
    void=np.array([7,12,34])/255.0; t=np.clip((r-0.45)/0.55,0,1)**2*vig; s=s*(1-t[...,None])+void*t[...,None]
    return rt.to8(s)
if __name__=='__main__':
    names=sys.argv[1].split(','); scale=float(sys.argv[2]); spp=int(sys.argv[3]); site=len(sys.argv)>4 and sys.argv[4]=='site'
    res=rt.render([cfg(n,int(1500*scale),int(1000*scale),spp) for n in names])
    for n in names:
        im=Image.fromarray(finish(res['plate_'+n][0])); im.save(rt.OUT+'/plate_%s.png'%n)
        if site: im.save(SITE+'range-%s.jpg'%{'plus':'phoenix-plus','xl':'phoenix-xl','ultra':'ultra-sr','exceed':'exceed-rubber'}[n],quality=86,optimize=True,progressive=True)
