# Instruções do projeto

- Comece por [README.md](README.md) e [CONTRIBUTING.md](CONTRIBUTING.md). Para métricas, siga [research-methodology.md](research-methodology.md) e o [contrato de registros](records/README.md).
- Escreva documentação original em PT-BR. Separe observação direta, dado relatado, cálculo reproduzível e inferência. Declare fonte pública, tempo, limitações e confiança; use `null` para ausência.
- Use apenas material autorizado para análise. No Git público, inclua sínteses, dados permitidos e referências públicas; não inclua credenciais, dados pessoais, material privado, mídia, comentários copiados, transcrições integrais ou dados do Analytics autorizado.
- Preserve os pareceres independentes. Proponha mudanças via issue ou PR e registre divergências em síntese separada. Mudanças de escopo exigem autorização específica.
- Valide a lista de arquivos, links relativos, consistência JSON/CSV e proveniência dos benchmarks. Registre commit, resultado das verificações e limitações. A etapa inicial é documental; não execute coleta automatizada, produção audiovisual ou integração operacional como parte dela.
- **Ausência comprovada:** reserve "não existe" para ausência comprovada (cobertura completa e resposta explícita da fonte/lote); preserve `null` conforme o schema/`records/README.md` como dado indisponível, inclusive sem cobertura completa, sempre com motivo. Falha, timeout, privacidade, bloqueio ou truncamento é estado do item com razão.
- **Cautela factual:** mantenha cada afirmação no grau que a fonte permite e cite fonte/trecho; separe observação, inferência e hipótese; o que a fonte não fecha fica `não verificado`, sem completar a lacuna.
- **Erro isolado por item:** no lote, falha de um vídeo/canal (legenda, parser, timeout, exceção) vira estado do item com razão, não aborta o lote nem apaga os já concluídos; retome só o pendente e não registre falha de coleta como "sem legenda".
- **Recibo existente:** cada lote aceito usa o recibo já previsto; quando aplicável, registre custo e franquia separadamente (rota/sessão; `cost:0` de metadata ou plano não basta).
