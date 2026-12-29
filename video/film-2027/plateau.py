"""Le plateau : une table, de vrais documents, une fenêtre. 1 unité = 10 cm.
Chaque plan sort en deux images (jour diffus, soleil) et une carte de points 3D : film.py y rejoue la caméra
et l'ombre du feuillage image par image.   python plateau.py <format> <plan>[,plan…] [--essai]"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plateau_cam import pose
D = os.path.dirname(os.path.abspath(__file__)); T = D + "/tex/"; A4 = (2.97, 2.10)
rng = np.random.default_rng(3)
def mat(nom, tex=None, col=(.8, .8, .8), rough=.6, h=None, bump=.1, fibre=0, metal=0, coat=0, rep=None):
    m = bpy.data.materials.new(nom); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = .06 if fibre else .5
    if tex:
        i = n.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(T + tex, check_existing=True); i.interpolation = "Cubic"; l.new(i.outputs[0], b.inputs["Base Color"])
        if fibre:  # le blanc du papier n'est jamais 100 %
            x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[7].default_value = (.80, .785, .745, 1); l.new(i.outputs[0], x.inputs[6]); l.new(x.outputs[2], b.inputs["Base Color"])
    if h or fibre:
        bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .01
        if h: q = n.new("ShaderNodeTexImage"); q.image = bpy.data.images.load(T + h, check_existing=True); q.image.colorspace_settings.name = "Non-Color"; l.new(q.outputs[0], bp.inputs["Height"])
        else:
            q = n.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = 55; q.inputs["Detail"].default_value = 6; c = n.new("ShaderNodeTexCoord"); l.new(c.outputs["Object"], q.inputs["Vector"]); l.new(q.outputs[0], bp.inputs["Height"])
        l.new(bp.outputs[0], b.inputs["Normal"])
    return m
def grille(nom, w, h, z, m, nx=60, ny=44):
    xs, ys = np.linspace(-w/2, w/2, nx), np.linspace(-h/2, h/2, ny); v = [(x, y, z(x, y)) for y in ys for x in xs]
    f = [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    me = bpy.data.meshes.new(nom); me.from_pydata(v, [], f); uv = me.uv_layers.new()
    for lo in me.loops: k = lo.vertex_index; uv.data[lo.index].uv = ((k % nx)/(nx-1), (k//nx)/(ny-1))
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); me.materials.append(m); return o
def feuille(tex, x=0, y=0, rot=0, z=.004, portrait=False, roule=.026, coin=0):
    w, h = A4 if not portrait else A4[::-1]; a, b, c = rng.uniform(-1, 1, 3); s = 1 if coin >= 0 else -1
    def haut(px, py):
        u, v = px/w+.5, py/h+.5; e = max(0, abs(u-.5)*2-.55)/.45
        k = max(0, (u if s > 0 else 1-u) + v - 1.35)/.65
        return z + roule*(e**2)*(.6+.4*a*(v-.5)) + .006*math.sin(3*u+2*b)*math.sin(2.4*v+c) + .006 + abs(coin)*k*k
    o = grille("feuille", w, h, haut, mat("p"+tex, tex, rough=.88, fibre=1, bump=.10)); o.location = (x, y, 0); o.rotation_euler[2] = math.radians(rot); return o   # sans épaisseur : une feuille, pas un carton
def tour(profil, x, y, m, n=72):
    v, f = [], []
    for r, z in profil: v += [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z) for i in range(n)]
    for j in range(len(profil)-1): f += [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for i in range(n)]
    me = bpy.data.meshes.new("t"); me.from_pydata(v, [], f); [setattr(p, "use_smooth", True) for p in me.polygons]; o = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(o); me.materials.append(m); o.location = (x, y, 0); return o
def crayon(x, y, rot, z=.045, col=(.02, .11, .085)):
    r = .036; mm = [mat("vernis", col=col, rough=.35, coat=.4), mat("cedre", col=(.55, .33, .17), rough=.8), mat("mine", col=(.03, .03, .035), rough=.45), mat("bague", col=(.75, .6, .35), rough=.3, metal=1)]
    segs = [(-.80, -.72, r, r, 3), (-.72, .62, r, r, 0), (.62, .80, r, .010, 1), (.80, .845, .010, .002, 2)]
    e = bpy.data.objects.new("crayon", None); bpy.context.collection.objects.link(e)
    for a, b, r1, r2, k in segs:
        bpy.ops.mesh.primitive_cone_add(vertices=6 if k in (0,) else 32, radius1=r1, radius2=r2, depth=b-a, location=((a+b)/2, 0, 0), rotation=(0, math.pi/2, 0)); o = bpy.context.object; o.data.materials.append(mm[k]); o.parent = e
    e.location = (x, y, z); e.rotation_euler[2] = math.radians(rot)
def telephone(x, y, rot, z=0):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (.74, 1.53, .085); bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new("b", "BEVEL"); b.width = .036; b.segments = 5; o.data.materials.append(mat("coque", col=(.012, .013, .015), rough=.12, coat=.6)); [setattr(p, "use_smooth", True) for p in o.data.polygons]
    # coins arrondis vus de dessus
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z) > .01], offset=.10, segments=10, affect="EDGES", profile=.5); bm.to_mesh(o.data); bm.free()
    o.location = (x, y, z+.0425+.004); o.rotation_euler[2] = math.radians(rot); R = Matrix.Rotation(math.radians(rot), 3, "Z")
    return [list(R @ Vector((sx*.345, sy*.735, 0)) + Vector((x, y, z+.0885))) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
def tasse(x, y):
    tour([(0, .02), (.24, .02), (.30, .05), (.37, .30), (.40, .72), (.385, .73), (.355, .30), (.28, .09), (0, .08)], x, y, mat("gres", col=(.62, .57, .48), rough=.45, coat=.25)); tour([(0, .56), (.372, .56)], x, y, mat("the", col=(.10, .028, .008), rough=.04))
def tissu(x, y, rot, w=2.4, h=7.2):
    o = grille("tissu", w, h, lambda a, b: .034+.010*math.sin(a*2.6+b*.8)+.006*math.sin(b*2.1), mat("tissu", "tissu.png", rough=.95, h="tissu_h.png", bump=.7), 40, 90); o.location = (x, y, 0); o.rotation_euler[2] = math.radians(rot); s = o.modifiers.new("e", "SOLIDIFY"); s.thickness = .02
def px(x, y): return ((x/1684-.5)*A4[0], (.5-y/1191)*A4[1])   # un point du certificat -> la table
C = lambda i: f"cert{i:02d}.png"
# Décors. Renvoie (réglages caméra, coins de l'écran du téléphone s'il y en a un).
def plan(nom, V):
    ecran = None; a = nom.split("_")[0]
    if a == "lecon":
        feuille("liv-03.png", 0, 0, 4, portrait=True, coin=.22); feuille("liv-04.png", 2.3, .35, -7, portrait=True); crayon(.72, .52, 62, z=.06)
        cam = dict(look=(.05, .98, 0) if not V else (0, .75, 0), W=2.5 if not V else 1.9, el=27 if not V else 48, az=-16, f=1.9, va=dict(look=(-.16, 0, 0), az=5))
    elif a == "kobo":
        feuille("gw1.png", -.9, .1, 7, portrait=True); feuille("liv-05.png", 1.5, .7, -11, portrait=True); ecran = telephone(.25, -.05, -8, z=.02); crayon(1.15, -.55, 100)
        cam = dict(look=(.1, .0, .05) if not V else (.22, .05, .05), W=2.7 if not V else 1.35, el=52, az=9, f=3.2, va=dict(W=-.22, az=-5))
    elif a == "enonce":
        feuille("gw1.png", 0, 0, -9, portrait=True, coin=.15); feuille("gw2.png", 2.25, .2, 5, portrait=True); crayon(.42, .62, 24, z=.055); tissu(-3.0, 0, 6)
        cam = dict(look=(-.05, .92, 0) if not V else (-.1, .75, 0), W=2.6 if not V else 1.95, el=34 if not V else 52, az=14, f=2.4, va=dict(look=(.18, .05, 0)))
    elif a == "titre":
        for i, d in enumerate([(-.06, .05, 3), (.05, -.04, -2), (0, 0, 0)]): feuille(C([5, 9, 8][i]), d[0], d[1], d[2]+6, z=.004+.02*i, roule=.03 if i == 2 else .004, coin=.12 if i == 2 else 0)
        tissu(-3.4, .2, 4); X, Y = px(500, 300); cam = dict(look=(X+.05, Y+.03, .03), W=2.35 if not V else 2.0, el=33 if not V else 50, az=-12, f=2.0, va=dict(look=(.22, 0, 0), az=4))
    elif a == "sceau":
        for i in range(4): feuille(C(12-i), .02*i, .015*i, 8-i*2, z=.004+.018*i, roule=.02 if i == 3 else .004)
        X, Y = px(1480, 1010); cam = dict(look=(X+.20, Y+.03, .06) if not V else (X+.10, Y+.02, .06), W=.98 if not V else .66, el=40, az=16, f=4, va=dict(W=-.10, az=-6))
    elif a == "nom":
        i = int(nom.split("_")[1]); feuille("blanc.png", .1, .05, 9, roule=.003); feuille(C(i), 0, 0, 5, z=.034, roule=.024); crayon(-1.62, .55, 84)
        X, Y = px(690, 440); cam = dict(look=(X, Y, .02) if not V else (X-.03, Y-.42, .02), W=3.25 if not V else 2.75, el=43 if not V else 60, az=-6, f=2.0, va=dict(W=-.05))
    elif a == "promotion":
        ordre = [13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]; k = 0
        rangs = [(5, 2.45), (4, 0), (4, -2.45)] if not V else [(2, 5.6), (3, 3.2), (3, .8), (3, -1.6), (2, -4.0)]
        for n, y in rangs:
            for j in range(n): feuille(C(ordre[k]), (j-(n-1)/2)*3.28+rng.uniform(-.06, .06), y+rng.uniform(-.06, .06), rng.uniform(-2.5, 2.5), roule=.035); k += 1
        cam = dict(look=(0, 0, 0) if not V else (0, -.5, 0), W=16.4 if not V else 10.9, el=66 if not V else 76, az=0, f=11, va=dict(W=1.4, el=6))
    elif a == "etapes":
        for i in range(3): feuille(f"gw{i+1}.png", -1.5+i*2.3 if not V else -.55+i*.75, -.35+i*.55 if not V else -1.7+i*2.35, -6+i*3, portrait=True, z=.004+.05*(2-i), roule=.012, coin=.05)
        crayon(-.42 if not V else .75, -.7, 78); cam = dict(look=(.55, .75, 0) if not V else (.1, .55, 0), W=4.6 if not V else 2.9, el=31 if not V else 56, az=-20 if not V else -6, f=2.6, va=dict(look=(.75, .12, 0) if not V else (.12, .8, 0)))
    elif a == "page":
        i = int(nom.split("_")[1]); feuille("blanc.png", .06, -.04, -5, portrait=True, roule=.003); feuille(f"liv-{i+1:02d}.png", 0, 0, 3, z=.034, portrait=True, roule=.024); crayon(1.35, .4, 97)
        cam = dict(look=(-.12, 1.02, .02) if not V else (-.08, .86, .02), W=2.05 if not V else 1.8, el=44 if not V else 60, az=8, f=2.2, va=dict(W=-.05))
    elif a == "cartes":
        for t, x, y, q in (("qint", -1.9, 1.5, 5), ("camp", 1.6, 1.75, -6), ("qtab", 2.9, -.5, 7), ("pipe", -2.6, -.95, -5), ("qsym", .35, -.15, 2)): feuille(t+".png", x, y, q, z=.004 if t != "qsym" else .06, roule=.006 if t != "qsym" else .026, coin=.1 if t == "qsym" else 0)
        crayon(1.0, -.85, 33, z=.06); cam = dict(look=(.2, .1, 0), W=4.4 if not V else 2.9, el=47 if not V else 60, az=11, f=4.0, va=dict(look=(-.28, .1, 0), az=-5))
    elif a in ("respiration", "nouvelle"):   # même cadre, même crayon : la page de 2027 vient se poser là où il n'y avait que la table
        if a == "nouvelle": feuille("a2027.png", 0, 0, -3, coin=.2)
        crayon(1.62 if not V else .95, -.62 if not V else -1.25, 28); tissu(3.1, 0, -5)
        cam = dict(look=(.05, 0, 0), W=3.9 if not V else 3.3, el=48 if not V else 58, az=-8, f=3.2, va=dict(W=-.3, az=5))
    elif a == "catalogue":
        feuille("a2027.png", -2.2, .7, 9); ecran = telephone(.2, 0, 6, z=.004); tasse(1.75 if not V else 1.1, 1.35 if not V else 1.75); tissu(3.3, 0, 3); crayon(-.75, -.65, 74)
        cam = dict(look=(.18, 0, .05), W=3.0 if not V else 1.30, el=57, az=-7, f=3.6, va=dict(W=-.3 if not V else -.1, az=6))
    elif a == "ensemble":                   # certifiés et parcours en cours sur la même table
        for q, x, y, o in ((C(3), -2.7, 1.9, 4), (C(10), .55, 2.1, -3), (C(6), -2.9, -1.6, -5)) if not V else ((C(3), -.9, 3.3, 4), (C(10), .75, -3.2, -4)): feuille(q, x, y, o)
        for q, x, y, o in (("gw2.png", 3.6, 1.35, 6), ("liv-05.png", 2.9, -1.9, -7), ("qsym.png", .25, -1.75, 3)) if not V else (("gw2.png", 1.25, .75, 6), ("liv-05.png", -1.25, .35, -5)): feuille(q, x, y, o, portrait=q != "qsym.png")
        tissu(-5.6 if not V else -3.4, 0, 3); tasse(1.35 if not V else 1.7, .35 if not V else 3.2); crayon(-1.0 if not V else .1, .1 if not V else -1.2, 20)
        cam = dict(look=(.1, .1, 0) if not V else (0, .1, 0), W=9.6 if not V else 5.4, el=66, az=-5, f=8, va=dict(W=-.9, az=6))
    elif a == "voeux":
        feuille("voeux.png", 0, 0, 2, coin=.14); tissu(-3.35 if not V else -2.55, 0, 3); crayon(2.0 if not V else 1.0, -.35 if not V else -1.6, 70); tasse(2.55 if not V else 1.2, 1.35 if not V else 2.0)
        cam = dict(look=(.05, .02, 0) if not V else (.0, .15, 0), W=4.7 if not V else 3.35, el=58, az=4, f=5, va=dict(W=-.55, az=-3))
    return cam, ecran
def rendre(fmt, nom, essai):
    V = fmt == "portrait"; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; global rng; rng = np.random.default_rng(sum(map(ord, nom.split("_")[0])))
    t = grille("table", 26, 14.7, lambda x, y: 0, mat("bois", "bois.png", rough=.42, h="bois_h.png", bump=.35), 2, 2); t.rotation_euler[2] = math.radians(0 if not V else 90)
    c, ecran = plan(nom, V); sur = 1.08 if nom[:4] in ("nom_", "page") else 1.17; p, R, d, cap = pose(c, V, sur)
    cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); bpy.context.collection.objects.link(co); sc.camera = co; M = Matrix(np.vstack([np.column_stack([R.T, p]), [0, 0, 0, 1]]).tolist()); co.matrix_world = M
    cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = cap; cd.lens = 50; cd.dof.use_dof = True; cd.dof.focus_distance = d; cd.dof.aperture_fstop = c["f"]*.1; cd.dof.aperture_blades = 9; cd.clip_start = .01
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; fond = w.node_tree.nodes["Background"]
    ar = bpy.data.lights.new("fen", "AREA"); ar.shape = "RECTANGLE"; ar.size = 9; ar.size_y = 6; ao = bpy.data.objects.new("fen", ar); bpy.context.collection.objects.link(ao); ao.location = (-9, 6.5, 6.5); ao.rotation_euler = (Vector((0, 0, 0))-ao.location).to_track_quat("-Z", "Y").to_euler()
    so = bpy.data.lights.new("sol", "SUN"); so.angle = math.radians(1.6); s2 = bpy.data.objects.new("sol", so); bpy.context.collection.objects.link(s2); s2.rotation_euler = Vector((.80, -.42, -.40)).to_track_quat("-Z", "Y").to_euler()
    k = .42 if essai else 1; sc.render.resolution_x, sc.render.resolution_y = [int(v*sur*k) for v in ((1920, 1080) if not V else (1080, 1920))]
    sc.render.engine = "CYCLES"; sc.cycles.samples = 14 if essai else (16 if nom[:4] in ("nom_", "page") else 22); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03; sc.render.use_persistent_data = True; sc.cycles.max_bounces = 4; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"; sc.render.image_settings.compression = 5
    dos = f"{D}/rendu/{'essai' if essai else 'plans'}"; os.makedirs(dos, exist_ok=True); base = f"{dos}/{fmt}-{nom}"
    for passe, (fen, soleil, ciel) in dict(jour=(270, 0, .07), soleil=(0, 1.25, 0)).items():
        ar.energy = fen; so.energy = soleil; fond.inputs[0].default_value = (.75, .87, 1, 1); fond.inputs[1].default_value = ciel; sc.render.filepath = f"{base}-{passe}.png"; bpy.ops.render.render(write_still=True)
    # Carte des points 3D vus par chaque pixel, à basse résolution : les objets sont presque plats.
    dg = bpy.context.evaluated_depsgraph_get(); gw, gh = (320, 180) if not V else (180, 320); P = np.zeros((gh, gw, 3), "f4"); o = Vector(p)
    for j in range(gh):
        for i in range(gw):
            u = ((i+.5)/gw-.5)*cap/50; v = (.5-(j+.5)/gh)*cap/50*sc.render.resolution_y/sc.render.resolution_x; q = R.T @ np.array([u, v, -1.0]); ok, loc, *_ = sc.ray_cast(dg, o, Vector(q).normalized())
            P[j, i] = loc if ok else p+q*(p[2]/max(-q[2], 1e-3))
    np.savez(base+".npz", P=P, ecran=np.array(ecran if ecran else []), cam=json.dumps(c), sur=sur)
if __name__ == "__main__":
    import time
    for n in sys.argv[2].split(","): t0 = time.time(); rendre(sys.argv[1], n, "--essai" in sys.argv); print("PLAN", sys.argv[1], n, round(time.time()-t0, 1), flush=True)
