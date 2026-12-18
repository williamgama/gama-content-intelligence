# GCI-011 frente C — Timeline interchange: formato aberto validado, CapCut detectado e não validado

**Data:** 2026-12-17 · **Escopo:** somente `timeline_interchange/`, `tests/test_timeline_interchange.py` e este relatório. Sem commit/push, sem instalação, sem conta ou serviço pago.

## Decisão / estado

| Alvo | Estado | Base |
|---|---|---|
| Formato aberto próprio JSON (`gama-timeline-interchange` v1) | **Validado por testes executados** | Round-trip JSON, EDL próprio, relink, diff e rollback provados em sandbox temporário com ativos sintéticos |
| CapCut nativo (ler/escrever projeto) | **Detectado, não validado** | Somente metadados via `Info.plist` + contagem sanitizada; nenhum projeto aberto, movido ou alterado. Round-trip nativo **não** é afirmado |

## Detecção do CapCut (somente metadados locais)

Observação direta, sem abrir conteúdo de projeto algum:

- Aplicativo presente em caminho público de sistema (`/Applications/CapCut.app/Contents/Info.plist`).
- `CFBundleShortVersionString` / `CFBundleVersion`: **9.5.0**.
- `CFBundleIdentifier`: `com.lemon.lvoverseas`.
- Diretório padrão de drafts do usuário: **existe**; **3 subpastas** no nível superior de projetos.
- Nomes e caminhos privados foram omitidos desta nota e do valor retornado pela função de detecção. A contagem é de subpastas de primeiro nível, **não auditada por conteúdo interno**: não prova que sejam projetos íntegros nem que abram com sucesso.
- Nenhum projeto existente foi aberto, movido, copiado para uso como fixture ou alterado nesta frente.

Comando de detecção executado (resultado sanitizado, sem caminhos/nomes de projeto):

```bash
python3 -c "from timeline_interchange import detect_capcut; print(detect_capcut())"
# {'detected': True, 'version': '9.5.0', 'bundle_id': 'com.lemon.lvoverseas',
#  'projects_dir_exists': True, 'project_entry_count': 3}
```

## Sandbox, ativos sintéticos e formato aberto

Tudo foi gerado em diretório temporário (`tempfile.TemporaryDirectory`), nunca sobre mídia real:

- Arquivos pequenos gerados pelo próprio código (`take-a/b/c.bin`, `narration-a/b/c.txt`). São **placeholders sintéticos, não vídeo/áudio decodificável** — servem apenas para hash, referência e relink.
- Timeline de 3 cenas a 30 fps, com por cena: `id`/`index`, PTS `pts_in`/`pts_out` contíguos, `source_in`/`source_out` (duração da fonte igual à duração em PTS), mídia por `ref` relativa à pasta do JSON + `sha256` + `size_bytes` + `kind`, `caption` com texto e PTS dentro da cena, `audio` por referência+hash com texto de narração, e `source` sintética (`name`/`license`/`origin`; licença de teste `CC0-1.0-sintetico-GCI-011`).
- `checksum` SHA-256 sobre o JSON canônico sem o próprio campo (integridade de conteúdo; **não** é assinatura/autoria).

Implementação em Python stdlib apenas (`timeline_interchange/timeline.py`, `timeline_interchange/edl.py`):

- `build_synthetic_timeline`, `compute_sha256`, `validate_timeline`, `write_timeline`, `read_timeline` (reimportação JSON pós-edição, com validação de estrutura e checksum).
- `export_edl` / `parse_edl` (+ variantes de arquivo): EDL simplificado próprio e legível — cabeçalho `TITLE`/`TIMELINE_ID`/`FPS`, eventos com timecodes de fonte e de gravação, e linhas `* META <scene_id> {json}` com hash, ref completa, legenda, áudio e fonte/licença, campos que o EDL puro não carrega. Com META, o round-trip dentro deste formato é lossless exceto o checksum; sem META, o parser reconstrói só o esqueleto do evento (perda documentada).
- `relink_timeline`: procura mídia por basename+hash na nova raiz e reescreve refs relativas; relatório por cena/campo (`already_ok`/`relinked`/`hash_mismatch`/`missing`). Nunca escreve nos arquivos de mídia.
- `apply_correction` / `apply_correction_with_diff`: correção sintética/humana (trocar take, trim `source_in/out`, trocar legenda) gerando diff estruturado por cena/campo (`scenes[<id>].media.ref`, `.caption.text`, etc.).
- `save_version` / `load_version` / `rollback_to_version`: versões rotuladas em arquivos JSON; rollback restaura a versão anterior em um caminho de saída.

## Comandos e resultados

Ambiente: Python 3.14.10. Comando de teste (a partir da raiz do repo):

```bash
python3 -m unittest tests.test_timeline_interchange -v
```

Resultado: **7 testes, OK** (0,064s na execução registrada):

1. Timeline sintética válida; hashes declarados conferem com os arquivos gerados; licença sintética presente.
2. Round-trip JSON (write/read iguais, com checksum) e reimportação após edição manual do JSON.
3. Validador rejeita adulteração de hash, PTS não contíguo e ausência de licença.
4. EDL legível (título, timecodes) e `parse_edl(export_edl(timeline))` igual à timeline original sem checksum, validando contra a mídia.
5. Relink após mover **cópia** da pasta de mídia para nova raiz: refs reescritas (`relocated-media/…`), timeline regravada e validada no novo local; SHA-256 dos arquivos originais e da cópia inalterados.
6. Correção sintética na cena 2 (troca de take, trim deslocado preservando duração, legenda nova): diff contém `media.ref`, `media.sha256`, `source_in`, `source_out` e `caption.text`; hashes das cenas não tocadas iguais; `rollback_to_version(v1)` restaura exatamente a v1.
7. Detecção sobre `Info.plist` sintético em sandbox: versão/contagem corretas e nenhum nome/caminho privado no resultado retornado.

## Limites e bloqueios

- **CapCut nativo não validado (bloqueio de segurança/isolamento, não de detecção):** abrir o app em GUI poderia migrar/alterar drafts existentes e não havia perfil isolado/VM confirmado para um projeto novo descartável. O formato interno de draft é proprietário e não foi inspecionado além da existência/contagem. Portanto: detectado, **não** interoperável comprovado.
- EDL é formato próprio simplificado: timecode non-drop apenas, sem transições, efeitos, múltiplas trilhas, keyframes ou mixagem; fora deste formato ele não substitui um EDL de produção completo.
- Placeholders `.bin`/`.txt` provam referência/hash/relink, não provam renderização, codec ou leitura por qualquer editor.
- Relink resolve por basename+hash; dois arquivos com mesmo basename e hashes diferentes são reportados como `hash_mismatch`, não adivinhados. Duplicatas idênticas (mesmo hash) são intercambiáveis por definição de conteúdo.
- Contagem de drafts (3) é só de subpastas de primeiro nível, sem abrir conteúdo; ver seção de detecção.

## Plano para teste GUI futuro do CapCut (sem tocar projetos do usuário)

1. Obter ambiente isolado: VM, perfil de usuário separado ou volume temporário dedicado, com mídia sintética/licenciada pequena e própria. Antes, registrar manifesto sanitizado dos drafts pré-existentes (contagem + hashes de arquivos, sem nomes na nota) para provar depois que nada mudou.
2. Criar projeto **novo** com nome sintético no ambiente isolado e montar 2–3 cenas com legenda; salvar, fechar por completo e reabrir a cópia de trabalho.
3. Conferir ordem/duração/legenda após reabertura e exportar qualquer interchange que o app oferecer; gravar versão exata do app a partir do `Info.plist` (método já implementado).
4. Revalidar o manifesto pré-existente: contagem e hashes idênticos aos de antes do teste.
5. Só então declarar round-trip nativo validado, escopado àquela versão e àquele procedimento; registrar comandos, resultados e limites nesta nota ou em sucessor seu.

## Arquivos desta frente

- `timeline_interchange/__init__.py`, `timeline_interchange/timeline.py`, `timeline_interchange/edl.py`
- `tests/test_timeline_interchange.py`
- `research/gci-011-timeline.md` (este arquivo)
