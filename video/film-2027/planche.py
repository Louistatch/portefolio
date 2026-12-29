"""Planche-contact : python planche.py <format> <sortie> <colonnes> t1 t2 … [--essai]"""
import sys, cv2, numpy as np, film
f, s, c = sys.argv[1], sys.argv[2], int(sys.argv[3]); T = [float(x) for x in sys.argv[4:] if not x.startswith("-")]; I = []
for t in T: i = film.image(f, int(t*24), "--essai" in sys.argv); l = 640 if f == "paysage" else 360; i = cv2.resize(i, (l, l*i.shape[0]//i.shape[1]), interpolation=cv2.INTER_AREA); cv2.putText(i, f"{t:g}", (8, 24), 0, .6, (80, 255, 255), 2); I.append(i)
I += [I[0]*0]*(-len(I) % c); cv2.imwrite(s, np.vstack([np.hstack(I[k:k+c]) for k in range(0, len(I), c)]))
