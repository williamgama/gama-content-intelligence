# GCI-011 frente A — Outlier Intelligence: implementação e run real

**17/12/2026 UTC · Implementação original em Python stdlib, sem instalação, sem API, sem vidIQ, sem serviço pago, sem commit/push.** Escopo executado somente em `outlier_intelligence/` (novo), `tests/test_outlier_intelligence.py` e este relatório. Roadmap/README e demais arquivos não foram editados por esta frente. A auditoria GCI-010 já havia verificado a licença MIT do repositório de referência externa; nenhum código de terceiros foi copiado — a implementação abaixo é própria e segue o protocolo de `research-methodology.md` e o contrato de `records/`.

## 1. Contrato implementado

Entrada (JSON: lista, ou objeto `{"snapshots": [...]}`), uma observação por linha:

| Campo | Regra |
|---|---|
| `video_id`, `channel_id` | Obrigatórios (strings não vazias). |
| `published_at_utc`, `observed_at_utc` | ISO-8601 UTC com fuso explícito (`Z`/offset). Snapshot inválido é listado em `invalid_snapshots`, nunca corrigido por chute. |
| `duration_sec` | Opcional; zero/ausente/inválido vira `null`. |
| `language` + `language_provenance` | Comparabilidade exige idioma (subtag primária) igual **e** proveniência presente e não fraca (`unknown`/`title_only` não sustentam coorte). |
| `views`, `likes`, `comments`, `subscribers` | Opcionais; **zero ou ausente vira `null`, nunca fallback numérico** (ex.: nada de mediana=1,0). |
| `format`, `niche` | Se o focal os declara, o candidato precisa declarar o mesmo valor; desconhecido/m divergente exclui. |

Regras centrais:

- **Dedupe explícito** por `(video_id, observed_at_utc)`, com política declarada na saída: `keep_first` (padrão), `keep_last` ou `reject_duplicates` (remove todas as cópias do grupo). Grupos duplicados saem em `dedupe.duplicate_groups` com índices mantidos/rejeitados.
- **Idade** do snapshot em horas/dias a partir de `published_at_utc`. Coortes por idade comparável: alvos **D7/D30/D90** com tolerâncias declaradas — padrão D7 ±1 d, D30 ±3 d, D90 ±7 d (`--tolerance-days` sobrescreve e é ecoado na saída).
- **Focal fora da baseline**: nenhum snapshot do vídeo focal entra na mediana, em nenhum escopo.
- **Um snapshot por vídeo candidato** na baseline: o mais próximo da idade-alvo dentro da tolerância (desempate: observado mais cedo, depois índice de entrada).
- Comparabilidade adicional: escopo (`own_channel` = mesmo canal; `peers` = canais distintos do focal), idioma+proveniência, formato, nicho e duração do candidato em `[focal/2, focal×2]` por padrão (`--duration-ratio`).
- **Mediana robusta + Q1/Q3/IQR + `n`** sobre views em idade comparável. Percentil linear (tipo 7); rank com empate `100×(n_menor + 0,5×n_igual)/n`.
- **Mínimos explícitos**: `own_channel` ≥10 vídeos comparáveis; `peers` ≥20 vídeos, ≥5 canais e participação do maior canal ≤25% (quando os campos de canal estão presentes). Abaixo disso: `classification=insufficient_data`, `outlier_ratio=null`, confiança `low` — multiplicador não é publicado.
- **Classificação**: com coorte suficiente, `outlier` se `views_focal/mediana ≥ --outlier-ratio-threshold` (padrão 2,0, configurável e ecoado), senão `not_outlier`. Confiança teto em `moderate` nesta ferramenta (sem replicação independente, nunca `high`).
- **Lifetime ≠ velocidade**: `lifetime_avg_views_per_day = views/idade_dias` do snapshot focal da coorte (média desde a publicação, rotulada como tal) é reportado **separado** de `observed_velocities` (`Δviews/Δhoras` entre snapshots válidos consecutivos do mesmo vídeo; delta negativo vira `suspect_negative_delta` com velocidade `null`).
- **Controles** quando há coorte (`n≥2`): mediano P40–60 (âncora 50) e fraco ≤P25 (âncora 25), com desempate pré-declarado por proximidade do rank à âncora, proximidade da idade-alvo e `video_id`. Com coorte insuficiente, controles são marcados `exploratory_only`.
- Saída JSON estruturada: `classification` (`outlier`/`not_outlier`/`insufficient_data`), `confidence`, `reasons[]` (`{code, detail}`), `focal`, `cohort`, `controls`, `dedupe`, `invalid_snapshots`, `parameters`. Diagnósticos auxiliares (`likes/comments` por mil views, views/inscrito) ficam fora da classificação e são `null` sem denominadores válidos.

Não implementado de propósito: score 0–100 e aceleração. Eles exigiriam percentis de VPH/aceleração da coorte e snapshots pareados que o run real não tem; publicá-los aqui fabricaria número.

## 2. Comandos executados

Testes sintéticos (fixtures rotuladas no cabeçalho do teste; nenhum dado real):

```bash
python3 -m unittest tests.test_outlier_intelligence -v
# Ran 18 tests ... OK
```

Suíte completa no worktree no momento da rodada: `python3 -m unittest discover -s tests` rodou 34 testes, incluindo arquivos de outras frentes presentes na árvore; registrou uma falha transitória em `tests/test_timeline_interchange.py::test_edl_export_is_readable_and_parse_round_trips`, enquanto a frente C ainda estava em andamento e fora dos caminhos exclusivos desta frente. Na rerodagem integrada após a conclusão das três frentes, a suíte completa passou **34/34**.

CLIs do run real (entrada montada apenas das tabelas públicas de `research/gci-009-pulse-of-science.md` e `research/gci-009-arquivo-jurassico.md`, salva em arquivo temporário local — não versionada):

```bash
python3 -m outlier_intelligence --input <tmp>/gci011_real_snapshots.json \
  --focal-video-id KeLvOg5UcBU --scope own_channel --target-age-days 7 \
  --dedupe-policy keep_first --output <tmp>/gci011_pulse_own.json

python3 -m outlier_intelligence --input <tmp>/gci011_real_snapshots.json \
  --focal-video-id BZ91HEqkr40 --scope own_channel --target-age-days 7 \
  --dedupe-policy keep_first --output <tmp>/gci011_arquivo_own.json

# + os dois mesmos focais com --scope peers (saídas <tmp>/gci011_*_peers.json)
```

## 3. Entradas do run real (somente GCI-009, 17/12/2026 ~02:37 UTC)

Uma linha por vídeo (segunda leitura às 02:39:28 UTC, com views inalteradas, **não** entrou como snapshot: GCI-009 adverte que, sem resolução/atualização confirmadas, não se estima velocidade desse intervalo — incluí-la só produziria um `0/h` enganoso).

| Canal (handle público) | Vídeo | Publicado UTC | Observado UTC | Idade | Duração | Views | Likes | Coment. | Idioma/proveniência |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `@Science_Pulse-d3e` | focal `KeLvOg5UcBU` | 2026-12-12 22:16:14 | 2026-12-17 02:37:21 | 4,181 d | 1139 s | 10.972.027 | 39.513 | 1.373 | `es` / faixa ASR es |
| `@Science_Pulse-d3e` | `xFuGM35PDi8` | 2026-12-15 19:55 | 2026-12-17 02:37:50 | 1,28 d | 1459 s | 455.217 | — | — | não documentado |
| `@Science_Pulse-d3e` | `1U-uVthASuc` | 2026-12-09 22:08 | 2026-12-17 02:37:50 | 7,19 d | 1411 s | 29.848 | — | — | não documentado |
| `@Science_Pulse-d3e` | `YzlEVRs8bYc` | 2026-12-05 20:12 | 2026-12-17 02:37:50 | 11,27 d | 1194 s | 858.194 | — | — | não documentado |
| `@Arquivo_Jurássico` | focal `BZ91HEqkr40` | 2026-12-14 15:00:08 | 2026-12-17 02:37:21 | 2,484 d | 1208 s | 620.087 | 13.904 | 588 | `pt` / faixas ASR pt/en/es, variedade falada não confirmada |
| `@Arquivo_Jurássico` | `WxBgpoRx7eY` | 2026-12-06 15:00 | 2026-12-17 02:37:50 | 10,48 d | 1230 s | 41.593 | — | — | não documentado |
| `@Arquivo_Jurássico` | `hH0I3d9Pjj0` | 2026-11-30 15:06 | 2026-12-17 02:37:50 | 16,49 d | 1258 s | 450.743 | — | — | não documentado |
| `@Arquivo_Jurássico` | `yz0Tp9B5sPs` | 2026-11-28 15:01 | 2026-12-17 02:37:50 | 18,49 d | 654 s | 11.459 | — | — | não documentado |

Limites já na entrada: `channel_id` numérico não consta no GCI-009 (usa-se o handle público como agrupador); horários de candidatos têm precisão de minuto na fonte (segundos `:00` são a leitura exibida, não medição); `observed` dos candidatos é o instante aproximado da captura em aba (~02:37:50); `niche` e `subscribers` são `null` em todos (não declarados no GCI-009), logo filtro de nicho ficou inativo e views/inscrito é `null`. Valores históricos de `benchmarks/` (GCI-001, sem snapshot datado nem coorte) **não** foram usados.

## 4. Saídas reais (resumo das quatro execuções)

Todas com código de saída 0 da CLI:

| Execução | classification | confidence | outlier_ratio | cohort n | Mediana/IQR | Lifetime focal | Velocidade observada | Controles |
|---|---|---|---|---|---|---|---|---|
| Pulse / own_channel / D7±1d | `insufficient_data` | `low` | `null` | 0 | `null`/`null` | `null` (sem snapshot focal na janela) | `[]` (1 snapshot/vídeo) | indisponíveis |
| Arquivo / own_channel / D7±1d | `insufficient_data` | `low` | `null` | 0 | `null`/`null` | `null` (idem) | `[]` | indisponíveis |
| Pulse / peers / D7±1d | `insufficient_data` | `low` | `null` | 0 | `null`/`null` | `null` | `[]` | indisponíveis |
| Arquivo / peers / D7±1d | `insufficient_data` | `low` | `null` | 0 | `null`/`null` | `null` | `[]` | indisponíveis |

Motivos (`reasons[]`) observados:

- Pulse (own): `focal_snapshot_outside_cohort_tolerance` (4,181 d ∉ D7±1d) + `insufficient_cohort` (`cohort_n=0 < 10`) + `outlier_ratio_null_due_to_insufficient_cohort` + `controls_unavailable`. Exclusões: 2 por idade, 1 por idioma desconhecido (`1U-uVthASuc`, 7,19 d, estava na janela mas sem idioma/proveniência documentados), 4 por escopo.
- Arquivo (own): mesmos códigos; focal em 2,484 d ∉ D7±1d; 3 candidatos fora da janela de idade; mesmo com outro alvo D30 a coorte seguiria insuficiente (n de candidatos por canal ≤3, idioma não documentado).
- Peers: idêntico, com mínimo 20 não atendido (`n=0`).

Ou seja: **com os dados públicos já documentados não existe coorte por idade comparável nem snapshot pareado do focal em D7/D30/D90; o resultado correto é `insufficient_data`, sem multiplicador nem score.** Nenhum rótulo outlier/not_outlier é afirmado para os dois focais nesta rodada.

## 5. Testes sintéticos — cobertura

Fixtures **sintéticas rotuladas** em `tests/test_outlier_intelligence.py` (18 testes, todos verdes):

- dedupe `keep_first`/`keep_last`/`reject_duplicates` com relatório explícito de índices;
- exclusão do focal da baseline (inclusive com segundo snapshot do focal na janela);
- insuficiência: own <10, peers <20, peers <5 canais, concentração peers >25% (`0,300`);
- peers suficiente 20 vídeos/5 canais/20% → `outlier`;
- lifetime vs. velocidade observada distintos + delta negativo marcado `suspect`;
- zero/ausente → `null` em views/likes/duração, sem fallback; candidato com views zero excluído;
- tolerância de idade D7, filtros idioma/proveniência/formato, `observed < published` inválido;
- controles P40–60 e ≤P25 selecionados com regra de desempate declarada (mediana 55,0; Q1 32,5; Q3 77,5 no caso sintético);
- CLI ponta a ponta via subprocesso gerando JSON com `classification`.

## 6. Cobertura por idioma

| Idioma | Nesta rodada real | Estado |
|---|---|---|
| EN | Nenhum snapshot GCI-009 com fala inglesa confirmada | sem coorte; nada classificado |
| PT | Focal Arquivo Jurássico `pt`, proveniência ASR pt/en/es com variedade falada **não confirmada**; candidatos sem idioma documentado | exploratório; `insufficient_data` |
| ES | Focal Pulse `es` (título original ES + faixa ASR es); candidatos sem idioma documentado | exploratório; `insufficient_data` |
| DE | Nenhum snapshot | **exploratório**: sem coorte, sem baseline, sem inferência |

Nenhum idioma teve amostra mínima; idiomas não foram misturados para completar `n`.

## 7. Limitações e bloqueios

1. **Sem snapshots pareados por idade**: GCI-009 tem 1 captura por vídeo, em idades distintas (1,28–18,49 d). Destravar exige coleta prospectiva datada em D7/D30/D90 dos focais e de ≥10 comparáveis do próprio canal (ou ≥20/≥5 canais/≤25% entre pares), mesmo idioma falado confirmado, formato e faixa de duração.
2. **Velocidade observada impossível** com 1 snapshot/vídeo; VPH histórico relatado em `benchmarks/` permanece relato de baixa confiança, sem janela reproduzível — não promovido a cálculo.
3. **Controles medianos/fracos não selecionáveis** sem coorte (`n=0`); revisão editorial cega pareada continua pendente.
4. **Precisão de fonte**: minutos (não segundos) nas publicações de candidatos, instante aproximado de captura em aba, contadores com tempos de atualização distintos entre si (GCI-009).
5. `niche`/`subscribers` ausentes no GCI-009; diagnóstico views/inscrito ficou `null` no run real.
6. A falha transitória de outra frente durante a rodada paralela foi resolvida pela própria frente; a rerodagem integrada final passou 34/34.

**Arquivos desta frente:** `outlier_intelligence/__init__.py`, `outlier_intelligence/core.py`, `outlier_intelligence/cli.py`, `outlier_intelligence/__main__.py`, `tests/test_outlier_intelligence.py`, `research/gci-011-outlier-run.md` (este). Nenhum commit/push executado; nenhum gasto, credencial ou serviço externo acionado.
