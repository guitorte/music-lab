# Lições transversais

Erros que já aconteceram e o princípio que fica de cada um.

1. **Achar a medida que explica a queixa antes de mexer.** "Perdeu punch" foi o glue disparado pelo surdo; "perdeu impacto" foi o mid do refrão 1 dB abaixo; "apressado" foi uma emenda uma semicolcheia fora; "estridente" foi a presença empurrando o metal para o limiter.
2. **Comparar maçã com maçã.** Punch no stem de bateria ≠ punch na mix inteira. O "12 contra 21" do arranjo reescrito era mix contra stem; no mesmo método deu 16 contra 21. O mesmo vale para loudness (gated vs janelas) e acentos (com ou sem a dica de tempo).
3. **O beat tracker trava no dobro ou na metade.** Sempre passe `start_bpm` próximo do real e `tightness` alta; confira o microtempo (desvios de ~35 ms indicam grade errada).
4. **Correlação de envelope é ruim para alinhar emendas.** Use coincidência de batidas por banda.
5. **Tomadas regeneradas pela IA mudam a dobra estéreo.** Prefira transplantar do próprio cantor.
6. **Corte em pausa ou consoante.** Crossfade curto, afinação conferida.
7. **Harmonia extraída do áudio deve ser conferida contra a melodia.** Acorde com ajuste bom pode bater de frente com a nota sustentada da voz (o Ré menor contra o Dó#).
8. **Picos de codec.** Teto −2 dBTP acima de −14 LUFS; topo da IA acima de 16,5 kHz atenuado; o AAC nativo do ffmpeg é pessimista com transientes secos.
9. **Variação humana vem de gesto gravado,** não de nível aplicado ao mesmo som (shaker real ida/volta > shaker robótico com níveis aleatórios). Pandeiro recortado falha porque as platinelas não param.
10. **Não achate o que a música tem de contraste.** Intro e ponte podem ficar mais baixas; o refrão precisa crescer. O ride de refrão entra **dentro da pausa** para não ser percebido.
11. **Basic Pitch:** descarte os pitch bends (+1/3 de semitom permanente) e desconfie de notas em stems quase mudos (vazamento e harmônicos).
12. **Trate o vocal como sagrado.** Toda edição deve provar que o resto ficou idêntico (amostras fora da janela, ou resíduo em dB).
13. **Arranjo que só muda de intensidade soa "flat".** Evolução vem de **textura e levada** diferentes por seção (meio-tempo → levada dobrada → groove completo), de transições (convenção, rolo, parada, prato na volta) e de elementos que só aparecem num lugar (sopros, solo, palmas). Na v1 de "Mente" a banda subia +5 dB no refrão e ninguém sentia; na v2, com troca de levada, +9 dB.
14. **Voz de stem com volume fixo achata o contraste.** Um cantor canta mais forte no refrão. Automatize a voz por seção (acima da banda nos versos intimistas, ~3 LU abaixo no refrão), com as mudanças nas respirações antes das frases. Só a banda crescer, com a voz parada, deu +2,8 LU na master; com a automação, +4,7.
15. **Trocar só o que o autor apontou.** Na reescrita de "Mente", o original do Suno funcionava nos versos e o problema era o pré-refrão. A melhor versão foi híbrida: base original + camadas novas só onde faltava energia, com a troca para o arranjo novo escondida numa parada que já existia.
16. **Biblioteca de amostras: medir a afinação antes de confiar no mapa.** O Growlybass soa uma oitava abaixo da tecla (convenção de partitura de baixo) e o GM toca na altura escrita. Sem medir, o baixo do render SFZ sairia uma oitava abaixo e as notas abaixo da primeira tecla do mapa (Mi1–Sol#1) simplesmente sumiriam. A medida: pyin numa nota renderizada contra a frequência esperada, mais a energia em f/2 de cada amostra (corda não tem energia abaixo da fundamental).
17. **Medidor com grade grossa inventa padrão.** O pyin, por padrão, estima a afinação numa grade de 0,1 semitom: as leituras saíram todas múltiplas de ~10 cents (+9, −1, −11), e trocar o `fmin` deslocou a grade. Para decidir afinação, use `resolution=0.01`. A desconfiança veio do padrão regular demais nos números.
18. **O equilíbrio gravado no MIDI pode não ser a mix pretendida.** Em "Devendo", o CC7 das trilhas melódicas com a bateria nova a 127 punha a bateria 12–25 dB acima da sanfona. Antes de "igualar ao GM", meça o loudness de cada parte; se o próprio arquivo estiver desequilibrado, equilibre as duas versões do A/B do mesmo jeito e diga ao autor.
