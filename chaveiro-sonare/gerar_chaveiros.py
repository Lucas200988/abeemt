"""Gera os arquivos de impressão dos chaveiros nominais da Sonare.

Grava, numa mesa só:
    chaveiros_sonare_3cores.3mf   preto + vermelho + branco (a marca na cor dela)
    chaveiros_sonare_2cores.3mf   preto + branco (a marca em branco)
    chaveiro_<nome>.stl           cada peça inteira, para quem quiser uma cor só

As duas versões saem porque o vermelho da marca, #E22020, não está no estoque de
filamento. Em branco a peça imprime hoje; em vermelho precisa comprar o rolo.

Tudo é conferido antes de gravar — as asserções abaixo são o que separa um
arquivo que imprime de um que trava no fatiador.
"""
import os
import sys

import numpy as np
import trimesh

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
from bambu3mf import write_3mf, place_in_rows, clean_mesh
from marca_sonare import VERMELHO, PRETO, BRANCO, rrect, traco_minimo
import chaveiro_sonare as C

NOMES = ["Thiago Mengatti", "Lucas Costa", "Luiz Alves",
         "Rodrigo Roda", "Matheus Pacheco"]
TITULO = "Eng."
TRACO_MIN = 0.8                # o que um bico de 0,4 mm puxa com folga

PALETA_3 = [(PRETO, "Preto", "#1A1A1A"),
            (VERMELHO, "Vermelho", "#E22020"),
            (BRANCO, "Branco", "#EDEFEE")]
PALETA_2 = [(PRETO, "Preto", "#1A1A1A"),
            (BRANCO, "Branco", "#EDEFEE")]


def chave(nome):
    return nome.lower().replace(" ", "_")


def confere_arte(nome, cap):
    """Tudo que, se estiver errado, só aparece depois de a peça estar impressa."""
    verm, branca = C.arte(nome, titulo=TITULO, cap_nome=cap)

    # 1. traço que o bico dá conta
    for rotulo, sh in (("vermelho", verm), ("branco", branca)):
        t = traco_minimo(sh)
        assert t >= TRACO_MIN, f"{nome}: traço {rotulo} com {t:.2f} mm, abaixo de {TRACO_MIN}"

    # 2. as duas cores não podem se sobrepor: o fatiador não sabe quem ganha
    sobra = verm.intersection(branca).area
    assert sobra < 1e-6, f"{nome}: vermelho e branco se sobrepõem em {sobra:.3f} mm²"

    # 3. a arte tem que pousar inteira sobre o corpo, e longe do furo
    corpo = rrect(C.L, C.A, C.R_CANTO, C.L / 2, C.A / 2)
    from shapely.geometry import Point
    furo = Point(C.FURO_X, C.A / 2).buffer(C.FURO_D / 2 + 1.0, 64)
    for rotulo, sh in (("vermelho", verm), ("branco", branca)):
        fora = sh.difference(corpo.buffer(-0.6)).area
        assert fora < 1e-6, f"{nome}: arte {rotulo} passa da borda em {fora:.3f} mm²"
        bate = sh.intersection(furo).area
        assert bate < 1e-6, f"{nome}: arte {rotulo} encosta no furo em {bate:.3f} mm²"
    return verm, branca


def monta(nome, cap):
    confere_arte(nome, cap)
    pecas = [(cor, clean_mesh(m))
             for cor, m in C.chaveiro(nome, titulo=TITULO, cap_nome=cap)]
    for cor, m in pecas:
        assert m.is_watertight, f"{nome}: malha {cor} ficou aberta"
        assert m.volume > 0, f"{nome}: malha {cor} com volume nulo"
    # a cor tem que ser função só do Z: abaixo de ESP só existe preto, acima só
    # existe arte. É isso que faz o fatiador trocar de filamento uma vez por cor
    # em vez de trocar camada sim camada não.
    preto = dict(pecas)[PRETO]
    assert preto.bounds[1][2] <= C.ESP + 1e-6, "o corpo preto sobe acima da divisa"
    for cor, m in pecas[1:]:
        assert m.bounds[0][2] >= C.ESP - 1e-6, f"arte {cor} começa abaixo da divisa"
    return pecas


def grava():
    cap = C.cap_do_lote(NOMES)
    print(f"altura de letra do lote: {cap:.2f} mm")
    objetos = [(chave(n), monta(n, cap)) for n in NOMES]

    for nome, pecas in objetos:
        v = sum(m.volume for _, m in pecas) / 1000.0
        print(f"  {nome:20s} {v:5.2f} cm³  {v * C.DENS:5.1f} g")

    # duas por fileira: cinco peças de 88 mm numa fileira só passariam de 256 mm
    # e cairiam na faixa que só o bico esquerdo alcança nas máquinas de dois bicos
    nomes = [n for n, _ in objetos]
    place_in_rows(objetos, [nomes[0:2], nomes[2:4], nomes[4:5]])
    v = np.vstack([m.vertices for _, p in objetos for _, m in p])
    print(f"mesa ocupada: {np.ptp(v[:, 0]):.0f} × {np.ptp(v[:, 1]):.0f} mm")
    assert np.ptp(v[:, 0]) < 250 and np.ptp(v[:, 1]) < 250, "não cabe na mesa"

    write_3mf(os.path.join(AQUI, "chaveiros_sonare_3cores.3mf"),
              "Chaveiros Sonare Engenharia — preto, vermelho e branco",
              objetos, PALETA_3, precision=4)
    print("gravado chaveiros_sonare_3cores.3mf")

    # mesma geometria, a marca saindo no slot do branco
    objetos2 = [(n, [(BRANCO if cor == VERMELHO else cor, m) for cor, m in p])
                for n, p in objetos]
    write_3mf(os.path.join(AQUI, "chaveiros_sonare_2cores.3mf"),
              "Chaveiros Sonare Engenharia — preto e branco",
              objetos2, PALETA_2, precision=4)
    print("gravado chaveiros_sonare_2cores.3mf")

    for nome, pecas in objetos:
        caminho = os.path.join(AQUI, f"chaveiro_{nome}.stl")
        trimesh.util.concatenate([m for _, m in pecas]).export(caminho)
    print(f"gravados {len(objetos)} STL")


if __name__ == "__main__":
    grava()
