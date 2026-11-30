"""Desenha os chaveiros LIDOS DE DENTRO do 3MF entregue.

Desenhar o que o gerador tem na memória prova que o código está certo; desenhar
o que saiu do arquivo prova que o arquivo está certo, que é o que vai para a
impressora. Por isso esta folha abre o zip.
"""
import os
import re
import sys
import warnings
import zipfile
import xml.etree.ElementTree as ET

warnings.filterwarnings("ignore")
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from render import desenha
from marca_sonare import VERMELHO, BRANCO

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
FUNDO = "#F2F1EE"
TINTA, SUAVE = "#15181A", "#5D6164"


def le_3mf(caminho):
    """Devolve [(nome do objeto, [(cor, malha), ...]), ...] do arquivo."""
    z = zipfile.ZipFile(caminho)
    raiz = ET.fromstring(z.read("3D/3dmodel.model"))
    malhas, montagens = {}, []
    for o in raiz.find(CORE + "resources").findall(CORE + "object"):
        m = o.find(CORE + "mesh")
        if m is None:
            montagens.append((o.get("name"),
                              [c.get("objectid")
                               for c in o.find(CORE + "components")]))
            continue
        v = np.array([[float(x.get(a)) for a in "xyz"]
                      for x in m.find(CORE + "vertices")])
        f = np.array([[int(t.get(a)) for a in ("v1", "v2", "v3")]
                      for t in m.find(CORE + "triangles")])
        # o nome da peça é "<objeto>__<cor>", e a cor é o próprio hexa
        malhas[o.get("id")] = (o.get("name").rsplit("__", 1)[-1],
                               trimesh.Trimesh(v, f, process=False))
    return [(nome, [malhas[p] for p in partes]) for nome, partes in montagens]


def deitado(pecas):
    """Centra o grupo na origem, para cada painel enquadrar a peça sozinha."""
    v = np.vstack([m.vertices for _, m in pecas])
    c = (v.min(0) + v.max(0)) / 2
    saida = []
    for cor, m in pecas:
        g = m.copy()
        g.apply_translation([-c[0], -c[1], 0])
        saida.append((cor, g))
    return saida


def em_branco(pecas):
    return [(BRANCO if cor.upper() == VERMELHO.upper() else cor, m) for cor, m in pecas]


objetos = le_3mf(os.path.join(AQUI, "chaveiros_sonare_3cores.3mf"))
BONITO = {n: n.replace("_", " ").title() for n, _ in objetos}

CENAS = [(f"Eng. {BONITO[n]}", "", deitado(p), (-90, 72)) for n, p in objetos]
CENAS.append(("Sem o vermelho", "a marca em branco — dois filamentos",
              em_branco(deitado(objetos[0][1])), (-62, 26)))

fig = plt.figure(figsize=(14.5, 10.4), facecolor=FUNDO)
fig.suptitle("Chaveiros de mochila — Sonare Engenharia", fontsize=20,
             fontweight="bold", color=TINTA, y=0.983, va="top")
fig.text(0.5, 0.943, "88 × 48 × 3,2 mm · 13 g cada · desenhado a partir das malhas "
         "lidas de dentro do arquivo de impressão", ha="center", va="top",
         fontsize=11, color=SUAVE)

for i, (titulo, sub, pecas, (az, elev)) in enumerate(CENAS):
    ax = fig.add_subplot(2, 3, i + 1)
    ax.set_facecolor(FUNDO)
    print(f"  desenhando {titulo}...")
    desenha(ax, [(m, cor) for cor, m in pecas], az=az, elev=elev, z_up=False,
            enquadra="justo")
    ax.set_title(f"{titulo}\n{sub}", fontsize=11, color=TINTA, loc="left",
                 pad=6, linespacing=1.6)

fig.subplots_adjust(left=0.012, right=0.988, top=0.855, bottom=0.02,
                    wspace=0.05, hspace=0.22)
fig.savefig(os.path.join(AQUI, "chaveiro-sonare.png"), dpi=150, facecolor=FUNDO)
print("gravado")
