# Roadmap de pesquisa e homologação

| Etapa | Entrega verificável |
|---|---|
| R0 — Protocolo | Documentos, fontes, registros versionados e critérios de coleta, direitos e publicação. Validar com exemplos sintéticos. |
| R1 — Amostra | Declarar critérios e selecionar pelo menos uma coorte elegível por linha editorial, com snapshots alinhados, controles e motivos de exclusão. Se uma linha não reunir a amostra mínima, manter seu estado exploratório. O [run GCI-011](research/gci-011-outlier-run.md) implementou o classificador e, com os dados públicos atuais, retornou `insufficient_data` para Pulse e Arquivo (coorte D7 `n=0`); nenhum rótulo foi fabricado. |
| R1.5 — Técnicas e ferramentas | Auditar os fluxos de edição, análise temporal e descoberta descritos em [GCI-010](research/gci-010-techniques-and-outliers.md). Antes de escalar, provar timeline reversível, análise temporal contínua com áudio perceptual, licença/custo/versão e biblioteca versionada de recipes. Prompt ou título de vídeo não conta como evidência de cobertura. Em GCI-011, o formato aberto de timeline e a pipeline sintética foram testados; CapCut nativo foi apenas detectado e mídia real licenciada segue pendente — ver [timeline](research/gci-011-timeline.md) e [evidência audiovisual](research/gci-011-video-evidence.md). |
| R2 — Revisão multimodal | Anotar, para cada linha, ao menos um caso forte, um mediano e um fraco. Fixar tolerância temporal e custo aceitável antes da execução; comparar amostragem leve com revisão humana densa. A [primeira ficha](research/gci-011-narrative-packaging.md) organiza a evidência atual sem classificar os dois casos nem pontuar dimensões não observadas. |
| R3 — Calibração | Repetir a leitura com revisor independente. Comparar score com referência simples de mediana, testar sensibilidade e registrar hipóteses por linha, incluindo as refutadas. |
| R4 — Decisão editorial | Síntese revisada com aplicações originais, lacunas científicas e direitos de mídia. Separar decisão de pesquisa de eventual autorização para um piloto de produção. |

## Critérios de homologação

- **Pacote documental:** links, formatos e esquema válidos; artefatos permitidos; ao menos um caso sintético reproduzível com revisão independente. Publicar o pacote não homologa o método.
- **Método por linha editorial:** amostra acima dos mínimos da [metodologia](research-methodology.md), controles presentes, fórmulas reproduzíveis e ausência de anomalia material pendente. Para pelo menos nove casos na validação conjunta das três linhas, use dupla anotação e relate o denominador. Meta inicial pré-declarada: concordância de pelo menos 80% nas categorias principais de roteiro e packaging, e pelo menos 90% dos marcos narrativos auditados dentro de ±1 s; detalhe discordâncias e custo em minutos de revisão por minuto de mídia. Sem atingir uma meta, revise e repita apenas o lote afetado. Não use a mesma amostra para ajustar a régua e atestar sua validação.
- **Aceite:** terceiro capaz de refazer cálculos e rastrear afirmações, com síntese revisada e aprovação registrada por linha. Qualquer piloto de produção depende de decisão própria e de direitos e fontes conferidos.
