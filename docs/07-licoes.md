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
16. **Energia não é volume.** No 4'33" de Berlim, o infrassom abaixo de 20 Hz é 95% da energia; "+4 dB" de RMS dizia quase nada sobre o que se ouve. Para comparar o que o ouvido percebe, use LUFS (BS.1770) no mesmo trecho: deu +13,3 LU.
17. **Compare só a banda que as duas fontes têm.** Um MP3 deixa buracos acima de ~7,5 kHz em trechos baixos e corta em ~15,8 kHz; a IA "preencheu" até 20 kHz. Contagens de eventos, correlações e brilho valem só na faixa comum (aqui, 300 Hz–8 kHz), cada arquivo contra o próprio fundo.
18. **Um número de contagem depende do limiar; mostre mais de um.** Eventos acima do fundo: 72 contra 103 a 6 dB, 34 contra 37 a 8 dB, 22 contra 15 a 10 dB. A frase "a IA não apagou nada" só sobreviveu até alguém olhar os limiares altos.
19. **Tirar corpo e repor volume deixa a música mais brilhante.** Em "Ela não tem noção", cortar o médio-grave da voz e o 160 Hz do baixo baixou o loudness. O volume reposto pela master levou junto a faixa de 4–5 kHz, e a "serralheria" já resolvida voltou ao nível do original. Índices relativos (agudo ÷ médio) não mostram isso. Meça a banda-problema **em valor absoluto, com loudness igualado** entre as versões. Também acerte o nível de cada stem **pela relação com a mix final** (ex.: voz −3,9 LU), não pelo loudness do próprio stem antes da EQ.
20. **Antes de cortar estridência, ache de qual stem ela vem.** Lead + backing remontavam o stem de voz exatamente; o brilho do lead aparecia só enquanto ele cantava e a coerência voz–guitarra era ~0. Portanto, não havia guitarra vazada na voz. O resto do instrumental tinha a planicidade de prato (0,7–0,9). Só a guitarra era tratável como guitarra.
