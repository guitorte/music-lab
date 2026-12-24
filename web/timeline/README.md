# Protótipo: timeline vertical em tela cheia

Protótipo de navegação de uma DAW para celular em pé. É só interface: não toca nem edita áudio (o play e a gravação de áudio são simulados). Os clipes e as formas de onda são inventados. O único som é um bipe simples para as notas.

Tudo está em `index.html`, sem dependências e sem build. Abra o arquivo no navegador. **Full screen** esconde as barras do navegador, onde ele permitir.

## Gestos

| Gesto | O que faz |
|---|---|
| Toque duplo na régua | cria uma zona de loop de um compasso; dentro da zona, remove |
| Toque na zona de loop | liga ou desliga |
| Arrastar as bordas da zona de loop | estica ou encurta |
| Um dedo na timeline | rola na horizontal ou na vertical (o eixo trava depois de 10 px) |
| Dois dedos | zoom horizontal em torno do playhead, que fica fixo no centro |
| Toque duplo com dois dedos | volta ao zoom padrão |
| Toque num clipe | seleciona |
| Segurar um pouco e arrastar o clipe selecionado | move no tempo ou para outra faixa |
| Deslizar rápido sobre o clipe selecionado | só rola, sem mover o clipe |
| Bolinhas nas pontas do clipe | trim |
| Tocar duas vezes num clipe de áudio | abre os detalhes: volume, fades, repetir e inverter |
| Tocar duas vezes num clipe de notas | abre o editor de notas |
| Tocar duas vezes numa faixa de instrumento vazia | cria um clipe de notas vazio e abre o editor |
| Botão vermelho | grava na faixa em uso (a de número em negrito) |
| Lixeira (**Delete**), com o clipe selecionado | apaga o clipe |
| Dois quadrados (**Duplicate**), com o clipe selecionado | cria uma cópia logo depois dele, na mesma faixa |
| Alto-falante (**Mute**), com o clipe selecionado | silencia ou reativa só aquele clipe; o resto da faixa continua |
| Corrente (**Link**), com o clipe selecionado | vincula outros clipes a ele |
| **Slice**, com o clipe selecionado e o playhead em cima dele | corta o clipe no playhead |
| Puxar a coluna de números, ou **Mixer** | abre e fecha o mixer |
| Segurar uma faixa no mixer e arrastar | muda a ordem das faixas |
| Tocar no número da faixa, ou **⋮** no mixer | abre o menu da faixa: adicionar abaixo, duplicar, renomear, mover ou apagar |
| **+** depois da última faixa | adiciona uma faixa de áudio; com o mixer aberto, também **Instrument** |
| Soltar um clipe abaixo da última faixa | cria uma faixa nova com ele |
| Toque duplo no volume ou no pan | volta ao valor padrão |

## Corte (Slice)

O dedo não escolhe o ponto do corte: quem escolhe é o playhead. Role até o ponto desejado ficar sob a linha, toque no clipe e depois em **Slice**.

O menu do clipe só abre com um toque no clipe. Rolar, dar zoom ou arrastar fecha o menu, e ele não volta sozinho.

- O **Slice** fica no meio do menu e abre na direção do dedo, por ser a ação mais comum. Perto das bordas da tela, o menu encosta na borda.
- Se o playhead não estiver dentro do clipe selecionado, o botão fica apagado.
- O corte é exato: não encaixa na grade, mesmo com o Snap ligado.
- A metade da direita fica selecionada.
- Nada é apagado: o trim recupera o áudio dos dois lados do corte.

## Detalhes do clipe

- **Volume** vai de −18 a +12 dB. **Fade in** e **Fade out** vão até 8 tempos e mudam o desenho da onda.
- **Repeat** guarda o trecho visível como a parte que se repete. Depois, puxe a ponta direita para além do fim. As linhas tracejadas marcam cada volta.
- **Reverse** inverte só o trecho visível.
- Sem Repeat, o trim para onde o áudio acaba.

## Gravação simulada

O botão vermelho grava na faixa em uso, a partir da linha. Numa faixa de áudio, cresce um clipe com uma onda inventada; numa de instrumento, o teclado abre e entram as notas tocadas. Gravando, o loop é ignorado e a timeline não rola na horizontal. A gravação inteira é um passo do **Undo** e segue a regra de sobreposição.

## Teclado

O botão de teclas aparece quando a faixa em uso é de instrumento (♪). Aceita vários dedos, e deslizar de uma tecla para outra toca a seguinte. **−** e **+** mudam a oitava. Com o Snap ligado, as notas gravadas vão para a grade de 1/16.

## Editor de notas

| Gesto | O que faz |
|---|---|
| Tocar no vazio | cria uma nota, com a duração da última esticada |
| Tocar numa nota | apaga |
| Segurar e arrastar a nota | move no tempo e na altura |
| Arrastar a ponta direita | estica ou encurta, sem precisar segurar |
| Segurar parado (400 ms) | seleciona a nota; arrastando em seguida, seleciona por área |
| Um dedo, dois dedos | rola; dá zoom horizontal |
| Tocar na régua | move a linha |
| Deslizar na coluna das teclas | ouve as alturas |

- Com notas selecionadas, a barra mostra **Delete**, **Copy** e **Velocity**. Arrastar uma delas move todas.
- Tocar depois do fim do clipe faz o clipe crescer até fechar o compasso.
- **Quantize** encaixa na grade escolhida ao lado (as selecionadas ou todas).
- O botão vermelho, com o editor aberto, grava por cima das notas que já estão no clipe.
- **Clip** abre os detalhes do clipe.

## Vincular clipes

Clipes vinculados se movem juntos, no tempo e entre faixas. Toque num clipe, depois na corrente, depois em cada clipe que entra no grupo, e em **Done**. Tocar de novo num clipe do grupo tira ele; **Unlink all** desfaz o grupo.

- O grupo aparece com uma corrente e uma letra. Um clipe só pode estar em um grupo.
- Só o movimento é compartilhado. Apagar, mutar, trim e duplicar valem só para o clipe tocado.
- Os pedaços de um corte continuam no grupo. A cópia do Duplicate nasce sem vínculo.
- O grupo para quando algum clipe chega ao começo da música, à primeira faixa ou à última. Soltar abaixo da última faixa cria as faixas que faltarem.

## Sobreposição

O clipe que você acabou de mover ou esticar ganha. O que ficou por baixo é aparado, dividido em dois (se sobrar dos dois lados) ou removido (se ficar todo coberto). Nas partes aparadas, o trim recupera o áudio. Para deixar dois clipes soando juntos, use outra faixa.

## Adicionar e remover faixas

São de 1 a 32 faixas. Apagar uma faixa leva os clipes dela, sem pedir confirmação; o **Undo** traz tudo de volta. Soltar um clipe numa faixa nova conta como um passo só.

## Desfazer

As setas (**Undo** e **Redo**) cobrem tudo o que muda a música: clipes, notas, faixas (criar, apagar, ordem e nome), volume, pan, mute, solo e o **Reset everything**. Um arraste inteiro conta como um passo. Zoom, rolagem e Snap não entram. São guardados até 100 passos, que se perdem ao recarregar a página.

## Salvar sozinho

O projeto e os ajustes ficam guardados neste navegador e voltam ao recarregar. **Reset everything** volta ao exemplo inicial.

## Duplicar

A cópia encosta no fim do original, sem espaço entre os dois. Se já houver um clipe ali, ela vai para o primeiro espaço livre da faixa, para nunca cobrir nada. Se cair fora da tela, a timeline desliza até ela.

## Play simulado

A linha fica parada e a timeline anda, a 120 BPM. Só os clipes de notas têm som.

- **Tocando, os clipes ficam travados:** qualquer toque na timeline só rola. É a regra do BandLab.
- Rolar na horizontal segura a música, que continua quando a tela para. Rolar na vertical não interrompe.
- O mixer continua funcionando durante o play.
- Sem loop, para sozinho no fim do último clipe. Dali, o play recomeça do início.

## Loop

A zona de loop fica na régua, em vermelho, como no BandLab. O toque duplo cria uma zona de um compasso, no compasso tocado. As bordas encaixam na grade do Snap, quando ligado.

- **Ligada**, ela fica forte e o play repete só aquele trecho. **Desligada**, fica apagada e o play segue normal.
- Só existe uma zona. Um toque duplo fora dela cria outra no lugar.
- Dá para ajustar com a música tocando.
- Não entra no **Undo**. O **Reset everything** remove.

## Para experimentar

- Em **Settings**: zoom, grade do Snap (compasso, tempo, 1/2 ou 1/4 de tempo), altura das faixas, espera antes de o clipe poder mover (150 ms por padrão), som das notas e vibração (só onde o navegador permite).
- No código: as medidas e os tempos ficam juntos no começo do `<script>`, em "Medidas". 1 dp equivale a 1 px de CSS.

## De onde vêm os números

As proporções e os gestos partem do comportamento observado no estúdio do BandLab para Android. O código foi escrito do zero. São escolhas deste protótipo: a espera de 150 ms, o **Mute** por clipe (lá só há mute por faixa), o **Duplicate** (lá é copiar e colar na posição da linha), o ponto em que o play para, o play pular para o início do loop quando começa fora dele, o limite do trim à esquerda, a duração mínima do clipe, a regra de sobreposição, os clipes vinculados (lá há só seleção múltipla temporária), a criação de faixa ao soltar um clipe embaixo e a sensibilidade do pan.

No editor de notas, vêm do BandLab: a altura de 32 dp por nota, tocar para criar e para apagar, os 150 ms antes de mover, a zona de esticar (um quinto da nota, entre 5 e 30 dp), a seleção ao segurar e a grade de 1/16 na gravação. São escolhas daqui: a duração da nota nova, uma nota que cai sobre outra na mesma altura encurtar ou remover a de baixo, o clipe crescer ao tocar depois do fim, o toque na folga em volta da nota criar em vez de apagar, e o teclado de uma oitava.

Ainda não tem: som de verdade, timbres, bateria em pads, seleção múltipla de clipes e timestretch.
