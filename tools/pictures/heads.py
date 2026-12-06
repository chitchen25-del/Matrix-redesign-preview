# Pictures for the page openings: the range line-up (Products) and the cut end with its two dimensions (Technical).
import rt, numpy as np, sys, math, cv2
from PIL import Image, ImageDraw, ImageFont
import heroimg as H, plates as P
L=H.L; DEC=H.DEC; SITE=H.SITE
def lineup_objs():
    plus=rt.strip(L,'blue',x=-19.5,z=-4,length=600,flank=1,first=20,gap=600)
    xl=rt.strip(L,'red',x=-4.0,z=0,length=600,base=12.0,flank=1,first=20,gap=600,decal=1,decal_len=1.75*DEC[2][1],decal_h=1.75)
    ultra=rt.strip(L,'green',hh=0.60,x=9.5,z=0,length=600,base=7.0,channel=2.0,loc='#C8C6B4',flank=-1,first=12,gap=600,decal=2,decal_len=0.62*DEC[2][2],decal_h=0.62,ink='#6E6E66',ink_a=0.75,film100=True)
    ex=rt.rubber(L,x=19.5,z=-4,length=600,decal=-1)
    return [plus,xl,ultra,ex]
def lights_front(s=1.0):
    return [rt.rect_light([-40,210,240],[0,0,-30],120,80,[5.0*s,5.0*s,5.2*s],vis=0.0),
            rt.rect_light([-150,34,-220],[0,6,-220],300,16,[2.8*s,3.0*s,3.6*s],vis=0.0),
            rt.rect_light([150,34,-220],[0,6,-220],300,16,[2.4*s,2.6*s,3.3*s],vis=0.0),
            rt.rect_light([0,240,-300],[0,0,-80],260,60,[2.2*s,2.3*s,2.7*s],vis=0.0),
            rt.rect_light([0,9,170],[0,2,0],70,14,[4.2*s,4.2*s,4.3*s],vis=0.0)]              # low, in front: lights the cut ends face-on
def lineup(w=1600,h=900,spp=192):
    pos=[-7.5,24.0,68.0]
    return rt.build_cfg('head_products',w,h,lineup_objs(),L,DEC,dict(pos=pos,tgt=H.look(pos,13.0),fov=27),lights_front(),spp=spp,lens=0.8,focus=70.0,floor_lights=0.0,
                        glow=(0.30,0.34,0.48,3.0),glow_band=(0.015,0.06,0.13,0.24),**P.STUDIO)
TCAM=dict(pos=[-0.7,4.6,30.0],tgt=[-0.7,0.75,0.0],fov=19.0)
def technical(w=1600,h=900,spp=192):
    o=[rt.strip(L,'yellow',x=0,z=0,length=600,flank=1,first=40,gap=600)]
    return rt.build_cfg('head_technical',w,h,o,L,DEC,TCAM,lights_front(),spp=spp,lens=0.55,focus=30.0,floor_lights=0.0,glow=(0.30,0.34,0.48,3.0),glow_band=(0.015,0.06,0.13,0.24),**P.STUDIO)
def project(cam,w,h,P3):
    pos=np.array(cam['pos'],float); f=np.array(cam['tgt'],float)-pos; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); u=np.cross(r,f)
    d=np.asarray(P3,float)-pos; z=d@f; t=math.tan(math.radians(cam['fov'])/2)
    return np.array([w/2+(d@r)/z/t*(h/2), h/2-(d@u)/z/t*(h/2)])
def dims(im, cam=TCAM, hh=0.60, c=0.95):
    """Draw the two dimensions the size finder talks about on the cut end: a = channel width, b = depth."""
    w,h=im.size; S=4; big=Image.new('RGBA',(w*S,h*S),(0,0,0,0)); d=ImageDraw.Draw(big)
    lift=hh+0.255; pr=lambda x,y: project(cam,w,h,[x,y+lift,0.0])*S
    white=(255,255,255,235); red=(255,122,94,255); lw=int(2.2*S)
    font=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf',int(30*S))
    # a: under the strip, between the two channel walls
    yb=-hh-0.255; a0=pr(-c,yb-0.95); a1=pr(c,yb-0.95)
    for x in (-c,c): d.line([tuple(pr(x,yb-0.18)),tuple(pr(x,yb-1.15))],fill=white,width=lw)
    d.line([tuple(a0),tuple(a1)],fill=white,width=lw)
    for p,s in ((a0,1),(a1,-1)): d.polygon([tuple(p),(p[0]+s*14*S,p[1]-6*S),(p[0]+s*14*S,p[1]+6*S)],fill=white)
    m=(a0+a1)/2; d.text((m[0],m[1]+26*S),'a',font=font,fill=white,anchor='mm')
    # b: at the right, from the Mylar up to the plateau
    xb=5.0; b0=pr(xb+1.15,-hh); b1=pr(xb+1.15,0.0)
    for y in (-hh,0.0): d.line([tuple(pr(xb+0.25,y)),tuple(pr(xb+1.4,y))],fill=red,width=lw)
    d.line([tuple(b0),tuple(b1)],fill=red,width=lw)
    mb=(b0+b1)/2; d.text((mb[0]+30*S,mb[1]),'b',font=font,fill=red,anchor='mm')
    big=big.resize((w,h),Image.LANCZOS); out=im.convert('RGBA'); out.alpha_composite(big); return out.convert('RGB')
if __name__=='__main__':
    names=sys.argv[1].split(','); scale=float(sys.argv[2]); spp=int(sys.argv[3])
    cf=[]
    if 'products' in names: cf.append(lineup(int(1600*scale),int(900*scale),spp))
    if 'technical' in names: cf.append(technical(int(1600*scale),int(900*scale),spp))
    res=rt.render(cf)
    for n in names:
        im=Image.fromarray(P.finish(res['head_'+n][0]))
        if n=='technical': im=dims(im)
        im.save(rt.OUT+'/head_%s.png'%n)
