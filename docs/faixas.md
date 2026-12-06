# Diário de faixas (nov. 2026)

Registro de decisões por faixa: o que foi pedido, o que foi feito, com que números e o que o autor disse. Os scripts originais estão em `arquivo/scripts-sessao-2026-11/` (prefixos indicados).

| Faixa | Pedido | O que foi feito | Resultado | Scripts |
|---|---|---|---|---|
| **Que nem eu ITA** | master depois das correções (v4) | cadeia padrão | — | `qm*` |
| **AFLX_004** (skate punk, estilo Millencolin) | master | cadeia padrão, mais alta | −10 LUFS | `sk*` |
| **Virada no Diabo** | trocar "Se for de casal", "achar" (soava "as-char") e "a cara" (soava "carara") | v1 NNLS/Wiener → ruído em "casal" (crossfade de 20 ms) → "a cara" bizarra (transplante dos refrões 1 e 3 em L/R) → stems exatos novos: v3 aritmética exata; versão sem remendos (voz corrigida + instrumental, limiter −1 dBTP) | master −11 LUFS | `v*`, `w3`, `w4`, `vm*` |
| **Virada no Diabo (Remastered)** | master como a primeira; ruído constante por volta de 2:00 | removidas as linhas de 12,8 kHz e 850 Hz | −11,5 LUFS | `vr*` |
| **TPTM** | master seguindo os livros do projeto | pente de artefatos de 16,9 a 20 kHz removido; dois estágios | −13 LUFS | `tp*` |
| **Vai e Volta (Ama e Despreza)** | master | cadeia padrão | −12 LUFS | `vv*` |
| **Coca_na** | tirar o refrão 2 aproveitando o final para a ponte | deslocamento por coincidência de batidas (43,722 s); "apressado" corrigido; versões A e B; master da B com a ponte +4 dB | −11 LUFS, aprovado ("Ficou ótimo!") | `c*`, `cc*`, `cm*` |
| **Marina Chinesa** | inserir um sample em alguns momentos | sample em Sol6 −35 cents → reafinado +35 cents, em 3 tempos fortes | — | `ch*` |
| **Soap Opera Thing** | master; depois groove de pagode a partir dos stems ao vivo; multidão no final | master −12 → stems: shaper no surdo, snap, detector do glue com HPF 150 → "perdeu punch/impacto" → v3: multidão de volta, presença +1,5 em 2,5k, ride +1, −2 dBTP | v3 | `so*`, `pg*` |
| **Soap Opera Thing (MIDI)** | achar a dureza nos MIDIs; versão MIDI + voz; bateria para dar força ao refrão | MIDI com velocities do áudio (30% por banda, 70% global), remapa de percussão GM de pagode, mapa de tempo; render FluidSynth; kit Power (banco 128, preset 16) | mp3 + `.mid` | `md*`, `mr*`, `kit1` |
| **Mente** | master com "impacto, punch, volume, front of house" | cadeia padrão + paralela + ride 2,0 | −10,5 LUFS, **aprovada** ("Ficou excelente") | `mt3`, `mt4` |
| **Mente (final editado)** | aplicar a mesma master ao WAV com final editado | idem, 44,1 kHz | — | `mt5` |
| **Mente (intro)** | "o sopro do início ficou muito estridente" | cadeia suave até 9,0–9,6 s, intro −2,5 dB; idêntico à v1 depois de 0:10 | `Mente_final_master_v2` | `mt6`, `mt7` |
| **Mente DiP Extended** (outro vocal) | master | corte no 100 Hz (não no 63) | −11 LUFS, −2,2 dBTP | `dp*` |
| **Referência ao vivo** (banda real) | analisar mix e MIDIs | ver `04-groove-e-camadas.md` | números de referência | `rf*` |
| **Mente (faixa IA) vs referência** | comparar instrumentos, camadas, buracos, timbres | ver `04-groove-e-camadas.md` | diagnóstico | `ai*`, `lay*`, `tim1` |
| **Mente (arranjo reescrito)** | reescrever o MIDI inteiro e renderizar com o stem vocal + noção de master | ver `05-reescrita-de-arranjo.md` | −12 LUFS, `.mid` com 8 trilhas | `rw*` |
| **Mente (arranjo v2)** | "muito flat": versos intimistas, pré que acelera, refrão que explode e troca a levada | três levadas, transições, breques na quebra de linha da letra, sopros, solo de sax, automação da voz; ver `docs/musicas/mente.md` | −12 LUFS, refrão +4,6 LU sobre o verso | `tools/arrange/v2/` |

Da conversa "Transcrição MIDI" (detalhes em `06-transcricao-midi.md`):

| Faixa | O que foi feito |
|---|---|
| virada-dois, gnt ("A gente"), qne-maq | montagem MIDI + REMI; qne-maq com limpeza completa (904 → 719 notas) |
| raio-x | bateria por peça, shaker real da VCSL no lugar do shaker da IA, master −13 LUFS; arquivos separados de instrumental e voz |
| Virada no Diabo 1 | duas remasters; ruído de público no fim tratado com EQ M/S e fade |

Preferências do autor que aparecem em todo o diário:
- Voz integrada, não na frente demais.
- Refrão como ponto alto: entrada com impacto.
- Pausas e respiros preservados ("não perdeu uma pausa mínima?").
- Groove acima de volume.
| **Traição** (referência gravada, outros autores) | analisar timbres, groove, arranjo e evolução dinâmica | stems BS-RoFormer + MIDIs do bakeoff; presença por semicolcheia, densidade por seção, paradas tempo a tempo; comparação de timbre com Mente Vit | `docs/musicas/traicao-referencia.md`; nova métrica `slot_presence` | `tr_*` |
| **Mente (Vit) com arranjo de Traição** | adaptar todo o instrumental de Traição ao MIDI vocal | padrões medidos de Traição (percussão, baixo, cavaco, violão, teclado, textura) nos acordes e na forma de Mente; parada + virada antes dos refrões; Rhodes estéreo via sfizz; plate Dragonfly na voz seca via DawDreamer | master −13 LUFS, contorno de seções a ±0,5 LU de Traição, punch 13,5 dB | `vt_*` |
| **Mente (Vit) Traição — entrada do refrão** | "falta drop/impacto na entrada do refrão"; referência: master v2 aprovada | buraco da banda sob a voz (2 semicolcheias antes → 3ª do refrão) + pancada dobrada; versões crash normal e forte | −13 LUFS, pancada +10 dB sobre o refrão | `vt_entrada*`, `vt_compose` |
| **Mente (Vit) + sintetizadores** | "preencher os buracos com sons sintetizados, mantendo o grosso da música" | pad onde falta cama harmônica, plucks nas pausas da voz, mudo nas 10 paradas reais | −11 LUFS; buracos da cama de até −9,5 para ≥ −1,7 dB; A/B com o original | `sy_*` |
| **Madeira** (Remix, Angela) | "Vigando" em vez de "ligando" (1:30, 2:19); vogal/pausa arrastada (1:36, 2:25) | voz separada; frase das 2ªs passadas adiantada e "também" segurado; transplante da voz de 0:37 com grade de tempos; limitador só nas janelas | idêntico fora das janelas; mesmo LUFS/LRA/pico | `md_offsets`, `md_edit` |
| **3 ideias do MIDIGEN 1.0** (G 144, C 120, acordes G 84) | "pagodize estes 3" | mesmas notas com ritmo trocado por células de pagode (antecipação na 4ª semicolcheia); 1 acorde por compasso de 2/4 por Viterbi com cadências; arranjo de Traição com parada, virada e drop | síncopes 6→16 e 7→22; −13 / −13,5 LUFS; prévias com flauta | `pg_*`; `docs/musicas/pagodizar-midigen.md` |
| **Bastard in Practice** (skate punk, 161,7 BPM) | "add the intro to the track" (intro instrumental de 13,1 s à parte) | mesmo tom e tempo; o riff da faixa = ciclo de 16 tempos da intro. **A:** intro inteira, para no 3º tempo do último compasso, 2 tempos de ar, faixa entra no 1. **B:** intro cortada no fim do 1º ciclo (7,7 s), passagem contínua durante a puxada da faixa. Intro com shelf +2,5 dB em 8 kHz (estava 3–4 dB mais escura que a banda da faixa medida sem a voz) e limitada ao pico da faixa | faixa idêntica amostra a amostra depois da emenda; −14,2 LUFS; −1,9 dBTP como a original; tempo depois da parada a 0 ms do previsto | `bs_grid`, `bs_join` |
| **Máquina de Café da Firma** (soul-jazz leve, Ré menor, 172/86 BPM) | "mix this track adding these saxophone and these drums" (stems do zip a 44,1 kHz + sax e bateria do Suno a 48 kHz) | stems do zip atrasados 1,648 s (viradas e break 57,8–62,0 s batem a ±8 ms); sax com passa-altas 100 Hz, −1,5 dB em 2,5 kHz e ducking de 3,5 dB sob a voz, ~8 LU abaixo dela. **A:** bateria nova no lugar da original, calada nas 12 pausas da original (≥0,8 s). **B:** as duas baterias, a nova 4 dB abaixo | voz − banda: original +3,8, A +2,8, B +2,3 dB; −13 LUFS; limiter p99 0–0,3 dB; codecs ≤ −1,1 dBTP | `maq_mix.py` |
| **Máquina de Café da Firma v2** | "remova o saxofone… só a bateria nova, com tratamento" | sax descartado (dobrava a melodia da voz). Bateria nova: cauda dos pratos encurtada por expansor de pico seguro (250 ms; >5 kHz até −8 dB, 2,5–5 kHz até −5 dB), lado dos agudos −6/−3 dB, pausas da original mantidas | refrões: agudos contínuos −4 a −5 dB, ataques −0,4 dB, lado de −0,5 para −6 dB; voz − banda +4,0 (original +3,8); −13 LUFS | `maq_drums.py`, `maq_mix2.py` |
| **Máquina de Café da Firma v3** | "bateria ainda muito alta… o instrumental original tem a bateria mais bem colocada; levemente mais alta que lá" | instrumental = soma dos stems do zip (resíduo −27 dB). Igualar LUFS enganou: a bateria nova estava +5,6 dB na região 1–4 kHz. EQ de fase linear casando com a curva da bateria original (cortes livres, reforço ≤6 dB, nada acima de 3,5 kHz) e nível pela faixa 1–4 kHz = original +1 dB | voz − bateria em 1–4 kHz: original 15,1, v3 14,1 dB; graves = original; agudos −5,6 dB; −13 LUFS | `maq_mix3.py`, `casar_timbre` |
