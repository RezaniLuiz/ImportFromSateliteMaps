"""Baixa um pedaço do mapa real (OpenStreetMap) e o relevo, em metros. Só biblioteca padrão.

python buscar_osm.py --lat -19.9320 --lon -43.9380 --raio 250 --relevo --saida mapa.json

Saída: x = leste, y = norte, em metros a partir do centro.
"""
import argparse, json, math, re, struct, sys, urllib.parse, urllib.request, zlib

SERVIDORES = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
RELEVO = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
AGENTE = {"User-Agent": "mapa-real-para-3d/1.0"}
LARGURA = {"motorway": 11, "trunk": 11, "primary": 10, "secondary": 9, "tertiary": 9, "residential": 7, "unclassified": 7,
           "living_street": 6, "pedestrian": 6, "service": 5, "motorway_link": 5, "trunk_link": 5, "primary_link": 5,
           "secondary_link": 5, "tertiary_link": 5}


def baixar(url, dados=None, limite=120):
    with urllib.request.urlopen(urllib.request.Request(url, data=dados, headers=AGENTE), timeout=limite) as r:
        return r.read()


def numero(texto):
    m = re.search(r"\d+(?:[.,]\d+)?", texto or "")
    return float(m.group().replace(",", ".")) if m else None


def png_rgb(b):
    """Lê PNG de 8 bits RGB ou RGBA sem entrelaçamento e devolve (largura, canais, linhas)."""
    i, dados = 8, b""
    while i < len(b):
        n, tipo = struct.unpack(">I4s", b[i:i + 8]); corpo = b[i + 8:i + 8 + n]; i += 12 + n
        if tipo == b"IHDR": larg, alt, bits, cor, _, _, entre = struct.unpack(">IIBBBBB", corpo)
        elif tipo == b"IDAT": dados += corpo
    if bits != 8 or cor not in (2, 6) or entre: raise ValueError("PNG de relevo em formato inesperado")
    c = 3 if cor == 2 else 4; passo = larg * c; bruto = zlib.decompress(dados); ant = bytearray(passo); linhas = []
    for y in range(alt):
        f = bruto[y * (passo + 1)]; ln = bytearray(bruto[y * (passo + 1) + 1:(y + 1) * (passo + 1)])
        for k in range(passo):
            a = ln[k - c] if k >= c else 0; u = ant[k]; d = ant[k - c] if k >= c else 0
            if f == 1: s = a
            elif f == 2: s = u
            elif f == 3: s = (a + u) // 2
            elif f == 4:
                p = a + u - d; pa, pb, pd = abs(p - a), abs(p - u), abs(p - d); s = a if pa <= pb and pa <= pd else u if pb <= pd else d
            else: s = 0
            ln[k] = (ln[k] + s) & 255
        linhas.append(ln); ant = ln
    return larg, c, linhas


def grade_relevo(lat0, lon0, kx, ky, raio, passo=10, z=14):
    quadros = {}
    def cota(lat, lon):
        n = 2 ** z; r = math.radians(lat)
        fx, fy = (lon + 180) / 360 * n * 256 - .5, (1 - math.asinh(math.tan(r)) / math.pi) / 2 * n * 256 - .5
        def ponto(px, py):
            t = (px // 256, py // 256)
            if t not in quadros: quadros[t] = png_rgb(baixar(RELEVO.format(z=z, x=t[0], y=t[1])))
            _, c, ln = quadros[t]; k = (px % 256) * c; q = ln[py % 256]
            return q[k] * 256 + q[k + 1] + q[k + 2] / 256 - 32768
        i, j = math.floor(fx), math.floor(fy); a, b = fx - i, fy - j
        return (ponto(i, j) * (1 - a) + ponto(i + 1, j) * a) * (1 - b) + (ponto(i, j + 1) * (1 - a) + ponto(i + 1, j + 1) * a) * b
    m = math.ceil((raio + 40) / passo); g = [[cota(lat0 + j * passo / ky, lon0 + i * passo / kx) for i in range(-m, m + 1)] for j in range(-m, m + 1)]
    n = len(g)
    for _ in range(2):      # tira o serrilhado dos dados de ~30 m
        g = [[(g[j][i] * 2 + g[max(0, j - 1)][i] + g[min(n - 1, j + 1)][i] + g[j][max(0, i - 1)] + g[j][min(n - 1, i + 1)]) / 6 for i in range(n)] for j in range(n)]
    base = g[m][m]
    return {"passo": passo, "origem": -m * passo, "cota_centro": round(base, 2), "z": [[round(v - base, 2) for v in ln] for ln in g]}


def main():
    a = argparse.ArgumentParser(); a.add_argument("--lat", type=float, required=True); a.add_argument("--lon", type=float, required=True)
    a.add_argument("--raio", type=float, default=300); a.add_argument("--relevo", action="store_true"); a.add_argument("--saida", default="mapa.json"); o = a.parse_args()
    if not 20 <= o.raio <= 1500: sys.exit("Use um raio entre 20 e 1500 m: o servidor é público.")
    kx, ky = 111320 * math.cos(math.radians(o.lat)), 110574
    perto = f"(around:{o.raio:.0f},{o.lat},{o.lon})"
    q = ("[out:json][timeout:90];(" + "".join(f'way["{k}"]{perto};' for k in ("building", "highway", "landuse", "natural", "leisure"))
         + f'relation["building"]{perto};' + "".join(f"node[{k}]{perto};" for k in ('"highway"="street_lamp"', '"highway"="bus_stop"', '"highway"="traffic_signals"', '"natural"="tree"', '"power"="pole"')) + ");out tags geom;")
    resp = None
    for s in SERVIDORES:
        try: resp = json.loads(baixar(s, urllib.parse.urlencode({"data": q}).encode())); break
        except Exception as e: print("falhou", s, e, file=sys.stderr)
    if resp is None: sys.exit("Nenhum servidor respondeu. Espere alguns minutos e tente de novo.")
    if resp.get("remark"): print("aviso do servidor:", resp["remark"], file=sys.stderr)
    xy = lambda g: [[round((p["lon"] - o.lon) * kx, 2), round((p["lat"] - o.lat) * ky, 2)] for p in g if p]
    m = {"centro": {"lat": o.lat, "lon": o.lon}, "raio": o.raio, "creditos": ["© OpenStreetMap contributors (ODbL)"], "predios": [], "ruas": [], "areas": [], "pontos": []}
    for e in resp["elements"]:
        t = e.get("tags", {})
        if e["type"] == "node":
            m["pontos"].append({"tipo": t.get("highway") or t.get("natural") or t.get("power"), "p": xy([e])[0]}); continue
        aneis = [e["geometry"]] if e["type"] == "way" else [x["geometry"] for x in e.get("members", []) if x.get("role") == "outer" and x.get("geometry")]
        for n, anel in enumerate(aneis):
            g = xy(anel)
            if "building" in t:
                if len(g) < 4 or g[0] != g[-1]: continue
                h, niv = numero(t.get("height")), numero(t.get("building:levels"))
                area = abs(sum(p[0] * r[1] - r[0] * p[1] for p, r in zip(g, g[1:]))) / 2
                alt, fonte = (h, "medida") if h else (niv * 3 + .4, "andares") if niv else (6.4 if 60 < area < 400 else 7 if area >= 400 else 3.4, "estimada")
                m["predios"].append({"id": e["id"] * 10 + n, "g": g[:-1], "altura": round(alt, 1), "fonte_altura": fonte, "tipo": t["building"], "telhado": t.get("roof:shape")})
            elif t.get("highway") in LARGURA:
                m["ruas"].append({"tipo": t["highway"], "nome": t.get("name"), "largura": numero(t.get("width")) or LARGURA[t["highway"]], "ponte": "bridge" in t, "g": g})
            elif len(g) > 3 and g[0] == g[-1]:
                k = next((k for k in ("natural", "leisure", "landuse") if k in t), None)
                if k: m["areas"].append({"tipo": t[k], "g": g[:-1]})
    if o.relevo:
        try: m["relevo"] = grade_relevo(o.lat, o.lon, kx, ky, o.raio); m["creditos"].append("Relevo: Terrain Tiles (Mapzen/Tilezen; SRTM e outras fontes)")
        except Exception as e: print("sem relevo:", e, file=sys.stderr)
    with open(o.saida, "w", encoding="utf-8") as f: json.dump(m, f, ensure_ascii=False)
    fontes = {k: sum(p["fonte_altura"] == k for p in m["predios"]) for k in ("medida", "andares", "estimada")}
    print(f"{len(m['predios'])} prédios (altura: {fontes}), {len(m['ruas'])} ruas, {len(m['areas'])} áreas, {len(m['pontos'])} pontos, relevo: {'sim' if 'relevo' in m else 'não'}")


if __name__ == "__main__": main()
