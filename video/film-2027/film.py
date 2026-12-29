"""Montage, caméra, lumière, étalonnage et titres.
python film.py <format> --apercu t1,t2…   |   python film.py <format>   (rendu complet)"""
import numpy as np, cv2, json, os, sys, math, subprocess, multiprocessing as mp
from plateau_cam import pose
cv2.setNumThreads(1)
D = os.path.dirname(os.path.abspath(__file__)); IPS = 24
PL = json.load(open(f"{D}/plan.json")); FIN = PL["fin"]
def lire(p, f=cv2.IMREAD_UNCHANGED):
    i = cv2.imread(p, f); assert i is not None, p; return i
def lin(i): return (i.astype("f4")/(65535 if i.dtype == np.uint16 else 255))
def srgb2lin(i): i = lin(i); return np.where(i < .04045, i/12.92, ((i+.055)/1.055)**2.4).astype("f4")
def lisse(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
_g = None
def feuillage():
    """Ombre portée d'un feuillage de neem devant la fenêtre : 1 = soleil, 0 = ombre."""
    global _g
    if _g is not None: return _g
    r = np.random.default_rng(12); out = []
    for couche, (nb, flou) in enumerate(((19, 23), (11, 40))):
        m = np.zeros((2048, 2048), "u1")
        for _ in range(nb):
            x, y = r.uniform(0, 2048, 2); a = r.uniform(0, 2*np.pi)
            for k in range(13):     # une feuille composée : folioles en paires le long d'un rachis courbe
                x += 25*np.cos(a); y += 25*np.sin(a); a += .045; L = int(74*np.sin(np.pi*(k+2.5)/16)+16)
                for s in (-1, 1):
                    b = a+s*1.0; cv2.ellipse(m, (int(x+np.cos(b)*L*.55) % 2048, int(y+np.sin(b)*L*.55) % 2048), (L//2+9, 9), np.degrees(b), 0, 360, 255, -1, cv2.LINE_AA)
        t = np.tile(m, (2, 2)); t = cv2.GaussianBlur(t, (0, 0), flou)[1024:3072, 1024:3072]; out.append(np.roll(t, (1024, 1024), (0, 1)).astype("f4")/255)
    _g = out; return out
def ombre(P, t, graine, force, W=3):
    A, B = feuillage(); P = P*min(1, (3/W)**.75); X = (P[..., 0]+P[..., 2]*2.0+graine*3.7)*205; Y = (P[..., 1]-P[..., 2]*1.05+graine*2.3)*205
    v = .6*math.sin(t*.71+graine)+.4*math.sin(t*1.63+2*graine)
    def ech(T, dx, dy, th): c, s = math.cos(th), math.sin(th); return cv2.remap(T, ((X*c-Y*s+dx) % 2048).astype("f4"), ((X*s+Y*c+dy) % 2048).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    a = ech(A, 17*v, 9*v, .012*v); b = ech(B, 28*math.sin(t*.53+graine), 12*v, .5+.018*math.sin(t*.9))
    return 1-force*np.clip(a*1.05+b*.75, 0, 1)
class Plan:
    def __init__(s, fmt, d, essai):
        s.V = fmt == "portrait"; s.d = d; b = f"{D}/rendu/{'essai' if essai else 'plans'}/{fmt}-{d['plan']}"
        s.j, s.s = lin(lire(b+"-jour.png")[..., :3]), lin(lire(b+"-soleil.png")[..., :3]); z = np.load(b+".npz"); s.P = cv2.GaussianBlur(z["P"], (0, 0), 1.3); s.ec = z["ecran"]; s.cam = json.loads(str(z["cam"])); s.sur = float(z["sur"])
        s.cam["va"] = {**s.cam.get("va", {}), **d.get("va", {})}; s.h, s.w = s.j.shape[:2]; s.p0, s.R0, _, s.c0 = pose(s.cam, s.V, s.sur)
    def proj(s, Q, p, R, cap, w, h):
        q = (Q-p) @ R.T; z = -q[..., 2]; return np.stack([(q[..., 0]/z*50/cap+.5)*w, h/2-q[..., 1]/z*50/cap*w], -1)
    def image(s, u, t, W, H):
        d = s.d; a = lisse(u)*.35+u*.65 if d.get("doux", 1) else u; p, R, _, cap = pose(s.cam, s.V, 1, d.get("fixe", a-.5))
        # déplacement vers l'avant, puis inversion par point fixe
        gh, gw = s.P.shape[:2]; pt = s.proj(s.P, p, R, cap, W, H); yy, xx = np.mgrid[0:gh, 0:gw].astype("f4"); sx, sy = (xx+.5)*s.w/gw-.5, (yy+.5)*s.h/gh-.5
        lx = ly = s.sur*W/s.w
        dx, dy = (pt[..., 0]-((sx-s.w/2)*lx+W/2)).astype("f4"), (pt[..., 1]-((sy-s.h/2)*ly+H/2)).astype("f4")
        f = 4; oy, ox = np.mgrid[0:H//f, 0:W//f].astype("f4"); ox, oy = ox*f+f/2-.5, oy*f+f/2-.5; X, Y = ox.copy(), oy.copy()
        for _ in range(7):
            mx, my = ((X-W/2)/lx+s.w/2+.5)*gw/s.w-.5, ((Y-H/2)/ly+s.h/2+.5)*gh/s.h-.5
            X = ox-cv2.remap(dx, mx.astype("f4"), my.astype("f4"), 1, borderMode=cv2.BORDER_REPLICATE); Y = oy-cv2.remap(dy, mx.astype("f4"), my.astype("f4"), 1, borderMode=cv2.BORDER_REPLICATE)
        mx, my = (X-W/2)/lx+s.w/2, (Y-H/2)/ly+s.h/2; Pf = cv2.remap(s.P, ((mx+.5)*gw/s.w-.5).astype("f4"), ((my+.5)*gh/s.h-.5).astype("f4"), 1, borderMode=cv2.BORDER_REPLICATE)
        g = ombre(Pf, t, d.get("graine", 1), d.get("feuilles", .8), s.cam["W"])
        if d.get("balayage"):   # le soleil entre dans la pièce : front de lumière qui traverse la table
            b0, b1 = d["balayage"]; g = g*lisse((b0+(b1-b0)*lisse(u*1.15)-(Pf[..., 0]*.8-Pf[..., 1]*.55))/1.3)
        grand = lambda m: cv2.resize(m.astype("f4"), (W, H), interpolation=cv2.INTER_LINEAR)
        MX, MY = grand(mx), grand(my); J = cv2.remap(s.j, MX, MY, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); S = cv2.remap(s.s, MX, MY, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        L = J*np.array(d["jour"], "f4")[::-1]+S*grand(g)[..., None]*np.array(d["soleil"], "f4")[::-1]
        if len(s.ec): L = s.telephone(L, u, t, p, R, cap, W, H)
        return L
    def telephone(s, L, u, t, p, R, cap, W, H):
        q = s.proj(np.array(s.ec), p, R, cap, W, H).astype("f4"); sec = u*(s.d["a"]-s.d["de"]); w, h = 1080, 2300; e = ecran(s.d["ecran"], sec, w, h)
        a = np.array([[0, 0], [w, 0], [w, h], [0, h]], "f4"); taille = np.linalg.norm(q[1]-q[0]); k = max(1, w/taille/1.0)
        if k > 1.3: e = cv2.GaussianBlur(e, (0, 0), k*.32)
        M = cv2.getPerspectiveTransform(a, q); m = np.zeros((h, w), "u1"); r = 90; cv2.rectangle(m, (r, 0), (w-r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h-r), 255, -1); [cv2.circle(m, c, r, 255, -1, cv2.LINE_AA) for c in ((r, r), (w-r, r), (r, h-r), (w-r, h-r))]
        E = cv2.warpPerspective(e, M, (W, H), flags=cv2.INTER_LINEAR); m = cv2.warpPerspective(m, M, (W, H), flags=cv2.INTER_LINEAR).astype("f4")[..., None]/255; return L*(1-m)+m*(E*s.d.get("lum", .62)+L*.55)
_e = {}
def ecran(nom, sec, w, h):
    """Contenu réel affiché : captures KoboCollect du cours, ou page LouisFarm Learning qui défile."""
    if nom not in _e:
        if nom == "kobo":
            l = []
            for f in PL["kobo"]: i = cv2.cvtColor(cv2.imread(f"{D}/../../client/public/academy/kobo/{f}.webp"), cv2.COLOR_BGR2RGB)[..., ::-1]; c = np.full((h, w, 3), 246, "u1"); i = i[60:]; c[150:150+len(i)] = i; c[150+len(i):] = i[-1, 5]; c[:150] = i[2, 5]; l.append(srgb2lin(c))
            _e[nom] = l
        else: i = lire(f"{D}/tex/plateforme.png", cv2.IMREAD_COLOR); _e[nom] = cv2.resize(i[2700:15500], (w, int(12800*w/i.shape[1])), interpolation=cv2.INTER_AREA)
    v = _e[nom]
    if nom == "kobo":
        k = sum(sec > x for x in PL["touches"]); o = v[k].copy()
        for n, x in enumerate(PL["touches"]):      # halo du doigt, puis l'écran suivant
            if x-.18 < sec <= x: c = PL["doigts"][n]; m = np.zeros((h, w), "f4"); cv2.circle(m, tuple(c), int(60+300*(sec-x+.18)), 1, -1, cv2.LINE_AA); o *= 1-.22*m[..., None]
        return o
    y = 0
    for t0, d, dy in PL["defile"]: z = np.clip((sec-t0)/d, 0, 1); y += dy*(1-(1-z)**3)
    M = np.float32([[1, 0, 0], [0, 1, -y+130]]); o = cv2.warpAffine(v, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=(250, 250, 250)); o[:130] = 250; return srgb2lin(o)
def etalonner(L, t, d, i):
    L = np.maximum(L*d.get("expo", 1), 0); H, W = L.shape[:2]
    b = cv2.GaussianBlur(cv2.resize(np.maximum(L-1.5, 0), (W//8, H//8), interpolation=cv2.INTER_AREA), (0, 0), W/190); L = L+cv2.resize(b, (W, H))*np.array([.05, .08, .12], "f4")   # halation discrète
    a = L*(1+L/5.5)/(1+L); y = np.clip(a, 0, 1)**(1/2.2); y = y+(.115*np.sin(2*np.pi*(y-.0))*-.5)*d.get("contraste", 1)          # courbe en S douce
    Y = y.mean(-1, keepdims=True); y = Y+(y-Y)*d.get("sat", 1.02); y += (1-Y)**3*np.array([.012, .008, -.004], "f4")
    yy, xx = np.mgrid[-1:1:H*1j, -1:1:W*1j].astype("f4"); y *= (1-.13*np.clip(xx**2+yy**2-.35, 0, 2)[..., None]*.8)
    r = np.random.default_rng(i); g = cv2.GaussianBlur(r.normal(size=(H, W)).astype("f4"), (0, 0), .75); return y+g[..., None]*.0165*(1.1-.7*Y)
TITRES = {}
def habiller(y, t, fmt):
    for c in PL["titres"]:
        de, a = c["de"], c["a"]
        if not de <= t <= a: continue
        k = f"{D}/rendu/titres/{fmt}-{c['id']}.png"
        if k not in TITRES: i = lire(k).astype("f4")/255; TITRES[k] = (i[..., :3], i[..., 3:])
        rgb, al = TITRES[k]; e, s = c.get("fe", .5), c.get("fs", .4); o = lisse((t-de)/e)*lisse((a-t)/s) if e else 1.0; dy = 0
        if c.get("genre") == "titre":      # lignes révélées par un masque qui glisse, puis très lente dérive
            H, W = al.shape[:2]; u = (t-de)/1.3; xx = np.linspace(0, 1, W, dtype="f4")[None, :, None]; m = np.clip((lisse(u)*1.35-xx)/.3, 0, 1); al = al*m; o = float(lisse((a-t)/s))
        if c.get("voile"): y = y*(1-c["voile"]*o)+np.array([.055, .075, .045], "f4")*c["voile"]*o
        y = y*(1-al*o)+rgb*al*o
    n = 1-lisse(t/2.2)*1.0 if t < 2.2 else 0; n = max(n, 1-lisse((FIN-t)/1.1) if FIN-t < 1.1 else 0); return y*(1-n)
CACHE = {}
def image(fmt, i, essai=False):
    t = i/IPS; W, H = (1920, 1080) if fmt == "paysage" else (1080, 1920)
    def rendu(d):
        k = d["plan"]
        if k not in CACHE:
            if len(CACHE) > 2: CACHE.pop(next(iter(CACHE)))
            CACHE[k] = Plan(fmt, d, essai)
        CACHE[k].d = d; return CACHE[k].image((t-d["de"])/(d["a"]-d["de"]), t, W, H)
    l = [d for d in PL["plans"] if d["de"] <= t < d["a"]] or [PL["plans"][-1]]; d = l[0]; L = rendu(d)
    if len(l) > 1: z = float(lisse((t-l[1]["de"])/(d["a"]-l[1]["de"]))); L = L*(1-z)+rendu(l[1])*z
    return (np.clip(habiller(etalonner(L, t, l[-1], i), t, fmt), 0, 1)*255+.5).astype("u1")
def lot(x):
    fmt, a, b, n = x; W, H = (1920, 1080) if fmt == "paysage" else (1080, 1920); f = f"{D}/rendu/lots/{fmt}-{n:03d}.mkv"
    e = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(IPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-threads", "1", "-pix_fmt", "yuv420p", f], stdin=subprocess.PIPE)
    for i in range(a, b): e.stdin.write(image(fmt, i).tobytes())
    e.stdin.close(); assert e.wait() == 0; print("lot", fmt, n, flush=True); return f
if __name__ == "__main__":
    fmt = sys.argv[1]; os.makedirs(f"{D}/rendu/lots", exist_ok=True)
    if "--apercu" in sys.argv:
        for x in sys.argv[sys.argv.index("--apercu")+1].split(","): cv2.imwrite(f"{D}/rendu/a-{fmt}-{x}.png", image(fmt, int(float(x)*IPS), "--essai" in sys.argv))
        sys.exit()
    N = int(FIN*IPS); c = sorted({0, N, *(int(math.ceil(d["de"]*IPS)) for d in PL["plans"])}); L = [(fmt, a, b, n) for n, (a, b) in enumerate(zip(c, c[1:]))]
    with mp.Pool(int(os.environ.get("NB", 4)), maxtasksperchild=3) as p: F = p.map(lot, L, chunksize=1)
    open(f"{D}/rendu/lots/{fmt}.txt", "w").write("".join(f"file '{f}'\n" for f in F)); V = fmt == "portrait"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{D}/rendu/lots/{fmt}.txt", "-i", f"{D}/rendu/mixage.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "20" if V else "18", *(["-maxrate", "1350k", "-bufsize", "4M"] if V and "--leger" in sys.argv else []), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", f"{D}/rendu/film-2027-{fmt}.mp4"], check=True); print("FINI", fmt)
