# Render everything at final quality, then write the site's pictures.
#   python3 final.py            every picture
#   python3 final.py plates     just the four range pictures and their close views
# Needs Python with numpy, scipy, matplotlib, opencv, Pillow and playwright, and Chrome (set CHROME to its path if it is not /usr/bin/google-chrome).
# Linear results are kept in out/*.npy, so `python3 grade.py plates,hero,heads` can re-grade without rendering again.
import sys, rt, heroimg as H, plates as P, heads as HD, subprocess
what=sys.argv[1:] or ['plates','hero','heads']
cfgs=[]
if 'plates' in what:
    for n in ('plus','xl','ultra','exceed'): cfgs += [P.cfg(n,1500,1000,192), P.cfg(n,640,480,160,thumb=True)]
if 'hero' in what: cfgs += [H.mobile(1170,900,224), H.desktop(2000,1334,224)]
if 'heads' in what: cfgs += [HD.lineup(1600,900,192), HD.technical(1600,900,192)]
rt.render(cfgs)
subprocess.run([sys.executable,'grade.py',','.join(what)],check=True)
