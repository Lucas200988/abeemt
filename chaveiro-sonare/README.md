# Chaveiro de mochila — Sonare Engenharia

Plaqueta de identificação para as mochilas personalizadas: a marca da Sonare em
cima, o nome do dono numa moldura embaixo.

![os cinco chaveiros](chaveiro-sonare.png)

**88 × 48 × 3,2 mm · 13 g cada · furo de 6 mm** (passa anel de chaveiro de 25 mm,
mosquetão fino ou cordão).

## Arquivos prontos

| Arquivo | O que é |
|---|---|
| `chaveiros_sonare_3cores.3mf` | os cinco numa mesa só — preto, vermelho e branco |
| `chaveiros_sonare_2cores.3mf` | a mesma mesa com a marca em branco — preto e branco |
| `chaveiro_<nome>.stl` | cada peça inteira, para quem quiser imprimir numa cor só |

Nomes gravados: Eng. Thiago Mengatti, Eng. Lucas Costa, Eng. Luiz Alves,
Eng. Rodrigo Roda, Eng. Matheus Pacheco.

**Qual dos dois 3MF usar:** o vermelho da marca é `#E22020`, e não há filamento
vermelho no estoque (laranja, cinza, verde-mata, branco e preto). A versão de
duas cores imprime hoje com o que já existe; a de três precisa de um rolo
vermelho. A geometria das duas é idêntica — muda só o slot de filamento da marca.

## Como a peça é feita

```
0,0 .. 2,4 mm   corpo, preto
2,4 .. 3,2 mm   arte: marca vermelha, letras brancas
```

A arte fica em **relevo**, e não embutida rente à face. É o que faz a cor ser
função só do Z: acima de 2,4 mm só existe arte, então o fatiador troca de
filamento uma vez por cor. Embutida, preto e branco dividiriam as mesmas camadas
e cada camada da arte custaria uma troca.

A moldura do nome é um fio de 1,3 mm no mesmo relevo, e não um rebaixo: rebaixo
na face de cima vira degrau para o bico passar por cima.

Imprime deitada, sem suporte — não há balanço em lugar nenhum da peça.

## Decisões que valem saber

**A linha ENGENHARIA é redesenhada, não traçada do logo.** No arquivo original
ela tem 8 px de traço contra 62 px do SONARE. Numa peça em que SONARE sai com
2,2 mm de traço, ENGENHARIA sairia com 0,16 mm — o bico de 0,4 mm não extruda
isso e o fatiador apaga a linha. Aqui ela é composta em DejaVu Sans com
espacejamento, a 0,9 mm de traço. Fica mais pesada que no logo de verdade; é o
preço de ela existir na peça.

**O nome quebra em duas linhas.** MATHEUS PACHECO numa linha só caberia com letra
de 4,0 mm. Quebrado no último espaço, quem manda passa a ser a altura da faixa e
o nome sai com 6,4 mm.

**Os cinco usam a mesma altura de letra.** `cap_do_lote` pega a maior altura que
cabe em todos os nomes e aplica a mesma em todos. Deixar cada plaqueta acertar o
nome sozinha faria cinco chaveiros com cinco tamanhos de letra.

## Conferência

`gerar_chaveiros.py` só grava depois de verificar, para cada peça:

- traço mais fino ≥ 0,8 mm nas duas cores (saiu 2,4 mm no vermelho, 2,0 mm no branco);
- vermelho e branco sem sobreposição — o fatiador não saberia quem ganha;
- arte inteira sobre o corpo, e longe do furo;
- toda malha fechada e com volume;
- corpo nunca sobe acima de 2,4 mm e arte nunca começa abaixo — a tal cor função do Z;
- mesa ocupada 188 × 168 mm, duas peças por fileira (cinco em fila passariam de
  256 mm e cairiam na faixa que só o bico esquerdo alcança nas máquinas de dois bicos).

Depois de gravado, `ver_chaveiro_sonare.py` abre o 3MF, lê as malhas de volta de
dentro dele e desenha a folha acima — desenhar o que o gerador tem na memória
prova o código; desenhar o que saiu do arquivo prova o arquivo.

## Mudar os nomes

Edite `NOMES` em `gerar_chaveiros.py` e rode:

```
python3 gerar_chaveiros.py
python3 ver_chaveiro_sonare.py
```

Há também `titulo` (a linha pequena acima do nome — Eng., Téc., Arq.) e
`segunda_linha` (setor ou função, pequena abaixo). Se mexer no traçado do logo,
apague `marca_sonare.pkl` antes — é cache.
