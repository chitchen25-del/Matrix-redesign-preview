import os
# Home hero pictures: five best sellers (blue, red, yellow, orange, green), exact profile, dark navy floor.
import rt, numpy as np, sys, math, cv2
from PIL import Image
L=rt.Layers()
DEC=rt.decal_layers([dict(kind='phoenix_plus'),dict(kind='phoenix_xl'),dict(kind='text',text='ULTRA SR 0.6 X 2.0 MM 2-3PT'),dict(kind='text',text='EXCEED RUBBER 7.00MM X 5.00MM',font='/usr/share/fonts/opentype/inter/Inter-Medium.otf')])
COLS=['blue','red','yellow','orange','green']
SITE=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/'
VOID=rt.srgb2lin([7,12,34])
def strips(pitch, zs, gap=150, first=26, flanks=(1,1,1,-1,-1), length=750):
    return [rt.strip(L,c,x=(i-2)*pitch,z=zs[i],length=length,flank=flanks[i],first=first,gap=gap) for i,c in enumerate(COLS)]
def look(pos, pitch_deg, yaw_deg=0.0):
    p=math.radians(pitch_deg); y=math.radians(yaw_deg); d=np.array([math.sin(y)*math.cos(p),-math.sin(p),-math.cos(y)*math.cos(p)]); return (np.array(pos)+d*100).tolist()
STUDIO=dict(floor=dict(col=[0.0075,0.013,0.050],rough=0.26,f0=0.05,fog=360.0),bg=dict(top=VOID.tolist(),bot=VOID.tolist()),amb=dict(sky=[0.07,0.08,0.115],gnd=[0.014,0.018,0.032]))
def lights(scale=1.0, back=(0,240,-360), key=(-30,130,150), keyE=9.5):
    s=scale
    return [rt.rect_light(list(key),[0,0,-14],64,44,[keyE*s,keyE*s,keyE*1.03*s],vis=0.0),         # key: a soft box above and just behind the camera, close enough that its light falls away down the strips
            rt.rect_light([-150,34,-260],[0,6,-260],330,16,[1.5*s,1.6*s,2.0*s],vis=0.0),          # long low light down the left: shapes the locator flanks
            rt.rect_light([150,34,-260],[0,6,-260],330,16,[1.3*s,1.4*s,1.8*s],vis=0.0),           # and down the right
            rt.rect_light(list(back),[0,0,-80],260,60,[1.6*s,1.7*s,2.0*s],vis=0.0),               # from above and behind: a rim along the tops of the locators
            rt.rect_light([0,9,190],[0,2,0],80,14,[3.4*s,3.4*s,3.5*s],vis=0.0)]                   # low, in front: lights the cut ends face-on
def desktop(w=2400,h=1600,spp=160,name='hero_d'):
    pos=[0,30,83]
    return rt.build_cfg(name,w,h,strips(16.0,(-13,-5,0,-5,-13)),L,DEC,dict(pos=pos,tgt=look(pos,5.0),fov=40),lights(),spp=spp,lens=1.15,focus=88.0,exposure=1.0,floor_lights=0.5,glow=(0.32,0.37,0.52,3.0),glow_band=(0.015,0.06,0.13,0.24),**STUDIO)
def mobile(w=1170,h=900,spp=160,name='hero_m'):
    pos=[0,48,90]
    return rt.build_cfg(name,w,h,strips(14.0,(-10,-4,0,-4,-10)),L,DEC,dict(pos=pos,tgt=look(pos,25.0),fov=30),lights(back=(0,260,-200),key=(-30,150,170),keyE=9.0),spp=spp,lens=0.9,focus=101.0,exposure=1.0,floor_lights=0.5,glow=(0.20,0.23,0.32,2.0),glow_band=(0.30,0.55,0.80,0.98),**STUDIO)
def finish(img, fade_top=0.0, fade_bottom=0.0, exposure=1.25, bloom=0.10):
    x=img.copy()
    if bloom>0:
        hi=np.maximum(x-0.9,0); g=cv2.GaussianBlur(hi,(0,0),img.shape[0]/90.0)+0.5*cv2.GaussianBlur(hi,(0,0),img.shape[0]/28.0); x=x+bloom*g
    s=rt.tonemap(x,exposure=exposure,white=3.2)
    H=s.shape[0]; void=np.array([7,12,34])/255.0; yy=np.linspace(0,1,H)[:,None,None]
    if fade_top>0: t=np.clip(yy/fade_top,0,1); t=t*t*(3-2*t); s=void+(s-void)*t
    if fade_bottom>0: t=np.clip((1-yy)/fade_bottom,0,1); t=t*t*(3-2*t); s=void+(s-void)*t
    return rt.to8(s)
if __name__=='__main__':
    which=sys.argv[1]; scale=float(sys.argv[2]); spp=int(sys.argv[3]); save=len(sys.argv)>4 and sys.argv[4]=='site'
    cfgs=[]
    if 'd' in which: cfgs.append(desktop(int(2400*scale),int(1600*scale),spp))
    if 'm' in which: cfgs.append(mobile(int(1170*scale),int(900*scale),spp))
    res=rt.render(cfgs)
    if 'd' in which:
        im=Image.fromarray(finish(res['hero_d'][0],fade_top=0.16)); im.save(rt.OUT+'/hero_d.png'); im.save(SITE+'hero-strips.jpg',quality=84,optimize=True,progressive=True)
    if 'm' in which:
        im=Image.fromarray(finish(res['hero_m'][0],fade_bottom=0.30)); im.save(rt.OUT+'/hero_m.png'); im.save(SITE+'hero-strips-mobile.jpg',quality=84,optimize=True,progressive=True)
