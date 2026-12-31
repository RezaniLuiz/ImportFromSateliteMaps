"""Gera texturas PBR ladrilháveis por fórmula: cor, normal (OpenGL) e rugosidade. Precisa só de numpy.

python texturas_pbr.py --saida texturas
"""
import argparse, os, struct, zlib
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--saida", default="texturas"); D = ap.parse_args().saida; os.makedirs(D, exist_ok=True)
N = 1024
Y, X = np.mgrid[0:N, 0:N] / N           # Y cresce para baixo na imagem
def noise(seed, beta=1.8, lo=1, hi=512, sx=1, sy=1):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((N, N)))
    ky = np.fft.fftfreq(N, 1 / N)[:, None] * sy; kx = np.fft.fftfreq(N, 1 / N)[None] * sx; k = np.hypot(ky, kx); k[0, 0] = 1
    a = np.real(np.fft.ifft2(f * k ** (-beta / 1.0) * (k >= lo) * (k <= hi))); a -= a.mean(); return a / (a.std() + 1e-9)
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a * (1 - t[..., None]) + np.asarray(b) * t[..., None]
def col(r, g, b): return np.ones((N, N, 3)) * (np.array([r, g, b]) / 255)
def blur(a, s):
    k = np.fft.fftfreq(N); g = np.exp(-2 * (np.pi * s) ** 2 * (k[:, None] ** 2 + k[None] ** 2)); return np.real(np.fft.ifft2(np.fft.fft2(a) * g))
def normal(h, s):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * s
    n = np.dstack([-dx, -dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
def save(name, a, alpha=None):   # PNG escrito com a biblioteca padrão
    a = np.dstack([a] * 3) if a.ndim == 2 else a
    if alpha is not None: a = np.dstack([a, alpha])
    p = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); h, w, c = p.shape; linhas = np.hstack([np.zeros((h, 1), np.uint8), p.reshape(h, w * c)]).tobytes()
    bloco = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(os.path.join(D, name + ".png"), "wb") as f: f.write(b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2 if c == 3 else 6, 0, 0, 0)) + bloco(b"IDAT", zlib.compress(linhas, 6)) + bloco(b"IEND", b""))
def out(name, c, h, s, r, alpha=None, k=.9):
    # oclusao fina da propria altura, gravada de leve na cor
    ao = np.clip(1 + (h - blur(h, 9)) * k, .72, 1.06); save(name + "_cor", c * ao[..., None], alpha); save(name + "_nrm", normal(h, s)); save(name + "_rug", r); print(name)

f1, f2, f3, big = noise(1, 1.0, 8), noise(2, .5, 60), noise(3, 1.6, 2, 60), noise(4, 2.0, 1, 12)
drip = noise(5, 1.3, 2, 400, sx=1, sy=9)   # manchas escorridas na vertical
# reboco pintado: neutro claro para receber a cor de cada casa
c = col(228, 226, 221) * (1 + .010 * f1 + .012 * big)[..., None]
c = mix(c, (.60, .57, .52), .30 * sm(drip + .3 * big, 1.3, 3.0)); c = mix(c, (.47, .44, .40), .15 * sm(f3 + .3 * f1, 2.2, 3.4))
out("reboco", c, .10 * f2 + .16 * f1 + .3 * f3, .07, np.clip(.84 + .04 * f1 + .05 * big, .6, 1), k=.22)
# bloco ceramico aparente: 5 x 10 fiadas em 2 m
nx, ny = 6, 10; row = np.floor(Y * ny).astype(int); u = X * nx + .5 * (row % 2); bx = np.floor(u).astype(int) % nx; fu, fv = u % 1, (Y * ny) % 1
w = .05 + .012 * f1; jd = np.minimum(np.minimum(fu, 1 - fu) * (10 / 6), np.minimum(fv, 1 - fv)); mort = 1 - sm(jd, w * .6, w * 1.4)
rn = np.random.default_rng(9).random((ny, nx)); t = rn[row % ny, bx]
est = .5 + .5 * np.sign(np.sin(fv * np.pi * 2 * 6)) * (jd > .1)
c = col(178, 98, 64) * (.80 + .34 * t + .05 * f1)[..., None]; c = mix(c, (.80, .50, .36), .35 * sm(t, .7, 1)); c = mix(c, (.60, .57, .53), mort); c = mix(c, (.36, .31, .27), .3 * sm(drip, 1.1, 2.6))
out("tijolo", c, 2.4 * (1 - mort) + .16 * est * (1 - mort) + .3 * f1 + .4 * mort * f2, .32, np.clip(.86 + .05 * f1 + .06 * mort, .5, 1))
# telha ceramica capa e canal: 8 colunas x 6 fiadas em 2,4 m
nx, ny = 10, 6; cu = (X * nx) % 1; cx = np.floor(X * nx).astype(int); rv = Y * ny; ry = np.floor(rv).astype(int); fv = rv % 1
capa = np.sqrt(np.clip(1 - ((cu - .5) / .33) ** 2, 0, 1)); canal = -.55 * np.sqrt(np.clip(1 - ((np.minimum(cu, 1 - cu)) / .2) ** 2, 0, 1))
prof = np.where(capa > 0, capa, canal); rn = np.random.default_rng(12).random((ny, nx, 2)); t = rn[ry % ny, cx % nx, 0]; q = rn[ry % ny, cx % nx, 1]
lip = sm(fv, .90, 1.0); h = 5.5 * prof + 1.6 * fv + .25 * f1
c = col(176, 92, 58) * (.70 + .42 * t + .05 * f1)[..., None]; c = mix(c, (.40, .27, .21), .75 * sm(q, .72, 1.0)); c = mix(c, (.23, .20, .17), .55 * sm(f3 + .5 * big, .7, 2.4)); c = c * (1 - .55 * lip * .6)[..., None]; c = c * (.62 + .38 * sm(prof, -.55, .5))[..., None]
out("telha", c, h, .55, np.clip(.82 + .06 * f1 + .08 * q, .5, 1))
# metal trapezoidal / fibrocimento ondulado
wv = np.sin(X * 2 * np.pi * 14); em = sm((Y * 2) % 1, .985, 1.0)
c = col(172, 172, 168) * (1 + .03 * f1 + .015 * big)[..., None]; c = mix(c, (.33, .31, .28), .45 * sm(drip, .8, 2.8)); c = mix(c, (.45, .27, .17), .5 * sm(f3 + .5 * f1, 2.0, 3.0)); c = c * (1 - .35 * em)[..., None] * (.8 + .2 * sm(wv, -1, .3))[..., None]
out("fibro", c, 3.6 * wv + .2 * f1 + 1.5 * em, .55, np.clip(.72 + .08 * f1 + .1 * big, .35, 1))
tr = sm(np.abs((X * 8) % 1 - .5), .17, .26)
c = col(214, 216, 216) * (1 + .012 * f1 + .008 * big)[..., None]; c = mix(c, (.46, .42, .38), .35 * sm(drip, 1.2, 2.8)); c = c * (.84 + .16 * tr)[..., None]
out("metal", c, 4.5 * tr + .06 * f1, .6, np.clip(.44 + .05 * f1 + .07 * big, .25, .8))
# concreto, calcada, asfalto, terra/cimento do quintal, grama
cr = np.abs(noise(21, 1.9, 2, 90)); crk = 1 - sm(cr, .0, .035)
c = col(168, 164, 156) * (1 + .03 * f1 + .02 * big + .02 * f2)[..., None]; c = mix(c, (.36, .34, .31), .5 * sm(f3 + .7 * drip, 1.4, 3.2))
out("concreto", c, .5 * f1 + .3 * f2, .14, np.clip(.86 + .04 * f1, .6, 1), k=.35)
g = np.minimum(np.minimum((X * 4) % 1, 1 - (X * 4) % 1), np.minimum((Y * 4) % 1, 1 - (Y * 4) % 1)); jt = 1 - sm(g, .008, .022); rn = np.random.default_rng(5).random((4, 4))[(Y * 4).astype(int), (X * 4).astype(int)]
c = col(160, 154, 144) * (.94 + .09 * rn + .03 * f1)[..., None]; c = mix(c, (.27, .25, .22), jt * .8); c = mix(c, (.3, .28, .25), .5 * crk + .15 * sm(f3, 1.4, 2.8))
out("calcada", c, 1.6 * (1 - jt) + .4 * f1 - .8 * crk, .3, np.clip(.88 + .04 * f1, .6, 1))
c = col(74, 73, 74) * (1 + .11 * f2 + .02 * big + .05 * f1)[..., None]; c = mix(c, (.16, .16, .17), .7 * crk); c = mix(c, (.38, .37, .36), .25 * sm(f3, .8, 2.4))
out("asfalto", c, 1.0 * f2 + .3 * f1 - 1.4 * crk, .22, np.clip(.88 + .05 * f2 - .12 * sm(big, 1, 2), .5, 1))
c = col(140, 128, 112) * (1 + .05 * f1)[..., None]; c = mix(c, (.60, .57, .52), .8 * sm(noise(31, 1.3, 3, 60), -.9, .8)); c = mix(c, (.33, .38, .20), .5 * sm(noise(32, 1.4, 4, 120), 1.3, 2.4))
out("quintal", c, .6 * f1 + .4 * f2 + .5 * f3, .2, np.clip(.92 + .03 * f1, .7, 1))
c = col(96, 112, 52) * (1 + .15 * f2 + .10 * f1)[..., None]; c = mix(c, (.52, .45, .27), .45 * sm(noise(33, 1.0, 5, 200), .4, 2.4)); c = mix(c, (.15, .22, .09), .4 * sm(f1, .6, 2))
out("grama", c, 1.2 * f2 + .8 * f1, .35, np.clip(.94 + .03 * f1, .7, 1))
# madeira/porta e veneziana (faixa superior: porta lisa; metade inferior: aletas)
v = noise(41, 1.4, 2, 500, sx=1, sy=8); sl = ((Y * 24) % 1); al = np.where(Y > .5, sm(sl, 0, .7), 1)
c = col(132, 92, 62) * (1 + .10 * v)[..., None] * (.55 + .45 * al)[..., None]
out("porta", c, .5 * v + np.where(Y > .5, 5 * sl, 0), .3, np.clip(.6 + .06 * v, .3, 1))
# vidro: atlas 4x4 de interiores (cortina, persiana, luminaria, vazio) + mascara de luz
rg = np.random.default_rng(77); c = np.zeros((N, N, 3)); e = np.zeros((N, N, 3)); r = np.full((N, N), .10); q = N // 4; yy, xx = np.mgrid[0:q, 0:q] / q
for i in range(4):
    for j in range(4):
        k = (i * 4 + j) % 5; sl = (slice(i * q, (i + 1) * q), slice(j * q, (j + 1) * q)); tom = rg.uniform(.85, 1.1)
        room = np.array([.10, .12, .14]) * tom * (1.15 - .7 * yy)[..., None]; li = (np.array([1.0, .78, .48]) if rg.random() < .7 else np.array([.88, .94, 1.0])) * (.55 + .45 * np.exp(-((xx - rg.uniform(.3, .7)) ** 2 + (yy - .12) ** 2) * 5))[..., None]
        if k in (0, 3):      # cortina de pano nas laterais
            wd = rg.uniform(.22, .46); m = sm(np.maximum(wd - xx, xx - (1 - wd * .8)), -.01, .01); fo = .75 + .25 * np.sin(xx * 95 + 2 * np.sin(yy * 3)); cc = np.array([.62, .58, .50]) * rg.uniform(.75, 1.1)
            room = room * (1 - m[..., None]) + cc * (fo * .72)[..., None] * m[..., None]; li = li * (1 - .45 * m * fo)[..., None]
        elif k == 1:         # persiana
            lim = rg.uniform(.35, .9); m = (yy < lim) * 1.0; fo = .6 + .4 * sm((yy * 26) % 1, .1, .6); room = room * (1 - m[..., None]) + np.array([.66, .65, .61]) * (fo * .75)[..., None] * m[..., None]; li = li * (1 - .55 * m * (1.2 - fo))[..., None]
        elif k == 2:         # movel e quadro ao fundo
            m = ((yy > .62) & (xx > .1) & (xx < .55)) | ((yy > .2) & (yy < .42) & (xx > .6) & (xx < .85)); room = np.where(m[..., None], room * .55 + .03, room); li = np.where(m[..., None], li * .3, li)
        c[sl] = room + np.array([.10, .14, .19]) * (sm(1.25 - xx * .7 - yy, 0, .8) * .55)[..., None]; e[sl] = li
c *= (1 + .02 * big + .03 * f3)[..., None]; r = np.clip(.10 + .03 * np.abs(f3) + .10 * sm(drip, 1.4, 3), .05, .5)
save("vidro_cor", c); save("vidro_nrm", normal(blur(big, 6), .5)); save("vidro_rug", r); save("vidro_luz", e.mean(2)); save("vidro_noite", e); print("vidro")
# copa de arvore: folhas soltas com recorte
al = np.zeros((N, N)); c = np.zeros((N, N, 3)); h = np.zeros((N, N)); rg = np.random.default_rng(8)
for i in range(2600):
    a, d = rg.uniform(0, 2 * np.pi), .43 * np.sqrt(rg.random()) * (1 + .10 * np.sin(5 * i)); cx, cy = .5 + d * np.cos(a), .5 + d * np.sin(a); ln, wd, t = rg.uniform(.020, .036), rg.uniform(.007, .012), rg.uniform(0, 6.3)
    x0, x1, y0, y1 = [int(v) for v in (max(0, (cx - ln) * N), min(N, (cx + ln) * N), max(0, (cy - ln) * N), min(N, (cy + ln) * N))]
    if x1 <= x0 or y1 <= y0: continue
    xx, yy = X[y0:y1, x0:x1] - cx, Y[y0:y1, x0:x1] - cy; uu, vv = xx * np.cos(t) + yy * np.sin(t), -xx * np.sin(t) + yy * np.cos(t); m = (np.abs(vv) < wd * (1 - (uu / ln) ** 2)) & (np.abs(uu) < ln)
    gcol = np.array([.20, .33, .11]) * rg.uniform(.55, 1.35) + np.array([.10, .06, 0]) * rg.random(); s = (slice(y0, y1), slice(x0, x1)); c[s][m] = (gcol * (1 - .35 * (np.abs(vv) < .0012))[..., None])[m]; al[s][m] = 1; h[s][m] = (i / 400 + vv * 60)[m]
c[al == 0] = (.17, .26, .09); save("folha_cor", c, al); save("folha_nrm", normal(h, .12)); save("folha_rug", np.full((N, N), .78)); print("folha")
