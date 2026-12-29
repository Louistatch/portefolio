"""Voix + musique originale synthétisée (cordes pincées façon kora, nappe, percussion douce)."""
import json, os, subprocess, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); SR = 48000
P = json.load(open(f"{D}/plan.json")); N = int(P["fin"] * SR); v = P["voix"]
rng = np.random.default_rng(27); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
mus = np.zeros((N, 2))
def poser(b, t, s, g=1, pan=0.0):
    i = int(t * SR)
    if i < 0 or i >= N: return
    s = s[:N - i]; b[i:i+len(s), 0] += s * g * np.cos((pan + 1) * np.pi / 4); b[i:i+len(s), 1] += s * g * np.sin((pan + 1) * np.pi / 4)
cache = {}
def corde(m):  # corde pincée : partiels légèrement inharmoniques, les aigus s'éteignent d'abord
    if m not in cache:
        t = np.arange(int(2.6 * SR)) / SR; f = hz(m); s = 0
        for k in range(1, 13):
            fk = f * k * np.sqrt(1 + 2.5e-4 * k * k)
            if fk > 9000: break
            s = s + np.sin(np.pi * k * .19) / k ** 1.05 * np.sin(2*np.pi*fk*t) * np.exp(-t * (1.5 + .75 * k * (f / 300) ** .5))
        cache[m] = s * np.minimum(1, t / .002)
    return cache[m]
def nappe(notes, d):
    t = np.arange(int(d * SR)) / SR; e = np.clip(t / 1.4, 0, 1) * np.clip((d - t) / 1.6, 0, 1); s = 0
    for m in notes:
        for c in (-.07, .06):
            f = hz(m + c); s = s + sum(np.sin(2*np.pi*f*k*t + m*k) * a for k, a in ((1, 1), (2, .3), (3, .13), (4, .05)))
    return s * e
BPM = 88; T = 60 / BPM; MES = 4 * T
A = [(50, [57, 62, 66]), (47, [54, 59, 62]), (43, [55, 59, 62]), (45, [57, 61, 64])]   # ré, si mineur, sol, la
C = [(43, [55, 59, 62]), (45, [57, 61, 64]), (50, [57, 62, 66]), (47, [59, 62, 66])]
pent = [62, 64, 66, 69, 71, 74, 76, 78, 81]
def energie(t):  # courbe d'intensité calée sur la narration
    return float(np.interp(t, [0, v[0]+7, v[1], v[1]+11, v[2]-1, v[2]+2, v[2]+13, v[3]-2, v[3]+1, v[4], v[4]+12, P["fin"]-6, P["fin"]], [.28, .42, .5, .8, .78, .38, .6, .68, 1, .85, .95, .9, .5]))
k = 0
while k * MES < P["fin"] - 3:
    t = k * MES; e = energie(t); b, ac = (C if v[3]-2 < t else A)[k % 4]
    poser(mus, t, nappe([b] + ac, MES + 1.5), .020 + .028 * e, 0)
    if e > .75: poser(mus, t, nappe([n + 12 for n in ac], MES + 1.5), .012 * e, .2)
    motif = [0, 2, 1, 3, 2, 1, 3, 2] if k % 2 else [0, 1, 2, 3, 1, 2, 3, 1]; notes = [b + 12] + [n + 12 for n in ac]
    for j, q in enumerate(motif):
        if e < .45 and j % 2: continue
        h = t + j * T / 2 + rng.normal(0, .006); poser(mus, h, corde(notes[q]), (.075 + .06 * e) * (1 if j % 4 == 0 else .72), -.35)
    if e > .55:  # réponse mélodique, plus libre
        for j in (1, 3, 5, 6) if k % 2 else (0, 3, 6):
            m = pent[(k * 3 + j * 2) % 9]; m = min((c for c in pent if (c % 12) in [x % 12 for x in ac]), key=lambda c: abs(c - m)) if j % 2 == 0 else m
            poser(mus, t + j * T / 2 + T / 4, corde(m + 12), .05 * e, .45)
    if e > .5:
        x = np.arange(int(.3 * SR)) / SR; gr = np.sin(2*np.pi*(62*x + 2.2*(1-np.exp(-28*x)))) * np.exp(-13*x)
        for j in (0, 2.5): poser(mus, t + j * T, gr, .20 * e)
        for j in range(8):
            y = np.arange(int(.07 * SR)) / SR; sh = np.diff(rng.normal(0, 1, len(y) + 1)) * np.exp(-60*y) * np.minimum(1, y/.012)
            poser(mus, t + j * T / 2, sh, (.016 if j % 2 else .009) * e, .3)
    k += 1
def montee(t0, d, g):
    t = np.arange(int(d * SR)) / SR; b = rng.normal(0, 1, len(t)); c = np.cumsum(b); c -= np.convolve(c, np.ones(400) / 400, "same"); c /= np.abs(c).max()
    poser(mus, t0, c * (t / d) ** 2.5 * np.clip((d - t) / .15, 0, 1), g)
montee(v[1] + 9.2, 1.9, .10); montee(v[3] - 2.6, 2.8, .14)
for t0, base in ((v[1] + 11.05, 62), (v[3] + .2, 62), (P["fin"] - 5.6, 62)):
    for j, m in enumerate([0, 4, 7, 12, 16, 19, 24]): poser(mus, t0 + j * .075, corde(base + m), .13, (j - 3) / 5)
sec = mus.copy()  # petite réverbération par échos croisés
for d, g in ((.031, .22), (.053, .2), (.089, .17), (.139, .14), (.211, .11), (.317, .08), (.461, .05)):
    n = int(d * SR); mus[n:] += sec[:-n, ::-1] * g
voix = np.zeros((N, 2)); os.makedirs(f"{D}/rendu", exist_ok=True)
for i, t0 in enumerate(v):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{D}/voix/{i+1}.mp3", "-af", "highpass=f=75,acompressor=threshold=-26dB:ratio=2.5:attack=8:release=160:makeup=2,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000", "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    s = np.frombuffer(raw, "<f4").astype(float).copy(); s[:200] *= np.linspace(0, 1, 200); s[-600:] *= np.linspace(1, 0, 600); j = int(t0 * SR); s = s[:N - j]; voix[j:j+len(s)] += s[:, None]
# La musique s'efface sous la voix, sans pomper.
niv = np.abs(voix[:, 0]); w = int(.35 * SR); cs = np.cumsum(np.concatenate([[0], niv])); m = (cs[np.minimum(np.arange(N) + w, N)] - cs[np.maximum(np.arange(N) - w, 0)]) / (2 * w)
creux = 1 - .78 * np.clip(m / .02, 0, 1); cs = np.cumsum(np.concatenate([[0], creux])); w = int(.25 * SR); a, b = np.maximum(np.arange(N) - w, 0), np.minimum(np.arange(N) + w, N); creux = (cs[b] - cs[a]) / (b - a)
mus = np.tanh(mus / np.abs(mus).max() * 2.6) * .33 * creux[:, None]
seul = voix[:, 0] == 0
f = int(2.6 * SR); mus[-f:] *= (np.linspace(1, 0, f) ** 1.5)[:, None]
pv = np.sqrt((voix[voix[:, 0] != 0] ** 2).mean()); sel = voix[:, 0] != 0; print("voix / musique sous la voix : %.1f dB" % (20 * np.log10(pv / np.sqrt((mus[sel] ** 2).mean()))))
print("voix %.1f dB, musique seule %.1f dB" % (20*np.log10(pv), 20*np.log10(np.sqrt((mus[seul]**2).mean()))))
(voix + mus).astype("<f4").tofile(f"{D}/rendu/brut.f32")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", f"{D}/rendu/brut.f32", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000", f"{D}/rendu/mixage.wav"], check=True); os.remove(f"{D}/rendu/brut.f32")
t = lambda x: "%02d:%02d:%02d,%03d" % (x // 3600, x // 60 % 60, x % 60, round(x % 1 * 1000) % 1000)
open(f"{D}/rendu/voeux-2027.srt", "w").write("\n".join(f"{i+1}\n{t(v[s[0]-1]+s[1])} --> {t(v[s[0]-1]+s[2])}\n{s[3]}\n" for i, s in enumerate(P["sous"])))
