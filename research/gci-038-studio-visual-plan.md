# GCI-038 — Estúdio Visual: plano de arquitetura e fases

**Data:** 19/12/2026 · **Estado:** planejamento aprovado para desenho — **nada construído ainda**. Documento público para revisão do conselho. Custo zero em todas as fases (Cloudflare Free Tier, sem API paga).

## 0. Domínio (confirmado pelo William, 19/12/2026)

**Destino confirmado: `studio.williamgama.com`** ("studio" com i, grafia em inglês).

Verificação DNS que sustenta a escolha: `williamgama.com` existe no Cloudflare (`dexter`/`gabriella.ns.cloudflare.com`, IPs `104.21.16.1/.32.1`); a variante com "l" (`williamgalva.com`) não tem registros; o subdomínio `studio.` ainda não está criado — criá-lo apontando para o Pages/Worker é ato da Fase 1 (build), não deste documento.

## 1. Visão e princípios

O Estúdio Visual é a bancada manual + semi-autônoma do canal (primeiro: **Canvas Wild**): o humano decide pauta, título, thumb e produto; o sistema reduz trabalho repetitivo (pesquisa, variantes, decupagem, pacote de produção) e **aprende com as decisões registradas**, sempre explicando o porquê da sugestão.

Princípios vinculantes (diretrizes Gama Dev/modularidade + decisões de 19/12):

1. **Modular e portátil:** núcleo executor-independente (domínio, política, schemas versionados sem paths/IDs/provedores fixos); Cloudflare, IA e filesystem atrás de portas/adaptadores. Reuso por fonte canônica + pin, nunca cópia divergente (ver plano do Agent OS no Notion).
2. **Reutilizar o que já existe:** `outlier_intelligence` (critério views/inscritos registrado), `thumb_radar` (contact-sheet), `youtube_dossier`/`channel_batch` (descoberta e transcrição captions-only), skill `skills/youtube-specialist/SKILL.md`, roteiro P1 e a estrutura Notion do Canvas Wild. Nada de segundo scheduler/ledger/runtime.
3. **Gate humano em cada decisão editorial:** pauta, título, thumb, roteiro, áudio e produto só avançam com aceite explícito; sugestão do agente sempre acompanhada de evidência e contraevidência.
4. **Autenticidade como regra de produto:** inspirar em temas, nunca copiar; formato e copy próprios (política de conteúdo inautêntico do YouTube, skill §4). Toda referência externa carrega fonte, data e licença.
5. **Custo zero com prova:** quotas do Free Tier monitoradas por módulo; nenhuma chave/secret sai do servidor (worker); métricas derivadas de terceiros só sob o portão de conformidade já registrado no Notion (Gama Audience Intelligence).

## 2. Módulos funcionais

### 2.1 Canais e episódios (espinha dorsal)
CRUD mínimo versionado: canal → episódios → decisões (pauta/título/thumb/roteiro/áudio/produto), cada decisão com estado (rascunho → em revisão → aprovada), autor/agente, evidência linkada e data. É a mesma árvore desenhada no Notion (§2 do GCI-033) — o Estúdio vira a superfície operável dela, sem redefinir método.

### 2.2 Pesquisa de pautas outlier EN + PT
- Coleta prospectiva agendada (cron semanal) reutilizando `outlier_intelligence` + `channel_batch`: snapshots **com inscritos** (corrige a lacuna GCI-009), idade pareada D7/D30/D90, idioma falado confirmado por escuta/transcrição legítima, formato/duração comparáveis.
- Cobertura EN + PT desde a Fase 2 (PT é o idioma de lançamento; EN é o comparável que faltava). ES/DE entram como referência de formato, exploratórios até terem coorte.
- Saída: candidatos com `views/inscritos` (proxy), razão vs mediana, velocidade e comentários/mil — sempre com `n`, exclusões e `null` motivado quando faltar denominador.

### 2.3 Interesse no tema como fator classificatório
Score **explicado e auditável** (nunca número opaco único), composto por sinais independentes, cada um com peso visível e justificativa na UI. **O interesse no tema é fator de desempate** (ponderação do William, 19/12): entre candidatas empatadas nos sinais de desempenho, decide o interesse demonstrável (perguntas recorrentes, pedidos, sinais externos) — interesse nunca substitui evidência de desempenho, só desempata.
- desempenho relativo (outlier/views-inscritos da pesquisa 2.2);
- demanda expressa (perguntas recorrentes em comentários amostrados, com `n` declarado);
- oferta insatisfatória (muitos vídeos, baixa qualidade percebida/sustentação);
- capacidade de série e diferenciação visual do canal;
- custo viável de produção e direitos (licenças checadas no módulo de cenas).
Temas abaixo do piso de direitos/fatos são eliminados antes do score (filtros do Notion, Frente 2).

### 2.4 Título formatado por performance
- Biblioteca versionada de padrões de título do segmento (do `thumb_radar`: declaração de revelação, número+pergunta, superlativo) com evidência linkada (vídeo, data, métricas).
- Gerador de variantes por padrão (A/B/C) a partir do título-base humano; cada variante carrega promessa explícita e checagem "entrega o que promete?".
- Plano de teste por episódio: Test & Compare com vencedor por **watch-time share** (skill §1); resultado volta para a biblioteca como evidência do próprio canal.

### 2.5 Thumbs sob demanda
- Serviço sobre o `thumb_radar` v1: contact-sheet do segmento sob consulta (termo/canal/idioma), ranking completo (views, views/dia, views/inscritos).
- **Referência de formato, identidade própria como padrão** (ponderação do William): o contact-sheet ensina *estrutura* (composição, contraste, "paused in action", texto complementar), mas toda thumb do canal segue o **sistema visual próprio do Canvas Wild** (motivo pictórico, paleta e tipografia consistentes entre episódios) — nunca a estética de um canal de referência. O registro de variantes grava qual padrão de formato foi usado e confirma a identidade aplicada.
- Cadastro de variantes do episódio (brief, prompt de geração quando aplicável, arquivo final), com decisão registrada (módulo 2.1) e aprendizado (§2.9).
- Geração de imagem por IA entra como **slot externo/manual** até haver rota aprovada: o Estúdio emite o prompt pack (composição, "paused in action", restrições de anatomia/texto) e recebe o arquivo de volta para registro.

### 2.6 Formatos que engajam (catálogo vivo)
Catálogo versionado a partir da skill e do exemplar dissecado: jogo de observação recorrente, troca de POV, reconstrução com regras + teste na tela, motivo visual/easter egg recorrente, natureza-morta metalinguagem. Cada formato: gatilho, estrutura de loops, twist típico, quando evitar. O agente sugere formato por pauta com justificativa; nunca impõe.

### 2.7 Roteiro com timestamps e cenas
- Editor de roteiro por cena com PTS in/out, narração (tags FACT/INFERENCE/RECONSTRUCTION preservadas), pergunta da cena e evidência visual pretendida — o schema que o roteiro P1 já usa em texto.
- Por cena, dois caminhos de asset, sempre com licença registrada:
  - **B-roll:** busca em fontes gratuitas verificadas (Pexels/Pixabay/Wikimedia PD), com autor/licença/uso comercial anotados;
  - **Prompt de IA:** prompt pack estilo óleo com restrições anatômicas e selo de reconstrução; saída revisada contra o roteiro antes de entrar.
- Checagens automáticas: duração estimada por contagem de palavras (130 ppm como referência inicial, calibrável por canal), cena sem fonte vira hipótese marcada.

### 2.8 Motions globais sem texto de idioma
Biblioteca de movimentos de câmera/animação **sem texto** (push-in, parallax pictórico, revelação em camadas, aproximação em 3 tempos do exemplar), reutilizáveis entre idiomas: o texto em tela, quando existir, é camada localizada separada (PT/EN/ES), nunca embutida no motion. Cada preset registra parâmetros (duração, easing) e um exemplo.

### 2.9 Preferências do William viram aprendizado
- Toda decisão (aprovar/rejeitar sugestão, trocar título/thumb, cortar cena) grava: contexto, alternativas, escolha e motivo livre opcional.
- Digest semanal no Estúdio: perfil de preferências por canal (formatos aceitos, padrões de título/thumb recorrentes, limites) com citações às decisões-fonte.
- Sugestões futuras ranqueadas por esse perfil **sempre com explicação** ("sugerido porque você aprovou X em EP-001"); o humano pode ignorar sem penalidade e o sistema registra o desvio como sinal, não como erro.
- Nada de aprendizado opaco: sem perfil inferido invisível; tudo editável/excluível na UI.

### 2.10 Áudio: EN oficial (sede EUA); PT-BR valida interno e vira faixa multilíngue
Decisão do William (19/12/2026): o **idioma oficial do canal é o inglês** (sede EUA). O **PT-BR valida internamente primeiro** (aprovação dele antes de qualquer export) e entra como **faixa de áudio multilíngue do mesmo vídeo**. As demais versões **geram áudio/export do mesmo vídeo sem esperar performance** — localização é parte do pacote de produção do episódio, não uma segunda publicação condicional a resultado.

- **Fluxo por episódio:** roteiro EN oficial → voz EN (faixa principal) → voz PT-BR (validação interna do William) → demais idiomas previstos no pacote → mix por faixa (loudness medido no programa final, inteligibilidade, respiros, sincronia com timestamps). Slots de voz: TTS via rota do worker quando aprovada/ativada (PR #310 hoje congelado aguardando decisão) ou geração manual (AI Studio) com upload do arquivo no Estúdio.
- **Revisão por idioma:** terminologia, pronúncia de nomes, unidades e sincronia revisados com IA + amostra de escuta registrada por faixa; título/descrição traduzidos e thumbs localizadas fazem parte do mesmo export (ver requisitos abaixo).

#### Requisitos das faixas multilíngue do YouTube (fonte oficial, 19/12/2026)

Referência primária: YouTube Help — *Add Multi-language features to your videos* (`support.google.com/youtube/answer/13338784`).

- **Elegibilidade:** upload de faixa customizada exige acesso a **Advanced features** no canal (verificar em Studio → Settings → Channel → Feature eligibility **antes** de produzir lote de idiomas; verificação de identidade pode ser necessária — o recurso não aparece sem isso). Dublagem automática do YouTube tem elegibilidade própria e separada (não é pressuposto).
- **Upload por vídeo (desktop):** Studio → **Languages** → vídeo → **Add language** → em *Dub*, **Add → Select file** → arquivo **somente áudio, formato suportado, duração aproximadamente igual à do vídeo** → Publish. Vale para vídeo novo ou já publicado; uma faixa por idioma, no mesmo watch page (views/comentários únicos; espectador troca em Settings → Audio track, com padrão pela preferência dele).
- **Custom ≠ automático:** a faixa custom deve ser produzida/revisada fora do YouTube e enviada pronta. Se já existir dublagem automática no idioma, é preciso **apagar a automática antes** de subir a custom (a exclusão é permanente — ter a revisão pronta antes).
- **Metadados localizados são trilhas separadas:** título/descrição traduzidos e **thumbs localizadas** (long-form: Languages → idioma → Thumbnail → Add) não exigem a faixa de áudio, e vice-versa — o export do episódio leva os três juntos por idioma.
- **Qualidade/sincronia:** duração total igual não prova sincronia; conferir início/meio/fim contra a ação visível (nossa vantagem: motions sem texto embutido, §2.8, e timestamps por cena, §2.7). Conteúdo com copyright diferente na faixa secundária pode ser removido.
- **Medição:** YouTube Insights separa views/watch time **por idioma de áudio** — é essa a régua de decisão de expandir idiomas (não geography isolada). A promessa oficial de >25% de watch time fora do idioma primário entre adotantes é relato de plataforma, não meta nem garantia para canal novo.
- **Critérios de aceite por faixa (nosso gate):** inteligibilidade, prosódia, pronúncia, duração de fala vs timestamps, ausência de vazamento de idioma errado, título/thumb localizados consistentes com a promessa.

### 2.11 Produção (pacote de saída por episódio)
Export único e revisável: roteiro final com capítulos (vídeo e descrição idênticos), lista de assets com licenças, variantes de título/thumb e plano Test&Compare, prompts usados, faixas de áudio, checklist de publicação (descrição, tags factuais, divulgação de conteúdo sintético quando aplicável). Nada publica sem clique humano explícito fora do Estúdio.

## 3. Arquitetura Cloudflare (custo zero)

```
studio.williamgama.com  (confirmado; DNS criado na Fase 1)
        │
   Cloudflare Pages        frontend estatico (UI do estudio)
        │
   Workers API (modulos)   canais/episodios/decisoes · pesquisa · thumbs ·
        │                  roteiro/cenas · preferencias · export
        ├─ D1            metadados versionados (schema minimo abaixo)
        ├─ R2 (Free)     thumbs contact-sheet gravadas, fotos de variante,
        │                audio temporario de revisao (com expiracao)
        ├─ Cron Triggers varredura semanal de pesquisa (2.2) + digest (§2.9)
        └─ Worker gama-intelligence (existente, assinado)
                         coleta/transcricao/TTS futuros — sem secret novo
```

- **Auth:** Cloudflare Access para o(s) usuário(s) do estúdio; segredos só em bindings do Worker, nunca no frontend nem em repo.
- **Cotas Free Tier:** paginação e cache agressivos (lição do Notion: `search.list` tem bucket próprio); cada módulo declara seu orçamento e degrada para "dado indisponível com motivo" em vez de falhar em silêncio.
- **Portabilidade:** domínio/persistência/IA atrás de portas (`StoragePort`, `ResearchPort`, `SpeechPort`); trocar Cloudflare por outro executor troca adaptadores, não o núcleo — mesmo contrato dos módulos já mergeados (`outlier_intelligence`, `thumb_radar`).

Schema D1 mínimo (extensão, sem duplicar os registros existentes do repo):
`channels`, `episodes`, `decisions` (tipo pauta/titulo/thumb/roteiro/audio/produto, estado, evidência), `research_snapshots` (com inscritos), `thumb_variants`, `scene_assets` (tipo b-roll/prompt, licença, fonte), `preferences` (contexto→escolha→motivo), `exports`.

## 4. Fases (paralelizáveis para acelerar)

| Fase | Entregável verificável | Depende de | Paralelo com |
|---|---|---|---|
| **0 — Plano (esta)** | Este documento + confirmação do domínio pelo William | — | — |
| **1 — Esqueleto operável** | DNS `studio.williamgama.com` (confirmado), Pages+Worker+D1 mínimos, CRUD canais/episódios/decisões; importar P1 e a árvore do Notion como dados | — | — |
| **2 — Pesquisa EN+PT** | Cron semanal de snapshots com inscritos; ranking do `outlier_intelligence` na UI; fator interesse v1 (§2.3) | Fase 1 (persistência) | Fase 3 |
| **3 — Títulos & thumbs** | Biblioteca de padrões + variantes A/B/C; contact-sheet sob demanda do `thumb_radar`; registro de variantes | Fase 1 | Fase 2 |
| **4 — Roteiro & cenas** | Editor por cena com timestamps/tags; B-roll licenciado + prompt packs IA; catálogo de motions sem texto | Fase 1 | Fases 2–3 |
| **5 — Áudio EN oficial + PT-BR faixa** | Slot de voz por faixa (rota TTS **se** PR #310 for aprovado/ativado; senão upload manual), validação PT-BR interna do William, checklist de mix/sincronia por idioma, export multilíngue do mesmo vídeo (áudio + título/descrição + thumbs localizadas, §2.10) | Elegibilidade Advanced features do canal + decisão PR #310 + Fase 4 | — |
| **6 — Aprendizado** | Perfil de preferências do §2.9 + digest semanal; sugestões explicadas em pauta/título/thumb | Fases 2–4 (decisões registradas) | Fase 5 |
| **7 — Idiomas & produto** | Faixas EN/ES com revisão IA; funil do produto digital do canal (Notion Frente 4) | Fases 5–6 | — |

Cada fase fecha com: suíte verde, custo/quota declarados, uma decisão registrada no log (padrão dos recibos atuais) e, quando houver código, PR com QA proporcional ao risco.

## 5. Riscos e pendências para o conselho

1. **Domínio:** confirmado — `studio.williamgama.com` (a grafia com "l" não tem DNS; subdomínio nasce na Fase 1).
2. **Free Tier é teto, não garantia:** limites mudam; monitorar quotas por módulo e aceitar degradação graciosa. Custo zero **não** se afirma sem medição contínua.
3. **Conformidade de métricas derivadas** (Notion): rankings de terceiros exigem portão — o Estúdio nasce atrás dele (§2.2/2.3 só exibem o que a política permitir).
4. **Dependência TTS:** rota do PR #310 está congelada aguardando decisão (ciclo + prova de Free Tier); o desenho não trava nela — slot manual cobre a Fase 5.
5. **Autenticidade:** prompt packs de IA e motions não podem virar template intercambiável entre episódios (§1.4); auditoria por canal na revisão de cada export.

## 6. Decisões necessárias do William para sair da Fase 0

1. ~~Confirmar o domínio final~~ — **confirmado: `studio.williamgama.com`**. Restam: aprovar a Fase 1, priorizar Fase 2×3 e decidir o destino do PR #310 (TTS) abaixo.
2. Aprovar a Fase 1 (esqueleto Pages/Worker/D1 + importação dos dados atuais).
3. Priorizar Fase 2 (pesquisa) ou Fase 3 (títulos/thumbs) se só uma puder andar primeiro.
4. Destino do PR #310 (TTS): reabrir ciclo, aceitar desenho atual com flags, ou aposentar a rota e usar slot manual.
