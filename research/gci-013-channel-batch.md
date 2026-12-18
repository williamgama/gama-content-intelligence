# GCI-013 — Lote por canal: descoberta, dossiês, índice e resumo

**18/12/2026 UTC · CLI funcional sobre `youtube_dossier`; sem frontend, API paga/vidIQ, download de vídeos ou credenciais novas.**

## Uso

```bash
python3 -m channel_batch @Arquivo_Jurássico @Science_Pulse-d3e \
  --days 30 --max-videos-per-channel 10 --browser-limit 3 \
  --output-dir ./saida-gci013
# retomar sem reprocessar: repetir o mesmo comando (progress.json + dossiês)
# só HTTP público:    --no-browser
# reprocessar tudo:   --force
```

Por canal: `<saida>/<slug>/<video_id>.json|.md`, `<slug>/index.json|.md` e frames locais do navegador em `<slug>/frames/` (não versionados). Na raiz: `summary.json|.md` comparativo e `progress.json` (atualizado a cada vídeo).

## Como descobre e filtra

1. Resolve handle/URL para a aba pública `/videos` e lê `ytInitialData` (itens `videoRenderer`/`lockupViewModel`), deduplicando por `video_id` e mantendo a primeira posição.
2. Pré-filtra pela idade relativa exibida (EN/PT/ES/DE; tolerância de +2 dias) e confirma a data exata de publicação na página pública do vídeo.
3. Só entram no limite `--max-videos-per-channel` os vídeos com data exata dentro de `[agora−days, agora]`; fora disso viram `excluded_*` no índice (sem dossiê nem navegador).
4. O navegador local (teto `--browser-limit` por execução, padrão 3) enriquece transcrição por timestamps, contagem de comentários/likes e frames amostrados, reusando o coletor de GCI-012. Esgotado o teto, os demais ficam com o estado HTTP (`não obtido` quando aplicável).
5. Retomada: dossiê JSON existente é carregado e marcado `exists_resumed` sem nova coleta; `--force` reprocessa. Erro num canal/vídeo é registrado e os demais continuam.

## Validação real executada

```bash
python3 -m channel_batch @Arquivo_Jurássico --days 30 \
  --max-videos-per-channel 2 --browser-limit 1 --output-dir /tmp/gci013-live
python3 -m channel_batch @Arquivo_Jurássico --days 30 --max-videos-per-channel 2 \
  --no-browser --output-dir /tmp/gci013-live   # retomada
```

- Descobertos na primeira carga da aba: **10**. Escritos na janela: **2** (`BZ91HEqkr40`, 2026-12-14; `WxBgpoRx7eY`, 2026-12-06). **Truncamento explícito:** examinados 2, restantes não examinados **8** pelo teto de 2/canal — registrado em `truncation` no índice/resumo (`channels_capped=1`, `remaining_not_examined_total=8`). Exemplos versionados em [`examples/gci-013/`](../examples/gci-013/summary.md) (índice, resumo e os dois dossiês; imagens fora do Git).
- `BZ91HEqkr40`: transcrição observada (**154 cues**), comentários contados, frames amostrados. `WxBgpoRx7eY`: metadados/capítulos observados; transcrição/comentários **não obtidos** porque o teto de navegador desta execução era 1.
- Resumo comparativo (denominador = 2 dossiês): com timestamps 1/2; título-pergunta 1/2; título-número 0/2; CTA de inscrição na descrição 2/2; termos de patrocínio 0/2; contagens de comentários observadas 1/2. Sinais apontam para `source_url` + campo (`packaging.title`, `packaging.chapters`, `description_signals`, `comments`); não são conclusões de retenção/demanda.
- Retomada: a segunda execução retornou `exists_resumed` para os dois vídeos, sem nova coleta.

Testes: `tests/test_channel_batch.py` (5, offline: descoberta/dedupe, idades EN/PT/ES/DE, janela exata, teto de navegador, retomada, canal inacessível, sinais rastreáveis) + suíte completa do repo.

## Limites reais

- A aba pública expõe a primeira carga (~10 itens); canais com cadência alta podem ter uploads da janela além dessa carga sem paginação — entram só os descobertos, e o índice declara `discovered_count`.
- Sem navegador, a transcrição por endpoint direto falha quando a faixa é ambígua/vazia (ver GCI-012); comentários ficam na contagem se exposta, senão `não obtido`.
- Sinais de comentário = contagem/linhas apenas; texto/temas **não obtidos**. Motion contínuo e áudio perceptual **não obtidos** (screenshots não são analisados; `--frames-dir` PPM do fluxo unitário segue disponível no GCI-012).
- RSS não é usado: exigiria `channel_id` estável, ausente de forma confiável na página de handle; a aba pública foi a fonte. Títulos/idades relativos da descoberta são localizados pela superfície e nunca substituem a data exata por vídeo.
- Velocidade de navegador é o gargalo (~minutos/vídeo com anúncios/seeks); por isso o teto padrão é conservador e retomável.

**Estado:** lote unitário validado em um canal real com teto mínimo; escala por idioma/nicho (EN/PT/ES/DE × natureza/engenharia/tempo profundo) ainda exige coortes pareadas de GCI-011/A e não é afirmada aqui.
