"""Trajectoire de caméra, partagée par le tournage (plateau.py) et le montage (film.py)."""
import math, numpy as np
def pose(c, V, sur=1.0, s=0.0):
    """Caméra au temps s dans [-1/2, 1/2] ; sur = marge de cadrage."""
    va = c.get("va", {}); lk = np.array(c["look"], float)+np.array(va.get("look", (0, 0, 0)), float)*s; W = c["W"]+va.get("W", 0)*s
    el, az = math.radians(c["el"]+va.get("el", 0)*s), math.radians(c["az"]+va.get("az", 0)*s); d = W*50/36
    p = lk+d*np.array([math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el)]); z = (p-lk)/d; x = np.cross([0, 0, 1], z); x /= np.linalg.norm(x); return p, np.stack([x, np.cross(z, x), z]), d, 36*sur
