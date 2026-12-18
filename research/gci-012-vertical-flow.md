# GCI-012 — Fluxo vertical mínimo: URL pública → dossiê

**18/12/2026 UTC · Implementado e testado numa URL real; sem publicação de vídeo.** Reaproveita GCI-009 (superfícies públicas), GCI-011 A (classificação/coortes, não executada neste fluxo) e GCI-011 B (`video_evidence`, apenas quando frames PPM são fornecidos). Nenhuma dependência nova foi instalada: Python stdlib + Node/Chrome locais já presentes, usados sem login.

## Comando

```bash
python3 -m youtube_dossier https://www.youtube.com/watch?v=BZ91HEqkr40 \
  --output-dir /tmp/gci012 \
  [--no-browser] [--frames-dir DIR --frames-fps N] [--include-excerpts N]
```

Saída por vídeo: `<output-dir>/<video_id>.json` e `<video_id>.md` (frames do navegador em `<output-dir>/frames/`, **não** versionados).

## O que coleta, por superfície

| Campo | Fonte efetiva | Neste exemplo |
|---|---|---|
| ID, título original, canal, publicação, duração, views | Página pública (`ytInitialPlayerResponse`) | Observado |
| URL do canal | oEmbed público | Observado |
| Miniatura | URL pública; status/tipo/dimensões | Observada |
| Capítulos | Descrição pública | Observados (campos no JSON) |
| Transcrição com timestamps | Painel público no player via navegador local | **154 segmentos**; inícios `0, 4, 13, 20, 27 … 1172, 1180, 1189 s` |
| Comentários | Painel no player | Contagem **892**, 20 linhas carregadas/legíveis; texto de sinais = **não obtido** |
| Likes exibidos | Rótulo acessível no player | **19.238** no snapshot |
| Frames | Screenshots do player em seeks observados | **3** (âncoras 2/604/1087 s; tempos efetivos 2,251/606,719/1090,879 s) |
| Motion contínuo e áudio perceptual | — | **não obtido** (sem analyzer de JPG nem escuta; telemetria não é percepção) |

O endpoint direto de legendas temporizadas retornou corpo vazio nesta sessão e a faixa original estava ambígua sem `defaultAudioLanguage`; por isso a fonte comprovada da transcrição é o painel do player, como em GCI-009. O coletor de navegador emite apenas contagens e timestamps — nenhum texto de transcrição ou de comentário sai do processo; excertos de legenda só com `--include-excerpts N` explícito e nunca no exemplo versionado.

## Exemplo versionado

- [`examples/gci-012-BZ91HEqkr40.json`](../examples/gci-012-BZ91HEqkr40.json) e [`examples/gci-012-BZ91HEqkr40.md`](../examples/gci-012-BZ91HEqkr40.md), gerados em **2026-12-18T19:45:26Z**: 900.621 views, 1.208 s, 892 comentários exibidos, 154 cues, 3 screenshots referenciados só por nome/tempo (imagens fora do Git).
- Contadores são fotografia do instante e da superfície; não servem para VPH/outlier sem snapshots pareados (ver GCI-011/A).

## Testes

```bash
python3 -m unittest tests.test_youtube_dossier -v   # 6 testes offline (HTML sintético + fetcher falso)
python3 -m unittest discover -s tests               # suíte completa do repo
```

Checagem real executada antes desta nota: HTTP público + coletor Node/Chrome headless em perfil temporário, sem login; saída resumida `transcript_status/comments_status/frames_status = observado`. Um primeiro run falhou apenas na limpeza do perfil do Chrome e um segundo nos seeks internos — corrigidos com limpeza tolerante e fallback por link público `&t=` (comportamento já observado em GCI-009); o run final não registrou erros do coletor.

## Bloqueios e limites exatos

- **Sinais textuais de comentários: não obtidos por desenho** — CLI registra contagem/linhas, não texto nem temas.
- **Motion/áudio perceptuais: não obtidos** — screenshots JPG não são analisados; use `--frames-dir` com PPMs + `--frames-fps` para reusar `video_evidence` (fixture sintética validada, mídia real não).
- **Transcrição via endpoint direto: não obtida** quando a faixa é ambígua ou o endpoint responde vazio; o painel do navegador é o caminho comprovado, mais lento e dependente de Chrome/Node locais.
- Sem login, sessão institucional, Browser Engine, Media Worker ou vidIQ: nada disso é afirmado como executado. Sem download/importação de mídia de terceiros; frames ficam só no diretório local de saída.

**Estado:** fluxo utilizável para triagem/auditoria de um vídeo público por vez; não é coleta em escala, coorte de mercado nem validação de retenção.
