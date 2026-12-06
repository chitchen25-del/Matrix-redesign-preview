# Render everything at final quality, then write the site's pictures.
#   python3 final.py            every picture
#   python3 final.py plates     the four range pictures       python3 final.py thumbs    the four close views
#   python3 final.py hero       the home hero, both framings  python3 final.py heads     the two page openings
#   python3 final.py save       write the JPEGs again from the kept renders, without rendering
# Needs Python with numpy, scipy, matplotlib, opencv, Pillow and playwright, and Chrome (set CHROME to its path if it is not /usr/bin/google-chrome).
# The fonts for the print on the locator are Roboto (variable) and Crimson Text; rt.py has the paths.
import sys, rt, studio as S, dark as D
what = sys.argv[1:] or ['plates', 'thumbs', 'hero', 'heads']
if what != ['save']:
    cfgs = S.finals([w for w in what if w in ('plates', 'thumbs')])
    if 'hero' in what: cfgs += [D.hero_m(1170, 900, 200), D.hero_d(2000, 1250, 160)]
    if 'heads' in what: cfgs += [D.head_products(1600, 900, 192), D.head_technical(1600, 900, 192)]
    rt.render(cfgs)
S.save_site(); D.save_site()
