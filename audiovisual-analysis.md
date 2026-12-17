# Análise audiovisual sincronizada

Use o vídeo público em reprodução permitida para inspeção manual. Para processamento de arquivos, confirme direitos e termos de acesso; um link público não autoriza download, retenção ou redistribuição.

1. **Mapa temporal:** use o início do vídeo como zero e preserve timestamps de apresentação (PTS) em mídia com taxa variável. Guarde versão, duração, origem e intervalos `[início, fim)`. Registre deslocamento de áudio/proxy e confira sincronismo no início e no fim.
2. **Fala:** para mídia autorizada, use Whisper ou outro ASR para gerar segmentos com início, fim, idioma e indicação de trechos incertos. Preserve a ordem; validador humano escuta passagens relevantes, sobretudo termos técnicos, nomes e sobreposição com trilha. ASR não mede cortes, enquadramento ou mix. A transcrição de trabalho fica fora do pacote público.
3. **Cortes e keyframes:** faça uma passada de detecção, revise falsos positivos (flash, panorâmica, mudança de luz) e dissolvências. Use imagens representativas antes/depois de limites e dentro de planos longos; densifique ao redor de ações rápidas, transições ou texto efêmero. Só inspecione frame a frame nos intervalos em que a decisão exige precisão, usando PTS.
4. **Visão:** anote enquadramento, hierarquia, OCR com intervalo e revisão, movimento de câmera versus movimento do sujeito, e B-roll por função (prova, ambientação, explicação ou contraste). Identifique lacunas de legibilidade. Faça anotação descritiva em vez de redistribuir frames.
5. **Som:** na mesma timeline, marque fala, trilha, ambiência, efeitos, silêncio, entradas e saídas. Se houver apenas mix final, declare a limitação: uma separação estimada não equivale a stems. Observe alinhamento com ação e legibilidade da voz.

| Evidência | Inferência a testar |
|---|---|
| Em intervalo verificado, a trilha cai enquanto a voz continua. | A mudança pode dirigir atenção para um detalhe; não demonstra retenção. |
| Um marco foi informado por outra análise, sem acesso à imagem e ao áudio. | Use como rota para inspeção; fica pendente qualquer afirmação sensorial. |

Combine ferramentas existentes conforme o material: player com navegação temporal; FFmpeg/ffprobe para mídia autorizada; PySceneDetect para candidatos a cortes; Whisper para ASR; Tesseract para OCR; OpenCV para medir movimento ou conferir frames; Audacity para escuta e forma de onda. São opções de trabalho, sem dependências obrigatórias do projeto. Consulte as [fontes](SOURCES.md).

Comece por reprodução, mapa de cortes e janelas indicadas pelo roteiro. Compare a extração leve com inspeção densa num trecho anotado por humano: reporte erro temporal, falhas por modalidade, minutos de revisão por minuto de vídeo, custo e ganho marginal. Expanda apenas onde a amostragem leve muda uma conclusão importante ou deixa uma questão sem resposta. Registre `não inspecionado` por modalidade quando necessário.
