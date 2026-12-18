# GCI-010 — Técnicas de referência, ferramentas e auditoria do Outliers

**17/12/2026 UTC · Proposta auditada, sem instalação, gasto ou produção.** Este lote complementa [GCI-009](gci-009-youtube-flow.md) e não substitui suas provas públicas. Os timestamps dos dois vídeos abaixo vêm da síntese fornecida pelo gestor a partir de transcrições já recuperadas via vidIQ; não arquivamos transcrição integral nem afirmamos ter assistido integralmente às demonstrações. Conferimos apenas, por oEmbed público, o título e o canal devolvidos para os IDs. Técnica relatada em vídeo é hipótese de fluxo, não evidência de qualidade, custo ou cobertura.

## 1. Vídeo 1 — edição assistida, timeline e biblioteca

[Vídeo de referência](https://youtu.be/ItcpRJlg3KI) — “GPT Astra 6.3 agora edita vídeo inteiro no CAPCUT…” (título devolvido pelo oEmbed).

| Tempo relatado | Técnica candidata | Como falsificar antes de adotar |
|---:|---|---|
| 03:50 | Transcrição e decupagem em cenas antes da montagem. | Confrontar IDs de cena, início/fim e fala com revisão humana em mídia autorizada. ASR sem escuta não valida imagem, gesto, música ou intenção. |
| 05:27 | Timeline editável no CapCut referenciando a mídia original. | Abrir cópia do projeto após mover/duplicar a pasta, trocar um take, desfazer/refazer e exportar; conferir hashes, relinks e ausência de flatten obrigatório. Versão, plataforma e plano precisam ser registrados. |
| 07:03 | Correções humanas comparadas por diff nas regras. | Guardar diff, motivo, aprovador e versão anterior; repetir o lote afetado e medir erro/retrabalho antes/depois. Correção sem rollback testado não é recipe homologada. |
| 09:59 | Análise temporal de motion. | Exigir grade de amostragem, fps/janelas, cortes candidatos, movimento e falhas. “Frame a frame” num prompt não prova que todos os frames foram processados. |
| 11:03 | Renderização por trechos. | Comparar render segmentado e integral por PTS, seams, áudio e tempo total; alterações em um trecho não podem quebrar junções nem esconder a timeline-fonte. |
| 12:21 | Biblioteca reutilizável de padrões. | Cada item precisa de ID, inputs/outputs, dependências, licença, versão, exemplo sintético/autorizado e teste. Biblioteca sem proveniência vira acúmulo de prompts. |
| 13:11 | Character sheets para continuidade. | Testar identidade, figurino, pose, escala e expressão em planos novos; consentimento/direitos de referência e semelhança devem ser verificados por item. |

**CapCut:** a página oficial consultada em 17/12/2026 mostra camada gratuita básica e planos pagos; a ajuda oficial diz que elementos/ajustes Pro, como certos recursos premium, 4K/60fps ou remoção de marca d’água, podem exigir assinatura. Portanto, “usar CapCut” não significa fluxo integralmente gratuito. A reversibilidade de projeto — não só o export final — é o gate. Planos, trials e recursos variam por conta, região e plataforma.

## 2. Vídeo 2 — referência, reprodução e linguagem

[Vídeo de referência](https://youtu.be/XAy4qR8msG0) — “ANTIGRAVITY agora cria MOTIONS melhores que CLAUDE (GRÁTIS)” (título devolvido pelo oEmbed).

| Tempo relatado | Técnica candidata | Como falsificar antes de adotar |
|---:|---|---|
| 02:26 | Análise estruturada de referências. | Separar observação, interpretação e inferência; registrar fonte, trecho, direitos e o que não deve ser copiado. Referência não concede licença de reutilização. |
| 03:48 | `/learn` e geração de skill a partir da referência. | O artefato só conta se virar `SKILL.md`/recipe versionado, com entradas, saídas, limites, testes e rollback. Não instalar skill externa por comando não auditado. |
| 04:37 | Teste de reprodução com ativos autorizados. | Mesmo brief e constraints em tarefa inédita; comparar qualidade, tempo, custo, direitos e erros contra uma rota manual/controle. |
| 05:58 | Busca de mídia no Internet Archive. | O Archive declara não garantir o status de direitos das informações de item/coleção. Cada ativo exige cadeia própria: autor, fonte, licença exata, território, uso comercial/adaptação, sublicença e takedown. |
| 07:19 | Beats completos: tempo, duração, narração, cenário e movimento. | Usar schema de cena com PTS in/out, pergunta, fala, evidência visual, som, fonte/licença, recipe e QA. Beat sem fonte vira hipótese. |
| 09:40 | Amostras de voz. | Medir inteligibilidade, prosódia, pronúncia regional, sincronismo e fadiga; direitos/consentimento de voz e clonagem por licença. Não fixar loudness universal; medir o programa final. |
| 11:17 | Variações editoriais originais de hooks. | Manter fatos/promessa e variar abertura; revisão nativa cega deve recuperar mecanismo e limites. Semelhança textual/visual excessiva com a referência reprova a variação. |

**Antigravity e TopView não devem ser presumidos gratuitos de forma integral.** A documentação oficial do Antigravity consultada em 17/12/2026 descreve quota semanal no plano gratuito/Plus e quotas/overages maiores em planos pagos; a disponibilidade varia por modelo, capacidade e conta. Na página oficial do TopView, os planos úteis à automação são creditados e os modos “unlimited” declarados não se aplicam a API/MCP/automação. Versão, conta, região, créditos e termos comerciais devem ser lidos no momento do teste; este lote não instala nem consome nenhum deles.

## 3. Auditoria do creator-skills/Outliers

O planejamento Studio aprovado em 13/12/2026 autorizou **inspirar-se** na skill, sem dependência do Claude Code e sem iniciar código, instalação, integração, testes ou homologação. A licença MIT do repositório foi confirmada pelo endpoint de licença do GitHub na auditoria; isso não transfere direitos sobre vídeos, transcrições ou dados de terceiros. Código auditado: [`outlier_detector.py`](https://github.com/criscatalyst/creator-skills/blob/47dcc85cc1d8132b498ef1e451d270d95c06d6c5/skills/outliers/outlier_detector.py), blob `83336bda90180593b180af629dc84bd6d0c329c0`; e [`SKILL.md`](https://github.com/criscatalyst/creator-skills/blob/47dcc85cc1d8132b498ef1e451d270d95c06d6c5/skills/outliers/SKILL.md) no mesmo commit.

### O que o código faz

- Busca um termo de cada vez, uma página de até 50 resultados, ordenada por `viewCount`, com `relevanceLanguage=en`, `regionCode=US`, duração “medium” e filtro opcional por `publishedAfter`.
- Filtra título com escrita não latina, metadado de áudio/idioma não inglês quando presente, categoria de jogos e termos excluídos no título; mantém duração maior que 60 segundos, sem teto de 30 minutos.
- Para até 30 uploads recentes de cada canal (via playlist `UU...`), calcula a mediana das views **atuais** maiores que zero. Se não houver lista, falhar a chamada ou zerar a mediana, usa **1,0** como substituto e pode inflar o score.
- Calcula `views atuais / mediana atual`, ordena do maior para o menor e mantém os primeiros `limit` itens acima do corte. A transcrição opcional usa uma biblioteca externa não oficial, junta o texto sem preservar cues e trunca nos primeiros 8.000 caracteres.
- A skill de prompt resume a transcrição e gera três títulos ancorados no perfil do usuário. Não há análise de comentários, thumbnail, áudio, motion, retenção ou relevância comercial além de contadores e da URL da thumbnail no JSON.

### Não adotar como está

| Achado | Consequência |
|---|---|
| O vídeo focal não é excluído da mediana; candidatos e baseline têm idades e formatos mistos. Views são acumuladas até o instante da execução. | O multiplicador pode premiar idade, não desempenho relativo. Exigir snapshots pareados por idade do vídeo, baseline no mesmo formato/duração/idioma e exclusão explícita do focal. |
| Busca só em inglês/EUA, uma página, ordenada por views; “medium” não é a faixa 8–30 min do protocolo. | Viés de descoberta e de escala absoluta. Usar termos nativos equivalentes, várias superfícies/ordens registradas, dedup e denominadores completos; ordenar por data/relevância para descoberta, nunca por views na amostra decisória. |
| Título e metadados opcionais simulam idioma; `relevanceLanguage` não é filtro estrito. | Não classificar língua falada por título/string. Confirmar por escuta/transcrição legítima, com `misto`/`indeterminado`; PT-PT é variante linguística, não país. |
| Mediana ausente vira 1,0; falhas de busca viram lista vazia. | Score falso ou ausência silenciosa. Usar `null`, mínimo amostral, IQR/`n` e status de erro explícito, conforme a [metodologia de pesquisa](../research-methodology.md). |
| Transcrição perde timestamps, idioma, confidence e proveniência. | Não sustenta decupagem, hooks temporais nem análise audiovisual. Preservar cues somente de fonte legítima; transcrição integral fica fora do repositório público. |
| Nenhum controle mediano/fraco nem teste cego. | Surviving outliers não provam padrão. Selecionar controles pareados P40–P60 e ≤P25 na mesma coorte e comparar a mesma rubrica. |
| Estimativa de quota no código mistura buckets extintos. | Não usar a fórmula impressa nem “outra chave” ao estourar o limite. Orçar cada bucket separadamente em um único projeto por caso de uso. |

### Quota oficial atual — separar buckets

A página oficial de custos consultada em 17/12/2026 e o histórico de revisões registram:

- **`search.list`: bucket próprio, padrão de 100 chamadas/dia/projeto**, custo 1 por chamada/página. O histórico confirma a transição granular iniciada em **01/06/2026**.
- **Demais métodos: bucket combinado padrão de 10.000 unidades/dia/projeto**, com custos por método na tabela oficial (`videos.list=1` por chamada em lote, `playlistItems.list=1`, `comments.list=1`, `captions.list=50`, `captions.download=200`). O reset diário ocorre à meia-noite Pacific Time. O limite efetivo do projeto não foi lido nesta sessão; tratar 100/10.000 como padrão documentado, não como saldo disponível.
- `videos.batchGetStats` entrou em **03/06/2026** com bucket granular próprio de 10.000/dia, custo 1 — candidato futuro, não recurso do código auditado nem disponibilidade presumida do projeto.
- A fórmula impressa pelo Outliers (`termos×100 + termos + 200`, “/10.000”) não corresponde aos buckets atuais. Numa execução adaptada de um termo e uma página, o desenho é 1 chamada de busca no bucket de busca; no outro bucket, 1 `videos.list` de candidatos + 2 chamadas por canal distinto para a mediana atual (`playlistItems.list` + `videos.list`), salvo agrupamento e cache. Páginas extras somam 1 cada no bucket de busca. Não repartir chaves/projetos para multiplicar quota; as políticas vedam sharding para o mesmo caso de uso.
- **Retenção e métricas derivadas:** dados não autorizados só podem ser armazenados temporariamente, com limite de 30 dias para atualizar/remover nos termos aplicáveis; políticas adicionais para métricas derivadas/armazenamento estatístico exigem uso analítico auditado e permissão específica. Antes de calcular, reter ou exibir um outlier derivado de API, verificar elegibilidade/auditoria, finalidade, agregação entre donos distintos e política de exibição. “A API retornou” não é autorização suficiente.
- Mudança de contagem: desde **16/11/2026**, views públicas incluem co-views em TV; visualizações engajadas não incluem co-views. Snapshots antes/depois dessa data não são diretamente intercambiáveis sem declarar a quebra.

Exemplo de orçamento para uma rodada adaptada com **12 termos fixos** (por exemplo, EN/PT/ES × quatro temas): 12 chamadas no bucket de busca se cada termo tiver uma página; candidatos em lotes de até 50 somam `ceil(N/50)` chamadas `videos.list`; uma baseline por canal soma até 2 chamadas não-busca por canal distinto, se mantida uma chamada por canal. Sem candidatos, canais ou paginação reais, isso é fórmula de planejamento, não estimativa de consumo.

### Recipe adaptada proposta

1. Congelar protocolo, termos nativos, janela, duração/formato, idioma falado a confirmar, nichos e orçamento por bucket. Registrar superfície, configurações, ordem, posição e falhas.
2. Deduplicar vídeos/canais; guardar observações com UTC, fonte, precisão e idade do vídeo. Snapshots futuros em D30/D90/D180/D365 quando o vídeo amadurecer; nunca preencher idade passada com views atuais.
3. Baseline do próprio canal: excluir o focal, usar long-form comparável (mesmo idioma/formato/faixa de duração) e snapshots de idade equivalente quando disponíveis. Sem pareamento temporal, publicar apenas como exploratório, com `outlier_ratio=null` se o desenho não sustentar o multiplicador.
4. Incluir controles medianos/fracos pareados e revisão editorial cega. Somente depois observar thumbnail vigente, comentários agregados, transcrição legítima com cues, áudio e motion por rota autorizada.
5. Registrar relevância comercial separada de views: adequação ao anunciante, direitos, custo de produção/localização, originalidade e capacidade de série. Patrocínio sem contrato permanece zero no cenário-base.
6. Respeitar retenção/exibição da fonte e uma única conta de quota por projeto/caso de uso. Erro, ausência e `null` são resultados válidos; nunca trocar chave para contornar teto.

## 4. vidIQ Video Watch: capacidade distinta, sem invocação

A ajuda oficial do vidIQ MCP consultada em 17/12/2026 lista **Video Watch de longa duração a 25 créditos por vídeo** e ferramentas de pesquisa normalmente a 5 créditos, com saldo compartilhado entre web app e assistentes. O texto de fluxo usa “frame-by-frame”, mas a página não publica grade de amostragem, fps, cobertura temporal, modalidades por janela nem garantia de todos os frames; tratar como caixa-preta até um relatório demonstrar campos, intervalos e limitações. As transcrições dos dois vídeos de referência foram recuperadas pelo gestor no ChatGPT; nesta sessão do OpenCode, o conector vidIQ não estava exposto. Não confundir os três acessos: app do ChatGPT, MCP remoto configurável em outros clientes e execução efetiva autorizada. Nenhuma chamada foi feita.

Se um teste futuro for autorizado com orçamento, exigir de cada execução: modelo/ferramenta e versão, custo em créditos, IDs consultados, timestamps, campos de imagem/movimento/áudio/fala, cobertura, incertezas e erros. Comparar com rótulos humanos no mesmo recorte. Sem isso, Video Watch não substitui GCI-009 nem fecha o gate perceptual.

## 5. Reaproveitamento Studio e Visual Cloning

- **Studio (inventário já registrado):** brief/decupagem por cena, pesquisa com proveniência, YouTube como benchmark, ficha de áudio e QA sobre artefato real. O reaproveitamento seguro é o contrato intelectual — IDs estáveis de fonte/ativo/cena, intervalos, observação versus inferência, direitos, preview real e reteste do trecho afetado —, não presumir renderer, ASR ou publicação.
- **Visual Cloning:** reutilizar o padrão de manifesto versionado (proveniência, licença, hashes, política/versão de transformação), recibos e verificação com gates de falha. O núcleo atual é composição de imagem parada; timeline de vídeo, relink e render segmentado são adaptadores novos a testar, não capacidade existente de edição.
- **Selective Video Consumption:** manter índice barato primeiro (metadados, chapters, cues disponíveis) e aprofundar janelas que mudam a decisão. Cues, capítulos e quadros são trilhas separadas; nenhum substitui escuta/visualização.
- **Áudio:** separar voz, trilha, ambiência e efeitos quando a fonte permitir; quando houver só mix, declarar. Medir inteligibilidade/loudness do programa final em vez de adotar um alvo fixo herdado de tutorial.

## 6. Testes mínimos antes de escalar

| Teste | Desenho mínimo | Gate proposto |
|---|---|---|
| T0 — Direitos, versão e custo | Inventário de uma mídia sintética/própria e uma licenciada; registrar ferramenta, versão, conta/plano, licença, créditos/quota e export. | Sem item sem fonte/licença ou custo indeterminado. |
| T1 — Timeline reversível | Projeto de 30–90 s com clipes próprios/licenciados: instanciar, mover mídia, trocar um take, ajustar legenda/áudio, desfazer, exportar trecho e reabrir cópia. | Zero mídia não resolvida, hashes inalterados, edição localizada reproduzível e rollback por snapshot. Se só houver export achatado, registrar perda de reversibilidade. |
| T2 — Análise contínua + áudio perceptual | Mesmo recorte autorizado com gold labels humanos de cortes, movimento, fala, música/efeitos e OCR. Comparar amostragem leve, análise contínua disponível e revisão humana. | Cobertura, precisão/recall temporal, campos por modalidade, erros e tempo/custo reportados. Prompt sem log de amostragem reprova a alegação “todos os frames”. |
| T3 — Validação comparativa | Mesma pauta e restrições em duas ou três rotas, com ordem balanceada e revisores cegos aos rótulos quando possível. | Diferença útil, custo incremental, horas humanas e contraexemplos pré-registrados; inconclusivo é resultado aceitável. |
| T4 — Biblioteca de recipes | Transformar o vencedor em `SKILL.md` versionado: gatilho, entradas/saídas, dependências pinadas, fixtures, testes negativos, licença, owner e changelog. | Promoção só após T1–T3; rollback por versão anterior e remoção sem perda dos projetos já gerados. |

**Estado real:** nenhuma técnica nova foi instalada ou executada; nenhum crédito vidIQ, quota de API, CapCut, TopView ou Antigravity foi consumido. O próximo passo elegível é aprovar T0–T2 com mídia autorizada e orçamento explícito, ou manter o fluxo por etapas já validado em GCI-009.

## Fontes consultadas em 17/12/2026

- YouTube Data API: [custos e buckets de quota](https://developers.google.com/youtube/data/determine_quota_cost), [histórico de revisões](https://developers.google.com/youtube/data/revision_history), [políticas para desenvolvedores](https://developers.google.com/youtube/terms/developer-policies), [search.list](https://developers.google.com/youtube/data/reference/rest/v3/search/list) e [captions.download](https://developers.google.com/youtube/v3/docs/captions/download).
- vidIQ: [ajuda oficial do MCP e créditos](https://support.vidiq.com/en/articles/15082430-vidiq-mcp).
- Ferramentas: [CapCut — preços](https://www.capcut.com/pricing), [CapCut — exportação Pro](https://www.capcut.com/help/join-capcut-pro-for-exporting), [TopView — preços](https://www.topview.ai/pricing), [Google Antigravity — planos](https://antigravity.google/docs/plans) e [Internet Archive — direitos](https://help.archive.org/help/rights/).
- Referências: [vídeo 1](https://youtu.be/ItcpRJlg3KI), [vídeo 2](https://youtu.be/XAy4qR8msG0) e [Outliers no creator-skills](https://github.com/criscatalyst/creator-skills/tree/47dcc85cc1d8132b498ef1e451d270d95c06d6c5/skills/outliers).
