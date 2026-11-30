"""Chaveiro de identificação para as mochilas da Sonare Engenharia.

SÓ CONCEITO — não grava 3MF nem STL. Imagem primeiro; arquivo de impressão
depois que o desenho for aprovado.

A peça é uma plaqueta deitada, com tudo em relevo de 0,8 mm na face de cima:

    0,0 .. 2,8 mm   corpo, preto
    2,8 .. 3,6 mm   arte: marca vermelha, letras brancas

Essa é a razão de a arte ficar em relevo e não embutida: acima de 2,8 mm só
existe arte, então a cor é função só do Z e o fatiador troca de filamento uma
vez por cor, e não camada sim camada não. Embutida — letra rente à face — preto
e branco dividiriam as mesmas camadas, e aí cada camada da arte custa uma troca.

O espaço do nome é uma moldura de fio fino com o nome dentro, no mesmo relevo.
A moldura não é rebaixo: rebaixo na face de cima vira degrau para o bico passar
por cima, e aqui ela tem que ser só desenho.

Eixos: X = comprimento, Y = altura da peça deitada, Z = espessura. Já sai
deitada, que é como imprime.
"""
import numpy as np
import trimesh
from trimesh.creation import cylinder
from shapely import affinity
from shapely.ops import unary_union

from marca_sonare import (VERMELHO, PRETO, BRANCO, marca, rrect, extrusao, centrado,
                          no_lugar, texto2d, moldura, traco_minimo)

# ---------- parâmetros da peça ----------
L, A = 88.0, 48.0              # plaqueta
ESP, RELEVO = 2.4, 0.8         # corpo e altura da arte
R_CANTO = 7.0
FURO_D, FURO_X = 6.0, 10.0     # passa anel de 25 mm, mosquetão fino ou cordão
DENS = 1.24                    # g/cm³, PLA

# a área de desenho começa depois do furo e para antes da borda. Todo o resto do
# traçado se pendura nestes números — antes eram deslocamentos soltos, e a
# moldura do nome acabava encostando no furo.
MARGEM = 4.0
X0, X1 = FURO_X + FURO_D / 2 + 4.0, L - MARGEM
Y0, Y1 = MARGEM, A - MARGEM
ALT_LOGO = 15.0                        # faixa de cima, do logo
Y_MEIO = Y1 - ALT_LOGO                 # divisa entre a faixa do logo e a do nome

MARCA_D = 14.0                 # diâmetro do disco vermelho
NOME_CAP = 9.0                 # teto da altura de letra do nome
CAP_PEQ = 3.2                  # linhas secundárias dentro da moldura
FIO = 1.3                      # espessura do fio da moldura

# a moldura do nome e o espaço de escrita dentro dela
MOL_W, MOL_H = X1 - X0, Y_MEIO - 1.5 - Y0
MOL_CX, MOL_CY = (X0 + X1) / 2, (Y0 + Y_MEIO - 1.5) / 2
LARG_NOME = MOL_W - 2 * (FIO + 2.5)

MARCA_SH, SONARE_SH = marca()


def quebra(nome):
    """Nome de duas palavras ou mais vira duas linhas, quebrando no último espaço.

    Numa linha só, MATHEUS PACHECO obriga a letra a 4,0 mm para caber nos 57 mm
    da moldura. Quebrado, cada metade cabe com folga e quem manda passa a ser a
    altura da faixa — o nome sai com 6,4 mm, metade maior.
    """
    p = nome.split()
    return [nome.upper()] if len(p) < 2 else [" ".join(p[:-1]).upper(), p[-1].upper()]


def cap_do_lote(nomes, larg=None):
    """A altura de letra que serve para o lote inteiro: a maior que ainda cabe em
    todos os nomes.

    Sem isto cada plaqueta acerta o nome sozinha, e cinco chaveiros lado a lado
    saem com cinco tamanhos de letra diferentes — que é o que denuncia trabalho
    feito no olho.
    """
    larg = larg or LARG_NOME
    cap = NOME_CAP
    for nome in nomes:
        for linha in quebra(nome):
            b = texto2d(linha, NOME_CAP).bounds
            cap = min(cap, NOME_CAP * larg / (b[2] - b[0]))
    return cap


def arte(nome, segunda_linha=None, titulo=None, cap_nome=None):
    """O desenho da face, em 2D: (vermelho, branco). Separado do sólido de
    propósito — é em 2D que dá para medir a espessura de traço, que é o que
    decide se o bico de 0,4 mm dá conta do desenho.

    `titulo` é uma linha pequena acima do nome (Eng., Téc., Arq.). Fica em cima e
    não embutida no nome porque "ENG. THIAGO MENGATTI" numa linha só obriga a
    letra a 4,4 mm; com o ENG. por cima, o nome sai com 5,9 mm.
    """
    arte_verm, arte_branca = [], []

    # --- linha de cima: o disco, depois SONARE com ENGENHARIA embaixo ---
    cy_logo = (Y_MEIO + Y1) / 2
    disco = no_lugar(MARCA_SH, larg=MARCA_D, cx=X0 + MARCA_D / 2, cy=cy_logo)
    arte_verm.append(disco)

    x_txt = disco.bounds[2] + 4.0
    son = no_lugar(SONARE_SH, larg=X1 - x_txt)
    # cap 3,0 com a engorda padrão dá 0,9 mm de traço: o mínimo que o bico de
    # 0,4 puxa com folga. Mais engorda só deixa a linha mais pesada que o logo.
    eng = no_lugar(texto2d("ENGENHARIA", 3.0, espaco=2.6), larg=X1 - x_txt)
    alto_son = son.bounds[3] - son.bounds[1]
    alto_eng = eng.bounds[3] - eng.bounds[1]
    topo = cy_logo + (alto_son + 1.8 + alto_eng) / 2
    son = affinity.translate(son, x_txt - son.bounds[0], topo - son.bounds[3])
    eng = affinity.translate(eng, x_txt - eng.bounds[0],
                             son.bounds[1] - 1.8 - eng.bounds[3])
    arte_branca += [son, eng]

    # --- linha de baixo: a moldura do nome, e o nome dentro ---
    arte_branca.append(moldura(MOL_W, MOL_H, FIO, 3.0, MOL_CX, MOL_CY))

    linhas = []
    if titulo:
        linhas.append((titulo.upper(), CAP_PEQ))
    linhas += [(t, cap_nome or cap_do_lote([nome])) for t in quebra(nome)]
    if segunda_linha:
        linhas.append((segunda_linha.upper(), CAP_PEQ))
    alt_util = MOL_H - 2 * (FIO + 1.9)
    blocos = [texto2d(t, cap, LARG_NOME) for t, cap in linhas]
    ENTRE = 1.3
    altura = sum(b.bounds[3] - b.bounds[1] for b in blocos) + ENTRE * (len(blocos) - 1)
    k = min(1.0, alt_util / altura)              # nome comprido encolhe junto
    y = MOL_CY + altura * k / 2
    for b in blocos:
        b = affinity.scale(b, k, k, origin=(0, 0))
        h = b.bounds[3] - b.bounds[1]
        arte_branca.append(centrado(b, MOL_CX, y - h / 2))
        y -= h + ENTRE * k

    return unary_union(arte_verm), unary_union(arte_branca)


def chaveiro(nome, segunda_linha=None, titulo=None, cap_nome=None):
    """Uma plaqueta com o nome escrito. `segunda_linha` é opcional (setor, função)."""
    corpo = extrusao(rrect(L, A, R_CANTO, L / 2, A / 2), ESP)
    furo = cylinder(radius=FURO_D / 2, height=3 * ESP, sections=64)
    furo.apply_translation([FURO_X, A / 2, ESP / 2])
    corpo = corpo.difference(furo)

    pecas = [(PRETO, corpo)]
    for cor, shape in zip((VERMELHO, BRANCO),
                          arte(nome, segunda_linha, titulo, cap_nome)):
        m = extrusao(shape, RELEVO)
        m.apply_translation([0, 0, ESP])
        pecas.append((cor, m))
    return pecas


def confere(nome, segunda_linha=None, titulo=None, cap_nome=None):
    """Mede o que decide se a peça sai: espessura de traço e massa."""
    verm, branca = arte(nome, segunda_linha, titulo, cap_nome)
    vol = sum(m.volume for _, m in chaveiro(nome, segunda_linha, titulo, cap_nome))
    return {"cm3": vol / 1000.0, "g": vol / 1000.0 * DENS,
            "traco_vermelho": traco_minimo(verm),
            "traco_branco": traco_minimo(branca)}


if __name__ == "__main__":
    for nome, seg, tit in (("Lucas", None, None), ("Maria Eduarda", "Projetos", None),
                           ("Thiago Mengatti", None, "Eng.")):
        d = confere(nome, seg, tit)
        print(f"{nome:24s} {d['cm3']:5.2f} cm³  {d['g']:5.1f} g   "
              f"traço vermelho {d['traco_vermelho']:.2f} mm   "
              f"branco {d['traco_branco']:.2f} mm")
