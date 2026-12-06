# Reescrita de arranjo em MIDI sob a voz original

Primeira versão feita em 24/11/2026 com a faixa gerada **"Mente"**: arranjo novo, render com FluidSynth, mix com o stem vocal original e master. Scripts em `tools/arrange/` (`rw1`–`rw7`). Os parâmetros da música estão no topo de cada script e precisam ser trocados para outra faixa.

## Etapas

| # | Script | O que faz | Resultado em "Mente" |
|---|---|---|---|
| 1 | `rw1_grid.py` | grade de tempos a partir da mix (librosa com `start_bpm` próximo + `tightness 400`, deslocada pela mediana dos onsets), fase do surdo, chroma por tempo, fundamentais do baixo (pyin) | 90,67 BPM, 288 tempos, surdo forte nas fases 0 e 2, Lá maior |
| 2 | `rw2_chords.py` | acordes a cada meio compasso: moldes {maior, menor, 7, m7} × 12, prior diatônico, bônus quando o baixo confirma a fundamental, Viterbi com penalidade de troca | ajuste médio de 0,78 |
| — | (checagem) | **conferir os acordes contra a melodia** (pyin no vocal): % de notas do vocal em notas do acorde e na escala | Ré menor batia com o Dó# do vocal → trocado por Ré maior; 83% das notas do vocal na escala |
| 3 | `rw3_compose.py` | estrutura (whisper + perfil de loudness + pausas da banda) e composição das partes | intro, verso, pré, refrão, quebra, pré, refrão, outro; 4 *stops* |
| 4 | `rw4_midi_render.py` | MIDI com mapa de tempo tempo a tempo (PPQ 480), um `.mid` por parte + o completo; render FluidSynth (FluidR3_GM) | 8 trilhas |
| 5 | `rw7_surdo.py` | surdo sintético afinado em Lá (55 Hz, queda de afinação, aberto/abafado) + corpo do tom GM | grave controlado |
| 6 | `rw5_mix.py` | controle de pico por parte, loudness por parte nas proporções da banda real, pan, reverb de convolução curta, voz 3 LU abaixo da banda, passa-baixa 16,5 kHz | 7 camadas ativas em média |
| 7 | `rw6_master.py` / `tools/master.py` | cadeia padrão, rides nos refrões | −12 LUFS, limiter p99 2,9 dB, Vorbis −1,75 dBTP |

## Regras de composição usadas (pagode)

- **Surdo:** forte nos tempos 1 e 3 do compasso (fase medida na faixa), fraco nos outros; no pré-refrão e no refrão, bumbo grave e antecipação na 4ª semicolcheia.
- **Tantã, pandeiro e ganzá** em semicolcheias com o **molde de acentos da banda real** (1,00 / 0,23 / 0,99 / 0,59) e microatraso de 6 ms na 2ª e 3 ms na 4ª.
- **Tamborim** (padrão de 16 semicolcheias) e **repique** só no refrão.
- **Baixo contínuo:** fundamental no tempo forte, quinta antecipada na 4ª semicolcheia, oitava no refrão, nota de aproximação cromática para o próximo acorde.
- **Cavaco:** acordes em voicing fechado (condução de vozes mínima), cortes curtos em semicolcheia com o molde de acentos; na quebra, só colcheias.
- **Violão de náilon:** arpejo em colcheias. **Pad** sustentado em todas as seções. **Piano elétrico** com antecipações e **cordas** suaves só nos refrões.
- **Dinâmica por seção:** intro 0,45, verso 0,65, pré 0,8, refrão 1,0, quebra 0,5, outro 0,75 (fator de velocity).
- **Humanização:** ±4 ms de jitter e ±5 de velocity.
- **Stops:** nenhuma nota começa dentro das pausas originais, e as que atravessam são encurtadas.

## Limites conhecidos (v1)

- Timbres General MIDI: soa como uma demo bem tocada, não como gravação. O ganho real está em arranjo, camadas e groove; os timbres melhoram trocando os instrumentos (samples reais, por exemplo VCSL, ou bibliotecas numa DAW).
- O punch do surdo no barramento de percussão ficou em ~16 dB contra 21 da banda real (mesmo método, stem com stem).
- Harmonia extraída do áudio da IA: conferir sempre contra a melodia.
- Estrutura, seções e *stops* ainda são escritos à mão no topo de `rw3_compose.py`.

## v2: dramaturgia por seção (24/11/2026)

O autor achou a v1 "muito flat": o pré-refrão não muda nada e o refrão entra sem explosão. A v2 (`tools/arrange/v2/`, ficha completa em `docs/musicas/mente.md`) trocou "mais força" por **levadas diferentes**:

| Estado | Seções | Levada |
|---|---|---|
| intimista ("lento") | intro, versos, final | meio-tempo: violão dedilhado, baixo em notas longas (2 tempos), surdo só no 1, aro no 3, ganzá em colcheias; no verso 2 o cavaco entra em acordes longos e o pandeiro, suave |
| acelera | pré-refrão | surdo marcando 1 e 2, baixo em colcheias sincopadas, cavaco cortando colcheias com acento no contratempo, aro no contratempo, pandeiro/ganzá em semicolcheias, cordas crescendo; no fim, convenção + rolo de repique + parada |
| explode | refrão, pós, solo, fim | pagode completo: cavaco em partido-alto, tamborim teleco-teco, repique, tantã, surdo com antecipação, baixo oitavado com aproximação, piano elétrico, cordas, prato na entrada (depois da parada), sopros respondendo nos buracos da voz, palmas no refrão repetido |

Mais: estrutura tirada do SRT do autor; breques nos pontos onde a letra quebra a linha (tempos de palavra pelo whisper); solo de sax com a melodia do refrão 1 (pyin) no instrumental; encerramento com convenção e acorde final; **automação da voz por seção**.

## Render com amostras reais: `tools/render_sfz.py` (06/12/2026)

O mesmo `.mid`, tocado por instrumentos **SFZ** (amostras gravadas) em vez do GM. O sampler é `lib/sfz.py`: a ideia do Kontakt (zona = amostra × faixa de teclas × faixa de velocity, round robin, release, pedal) em Python puro, com o subconjunto de opcodes que as bibliotecas livres usam.

```bash
python tools/render_sfz.py musica.mid --map epiano=.../jRhodes3d-st-no-xfade.sfz \
    --map baixo=.../growlybass_clean.sfz --transpose baixo=12 --map shaker=shaker_vcsl.sfz --match-gm --gm --lufs -18 --out out/x
```

- Trilha sem `--map` continua no GM, então nada some da mix.
- `--match-gm` dá a cada parte SFZ o loudness que ela tinha no GM: no A/B só o timbre muda, e o equilíbrio do arranjo fica o mesmo.
- `--gm` entrega as duas mixes com o mesmo loudness (A/B justo).
- Teste (demo de 8 compassos, `arquivo/scripts-sessao-2026-12/sfz1_demo_pagode.py`): Rhodes com desvio de +1 cent (+11 na pior nota), baixo +1 cent depois do `--transpose`, render de 23 s em ~3 s. O shaker VCSL ficou mais perto da grade que o GM (+6 ms contra +15 ms de mediana), graças ao `offset` gerado a partir do ataque de cada tomada.
- Mapas SFZ para bibliotecas que só têm WAV (VCSL): gerar o `.sfz` com `key`, `lorand`/`hirand` por tomada e `offset` no ataque medido (ver o script de sessão).
- Kontakt em si não roda aqui (Windows/macOS, com interface).

### Segunda rodada: forró "Devendo" (06/12/2026)

O sampler cresceu para tocar bibliotecas "de verdade" (lista completa no topo de `lib/sfz.py`):

| Recurso | Por que foi preciso |
|---|---|
| loops (`loop_continuous`/`loop_sustain`) e ADSR completo | nota de sanfona mais longa que a amostra |
| `one_shot` | bateria: a nota MIDI dura 0,09 s, o prato precisa soar inteiro |
| choke (`group`/`off_by`/`off_time`) e `*silence` | chimbal fechado corta o aberto; triângulo abafado corta o aberto (a mão fecha) |
| `note_polyphony` | piano: a mesma tecla repetida corta a anterior |
| `#define` antes do `#include`, nomes longos primeiro | o piano inclui `"$DIR/$DYN.txt"`; `$RES` é prefixo de `$RELEASE` |
| `*_onccN` com o valor padrão do CC e curvas | o release do piano vem de `ampeg_release_oncc72` |
| `Instrument.retune()` (`--retune`) | amostras da sanfona desafinadas entre si (−16 a +8 cents); depois, ±1 |

Novas opções da CLI: `--map NOME=a.sfz+b.sfz` (kit + pandeirola na mesma trilha), `--remap` (kit que não segue o GM), `--skip` (guia de melodia fora), `--balance NOME=LUFS` e `--peak NOME=PLR` (aplicados **iguais** nas duas versões do A/B), `--ceiling` (teto comum: as duas mixes descem juntas). O GM do A/B agora é montado parte por parte.

**Atenção ao equilíbrio do próprio `.mid`:** em "Devendo", o CC7 (sanfona 52, baixo 41, piano 28) com a bateria nova em 127 deixava a bateria 12–25 dB acima da sanfona no GM. `--match-gm` copiaria esse desequilíbrio; por isso o A/B usou `--balance` (escolha minha, não medida: sanfona e zabumba −22, baixo e viradas −25, triângulo −27, bateria transcrita e pratos −29, piano −30). Comando completo em `arquivo/scripts-sessao-2026-12/sfz3_render_devendo.sh`. Bibliotecas Kontakt sem trava podem ser convertidas para SFZ com o ConvertWithMoss (`08-recursos.md`).

## Próximos passos naturais

1. Detectar seções e *stops* automaticamente.
2. Trocar os timbres GM por samples reais: ferramenta pronta (`tools/render_sfz.py`, acima); usada no forró "Devendo"; falta rodar no arranjo v2 de "Mente" e achar SFZ livres de cavaco, violão de náilon, cordas e percussão de pagode.
3. Derivar o molde de acentos de outras referências (outros gêneros), em vez de um molde fixo de pagode.
4. Exportar cada parte em WAV para montagem externa.
