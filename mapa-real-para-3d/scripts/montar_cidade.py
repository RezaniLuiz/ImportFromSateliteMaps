"""Monta a cidade em malhas a partir do mapa.json e exporta GLB. Roda dentro do Blender:

blender -b --factory-startup -P montar_cidade.py -- --mapa mapa.json --saida saida [--texturas texturas] [--previa] [--escala 3.571] [--detalhe 200]

Trabalha em metros (x leste, y norte, z altura); --escala é aplicada só na exportação (Roblox: 3.571 studs por metro).
"""
import argparse, json, math, os, random, sys
from collections import defaultdict
import bpy
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

ap = argparse.ArgumentParser(); ap.add_argument("--mapa", required=True); ap.add_argument("--saida", required=True); ap.add_argument("--texturas"); ap.add_argument("--previa", action="store_true")
ap.add_argument("--escala", type=float, default=3.571); ap.add_argument("--detalhe", type=float, default=200, help="raio, em metros, com janelas recuadas")
ap.add_argument("--celula", type=float, default=200); ap.add_argument("--max-tri", type=int, default=18000)
op = ap.parse_args(sys.argv[sys.argv.index("--") + 1:]); mapa = json.load(open(op.mapa, encoding="utf-8")); os.makedirs(op.saida, exist_ok=True); RAIO = mapa["raio"]
TAM = {"tijolo": 2.0, "telha": 2.4, "metal": 2.4, "concreto": 3.0, "calcada": 2.4, "asfalto": 7.0, "quintal": 8.0, "grama": 9.0}   # metros por ladrilho
CORES = [(.93, .92, .89), (.93, .87, .74), (.84, .76, .63), (.90, .75, .46), (.87, .64, .53), (.62, .75, .82), (.68, .79, .67), (.70, .70, .69)]; PESOS = [26, 20, 14, 9, 9, 6, 6, 10]
VERDE = {"wood", "forest", "grass", "park", "garden", "meadow", "scrub", "grassland", "recreation_ground", "village_green", "cemetery", "pitch"}

# ------------------------------------------------------------------ geometria plana
def area(g): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(g, g[1:] + g[:1])) / 2
def dentro(p, g):
    c = False; b = g[-1]
    for a in g:
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
        b = a
    return c
def dseg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; q = vx * vx + vy * vy; t = 0 if q == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / q)); return math.hypot(p[0] - a[0] - vx * t, p[1] - a[1] - vy * t)
def limpar(g, tol=.3):
    g = [tuple(p) for p in g]; g = g if area(g) > 0 else g[::-1]; mudou = True
    while mudou and len(g) > 3:
        mudou = False
        for i in range(len(g)):
            a, b, c = g[i - 1], g[i], g[(i + 1) % len(g)]
            if math.dist(a, b) < tol or dseg(b, a, c) < .08: g = g[:i] + g[i + 1:]; mudou = True; break
    return g
def adensar(g, fechado, m=9):
    r = []
    for a, b in zip(g, g[1:] + (g[:1] if fechado else [])): k = max(1, int(math.dist(a, b) / m)); r += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    return r if fechado else r + [g[-1]]
def cortar(g, c, n):   # mantém o lado (p-c).n >= 0
    r = []; f = [(p[0] - c[0]) * n[0] + (p[1] - c[1]) * n[1] for p in g]
    for i in range(len(g)):
        a, b, fa, fb = g[i - 1], g[i], f[i - 1], f[i]
        if (fa >= 0) != (fb >= 0): t = fa / (fa - fb); r.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if fb >= 0: r.append(b)
    return r
def retangulo(g):      # retângulo mínimo: centro, eixo maior, comprimento, largura
    m = None
    for a, b in zip(g, g[1:] + g[:1]):
        l = math.dist(a, b)
        if l < .3: continue
        c, s = (b[0] - a[0]) / l, (b[1] - a[1]) / l; u = [p[0] * c + p[1] * s for p in g]; v = [-p[0] * s + p[1] * c for p in g]; w, h = max(u) - min(u), max(v) - min(v)
        if m is None or w * h < m[0]: uu, vv = (max(u) + min(u)) / 2, (max(v) + min(v)) / 2; m = (w * h, (uu * c - vv * s, uu * s + vv * c), (c, s), w, h)
    _, ce, ax, w, h = m; return (ce, ax, w, h) if w >= h else (ce, (-ax[1], ax[0]), h, w)
class Grade:           # busca por vizinhança
    def __init__(s, c): s.c = c; s.d = defaultdict(list)
    def por(s, o, g, m=0):
        xs, ys = [p[0] for p in g], [p[1] for p in g]
        for i in range(int((min(xs) - m) // s.c), int((max(xs) + m) // s.c) + 1):
            for j in range(int((min(ys) - m) // s.c), int((max(ys) + m) // s.c) + 1): s.d[i, j].append(o)
    def em(s, p): return s.d.get((int(p[0] // s.c), int(p[1] // s.c)), ())

# ------------------------------------------------------------------ relevo
rel = mapa.get("relevo")
def Z(x, y):
    if not rel: return 0.0
    g, n = rel["z"], len(rel["z"]); u, v = [min(max((q - rel["origem"]) / rel["passo"], 0), n - 1.001) for q in (x, y)]; i, j = int(u), int(v); a, b = u - i, v - j
    return (g[j][i] * (1 - a) + g[j][i + 1] * a) * (1 - b) + (g[j + 1][i] * (1 - a) + g[j + 1][i + 1] * a) * b

# ------------------------------------------------------------------ acumulador: uma malha por material e célula
M = defaultdict(lambda: ([], [], [], []))
def faces(mat, pts, uvs, ts, cor=(1, 1, 1)):
    c = pts[0]; v, t, u, k = M[mat, int(c[0] // op.celula), int(c[1] // op.celula)]; i = len(v); v += pts; u += uvs; k += cor if isinstance(cor, list) else [cor] * len(pts); t += [(a + i, b + i, d + i) for a, b, d in ts]
def poli(mat, pts, uvs, cor=(1, 1, 1)): faces(mat, pts, uvs, [(0, k, k + 1) for k in range(1, len(pts) - 1)], cor)
def tampa(mat, g, z, uv=None, inverte=False):
    T = [(a, b, c) if area([g[a], g[b], g[c]]) > 0 else (a, c, b) for a, b, c in geometry.tessellate_polygon([[Vector((*p, 0)) for p in g]]) if abs(area([g[a], g[b], g[c]])) > 1e-5]
    k = TAM.get(mat, 3); faces(mat, [(*p, z(p)) for p in g], uv or [(p[0] / k, p[1] / k) for p in g], [(a, c, b) for a, b, c in T] if inverte else T)
class Parede:          # u ao longo, z altura, o para fora
    def __init__(s, a, b): s.L = math.dist(a, b); s.a = a; s.d = ((b[0] - a[0]) / s.L, (b[1] - a[1]) / s.L); s.n = (s.d[1], -s.d[0])
    def p(s, u, z, o=0.0): return (s.a[0] + s.d[0] * u + s.n[0] * o, s.a[1] + s.d[1] * u + s.n[1] * o, z)
    def q(s, mat, u0, u1, z0, z1, o=0.0, uv=None, cor=(1, 1, 1), pe=None):
        k = TAM.get(mat, 3.2); c = cor if pe is None else [tuple(x * (.76 + .24 * max(0, min(1, (z - pe) / .8))) for x in cor) for z in (z0, z0, z1, z1)]   # pé da parede sujo
        poli(mat, [s.p(u0, z0, o), s.p(u1, z0, o), s.p(u1, z1, o), s.p(u0, z1, o)], uv or [(u0 / k, z0 / k), (u1 / k, z0 / k), (u1 / k, z1 / k), (u0 / k, z1 / k)], c)
    def caixa(s, mat, u0, u1, z0, z1, o0, o1, cor=(1, 1, 1)):
        k = TAM.get(mat, 3.2)
        for P in (((u0, z0, o1), (u1, z0, o1), (u1, z1, o1), (u0, z1, o1)), ((u0, z1, o1), (u1, z1, o1), (u1, z1, o0), (u0, z1, o0)), ((u0, z0, o0), (u1, z0, o0), (u1, z0, o1), (u0, z0, o1)), ((u0, z0, o0), (u0, z0, o1), (u0, z1, o1), (u0, z1, o0)), ((u1, z0, o1), (u1, z0, o0), (u1, z1, o0), (u1, z1, o1))):
            poli(mat, [s.p(*a) for a in P], [((a[0] + a[2]) / k, (a[1] + a[2]) / k) for a in P], cor)

# ------------------------------------------------------------------ prédios
PR = []; GP = Grade(25)
for b in mapa["predios"]:
    g = limpar(b["g"])
    if len(g) < 3 or area(g) < 5: continue
    c = (sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g))
    if math.hypot(*c) > RAIO: continue
    q = dict(b, g=g, c=c, z=min(Z(*p) for p in g)); q["topo"] = q["z"] + max(2.4, b["altura"]); PR.append(q); GP.por(q, g, 1)
def encostado(p, eu, z): return any(o is not eu and o["topo"] > z - .6 and dentro(p, o["g"]) for o in GP.em(p))
def janela(w, u, z, lg, al, R, det, cor):
    vid = "vidro_" + R.choices("ABC", (45, 30, 25))[0]; t = R.randrange(16); x, y = t % 4 * .25, t // 4 * .25; uv = [(x + .004, y + .004), (x + .246, y + .004), (x + .246, y + .246), (x + .004, y + .246)]; u1, z1 = u + lg, z + al
    if not det: w.q("caixilho", u - .06, u1 + .06, z - .06, z1 + .06, .02); w.q(vid, u, u1, z, z1, .035, uv); return
    r, f = -.14, .05
    for P in (((u, z, 0), (u1, z, 0), (u1, z, r), (u, z, r)), ((u, z1, r), (u1, z1, r), (u1, z1, 0), (u, z1, 0)), ((u, z, r), (u, z1, r), (u, z1, 0), (u, z, 0)), ((u1, z, 0), (u1, z1, 0), (u1, z1, r), (u1, z, r))): poli("parede", [w.p(*a) for a in P], [(0, 0), (.1, 0), (.1, .1), (0, .1)], cor)
    w.caixa("concreto", u - .08, u1 + .08, z - .07, z, 0, .07); w.q(vid, u, u1, z, z1, r + .01, uv); n = max(2, round(lg / .65))
    for a, b, c, e in [(u, u1, z, z + f), (u, u1, z1 - f, z1), (u, u + f, z + f, z1 - f), (u1 - f, u1, z + f, z1 - f)] + [(u + lg * i / n - .02, u + lg * i / n + .02, z + f, z1 - f) for i in range(1, n)]: w.q("caixilho", a, b, c, e, r + .05)
def fachada(w, z0, z1, furos, cor, pe):
    us = sorted({0, w.L, *[f[0] for f in furos], *[f[1] for f in furos]})
    for a, b in zip(us, us[1:]):
        if b - a < 1e-4: continue
        z = z0
        for f in sorted((f for f in furos if f[0] < b - 1e-4 and f[1] > a + 1e-4), key=lambda f: f[2]) + [(0, 0, z1, z1)]:
            corte = pe + .8
            if f[2] > z:
                if z < corte < f[2]: w.q("parede", a, b, z, corte, cor=cor, pe=pe); z = corte
                w.q("parede", a, b, z, f[2], cor=cor, pe=pe)
            z = f[3]
def predio(b):
    R = random.Random(b["id"]); g, z0, topo = b["g"], b["z"], b["topo"]; H = topo - z0; ce, ax, rw, rh = retangulo(g); cheio = area(g) / (rw * rh); det = math.hypot(*b["c"]) < op.detalhe
    v = R.uniform(.92, 1.03); cor = tuple(min(1, x * v) for x in R.choices(CORES, PESOS)[0]); n = max(1, round(H / 3)); nv = (-ax[1], ax[0])
    agua = b.get("telhado") not in ("flat",) and H < 10 and cheio > .62 and rh < 16 and R.random() < .75; inc = .30 if agua else 0; beira = topo - min(rh / 2 * inc, H * .35)
    alt = lambda p: beira + (rh / 2 - abs((p[0] - ce[0]) * nv[0] + (p[1] - ce[1]) * nv[1])) * inc if agua else topo
    fh = (beira - z0) / n; lados = [Parede(a, c) for a, c in zip(g, g[1:] + g[:1])]
    for w in lados:
        base = min(Z(*w.p(0, 0)[:2]), Z(*w.p(w.L, 0)[:2]), z0) - .6; js = []
        if w.L > 1.9 and H > 2.6 and not encostado(w.p(w.L / 2, 0, .6)[:2], b, beira):
            lg = R.choice((1.2, 1.5, 1.5, 2.0)) if n < 4 else 1.6; passo = lg + 1.4; ct = max(1, int((w.L - .7) // passo)); lg = min(lg, w.L - .9)
            for k in range(n):
                for i in range(ct):
                    if n < 4 and R.random() < .15: continue
                    al = min(1.15, fh - 1.35)
                    if al > .45: js.append((w.L * (i + .5) / ct - lg / 2, z0 + k * fh + .95, lg, al))
        fachada(w, base, beira, [(u, u + l, z, z + a) for u, z, l, a in js] if det else [], cor, z0)
        for u, z, l, a in js: janela(w, u, z, l, a, R, det, cor)
        if agua:       # empena até o telhado
            va, vb = [(p[0] - ce[0]) * nv[0] + (p[1] - ce[1]) * nv[1] for p in (w.p(0, 0), w.p(w.L, 0))]; cs = [0, w.L] if va * vb >= 0 else [0, w.L * va / (va - vb), w.L]
            for u0, u1 in zip(cs, cs[1:]):
                a, c = alt(w.p(u0, 0)), alt(w.p(u1, 0))
                if max(a, c) - beira > .02: poli("parede", [w.p(u0, beira), w.p(u1, beira), w.p(u1, c), w.p(u0, a)], [(u0 / 3.2, 0), (u1 / 3.2, 0), (u1 / 3.2, (c - beira) / 3.2), (u0 / 3.2, (a - beira) / 3.2)], cor)
    if agua:
        og = []
        for i in range(len(g)): w1, w2 = lados[i - 1], lados[i]; q = max(1 + w1.n[0] * w2.n[0] + w1.n[1] * w2.n[1], .45); og.append((g[i][0] + (w1.n[0] + w2.n[0]) / q * .5, g[i][1] + (w1.n[1] + w2.n[1]) / q * .5))
        for s in (1, -1):
            h = cortar(og, ce, (nv[0] * s, nv[1] * s))
            if len(h) < 3 or abs(area(h)) < .2: continue
            h = h if area(h) > 0 else h[::-1]; uv = [(((p[0] - ce[0]) * ax[0] + (p[1] - ce[1]) * ax[1]) / 2.4, -abs((p[0] - ce[0]) * nv[0] + (p[1] - ce[1]) * nv[1]) * math.hypot(1, inc) / 2.4) for p in h]
            tampa("telha", h, lambda p: alt(p) + .13, uv); tampa("concreto", h, alt, inverte=True)
        for a, c in zip(og, og[1:] + og[:1]):      # espessura do beiral, partida na cumeeira
            w = Parede(a, c); va, vb = [(p[0] - ce[0]) * nv[0] + (p[1] - ce[1]) * nv[1] for p in (a, c)]; cs = [0, w.L] if va * vb >= 0 else [0, w.L * va / (va - vb), w.L]
            for u0, u1 in zip(cs, cs[1:]): p, q = alt(w.p(u0, 0)), alt(w.p(u1, 0)); poli("telha", [w.p(u0, p), w.p(u1, q), w.p(u1, q + .13), w.p(u0, p + .13)], [(u0 / 2.4, 0), (u1 / 2.4, 0), (u1 / 2.4, .05), (u0 / 2.4, .05)])
    else:
        tampa("concreto", g, lambda p: topo); ph = .95 if n > 3 else .6
        for w in lados: w.q("parede", 0, w.L, beira, topo + ph, cor=cor); Parede(w.p(w.L, 0, -.15)[:2], w.p(0, 0, -.15)[:2]).q("parede", 0, w.L, topo, topo + ph, cor=cor); w.caixa("concreto", -.03, w.L + .03, topo + ph, topo + ph + .05, -.18, .05)
for b in PR: predio(b)

# ------------------------------------------------------------------ chão com bordas de rua reais
GR = Grade(30)
for r in mapa["ruas"]:
    for a, b in zip(r["g"], r["g"][1:]): GR.por((a, b, r["largura"] / 2, r["tipo"]), [a, b], 20)
def rua(p): return min(((dseg(p, a, b) - l, t) for a, b, l, t in GR.em(p)), default=(99, ""))
verdes = [limpar(a["g"]) for a in mapa["areas"] if a["tipo"] in VERDE]; vs, es = [], []; RT = RAIO + 20
def linha(g): i = len(vs); vs.extend(g); es.extend((i + j, i + (j + 1) % len(g)) for j in range(len(g)))
for r in mapa["ruas"]:
    # só o trecho dentro da área: uma rua que sai e volta vira pedaços
    trechos, at = [], []
    for p in adensar([tuple(p) for p in r["g"]], False):
        if math.hypot(*p) < RT - 8:
            if not at or math.dist(p, at[-1]) > .05: at.append(p)
        elif at: trechos.append(at); at = []
    trechos.append(at)
    for g in trechos:
        if len(g) < 2: continue
        for extra in ((0, 2.0) if r["tipo"] != "service" else (0,)):
            hw = r["largura"] / 2 + extra; A, B = [], []
            for i, p in enumerate(g):
                n = Parede(g[max(0, i - 1)], g[min(len(g) - 1, i + 1)]).n if math.dist(g[max(0, i - 1)], g[min(len(g) - 1, i + 1)]) > .01 else (1, 0); A.append((p[0] + n[0] * hw, p[1] + n[1] * hw)); B.append((p[0] - n[0] * hw, p[1] - n[1] * hw))
            linha(A + B[::-1])
for g in verdes:
    if all(math.hypot(*p) < RT for p in g): linha(adensar(g, True))
linha([(RT * math.cos(i * math.pi / 48), RT * math.sin(i * math.pi / 48)) for i in range(96)])
q = int(RT // 12) + 1; vs += [(i * 12 + (j % 2) * 6, j * 12) for i in range(-q, q) for j in range(-q, q) if math.hypot(i * 12 + 6, j * 12) < RT - 6]
cv, _, cf, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in vs], es, [], 0, .02); zc = [Z(*p) for p in cv]; FU = []; bv = []
manto = lambda p: 1 - .22 * max(0, min(1, .5 + .5 * math.sin(p[0] / 17 + 2 * math.sin(p[1] / 29)) * math.cos(p[1] / 21)))
for f in cf:
    g = [tuple(cv[i]) for i in f]; c = (sum(p[0] for p in g) / 3, sum(p[1] for p in g) / 3)
    if math.hypot(*c) > RT or abs(area(g)) < 1e-4: continue
    d, t = rua(c); m = "asfalto" if d < 0 else "calcada" if d < 2 and t != "service" else "grama" if any(dentro(c, v) for v in verdes) else "quintal"; up = 0 if m == "asfalto" else .15
    f = f if area(g) > 0 else f[::-1]; pts = [(*cv[i], zc[i] + up) for i in f]; FU.append((f, up)); bv.append(pts); faces(m, pts, [(p[0] / TAM[m], p[1] / TAM[m]) for p in pts], [(0, 1, 2)], [(manto(p),) * 3 for p in pts])
arestas = defaultdict(list)
for f, up in FU:
    for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): arestas[min(a, b), max(a, b)].append((a, b, up))
for l in arestas.values():     # meio-fio onde há degrau; saia de 1,2 m na borda externa
    a, b, hi = max(l, key=lambda q: q[2]); lo = min(q[2] for q in l) if len(l) > 1 else hi - 1.2
    if hi - lo > .01: w = math.dist(cv[a], cv[b]) / 3; poli("concreto", [(*cv[a], zc[a] + lo - .02), (*cv[b], zc[b] + lo - .02), (*cv[b], zc[b] + hi), (*cv[a], zc[a] + hi)], [(0, 0), (w, 0), (w, .06), (0, .06)])
chao = BVHTree.FromPolygons([p for t in bv for p in t], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(bv))])
def piso(x, y): h = chao.ray_cast(Vector((x, y, 9999)), Vector((0, 0, -1)))[0]; return h.z if h else Z(x, y)

# ------------------------------------------------------------------ árvores e postes mapeados
def tubo(mat, x, y, z0, z1, r0, r1, n=6, cor=(1, 1, 1)):
    c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for a, b in zip(c, c[1:] + c[:1]): poli(mat, [(x + a[0] * r0, y + a[1] * r0, z0), (x + b[0] * r0, y + b[1] * r0, z0), (x + b[0] * r1, y + b[1] * r1, z1), (x + a[0] * r1, y + a[1] * r1, z1)], [(0, 0), (.2, 0), (.2, 1), (0, 1)], cor)
def arvore(x, y, R):
    z = piso(x, y); h = R.uniform(5, 9); tubo("tronco", x, y, z - .2, z + h * .55, .16, .10); k = R.uniform(.75, 1.05)
    for _ in range(11):        # copa: cartões de folha cruzados
        a, e, s = R.uniform(0, math.pi * 2), R.uniform(-.5, .5), h * R.uniform(.22, .32); o = Vector((x + math.cos(a) * h * R.uniform(0, .16), y + math.sin(a) * h * R.uniform(0, .16), z + h * R.uniform(.55, .85))); u = Vector((math.cos(a), math.sin(a), e)).normalized(); v = u.cross(Vector((math.sin(a) * .6, -math.cos(a) * .6, .8))).normalized()
        poli("folha", [tuple(o - u * s - v * s), tuple(o + u * s - v * s), tuple(o + u * s + v * s), tuple(o - u * s + v * s)], [(0, 0), (1, 0), (1, 1), (0, 1)], (k, k, k))
R = random.Random(7); na = 0
def livre(p): return math.hypot(*p) < RAIO and rua(p)[0] > 1 and not any(dentro(p, b["g"]) for b in GP.em(p))
for p in mapa["pontos"]:
    x, y = p["p"]
    if math.hypot(x, y) > RAIO: continue
    if p["tipo"] == "tree": arvore(x, y, R); na += 1
    elif p["tipo"] in ("street_lamp", "pole"): z = piso(x, y); tubo("concreto", x, y, z - .3, z + 8, .14, .09, 8); tubo("luminaria", x, y, z + 7.9, z + 8.1, .3, .22, 8)
for a, g in zip([a for a in mapa["areas"] if a["tipo"] in VERDE], verdes):       # mata: posição aproximada
    if a["tipo"] not in ("wood", "forest", "scrub"): continue
    xs, ys = [p[0] for p in g], [p[1] for p in g]
    for _ in range(min(400, int(area(g) / 45))):
        p = (R.uniform(min(xs), max(xs)), R.uniform(min(ys), max(ys)))
        if dentro(p, g) and livre(p): arvore(*p, R); na += 1

# ------------------------------------------------------------------ malhas, conferência, exportação
SOLO = {"asfalto", "calcada", "grama", "quintal"}; normais = defaultdict(lambda: Vector())
for (m, *_), (v, t, u, k) in M.items():
    if m in SOLO:
        for f in t:
            a, b, c = (Vector(v[i]) for i in f); n = (b - a).cross(c - a)
            for i in f: normais[round(v[i][0] * 50), round(v[i][1] * 50)] += n
bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}; objs = []; E = op.escala; indice = {}
def material(n):
    if n not in mats: mats[n] = bpy.data.materials.new(n)
    return mats[n]
for (m, cx, cy), (v, t, u, k) in sorted(M.items()):
    t = [f for f in t if (Vector(v[f[1]]) - Vector(v[f[0]])).cross(Vector(v[f[2]]) - Vector(v[f[0]])).length > 1e-7]
    for parte in range(math.ceil(len(t) / op.max_tri)):
        ix, F = {}, []
        for f in t[parte * op.max_tri:(parte + 1) * op.max_tri]: F.append([ix.setdefault(i, len(ix)) for i in f])
        P = list(ix); nome = f"{m}_{cx:+d}{cy:+d}_{parte}"; me = bpy.data.meshes.new(nome); me.from_pydata([[c * E for c in v[i]] for i in P], [], F); uv = me.uv_layers.new(name="UV")
        for lo in me.loops: uv.data[lo.index].uv = u[P[lo.vertex_index]]
        ca = me.color_attributes.new("Cor", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", [x for i in P for x in (*k[i], 1)])    # valor sRGB direto, como o Roblox lê
        if m in SOLO: me.normals_split_custom_set_from_vertices([normais[round(v[i][0] * 50), round(v[i][1] * 50)].normalized() for i in P])
        me.materials.append(material(m)); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); objs.append(o)
        lo_, hi_ = [[f(p.co[e] for p in me.vertices) for e in range(3)] for f in (min, max)]
        indice[nome] = {"material": m, "tri": len(F), "vert": len(P), "min": [lo_[0], lo_[2], -hi_[1]], "max": [hi_[0], hi_[2], -lo_[1]]}      # eixos do GLB: Y para cima, norte = -Z
grandes = [n for n, i in indice.items() if max(a - b for a, b in zip(i["max"], i["min"])) > 2048]; por = defaultdict(int)
for i in indice.values(): por[i["material"]] += i["tri"]
print("MALHAS", len(objs), "TRI", sum(por.values()), "PREDIOS", len(PR), "ARVORES", na, "ACIMA_DE_2048", len(grandes)); print("POR_MATERIAL", dict(sorted(por.items(), key=lambda a: -a[1])))
flut = max((max(b["z"] - piso(*p) for p in b["g"]) for b in PR), default=0); print("BASE_ACIMA_DO_CHAO_M", round(max(0, flut - .6), 2))
partes, at, sz = [], [], 0
for o in objs:
    b = indice[o.name]["vert"] * 48 + indice[o.name]["tri"] * 12
    if at and sz + b > 17e6: partes.append(at); at, sz = [], 0
    at.append(o); sz += b
if at: partes.append(at)
for n, g in enumerate(partes, 1):
    for o in objs: o.select_set(o in g)
    arq = os.path.join(op.saida, f"cidade_{n}.glb"); bpy.ops.export_scene.gltf(filepath=arq, export_format="GLB", use_selection=True, export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False)
    for o in g: indice[o.name]["arquivo"] = os.path.basename(arq)
    print("GLB", os.path.basename(arq), len(g), "malhas", round(os.path.getsize(arq) / 1e6, 1), "MB")
json.dump({"escala": E, "creditos": mapa["creditos"], "malhas": indice}, open(os.path.join(op.saida, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ prévia
if op.previa:
    TEX = {"parede": "reboco", "vidro_A": "vidro", "vidro_B": "vidro", "vidro_C": "vidro", "tronco": "porta"}; LISO = {"caixilho": (.8, .8, .8, 1), "luminaria": (.9, .87, .75, 1)}
    for n, mt in mats.items():
        mt.use_nodes = True; N, Lk = mt.node_tree.nodes, mt.node_tree.links; bs = next(x for x in N if x.type == "BSDF_PRINCIPLED"); arq = lambda s: os.path.join(op.texturas or "", f"{TEX.get(n, n)}_{s}.png")
        if n in LISO or not op.texturas or not os.path.exists(arq("cor")): bs.inputs["Base Color"].default_value = LISO.get(n, (.6, .6, .6, 1)); continue
        def img(s, dado):
            x = N.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(os.path.abspath(arq(s))); x.image.colorspace_settings.name = "Non-Color" if dado else "sRGB"; return x
        c = img("cor", False); at_ = N.new("ShaderNodeVertexColor"); at_.layer_name = "Cor"; gm = N.new("ShaderNodeGamma"); gm.inputs[1].default_value = 2.2; mx = N.new("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"
        Lk.new(at_.outputs[0], gm.inputs[0]); Lk.new(c.outputs[0], mx.inputs[0]); Lk.new(gm.outputs[0], mx.inputs[1]); Lk.new(mx.outputs[0], bs.inputs["Base Color"]); Lk.new(img("rug", True).outputs[0], bs.inputs["Roughness"])
        nm = N.new("ShaderNodeNormalMap"); Lk.new(img("nrm", True).outputs[0], nm.inputs["Color"]); Lk.new(nm.outputs[0], bs.inputs["Normal"])
        if n == "folha": Lk.new(c.outputs[1], bs.inputs["Alpha"])
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.image_settings.file_format = "JPEG"; sc.view_settings.view_transform = "AgX"
    wd = bpy.data.worlds.new("Ceu"); sc.world = wd; wd.use_nodes = True; bg = next(x for x in wd.node_tree.nodes if x.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .70, .92, 1); bg.inputs[1].default_value = .8
    sol = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sol.data.energy = 3.5; sol.data.angle = .01; sol.rotation_euler = (math.radians(48), 0, math.radians(35)); sc.collection.objects.link(sol)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 1e5
    vias = [r for r in mapa["ruas"] if r["tipo"] != "service"] or mapa["ruas"]; seg = min(((a, b) for r in vias for a, b in zip(r["g"], r["g"][1:]) if math.dist(a, b) > 15), key=lambda s: math.hypot((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2), default=((0, 0), (30, 0)))
    (ax_, ay_), (bx_, by_) = seg; vistas = {"topo": ((0, 0, RAIO * 2.1), (0, .01, 0)), "aerea": ((RAIO * .75, -RAIO * .75, RAIO * .5), (0, 0, 0)), "rua": ((ax_, ay_, piso(ax_, ay_) + 2.2), (bx_, by_, piso(bx_, by_) + 3))}
    for n, (p, alvo) in vistas.items():
        cam.location = [c * E for c in p]; d = Vector(alvo) - Vector(p); cam.rotation_euler = (0, 0, 0) if n == "topo" else d.to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 36 if n == "topo" else 28; sc.render.filepath = os.path.abspath(os.path.join(op.saida, f"previa_{n}.jpg")); bpy.ops.render.render(write_still=True); print("PREVIA", n)
