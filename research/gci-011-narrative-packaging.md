# GCI-011-D — Primeira ficha de engenharia narrativa e packaging

**17/12/2026 UTC · Ficha de evidência, sem roteiro ou ativo copiado.** Fontes: [Pulse of Science](gci-009-pulse-of-science.md), [Arquivo Jurássico](gci-009-arquivo-jurassico.md), [fluxo GCI-009](gci-009-youtube-flow.md), [run Outlier](gci-011-outlier-run.md), [evidência sintética](gci-011-video-evidence.md), [timeline](gci-011-timeline.md) e [estratégia narrativa v0.1](../narrative-strategy-v0.1.md). Nenhum dos dois vídeos foi classificado como outlier nesta rodada: o MVP retornou `insufficient_data` para ambos.

## Leitura comparada, com limites explícitos

| Dimensão | Pulse of Science | Arquivo Jurássico | Estado da evidência |
|---|---|---|---|
| Título observado | Pergunta com sujeito, duração extrema e meio: sobreviver 159 dias num bote a remos. Título original em ES; a interface o exibiu em PT. | Afirmação de novidade científica e intensificação: novos estudos, T. rex “mais assustador”. Título público em PT; variedade falada não confirmada. | Observado na página/oEmbed. Título localizado não é idioma original. |
| Promessa inferível | Sobrevivência prolongada e isolada, sustentada por prova de travessia. | Revisão da imagem tradicional do T. rex por uma descoberta/medida. | Hipótese editorial; nenhuma retenção medida. |
| Abertura amostrada | Barco no oceano, remador e ano sobreposto; depois cabine vista da proa e escotilha iluminada. | Mata/água com tronco; depois grupo de animais ao entardecer. | 15 quadros em 5 janelas por vídeo (GCI-009), sem mapa integral de cortes. |
| Meio/prova amostrada | Cabine e rotina a bordo; ao fim, mapa de rota e praia com ondas. | Comparação de massa em silhueta seguida de close de olho; nos capítulos, volta ao tema e descoberta escalonada. | Mudanças só delimitam intervalos entre amostras; áudio não escutado. |
| Som | Contador de bytes decodificados cresceu nas janelas. | Idem, excluídos anúncios. | Telemetria apenas; voz, trilha, efeitos e pausas pendentes. |
| Thumbnail | Recurso público verificado; versão atual não foi codificada nesta ficha. | Recurso público verificado; versão atual não foi codificada nesta ficha. | Não atribuir crescimento a uma versão vista depois do fato. |
| Tração relativa | `insufficient_data`, coorte D7 `n=0`. | `insufficient_data`, coorte D7 `n=0`. | Sem mediana, multiplicador, score ou controle classificado. |

**Leitura editorial provisória:** Pulse organiza a promessa em torno de um caso extremo acompanhável — barco, cabine, rotina e chegada — enquanto Arquivo combina reconstituição, escala comparável e detalhe anatômico. São descrições dos trechos efetivamente amostrados, não padrões causais. Título, tema, canal, idade do vídeo e seleção de amostras permanecem confundidos.

## Rubrica aplicada sem fabricar nota

| Dimensão (0–2) | Pulse | Arquivo | Razão |
|---|---:|---:|---|
| Promessa e congruência do pacote | 1 | 1 | Pergunta/tema claros, mas thumbnail e payoff integral não foram auditados. |
| Clareza do mecanismo | indeterminado | indeterminado | Sem escuta e sem cobertura integral, não se julga explicação. |
| Causalidade e fontes | indeterminado | indeterminado | Marcos de capítulos/cues não substituem prova falada nem revisão científica. |
| Pagamento da pergunta | 1 | 1 | Trechos finais amostrados são compatíveis com entrega, sem verificar resolução completa. |
| Legibilidade visual | 1 | 1 | Quadros legíveis nas janelas; ritmo/motion contínuo não medido em mídia real. |
| Voz, som e localização | indeterminado | indeterminado | Áudio perceptual e variedade falada pendentes. |

Requisitos separados, sem compensação por soma: direitos das imagens citadas, identificação de reconstrução, fidelidade científica e disclosure quando exigido. Nenhuma nota total é calculada porque dimensões obrigatórias estão indeterminadas.

## Hipóteses para o primeiro teste original

1. **Caso acompanhável:** abrir com a evidência observável e uma pergunta falsificável melhora a explicação espontânea do mecanismo em comparação com exposição direta. Refutação: revisores lembram o caso, mas não distinguem mecanismo, rival e limite.
2. **Prova por escala:** um diagrama de comparação seguido de detalhe visual torna a revisão de uma imagem mental mais legível que só reconstituição. Refutação: compreensão não melhora ou a reconstrução é tomada como registro factual.
3. **Ritmo por beats verificáveis:** cortes/motion e fronteiras de áudio alinhados a pergunta, rival, teste e payoff ficam mais claros quando cada beat tem função única. A fixture B prova apenas o encanamento sintético; a hipótese só vale em mídia licenciada com ground truth humano.

## Desenho mínimo do próximo ensaio (não iniciado)

- **Pauta original única:** “Como distinguir reconhecimento de um rosto de uma reação genérica a uma pessoa?”, com fontes primárias e limites de espécie/contexto.
- **Três embalagens textuais separadas do conteúdo:** pergunta sobre a máscara perigosa; contraste entre memória individual e alerta social; consequência do alerta para o grupo. Não reutilizar título, thumb, roteiro ou ativos das referências.
- **Ensaio de 60–90 s em beats:** evidência observável → explicações rivais → teste → resultado e limite. Timeline aberta da frente C guarda cena, PTS, fonte/licença, legenda e áudio; a análise B só é aplicada a mídia própria/licenciada.
- **Comparadores:** mesma pauta e duração; variar uma dimensão por vez (abertura, meio visual ou faixa de idioma). EN prioritário como hipótese, PT/ES como comparadores e DE exploratório; roteiro de trabalho em PT com revisão nativa e voz aprovada por inteligibilidade/prosódia.
- **Métricas pré-registradas:** compreensão espontânea, distinção fato/hipótese, naturalidade, congruência promessa–entrega, custo incremental, horas humanas e erros factuais. Sem métrica de retenção pública, não prometer efeito sobre watch time.
- **Gate para ficha seguinte:** coortes D7/D30/D90 pareadas com idioma falado confirmado e controles medianos/fracos; escuta perceptual autorizada; thumbnail codificada com versão/data; custo e horas medidos. Se qualquer item faltar, a ficha permanece exploratória.

**Estado:** ficha implementada como documento de evidência; hipóteses **não validadas**. Nenhuma produção, upload ou teste com público iniciado.
