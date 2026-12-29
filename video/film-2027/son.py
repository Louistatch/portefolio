"""Voix, musique, ambiance et bruitages. Instruments : banque FluidR3 GM (licence MIT) jouée par FluidSynth.
Tempo 75 à la noire : un temps = 0,8 s, et chaque coupe du montage tombe sur un temps."""
import numpy as np, json, os, subprocess, struct
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
D = os.path.dirname(os.path.abspath(__file__)); SR = 48000; P = json.load(open(f"{D}/plan.json")); FIN = P["fin"]; N = int(FIN*SR); r = np.random.default_rng(27); B = .8
def filtre(x, f, t="low", o=2): return sosfilt(butter(o, f, t, fs=SR, output="sos"), x, axis=0)
# ---- partition ----
piste = {}   # nom -> liste (t, durée, note, vélocité)
def j(n, t, d, m, v): piste.setdefault(n, []).append((max(0, t+r.normal(0, .007)), d, m, int(np.clip(v+r.normal(0, 3), 1, 120))))
PROG = dict(piano=0, kalimba=108, nylon=24, cordes=48, violoncelle=42, basse=32, harpe=46, choeur=52)
# accords : (basse, voix)  ré majeur, couleur ouverte
D9, Bm, G, A, Em, Fs = (38, [57, 62, 64, 66]), (35, [54, 62, 64, 66]), (31, [55, 59, 62, 66]), (33, [57, 61, 64, 69]), (40, [55, 59, 62, 66]), (42, [57, 61, 64, 66])
MES = 4*B
grille = {0: D9, 1: D9, 2: G, 3: Bm, 4: G, 5: A, 6: D9, 7: Bm, 8: G, 9: D9, 10: Em, 11: Bm, 12: G, 13: A, 14: Bm, 15: G, 16: D9, 17: G, 18: D9, 19: Fs, 20: G, 21: A, 22: D9, 23: G, 24: Bm, 25: G, 26: D9, 27: D9}
def energie(t): return float(np.interp(t, [0, 6, 12.8, 17.4, 17.6, 27, 28, 33, 33.7, 43, 47.9, 49, 53, 58.4, 64.8, 70.4, 78, 82, 87], [.12, .25, .38, .5, .72, .82, .95, .8, .42, .55, .62, .22, .4, .68, .82, .95, .85, .55, .1]))
theme = [(0, 66), (1, 69), (1.5, 71), (2, 74), (3, 73), (4, 71), (5, 69), (6, 66), (7, 64)]   # deux mesures
for m, (b, ac) in grille.items():
    t = m*MES; e = energie(t+.1); v = 34+46*e
    if t > FIN-3.5: continue
    for k, n in enumerate(ac): j("cordes", t+.05*k, MES*1.12, n, 22+50*e) if m > 1 else None
    if m >= 2: j("violoncelle", t, MES*1.05, b+12, 26+48*e)
    if e > .5: j("basse", t, B*1.8, b, 48+36*e); j("basse", t+2.5*B, B*1.3, b if m % 2 else b+7, 40+30*e)
    motif = [0, 2, 1, 3, 2, 1, 3, 2] if m % 2 else [0, 1, 2, 3, 1, 2, 3, 1]
    for i, q in enumerate(motif):      # piano : arpège feutré ; croches clairsemées quand la scène respire
        if e < .3 and i not in (0, 3, 6): continue
        if e < .6 and i in (1, 5): continue
        j("piano", t+i*B/2, B*1.6, ac[q]+(12 if i % 4 == 3 else 0), v*(.95 if i == 0 else .72))
    if m >= 2 and m not in (15,): j("piano", t, MES, b+12, v*.7)
    if e > .6:                         # kalimba et guitare : contre-rythme ternaire
        for i, q in enumerate([0, 3, 6, 8, 10, 12, 15]): j("kalimba", t+q*B/4, .9, ac[(i*2+m) % 4]+12, 38+34*e*(1 if i % 3 == 0 else .75))
        for q in (1, 2.5, 3): [j("nylon", t+q*B+.012*k, .7, n, 26+30*e) for k, n in enumerate(ac[1:])]
for t0, inst, tr, vel in ((4.8, "piano", 0, 40), (28.0, "violoncelle", -12, 82), (28.0, "piano", 12, 62), (43.2, "piano", 0, 42), (70.4, "violoncelle", -12, 84), (70.4, "piano", 12, 66), (76.8, "piano", 12, 50)):
    for q, n in theme: j(inst, t0+q*B, B*1.3, n+tr, vel*energie(t0+q*B)**.3)
for m in (28.0, 70.4): [j("harpe", m-.36+i*.05, 1.8, n, 44+3*i) for i, n in enumerate([50, 57, 62, 66, 69, 74, 78, 81])]
for i, n in enumerate([50, 57, 62, 66, 69, 74]): j("piano", 82.4+.07*i, 4.5, n, 46-3*i); j("cordes", 82.4, 3.6, n, 30)
def midi(notes, prog, f):
    ev = [(0, bytes([0xC0, prog])), (0, bytes([0xB0, 91, 0])), (0, bytes([0xB0, 93, 0]))]
    for t, d, n, v in notes: a, b = int(t*1000), int((t+d)*1000); ev += [(a, bytes([0x90, n, v])), (b, bytes([0x80, n, 0]))]
    ev.sort(key=lambda x: (x[0], x[1][0] == 0x90)); o = b""; p = 0
    def var(x):
        s = [x & 127]; x >>= 7
        while x: s.append((x & 127) | 128); x >>= 7
        return bytes(s[::-1])
    for t, e in ev: o += var(t-p)+e; p = t
    o = b"\0\xff\x51\x03"+(500000).to_bytes(3, "big")+o+b"\0\xff\x2f\0"; open(f, "wb").write(b"MThd"+struct.pack(">IHHH", 6, 0, 1, 500)+b"MTrk"+struct.pack(">I", len(o))+o)
def jouer(nom):
    f = f"{D}/rendu/{nom}"; midi(piste[nom], PROG[nom], f+".mid"); subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-R", "0", "-C", "0", "-r", str(SR), "-O", "float", "-T", "wav", "-F", f+".wav", "/usr/share/sounds/sf2/FluidR3_GM.sf2", f+".mid"], check=True, capture_output=True)
    s, x = wavfile.read(f+".wav"); os.remove(f+".mid"); os.remove(f+".wav"); x = x.astype("f8"); o = np.zeros((N, 2)); n = min(N, len(x)); o[:n] = x[:n]; return o
GAIN = dict(piano=(1.0, -.15, 3600), kalimba=(.50, .45, 6500), nylon=(.42, -.5, 5000), cordes=(.62, .1, 4200), violoncelle=(.72, .25, 3400), basse=(.75, 0, 1500), harpe=(.55, -.3, 7000))
mus = np.zeros((N, 2)); envoi = np.zeros((N, 2))
for n, (g, pan, fc) in GAIN.items(): x = filtre(jouer(n), fc)*g; x = x*np.array([np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4)])*1.41; mus += x; envoi += x*(.5 if n in ("cordes", "violoncelle", "kalimba", "harpe") else .34)
# ---- petite percussion : calebasse et hochet ----
perc = np.zeros((N, 2))
def pose(b, t, x, g=1, pan=0):
    i = int(t*SR); x = x[:max(0, N-i)]
    if i >= 0 and len(x): b[i:i+len(x)] += (x[:, None] if x.ndim == 1 else x)*g*np.array([np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4)])*1.41
def bruit(d, a, b): n = int(d*SR); return filtre(filtre(r.normal(size=n), a, "high"), min(b, 20000))
def cale(f): x = np.arange(int(.34*SR))/SR; return np.sin(2*np.pi*(f*x+1.6*(1-np.exp(-30*x))))*np.exp(-11*x)+.12*bruit(.34, 300, 1800)*np.exp(-70*x)
for q in range(int(FIN/(B/4))):
    t = q*B/4; e = energie(t); k = q % 16
    if e < .58: continue
    if k in (0, 6, 10): pose(perc, t, cale(74), .22*e*(1 if k == 0 else .7))
    if k in (3, 12): pose(perc, t, cale(148), .085*e, .2)
    x = np.arange(int(.06*SR))/SR; pose(perc, t+r.normal(0, .004), bruit(.06, 5200, 12000)*np.minimum(x/.014, 1)*np.exp(-55*x), (.030 if k % 4 == 2 else .015)*e, -.35)
# ---- réverbération : une pièce claire ----
n = int(2.1*SR); ri = r.normal(size=(n, 2))*np.exp(-np.arange(n)/SR*3.1)[:, None]; ri[:int(.012*SR)] = 0; ri = filtre(filtre(ri, 5200), 180, "high"); ri /= np.sqrt((ri**2).sum(0))
rev = np.stack([fftconvolve(envoi[:, c]+.3*perc[:, c], ri[:, c])[:N] for c in (0, 1)], 1); mus = mus+perc+rev*.55; mus = filtre(mus, 32, "high")
# ---- ambiance : aube, grillons qui s'effacent, oiseaux lointains, air de la pièce ----
t = np.arange(N)/SR; amb = np.stack([filtre(filtre(r.normal(size=N), 90, "high"), 520, o=1) for _ in (0, 1)], 1)*.010*np.interp(t, [0, 3, 80, FIN], [.2, 1, .9, .3])[:, None]
for f, pan, d in ((4350, -.6, .31), (4720, .55, .43)):
    c = np.sin(2*np.pi*f*t)*(np.maximum(0, np.sin(2*np.pi*t*31))**2)*((t % d) < d*.55)*np.interp(t, [0, 1.2, 9, 15], [0, 1, .5, 0]); amb += filtre(c, 5200)[:, None]*.0052*np.array([1-max(0, pan), 1+min(0, pan)])
for t0 in np.concatenate([r.uniform(3.5, 27, 9), r.uniform(47, 58, 7), r.uniform(60, 84, 7)]):
    f0 = r.uniform(2500, 3900); pan = r.uniform(-.8, .8); g = r.uniform(.004, .009)
    for k in range(r.integers(2, 6)): d = r.uniform(.06, .13); x = np.arange(int(d*SR))/SR; pose(amb, t0+k*.17, np.sin(2*np.pi*(f0*x+r.uniform(-2600, 2600)*x*x))*np.sin(np.pi*x/d)**2, g, pan)
amb += np.stack([fftconvolve(amb[:, c]*(t > 0), ri[:, c])[:N] for c in (0, 1)], 1)*.35
# ---- bruitages, calés sur l'image ----
fol = np.zeros((N, 2))
def papier(t0, d=.34, g=.05, pan=0): n = int(d*SR); x = np.linspace(0, 1, n); gr = np.interp(np.arange(n), np.arange(0, n, 260), np.abs(r.normal(size=len(np.arange(0, n, 260))))**1.6); pose(fol, t0, bruit(d, 1300, 9500)*np.sin(np.pi*x**.6)**1.4*gr, g, pan)
def poser(t0, g=.10): x = np.arange(int(.16*SR))/SR; pose(fol, t0, np.sin(2*np.pi*96*x)*np.exp(-42*x)+.35*bruit(.16, 500, 3500)*np.exp(-60*x), g)
def crayon(t0, d, g=.016):
    n = int(d*SR); x = np.arange(n)/SR; tr = np.clip(np.sin(2*np.pi*3.4*x+1.7*np.sin(2*np.pi*.9*x)), 0, 1)**.6; pose(fol, t0, bruit(d, 2200, 7200)*tr, g, .3)
def tap(t0, g=.13): x = np.arange(int(.05*SR))/SR; pose(fol, t0, np.sin(2*np.pi*310*x)*np.exp(-130*x)+.4*bruit(.05, 900, 5000)*np.exp(-190*x), g)
crayon(2.4, 3.3); crayon(9.9, 2.3, .013); [tap(d["de"]+x) for d in P["plans"] if d.get("ecran") == "kobo" for x in P["touches"]]; papier(6.25, .4, .05); papier(12.6, .5, .06); poser(16.0, .08)
for d in P["plans"]:
    if d["plan"].startswith("nom_"): papier(d["de"]-.13, .27, .040, r.uniform(-.3, .3)); poser(d["de"]+.02, .055)
    if d["plan"].startswith("page_"): papier(d["de"]-.17, .33, .055, r.uniform(-.2, .4))
    if d.get("ecran") == "web": [pose(fol, d["de"]+a, bruit(.22, 700, 3000)*np.sin(np.pi*np.linspace(0, 1, int(.22*SR)))**2, .012) for a, *_ in P["defile"]]
papier(33.5, .5, .05); papier(43.0, .5, .05); crayon(45.0, 2.4, .011); papier(53.3, .8, .075); poser(54.0, .07); papier(70.2, .6, .055); poser(70.5, .08)
def souffle(t1, d, g): n = int(d*SR); x = np.linspace(0, 1, n); pose(fol, t1-d, filtre(bruit(d, 260, 2600), 2200)*x**2.6*np.clip((1-x)/.05, 0, 1), g)
souffle(17.62, 1.5, .07); souffle(28.02, 1.3, .06); souffle(54.8, 2.2, .06); souffle(70.42, 1.5, .07)
# ---- voix ----
voix = np.zeros(N)
for k, t0 in P["voix"]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{D}/voix/{k}.mp3", "-af", "highpass=f=80,equalizer=f=260:t=q:w=1.1:g=-1.5,equalizer=f=3300:t=q:w=1.2:g=1.8,acompressor=threshold=-24dB:ratio=2.4:attack=10:release=180,deesser=i=0.25,loudnorm=I=-17:TP=-2:LRA=9,aresample=48000", "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    s = np.frombuffer(raw, "<f4").astype("f8").copy(); s[:240] *= np.linspace(0, 1, 240); s[-1200:] *= np.linspace(1, 0, 1200); i = int(t0*SR); s = s[:N-i]; voix[i:i+len(s)] += s
vs = np.stack([voix, voix], 1); vs += np.stack([fftconvolve(voix, ri[:, c])[:N] for c in (0, 1)], 1)*.045
# ---- mixage : la musique s'efface sous la voix ----
w = int(.18*SR); env = np.convolve(np.abs(voix), np.ones(w)/w, "same") if False else np.sqrt(np.maximum(0, fftconvolve(voix**2, np.ones(w)/w)[:N])); a = (env > .012).astype("f8"); k = np.hanning(int(.9*SR)); k /= k.sum(); a = np.clip(fftconvolve(a, k)[int(.45*SR):int(.45*SR)+N]*1.15, 0, 1)
rms = lambda x: np.sqrt((x**2).mean()); mus *= .105/rms(mus[int(28*SR):int(33*SR)]); mus = np.tanh(mus*1.4)/1.4; mus *= (10**(-8.5*a/20))[:, None]
f = np.ones(N); q = int(2.4*SR); f[-q:] = np.linspace(1, 0, q)**1.4; x = (mus+amb*1.0*(1-.4*a[:, None])+fol*(1-.35*a[:, None]))*f[:, None]+vs
m = np.abs(voix) > 1e-4; print("voix/musique sous la voix : %.1f dB" % (20*np.log10(rms(voix[m])/rms(mus[m].mean(1)))))
x[~np.isfinite(x)] = 0; x.astype("<f4").tofile(f"{D}/rendu/brut.f32")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", f"{D}/rendu/brut.f32", "-af", "loudnorm=I=-15.5:TP=-1.5:LRA=13,aresample=48000", f"{D}/rendu/mixage.wav"], check=True); os.remove(f"{D}/rendu/brut.f32")
h = lambda s: "%02d:%02d:%02d,%03d" % (s//3600, s//60 % 60, s % 60, round(s % 1*1000) % 1000)
st = [c for c in P["titres"] if c.get("texte")]; open(f"{D}/rendu/film-2027.srt", "w").write("\n".join(f"{i+1}\n{h(c['de'])} --> {h(c['a'])}\n{c['texte']}\n" for i, c in enumerate(st)))
