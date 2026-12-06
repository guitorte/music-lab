# 09 — Mesa de rascunho

Uma etapa intermediária entre "Claude manda a versão" e "o autor descreve o ajuste por texto". O autor mexe e ouve na hora num navegador (celular ou computador) e devolve um texto de ajustes. A sessão aplica esse texto com a cadeia completa e comenta o que o ouvido talvez não pegue.

## Peças

| arquivo | o que faz |
|---|---|
| `tools/mesa/index.html` | a mesa: volume, mudo, solo, lado, corpo (prateleira de graves em 200 Hz), brilho (prateleira de agudos em 5 kHz), loop A–B, comentários no tempo, regiões de ganho ou "calar" por faixa, referência no mesmo volume, medidor e "voz − banda" ao vivo, desfazer, copiar/carregar ajustes |
| `tools/preparar_mesa.py` | monta a pasta da sessão: `manifest.json`, prévias MP3 192k e `alta/*.flac` 24-bit, todas com o mesmo início e comprimento |
| `tools/aplicar_mesa.py` | aplica o texto de ajustes aos FLAC, com as mesmas contas do navegador; mede, avisa e, com `--master`, masteriza |

## Como usar

1. Preparar a sessão. A sessão de partida deve ser a mix atual, para que o autor corrija em vez de começar do zero. Exemplo: `arquivo/scripts-sessao-2026-11/maq_sessao.py`.
2. Publicar `index.html` + `sessao/manifest.json` + `sessao/*.mp3` como artifact. A página lê `sessao/manifest.json` ao abrir. Sem sessão, o autor abre stems do próprio aparelho com "Abrir stems"; os arquivos não saem do aparelho.
3. O autor copia os ajustes e cola no chat.
4. Salvar o texto em `ajustes.json` e rodar `python tools/aplicar_mesa.py SESSAO/ ajustes.json saida --master`.
5. Responder com o resultado e com os avisos. A ordem de importância é: voz contra banda em relação ao ponto de partida, trabalho do limitador e picos depois dos codecs, depois os avisos de brilho, corpo e lado em instrumentos graves.

## Fidelidade

- Prateleiras, lado e ganho: o mesmo sinal passado pelo navegador (OfflineAudioContext do Chrome) e pelo `aplicar_mesa.py` difere 104,8 dB abaixo do sinal, ou seja, é igual na prática.
- Regiões: rampas de 20 ms no render; na prévia, `setTargetAtTime` com 15 ms.
- A prévia **não** tem o master. Ela tem 6 dB de folga e uma proteção contra estouro (compressor 20:1 em −1 dBFS), por isso o brilho final e o volume alto só valem no render.
- Estalos na prévia (06/12): a referência igualada ao volume da mix subia +3,8 dB e passava de +2,2 dBFS. A proteção, com ataque de 2 ms, deixava escapar o começo dos picos, que estalavam na saída. Correção: 6 dB de folga para tudo e um teto para a referência igualada (pico ≤ −1 dBFS na saída). Depois disso, o pico máximo medido foi −4,3 dBFS.
- O instrumental original tem alguns estalos curtos (1–2 ms) na bateria original: perto de 0:06,9, 1:00,5, 1:59,2, 2:02,0 e 2:03,4 no tempo do arquivo dele (+1,65 s na mesa). Eles ficam 10 a 13 dB abaixo da música e não aparecem na v3, que usa a bateria nova.
- No celular a mesa abre a 32 kHz para caber na memória (cerca de 33 MB por faixa decodificada). O equilíbrio e o volume são os mesmos; acima de 16 kHz a prévia não mostra.
- Modo referência (06/12): com "Ouvir referência" ligado, os faders não mudam o que se ouve. Antes disso, o volume da referência ainda acompanhava os faders, e o autor achou que a mesa não respondia. Correções: uma faixa laranja avisando "você está ouvindo a referência"; tocar em qualquer canal volta para a mix e avisa; o ganho da referência fica fixo desde o momento em que ela é ligada.
- A referência fica no mesmo volume da mix por uma estimativa de RMS que trata as faixas como independentes. Acerta melhor quando a referência e a mix têm o mesmo tipo de material.
- Os ajustes ficam guardados no navegador do autor (`localStorage`, por sessão), sem garantia de durar. O que vale é o texto colado no chat.

## Primeira sessão: Máquina de Café da Firma (06/12/2026)

Partida = mix v3. As faixas são voz, bateria nova tratada, baixo, piano, cordas e outros, guitarra, e a bateria original muda. As referências são o instrumental original e o master v3. A mix neutra reproduz a v3: voz − banda +4,25 dB (v3: +4,3).
