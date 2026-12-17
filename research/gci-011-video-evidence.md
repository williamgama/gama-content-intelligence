# GCI-011 frente B — Evidência audiovisual sintética: cortes, movimento, áudio e sincronismo

**17/12/2026 · Fixture original, somente stdlib, sem mídia de terceiros.**
Este lote implementa e testa, localmente, uma cadeia mínima de evidência
temporal sobre uma fixture audiovisual **sintética gerada por código**:
frames PPM com cortes em tempos conhecidos e WAV mono com segmentos
conhecidos. Os binários nascem em diretório temporário durante os testes e
**não** entram no repositório. Nada aqui baixou, reproduziu ou analisou os
vídeos de GCI-009, executou Video Map/Studio/Media Worker, instalou
pacotes ou usou serviços pagos. A comparação com GCI-009 usa somente a
evidência pública já registrada naquele lote.

## 1. Inventário documental — precedente vs. comprovado nesta sessão

Leitura integral, nesta sessão, de `research/gci-009-youtube-flow.md`,
`operations-v0.1.md` e `audiovisual-analysis.md` (e, para os números
públicos citados, as fichas `research/gci-009-pulse-of-science.md` e
`research/gci-009-arquivo-jurassico.md`).

### 1.1 Precedente documental (não reprovado nem revalidado aqui)

| Fonte | O que está registrado | Natureza |
|---|---|---|
| `gci-009-youtube-flow.md` — Selective Video Consumption / Video Map / pesquisa YouTube | "Proveniência documental; entrada local parcial". Registros de pesquisa, mapa temporal, recuperação seletiva e comentários foram recuperados; o fluxo público novo verifica aquisição nos dois IDs "sem presumir acesso ao cache ou à integração". Capítulo, legenda e playback ficaram em trilhas distintas. | Precedente documental |
| `gci-009-youtube-flow.md` — Media Worker | "Prova anterior de laboratório/smoke; execução atual bloqueada". Inventário recuperado; sem operação de execução autorizada/disponível no catálogo nem mídia licenciada transferida. Documentação, autorização de leitura e smoke anterior não se confundem com execução. | Precedente documental + bloqueio registrado em GCI-009 |
| `gci-009-youtube-flow.md` — Gama Video Intelligence | "Prova histórica recuperada; sem execução nova" neste lote de GCI-011 também: nenhuma inspeção remota foi iniciada ou tomada como comprovada. | Precedente documental |
| `gci-009-youtube-flow.md` — Movimento e cortes / Voz, trilha e sound design | Amostragem visual **sem mapa integral**: 15 quadros em cinco janelas por vídeo (~7,5 s em Pulse of Science; ~7,4 s em Arquivo Jurássico). Uma mudança entre duas imagens limita um intervalo, sem instante exato. Voz/trilha: "Pendente perceptual" — o contador de bytes de áudio do player é telemetria, não escuta. | Observação registrada em GCI-009 |
| `operations-v0.1.md` | Estado: **proposta GCI-008**. Reaproveita capacidades inventariadas (mapa de vídeo e evidência, roteiro, voz/áudio, edição por cenas, QA), o que "comprova que procedimentos e referências existem, não que ferramentas estejam instaladas, compatíveis, disponíveis sem custo ou aprovadas para produção". CapCut, Resolve, Remotion e FFmpeg figuram como alternativas com papéis distintos, **não** uma pilha selecionada. Primeiro teste técnico é **proposto**; arquitetura preliminar, "sem aquisição de serviços ou instalação". | Proposta documental |
| `audiovisual-analysis.md` | Método **prescrito**: mapa temporal com zero no início e intervalos `[início, fim)`, PTS em taxa variável, deslocamento de áudio/proxy conferido no início e no fim; passada de detecção de cortes com revisão de falsos positivos e keyframes antes/depois; som na mesma timeline (fala, trilha, ambiência, efeitos, silêncio), declarando que separação estimada de mix final não equivale a stems; ferramentas (FFmpeg/ffprobe, PySceneDetect, Whisper, Tesseract, OpenCV, Audacity) como opções, "sem dependências obrigatórias do projeto". | Prescrição metodológica |

Termo "Studio": nenhuma menção literal a um produto/ambiente "Studio" foi
encontrada nos três documentos acima; o mais próximo é a etapa de
composição/montagem de `operations-v0.1.md` (timeline editável, exports e
QA), registrada expressamente como proposta sem pilha selecionada.

### 1.2 Comprovado nesta sessão (executado e medido aqui)

- Geração determinística, em diretório temporário, de uma fixture original
  (3 s, 30 frames PPM 32×24 a 10 fps, WAV mono 8 kHz) com cortes duros em
  1,0 s e 2,0 s, objeto brilhante em movimento retilíneo por cena sobre
  fundo distinto por cena, e áudio silêncio/tom/ruído com fronteiras
  alinhadas às cenas.
- Analyzer em Python stdlib que detecta cortes candidatos, estima o
  centróide e o deslocamento do objeto por frame, classifica janelas de
  áudio por RMS/zero-crossing, mede o sincronismo entre fronteiras
  audiovisuais e emite mapa temporal JSON com métricas contra o ground
  truth. Métricas reais na seção 4.
- 9 testes unitários (`tests/test_video_evidence.py`) gerando a fixture,
  rodando o analyzer e comparando com o ground truth, incluindo os casos
  sem áudio e sem movimento — todos aprovados (seção 3).

**Não** foi comprovado nesta sessão: execução de Video Map, Studio
(qualquer editor), Media Worker ou Gama Video Intelligence; análise de
qualquer vídeo/áudio real; detecção de cortes em transições suaves,
panorâmica, flash ou compressão; classificação de fala, música ou voz.

## 2. Método

### 2.1 Fixture (`video_evidence/fixture.py`)

Parâmetros padrão, todos determinísticos (`seed=11`):

- **Vídeo:** 32×24 px, 10 fps, 30 frames PPM (P6), 3 cenas de 1,0 s.
  Fundos sólidos distintos — cena 1 RGB (32, 32, 96), cena 2 (24, 96, 32),
  cena 3 (112, 32, 32) — e objeto retangular branco 6×4 px por cena:
  cena 1 horizontal →, cena 2 vertical ↓, cena 3 diagonal ↗ (interpolação
  linear entre cantos inicial/final declarados no ground truth).
- **Áudio:** WAV mono 16-bit, 8.000 Hz, 3,0 s, em três segmentos alinhados
  às cenas: `[0,1)` silêncio (zeros), `[1,2)` tom senoidal de 220 Hz com
  amplitude 0,5, `[2,3)` ruído uniforme em [-0,5; 0,5] de
  `random.Random(seed)`.
- **Variantes:** `with_audio=False` omite o WAV; `with_motion=False` fixa o
  objeto no canto inicial de cada cena. Cortes do ground truth são os
  inícios das cenas 2 e 3: `[1.0, 2.0]`.

### 2.2 Analyzer (`video_evidence/analyzer.py`)

Limiares declarados (valores padrão, registrados no JSON de saída):

| Parâmetro | Valor | Papel |
|---|---:|---|
| `cut_mean_abs_diff` | 25,0 (escala 0–255) | Diferença absoluta média entre frames consecutivos acima da qual há corte candidato |
| `cut_tolerance_sec` | 0,15 s | Tolerância de pareamento detectado ↔ ground truth e de sincronismo (1,5 frames a 10 fps) |
| `audio_window_sec` | 0,1 s | Janelas de áudio não sobrepostas |
| `rms_silence_max` | 0,01 | RMS abaixo disso ⇒ `silence` |
| `zero_crossing_rate_noise_min` | 0,20 | ZCR acima disso (e não silêncio) ⇒ `noise`; caso contrário `tone` |
| `centroid_brightness_min` | 180 | Luminância mínima dos pixels do objeto para o centróide |

- **Cortes:** diferença média ao frame anterior; o tempo do corte é o
  instante do primeiro frame da nova cena.
- **Movimento:** centróide dos pixels com luminância ≥ 180 por frame;
  deslocamento euclidiano ao frame anterior dentro da mesma cena
  (`null` no primeiro frame e logo após um corte).
- **Áudio:** RMS e taxa de zero-crossing por janela de 0,1 s; fronteiras
  de áudio são os inícios de janela em que o rótulo muda.
- **Sincronismo:** cada corte é pareado à fronteira de áudio não usada
  mais próxima dentro da tolerância; reporta pares, offset médio e offset
  absoluto médio.
- **Métricas:** precisão/recall/F1 de cortes (pareamento guloso pela
  menor distância dentro da tolerância), cobertura de vídeo e de áudio
  (duração analisada / duração total da fixture), acurácia de áudio
  (rótulo da janela vs. segmento do ground truth que contém o centro da
  janela) e offsets de sincronismo.
- **Saída:** mapa temporal JSON (`schema_version:
  gci-011-video-evidence/1`) com cortes, movimento por frame, resumo de
  movimento, janelas de áudio, fronteiras, sincronismo, métricas,
  limiares e o ground truth usado.

## 3. Comandos

Executados na raiz do repositório, Python 3.14.10, apenas stdlib:

```sh
# Testes desta frente (geram a fixture em TemporaryDirectory, sem escrever no repo)
python3 -m unittest discover -s tests -p "test_video_evidence.py" -v
# -> Ran 9 tests ... OK

# Demonstração ponta a ponta equivalente aos testes (resumo programático)
python3 - <<'PY'
import tempfile
from video_evidence import generate_fixture, build_temporal_map
with tempfile.TemporaryDirectory() as tmp:
    gt = generate_fixture(tmp)
    result = build_temporal_map(gt.frames_dir, gt.wav_path,
                                fps=gt.fps, ground_truth=gt.to_dict())
    print(result["cuts"], result["metrics"], result["sync"])
PY

# CLI: frames PPM + WAV mono -> mapa JSON em arquivo temporário
python3 -m video_evidence <dir_temporario>/frames <dir_temporario>/audio.wav \
    --fps 10 --out <dir_temporario>/mapa.json
```

## 4. Métricas reais (execução registrada)

Fixture padrão (3,0 s; cortes GT em 1,0 s e 2,0 s):

| Medida | Resultado |
|---|---|
| Cortes detectados | 1,0 s (frame 10, dif. média 55,1875) e 2,0 s (frame 20, dif. média 60,0208) |
| Precision / recall / F1 (tolerância 0,15 s) | 1,0 / 1,0 / 1,0 (TP=2, FP=0, FN=0; erro por corte 0,0 s) |
| Cobertura vídeo / áudio | 1,0 / 1,0 (30 frames; 30 janelas de 0,1 s) |
| Acurácia de áudio | 1,0 (30/30 janelas: 10 `silence`, 10 `tone`, 10 `noise`) |
| Exemplos RMS/ZCR | Janela 0 (silêncio): RMS 0,0, ZCR 0,0 · janela 15 (tom): RMS 0,353542, ZCR 0,053817 · janela 25 (ruído): RMS 0,281362, ZCR 0,49562 |
| Sincronismo | Fronteiras de áudio [1,0; 2,0]; 2 pares pareados; offset médio 0,0 s; offset absoluto médio 0,0 s |
| Movimento (centróide) | Deslocamento médio intra-cena 2,300872 px (27 deslocamentos); por cena: 2,222222 / 1,777778 / 2,902616 px. Extremidades: cena 1 (4,5; 5,5)→(24,5; 5,5); cena 2 (16,5; 3,5)→(16,5; 19,5); cena 3 (4,5; 19,5)→(24,5; 3,5) |

Casos-limite (mesmos testes):

| Caso | Cortes P/R | Áudio | Movimento | Sincronismo |
|---|---|---|---|---|
| Sem áudio (`with_audio=False`) | 1,0 / 1,0 | Janelas `[]`; acurácia `null`; cobertura de áudio 0,0 | Deslocamento médio 2,300872 px (inalterado) | 0 pares; offset absoluto médio `null` |
| Sem movimento (`with_motion=False`) | 1,0 / 1,0 | Acurácia 1,0 | Deslocamento médio e máximo 0,0 px (27 deslocamentos) | 2 pares; offset absoluto médio 0,0 s |

Interpretação estrita: sobre esta fixture sintética, com cortes duros entre
fundos muito distintos, objeto branco sobre fundo escuro e áudio puro
alinhado à grade de janelas de 0,1 s, os limiares declarados separam as
classes sem erro. Isso valida o encanamento (gerar → analisar → comparar
com ground truth), **não** o desempenho em mídia real.

## 5. Comparação apenas com a evidência pública de GCI-009

Somente números já registrados em GCI-009 (sem download nem reprodução
nesta sessão):

- Pulse of Science (1.139 s): 15 quadros em 5 janelas, ~7,5 s de player
  (~0,66%); mudanças apenas limitam intervalos entre amostras (ex.:
  09:39,16–09:39,89; 17:33,48–17:34,20), sem instante de edição; áudio por
  contador de bytes decodificados (~23–28 kB/janela), sem escuta.
- Arquivo Jurássico (1.208 s): 15 quadros em 5 janelas, ~7,4 s (~0,61%);
  transições entre amostras (ex.: 00:46,14–00:46,85; 07:22,79–07:23,49);
  áudio por contador (~21–27 kB/janela), sem caracterização de voz/trilha.

Contrastes de escopo, não de mérito: aqui a cobertura é 100% de uma
fixture de 3 s com instantes de corte e segmentos conhecidos por
construção; lá, a cobertura amostrada é ~0,6% de vídeos de ~19–20 min com
instantes apenas delimitados entre amostras. A fixture sintética **não**
valida fala, música, voz, mix, transições reais nem desempenho em vídeo
de terceiros — e nenhuma conclusão sobre os dois vídeos de referência é
extraída desta frente.

## 6. Limitações

- Cortes **duros** entre fundos sólidos muito distintos; dissolvência,
  fade, panorâmica, zoom, flash, mudança de luz e compressão não são
  modelados e podem gerar falso positivo/negativo em mídia real.
- Centróide pressupõe objeto **brilhante sobre fundo escuro** (limiar de
  luminância 180) e movimento retilíneo; câmera em movimento e múltiplos
  objetos estão fora do modelo.
- Áudio apenas silêncio exato, seno puro de 220 Hz e ruído uniforme;
  janelas de 0,1 s alinhadas às fronteiras limitam a resolução temporal
  do offset a essa grade. Fala, música, voz, sobreposição de trilha e
  stems **não** foram testados.
- FPS constante e tempo = índice/fps; PTS de taxa variável, deriva de
  relógio e deslocamento áudio/proxy de mídia real não são abordados.
- Tolerância de 0,15 s é escolha declarada para esta fixture (1,5
  frames); em mídia real deve ser justificada por frame rate e pela
  pergunta editorial, não herdada automaticamente.

## 7. Arquivos desta frente

- `video_evidence/__init__.py`, `video_evidence/__main__.py` — pacote e CLI.
- `video_evidence/fixture.py` — geração determinística da fixture original.
- `video_evidence/analyzer.py` — cortes, movimento, áudio, sincronismo, métricas, mapa JSON.
- `tests/test_video_evidence.py` — 9 testes (fixture, cortes, movimento, áudio, sincronismo, sem áudio, sem movimento, JSON).
- `research/gci-011-video-evidence.md` — este documento.

Nenhum outro arquivo foi editado; nenhum binário, mídia ou credencial foi
incluído; nenhum commit/push, instalação ou serviço pago foi realizado.
Bloqueio restante, herdado e inalterado por esta frente: a execução de
Video Map/Studio/Media Worker e a análise de mídia real licenciada
continuam **não comprovadas** — ver seção 1.
