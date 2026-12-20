# Estúdio Visual — o plano completo, em linguagem simples

**Para quem lê:** conselho e William. **Data:** 19/12/2026 · **Estado:** só planejamento — **nada do Estúdio foi construído ainda**. Este documento pede decisões; ele não aprova gasto nenhum.

> **A ideia em uma frase:** uma bancada de trabalho na web onde o William escolhe o tema do próximo vídeo com evidência, aprova título e imagem de capa, acompanha o roteiro cena a cena e exporta o pacote pronto para publicar — e onde o sistema aprende com cada escolha dele para a próxima sugestão.

---

## 1. Contexto: por que este plano existe

O William está lançando um canal de documentários narrados em português e inglês — natureza, geografia e ciência contados com imagens em estilo de pintura a óleo, sem apresentador na tela. O nome escolhido é **Canvas Wild** (`@canvaswild`, verificado livre no YouTube em 19/12/2026; o canal **ainda não foi registrado**).

O primeiro episódio já existe como texto: **"The Painting That Got the T. rex Wrong"** — um fóssil real (um dente de T. rex cravado no nariz de um dinossauro herbívoro) confrontado com a pintura clássica que todo mundo conhece. O roteiro foi escrito, revisado e guardado no repositório do projeto, mas voz, imagens e publicação ainda não aconteceram.

Para produzir isso toda semana sem se perder, hoje o trabalho está espalhado: ideias em anotações, pesquisas em arquivos soltos, decisões só na cabeça do William. O Estúdio Visual é a tentativa de juntar tudo num lugar só, com ordem: **primeiro a evidência, depois a criação, por último a publicação — sempre com o William aprovando cada passo.**

## 2. O problema que o Estúdio resolve

1. **Escolher tema no escuro.** Sem pesquisa organizada, pauta boa e pauta furada parecem iguais. É preciso ver, com números, o que já funcionou em canais parecidos — em inglês e em português.
2. **Decisões sem memória.** Por que este título e não outro? Por que esta capa? Em seis meses, ninguém lembra o motivo — e o canal repete erro que já cometeu.
3. **Produção artesanal e repetitiva.** Montar capítulos, buscar imagem licenciada cena a cena, gerar a narração em dois idiomas: tudo manual, toda semana, do zero.

O Estúdio não automatiza a criação nem publica nada sozinho. Ele **organiza a evidência, prepara as opções e registra as decisões** — o William continua sendo quem decide.

## 3. Decisões já tomadas (não precisam ser rediscutidas)

| Decisão | Valor | Quando |
|---|---|---|
| Nome do canal | **Canvas Wild** (`@canvaswild` livre verificado; registro pendente) | 19/12/2026 |
| Endereço do Estúdio | **`studio.williamgama.com`** (confirmado; subdomínio nasce na Fase 1) | 19/12/2026 |
| Idioma oficial do canal | **Inglês** (sede nos EUA) | 19/12/2026 |
| Papel do português | PT-BR **valida internamente primeiro** (aprovação do William) e entra como **faixa de áudio do mesmo vídeo** | 19/12/2026 |
| Demais idiomas | Geram áudio/export **do mesmo vídeo**, sem esperar o episódio "performar" | 19/12/2026 |
| Interesse no tema | É fator de **desempate** entre temas empatados em desempenho — nunca substitui evidência | 19/12/2026 |
| Thumbs (capas) | Referência do segmento ensina o *formato*; a capa segue a **identidade própria** do canal | 19/12/2026 |
| Autenticidade | Inspirar em temas, **nunca copiar**; formato e texto próprios sempre | Diretriz permanente |
| Custo | **Zero** enquanto durar o plano gratuito; qualquer gasto futuro exige aprovação explícita | Diretriz permanente |
| Quem decide | O William aprova pauta, título, capa, roteiro, áudio e produto — o sistema sugere explicando | Diretriz permanente |

**O que já foi construído e está funcionando** (para o conselho saber o ponto de partida):

- As ferramentas de pesquisa de vídeos que estão "acima da média" do próprio canal (a chamada inteligência de outliers), incluindo a regra **views por inscrito** com travas de qualidade — mergeado (PR #6).
- O **radar de capas** do segmento: busca vídeos de um tema, monta a grade de miniaturas e aponta padrões de título — mergeado (PR #8).
- A **skill de especialista em YouTube** (conhecimento atualizado sobre título, capa, retenção, comentários e política da plataforma) — publicada no repositório (PR #7).
- A **estrutura de organização no Notion** do Canvas Wild (página do canal, episódios, embasamento por decisão) — criada na ferramenta, sem canal registrado no YouTube.
- O **roteiro do EP-001** completo e revisado, com capítulos e fontes.

**O que está parado aguardando decisão:** a rota de voz automática (gerar a narração por computador). Ela foi construída, passou por três rodadas de revisão técnica e está **congelada** até o William decidir o futuro dela. Enquanto isso, a narração pode ser gerada manualmente (serviço gratuito do Google) e anexada no Estúdio quando ele existir.

## 4. O que cada módulo faz — e como o William usa

### 4.1 Tema do episódio ("sobre o que vai ser o vídeo?")
- **O que faz:** a cada semana, o sistema procura vídeos recentes de canais parecidos (natureza, ciência, história — em inglês e português) que performaram muito acima da média do próprio canal, e monta uma lista curta de temas candidatos com a evidência ao lado (quantos viram, quão rápido, quantos comentários).
- **Como o William usa:** abre a lista, lê o resumo de cada tema (por que entrou na lista, em uma frase) e marca "quero este" ou "não quero". O sistema nunca escolhe sozinho.
- **O que ele recebe:** uma pauta aprovada, com a evidência guardada para consulta futura.

### 4.2 Título
- **O que faz:** a partir do título-base que o William escrever, o sistema prepara 2–3 variações seguindo padrões que já funcionaram no segmento (ex.: declaração de revelação, número + pergunta), e confere se cada variação promete exatamente o que o vídeo entrega.
- **Como o William usa:** compara as variações lado a lado, edita se quiser e aprova uma. Depois da publicação, o próprio YouTube pode testar as variações e o resultado volta para a biblioteca de padrões.
- **O que ele recebe:** título final aprovado + registro do porquê.

### 4.3 Capa (thumbnail)
- **O que faz:** mostra, sob demanda, uma grade ("contact sheet") com as capas de vídeos fortes do mesmo segmento — para estudar *formato* (composição, objeto grande, contraste, sensação de movimento pausado). A capa do Canvas Wild é produzida no **padrão visual próprio** do canal, nunca copiando a estética de outro canal.
- **Como o William usa:** pede "ver capas de vídeos de dinossauros", estuda a grade, escolhe a direção da arte do episódio e aprova a versão final entre as variações produzidas.
- **O que ele recebe:** a capa aprovada + o motivo registrado.

### 4.4 Roteiro cena a cena
- **O que faz:** transforma o texto em uma lista de cenas, cada uma com tempo de início/fim, fala narrada e o que a imagem deve mostrar. Marca o que é **fato** (com fonte), **interpretação** e **reconstrução artística** — o padrão que o EP-001 já usa.
- **Como o William usa:** lê cena a cena, aprova ou pede ajuste no texto de cada uma. Cenas sem fonte aparecem marcadas como hipótese, para não passar como fato.
- **O que ele recebe:** roteiro aprovado, com duração estimada calculada sobre a narração real.

### 4.5 Imagens das cenas (banco de imagem ou imagem gerada)
- **O que faz:** para cada cena, oferece dois caminhos: imagem de banco gratuito **com licença comercial verificada** (autor e licença ficam registrados), ou um **prompt pronto** para gerar imagem em estilo de pintura a óleo com as restrições da cena (ex.: anatomia correta do animal). Toda imagem gerada entra rotulada como reconstrução quando aparecer como cena factual.
- **Como o William usa:** escolhe o caminho por cena, vê a imagem proposta e aprova ou troca.
- **O que ele recebe:** pasta de assets do episódio, tudo com licença anotada — nada de imagem "pegada da internet" sem direito.

### 4.6 Movimentos de câmera (motions) sem texto
- **O que faz:** biblioteca de movimentos reutilizáveis (aproximação lenta, parallax de pintura, revelação em camadas) **sem nenhum texto dentro do vídeo** — assim o mesmo movimento serve para a versão em inglês e em português, e só a legenda/áudio muda.
- **Como o William usa:** escolhe o movimento de abertura e dos momentos-chave; o resto reaproveita os padrões aprovados.
- **O que ele recebe:** movimentos consistentes de episódio para episódio, que viram a "assinatura" visual do canal.

### 4.7 Narração em áudio (inglês oficial + português)
- **O que faz:** recebe a voz gerada (por computador ou gravada), confere duração contra os timestamps do roteiro e prepara o mix final por idioma. O **inglês é a faixa oficial**; o **português passa antes pela aprovação interna do William** e entra como faixa do mesmo vídeo. Os demais idiomas do pacote são gerados junto, sem esperar saber se o episódio "deu certo".
- **Como o William usa:** ouve a prévia de cada idioma, aprova ou pede regeneração (trecho a trecho, não o episódio inteiro).
- **O que ele recebe:** faixas de áudio prontas para subir junto com o vídeo.

### 4.8 Preferências que viram aprendizado
- **O que faz:** guarda cada decisão do William (aprovou/rejeitou este título, esta capa, este formato) com o motivo, quando houver. Uma vez por semana, resume: "você tem aprovado títulos-pergunta com número; rejeitado listas de curiosidades" — sempre citando os episódios que sustentam a afirmação.
- **Como o William usa:** confere o resumo, corrige se estiver errado ("não é bem assim") — a correção vale mais que qualquer inferência. Sugestões futuras vêm com a explicação ("sugiro isto porque você aprovou X no EP-001").
- **O que ele recebe:** um assistente que melhora a cada episódio, sem caixa-preta: dá para ver e apagar qualquer preferência registrada.

### 4.9 Pacote final de produção (export)
- **O que faz:** junta tudo que foi aprovado num pacote único e revisável: vídeo ou projeto editável, capítulos iguais no vídeo e na descrição, título e capa finais (+ variações de teste), faixas de áudio por idioma, lista de assets com licenças e checklist de publicação.
- **Como o William usa:** confere o pacote numa tela só e publica manualmente no YouTube quando estiver pronto. O Estúdio nunca publica sozinho.
- **O que ele recebe:** zero retrabalho de montar a publicação do zero.

### 4.10 Funil comercial: do vídeo ao produto (receita própria além do AdSense do YouTube)

Desenho aprovado como conceito pelo William (19/12/2026): o vídeo/short não é o fim — é a porta de entrada de um funil onde o episódio vira quiz, o quiz entrega o livro de colorir, o e-mail captura o interessado e a oferta paga vem depois, com o produto certo para cada público (família/pais, professores).

**O funil, passo a passo:**

1. **Vídeo (YouTube, EN oficial + PT-BR faixa)** — fim do vídeo, descrição e comentário fixado chamam para a página do episódio no Estúdio (`studio.williamgama.com/episodio/...`), nunca para "clicar em anúncio".
2. **Quiz dinâmico do episódio** — página com perguntas tiradas dos fatos do roteiro (ele mesmo gera as perguntas das cenas aprovadas), resultado imediato com o fato explicado por trás de cada resposta.
3. **Recompensa = livro de colorir** — quem completa (ou acerta o mínimo definido) baixa amostra gratuita do "Colorir o episódio" (páginas-traço + fato/fonte). A recompensa é o produto, nunca clique em anúncio.
4. **Captura de e-mail** — a entrega do PDF pede o e-mail (consentimento claro, finalidade declarada, descadastro em 1 clique). Plataforma de e-mail gratuita até o limite abaixo.
5. **Slides/páginas com anúncios próprios e de rede** — a página do episódio e os slides do quiz exibem (a) anúncios AdSense do site próprio, quando/quiser aprovado, em posições passivas; (b) espaços dos produtos próprios. Anúncio nunca é condição da recompensa.
6. **Upsell pago (só com sinal medido)** — pacote completo de colorir do episódio; depois, conforme o público que aparecer: worksheets/atlas para professores (loja própria ou marketplace) e, por último, assinatura para professores (pacotes + quiz de sala), quando houver demanda comprovada desse comprador.

**Evidência de preço/demanda do segmento (observada em 19/12/2026; nenhum número de conversão inventado):**

| Produto do segmento | Preço observado | Sinal observado |
|---|---|---|
| Livros de colorir de dinossauros (Amazon, impressos) | US$ 7,99–9,37 | Prateleira ativa, lançamentos em 2026 — categoria viva e disputada |
| Worksheets de professor (Teachers Pay Teachers) | US$ 2,59 avulso; pacotes US$ 7,39–8,99 | Produto conferido: 56 avaliações (4,95/5), resenhas recentes (out/2026) |
| Pôsteres educativos imprimíveis (Etsy) | US$ 2,99–9,88 por conjunto | Oferta abundante/barata — atlas/pôster solo é commodity (por isso atlas vira bônus, não produto) |
| Quiz interativo para professores | US$ 3–25/mês por professor (planos públicos de plataforma) | Quem paga é a *ferramenta de assinatura em sala*, não o PDF de quiz |

Relatórios comerciais de "tamanho de mercado" de colorir divergem por ordens de magnitude entre consultorias (de ~US$ 215 milhões a >US$ 13 bilhões para 2025) — **não são usados** para decidir nada neste plano.

**Requisitos e taxas das plataformas (fontes oficiais/públicas, acessadas em 19/12/2026):**

| Frente | Requisito/taxa verificada | Fonte |
|---|---|---|
| **AdSense no site próprio** | Ser maior de 18 anos; site próprio com acesso ao HTML; conteúdo **original, de qualidade e que atraia audiência**; conformidade com as políticas do programa. A página oficial **não declara mínimo de tráfego** — a aprovação é revisão do site (conteúdo pronto antes de aplicar). | Google AdSense Help, *Eligibility requirements* (answer/9724) |
| **Afiliados Amazon (US)** | Aplicação aprovada na prática com **≥3 vendas qualificantes em 180 dias** (conta encerrada sem isso); divulgação obrigatória do vínculo nos links | Amazon Associates, regras oficiais de participação |
| **Loja própria (Gumroad)** | **10% + US$ 0,50** por venda direta (30% se a compra vier do marketplace interno); sem mensalidade | Página de pricing do Gumroad |
| **Marketplace de professores (TpT)** | Vendedor Basic: **55%** da venda + US$ 0,30/transação, taxa única de US$ 29; Exclusive: 77,5% com anuidade — só vale a pena com volume/alinhamento curricular | Help oficial do Teachers Pay Teachers |
| **E-mail (Kit, ex-ConvertKit)** | Plano **Free: US$ 0 até 10.000 assinantes confirmados**, com formulários e páginas de captura ilimitados | Help oficial do Kit |

**Regras do funil (para nunca virar problema de plataforma):**

- Recompensa do quiz é o produto (colorir), **jamais** clique em anúncio — incentivar clique viola as políticas de anúncios e derruba a conta.
- Todo parceiro pago identificado como tal (divulgação de afiliado), e-mail só com consentimento e finalidade clara (LGPD), sem compra/lista de terceiros.
- Medição própria do funil (clique vídeo→página, conclusão do quiz, opt-in, compra) com metas definidas **depois** da linha de base do EP-001 — nenhum benchmark de mercado é usado como meta.

**Piloto comercial (sequência mínima, custo zero):**

1. Lançar EP-001 com página do episódio + quiz simples (perguntas do roteiro aprovado) + amostra do colorir por e-mail (Kit free).
2. Medir o funil por 28 dias (comparável ao período de medição recomendado para faixas de áudio) e só então decidir preço do pacote completo (faixa de teste US$ 4,99–6,99, dentro dos preços observados) e a frente de professor (worksheet avulso via marketplace ou assinatura própria).
3. AdSense no site próprio entra quando o site estiver pronto para a revisão (conteúdo original publicado, navegação e páginas institucionais) — não é pré-condição do funil: os espaços de produto próprio funcionam antes.

**Como o William usa:** aprova o desenho, o preço de teste e cada oferta antes de ela ir ao ar; vê o funil medido por etapa. **O que ele recebe:** uma segunda receita (produtos próprios + anúncios no site próprio) construída sobre a audiência do episódio — validada por sinal real antes de escalar, em vez de depender só do AdSense do YouTube.


## 5. Um episódio, ponta a ponta (usando o EP-001 como exemplo)

1. **Ideia entra na fila** — o sistema sugere temas com evidência; o William aprova "o fóssil contra a pintura clássica".
2. **Título** — três variações; ele aprova a final.
3. **Capa** — ele escolhe a direção pela grade do segmento; a arte é produzida no padrão Canvas Wild; ele aprova.
4. **Roteiro** — cenas com timestamps; fatos com fonte (o paper de 2026 sobre o espécime MOR 1627); ele aprova cena a cena.
5. **Imagens** — pintura hero produzida para a cena de abertura; B-roll licenciado nas transições; tudo rotulado.
6. **Movimentos** — aproximação em 3 tempos sobre a pintura de abertura (assinatura do canal, sem texto).
7. **Áudio** — narração em inglês gerada e aprovada; português validado internamente e anexado como faixa.
8. **Export** — pacote conferido numa tela; publicação manual no YouTube.
9. **Depois de publicar** — o sistema acompanha views, velocidade, comentários e retenção; o que funcionou vira preferência registrada (§4.8) e alimenta a próxima pauta.

## 6. Arquitetura em linguagem simples

```
studio.williamgama.com   (a tela que o William abre no navegador)
        │
   Cloudflare (servidor gratuito)   guarda telas, dados e arquivos
        │
   Ferramentas que já existem   pesquisa de outliers, radar de capas,
                                 skill de especialista, roteiro do EP-001
```

- **Onde roda:** nos servidores gratuitos da Cloudflare (Pages para as telas, Workers para as operações, um banco simples D1 para os registros, R2 para arquivos maiores como imagens e áudios, e um relógio semanal agendado para a pesquisa). Nenhuma conta paga é necessária para começar.
- **Segurança:** senhas e chaves ficam só no servidor, nunca em tela nem em código. O acesso ao Estúdio é restrito ao William (e a quem ele autorizar).
- **Portabilidade:** cada peça foi desenhada para poder sair da Cloudflare no futuro sem perder os dados — o formato dos registros é nosso, documentado, não preso a um fornecedor.
- **Limite honesto do gratuito:** o plano gratuito tem tetos de uso. O desenho monitora esses tetos e, se um limite chegar, mostra "dado indisponível no momento" em vez de inventar número. Passar para plano pago é decisão explícita — nunca automática.

## 7. Fases — cada uma termina com algo visível para usar

| Fase | O que o William consegue ver/usar ao final | Precisa de |
|---|---|---|
| **0. Plano (agora)** | Este documento no repositório, para o conselho revisar | Nada |
| **1. Esqueleto** | Abrir `studio.williamgama.com`, ver "Canvas Wild" e o EP-001 já importado (roteiro atual), aprovar/rejeitar decisões numa primeira tela | Confirmação do domínio ✔ (feita) |
| **2. Pesquisa de temas** | Lista semanal de temas candidatos (inglês + português) com evidência ao lado, para ele escolher a pauta | Fase 1 |
| **3. Títulos e capas** | Variações de título geradas dos padrões do segmento + grade de capas sob demanda + registro das escolhas | Fase 1 (pode andar junto com a Fase 2) |
| **4. Roteiro e cenas** | Roteiro cena a cena com tempos, imagens licenciadas ou prompts por cena, movimentos sem texto aplicáveis | Fase 1 (pode andar junto com 2–3) |
| **5. Áudio** | Prévia da narração em inglês e português com os tempos do roteiro; aprovação por trecho; export multilíngue do mesmo vídeo | Decisão sobre a rota de voz (hoje congelada) — sem ela, entra upload manual |
| **6. Aprendizado** | Painel "o que você tem preferido" com citações às suas decisões + sugestões explicadas | Decisões registradas das Fases 2–4 |
| **7. Idiomas e produto** | Episódio completo publicado com faixas por idioma e o primeiro produto digital medido (cliques/interesse antes de produzir em escala) | Fases 5–6 |

Nenhuma fase começa sem a anterior entregar algo que o William tenha visto e aprovado.

## 8. Custos — hoje e no futuro

- **Hoje: zero.** Toda a infraestrutura prevista cabe na camada gratuita da Cloudflare, e as ferramentas de pesquisa já construídas rodam sem serviço pago.
- **O custo real do projeto são as horas** de pesquisa, aprovação e produção do William — o Estúdio existe justamente para reduzir esse custo a cada episódio.
- **O que poderia gerar custo no futuro** (sempre com aprovação explícita, nunca automático): passar de cota gratuita da Cloudflare; geração de imagem/voz em serviço pago; domínio e e-mail próprios. Cada item entra no plano como decisão separada, com preço antes de qualquer compromisso.
- **Requisitos da plataforma que afetam o desenho:** para subir faixas de áudio em outros idiomas, o canal precisa ter o recurso avançado liberado no YouTube (verificação do canal) — conferir isso antes de produzir o primeiro lote multilíngue. Fonte: ajuda oficial do YouTube, *Add Multi-language features* (19/12/2026).

## 9. Riscos e limites (para o conselho pesar)

1. **Plano gratuito muda.** Tetos e recursos da Cloudflare podem mudar sem aviso; o desenho degrada com avisos claros em vez de quebrar em silêncio.
2. **Regras da plataforma apertam.** O YouTube pune conteúdo "inautêntico" (feito em série, com cara de molde, sem autoria). O desenho combate isso por construção: cada episódio tem pergunta, roteiro e arte próprios; referência externa serve de estudo, nunca de molde.
3. **Direitos de imagem e fontes.** Banco gratuito nem sempre é comercial; imagem gerada pode errar anatomia. Por isso toda cena carrega licença ou prompt registrado e revisão humana antes do export.
4. **Métricas de terceiros têm limite legal.** Rankings e escores derivados de dados públicos de outros canais seguem o portão de conformidade já definido no projeto Audience Intelligence — o Estúdio mostra o que a regra permite, com `n` e motivo quando o dado não existe.
5. **A voz automática está pendente.** A rota de narração está congelada aguardando decisão (custo/garantia do tier gratuito não comprovados). O plano não depende dela: a Fase 5 funciona com upload manual até haver decisão.
6. **Aprendizado errado é possível.** Preferência inferida de poucas decisões pode virar viés. Por isso §4.8 é transparente, editável e corrigível pelo William — e sugestão nunca vira decisão automática.

## 10. Perguntas para o conselho decidir

1. **Fase 1 agora?** Criar o subdomínio `studio.williamgama.com` e o esqueleto (telas + registro de decisões + importação do EP-001) pode começar?
2. **Ordem das frentes:** pesquisa de temas (Fase 2) ou títulos/capas (Fase 3) primeiro, se só uma puder andar por vez?
3. **Voz automática:** retomamos a rota congelada (exige comprovar o tier gratuito e ligar as flags), seguimos com geração manual definitiva, ou encerramos a rota?
4. **Produto digital:** aprova o piloto **"Colorir o episódio" (PDF)** com atlas como bônus de 1 página e teste de preço US$ 4,99–6,99 (§4.10, com evidência datada), ou prefere outra frente (worksheets de professor / quiz-ferramenta)?
5. **Registro do canal:** quando registrar o `@canvaswild` no YouTube (nome verificado livre em 19/12/2026 — disponibilidade não é garantida para sempre)?
