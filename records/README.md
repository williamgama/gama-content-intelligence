# Contrato de registro v1

Uma linha por observação, identificada por `record_id`. JSON usa [JSON Schema 2020-12](snapshot.schema.json); CSV usa [este cabeçalho](snapshot.csv), UTF-8, vírgula e aspas duplas conforme RFC 4180. O CSV é a projeção plana das mesmas chaves na ordem do cabeçalho. Campo numérico ou temporal ausente vira `null` em JSON e célula vazia em CSV. Timestamps são UTC com `Z`; decimais usam ponto. Zero significa zero observado. `source_date` aceita precisão de dia e não substitui a hora faltante de um snapshot.

- `source_kind`: `synthetic`, `reported` ou `public_observation`. `public_observation` exige `video_id` público, `source_url` pública autorizada, `observed_at_utc` e `source_date` correspondente. Exemplo sintético pode usar `null` no ID de vídeo e na URL.
- `published_at_utc`, `channel_created_at_utc`, `language`, `format` e `niche` registram as dimensões da comparação. `cohort_id` identifica uma definição versionada à parte (idade-alvo, tolerância, universo, exclusões e formato); `cohort_scope` distingue histórico do próprio canal (`own_channel`) e pares (`peers`). Para o multiplicador de views, `cohort_n` conta vídeos válidos; entre pares, registre `cohort_channels` distintos e a fração do maior canal em `cohort_max_channel_share`. Não use esses campos para descrever uma coorte desconhecida.
- `lookback_start_at_utc` marca o início da janela que termina em `observed_at_utc`. Preencha `vph` para cálculo reproduzível com dois snapshots válidos do mesmo vídeo e `acceleration_views_per_hour2` com três. Preserve o denominador em `baseline_median_views` para `outlier_ratio`. Aplique a fórmula e os mínimos da [metodologia](../research-methodology.md).
- `reported_vph` e `reported_outlier_ratio` guardam valores de fonte secundária sem os promover a cálculos reproduzidos. `counter_status` é `ok`, `suspect` ou `unknown`; `confidence` é `low`, `moderate` ou `high`. Use `note` para precisão, ausência, anomalia ou ressalva de origem, sempre sem informação privada.
- `score` exige coorte, componentes válidos e `score_version`. Componentes, sensibilidade, origem das capturas e restrições de publicação ficam na ficha metodológica correspondente. A validação estrutural não comprova proveniência nem as relações temporais e aritméticas; revise-as à parte. Não publique representações transformadas quando as condições da fonte não permitirem.

O esquema e o cabeçalho podem ser copiados para uso manual ou importados por qualquer ferramenta compatível. Nenhuma instalação é necessária; a versão do esquema acompanha o registro e mudanças incompatíveis exigem nova versão. Para desfazer uma alteração de contrato, recupere a revisão anterior via Git, preservando os registros e suas versões. Nenhum código externo é distribuído com esses formatos.

## Caso sintético reproduzível

Um vídeo fictício tem 80, 120 e 180 views às 20 h, 22 h e 24 h de idade. Os dez comparáveis válidos do mesmo canal às 24 h têm 30, 40, 50, 60, 80, 100, 110, 120, 130 e 150 views. O candidato fica fora da lista.

- A janela anterior soma 40 views em 2 h (20 VPH); a recente soma 60 em 2 h (30 VPH). Os pontos médios distam 2 h: a aceleração é `(30 − 20)/2 = 5` views/h².
- A mediana é `(80 + 100)/2 = 90` views. O multiplicador é `180/90 = 2`.
- Com só nove comparáveis, o multiplicador e o score ficam `null`. Os mesmos dez vídeos também não bastam como coorte entre pares, mesmo que venham de cinco canais.
- Com cinco likes, dois comentários e 1.000 inscritos no fim da janela, os diagnósticos seriam 27,78 likes e 11,11 comentários por mil, e 0,18 views/inscrito. O score continua `null` até haver distribuições de VPH e aceleração na coorte.
