"""Habillage sonore original, entièrement synthétisé : aucun droit à acquitter."""
import sys, json, wave
import numpy as np
r = json.loads(sys.argv[1]); SR = 44100; N = int(r["fin"] * SR); out = np.zeros((N, 2))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def poser(t, sig, pan=0.0):
    i = int(t * SR); sig = sig[:max(0, N - i)]
    out[i:i+len(sig), 0] += sig * (1 - pan) / 2 ** .5; out[i:i+len(sig), 1] += sig * (1 + pan) / 2 ** .5
def nappe(notes, d, g):
    t = np.arange(int(d * SR)) / SR; env = np.minimum(1, t / 1.1) * np.minimum(1, (d - t) / 1.3); s = 0
    for m in notes:
        for det in (-.12, .11):
            f = hz(m + det * .5); s = s + np.sin(2*np.pi*f*t) + .28*np.sin(4*np.pi*f*t) + .09*np.sin(6*np.pi*f*t)
    return s * env * g
def cloche(m, g, d=2.4):
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return g * np.minimum(1, t/.004) * (np.sin(2*np.pi*f*t)*np.exp(-2.2*t) + .35*np.sin(2*np.pi*2.0*f*t)*np.exp(-4*t) + .12*np.sin(2*np.pi*3.01*f*t)*np.exp(-7*t))
acc = [[50,57,62,66,69],[47,54,62,66,71],[43,55,59,62,66],[45,57,61,64,69]]
k = 0; t = 0.0
while t < r["fin"] - .5:
    d = r["pas"] * 1.0; poser(t, nappe(acc[k % 4], min(d + 1.2, r["fin"] - t), .022)); t += d; k += 1
gamme = [74, 76, 78, 81, 83, 86]
for i in range(r["n"]):
    t0 = r["debut"] + i * r["pas"] + 1.03
    x = np.arange(int(.35 * SR)) / SR
    poser(t0, .34 * np.sin(2*np.pi*(58*x + 3*(1 - np.exp(-30*x)))) * np.exp(-14*x))
    poser(t0, cloche(gamme[i % 6], .12), -.25 + .5 * (i % 2)); poser(t0 + .14, cloche(gamme[i % 6] + 12, .04), .2)
for j, m in enumerate([62, 66, 69, 74, 78, 81]): poser(r["reunion"] + .55 + j * .1, cloche(m, .1, 3.2), (j - 2.5) / 6)
for j, m in enumerate([69, 74, 78]): poser(r["appel"] + .1 + j * .22, cloche(m, .09, 3), 0)
sec = out.copy()
for dl, g in ((.083, .22), (.137, .17), (.211, .12), (.331, .08)):
    n = int(dl * SR); out[n:] += sec[:-n, ::-1] * g
f = int(1.6 * SR); out[-f:] *= np.linspace(1, 0, f)[:, None]
out = np.tanh(out / np.abs(out).max() * 1.1) * .72
w = wave.open(sys.argv[2], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
