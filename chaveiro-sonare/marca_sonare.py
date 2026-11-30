"""A marca da Sonare Engenharia como geometria, e as utilidades de sólido.

O logo sai de `patrocinador-sonare.png`, que tem 4500 px — resolução de sobra, a
borda já vem limpa. Duas partes:

  marca     o disco vermelho cortado em diagonal. Uma peça só, com dois vazados
            fechados, então imprime inteira sem ilha solta.
  sonare    a palavra SONARE, no desenho original do logo.

A LINHA "ENGENHARIA" NÃO É TRAÇADA. No logo ela tem 8 px de traço contra 62 px
do SONARE, ou seja, 1/7,5 da espessura. Numa peça em que SONARE sai com 1,2 mm
de traço, ENGENHARIA sairia com 0,16 mm — o bico de 0,4 mm não extruda isso, e o
fatiador simplesmente apaga a linha. Por isso ela é redesenhada em DejaVu Sans
com espacejamento, no mesmo comprimento do SONARE. Fica mais pesada que o logo
de verdade; é o preço de ela existir na peça.

Cores medidas no próprio arquivo:
  vermelho  #E22020
  preto     #000000
"""
import os
import pickle

import numpy as np
import trimesh
from trimesh.creation import box, cylinder, extrude_polygon
from shapely.geometry import LineString, Polygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

AQUI = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(AQUI, "..", "patrocinador-sonare.png")
FONT = FontProperties(fname="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

VERMELHO = "#E22020"
PRETO = "#1A1A1A"
BRANCO = "#F2F2F0"
CINZA = "#C9CDCB"


# ---------- utilidades de sólido ----------
def rbox(w, d, h, x=0.0, y=0.0, z=0.0):
    b = box(extents=[w, d, h])
    b.apply_translation([x + w / 2, y + d / 2, z + h / 2])
    return b


def rrect(w, d, r, cx=0.0, cy=0.0):
    r = min(r, min(w, d) / 2 - 0.01)
    return sbox(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2) \
        .buffer(-r, join_style=1).buffer(r, join_style=1)


def extrusao(shape, h):
    geoms = list(shape.geoms) if hasattr(shape, "geoms") else [shape]
    return trimesh.util.concatenate([extrude_polygon(g.simplify(0.002), h) for g in geoms])


def centrado(shape, cx=0.0, cy=0.0):
    b = shape.bounds
    return affinity.translate(shape, cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2)


def escala(shape, alvo, eixo="w"):
    minx, miny, maxx, maxy = shape.bounds
    k = alvo / ((maxx - minx) if eixo == "w" else (maxy - miny))
    return affinity.scale(shape, k, k, origin=(0, 0))


def no_lugar(shape, larg=None, alt=None, cx=0.0, cy=0.0):
    return centrado(escala(shape, larg, "w") if larg else escala(shape, alt, "h"), cx, cy)


def traco_minimo(shape, resta=0.02):
    """Espessura útil do desenho, em mm — o que decide se o bico dá conta.

    Por erosão: o maior raio que ainda deixa `resta` da área em pé. O mínimo
    absoluto não serve, porque toda ponta aguda tem espessura zero na ponta e
    isso condenaria qualquer letra; o que importa é a espessura do corpo do
    traço, e 2% de área restante é o joelho dessa curva.
    """
    lo, hi = 0.0, 5.0
    for _ in range(24):
        meio = (lo + hi) / 2
        if shape.buffer(-meio).area > resta * shape.area:
            lo = meio
        else:
            hi = meio
    return 2 * lo


# ---------- texto ----------
REF = "HEMO"


def _glifos(txt, espaco=0.0):
    """espaco -- espacejamento extra entre letras, em unidades do tipo (size=10)."""
    if espaco:
        txt = txt.replace(" ", " ")
    tp = TextPath((0, 0), txt, size=10, prop=FONT)
    polys = sorted((Polygon(p) for p in tp.to_polygons() if len(p) >= 3),
                   key=lambda p: p.area, reverse=True)
    shape = None
    for p in polys:
        p = p.buffer(0)
        if shape is None:
            shape = p
        elif shape.contains(p.representative_point()):
            shape = shape.difference(p)
        else:
            shape = shape.union(p)
    return shape


def texto2d(txt, cap, max_width=None, engorda=0.08, espaco=0.0):
    """Altura de letra medida numa palavra de referência, para que uma linha com
    acento não saia menor que a vizinha sem acento.

    `espaco` espaceja o texto: cada letra é traçada sozinha e reposicionada, que é
    como se consegue o espacejamento largo do ENGENHARIA do logo.
    """
    ref = _glifos(REF).bounds
    k = cap / (ref[3] - ref[1])
    if espaco:
        partes, x = [], 0.0
        for ch in txt:
            if ch == " ":
                x += 3.0 + espaco
                continue
            g = _glifos(ch)
            b = g.bounds
            partes.append(affinity.translate(g, x - b[0], 0))
            x += (b[2] - b[0]) + espaco
        s = unary_union(partes)
    else:
        s = _glifos(txt)
    b = s.bounds
    if max_width and (b[2] - b[0]) * k > max_width:
        k = max_width / (b[2] - b[0])
    return affinity.scale(s, k, k, origin=(0, 0)).buffer(engorda, join_style=1).simplify(0.02)


def moldura(w, h, esp, r=2.0, cx=0.0, cy=0.0):
    """Fio de contorno: o retângulo arredondado menos ele mesmo encolhido."""
    fora = rrect(w, h, r, cx, cy)
    return fora.difference(rrect(w - 2 * esp, h - 2 * esp, max(r - esp, 0.2), cx, cy))


# ---------- o logo ----------
def _traca(mask, suave=2.0, simp=2.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.ndimage import gaussian_filter
    campo = np.pad(mask.astype(float), 8)
    if suave:
        campo = gaussian_filter(campo, suave)
    segs = plt.contour(campo, levels=[0.5]).allsegs[0]
    polys = sorted((Polygon(s).buffer(0) for s in segs if len(s) >= 4),
                   key=lambda p: p.area, reverse=True)
    sh = None
    for p in polys:                      # maior primeiro: quem cai dentro é furo
        if p.is_empty:
            continue
        if sh is None:
            sh = p
        elif sh.contains(p.representative_point()):
            sh = sh.difference(p)
        else:
            sh = sh.union(p)
    return affinity.scale(sh.simplify(simp).buffer(0), 1, -1, origin=(0, 0))


def marca(cache=os.path.join(AQUI, "marca_sonare.pkl")):
    """Devolve (marca, sonare), cada uma centrada na origem e em unidades de px."""
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    from PIL import Image
    a = np.array(Image.open(LOGO).convert("RGBA")).astype(int)
    alf = a[:, :, 3]
    verm = (a[:, :, 0] > 150) & (a[:, :, 1] < 100) & (a[:, :, 2] < 100) & (alf > 128)
    preto = (a[:, :, 0] < 70) & (a[:, :, 1] < 70) & (a[:, :, 2] < 70) & (alf > 128)
    son = np.zeros_like(preto)
    son[2486:2893] = preto[2486:2893]            # só a linha do SONARE
    dados = (centrado(_traca(verm)), centrado(_traca(son)))
    pickle.dump(dados, open(cache, "wb"))
    return dados
