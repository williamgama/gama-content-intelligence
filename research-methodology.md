# Metodologia de pesquisa

## Desenho da comparação

Declare pergunta, universo amostral, período de publicação, regras de inclusão, janela de observação, origem dos dados e plano de exclusão antes de olhar os resultados. Registre idioma da fala e formato (Short, longo, live ou arquivo). Estratifique por nicho, formato, faixa de duração e idade do canal (por exemplo, menos de 12, de 12 a menos de 36 e pelo menos 36 meses). Diferencie criação do canal e primeiro upload público observado. Compare primeiro com o histórico do próprio canal; use pares do mesmo nicho, idioma, formato e idade do canal como comparação separada.

Alinhe a idade **do vídeo** por horas desde publicação: alvos de 24 h, 72 h, 7 dias e 30 dias; declare tolerâncias antes da coleta (por exemplo, ±2 h, ±4 h, ±12 h e ±24 h). Para velocidade, use janelas de duração comparável e iniciadas em idades semelhantes. Não extrapole um snapshot fora da tolerância. Registre data da publicação, instante UTC, resolução do contador, origem, versão da métrica e indisponibilidades; um dado ausente não é zero.

Use a mediana sem o vídeo avaliado e reporte `n` e intervalo interquartil (IQR). Parâmetros provisórios: mínimo de 10 comparáveis para a mediana do próprio canal (meta de 30); mínimo de 20 vídeos, de pelo menos 5 canais, para a mediana entre pares, com no máximo 25% de um só canal. Se não houver amostra suficiente, marque a comparação como exploratória e não publique multiplicador nem score calculado. Não junte idiomas ou formatos para completar `n`. Registre calendário, cobertura e viés de seleção; vídeos indisponíveis não contam como zero.

Depois de medir, escolha por referência forte pelo menos um controle mediano (percentis 40–60) e um fraco (até o percentil 25), pareados na mesma coorte; fixe desempate previamente, por exemplo por proximidade de idade, duração e data de publicação. Aplique a mesma ficha editorial e, se viável, oculte as métricas durante a anotação. Registre se a característica estudada também aparece nos controles.

## Métricas públicas e derivadas

| Medida | Definição e limites |
|---|---|
| Views, likes e comentários | Contadores observáveis; registre precisão, instante, origem e mudanças na definição (especialmente entre formatos). |
| VPH de janela | `Δviews / Δhoras` entre dois snapshots válidos. Views totais divididas por idade são média desde a publicação; rotule-as separadamente. VPH de terceiros sem janela é um valor relatado. |
| Delta e aceleração | `Δviews = V₂ − V₁`; variação de velocidade = VPH recente menos anterior. Aceleração = essa diferença dividida pelas horas entre os pontos médios das duas janelas contíguas, em views/h². |
| Views/inscritos | Views do vídeo e inscritos públicos do canal no mesmo snapshot ou dentro de tolerância pré-declarada. Denominador oculto, zero ou desatualizado implica ausência. Inscritos arredondados tornam a razão aproximada; não mede conversão. |
| Likes e comentários por mil | `1.000 × contador / views` no mesmo snapshot; calcular separadamente, com views positivas e contagens disponíveis. Moderação, respostas e diferenças de formato podem afetar comparações. |
| Multiplicador de outlier | `views do vídeo / mediana de views na mesma idade`. Para velocidade relativa, divida por mediana de VPH de janelas equivalentes e rotule o indicador separadamente. Mediana zero ou desconhecida implica ausência. |

Use pelo menos dois snapshots para VPH e três para aceleração. Se houver queda, salto incompatível entre fontes, patamar com arredondamento, redefinição ou atualização atrasada, preserve a observação bruta, sinalize o intervalo e exclua-o até conferência. Repita a leitura na mesma origem quando autorizado. Zero de variação só é interpretável com resolução e atualização suficientes; um salto não prova tráfego anômalo.

## Score de triagem e confiança

Protótipo de 0–100, com percentis dentro da coorte elegível: 55% do percentil de views na idade, 30% do percentil de VPH e 15% do percentil de aceleração. Para empates, use `100 × (n_menor + 0,5 × n_igual) / n`. Calcule somente com os três componentes válidos e compare apenas scores de mesma versão e desenho. Razões de engajamento e inscritos são diagnósticos auxiliares, fora do score. Reporte componentes, `n` por componente, IQR, fonte e limitações. Faça análise de sensibilidade (pesos iguais e exclusão do maior canal entre pares); se a ordem mudar materialmente, registre a instabilidade.

- **Baixa:** relato sem origem reproduzível, coorte incompleta ou ressalva de contagem; score ausente se um componente falhar.
- **Moderada:** fonte rastreável, mínimos e janelas atendidos, sem anomalias pendentes, mas sem replicação.
- **Alta:** condições anteriores mais replicação independente em janela ou coorte pré-definida, com leitura consistente sob sensibilidade. Confiança diz respeito à observação, não a causalidade.

Comentários públicos são sinal qualitativo: registre tamanhos por relevância e recência, datas, critério de deduplicação e temas contraditórios. Publique sínteses agregadas sem nomes, identificadores ou texto de comentários. Autorrelatos não medem replay, retenção ou conversão.

CTR, impressões qualificadas, retenção, watch time e inscritos ganhos por vídeo pertencem ao ambiente autorizado do titular, conforme disponibilidade. Não estime CTR ou retenção de terceiros com proxies públicos. Para uso de APIs, examine previamente as regras sobre métricas derivadas, agregação, retenção e redistribuição; dado visível ao público não equivale a autorização. Sem autorização aplicável, teste as fórmulas com dados sintéticos ou use fonte e finalidade comprovadamente permitidas. Consulte [SOURCES.md](SOURCES.md).
