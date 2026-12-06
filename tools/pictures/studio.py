import os
# White studio pictures: the product close up on a white ground, lifted a few millimetres so it throws a soft shadow.
# Straight strips, exact profile, real colours (claude/MATRIX_PROFILE.md). The look follows the Phoenix+ picture Chris likes
# on the old site (grey locator with the dark name on its flank, vivid PVC, white ground, soft shadow), drawn fresh from our own profile.
import rt, numpy as np, sys, math, cv2
from PIL import Image
L = rt.Layers()
DEC = rt.decal_layers([dict(kind='phoenix_plus'), dict(kind='phoenix_xl'),
                       dict(kind='text', text='ULTRA SR GREEN 2.0mm', var=(rt.F_ROBOTO, dict(wght=600, wdth=78)), track=0.03),      # Chris, 6 Dec 2026: this is what the locator says (name, colour, channel width)
                       dict(kind='text', text='EXCEED RUBBER 7.00MM X 5.00MM', var=(rt.F_ROBOTO, dict(wght=500, wdth=85)), track=0.04)])
ASP = DEC[2]
WHITE = 1.1                      # backdrop and floor: maps to pure white in grade_hi()
SITE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')) + '/'
TMP = rt.OUT + '/'

def room(amb=0.34, mirror=0.0, env_top=(0.30, 0.32, 0.36), env_bot=(0.04, 0.045, 0.055), sky=(0.34, 0.35, 0.37), gnd=(0.25, 0.25, 0.26), cool=0.05, cut=0.17):
    return dict(floor=dict(col=[WHITE] * 3, rough=0.10, f0=0.04, fog=30.0), bg=dict(top=[WHITE] * 3, bot=[WHITE] * 3), amb=dict(sky=list(sky), gnd=list(gnd)),
                catch=dict(on=1.0, amb=amb, mirror=mirror, floor_ao=1.0), env=dict(on=1.0, top=list(env_top), bot=list(env_bot), pow=0.6, cool=cool, cut=cut))

def lights(key=10.0, front=4.6, side=2.6, panel=3.5, lift=3.5, pang=57.0, pspan=4.5, pdist=100.0):
    """pang: where the long panel sits, in degrees above level as seen across the strip from the PVC slope on the camera's side.
    A flat surface there mirrors the locator and stays deep; the slope tips just enough to catch the panel, so the slope shows as a slope."""
    y = lift; a = math.radians(pang); px, py = -4.0 + pdist * math.cos(a), 2.0 + y + pdist * math.sin(a)
    return [rt.rect_light([68, 56 + y, -72], [0, y, -8], 55, 30, [key, key, key * 1.02], vis=0.0),                   # key: behind and above on the far side, so the locator shades the PVC in front of it and the shadow falls towards the camera
            rt.rect_light([-25, 20 + y, 105], [0, 2 + y, -5], 60, 26, [front, front, front * 1.02], vis=0.0),         # low, in front of the cut end: makes the end face the lightest side
            rt.rect_light([-62, 30 + y, 8], [0, 2 + y, -6], 22, 16, [side, side, side * 1.03], vis=0.0),              # from the side the name is on: lifts the flank
            rt.rect_light([px, py, -420], [-4.0, 2.0 + y, -420], 520, pdist * math.tan(math.radians(pspan)), [panel, panel, panel * 1.04], vis=1.0, dif=0.0)]   # the long panel, seen only in the gloss

def obj(which, lift=1.6, length=520, first=None):
    if which == 'plus':   o = rt.strip(L, 'blue', length=length, flank=-1, first=5.5 if first is None else first, gap=600, decal=0, decal_len=1.62 * ASP[0], decal_h=1.62, ink='#1B1C20', ink_a=0.94)
    elif which == 'xl':   o = rt.strip(L, 'red', length=length, base=12.0, flank=-1, first=5.5 if first is None else first, gap=600, decal=1, decal_len=1.62 * ASP[1], decal_h=1.62, ink='#1B1C20', ink_a=0.94)
    elif which == 'ultra': o = rt.strip(L, 'green', hh=0.60, length=length, base=7.0, channel=2.0, loc='#C8C6B4', flank=-1, first=6.5 if first is None else first, gap=600, decal=2, decal_len=0.90 * ASP[2], decal_h=0.90, ink='#4B4C46', ink_a=0.93, film100=True)
    elif which == 'exceed':
        o = rt.rubber(L, length=length, decal=3, decal_len=2.0 * ASP[3], decal_h=2.0, first=length - 6.5 - 2.0 * ASP[3] - 3 * 150, gap=150, yc=3.7, ink='#2E3036', ink_a=0.9); o['P0'][2] = -float(length); o['P0'][3] = math.pi
    o['P0'][1] += lift; return o

def camera(az=36.0, el=18.0, dist=20.0, aim=(-1.0, 0.5, -4.8), fov=35.0, lift=1.6, roll=-8.0):
    """az: degrees off the strip's axis, on the side the name is printed; el: degrees above level."""
    a, e = math.radians(az), math.radians(el); t = np.array(aim, float) + [0, lift, 0]
    pos = t + dist * np.array([-math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(pos=pos.tolist(), tgt=t.tolist(), fov=fov, roll=roll)

# each range in the same studio, framed so the product fills the picture the same way
GEO = {'plus': dict(base=10.0, channel=1.9, hh=0.40), 'xl': dict(base=12.0, channel=1.9, hh=0.50), 'ultra': dict(base=7.0, channel=2.0, hh=0.60, film=0.100)}
FRAME = {'plus':   dict(cam=dict(), light=dict()),
         'xl':     dict(cam=dict(dist=21.8, aim=(-1.3, 0.5, -5.2)), light=dict()),
         'ultra':  dict(cam=dict(dist=17.6, aim=(-0.6, 0.65, -4.1)), light=dict(), focus=(-1.0, 1.7, -4.4)),
         'exceed': dict(cam=dict(dist=36.0, aim=(0.0, 2.7, -9.5), el=17.0), light=dict(key=6.4, front=3.9, side=2.5, panel=0.0), focus=(-2.5, 3.6, -11.0))}
def slope_catch(which, cam, lift):
    """Where a long light must sit, seen across the strip, for the PVC slope on the camera's side to mirror it: (degrees above level, half the spread across the slope)."""
    g = GEO[which]; b, c, hh = g['base'] / 2, g['channel'] / 2, g['hh']; pl = c + 1.75; y0 = hh + g.get('film', 0.075) + 0.18 + lift; t = math.atan2(hh - 0.05, b - pl)
    out = []
    for x, y in ((-pl - 0.25 * (b - pl), y0 - 0.25 * (hh - 0.05)), (-b + 0.1, y0 - hh + 0.06)):
        v = math.atan2(cam['pos'][1] - y, -(cam['pos'][0] - x)); out.append(math.degrees(v + 2 * t))                # mirror the sight line in the slope: measured from level on the far side, past upright onto the camera's side
    return 0.5 * (out[0] + out[1]), 0.5 * abs(out[1] - out[0])
def cfg(which, w=1500, h=1000, spp=160, cam=None, name=None, lens=0.10, lift=1.6, light=None, rm=None, focus=None, first=None, gloss=(1.0, 0.32, 0.5, 1.12)):
    fr = FRAME[which]; ck = dict(fr['cam']); ck.update(cam or {}); c = camera(lift=lift, **ck); lk = dict(fr['light']); lk.update(light or {})
    if which in GEO and 'pang' not in lk: pa, sp = slope_catch(which, c, lift); lk['pang'] = pa; lk['pspan'] = max(3.0, sp * 0.9)
    if focus is None: fp = np.array(fr.get('focus', (-1.2, 1.6, -5.0)), float) + [0, lift, 0]; focus = float(np.linalg.norm(np.array(c['pos']) - fp))      # sharp on the name and the cut end
    return rt.build_cfg(name or ('st_' + which), w, h, [obj(which, lift, first=first)], L, DEC, c, lights(lift=lift, **lk), spp=spp, lens=lens * (1.5 if which == 'exceed' else 1.0), focus=focus,
                        floor_lights=0.0, glow=(0, 0, 0, 2.0), clamp=14.0, loc_gloss=gloss, **(rm or room()))

# the close views for the home page list: the same studio, nearer and more end-on, so the section is the subject
THUMB = {'plus':   dict(az=24.0, el=13.0, dist=15.0, aim=(-0.9, 0.9, -1.6), fov=36.0, roll=-5.0),
         'xl':     dict(az=24.0, el=13.0, dist=16.6, aim=(-1.2, 0.9, -1.8), fov=36.0, roll=-5.0),
         'ultra':  dict(az=24.0, el=13.0, dist=13.2, aim=(-0.6, 1.0, -1.4), fov=36.0, roll=-5.0),
         'exceed': dict(az=26.0, el=14.0, dist=24.0, aim=(-0.2, 3.0, -3.0), fov=36.0, roll=-5.0)}
def thumb(which, w=640, h=480, spp=160, name=None, lift=1.6, lens=0.06):
    fr = FRAME[which]; c = camera(lift=lift, **THUMB[which]); lk = dict(fr['light']); lk['panel'] = lk.get('panel', 3.5) * 0.5        # seen this nearly end-on the gloss is stronger, so less light in it
    if which in GEO: pa, sp = slope_catch(which, c, lift); lk['pang'] = pa; lk['pspan'] = max(3.0, sp * 0.9)
    focus = float(np.linalg.norm(np.array(c['pos']) - (np.array([-0.5, 3.0 if which == 'exceed' else 1.2, -0.6]) + [0, lift, 0])))
    return rt.build_cfg(name or ('stt_' + which), w, h, [obj(which, lift)], L, DEC, c, lights(lift=lift, **lk), spp=spp, lens=lens, focus=focus,
                        floor_lights=0.0, glow=(0, 0, 0, 2.0), clamp=14.0, loc_gloss=(1.0, 0.32, 0.5, 1.12), **room())

def grade_hi(img, exposure=1.0, sat=1.10, contrast=0.10, bloom=0.05, sharpen=0.5):
    """Display-linear with a short shoulder: the backdrop (WHITE) lands on pure white, colours stay as lit."""
    x = np.maximum(img.astype(np.float32) * exposure, 0); H, W = x.shape[:2]
    hi = np.maximum(x - 1.25, 0); x = x + bloom * (cv2.GaussianBlur(hi, (0, 0), H / 110.0) + 0.6 * cv2.GaussianBlur(hi, (0, 0), H / 30.0))
    u = np.clip((x - 0.9) / 0.2, 0, 1); y = np.where(x <= 0.9, x, 0.9 + 0.1 * (1 - (1 - u) ** 2))
    s = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - 0.055)
    if sat != 1.0: l = (s * [0.2126, 0.7152, 0.0722]).sum(2, keepdims=True); s = l + (s - l) * sat
    if contrast: s = np.clip(s, 0, 1); s = s + contrast * (s * s * (3 - 2 * s) - s)
    if sharpen: s = s + sharpen * (s - cv2.GaussianBlur(s, (0, 0), 1.0))
    s = np.clip(s, 0, 1); a = s * 255.0
    d = (np.random.default_rng(3).random(a.shape[:2])[..., None] - 0.5) * 0.9; a = np.where(a.min(2, keepdims=True) > 252.5, a, a + d)   # no grain in the white
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)

NAMES = {'plus': 'phoenix-plus', 'xl': 'phoenix-xl', 'ultra': 'ultra-sr', 'exceed': 'exceed-rubber'}
def finals(what=('plates', 'thumbs')):
    cf = []
    if 'plates' in what: cf += [cfg(n, 1500, 1000, 200, name='stp_' + n) for n in NAMES]
    if 'thumbs' in what: cf += [thumb(n, 640, 480, 160) for n in NAMES]
    return cf
def save_site():
    """Grade the kept linear renders (out/stp_*.npy, out/stt_*.npy) and write the site's JPEGs and the link-preview card. Nothing here re-renders."""
    import os
    from PIL import ImageDraw
    for k, v in NAMES.items():
        for src, dst, q in (('out/stp_%s.npy' % k, 'range-%s.jpg' % v, 88), ('out/stt_%s.npy' % k, 'thumb-%s.jpg' % v, 86)):
            Image.fromarray(grade_hi(np.load(os.path.join(rt.HERE, src)))).save(SITE + dst, quality=q, optimize=True, progressive=True); print(dst, os.path.getsize(SITE + dst) // 1024, 'KB')
    # the link preview keeps its layout and words; only the picture card (430 x 330 at 690,150, corners 16) is replaced
    og = Image.open(SITE + 'og-image.png').convert('RGB'); x0, y0, w, h = 690, 150, 430, 330
    src = Image.fromarray(grade_hi(np.load(os.path.join(rt.HERE, 'out/stp_plus.npy')))); cw = int(round(src.height * w / h)); crop = src.crop((170, 0, 170 + cw, src.height)).resize((w, h), Image.LANCZOS)
    mask = Image.new('L', (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=16, fill=255); og.paste(crop, (x0, y0), mask); og.save(SITE + 'og-image.png', optimize=True); print('og-image.png')

if __name__ == '__main__':
    names = sys.argv[1].split(','); scale = float(sys.argv[2]); spp = int(sys.argv[3])
    res = rt.render([cfg(n, int(1500 * scale), int(1000 * scale), spp) for n in names])
    for n in names: Image.fromarray(grade_hi(res['st_' + n][0])).save(TMP + 'st_%s.png' % n)
