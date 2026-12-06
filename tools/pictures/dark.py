# Dark-studio pictures: the home hero (five best sellers) and the page openings, lit the same way as the white range pictures
# (key from behind, low fill on the cut ends, a long panel the PVC slope catches) but on the site's dark navy, standing on a glossy floor.
# The camera stands on the side WITHOUT the liner tab, so the lanes of colour read cleanly; the name is printed on that flank.
import rt, studio as S, numpy as np, sys, math, cv2
from PIL import Image
L = S.L; DEC = S.DEC; ASP = S.ASP
VOID = rt.srgb2lin([7, 12, 34])
INK = dict(ink='#17181C', ink_a=0.95)

def room(rough=0.13, fog=520.0, sky=(0.20, 0.22, 0.28), gnd=(0.07, 0.08, 0.11), floor=(0.0075, 0.013, 0.050), cut=0.17):
    return dict(floor=dict(col=list(floor), rough=rough, f0=0.06, fog=fog), bg=dict(top=VOID.tolist(), bot=VOID.tolist()), amb=dict(sky=list(sky), gnd=list(gnd)), env=dict(on=0.0, cut=cut))

def cam(az=34.0, el=16.0, dist=40.0, aim=(0.0, 1.0, 0.0), fov=34.0, roll=0.0, side=+1):
    """az: degrees off the strips' axis; side +1 = camera on the +x side (no liner tab in view)."""
    a, e = math.radians(az), math.radians(el); t = np.array(aim, float)
    pos = t + dist * np.array([side * math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    return dict(pos=pos.tolist(), tgt=t.tolist(), fov=fov, roll=roll)

def rig(c, near_x, hh=0.40, base=10.0, channel=1.9, key=7.5, front=4.2, side_l=2.2, panel=3.0, span=110.0, side=+1, wall=0.0, pspan=5.0):
    """Lights for a row of strips. near_x: centre of the strip nearest the camera (its slope is the one that catches the panel)."""
    s = side; b, ch = base / 2, channel / 2; pl = ch + 1.75; t = math.atan2(hh - 0.05, b - pl); y0 = hh + 0.255
    x = near_x + s * (pl + 0.5 * (b - pl)); v = math.atan2(c['pos'][1] - (y0 - 0.5 * (hh - 0.05)), s * (c['pos'][0] - x)); pa = v + 2 * t      # where the nearest slope mirrors
    px, py = x - s * 100 * math.cos(pa), y0 + 100 * math.sin(pa)
    ls = [rt.rect_light([-s * 1.25 * span, 0.95 * span, -1.3 * span], [0, 0, -0.2 * span], span, 0.5 * span, [key, key, key * 1.02], vis=0.0),          # key: behind, above, on the far side
          rt.rect_light([s * 0.35 * span, 26, 1.55 * span], [0, 3, 0], 0.9 * span, 0.3 * span, [front, front, front * 1.02], vis=0.0),                  # low, in front of the cut ends
          rt.rect_light([s * 1.2 * span, 46, 0.3 * span], [0, 2, -0.1 * span], 0.42 * span, 0.32 * span, [side_l, side_l, side_l * 1.03], vis=0.0),     # from the camera's side: lifts the flanks with the names on
          rt.rect_light([px, py, -420], [x, y0, -420], 520, 100 * math.tan(math.radians(pspan)), [panel, panel, panel * 1.04], vis=1.0, dif=0.0)]          # long panel the nearest slope catches
    if wall > 0: ls.append(rt.rect_light([-s * 2.2 * span, 0.7 * span, -2.0 * span], [0, 5, -span], 2.0 * span, 0.55 * span, [wall, wall, wall * 1.08], vis=1.0, dif=0.0))   # a soft wall of light far behind: the gloss of the floor and the far strips pick it up
    return ls

COLS = ['blue', 'red', 'yellow', 'orange', 'green']
def five(pitch=16.0, stag=4.0, length=750, side=+1, first=5.5, gap=140):
    """Five best sellers, blue nearest the camera, each cut end a little further forward than the one before so the row runs across the picture."""
    out = []
    for i, col in enumerate(COLS):
        out.append(rt.strip(L, col, x=side * (2 - i) * pitch, z=i * stag, length=length, flank=side, first=first, gap=gap, decal=0, decal_len=1.62 * ASP[0], decal_h=1.62, **INK))
    return out

def build(name, w, h, objs, c, lights, spp=160, lens=0.25, focus_at=(0, 2, 0), rm=None, glow=(0.16, 0.19, 0.30, 2.0), glow_band=(0.01, 0.05, 0.12, 0.26), floor_lights=0.0, gloss=(1.0, 0.32, 0.8, 1.12)):
    focus = float(np.linalg.norm(np.array(c['pos']) - np.array(focus_at, float)))
    return rt.build_cfg(name, w, h, objs, L, DEC, c, lights, spp=spp, lens=lens, focus=focus, floor_lights=floor_lights, glow=glow, glow_band=glow_band, clamp=14.0, loc_gloss=gloss, **(rm or room()))

def grade_dark(img, exposure=1.0, bloom=0.10, sat=1.08, contrast=0.12, vig=0.0, fade_top=0.0, fade_bottom=0.0, fade_left=0.0, bottom_to=None, sharpen=0.4):
    x = np.maximum(img.astype(np.float32) * exposure, 0); H, W = x.shape[:2]
    hi = np.maximum(x - 1.0, 0); x = x + bloom * (cv2.GaussianBlur(hi, (0, 0), H / 90.0) + 0.6 * cv2.GaussianBlur(hi, (0, 0), H / 26.0))
    u = np.clip((x - 0.8) / 0.6, 0, 1); y = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - (1 - u) ** 3))          # straight to 0.8, then a soft shoulder: colours stay as lit
    s = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - 0.055)
    if sat != 1.0: l = (s * [0.2126, 0.7152, 0.0722]).sum(2, keepdims=True); s = l + (s - l) * sat
    if contrast: s = np.clip(s, 0, 1); s = s + contrast * (s * s * (3 - 2 * s) - s)
    if sharpen: s = s + sharpen * (s - cv2.GaussianBlur(s, (0, 0), 1.0))
    void = np.array([7, 12, 34]) / 255.0; s = np.clip(s, 0, 1)
    if vig: yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / 1.414; t = (np.clip((r - 0.42) / 0.58, 0, 1) ** 2 * vig)[..., None]; s = s * (1 - t) + void * t
    yl = np.linspace(0, 1, H)[:, None, None]; xl = np.linspace(0, 1, W)[None, :, None]
    if fade_top > 0: k = np.clip(yl / fade_top, 0, 1); k = k * k * (3 - 2 * k); s = void + (s - void) * k
    if fade_bottom > 0: tgt = void if bottom_to is None else np.array(bottom_to) / 255.0; k = np.clip((1 - yl) / fade_bottom, 0, 1); k = k * k * (3 - 2 * k); s = tgt + (s - tgt) * k
    if fade_left > 0: k = np.clip(xl / fade_left, 0, 1); k = k * k * (3 - 2 * k); s = void + (s - void) * k
    return rt.to8(np.clip(s, 0, 1))

# ------------------------------------------------------------------ the pictures
def hero_d(w=2000, h=1250, spp=200, name='dk_hero_d', pitch=14.0, stag=0.0, wall=0.0, panel=0.0, pspan=5.0, **kw):
    c = cam(**dict(dict(az=28.0, el=22.0, dist=76.0, aim=(2.0, 11.0, -6.0), fov=38.0), **kw))
    return build(name, w, h, five(pitch, stag), c, rig(c, near_x=2 * pitch, wall=wall, panel=panel, pspan=pspan), spp=spp, lens=0.18, focus_at=(2 * pitch - 6, 2, -4))
def hero_m(w=1170, h=900, spp=200, name='dk_hero_m', pitch=13.5, stag=0.0, wall=0.0, panel=0.0, pspan=5.0, **kw):
    c = cam(**dict(dict(az=31.0, el=22.0, dist=76.0, aim=(5.0, -4.0, -6.0), fov=38.0), **kw))
    return build(name, w, h, five(pitch, stag), c, rig(c, near_x=2 * pitch, wall=wall, panel=panel, pspan=pspan), spp=spp, lens=0.18, focus_at=(2 * pitch - 6, 2, -4))

NAVY = rt.srgb2lin([17, 26, 69])
def navy_room(**kw):
    """The page-opening band is the site's dark navy (#111A45): floor and backdrop are that colour, so the picture melts into the band."""
    r = room(**kw); r['bg'] = dict(top=(NAVY * 0.92).tolist(), bot=NAVY.tolist()); r['floor']['col'] = (NAVY * 0.55).tolist(); return r
def lineup_objs(stag=-3.0):
    """The four ranges side by side, Phoenix+ nearest the camera (which stands on the +x side)."""
    plus = rt.strip(L, 'blue', x=22.0, z=0.0, length=600, flank=+1, first=5.5, gap=600, decal=0, decal_len=1.62 * ASP[0], decal_h=1.62, **INK)
    xl = rt.strip(L, 'red', x=6.0, z=stag, length=600, base=12.0, flank=+1, first=5.5, gap=600, decal=1, decal_len=1.62 * ASP[1], decal_h=1.62, **INK)
    ultra = rt.strip(L, 'green', hh=0.60, x=-8.5, z=2 * stag, length=600, base=7.0, channel=2.0, loc='#C8C6B4', flank=+1, first=6.0, gap=600, decal=2, decal_len=0.90 * ASP[2], decal_h=0.90, ink='#4B4C46', ink_a=0.93, film100=True)
    ex = rt.rubber(L, x=-19.5, z=3 * stag, length=600, decal=3, decal_len=2.0 * ASP[3], decal_h=2.0, first=7.0, gap=600, yc=3.7, ink='#2E3036', ink_a=0.9)
    return [plus, xl, ultra, ex]
def head_products(w=1600, h=900, spp=200, name='dk_head_products', **kw):
    c = cam(**dict(dict(az=28.0, el=22.0, dist=76.0, aim=(-4.0, 0.0, -8.0), fov=34.0), **kw))
    return build(name, w, h, lineup_objs(), c, rig(c, near_x=22.0, panel=0.0, span=100.0), spp=spp, lens=0.16, focus_at=(14, 2, -3), rm=navy_room(), glow=(0.10, 0.12, 0.2, 2.0))
TCAM = dict(pos=[-0.7, 4.6, 30.0], tgt=[-0.7, 0.75, 0.0], fov=19.0)
def head_technical(w=1600, h=900, spp=200, name='dk_head_technical'):
    o = [rt.strip(L, 'yellow', x=0, z=0, length=600, flank=1, first=40, gap=600, decal=0, decal_len=1.62 * ASP[0], decal_h=1.62, **INK)]
    ls = [rt.rect_light([-90, 110, -150], [0, 0, -30], 110, 55, [7.0, 7.0, 7.1], vis=0.0),                 # behind and above: rims the top of the locator and lights the PVC as it runs away
          rt.rect_light([-30, 26, 150], [0, 2, 0], 80, 30, [4.6, 4.6, 4.7], vis=0.0),                      # low in front: the cut face
          rt.rect_light([70, 40, 90], [0, 2, 0], 40, 30, [1.6, 1.6, 1.7], vis=0.0)]
    return build(name, w, h, o, TCAM, ls, spp=spp, lens=0.5, focus_at=(-0.7, 0.75, 0.0), rm=navy_room(), glow=(0.10, 0.12, 0.2, 2.0))

def project(c, w, h, P3):
    pos = np.array(c['pos'], float); f = np.array(c['tgt'], float) - pos; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    d = np.asarray(P3, float) - pos; z = d @ f; t = math.tan(math.radians(c['fov']) / 2)
    return np.array([w / 2 + (d @ r) / z / t * (h / 2), h / 2 - (d @ u) / z / t * (h / 2)])
def dims(im, c=TCAM, hh=0.60, ch=0.95):
    """Draw the two dimensions the size finder talks about on the cut end: a = channel width, b = depth."""
    from PIL import ImageDraw, ImageFont
    w, h = im.size; SS = 4; big = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    lift = hh + 0.255; pr = lambda x, y: project(c, w, h, [x, y + lift, 0.0]) * SS
    white = (255, 255, 255, 235); red = (255, 122, 94, 255); lw = int(2.2 * SS)
    font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', int(30 * SS))
    yb = -hh - 0.255; a0 = pr(-ch, yb - 0.95); a1 = pr(ch, yb - 0.95)                      # a: under the strip, between the two channel walls
    for x in (-ch, ch): d.line([tuple(pr(x, yb - 0.18)), tuple(pr(x, yb - 1.15))], fill=white, width=lw)
    d.line([tuple(a0), tuple(a1)], fill=white, width=lw)
    for p, s in ((a0, 1), (a1, -1)): d.polygon([tuple(p), (p[0] + s * 14 * SS, p[1] - 6 * SS), (p[0] + s * 14 * SS, p[1] + 6 * SS)], fill=white)
    m = (a0 + a1) / 2; d.text((m[0], m[1] + 26 * SS), 'a', font=font, fill=white, anchor='mm')
    xb = 5.0; b0 = pr(xb + 1.15, -hh); b1 = pr(xb + 1.15, 0.0)                            # b: at the right, from the film up to the plateau
    for y in (-hh, 0.0): d.line([tuple(pr(xb + 0.25, y)), tuple(pr(xb + 1.4, y))], fill=red, width=lw)
    d.line([tuple(b0), tuple(b1)], fill=red, width=lw)
    mb = (b0 + b1) / 2; d.text((mb[0] + 30 * SS, mb[1]), 'b', font=font, fill=red, anchor='mm')
    big = big.resize((w, h), Image.LANCZOS); out = im.convert('RGBA'); out.alpha_composite(big); return out.convert('RGB')

def save_site():
    """Grade the kept linear renders (out/dk_*.npy) and write the site's JPEGs. Nothing here re-renders."""
    import os
    def put(arr, name, q=88):
        im = arr if isinstance(arr, Image.Image) else Image.fromarray(arr); im.save(S.SITE + name, quality=q, optimize=True, progressive=True); print(name, os.path.getsize(S.SITE + name) // 1024, 'KB')
    put(grade_dark(np.load('out/dk_hero_d.npy'), fade_top=0.14, fade_bottom=0.10, bottom_to=(17, 26, 69)), 'hero-strips.jpg')      # melts into the navy band below
    put(grade_dark(np.load('out/dk_hero_m.npy'), fade_bottom=0.30), 'hero-strips-mobile.jpg')
    put(grade_dark(np.load('out/dk_head_products.npy')), 'head-products.jpg', 86)
    put(dims(Image.fromarray(grade_dark(np.load('out/dk_head_technical.npy')))), 'head-technical.jpg', 86)

if __name__ == '__main__':
    which = sys.argv[1].split(','); scale = float(sys.argv[2]); spp = int(sys.argv[3]); cf = []
    if 'hero_d' in which: cf.append(hero_d(int(2000 * scale), int(1250 * scale), spp))
    if 'hero_d2' in which: cf.append(hero_d(int(2000 * scale), int(1250 * scale), spp, name='dk_hero_d2', pitch=14.0, stag=2.0, az=30.0, el=14.0, dist=66.0, aim=(6.0, 11.0, -4.0), fov=34.0))
    if 'hero_m' in which: cf.append(hero_m(int(1170 * scale), int(900 * scale), spp))
    if 'products' in which: cf.append(head_products(int(1600 * scale), int(900 * scale), spp))
    if 'technical' in which: cf.append(head_technical(int(1600 * scale), int(900 * scale), spp))
    if 'site' in which: save_site(); sys.exit()
    res = rt.render(cf)
    for k, (img, aux) in res.items(): Image.fromarray(grade_dark(img)).save(S.TMP + k + '.png')
