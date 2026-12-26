# Transcrição MIDI, montagem e percussão (conversa "Transcrição MIDI", nov. 2026)

O código desta parte vive no repo **`guitorte/audio`** (notebooks Colab + módulos). Aqui fica o resumo do que se aprendeu e onde está cada coisa.

## Motores: o que existe e o que foi testado

| Etapa | Pipeline original (`music-to-midi/`) | Alternativas avaliadas |
|---|---|---|
| Separação | htdemucs_6s | **BS-RoFormer SW** (via `audio-separator`) |
| Voz | Basic Pitch | **GAME** (OpenVPI), rodado a partir da release ONNX |
| Bateria | ADTOF | **ADT_STR** (venv Python 3.12 próprio; ele fixa o torch 2.8) |
| Mix inteira | — | **MuScriptor** (pesos fechados, CC BY-NC, exige `HF_TOKEN`) |

- Bake-off: `music-to-midi/notebooks/MIDI_Engine_Bakeoff.ipynb` + `modules/bakeoff.py` (PRs #29, #30, #31, #35).
  - Mede tempo e VRAM de pico.
  - Sem gabarito, a qualidade é aproximada: chroma CENS entre o áudio e um render senoidal do MIDI, F1 dos onsets de bateria, RMS do stem (o Basic Pitch escreve notas em stems quase mudos de vazamento).
  - Com MIDI de referência, calcula o F1 real (mir_eval).
- Recomendação da época: manter o pipeline atual como modo rápido, trocar o separador por BS-RoFormer SW e comparar o MuScriptor em 2 ou 3 músicas.

## Conversor próprio de voz: `tools/voz_midi.py` (dez. 2026)

Feito do zero, sem IA: mede a altura com pYIN, decide as notas com Viterbi e guarda o que o GAME descarta (força, deslizes, vibrato). Marca as notas duvidosas num CSV. Aceita um segundo medidor de altura (CREPE) em `--segunda-opiniao`.

Regras que fizeram diferença:
- **Pedaço curto sem ataque de consoante é deslize**, não nota: junta-se ao vizinho.
- **Sílabas repetidas na mesma altura:** cortar pelo ataque no espectro. No coro, a reverberação esconde a queda de volume.
- **Escala detectada como desempate** quando a voz fica entre dois semitons.

**Com `--game arquivo.mid`** (saída do GAME para a mesma voz), os cortes entre notas são os do GAME; altura, força e deslizes são medidos aqui. Aceita o .mid da música inteira com o áudio de um trecho.

**Padrão para voz (aprovado pelo autor em dez. 2026):** GAME medium no Colab + `tools/voz_midi.py --game`, entregando a versão expressiva.

A mesma fusão existe no Song Workbench (`guitorte/audio`, `music-to-midi/modules/voice.py`): ao mudar o algoritmo aqui, mude lá. O pacote da célula 9 de lá traz as notas do GAME com decimais, a altura medida, o ritmo (compasso e "um") e a letra; use esses dados em vez de medir de novo.

Teste único (stem de "Happy Xmas", 56 s, voz solo e depois coro, 69 sílabas):

| | Basic Pitch | GAME medium | Próprio | Fusão |
|---|---|---|---|---|
| Notas | 136 | 80 | 78 | 78 |
| Erro contra as sílabas, somado por frase | 67 | 15 | 15 | 13 |
| Notas fora da escala | — | 13 | 6 | 5 |
| Tempo a até 1 semitom do CREPE | — | 95% | 98% | 96% |

- O GAME separa melhor as sílabas repetidas, até no coro; o próprio acerta mais a altura. Em geral o GAME sai da escala quando a voz fica entre dois semitons, porque arredonda sem olhar o tom.
- Ressalvas: uma música só, com regras ajustadas nela; sílaba não é gabarito perfeito; nota fora da escala pode ser intenção do cantor. Falta uma referência corrigida à mão.

Limites: uma linha só (coro vira a voz dominante); não estima o andamento (só com a voz, o resultado não passou do acaso), então use `--bpm`.

Ambiente: numa sessão na nuvem, os pesos do GAME (release do GitHub) não baixam; rode-o no Colab ou envie o zip.

## Partitura: `tools/midi_partitura.py` (dez. 2026)

**O método completo, com as decisões e a avaliação, está em `09-metodo-da-partitura.md`.** Aqui ficam as notas do primeiro teste.

Com o pacote do Song Workbench: `--ritmo ficha.json --grade 4` (batidas, compasso e "um" vêm de lá; semicolcheias para canto rápido). Pacotes feitos antes de 25/12/2026 15h têm o ritmo antigo: `tools/pacote_workbench.py` refaz isso sozinho.

CSV do `voz_midi.py` → PDF, MusicXML e um áudio com a partitura tocada no pulso real, com metrônomo.

- **O pulso pede música longa.** Só com 56 s de voz, o andamento não passou do acaso; com os ataques da música inteira (MIDI do GAME, 249 notas), 146 BPM saiu com sinal 0,56 contra 0,28 do acaso. A ferramenta para se o sinal não superar o acaso.
- **O compasso e o "um" são decisão, não medida automática.** Em "Happy Xmas", as frases se repetem a cada 12 tempos (4 compassos de 3/4) e o apoio final dos versos cai sempre no mesmo ponto; ali foi posta a barra. Use `--listar` para achar esse ponto.
- Quantiza em colcheias (ajuste médio de 0,05 de tempo nesse teste). Precisa de `music21`, `verovio` e Chromium.

## Montagem: MIDIs por stem → música tocável + texto (REMI)

`music-to-midi/notebooks/Assemble_MIDI_to_REMI.ipynb` + `modules/remi.py` (PRs #32, #34, #36):
- Escolhe um MIDI por stem (arquivos do bake-off, nomes simples, `*_vocals.mid` do vocal-lab, que tem prioridade).
- Escreve `<música>.mid`, `<música>_instrumental.mid` e as versões em **MIDI-TEXT v2 (estilo REMI)**: cabeçalho com tonalidade (Krumhansl-Schmuckler), tempo e acordes por compasso, depois cada nota com a posição em semicolcheias no compasso e o tempo exato. **Todo texto é verificado: precisa voltar às mesmas notas.**
- Por que existe: é a música num formato que uma IA lê, edita e devolve como MIDI.

## Defeitos sistemáticos encontrados (e corrigidos no assembler)

- **Basic Pitch deixa tudo ~33 cents agudo:** ele escreve notas afinadas com um pitch bend de +1/3 de semitom que fica ativo no canal. Cerca de 3/4 das notas instrumentais soavam desafinadas contra a voz. O assembler agora descarta os bends.
- **Vazamento entre stems:** o piano de qne-maq era quase todo vazamento. As notas eram harmônicos do Ré# do baixo (Ré#, Lá#, Sol = 4º, 3º e 5º harmônicos, caindo junto com o baixo) ou cópias de guitarra/outros. Limpeza: 904 → 719 notas, com log CSV de cada mudança.
- **Tempo errado sem metadado:** o beat tracker começa em 120 BPM e travou num bumbo pontuado em raio-x (107,7 em vez de ~160). Correção: `drum_tempo_hint()` usa a grade do chimbal.
- **Nome do vocal:** aceitar sufixos de tomada (`_vocals_dry`, `_voz_limpa`).

## Músicas montadas nessa conversa

| Música | Tom / tempo | Observação |
|---|---|---|
| virada-dois | — | base "Remix_of_vdb" |
| gnt ("A gente") | Si♭ maior, 92,3 BPM | — |
| qne-maq | Mi menor (riff Em7–Em7♭5), 86,1 BPM | limpeza teórica completa do instrumental |
| raio-x | Ré# menor, ~160 BPM | transcrição MIDI de "Voodoo Child (Slight Return)"; trabalho pesado de percussão |

## Bateria por peça: `stem-mastering/` (repo audio, PR #33)

- `separate.py` (DrumSep: bumbo, caixa, tons, chimbal, ride, crash + resíduo), `drums.py` (transient shaper + EQ + compressor por peça, resíduo intocado, teto de pico; `--humanize-hh`), `master.py` e `check.py` (comparação com volume igualado).
- Reproduz a master entregue de raio-x a −90 dB.

## A lição do pandeiro (e por que o shaker real funcionou)

- **Tentativa:** reconstruir um pandeiro real a partir de recortes de gravação. Resultado com falhas: **as platinelas nunca param entre os golpes**, então não existe ponto limpo de corte. É como montar frases recortando palavras de jornal.
- **Híbrido:** pele de frame drum + platinelas de pandeirola da biblioteca **VCSL** (domínio público, CC0) funcionou parcialmente, mas não é um pandeiro.
- **O que deu certo:** trocar o shaker robótico da IA por **golpes reais de shaker da VCSL**, ida no tempo e volta no contratempo, nos mesmos golpes do original. Nenhuma tomada se repete duas vezes seguidas, há variação de ±25 cents, nível e tempo, e ele abaixa 3 dB sob a voz. Aprovado: *"Ficou incrível, hein. Parabéns."*
- **Princípio:** a variação humana precisa vir de **movimento gravado de verdade** (ida/volta, tomadas diferentes), não de mudanças de nível aplicadas ao mesmo som.

## Bibliotecas de percussão brasileira (pesquisa)

Muletone, Urutu Audio, Sonokinetic, VCSL, Splice, Plugin Boutique, 85audio e Loopmasters. Atenção: várias são **Kontakt versão completa** (não rodam sem DAW nem no Kontakt Player). Para trabalho sem DAW, servem as que vêm em WAV (VCSL é CC0).

## Armadilhas de ambiente (Colab)

- `resampy<0.4.3` quebra com setuptools 81 (`pkg_resources`); o `audio-separator` importa `audioread` sem declarar.
- O GAME só publica pesos ONNX, e o ADT_STR exige Python < 3.13.
- Depois de um `git push`, faça *Runtime ▸ Disconnect and delete runtime*, ou o Colab roda o código antigo.
