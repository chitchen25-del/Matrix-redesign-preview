import os
# Small vector marks cut from the exact locator outline (same geometry as the renders).
import numpy as np, geom
SITE=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/'
def rdp(P, eps):
    P=np.asarray(P); keep=np.zeros(len(P),bool); keep[0]=keep[-1]=True; st=[(0,len(P)-1)]
    while st:
        a,b=st.pop()
        if b<=a+1: continue
        ab=P[b]-P[a]; L=np.hypot(*ab)
        d=np.abs(ab[0]*(P[a+1:b,1]-P[a,1])-ab[1]*(P[a+1:b,0]-P[a,0]))/L if L>1e-12 else np.hypot(*(P[a+1:b]-P[a]).T)
        i=int(np.argmax(d))
        if d[i]>eps: k=a+1+i; keep[k]=True; st+=[(a,k),(k,b)]
    return P[keep]
def closed_simplify(P, eps):
    i=int(np.argmin(P[:,1])); Q=np.vstack([P[i:],P[:i+1]]); return rdp(Q,eps)[:-1]
def path(P, sx, sy, ox, oy, dec=1):
    f=lambda v: ('%.*f'%(dec,v)).rstrip('0').rstrip('.')
    return 'M'+' L'.join(f((x-ox)*sx)+' '+f((oy-y)*sy) for x,y in P)+'Z'
hh, ch = 0.60, 1.90; c=ch/2; pl=c+1.75
loc=closed_simplify(geom.locator_poly(hh, ch), 0.006); print('locator pts',len(loc))
# --- tracker mark: locator on the two PVC plateaus (viewBox in 0.01 mm)
x0,x1,y0,y1=-2.95,2.95,-hh,2.96; S=100
bars=[np.array([[-2.95,-hh],[-2.95,-0.02],[-c,-0.02],[-c,-hh]]), np.array([[c,-hh],[c,-0.02],[2.95,-0.02],[2.95,-hh]])]
d=path(loc,S,S,x0,y1)+' '+' '.join(path(b,S,S,x0,y1) for b in bars)
svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"><path d="%s"/></svg>'%(round((x1-x0)*S),round((y1-y0)*S),d)
open(SITE+'profile-mark.svg','w').write(svg); print('mark bytes',len(svg),'viewBox',round((x1-x0)*S),round((y1-y0)*S))
# --- line drawing of the whole cross-section, for the dark page openings
x0,x1,y0,y1=-7.0,5.5,-hh-0.33,3.05
pvcL=np.array([[-5,-hh],[-5,-hh+0.05],[-pl,0],[-c,0],[-c,-hh]]); pvcR=np.array([[c,-hh],[c,0],[pl,0],[5,-hh+0.05],[5,-hh]])
myl=np.array([[-5,-hh-0.075],[-5,-hh],[5,-hh],[5,-hh-0.075]]); tape=np.array([[-5,-hh-0.175],[-5,-hh-0.075],[5,-hh-0.075],[5,-hh-0.175]]); liner=np.array([[-6.5,-hh-0.255],[-6.5,-hh-0.175],[5,-hh-0.175],[5,-hh-0.255]])
W=round((x1-x0)*S); H=round((y1-y0)*S)
svg=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" fill="none" stroke="#fff" stroke-linejoin="round">'
     '<path stroke-opacity=".13" stroke-width="3.2" d="%s"/><path stroke-opacity=".09" stroke-width="2.6" d="%s %s"/><path stroke-opacity=".07" stroke-width="2" d="%s %s %s"/></svg>')%(
     W,H,path(loc,S,S,x0,y1),path(pvcL,S,S,x0,y1),path(pvcR,S,S,x0,y1),path(myl,S,S,x0,y1),path(tape,S,S,x0,y1),path(liner,S,S,x0,y1))
open(SITE+'profile-outline.svg','w').write(svg); print('outline bytes',len(svg),'viewBox',W,H)
np.save('loc_simple.npy',loc)
