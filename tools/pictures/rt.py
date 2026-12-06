# Driver for the exact-profile product renderer (WebGL2 in headless Chrome, software GL).
import numpy as np, json, os, sys, math, time, threading, asyncio, hashlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from PIL import Image, ImageDraw, ImageFont
import geom

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'cache'); OUT = os.path.join(HERE, 'out')
os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
SW, SH = 1080, 860            # SDF layer size
DW, DH = 4096, 512            # decal layer size (print artwork is drawn at this size, not scaled up)

def srgb2lin(c):
    c = np.asarray(c, np.float64) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def hexlin(h): h = h.lstrip('#'); return srgb2lin([int(h[i:i + 2], 16) for i in (0, 2, 4)]).tolist()

# real PVC colours (claude/MATRIX_PROFILE.md section 2)
PVC = {'blue': '#1414EE', 'red': '#CC0605', 'yellow': '#F2D40A', 'orange': '#F05A0E', 'green': '#57A639'}
HEIGHT = {'blue': 0.40, 'red': 0.50, 'yellow': 0.60, 'orange': 0.70, 'green': 0.80}
LOC_GREY = '#6A6A6C'

# ---------------------------------------------------------------- SDF layers
LOC_EXT = (-2.7, -1.1, 2.7, 3.2)
class Layers:
    def __init__(self): self.keys = []; self.ext = []; self.data = []
    def locator(self, hh, box_w):
        key = ('loc', round(hh, 3), round(box_w, 3))
        if key in self.keys: return self.keys.index(key)
        fn = os.path.join(CACHE, 'loc_%0.2f_%0.2f.npy' % (hh, box_w))
        if os.path.exists(fn): sd = np.load(fn)
        else:
            P = geom.locator_poly(hh, box_w); x0, y0, x1, y1 = LOC_EXT
            sd = geom.sdf_grid(P, x0, x1, y0, y1, SW / (x1 - x0)); assert sd.shape == (SH, SW), sd.shape; np.save(fn, sd)
        self.keys.append(key); self.ext.append(LOC_EXT); self.data.append(sd); return len(self.keys) - 1
    def exceed(self, height=7.0, width=5.0):
        key = ('exc', height, width)
        if key in self.keys: return self.keys.index(key)
        ext = (-width / 2 - 0.4, -0.4, width / 2 + 0.4, height + 0.4)
        fn = os.path.join(CACHE, 'exc_%0.2f_%0.2f.npy' % (height, width))
        if os.path.exists(fn): sd = np.load(fn)
        else:
            P = geom.exceed_poly(height, width); X = np.linspace(ext[0], ext[2], SW * 2 + 1)[1::2]; Y = np.linspace(ext[1], ext[3], SH * 2 + 1)[1::2]
            from scipy.spatial import cKDTree; from matplotlib.path import Path as MPath
            GX, GY = np.meshgrid(X, Y); G = np.stack([GX.ravel(), GY.ravel()], 1); A = P; B = np.roll(P, -1, 0); n = len(A)
            _, idx = cKDTree(A).query(G); best = np.full(len(G), 1e9)
            for off in (-2, -1, 0, 1):
                j = (idx + off) % n; a = A[j]; ab = B[j] - a; ap = G - a; t = np.clip((ap * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-18), 0, 1)
                best = np.minimum(best, np.hypot(*(ap - ab * t[:, None]).T))
            ins = MPath(np.vstack([P, P[:1]])).contains_points(G); sd = np.where(ins, -best, best).astype(np.float32).reshape(SH, SW); np.save(fn, sd)
        self.keys.append(key); self.ext.append(ext); self.data.append(sd); return len(self.keys) - 1
    def pack(self):
        arr = np.stack(self.data).astype(np.float32); h = hashlib.md5(arr.tobytes()).hexdigest()[:10]; fn = 'sdf_%s.bin' % h
        p = os.path.join(CACHE, fn)
        if not os.path.exists(p): arr.tofile(p)
        return fn, len(self.data)

# ---------------------------------------------------------------- print artwork (ink alpha), one layer each
def _font(path, size): return ImageFont.truetype(path, size)
def _var(path, size, **ax):
    """A variable font at the given weight and width."""
    f = ImageFont.truetype(path, size); vals = []
    for a in f.get_variation_axes():
        nm = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
        key = 'wght' if 'eight' in nm else ('wdth' if 'idth' in nm else nm); vals.append(ax.get(key, a['default']))
    f.set_variation_by_axes(vals); return f
F_SANS_BI = '/usr/share/fonts/opentype/inter/Inter-BoldItalic.otf'
F_SANS_LI = '/usr/share/fonts/opentype/inter/Inter-MediumItalic.otf'
F_ROBOTO = '/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf'
F_ROBOTO_I = '/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto-Italic[wdth,wght].ttf'
F_SERIF_I = None
for cand in ('/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Italic.ttf', '/usr/share/fonts/truetype/crimson/CrimsonText-Italic.ttf'):
    if os.path.exists(cand): F_SERIF_I = cand
def _phoenix(suffix, cap=300):
    """'PHOENIX' in heavy condensed italic capitals, then 'plus' (or 'xl') in a light italic after it, drawn at full print resolution."""
    f = _var(F_ROBOTO_I, int(round(cap / 0.711)), wght=900, wdth=75); bb = f.getbbox('PHOENIX', anchor='ls')
    wcap = bb[2] - bb[0]; pad = int(cap * 0.16); H = int(cap * 1.6) + 2 * pad; basey = pad + int(cap * 1.08)
    size2, gap2, drop2 = (int(cap * 0.86), int(cap * 0.01), int(cap * 0.04)) if suffix == 'plus' else (int(cap * 1.55), int(cap * 0.14), int(cap * 0.06))
    f2 = _font(F_SERIF_I or F_SANS_LI, size2); w2 = int(f2.getlength(suffix)) + int(cap * 0.2); W = pad + wcap + gap2 + w2 + pad
    pil = Image.new('L', (W, H), 0); d = ImageDraw.Draw(pil)
    d.text((pad - bb[0], basey), 'PHOENIX', font=f, fill=255, anchor='ls'); d.text((pad + wcap + gap2, basey + drop2), suffix, font=f2, fill=255, anchor='ls')
    a = np.asarray(pil, np.float32) / 255; ys, xs = np.where(a > 0.2); m = int(cap * 0.05)
    return a[max(0, ys.min() - m):ys.max() + m + 1, max(0, xs.min() - m):xs.max() + m + 1]
def decal_layers(texts):
    """texts: list of dicts {kind:'phoenix_plus'|'phoenix_xl'|'text', text, font|var, track}. Returns (file, count, aspect per layer: length over height)."""
    layers = []; aspects = []
    for t in texts:
        if t['kind'] == 'phoenix_plus': a = _phoenix('plus')
        elif t['kind'] == 'phoenix_xl': a = _phoenix('xl')
        else:
            size = 330; f = _var(t['var'][0], size, **t['var'][1]) if 'var' in t else _font(t.get('font', F_SANS_LI), size); tr = t.get('track', 0.0) * size
            x = 0.0; glyphs = []
            for ch in t['text']: glyphs.append((ch, x)); x += f.getlength(ch) + tr
            pad = 40; im = Image.new('L', (int(x) + 2 * pad, int(size * 1.3) + 2 * pad), 0); d = ImageDraw.Draw(im)
            for ch, gx in glyphs: d.text((pad + gx, pad + size), ch, font=f, fill=255, anchor='ls')
            a = np.asarray(im, np.float32) / 255; ys2, xs2 = np.where(a > 0.2); a = a[max(0, ys2.min() - 14):ys2.max() + 15, max(0, xs2.min() - 14):xs2.max() + 15]
        aspects.append(a.shape[1] / a.shape[0])
        layers.append(np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((DW, DH), Image.LANCZOS)))
    arr = np.ascontiguousarray(np.stack(layers).astype(np.uint8))     # row 0 = top of the letters; the shader's v runs down from the top of the print
    h = hashlib.md5(arr.tobytes()).hexdigest()[:10]; fn = 'decal_%s.bin' % h
    if not os.path.exists(os.path.join(CACHE, fn)): arr.tofile(os.path.join(CACHE, fn))
    return fn, len(layers), aspects

# ---------------------------------------------------------------- scene objects
def strip(layers, colour='blue', x=0.0, z=0.0, yaw=0.0, length=750.0, base=10.0, channel=1.9, hh=None, pvc=None, loc=LOC_GREY,
          decal=0, decal_len=7.7, decal_h=1.6, first=10.0, gap=95.0, ink='#26282E', ink_a=0.85, flank=+1, film100=False, coat=0.55, overhang=1.5):
    hh = HEIGHT[colour] if hh is None else hh; lay = layers.locator(hh, channel)
    tm = 0.100 if film100 else 0.075
    return dict(P0=[x, hh + tm + 0.18, z, math.radians(yaw)], P1=[0.0, base / 2, hh, channel / 2], P2=[length, lay + (100 if film100 else 0), overhang, 1.75],
                P3=hexlin(pvc or PVC[colour]) + [coat], P4=hexlin(loc) + [float(decal)], P5=[decal_len, decal_h, first, gap], P6=hexlin(ink) + [ink_a], P7=[0.0, float(flank), 0.0, 0.0])
def rubber(layers, x=0.0, z=0.0, yaw=0.0, length=750.0, height=7.0, width=5.0, colour='#E9E9E4', decal=-1, decal_len=40.0, decal_h=2.4, first=14.0, gap=120.0, ink='#3A3C42', ink_a=0.8, yc=3.6):
    lay = layers.exceed(height, width)
    return dict(P0=[x, 0.0, z, math.radians(yaw)], P1=[1.0, width / 2, 0.0, 0.0], P2=[length, lay, 0.0, 0.0], P3=hexlin(colour) + [0.0], P4=[0, 0, 0, float(decal)],
                P5=[decal_len, decal_h, first, gap], P6=hexlin(ink) + [ink_a], P7=[yc, 1.0, 0.0, 0.0])
def rect_light(centre, to, half_w, half_h, radiance, roll=0.0, vis=1.0, dif=1.0):
    c = np.array(centre, float); n = np.array(to, float) - c; n /= np.linalg.norm(n)
    up = np.array([0, 1, 0.0]) if abs(n[1]) < 0.95 else np.array([0, 0, 1.0]); u = np.cross(up, n); u /= np.linalg.norm(u); v = np.cross(n, u)
    if roll: cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll)); u, v = u * cr + v * sr, -u * sr + v * cr
    return dict(pos=c.tolist(), u=(u * half_w).tolist(), v=(v * half_h).tolist(), e=list(radiance), vis=vis, dif=dif)

MAXS, MAXL = 12, 8
def build_cfg(name, w, h, objs, layers, decal, cam, lights, spp=16, tile=256, floor=None, bg=None, amb=None, steps=72, shadows=1, exposure=1.0, lens=0.0, focus=None, clamp=6.0, floor_lights=1.0, glow=(0, 0, 0, 2.0), glow_band=(0.02, 0.08, 0.16, 0.30), bars=(0.375, 0.02, 0.208, 0.018), bars_i=(0.0, 0.0), catch=None, env=None, loc_gloss=(0.0, 0.3, 1.0, 1.0)):
    pos = np.array(cam['pos'], float); tgt = np.array(cam['tgt'], float); f = tgt - pos; dist = np.linalg.norm(f); f /= dist
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    if cam.get('roll'): cr, sr = math.cos(math.radians(cam['roll'])), math.sin(math.radians(cam['roll'])); r, u = r * cr + u * sr, -r * sr + u * cr
    sdf_fn, nl = layers.pack(); dec_fn, nd, _ = decal
    pad4 = lambda rows, n: rows + [[0.0, 0.0, 0.0, 0.0]] * (n - len(rows))
    arr4 = {k: pad4([o[k[1:]] for o in objs], MAXS) for k in ('uP0', 'uP1', 'uP2', 'uP3', 'uP4', 'uP5', 'uP6', 'uP7')}
    arr4['uExt'] = pad4([list(e) for e in layers.ext], MAXL)
    while len(lights) < 8: lights = lights + [dict(pos=[0, 1e4, 0], u=[1, 0, 0], v=[0, 0, 1], e=[0, 0, 0], vis=0.0, dif=0.0)]
    fl = dict(col=[0.02, 0.025, 0.04], rough=0.16, f0=0.05, fog=900.0); fl.update(floor or {})
    b = dict(top=[0.004, 0.006, 0.014], bot=[0.012, 0.016, 0.03]); b.update(bg or {})
    a = dict(sky=[0.10, 0.11, 0.13], gnd=[0.02, 0.02, 0.025]); a.update(amb or {})
    c = dict(on=0.0, amb=0.45, mirror=0.0, floor_ao=1.0); c.update(catch or {})        # white studio: the floor only catches shadow (and a faint mirror image)
    e = dict(on=0.0, top=[0.5, 0.5, 0.5], bot=[0.3, 0.3, 0.3], pow=0.6, cool=0.0, cut=0.0); e.update(env or {})   # what the gloss on the product sees, when it is not what the camera sees
    return dict(name=name, w=w, h=h, spp=spp, tile=tile, texver='1', sdf=dict(url='/cache/' + sdf_fn, w=SW, h=SH, n=nl), decal=dict(url='/cache/' + dec_fn, w=DW, h=DH, n=nd),
                u=dict(uCamPos=pos.tolist(), uCamR=r.tolist(), uCamU=u.tolist(), uCamF=f.tolist(), uTanFov=math.tan(math.radians(cam['fov']) / 2), uFocus=float(focus or dist), uLens=float(lens),
                       uFloorCol=fl['col'], uFloor=[fl['rough'], fl['f0'], fl['fog'], 1.0], uBgTop=b['top'], uBgBot=b['bot'], uAmbSky=a['sky'], uAmbGnd=a['gnd'],
                       uSteps=float(steps), uShadowMode=float(shadows), uExposure=float(exposure), uClamp=float(clamp), uFloorLights=float(floor_lights), uGlow=list(glow), uGlowB=list(glow_band), uBars=list(bars), uBarsI=[bars_i[0], bars_i[1], 0.0, 0.0],
                       uCatch=[c['on'], c['amb'], c['mirror'], c['floor_ao']], uEnvTop=e['top'], uEnvBot=e['bot'], uEnvP=[e['on'], e['pow'], e['cool'], e['cut']], uLocGloss=list(loc_gloss)),
                ui=dict(uN=len(objs)), arr4=arr4, arr3=dict(uLPos=[l['pos'] for l in lights[:8]], uLU=[l['u'] for l in lights[:8]], uLV=[l['v'] for l in lights[:8]], uLE=[l['e'] for l in lights[:8]]), arr1=dict(uLVis=[l.get('vis', 1.0) for l in lights[:8]], uLDif=[l.get('dif', 1.0) for l in lights[:8]]))

# ---------------------------------------------------------------- local server + browser
SAVED = {}
class Hd(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        p = urlparse(self.path).path.lstrip('/'); fp = os.path.join(HERE, p)
        if not os.path.isfile(fp): self.send_response(404); self.end_headers(); return
        data = open(fp, 'rb').read(); self.send_response(200)
        self.send_header('Content-Type', 'text/html' if fp.endswith('.html') else 'application/octet-stream'); self.send_header('Content-Length', str(len(data))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        q = parse_qs(urlparse(self.path).query); n = int(self.headers.get('Content-Length', '0')); body = self.rfile.read(n)
        SAVED[q['name'][0]] = body; self.send_response(200); self.send_header('Content-Length', '2'); self.end_headers(); self.wfile.write(b'ok')
_srv = None
def serve():
    global _srv
    if _srv is None:
        _srv = ThreadingHTTPServer(('127.0.0.1', 0), Hd); threading.Thread(target=_srv.serve_forever, daemon=True).start()
    return _srv.server_address[1]

async def _render(cfgs, verbose=True):
    from playwright.async_api import async_playwright
    port = serve(); res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'), headless=True, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
                                    '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--disable-gpu-process-crash-limit', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'])
        pg = await b.new_page(); msgs = []
        pg.on('console', lambda m: msgs.append(m.text)); pg.on('pageerror', lambda e: msgs.append('PAGEERROR ' + str(e)))
        await pg.goto('http://127.0.0.1:%d/render.html' % port); await pg.wait_for_function('window.READY===true')
        for cfg in cfgs:
            t0 = time.time()
            try: r = await pg.evaluate('cfg=>run(cfg)', cfg)
            except Exception as e:
                print('RENDER ERROR', cfg['name'], str(e)[:1500]); print('\n'.join(msgs[-10:])); raise
            w, h = cfg['w'], cfg['h']
            acc = np.frombuffer(SAVED.pop(cfg['name'] + '.acc'), np.float32).reshape(h, w, 4)[::-1].copy(); aux = np.frombuffer(SAVED.pop(cfg['name'] + '.aux'), np.float32).reshape(h, w, 4)[::-1].copy()
            img = acc[..., :3] / max(1, cfg['spp']); np.save(os.path.join(OUT, cfg['name'] + '.npy'), img.astype(np.float32)); np.save(os.path.join(OUT, cfg['name'] + '.aux.npy'), aux[..., :3].astype(np.float32))
            res[cfg['name']] = (img, aux)
            if verbose: print('%s %dx%d spp=%d  %.1fs' % (cfg['name'], w, h, cfg['spp'], time.time() - t0), flush=True)
        await b.close()
    return res
def render(cfgs, verbose=True):
    if isinstance(cfgs, dict): cfgs = [cfgs]
    return asyncio.run(_render(cfgs, verbose))

# ---------------------------------------------------------------- finishing
def tonemap(img, exposure=1.0, white=4.0, gamma=1.0, sat=1.0):
    """Hue-preserving curve: compress the brightest channel, scale all three alike (reds stay red)."""
    x = np.maximum(img * exposure, 0); m = x.max(2, keepdims=True); mm = m * (1 + m / (white * white)) / (1 + m)
    y = x * np.where(m > 1e-6, mm / np.maximum(m, 1e-6), 0)
    if sat != 1.0: l = (y * [0.2126, 0.7152, 0.0722]).sum(2, keepdims=True); y = l + (y - l) * sat
    y = np.clip(y, 0, 1) ** gamma
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)
def to8(srgb, dither=True):
    a = srgb * 255.0
    if dither: a = a + (np.random.default_rng(3).random(a.shape[:2])[..., None] - 0.5) * 0.9
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)
